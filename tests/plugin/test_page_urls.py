from __future__ import annotations

import html
import io
import json
import re
from typing import TYPE_CHECKING, Any, cast
from urllib.parse import unquote, urljoin

import pytest
from mkdocs.commands.build import build
from mkdocs.config import load_config

from mkdocs_zettelkasten.plugin.services.graph_exporter import GraphExporter
from mkdocs_zettelkasten.plugin.services.preview_exporter import PreviewExporter
from mkdocs_zettelkasten.plugin.services.zettel_store import ZettelStore

if TYPE_CHECKING:
    from pathlib import Path

    from mkdocs.config.defaults import MkDocsConfig

    from mkdocs_zettelkasten.plugin.plugin import ZettelkastenPlugin

_SITE_URL = "https://example.com/sub/"
# Base used to resolve relative hrefs when no canonical site URL is set.
_FAKE_BASE = "http://relative.invalid/"

_ROOT_INDEX = """---
id: 20261201000001
date: 2026-12-01
title: Home
---

# Home

Nested wiki: [[notes/nested|Nested Wiki]]

Nested fragment: [[notes/nested#deep-section|Nested Fragment]]

Nested md: [Nested Md](notes/nested.md)

Notes index: [[notes/index|Notes Index Link]]

Colliding: [[foo.tpl|Root Colliding]]

Jump: [Jump](#home-section)

![[foo.tpl]]

## Home Section

Home section text.
"""

_NOTES_INDEX = """---
id: 20261201000002
date: 2026-12-01
title: Notes Index
---

# Notes Index

INDEX-BODY-MARKER

Sibling: [[notes/nested|Sibling Nested]]

Sibling fragment: [Sibling Fragment](notes/nested.md#deep-section)

Colliding: [[foo.tpl|Index Colliding]]

![[notes/nested|<script>alert(1)</script>]]
"""

_NESTED = """---
id: 20261201000003
date: 2026-12-01
title: Nested Note
---

# Nested Note

NESTED-BODY-MARKER

## Deep Section

Deep text.
"""

_COLLIDING_NOTE = """---
id: 20261201000004
date: 2026-12-01
title: Colliding Note
---

# Colliding Note

COLLIDING-BODY-MARKER
"""

_ASSET_BODY = "template asset body\n"


def _write_fixture(docs_dir: Path) -> None:
    (docs_dir / "notes").mkdir(parents=True)
    (docs_dir / "index.md").write_text(_ROOT_INDEX)
    (docs_dir / "notes" / "index.md").write_text(_NOTES_INDEX)
    (docs_dir / "notes" / "nested.md").write_text(_NESTED)
    (docs_dir / "foo.tpl").write_text(_ASSET_BODY)
    (docs_dir / "foo.tpl.md").write_text(_COLLIDING_NOTE)


def _build_config(
    tmp_path: Path,
    *,
    use_directory_urls: bool,
    site_url: str | None,
    theme: str = "mkdocs",
) -> MkDocsConfig:
    site_url_line = f"site_url: {site_url}\n" if site_url else ""
    yaml_text = f"""
site_name: fixture
{site_url_line}docs_dir: {tmp_path / "docs"}
site_dir: {tmp_path / "site"}
use_directory_urls: {"true" if use_directory_urls else "false"}
strict: true
theme:
  name: {theme}
plugins:
  - zettelkasten
"""
    return load_config(
        config_file=io.StringIO(yaml_text),
        config_file_path=str(tmp_path / "mkdocs.yml"),
    )


def _page_url(rel: str, *, use_directory_urls: bool) -> str:
    """Expected site-relative URL of a source page in this fixture."""
    stem = rel.removesuffix(".md")
    if stem == "foo.tpl":
        # The 00035 collision fallback flattens this page even with directory URLs.
        return "foo.tpl.html"
    if stem == "index" or stem.endswith("/index"):
        base = stem.removesuffix("index")
        return base if use_directory_urls else base + "index.html"
    return stem + "/" if use_directory_urls else stem + ".html"


