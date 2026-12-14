from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

    from mkdocs.config.defaults import MkDocsConfig
    from mkdocs.structure.files import File, Files

    from mkdocs_zettelkasten.plugin.pipeline_context import PipelineContext


def add_generated_file_to_build(
    files: Files, filename: str, src_dir: str | Path, site_dir: str
) -> File:
    """Register a generated file from the build folder with the mkdocs build."""
    # deferred: avoid import-time mkdocs coupling
    from mkdocs.structure.files import File

    new_file = File(
        path=filename,
        src_dir=str(src_dir),
        dest_dir=site_dir,
        use_directory_urls=False,
    )
    files.append(new_file)
    return new_file


def export_json(
    ctx: PipelineContext, filename: str, data: Any, files: Files, config: MkDocsConfig
) -> None:
    """Write data as JSON into ctx.tags_folder and register it with the build."""
    content = json.dumps(data)
    (ctx.tags_folder / filename).write_text(content, encoding="utf-8")
    add_generated_file_to_build(files, filename, ctx.tags_folder, config["site_dir"])
