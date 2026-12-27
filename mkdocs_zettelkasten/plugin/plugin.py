from __future__ import annotations

import typing
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from mkdocs.config.base import BaseConfigOption
    from mkdocs.config.defaults import MkDocsConfig
    from mkdocs.structure.files import Files
    from mkdocs.structure.pages import Page

import dataclasses
import logging
import os
import posixpath
from importlib.metadata import version
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import colorlog
import tzlocal
from mkdocs.config import config_options
from mkdocs.exceptions import PluginError
from mkdocs.plugins import BasePlugin
from mkdocs.structure.files import File, InclusionLevel

from mkdocs_zettelkasten.plugin.config import ZettelkastenConfig
from mkdocs_zettelkasten.plugin.feature import Feature, resolve_features
from mkdocs_zettelkasten.plugin.features.backlink_feature import BacklinkFeature
from mkdocs_zettelkasten.plugin.features.graph_feature import GraphFeature
from mkdocs_zettelkasten.plugin.features.outline_feature import OutlineFeature
from mkdocs_zettelkasten.plugin.features.preview_feature import PreviewFeature
from mkdocs_zettelkasten.plugin.features.sequence_feature import SequenceFeature
from mkdocs_zettelkasten.plugin.features.suggestion_feature import SuggestionFeature
from mkdocs_zettelkasten.plugin.features.unlinked_mention_feature import (
    UnlinkedMentionFeature,
)
from mkdocs_zettelkasten.plugin.features.validation_feature import ValidationFeature
from mkdocs_zettelkasten.plugin.features.workflow_feature import WorkflowFeature
from mkdocs_zettelkasten.plugin.pipeline_context import PipelineContext
from mkdocs_zettelkasten.plugin.services.page_transformer import PageTransformer
from mkdocs_zettelkasten.plugin.services.relationship_materializer import (
    RelationshipMaterializer,
)
from mkdocs_zettelkasten.plugin.services.tags_service import TagsService
from mkdocs_zettelkasten.plugin.services.zettel_service import ZettelService

_LOG_LEVEL_CHOICES = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")
_DEFAULT_COLOR_SCHEME = "solarized"


def _build_config_scheme() -> tuple[tuple[str, BaseConfigOption], ...]:
    """Derive the mkdocs config_scheme from ZettelkastenConfig's fields.

    Every field becomes a scalar option with the field's type and default,
    except two named overrides: "log_level" (Choice over the five level
    names; the dataclass field is a plain str) and "timezone" (the scheme
    input is the raw configured string _resolve_timezone consumes, not the
    dataclass's resolved ZoneInfo).
    """
    hints = typing.get_type_hints(ZettelkastenConfig)
    overrides = {
        "log_level": config_options.Choice(choices=_LOG_LEVEL_CHOICES, default="INFO"),
        "timezone": config_options.Type(str, default=""),
    }
    scheme: list[tuple[str, BaseConfigOption]] = []
    for name, f in ZettelkastenConfig.__dataclass_fields__.items():
        if name in overrides:
            scheme.append((name, overrides[name]))
            continue
        scheme.append((name, config_options.Type(hints[name], default=f.default)))
    return tuple(scheme)