def _output_path(site_dir: Path, url: str) -> Path:
    if url == "" or url.endswith("/"):
        return site_dir / url / "index.html"
    return site_dir / url


def _href_for_label(page_html: str, label: str) -> str:
    m = re.search(r'<a href="([^"]*)"[^>]*>' + re.escape(label) + r"</a>", page_html)
    assert m is not None, f"link labelled {label!r} not found"
    return html.unescape(m.group(1))


def _embed_header_href(page_html: str) -> str:
    m = re.search(r'<div class="zettel-embed-header"><a href="([^"]*)">', page_html)
    assert m is not None, "embed header not found"
    return html.unescape(m.group(1))


def _resolve(href: str, source_url: str, site_url: str | None) -> tuple[str, str]:
    """Resolve an href as a browser would; return (site-relative url, fragment)."""
    base = site_url or _FAKE_BASE
    full = urljoin(base + source_url, href)
    path, _, fragment = full.partition("#")
    assert path.startswith(base), f"{href!r} escapes the site ({full!r})"
    return unquote(path[len(base) :]), fragment


def test_strict_build_resolves_percent_encoded_link_to_file_with_reserved_character(
    tmp_path: Path,
) -> None:
    """Regression for R8: a real strict build must resolve the %3F-encoded
    href to the actual file on disk, not just produce the encoded string."""
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    (docs_dir / "a?b.md").write_text(
        "---\nid: 20261201000099\ndate: 2026-12-01\ntitle: Reserved Char Note\n"
        "---\n\nRESERVED-CHAR-BODY-MARKER\n"
    )
    (docs_dir / "index.md").write_text(
        "---\nid: 20261201000098\ndate: 2026-12-01\ntitle: Home\n---\n\n"
        "[Link](a?b.md)\n"
    )
    config = _build_config(tmp_path, use_directory_urls=False, site_url=None)
    build(config)
    site_dir = tmp_path / "site"
    page_html = (site_dir / "index.html").read_text()
    href = _href_for_label(page_html, "Link")
    assert "%3F" in href
    resolved, _ = _resolve(href, "index.html", None)
    assert resolved == "a?b.html"
    assert "RESERVED-CHAR-BODY-MARKER" in (site_dir / resolved).read_text()


_CONFIGS = [
    pytest.param((True, _SITE_URL), id="dir-urls-site-url"),
    pytest.param((True, None), id="dir-urls-no-site-url"),
    pytest.param((False, _SITE_URL), id="flat-urls-site-url"),
    pytest.param((False, None), id="flat-urls-no-site-url"),
]

# (source page, link label, target page, fragment)
_LINKS = [
    ("index.md", "Nested Wiki", "notes/nested.md", ""),
    ("index.md", "Nested Fragment", "notes/nested.md", "deep-section"),
    ("index.md", "Nested Md", "notes/nested.md", ""),
    ("index.md", "Notes Index Link", "notes/index.md", ""),
    ("index.md", "Root Colliding", "foo.tpl.md", ""),
    ("notes/index.md", "Sibling Nested", "notes/nested.md", ""),
    ("notes/index.md", "Sibling Fragment", "notes/nested.md", "deep-section"),
    ("notes/index.md", "Index Colliding", "foo.tpl.md", ""),
]

# (source page, embedded target page)
_EMBEDS = [
    ("index.md", "foo.tpl.md"),
    ("notes/index.md", "notes/nested.md"),
]

_MARKERS = {
    "notes/nested.md": "NESTED-BODY-MARKER",
    "notes/index.md": "INDEX-BODY-MARKER",
    "foo.tpl.md": "COLLIDING-BODY-MARKER",
}


@pytest.fixture
def built_site(
    request: pytest.FixtureRequest, tmp_path: Path
) -> tuple[MkDocsConfig, Path, bool, str | None]:
    use_directory_urls, site_url = request.param
    _write_fixture(tmp_path / "docs")
    config = _build_config(
        tmp_path, use_directory_urls=use_directory_urls, site_url=site_url
    )
    build(config)
    return config, tmp_path / "site", use_directory_urls, site_url


