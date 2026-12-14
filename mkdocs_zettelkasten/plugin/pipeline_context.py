from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

    from mkdocs.config.defaults import MkDocsConfig
    from mkdocs.structure.files import Files

    from mkdocs_zettelkasten.plugin.config import ZettelkastenConfig
    from mkdocs_zettelkasten.plugin.entities.zettel import Zettel
    from mkdocs_zettelkasten.plugin.services.link_resolver import LinkMap
    from mkdocs_zettelkasten.plugin.services.zettel_store import ZettelStore

logger = logging.getLogger(
    __name__.replace("mkdocs_zettelkasten.plugin.", "mkdocs.plugins.zettelkasten.")
)


@dataclass
class PipelineContext:
    config: ZettelkastenConfig
    store: ZettelStore
    link_map: LinkMap
    invalid_files: list
    tags_metadata: list[dict[str, Any]]
    tags_folder: Path
    site_dir: str
    backlinks: dict[int, list[Zettel]] = field(default_factory=dict)
    unlinked_mentions: dict[int, list[tuple[int, str]]] = field(default_factory=dict)
    sequence_children: dict[int, list[int]] = field(default_factory=dict)
    suggestions: dict[int, list[dict]] = field(default_factory=dict)
    url_by_rel_path: dict[str, str] = field(default_factory=dict)

    def url_for(self, rel_path: str) -> str:
        """Site-relative URL (File.url) for a zettel's rel_path.

        Falls back to the old directory-URL derivation only if rel_path is
        absent from the map (never true for a zettel in the current build -
        the map is built from the same `files` the store was built from).
        """
        if rel_path in self.url_by_rel_path:
            return self.url_by_rel_path[rel_path]
        logger.warning(
            "No File.url for rel_path %s; falling back to directory-URL guess",
            rel_path,
        )
        return rel_path.removesuffix(self.config.file_suffix) + "/"


def export_json(
    ctx: PipelineContext,
    filename: str,
    data: Any,
    files: Files,
    config: MkDocsConfig,
) -> None:
    """Write JSON data to tags_folder and add to MkDocs build."""
    from mkdocs.structure.files import File

    path = ctx.tags_folder / filename
    path.write_text(json.dumps(data), encoding="utf-8")
    files.append(
        File(
            path=filename,
            src_dir=str(ctx.tags_folder),
            dest_dir=config["site_dir"],
            use_directory_urls=False,
        )
    )
