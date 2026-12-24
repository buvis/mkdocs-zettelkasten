from __future__ import annotations

from pathlib import Path, PurePosixPath
from types import SimpleNamespace
from typing import TYPE_CHECKING, cast
from unittest.mock import MagicMock

from mkdocs_zettelkasten.plugin.constants import MOC_ROLES
from mkdocs_zettelkasten.plugin.entities.zettel import (
    Zettel,
    ZettelMeta,
    ZettelRelationships,
)

if TYPE_CHECKING:
    from typing import Any

    from mkdocs_zettelkasten.plugin.entities.zettel import (
        LinkRef,
        SequenceRef,
        SequenceTreeNode,
        SuggestionRef,
    )


def _finish_zettel_mock(
    z: MagicMock,
    links: list[str] | None,
    link_snippets: dict[str, str] | None,
) -> MagicMock:
    zettel_id = z.id
    z.links = links if links is not None else []
    z.link_snippets = link_snippets if link_snippets is not None else {}
    z.info = SimpleNamespace(
        id=zettel_id,
        title=z.title,
        path=z.path,
        rel_path=z.rel_path,
        body=z.body,
        last_update_date=z.last_update_date,
        meta={},
        links=links if links is not None else [],
        link_snippets=link_snippets if link_snippets is not None else {},
        note_type=z.note_type,
        maturity=z.maturity,
        source=z.source,
        role=z.role,
        sequence_parent_id=z.sequence_parent_id,
        is_moc=z.is_moc,
    )
    z.rels = SimpleNamespace(
        backlinks=z.backlinks,
        moc_parents=z.moc_parents,
        unlinked_mentions=z.unlinked_mentions,
        suggested_links=z.suggested_links,
        sequence_parent=z.sequence_parent,
        sequence_children=z.sequence_children,
        sequence_breadcrumb=z.sequence_breadcrumb,
        sequence_tree=z.sequence_tree,
    )
    cast("Any", z).__hash__ = lambda _self: hash(zettel_id)
    cast("Any", z).__eq__ = lambda _self, other: getattr(other, "id", None) == zettel_id
    return z


def _make_zettel_mock(
    zettel_id: int,
    *,
    title: str = "Untitled",
    rel_path: str = "note.md",
    path: str | Path | PurePosixPath | None = None,
    note_type: str | None = None,
    maturity: str | None = None,
    links: list[str] | None = None,
    role: str | None = None,
    body: str = "",
    sequence_parent_id: int | None = None,
    source: str | None = None,
    backlinks: list[dict[str, str]] | None = None,
    moc_parents: list[dict[str, str]] | None = None,
    link_snippets: dict[str, str] | None = None,
    unlinked_mentions: list[dict[str, str]] | None = None,
    suggested_links: list[dict[str, str]] | None = None,
    sequence_parent: dict[str, str] | None = None,
    sequence_children: list[dict[str, str]] | None = None,
    sequence_breadcrumb: list[dict[str, str]] | None = None,
    sequence_tree: list[dict] | None = None,
    last_update_date: str = "",
) -> MagicMock:
    """Build a MagicMock zettel with all standard attributes."""
    z = MagicMock()
    z.id = zettel_id
    z.title = title
    z.rel_path = rel_path
    z.path = path if path is not None else PurePosixPath(rel_path)
    z.note_type = note_type
    z.maturity = maturity
    z.role = role
    z.is_moc = role in MOC_ROLES if role else False
    z.body = body
    z.sequence_parent_id = sequence_parent_id
    z.source = source
    z.backlinks = backlinks if backlinks is not None else []
    z.moc_parents = moc_parents if moc_parents is not None else []
    z.unlinked_mentions = unlinked_mentions if unlinked_mentions is not None else []
    z.suggested_links = suggested_links if suggested_links is not None else []
    z.sequence_parent = sequence_parent
    z.sequence_children = sequence_children if sequence_children is not None else []
    z.sequence_breadcrumb = (
        sequence_breadcrumb if sequence_breadcrumb is not None else []
    )
    z.sequence_tree = sequence_tree if sequence_tree is not None else []
    z.last_update_date = last_update_date
    return _finish_zettel_mock(z, links, link_snippets)


def _build_zettel(
    zettel_id: int,
    *,
    title: str = "Untitled",
    rel_path: str = "note.md",
    path: str | Path | PurePosixPath | None = None,
    note_type: str | None = None,
    maturity: str | None = None,
    links: list[str] | None = None,
    role: str | None = None,
    body: str = "",
    sequence_parent_id: int | None = None,
    source: str | None = None,
    backlinks: list[LinkRef] | None = None,
    moc_parents: list[LinkRef] | None = None,
    link_snippets: dict[str, str] | None = None,
    unlinked_mentions: list[LinkRef] | None = None,
    suggested_links: list[SuggestionRef] | None = None,
    sequence_parent: SequenceRef | None = None,
    sequence_children: list[SequenceRef] | None = None,
    sequence_breadcrumb: list[SequenceRef] | None = None,
    sequence_tree: list[SequenceTreeNode] | None = None,
    last_update_date: str = "",
    meta: dict | None = None,
) -> Zettel:
    """Build a real Zettel with all standard attributes."""
    info = ZettelMeta(
        id=zettel_id,
        title=title,
        path=Path(path) if path is not None else Path(rel_path),
        rel_path=rel_path,
        body=body,
        last_update_date=last_update_date,
        meta=meta if meta is not None else {},
        links=links if links is not None else [],
        link_snippets=link_snippets if link_snippets is not None else {},
        note_type=note_type,
        maturity=maturity,
        source=source,
        role=role,
        sequence_parent_id=sequence_parent_id,
    )
    rels = _build_rels(
        backlinks=backlinks,
        moc_parents=moc_parents,
        unlinked_mentions=unlinked_mentions,
        suggested_links=suggested_links,
        sequence_parent=sequence_parent,
        sequence_children=sequence_children,
        sequence_breadcrumb=sequence_breadcrumb,
        sequence_tree=sequence_tree,
    )
    return Zettel.from_parts(info, rels)


def _build_rels(
    *,
    backlinks: list[LinkRef] | None,
    moc_parents: list[LinkRef] | None,
    unlinked_mentions: list[LinkRef] | None,
    suggested_links: list[SuggestionRef] | None,
    sequence_parent: SequenceRef | None,
    sequence_children: list[SequenceRef] | None,
    sequence_breadcrumb: list[SequenceRef] | None,
    sequence_tree: list[SequenceTreeNode] | None,
) -> ZettelRelationships:
    """Build relationships, keeping the identity of any supplied collection."""
    return ZettelRelationships(
        backlinks=backlinks if backlinks is not None else [],
        moc_parents=moc_parents if moc_parents is not None else [],
        unlinked_mentions=unlinked_mentions if unlinked_mentions is not None else [],
        suggested_links=suggested_links if suggested_links is not None else [],
        sequence_parent=sequence_parent,
        sequence_children=sequence_children if sequence_children is not None else [],
        sequence_breadcrumb=(
            sequence_breadcrumb if sequence_breadcrumb is not None else []
        ),
        sequence_tree=sequence_tree if sequence_tree is not None else [],
    )