def _read_page(site_dir: Path, rel: str, *, use_directory_urls: bool) -> str:
    url = _page_url(rel, use_directory_urls=use_directory_urls)
    return _output_path(site_dir, url).read_text()


def _assert_reaches(
    built_site: tuple[MkDocsConfig, Path, bool, str | None],
    href: str,
    source: str,
    target: str,
    fragment: str,
) -> None:
    _, site_dir, use_directory_urls, site_url = built_site
    source_url = _page_url(source, use_directory_urls=use_directory_urls)
    resolved, got_fragment = _resolve(href, source_url, site_url)
    expected = _page_url(target, use_directory_urls=use_directory_urls)
    assert resolved == expected, f"{href!r} from {source} -> {resolved!r}"
    assert got_fragment == fragment, f"{href!r} from {source}"
    assert _MARKERS[target] in _output_path(site_dir, resolved).read_text()


@pytest.mark.parametrize("built_site", _CONFIGS, indirect=True)
class TestPageRenderingUsesResolvedUrls:
    def test_page_rendering_inline_links_reach_intended_page(
        self, built_site: tuple[MkDocsConfig, Path, bool, str | None]
    ) -> None:
        _, site_dir, use_directory_urls, _ = built_site
        for source, label, target, fragment in _LINKS:
            page_html = _read_page(
                site_dir, source, use_directory_urls=use_directory_urls
            )
            href = _href_for_label(page_html, label)
            _assert_reaches(built_site, href, source, target, fragment)

    def test_page_rendering_embed_header_reaches_intended_page(
        self, built_site: tuple[MkDocsConfig, Path, bool, str | None]
    ) -> None:
        _, site_dir, use_directory_urls, _ = built_site
        for source, target in _EMBEDS:
            page_html = _read_page(
                site_dir, source, use_directory_urls=use_directory_urls
            )
            href = _embed_header_href(page_html)
            _assert_reaches(built_site, href, source, target, "")

    def test_page_rendering_embed_header_escapes_html(
        self, built_site: tuple[MkDocsConfig, Path, bool, str | None]
    ) -> None:
        _, site_dir, use_directory_urls, _ = built_site
        page_html = _read_page(
            site_dir, "notes/index.md", use_directory_urls=use_directory_urls
        )
        assert "<script>alert(1)</script>" not in page_html
        assert ">&lt;script&gt;alert(1)&lt;/script&gt;</a></div>" in page_html

    def test_page_rendering_same_page_anchor_left_unchanged(
        self, built_site: tuple[MkDocsConfig, Path, bool, str | None]
    ) -> None:
        _, site_dir, use_directory_urls, _ = built_site
        page_html = _read_page(
            site_dir, "index.md", use_directory_urls=use_directory_urls
        )
        assert _href_for_label(page_html, "Jump") == "#home-section"

    def test_page_rendering_context_maps_rel_path_to_file_url(
        self, built_site: tuple[MkDocsConfig, Path, bool, str | None]
    ) -> None:
        config, _, use_directory_urls, _ = built_site
        plugin = cast("ZettelkastenPlugin", config.plugins["zettelkasten"])
        ctx = plugin._ctx
        assert ctx is not None
        for rel in ("notes/nested.md", "notes/index.md", "foo.tpl.md"):
            expected = _page_url(rel, use_directory_urls=use_directory_urls)
            assert ctx.url_by_rel_path[rel] == expected
            assert ctx.url_for(rel) == expected
        assert ctx.url_for("missing/note.md") == "missing/note/"


_REF_SOURCE = """---
id: 20261201000005
date: 2026-12-01
title: Ref Source
---

# Ref Source

Body.

---
- source:: [[notes/nested|Ref Nested]]
- see:: [[foo.tpl|Ref Colliding]]
"""


