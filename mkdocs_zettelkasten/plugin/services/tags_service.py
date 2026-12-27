from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from mkdocs.config.defaults import MkDocsConfig
    from mkdocs.structure.files import Files

    from mkdocs_zettelkasten.plugin.services.zettel_store import ZettelStore

import logging
from decimal import Decimal
from pathlib import Path
from typing import Any

from mkdocs_zettelkasten.plugin.utils.build_output import add_generated_file_to_build
from mkdocs_zettelkasten.plugin.utils.jinja_utils import create_jinja_environment
from mkdocs_zettelkasten.plugin.utils.metadata_utils import extract_file_metadata

logger = logging.getLogger(
    __name__.replace("mkdocs_zettelkasten.plugin.", "mkdocs.plugins.zettelkasten.")
)


class TagsService:
    """
    Handles tag extraction, template rendering, and tags file generation.
    """

    def __init__(self) -> None:
        self.tags_filename: Path = Path("tags.md")
        self.tags_folder: Path = Path(".build")
        self.tags_template: Path | None = None
        self.tags_key: str = "tags"
        self.role_key: str = "role"
        self.metadata: list[dict[str, Any]] = []
        self._tags_by_path: dict[str, list[str]] = {}
        self._docs_dir: str = ""
        self._site_dir: str = ""

    def configure(
        self,
        config: MkDocsConfig,
        tags_key: str = "tags",
        file_suffix: str = ".md",
        role_key: str = "role",
    ) -> None:
        """
        Configure paths and template from MkDocs config.
        """
        self.tags_key = tags_key
        self.role_key = role_key
        self.file_suffix = file_suffix
        self.tags_filename = Path(config.get("tags_filename", "tags.md"))
        self.tags_folder = Path(config.get("tags_folder", ".build"))

        logger.debug(
            "Configuring TagsService: tags_filename=%s, tags_folder=%s",
            self.tags_filename,
            self.tags_folder,
        )
        if not self.tags_folder.is_absolute():
            self.tags_folder = Path(config["docs_dir"]).parent / self.tags_folder
            logger.debug(
                "Resolved relative tags_folder to absolute path: %s", self.tags_folder
            )
        if config.get("tags_template"):
            self.tags_template = Path(config["tags_template"])
            logger.debug("Using custom tags_template: %s", self.tags_template)
        if not self.tags_folder.exists():
            self.tags_folder.mkdir(parents=True)
            logger.info("Created tags_folder: %s", self.tags_folder)

        self._docs_dir = config["docs_dir"]
        self._site_dir = config["site_dir"]

    def process_files(self, files: Files, store: ZettelStore | None = None) -> None:
        logger.info("Processing %d files for tag extraction.", len(files))
        self.process_metadata(files, store)
        self.generate_tags_file()
        self.add_tags_file_to_build(files)

    def process_metadata(self, files: Files, store: ZettelStore | None = None) -> None:
        """Extract metadata from Markdown files.

        Uses pre-parsed Zettel metadata when available (via store),
        falling back to extract_file_metadata for non-zettel files.

        Tags are checked here, once: every consumer (tags page, graph,
        suggestions, page header) gets the same list of strings in "tags",
        whatever tags_key is.
        """
        self.metadata.clear()
        self._tags_by_path.clear()
        for file in files:
            if not file.src_path.endswith(self.file_suffix):
                continue
            # The exact path: notes in different folders can share a filename.
            zettel = (
                store.get_by_path(Path(file.abs_src_path))
                if store and file.abs_src_path
                else None
            )
            if zettel:
                meta = {**zettel.meta, "title": zettel.info.title}
            else:
                meta = extract_file_metadata(file.src_path, self._docs_dir)
                if not meta:
                    continue
            tags = _valid_tags(meta.get(self.tags_key), file.src_path, self.tags_key)
            meta["src_path"] = file.src_path
            meta[self.tags_key] = meta["tags"] = tags
            self._tags_by_path[file.src_path] = tags
            self.metadata.append(meta)

    def tags_for(self, src_path: str) -> list[str]:
        """Return the valid tags of one source file."""
        return self._tags_by_path.get(src_path, [])

    def generate_tags_file(self) -> None:
        """
        Render and write the tags file.
        """
        tag_map = self._create_tag_map()
        rendered = self._render_tags_template(tag_map)
        self._write_tags_file(rendered)

    def add_tags_file_to_build(self, files: Files) -> None:
        """
        Add the generated tags file to the MkDocs build list.
        """
        new_file = add_generated_file_to_build(
            files, str(self.tags_filename), self.tags_folder, self._site_dir
        )
        logger.info("List of pages per tag added as %s", new_file.src_path)

    def _create_tag_map(self) -> dict[str, list[dict[str, Any]]]:
        """
        Create a mapping of tags to metadata entries.
        """
        from collections import defaultdict

        tag_map = defaultdict(list)
        for meta in sorted(self.metadata, key=_year_sort_key):
            for tag in _valid_tags(
                meta.get(self.tags_key), meta.get("src_path", "?"), self.tags_key
            ):
                tag_map[tag].append(meta)

        logger.info("Found %d unique tags: %s", len(tag_map), ", ".join(tag_map))
        return dict(tag_map)

    def _render_tags_template(self, tag_map: dict[str, list[dict[str, Any]]]) -> str:
        """
        Render the tags page using a Jinja2 template.
        """
        env = create_jinja_environment(self.tags_template)
        template_name = self.tags_template.name if self.tags_template else "tags.md.j2"
        template = env.get_template(template_name)
        return template.render(
            tags=sorted(tag_map.items(), key=lambda t: t[0].lower()),
            role_key=self.role_key,
        )

    def _write_tags_file(self, content: str) -> None:
        """
        Write the rendered tags content to the output file.
        """
        output_path = self.tags_folder / self.tags_filename
        output_path.write_text(content, encoding="utf-8")


def _year_sort_key(meta: dict[str, Any]) -> int | Decimal:
    year = meta.get("year", 5000)
    if isinstance(year, bool):
        return 5000
    if isinstance(year, int):
        return year
    if isinstance(year, str) and year.isdecimal():
        try:
            return int(year)
        except ValueError:
            # A quoted decimal string longer than Python's int()
            # conversion limit (sys.get_int_max_str_digits) still
            # sorts correctly via Decimal, which has no such limit.
            return Decimal(year)
    return 5000


def _valid_tags(raw_tags: Any, src_path: str, field_name: str) -> list[str]:
    if not isinstance(raw_tags, list):
        if raw_tags is not None:
            logger.warning(
                "Ignoring unsupported %s value in %s: %r",
                field_name,
                src_path,
                raw_tags,
            )
        return []
    valid = []
    for entry in raw_tags:
        if isinstance(entry, str) and entry:
            valid.append(entry)
        else:
            logger.warning(
                "Ignoring unsupported %s entry in %s: %r",
                field_name,
                src_path,
                entry,
            )
    return valid
