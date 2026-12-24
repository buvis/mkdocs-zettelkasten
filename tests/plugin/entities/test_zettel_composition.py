"""Tests for ZettelMeta, ZettelRelationships, and Zettel facade composition."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

import pytest

from mkdocs_zettelkasten.plugin.entities.zettel import (
    Zettel,
    ZettelMeta,
    ZettelRelationships,
)
from tests.plugin.conftest import _build_zettel

if TYPE_CHECKING:
    from mkdocs_zettelkasten.plugin.entities.zettel import (
        LinkRef,
        SequenceRef,
        SequenceTreeNode,
        SuggestionRef,
    )


@pytest.fixture
def sample_meta() -> ZettelMeta:
    return ZettelMeta(
        id=20240101120000,
        title="Test Note",
        path=Path("/tmp/test.md"),
        rel_path="test.md",
        body="Some body text",
        last_update_date="2024-01-01",
        meta={"id": 20240101120000, "title": "Test Note"},
        links=["other"],
        link_snippets={"other": "see <mark>other</mark>"},
        note_type="permanent",
        maturity="evergreen",
        role="moc",
    )


class TestZettelMeta:
    def test_fields_accessible(self, sample_meta: ZettelMeta) -> None:
        assert sample_meta.id == 20240101120000
        assert sample_meta.title == "Test Note"
        assert sample_meta.rel_path == "test.md"
        assert sample_meta.note_type == "permanent"
        assert sample_meta.maturity == "evergreen"

    def test_frozen_prevents_assignment(self, sample_meta: ZettelMeta) -> None:
        with pytest.raises(FrozenInstanceError):
            sample_meta.id = 99  # type: ignore[misc]

    def test_frozen_prevents_title_assignment(self, sample_meta: ZettelMeta) -> None:
        with pytest.raises(FrozenInstanceError):
            sample_meta.title = "Changed"  # type: ignore[misc]

    def test_is_moc_true(self, sample_meta: ZettelMeta) -> None:
        assert sample_meta.is_moc is True

    def test_is_moc_false(self) -> None:
        meta = ZettelMeta(
            id=1,
            title="t",
            path=Path("/tmp/t.md"),
            rel_path="t.md",
            body="",
            last_update_date="",
            meta={},
            links=[],
            link_snippets={},
            role=None,
        )
        assert meta.is_moc is False

    def test_optional_fields_default_none(self) -> None:
        meta = ZettelMeta(
            id=1,
            title="t",
            path=Path("/tmp/t.md"),
            rel_path="t.md",
            body="",
            last_update_date="",
            meta={},
            links=[],
            link_snippets={},
        )
        assert meta.note_type is None
        assert meta.maturity is None
        assert meta.source is None
        assert meta.role is None
        assert meta.sequence_parent_id is None


class TestZettelRelationships:
    def test_defaults_empty(self) -> None:
        rels = ZettelRelationships()
        assert rels.backlinks == []
        assert rels.moc_parents == []
        assert rels.unlinked_mentions == []
        assert rels.suggested_links == []
        assert rels.sequence_parent is None
        assert rels.sequence_children == []
        assert rels.sequence_breadcrumb == []
        assert rels.sequence_tree == []

    def test_mutable_list_append(self) -> None:
        rels = ZettelRelationships()
        rels.backlinks.append({"url": "a/", "title": "A", "snippet": None})
        assert len(rels.backlinks) == 1

    def test_sequence_parent_assignable(self) -> None:
        rels = ZettelRelationships()
        rels.sequence_parent = {"url": "p/", "title": "Parent"}
        assert rels.sequence_parent is not None


class TestZettelFacade:
    def test_from_parts(self, sample_meta: ZettelMeta) -> None:
        zettel = Zettel.from_parts(sample_meta)
        assert zettel.id == sample_meta.id
        assert zettel.info.title == sample_meta.title
        assert zettel.backlinks == []
        assert zettel.is_moc is True

    def test_from_parts_with_rels(self, sample_meta: ZettelMeta) -> None:
        rels = ZettelRelationships(
            backlinks=[{"url": "a/", "title": "A", "snippet": None}],
        )
        zettel = Zettel.from_parts(sample_meta, rels)
        assert len(zettel.backlinks) == 1

    def test_meta_properties_read_only(self, sample_meta: ZettelMeta) -> None:
        zettel = Zettel.from_parts(sample_meta)
        with pytest.raises(AttributeError):
            zettel.id = 99  # type: ignore[misc]
        with pytest.raises(AttributeError):
            zettel.maturity = "Changed"  # type: ignore[misc]

    def test_relationship_properties_writable(self, sample_meta: ZettelMeta) -> None:
        zettel = Zettel.from_parts(sample_meta)

        # List mutation via append
        zettel.backlinks.append({"url": "b/", "title": "B", "snippet": None})
        assert len(zettel.backlinks) == 1

        # Direct assignment via rels
        zettel.rels.sequence_parent = {"url": "p/", "title": "P"}
        assert zettel.rels.sequence_parent is not None

        # List reassignment via rels
        zettel.rels.sequence_children = [{"url": "c/", "title": "C"}]
        assert len(zettel.sequence_children) == 1

    def test_hash_and_equality(self, sample_meta: ZettelMeta) -> None:
        z1 = Zettel.from_parts(sample_meta)
        z2 = Zettel.from_parts(sample_meta)
        assert z1 == z2
        assert hash(z1) == hash(z2)

    def test_internal_meta_accessible(self, sample_meta: ZettelMeta) -> None:
        zettel = Zettel.from_parts(sample_meta)
        assert zettel._meta is sample_meta
        assert isinstance(zettel._rels, ZettelRelationships)

    def test_info_is_the_zettel_meta_instance(self, sample_meta: ZettelMeta) -> None:
        zettel = Zettel.from_parts(sample_meta)
        assert zettel.info is sample_meta

    def test_rels_is_the_zettel_relationships_instance(
        self, sample_meta: ZettelMeta
    ) -> None:
        rels = ZettelRelationships(
            backlinks=[{"url": "a/", "title": "A", "snippet": None}],
        )
        zettel = Zettel.from_parts(sample_meta, rels)
        assert zettel.rels is rels

    def test_meta_property_still_the_frontmatter_dict(
        self, sample_meta: ZettelMeta
    ) -> None:
        zettel = Zettel.from_parts(sample_meta)
        assert zettel.meta is sample_meta.meta

    def test_zettel_flat_properties_are_the_template_contract(self) -> None:
        expected = {
            "id",
            "meta",
            "info",
            "rels",
            "is_moc",
            "note_type",
            "maturity",
            "links",
            "last_update_date",
            "backlinks",
            "unlinked_mentions",
            "suggested_links",
            "moc_parents",
            "sequence_breadcrumb",
            "sequence_children",
            "sequence_tree",
        }
        actual = {
            name for name in dir(Zettel) if isinstance(getattr(Zettel, name), property)
        }
        assert actual == expected
        for name in expected:
            assert getattr(Zettel, name).fset is None


def test_build_zettel_returns_populated_real_zettel() -> None:
    links = ["target"]
    link_snippets = {"target": "see <mark>target</mark>"}
    meta = {"tags": ["a"]}
    backlinks: list[LinkRef] = [{"url": "back/", "title": "Back", "snippet": None}]
    moc_parents: list[LinkRef] = [{"url": "moc/", "title": "Moc", "snippet": None}]
    unlinked_mentions: list[LinkRef] = [
        {"url": "mention/", "title": "Mention", "snippet": "text"}
    ]
    suggested_links: list[SuggestionRef] = [
        {
            "url": "suggest/",
            "title": "Suggest",
            "reason": "shared tag",
            "confidence": "high",
        }
    ]
    sequence_parent: SequenceRef = {"url": "parent/", "title": "Parent"}
    sequence_children: list[SequenceRef] = [{"url": "child/", "title": "Child"}]
    sequence_breadcrumb: list[SequenceRef] = [{"url": "crumb/", "title": "Crumb"}]
    sequence_tree: list[SequenceTreeNode] = [
        {"url": "tree/", "title": "Tree", "current": True, "children": []}
    ]

    zettel = _build_zettel(
        7,
        title="Built",
        rel_path="dir/built.md",
        path="/vault/built.md",
        note_type="permanent",
        maturity="evergreen",
        links=links,
        role="moc",
        body="Body",
        sequence_parent_id=3,
        source="book",
        backlinks=backlinks,
        moc_parents=moc_parents,
        link_snippets=link_snippets,
        unlinked_mentions=unlinked_mentions,
        suggested_links=suggested_links,
        sequence_parent=sequence_parent,
        sequence_children=sequence_children,
        sequence_breadcrumb=sequence_breadcrumb,
        sequence_tree=sequence_tree,
        last_update_date="2024-02-03",
        meta=meta,
    )

    assert type(zettel) is Zettel
    assert zettel.info.id == 7
    assert zettel.info.title == "Built"
    assert zettel.info.rel_path == "dir/built.md"
    assert isinstance(zettel.info.path, Path)
    assert zettel.info.path == Path("/vault/built.md")
    assert zettel.info.note_type == "permanent"
    assert zettel.info.maturity == "evergreen"
    assert zettel.info.role == "moc"
    assert zettel.info.body == "Body"
    assert zettel.info.sequence_parent_id == 3
    assert zettel.info.source == "book"
    assert zettel.info.last_update_date == "2024-02-03"
    for actual, supplied in (
        (zettel.info.links, links),
        (zettel.info.link_snippets, link_snippets),
        (zettel.info.meta, meta),
        (zettel.rels.backlinks, backlinks),
        (zettel.rels.moc_parents, moc_parents),
        (zettel.rels.unlinked_mentions, unlinked_mentions),
        (zettel.rels.suggested_links, suggested_links),
        (zettel.rels.sequence_parent, sequence_parent),
        (zettel.rels.sequence_children, sequence_children),
        (zettel.rels.sequence_breadcrumb, sequence_breadcrumb),
        (zettel.rels.sequence_tree, sequence_tree),
    ):
        assert actual is supplied

    empty_links: list[str] = []
    empty_snippets: dict[str, str] = {}
    empty_meta: dict = {}
    empty_backlinks: list[LinkRef] = []
    empty_moc_parents: list[LinkRef] = []
    empty_mentions: list[LinkRef] = []
    empty_suggestions: list[SuggestionRef] = []
    empty_children: list[SequenceRef] = []
    empty_breadcrumb: list[SequenceRef] = []
    empty_tree: list[SequenceTreeNode] = []

    empty = _build_zettel(
        8,
        path=PurePosixPath("posix/note.md"),
        links=empty_links,
        link_snippets=empty_snippets,
        meta=empty_meta,
        backlinks=empty_backlinks,
        moc_parents=empty_moc_parents,
        unlinked_mentions=empty_mentions,
        suggested_links=empty_suggestions,
        sequence_children=empty_children,
        sequence_breadcrumb=empty_breadcrumb,
        sequence_tree=empty_tree,
    )

    assert isinstance(empty.info.path, Path)
    assert empty.info.path == Path("posix/note.md")
    for actual, supplied in (
        (empty.info.links, empty_links),
        (empty.info.link_snippets, empty_snippets),
        (empty.info.meta, empty_meta),
        (empty.rels.backlinks, empty_backlinks),
        (empty.rels.moc_parents, empty_moc_parents),
        (empty.rels.unlinked_mentions, empty_mentions),
        (empty.rels.suggested_links, empty_suggestions),
        (empty.rels.sequence_children, empty_children),
        (empty.rels.sequence_breadcrumb, empty_breadcrumb),
        (empty.rels.sequence_tree, empty_tree),
    ):
        assert actual is supplied

    first = _build_zettel(9, rel_path="dir/default.md")
    second = _build_zettel(10)

    assert isinstance(first.info.path, Path)
    assert first.info.path == Path("dir/default.md")
    for name in ("links", "link_snippets", "meta"):
        assert not getattr(first.info, name)
        assert getattr(first.info, name) is not getattr(second.info, name)
    for name in (
        "backlinks",
        "moc_parents",
        "unlinked_mentions",
        "suggested_links",
        "sequence_children",
        "sequence_breadcrumb",
        "sequence_tree",
    ):
        assert getattr(first.rels, name) == []
        assert getattr(first.rels, name) is not getattr(second.rels, name)