@pytest.mark.parametrize("config_case", _CONFIGS)
def test_references_section_links_reach_intended_page(
    config_case: tuple[bool, str | None], tmp_path: Path
) -> None:
    """The References section is rendered apart from the page body. Its links must
    still reach the target page, also when site_url is not set."""
    use_directory_urls, site_url = config_case
    docs_dir = tmp_path / "docs"
    _write_fixture(docs_dir)
    (docs_dir / "notes" / "refs.md").write_text(_REF_SOURCE)
    config = _build_config(
        tmp_path,
        use_directory_urls=use_directory_urls,
        site_url=site_url,
        theme="zettelkasten",
    )
    build(config)
    built = (config, tmp_path / "site", use_directory_urls, site_url)
    page_html = _read_page(
        tmp_path / "site", "notes/refs.md", use_directory_urls=use_directory_urls
    )
    refs_html = page_html.split('<div class="file-ref-section">', 1)[1]
    for label, target in (
        ("Ref Nested", "notes/nested.md"),
        ("Ref Colliding", "foo.tpl.md"),
    ):
        href = _href_for_label(refs_html, label)
        _assert_reaches(built, href, "notes/refs.md", target, "")


# Relationship fixture: foo.tpl.md is flattened to foo.tpl.html by the 00035
# collision fallback. It is a MOC that links to target (which the non-MOC home
# page also links), is the root of the sequence foo -> child -> grandchild,
# mentions quiet's title without a link, and shares tags with plain and extra.
_REL_HOME = """---
id: 20261201000001
date: 2026-12-01
title: Home
---

# Home

See [[foo.tpl|Colliding]], [[notes/plain|Plain]] and [[notes/target|Target]].
"""

_REL_COLLIDING = """---
id: 20261201000004
date: 2026-12-01
title: Colliding Note
role: moc
tags:
  - alpha
  - beta
---

# Colliding Note

COLLIDING-BODY-MARKER links [[notes/target|Target]].

We talk about Quiet Subject here.
"""


def _rel_note(zid: int, title: str, extra: str = "") -> str:
    return f"---\nid: {zid}\ndate: 2026-12-01\ntitle: {title}\n{extra}---\n\nbody\n"


_REL_FILES = {
    "index.md": _REL_HOME,
    "foo.tpl": _ASSET_BODY,
    "foo.tpl.md": _REL_COLLIDING,
    "notes/target.md": _rel_note(20261201000005, "Target Note"),
    "notes/child.md": _rel_note(
        20261201000006, "Child Note", "sequence: 20261201000004\n"
    ),
    "notes/quiet.md": _rel_note(20261201000007, "Quiet Subject"),
    "notes/plain.md": _rel_note(
        20261201000008, "Plain Note", "tags:\n  - alpha\n  - beta\n"
    ),
    "notes/grandchild.md": _rel_note(
        20261201000009, "Grandchild Note", "sequence: 20261201000006\n"
    ),
    "notes/extra.md": _rel_note(
        20261201000010, "Extra Note", "tags:\n  - alpha\n  - beta\n"
    ),
}

_REL_IDS = {
    "index.md": 20261201000001,
    "foo.tpl.md": 20261201000004,
    "notes/target.md": 20261201000005,
    "notes/child.md": 20261201000006,
    "notes/quiet.md": 20261201000007,
    "notes/plain.md": 20261201000008,
    "notes/grandchild.md": 20261201000009,
    "notes/extra.md": 20261201000010,
}

# Notes sharing the tags alpha and beta, so each is suggested the other two.
_TAGGED = ("foo.tpl.md", "notes/plain.md", "notes/extra.md")


def _build_relationship_site(
    tmp_path: Path, *, use_directory_urls: bool, site_url: str | None
) -> MkDocsConfig:
    for rel, text in _REL_FILES.items():
        path = tmp_path / "docs" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    site_url_line = f"site_url: {site_url}\n" if site_url else ""
    yaml_text = f"""
site_name: fixture
{site_url_line}docs_dir: {tmp_path / "docs"}
site_dir: {tmp_path / "site"}
use_directory_urls: {"true" if use_directory_urls else "false"}
strict: true
theme:
  name: mkdocs
plugins:
  - zettelkasten:
      graph_enabled: true
      preview_enabled: true
      suggestions_enabled: true
"""
    config = load_config(
        config_file=io.StringIO(yaml_text),
        config_file_path=str(tmp_path / "mkdocs.yml"),
    )
    build(config)
    return config


