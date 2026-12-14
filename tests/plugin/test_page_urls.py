from __future__ import annotations

import html
import io
import re
from typing import TYPE_CHECKING
from urllib.parse import unquote, urljoin

import pytest
from mkdocs.commands.build import build
from mkdocs.config import load_config

if TYPE_CHECKING:
    from pathlib import Path

    from mkdocs.config.defaults import MkDocsConfig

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
    tmp_path: Path, *, use_directory_urls: bool, site_url: str | None
) -> MkDocsConfig:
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
        ctx = config.plugins["zettelkasten"]._ctx
        for rel in ("notes/nested.md", "notes/index.md", "foo.tpl.md"):
            expected = _page_url(rel, use_directory_urls=use_directory_urls)
            assert ctx.url_by_rel_path[rel] == expected
            assert ctx.url_for(rel) == expected
        assert ctx.url_for("missing/note.md") == "missing/note/"
