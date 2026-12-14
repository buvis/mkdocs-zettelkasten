from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from mkdocs_zettelkasten.plugin.utils.tree_utils import build_tree_node

if TYPE_CHECKING:
    from collections.abc import Callable

    from mkdocs_zettelkasten.plugin.entities.zettel import (
        LinkRef,
        SequenceRef,
        SequenceTreeNode,
        SuggestionRef,
        Zettel,
    )
    from mkdocs_zettelkasten.plugin.pipeline_context import PipelineContext
    from mkdocs_zettelkasten.plugin.services.zettel_store import ZettelStore

logger = logging.getLogger(
    __name__.replace("mkdocs_zettelkasten.plugin.", "mkdocs.plugins.zettelkasten.")
)


def _find_snippet(source: Zettel, target: Zettel, file_suffix: str) -> str | None:
    candidates = [
        str(target.id),
        target.rel_path,
        target.rel_path.removesuffix(file_suffix),
    ]
    for key in candidates:
        if snippet := source.link_snippets.get(key):
            return snippet
    return None


def materialize_backlinks(
    zettel: Zettel,
    backlinks: dict[int, list[Zettel]],
    file_suffix: str,
    url_for: Callable[[str], str],
) -> None:
    source_zettels = backlinks.get(zettel.id, [])
    for source in source_zettels:
        snippet = _find_snippet(source, zettel, file_suffix)
        backlink: LinkRef = {
            "url": url_for(source.rel_path),
            "title": source.title,
            "snippet": snippet,
        }
        zettel.backlinks.append(backlink)
        if source.is_moc:
            zettel.moc_parents.append(backlink)

    if zettel.backlinks:
        logger.debug(
            "Materialized %d backlinks for %s",
            len(zettel.backlinks),
            zettel.rel_path,
        )


def _find_sequence_root(
    zettel_id: int,
    store: ZettelStore,
) -> int:
    current = zettel_id
    visited: set[int] = set()
    while True:
        visited.add(current)
        z = store.get_by_id(current)
        if not z or z.sequence_parent_id is None or z.sequence_parent_id in visited:
            return current
        current = z.sequence_parent_id


def _build_breadcrumb(
    zettel: Zettel,
    store: ZettelStore,
    url_for: Callable[[str], str],
) -> list[SequenceRef]:
    breadcrumb: list[SequenceRef] = []
    current_id = zettel.sequence_parent_id
    visited: set[int] = set()
    while current_id is not None and current_id not in visited:
        visited.add(current_id)
        ancestor = store.get_by_id(current_id)
        if not ancestor:
            break
        breadcrumb.append(
            {
                "url": url_for(ancestor.rel_path),
                "title": ancestor.title,
            }
        )
        current_id = ancestor.sequence_parent_id
    breadcrumb.reverse()
    return breadcrumb


def _build_sequence_tree(
    zettel: Zettel,
    sequence_children: dict[int, list[int]],
    store: ZettelStore,
    url_for: Callable[[str], str],
) -> list[SequenceTreeNode]:
    root_id = _find_sequence_root(zettel.id, store)
    current_id = zettel.id

    def _make_tree_node(z: Zettel, ch: list[SequenceTreeNode]) -> SequenceTreeNode:
        return {
            "url": url_for(z.rel_path),
            "title": z.title,
            "current": z.id == current_id,
            "children": ch,
        }

    tree_node = build_tree_node(
        root_id,
        sequence_children,
        store.get_by_id,
        _make_tree_node,
        visited=set(),
    )
    return [tree_node] if tree_node else []


def materialize_sequences(
    zettel: Zettel,
    sequence_children: dict[int, list[int]],
    store: ZettelStore,
    url_for: Callable[[str], str],
) -> None:
    if zettel.sequence_parent_id is not None:
        parent = store.get_by_id(zettel.sequence_parent_id)
        if parent:
            zettel.sequence_parent = {
                "url": url_for(parent.rel_path),
                "title": parent.title,
            }

    for child_id in sequence_children.get(zettel.id, []):
        child = store.get_by_id(child_id)
        if child:
            zettel.sequence_children.append(
                {
                    "url": url_for(child.rel_path),
                    "title": child.title,
                }
            )

    zettel.sequence_breadcrumb = _build_breadcrumb(zettel, store, url_for)

    if zettel.sequence_parent_id is not None or zettel.id in sequence_children:
        zettel.sequence_tree = _build_sequence_tree(
            zettel, sequence_children, store, url_for
        )

    logger.debug(
        "Sequence for %s: parent=%s, children=%d, depth=%d",
        zettel.rel_path,
        zettel.sequence_parent_id,
        len(zettel.sequence_children),
        len(zettel.sequence_breadcrumb),
    )


def materialize_unlinked_mentions(
    zettel: Zettel,
    unlinked_mentions: dict[int, list[tuple[int, str]]],
    store: ZettelStore,
    url_for: Callable[[str], str],
) -> None:
    for src_id, snippet in unlinked_mentions.get(zettel.id, []):
        source = store.get_by_id(src_id)
        if not source:
            continue
        zettel.unlinked_mentions.append(
            {
                "url": url_for(source.rel_path),
                "title": source.title,
                "snippet": snippet,
            }
        )

    if zettel.unlinked_mentions:
        logger.debug(
            "Materialized %d unlinked mentions for %s",
            len(zettel.unlinked_mentions),
            zettel.rel_path,
        )


def materialize_suggestions(
    zettel: Zettel,
    suggestions: dict[int, list[dict]],
    store: ZettelStore,
    url_for: Callable[[str], str],
) -> None:
    for sugg in suggestions.get(zettel.id, []):
        target = store.get_by_id(sugg["target_id"])
        if not target:
            continue
        entry: SuggestionRef = {
            "url": url_for(target.rel_path),
            "title": target.title,
            "reason": sugg["reason"],
            "confidence": f"{int(sugg['confidence'] * 100)}%",
        }
        zettel.suggested_links.append(entry)

    if zettel.suggested_links:
        logger.debug(
            "Materialized %d suggestions for %s",
            len(zettel.suggested_links),
            zettel.rel_path,
        )


class RelationshipMaterializer:
    @staticmethod
    def materialize_all(ctx: PipelineContext) -> None:
        store = ctx.store
        file_suffix = ctx.config.file_suffix
        url_for = ctx.url_for
        for zettel in store.zettels:
            materialize_backlinks(zettel, ctx.backlinks, file_suffix, url_for)
            materialize_sequences(zettel, ctx.sequence_children, store, url_for)
            materialize_unlinked_mentions(zettel, ctx.unlinked_mentions, store, url_for)
            materialize_suggestions(zettel, ctx.suggestions, store, url_for)
        logger.info("Materialized relationships for %d zettels", len(store.zettels))