@pytest.fixture
def relationship_site(
    request: pytest.FixtureRequest, tmp_path: Path
) -> tuple[Any, Path, bool]:
    use_directory_urls, site_url = request.param
    config = _build_relationship_site(
        tmp_path, use_directory_urls=use_directory_urls, site_url=site_url
    )
    plugin = cast("ZettelkastenPlugin", config.plugins["zettelkasten"])
    ctx = plugin._ctx
    assert ctx is not None
    return ctx, tmp_path / "site", use_directory_urls


def _zettel(ctx: Any, rel: str) -> Any:
    matches = [z for z in ctx.store.zettels if z.info.rel_path == rel]
    assert len(matches) == 1, f"zettel {rel} not in store"
    return matches[0]


def _urls(refs: list[dict]) -> list[str]:
    return [ref["url"] for ref in refs]


def _expected(ctx: Any, rel: str, *, use_directory_urls: bool) -> str:
    # MkDocs File.url spells the site root page as "./".
    url = _page_url(rel, use_directory_urls=use_directory_urls) or "./"
    assert ctx.url_for(rel) == url, f"ctx.url_for({rel!r}) disagrees with page"
    return url


def _read_json(site_dir: Path, name: str) -> Any:
    return json.loads((site_dir / name).read_text())


def _tree_shape(nodes: list[dict]) -> list[tuple[str, bool, list]]:
    return [(n["url"], n["current"], _tree_shape(n["children"])) for n in nodes]