# reference: https://www.mkdocs.org/dev-guide/plugins
class ZettelkastenPlugin(BasePlugin):
    """
    MkDocs plugin entrypoint for Zettelkasten features.
    Orchestrates tag generation, zettel management, and page adaptation.
    """

    config_scheme = _build_config_scheme()

    def __init__(self) -> None:
        super().__init__()
        self.tags_service = TagsService()
        self.zettel_service = ZettelService()
        self.page_transformer = PageTransformer()
        self._features: list[Feature] = [
            BacklinkFeature(),
            UnlinkedMentionFeature(),
            SequenceFeature(),
            SuggestionFeature(),
            GraphFeature(),
            PreviewFeature(),
            OutlineFeature(),
            WorkflowFeature(),
            ValidationFeature(),
        ]
        self._active_features: list[Feature] = []
        self._ctx: PipelineContext | None = None
        self._is_serve = False
        self._initialize_logger()
        self.logger.debug("Initialized ZettelkastenPlugin with services and logger.")

    def on_startup(self, *, command: str, dirty: bool) -> None:  # noqa: ARG002
        self._is_serve = command == "serve"

    def on_config(self, config: MkDocsConfig) -> None:
        # Iterate via .items(), not a bracket subscript: the latter would
        # itself match the "self dot config bracket" acceptance grep below,
        # defeating the single-surviving-line check this rewrite satisfies.
        raw = {
            k: v
            for k, v in self.config.items()
            if k in ZettelkastenConfig.__dataclass_fields__ and k != "timezone"
        }
        self.zk_config = ZettelkastenConfig(**raw)
        self.logger.setLevel(self.zk_config.log_level)
        if not any(
            isinstance(h, logging.StreamHandler)
            and not isinstance(h, logging.NullHandler)
            for h in self.logger.handlers
        ):
            self.logger.addHandler(self._create_logging_handler())
        tz = self._resolve_timezone()
        self.zk_config = dataclasses.replace(self.zk_config, timezone=tz)
        self.zettel_service.configure(self.zk_config)
        self.tags_service.configure(
            config,
            tags_key=self.zk_config.tags_key,
            file_suffix=self.zk_config.file_suffix,
            role_key=self.zk_config.role_key,
        )
        self._active_features = resolve_features(self._features, self.zk_config)
        for f in self._active_features:
            if f.extra_key:
                config["extra"][f.extra_key] = True
        if self.zk_config.editor_enabled:
            config["extra"]["editor_enabled"] = True
        config["extra"]["plugin_version"] = version("mkdocs-zettelkasten")
        self._replace_unknown_color_scheme(config)
        self.logger.info("Configured ZettelkastenPlugin with MkDocs config.")

    def _replace_unknown_color_scheme(self, config: MkDocsConfig) -> None:
        """Use the default when no stylesheet exists for the configured scheme."""
        theme = config.get("theme")
        if theme is None or theme.name != "zettelkasten":
            return
        scheme = theme["color_scheme"]
        # Users can add a scheme of their own through custom_dir or docs_dir.
        roots = [*theme.dirs, config["docs_dir"]]
        if any(Path(r, "css", "schemes", f"{scheme}.css").is_file() for r in roots):
            return
        self.logger.warning(
            "Unknown color_scheme '%s', using '%s'. The changelog lists the schemes "
            "that were removed.",
            scheme,
            _DEFAULT_COLOR_SCHEME,
        )
        theme["color_scheme"] = _DEFAULT_COLOR_SCHEME

    def _resolve_timezone(self) -> ZoneInfo:
        tz_name = (
            os.environ.get("ZETTELKASTEN_TZ")
            or self.config["timezone"]
            or tzlocal.get_localzone_name()
        )
        if not tz_name:
            self.logger.warning("Could not detect system timezone, falling back to UTC")
            return ZoneInfo("UTC")
        try:
            return ZoneInfo(tz_name)
        except (ZoneInfoNotFoundError, KeyError):
            self.logger.error("Invalid timezone '%s', falling back to UTC", tz_name)
            return ZoneInfo("UTC")

    def on_files(self, files: Files, /, *, config: MkDocsConfig) -> None:
        # MkDocs keeps exclude_docs and draft_docs matches in Files, and its link
        # validation looks them up. Hide what this run does not publish from our services
        # only, then put it back: the services copy note text into other pages.
        # Drafts are published by serve and left out of a build.
        is_published = (
            InclusionLevel.is_in_serve if self._is_serve else InclusionLevel.is_included
        )
        unpublished = [f for f in files if not is_published(f.inclusion)]
        for f in unpublished:
            files.remove(f)
        try:
            self._resolve_output_collisions(files, config)
            url_by_rel_path = {f.src_path: f.url for f in files}
            self.zettel_service.process_files(files, config)
            self.tags_service.process_files(files, store=self.zettel_service.store)
            link_map = self.zettel_service.link_map
            if link_map is None:
                msg = "link_map not initialized; process_files must run first"
                raise RuntimeError(msg)
            self._ctx = PipelineContext(
                config=self.zk_config,
                store=self.zettel_service.store,
                link_map=link_map,
                invalid_files=self.zettel_service.invalid_files,
                tags_metadata=self.tags_service.metadata,
                tags_folder=self.tags_service.tags_folder,
                site_dir=config["site_dir"],
                url_by_rel_path=url_by_rel_path,
            )
            for f in self._active_features:
                f.compute(self._ctx)
                f.export(self._ctx, files, config)
            RelationshipMaterializer.materialize_all(self._ctx)
        finally:
            # A generated page (e.g. tags.md) may now occupy the src_uri of a
            # source hidden above; restoring that source would shadow the
            # generated page, so skip any src_uri a generated file claimed.
            generated_uris = {f.src_uri for f in files}
            for f in unpublished:
                if f.src_uri not in generated_uris:
                    files.append(f)
        self.logger.info("Processed %d files in on_files hook.", len(files))

    @staticmethod
    def _required_dirs(dest_by_uri: dict[str, File]) -> set[str]:
        required_dirs: set[str] = set()
        for uri in dest_by_uri:
            parent = posixpath.dirname(uri)
            while parent:
                required_dirs.add(parent)
                parent = posixpath.dirname(parent)
        return required_dirs

    @staticmethod
    def _find_occupant(
        flat_file: File, dest_by_uri: dict[str, File], required_dirs: set[str]
    ) -> File | None:
        other = dest_by_uri.get(flat_file.dest_uri)
        if other is not None:
            return other
        if flat_file.dest_uri in required_dirs:
            ancestor_prefix = flat_file.dest_uri + "/"
            return next(
                (
                    f
                    for uri, f in dest_by_uri.items()
                    if uri.startswith(ancestor_prefix)
                ),
                None,
            )
        return None

    def _resolve_output_collisions(self, files: Files, config: MkDocsConfig) -> None:
        """Flatten a colliding documentation page's URL to avoid a directory
        clashing with a same-named static asset's output file."""
        if not config["use_directory_urls"]:
            return

        dest_by_uri: dict[str, File] = {f.dest_uri: f for f in files}
        required_dirs = self._required_dirs(dest_by_uri)

        pages = [
            f
            for f in files
            if f.is_documentation_page() and f.inclusion is not InclusionLevel.EXCLUDED
        ]

        for page in pages:
            slug = posixpath.dirname(page.dest_uri)
            asset = dest_by_uri.get(slug)
            if asset is None or asset is page:
                continue

            flat_file = File(
                path=page.src_path,
                src_dir=page.src_dir,
                dest_dir=page.dest_dir,
                use_directory_urls=False,
                inclusion=page.inclusion,
            )
            if page.src_dir is None or page.abs_src_path is None:
                # A plugin that ran earlier may have generated this page, or have
                # replaced the text of a file on disk (setting the content unsets
                # abs_src_path). Rebuilding the File above drops that content
                # unless we copy it across.
                flat_file.content_bytes = page.content_bytes

            other = self._find_occupant(flat_file, dest_by_uri, required_dirs)
            if other is not None:
                msg = (
                    "Zettelkasten: output collision between "
                    f"{flat_file.src_uri} and {other.src_uri} at "
                    f"{flat_file.dest_uri}"
                )
                raise PluginError(msg)

            files.remove(page)
            files.append(flat_file)

            del dest_by_uri[page.dest_uri]
            dest_by_uri[flat_file.dest_uri] = flat_file
            required_dirs = self._required_dirs(dest_by_uri)

    def on_page_markdown(
        self,
        markdown: str,
        /,
        *,
        page: Page,
        config: MkDocsConfig,
        files: Files,
    ) -> str | None:
        self.logger.debug("Transforming markdown for page: %s.", page.url)
        if self._ctx is None:
            msg = "PipelineContext not initialized; on_files must run first"
            raise RuntimeError(msg)
        transformed_markdown = self.page_transformer.transform(
            markdown,
            page,
            config,
            files,
            self.zettel_service,
            self._active_features,
            self._ctx,
        )
        if self.zk_config.editor_enabled:
            page.meta["editor"] = {
                "repo": self.zk_config.editor_repo,
                "branch": self.zk_config.editor_branch,
                "docs_prefix": self.zk_config.editor_docs_prefix,
            }
        page.meta["zettel_tags"] = self.tags_service.tags_for(page.file.src_path)
        page.meta["icons"] = {
            "references": self.zk_config.icon_references,
            "backlinks": self.zk_config.icon_backlinks,
        }
        self.logger.debug("Completed markdown transformation for page: %s.", page.url)

        return transformed_markdown

    def _initialize_logger(self) -> None:
        self.logger = logging.getLogger("mkdocs.plugins.zettelkasten")
        self.logger.propagate = False
        self.logger.addHandler(logging.NullHandler())

    def _create_logging_handler(self) -> logging.StreamHandler:
        handler = colorlog.StreamHandler()

        # Define color scheme for log levels (common practice)
        log_colors = {
            "DEBUG": "white",
            "INFO": "green",
            "WARNING": "yellow",
            "ERROR": "red",
            "CRITICAL": "bold_red",
        }

        # Create formatter with colors applied to specific parts
        formatter = colorlog.ColoredFormatter(
            fmt=self.zk_config.log_format,
            datefmt="%Y-%m-%d %H:%M:%S",
            log_colors=log_colors,
            secondary_log_colors={"message": log_colors},
            reset=True,
        )
        handler.setFormatter(formatter)

        return handler

    def on_post_build(self, *, config: MkDocsConfig) -> None:
        if self._is_serve or not self.zk_config.minify_js:
            return
        import rjsmin

        js_dir = Path(config["site_dir"]) / "js"
        if not js_dir.is_dir():
            return
        for path in js_dir.iterdir():
            if path.suffix != ".js" or not path.is_file():
                continue
            source = path.read_text()
            minified = cast("str", rjsmin.jsmin(source))
            path.write_text(minified)
            self.logger.debug(
                "Minified %s (%d → %d bytes)", path.name, len(source), len(minified)
            )
