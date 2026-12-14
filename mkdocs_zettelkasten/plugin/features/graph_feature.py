from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from mkdocs.config.defaults import MkDocsConfig
    from mkdocs.structure.files import Files
    from mkdocs.structure.pages import Page

    from mkdocs_zettelkasten.plugin.config import ZettelkastenConfig
    from mkdocs_zettelkasten.plugin.pipeline_context import PipelineContext

from mkdocs_zettelkasten.plugin.services.graph_exporter import GraphExporter
from mkdocs_zettelkasten.plugin.utils.build_output import export_json


class GraphFeature:
    name = "graph"
    depends_on: tuple[str, ...] = ("backlinks",)
    extra_key: str | None = "graph_enabled"

    def __init__(self) -> None:
        self._exporter = GraphExporter()
        self._graph_data: dict[str, Any] = {}

    def is_enabled(self, config: ZettelkastenConfig) -> bool:
        return config.graph_enabled

    def compute(self, ctx: PipelineContext) -> None:
        self._graph_data = self._exporter.export(
            ctx.store,
            ctx.tags_metadata,
            ctx.backlinks,
            ctx.url_for,
        )

    def export(self, ctx: PipelineContext, files: Files, config: MkDocsConfig) -> None:
        export_json(ctx, "graph.json", self._graph_data, files, config)

    def adapt_page(self, page: Page, ctx: PipelineContext) -> None:
        pass