@pytest.mark.parametrize("relationship_site", _CONFIGS, indirect=True)
class TestRelationshipRoutesUseResolvedUrls:
    def test_relationship_routes_backlinks_reach_flattened_source_page(
        self, relationship_site: tuple[Any, Path, bool]
    ) -> None:
        ctx, site_dir, udu = relationship_site
        foo = _expected(ctx, "foo.tpl.md", use_directory_urls=udu)
        home = _expected(ctx, "index.md", use_directory_urls=udu)
        assert foo == "foo.tpl.html"
        backlinks = _zettel(ctx, "notes/target.md").backlinks
        # Each backlink names its source note and carries a link snippet.
        assert {ref["title"]: ref["url"] for ref in backlinks} == {
            "Colliding Note": foo,
            "Home": home,
        }
        assert all(ref["snippet"] for ref in backlinks)
        from_foo = [ref for ref in backlinks if ref["url"] == foo]
        assert "COLLIDING-BODY-MARKER" in from_foo[0]["snippet"]
        assert "COLLIDING-BODY-MARKER" in _output_path(site_dir, foo).read_text()
        # Unrelated, non-colliding sources keep their ordinary URL.
        assert _urls(_zettel(ctx, "notes/plain.md").backlinks) == [home]
        assert _urls(_zettel(ctx, "foo.tpl.md").backlinks) == [home]
        assert _output_path(site_dir, home).exists()

    def test_relationship_routes_moc_parents_only_from_moc_sources(
        self, relationship_site: tuple[Any, Path, bool]
    ) -> None:
        ctx, _, udu = relationship_site
        foo = _expected(ctx, "foo.tpl.md", use_directory_urls=udu)
        home = _expected(ctx, "index.md", use_directory_urls=udu)
        target = _zettel(ctx, "notes/target.md")
        # target is backlinked by the MOC foo.tpl.md and the non-MOC home page.
        assert sorted(_urls(target.backlinks)) == sorted([foo, home])
        assert _urls(target.moc_parents) == [foo]
        # plain is backlinked only by the non-MOC home page.
        assert _zettel(ctx, "notes/plain.md").moc_parents == []

    def test_relationship_routes_sequence_links_use_page_urls(
        self, relationship_site: tuple[Any, Path, bool]
    ) -> None:
        ctx, _, udu = relationship_site
        rels = ("foo.tpl.md", "notes/child.md", "notes/grandchild.md")
        foo, child_url, grand_url = (
            _expected(ctx, rel, use_directory_urls=udu) for rel in rels
        )
        parent, child, grand = (_zettel(ctx, rel) for rel in rels)
        assert child.rels.sequence_parent["url"] == foo
        assert grand.rels.sequence_parent["url"] == child_url
        # Breadcrumbs list every ancestor, root first.
        assert _urls(child.sequence_breadcrumb) == [foo]
        assert _urls(grand.sequence_breadcrumb) == [foo, child_url]
        assert _urls(parent.sequence_children) == [child_url]
        assert _urls(child.sequence_children) == [grand_url]
        # Every tree node uses the page URL; only the owner's node is current.
        for owner in (parent, child, grand):
            assert _tree_shape(owner.sequence_tree) == [
                (
                    foo,
                    owner is parent,
                    [(child_url, owner is child, [(grand_url, owner is grand, [])])],
                )
            ], owner.info.rel_path
        assert _zettel(ctx, "notes/plain.md").rels.sequence_parent is None

    def test_relationship_routes_unlinked_mentions_use_source_page_url(
        self, relationship_site: tuple[Any, Path, bool]
    ) -> None:
        ctx, _, udu = relationship_site
        foo = _expected(ctx, "foo.tpl.md", use_directory_urls=udu)
        mentions = _zettel(ctx, "notes/quiet.md").unlinked_mentions
        # The mention names the mentioning note, not the mentioned one.
        assert [(m["title"], m["url"]) for m in mentions] == [("Colliding Note", foo)]
        assert "Quiet Subject" in mentions[0]["snippet"]
        assert _zettel(ctx, "notes/target.md").unlinked_mentions == []

    def test_relationship_routes_suggested_links_use_target_page_url(
        self, relationship_site: tuple[Any, Path, bool]
    ) -> None:
        ctx, _, udu = relationship_site
        urls = {rel: _expected(ctx, rel, use_directory_urls=udu) for rel in _TAGGED}
        for rel in _TAGGED:
            got = sorted(_urls(_zettel(ctx, rel).suggested_links))
            assert got == sorted(urls[other] for other in _TAGGED if other != rel)

    def test_relationship_routes_graph_json_nodes_use_page_urls(
        self, relationship_site: tuple[Any, Path, bool]
    ) -> None:
        ctx, site_dir, udu = relationship_site
        graph = _read_json(site_dir, "graph.json")
        ids = {rel: str(zid) for rel, zid in _REL_IDS.items()}
        # Backlink edges run linker -> linked; sequence edges child -> parent.
        assert {(e["source"], e["target"]) for e in graph["edges"]} == {
            (ids["index.md"], ids["foo.tpl.md"]),
            (ids["index.md"], ids["notes/plain.md"]),
            (ids["index.md"], ids["notes/target.md"]),
            (ids["foo.tpl.md"], ids["notes/target.md"]),
            (ids["notes/child.md"], ids["foo.tpl.md"]),
            (ids["notes/grandchild.md"], ids["notes/child.md"]),
        }
        degree = {node["id"]: node["degree"] for node in graph["nodes"]}
        assert degree[ids["foo.tpl.md"]] == 3
        assert degree[ids["notes/target.md"]] == 2
        assert degree[ids["notes/quiet.md"]] == 0
        nodes = graph["nodes"]
        got = {node["id"]: node["url"] for node in nodes}
        expected = {
            str(zid): _expected(ctx, rel, use_directory_urls=udu)
            for rel, zid in _REL_IDS.items()
        }
        assert got == expected

    def test_relationship_routes_preview_json_entries_use_page_urls(
        self, relationship_site: tuple[Any, Path, bool]
    ) -> None:
        ctx, site_dir, udu = relationship_site
        previews = _read_json(site_dir, "previews.json")
        got = {zid: entry["url"] for zid, entry in previews.items()}
        expected = {
            str(zid): _expected(ctx, rel, use_directory_urls=udu)
            for rel, zid in _REL_IDS.items()
        }
        assert got == expected

    def test_relationship_routes_suggestions_json_target_urls_use_page_urls(
        self, relationship_site: tuple[Any, Path, bool]
    ) -> None:
        ctx, site_dir, udu = relationship_site
        suggestions = _read_json(site_dir, "suggestions.json")
        got = {
            zid: sorted((s["target_id"], s["target_url"]) for s in entries)
            for zid, entries in suggestions.items()
        }
        routes = {
            rel: (str(_REL_IDS[rel]), _expected(ctx, rel, use_directory_urls=udu))
            for rel in _TAGGED
        }
        assert got == {
            str(_REL_IDS[rel]): sorted(routes[o] for o in _TAGGED if o != rel)
            for rel in _TAGGED
        }


