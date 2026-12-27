from unittest.mock import MagicMock

import pytest

from mkdocs_zettelkasten.plugin.adapters.page_links_to_zettels import (
    adapt_page_links_to_zettels,
)


def _make_file(src_path: str, url: str) -> MagicMock:
    f = MagicMock()
    f.src_path = src_path
    f.url = url
    f.page = MagicMock()
    return f


def _make_context(site_url: str = "https://example.com/"):
    page = MagicMock()
    page.file.src_path = "current.md"

    config = MagicMock()
    config.__getitem__ = lambda self, key: {"site_url": site_url}[key]

    return page, config


class TestAdaptPageLinksToZettels:
    def test_rewrites_wiki_link_with_alias(self) -> None:
        page, config = _make_context()
        f = _make_file("target.md", "target/")
        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        zettel_lookup = MagicMock()

        result = adapt_page_links_to_zettels(
            "see [[target|my alias]]", page, config, files, zettel_lookup
        )
        assert "[my alias](https://example.com/target/)" in result

    def test_rewrites_md_link(self) -> None:
        page, config = _make_context()
        f = _make_file("note.md", "note/")
        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        zettel_lookup = MagicMock(return_value=None)

        result = adapt_page_links_to_zettels(
            "[my text](note.md)", page, config, files, zettel_lookup
        )
        assert "[my text](https://example.com/note/)" in result

    def test_skips_links_in_code_fences(self) -> None:
        page, config = _make_context()
        files = MagicMock()
        files.__iter__ = lambda self: iter([])

        zettel_lookup = MagicMock()

        md = "text\n```\n[[should_not_change]]\n```\nafter"
        result = adapt_page_links_to_zettels(md, page, config, files, zettel_lookup)
        assert "[[should_not_change]]" in result

    def test_unresolved_md_link_keeps_text(self) -> None:
        page, config = _make_context()
        files = MagicMock()
        files.__iter__ = lambda self: iter([])

        zettel_lookup = MagicMock()

        result = adapt_page_links_to_zettels(
            "[my text](nonexistent)", page, config, files, zettel_lookup
        )
        assert "[my text](nonexistent)" in result

    def test_wiki_link_without_alias_resolved(self) -> None:
        page, config = _make_context()
        f = _make_file("target.md", "target/")
        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        target = MagicMock()
        target.info.title = "Target Title"
        zettel_lookup = MagicMock(return_value=target)

        result = adapt_page_links_to_zettels(
            "see [[target]]", page, config, files, zettel_lookup
        )
        assert "[Target Title](https://example.com/target/)" in result

    def test_wiki_link_without_alias_unresolved_does_not_raise(self) -> None:
        page, config = _make_context()
        files = MagicMock()
        files.__iter__ = lambda self: iter([])

        zettel_lookup = MagicMock(return_value=None)

        result = adapt_page_links_to_zettels(
            "see [[target]]", page, config, files, zettel_lookup
        )
        assert "[target](target)" in result

    def test_empty_label_md_link_resolves_like_unaliased_wiki_link(self) -> None:
        page, config = _make_context()
        f = _make_file("note.md", "note/")
        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        target = MagicMock()
        target.info.title = "Note Title"
        zettel_lookup = MagicMock(return_value=target)

        result = adapt_page_links_to_zettels(
            "[](note.md)", page, config, files, zettel_lookup
        )
        assert "[Note Title](https://example.com/note/)" in result

    @pytest.mark.parametrize(
        "link", ["[note.md](note.md)", "[note](note.md)", "[note](note)"]
    )
    def test_md_link_substitutes_zettel_title(self, link: str) -> None:
        page, config = _make_context()
        f = _make_file("note.md", "note/")
        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        target = MagicMock()
        target.info.title = "Zettel Title"
        zettel_lookup = MagicMock(return_value=target)

        result = adapt_page_links_to_zettels(link, page, config, files, zettel_lookup)
        assert result == "[Zettel Title](https://example.com/note/)"

    def test_wiki_link_alias_equal_to_target_preserved(self) -> None:
        page, config = _make_context()
        f = _make_file("target.md", "target/")
        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        target = MagicMock()
        target.info.title = "Target Title"
        zettel_lookup = MagicMock(return_value=target)

        result = adapt_page_links_to_zettels(
            "see [[target|target]]", page, config, files, zettel_lookup
        )
        assert "[target](https://example.com/target/)" in result

    def test_no_site_url_percent_encodes_question_mark_in_relative_url(self) -> None:
        page, config = _make_context(site_url="")
        page.file.src_uri = "current.md"
        f = _make_file("notes/a?b.md", "notes/a?b/")
        f.src_uri = "notes/a?b.md"
        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        zettel_lookup = MagicMock()

        result = adapt_page_links_to_zettels(
            "[my link](notes/a?b)", page, config, files, zettel_lookup
        )

        url_portion = result.split("](", 1)[1].rstrip(")")
        assert "%3F" in url_portion
        assert "?" not in url_portion

    def test_wiki_link_alias_equal_to_target_with_suffix_preserved(self) -> None:
        page, config = _make_context()
        f = _make_file("target.md", "target/")
        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        target = MagicMock()
        target.info.title = "Target Title"
        zettel_lookup = MagicMock(return_value=target)

        result = adapt_page_links_to_zettels(
            "see [[target|target.md]]", page, config, files, zettel_lookup
        )
        assert "[target.md](https://example.com/target/)" in result

    def test_wiki_alias_equal_to_target_preserved_without_site_url(self) -> None:
        # Without site_url the resolved link is "[target](target.md)", which must not
        # be resolved a second time as a Markdown link that names its own target.
        page, config = _make_context(site_url="")
        page.file.src_uri = "current.md"
        f = _make_file("target.md", "target/")
        f.src_uri = "target.md"
        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        target = MagicMock()
        target.info.title = "Target Title"
        zettel_lookup = MagicMock(return_value=target)

        result = adapt_page_links_to_zettels(
            "see [[target|target]] and [target](target.md)",
            page,
            config,
            files,
            zettel_lookup,
        )
        assert result == "see [target](target.md) and [Target Title](target.md)"