@pytest.fixture
def relationship_ctx(tmp_path: Path) -> Any:
    config = _build_relationship_site(tmp_path, use_directory_urls=True, site_url=None)
    return cast("ZettelkastenPlugin", config.plugins["zettelkasten"])._ctx


def _fake_routes(ctx: Any, prefix: str) -> dict[str, str]:
    return {z.info.rel_path: f"{prefix}/{z.id}.page" for z in ctx.store.zettels}


class TestRelationshipRoutesExportersUseUrlFor:
    @pytest.mark.parametrize("prefix", ["route-a", "route-b"])
    def test_relationship_routes_graph_exporter_uses_passed_url_for(
        self, relationship_ctx: Any, prefix: str
    ) -> None:
        ctx = relationship_ctx
        routes = _fake_routes(ctx, prefix)
        data = GraphExporter().export(
            ctx.store, ctx.tags_metadata, ctx.backlinks, routes.__getitem__
        )
        got = {node["id"]: node["url"] for node in data["nodes"]}
        assert got == {str(z.id): routes[z.info.rel_path] for z in ctx.store.zettels}

    @pytest.mark.parametrize("prefix", ["route-a", "route-b"])
    def test_relationship_routes_preview_exporter_uses_passed_url_for(
        self, relationship_ctx: Any, prefix: str
    ) -> None:
        ctx = relationship_ctx
        routes = _fake_routes(ctx, prefix)
        data = PreviewExporter().export(ctx.store, routes.__getitem__)
        got = {zid: entry["url"] for zid, entry in data.items()}
        assert got == {str(z.id): routes[z.info.rel_path] for z in ctx.store.zettels}

    def test_relationship_routes_exporters_surface_url_for_errors(
        self, relationship_ctx: Any
    ) -> None:
        ctx = relationship_ctx
        routes = _fake_routes(ctx, "route")
        del routes["foo.tpl.md"]
        with pytest.raises(KeyError, match=re.escape("foo.tpl.md")):
            GraphExporter().export(
                ctx.store, ctx.tags_metadata, ctx.backlinks, routes.__getitem__
            )
        with pytest.raises(KeyError, match=re.escape("foo.tpl.md")):
            PreviewExporter().export(ctx.store, routes.__getitem__)

    @pytest.mark.parametrize("error", [ValueError, RuntimeError])
    def test_relationship_routes_exporters_propagate_any_url_for_error(
        self, relationship_ctx: Any, error: type[Exception]
    ) -> None:
        ctx = relationship_ctx
        routes = _fake_routes(ctx, "route")

        def url_for(rel: str) -> str:
            if rel == "foo.tpl.md":
                msg = f"no route for {rel}"
                raise error(msg)
            return routes[rel]

        message = re.escape("no route for foo.tpl.md")
        with pytest.raises(error, match=message):
            GraphExporter().export(ctx.store, ctx.tags_metadata, ctx.backlinks, url_for)
        with pytest.raises(error, match=message):
            PreviewExporter().export(ctx.store, url_for)

    def test_relationship_routes_exporters_handle_empty_store(self) -> None:
        # Any url_for call raises KeyError, so an empty store must not call it.
        routes: dict[str, str] = {}
        graph = GraphExporter().export(ZettelStore(), [], {}, routes.__getitem__)
        assert graph == {"nodes": [], "edges": []}
        assert PreviewExporter().export(ZettelStore(), routes.__getitem__) == {}
