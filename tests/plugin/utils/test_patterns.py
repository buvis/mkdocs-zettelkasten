import pytest

from mkdocs_zettelkasten.plugin.utils.patterns import (
    EMBED_LINK,
    MD_LINK,
    WIKI_LINK,
    escape_title,
)


class TestWikiLink:
    def test_simple_wiki_link(self) -> None:
        match = WIKI_LINK.search("[[target]]")
        assert match is not None
        assert match.group("url") == "target"
        assert match.group("title") is None

    def test_wiki_link_with_alias(self) -> None:
        match = WIKI_LINK.search("[[target|alias text]]")
        assert match is not None
        assert match.group("url") == "target"
        assert match.group("title") == "alias text"

    def test_multiple_wiki_links(self) -> None:
        matches = list(WIKI_LINK.finditer("see [[one]] and [[two|second]]"))
        assert len(matches) == 2
        assert matches[0].group("url") == "one"
        assert matches[1].group("url") == "two"
        assert matches[1].group("title") == "second"

    def test_wiki_link_with_numeric_id(self) -> None:
        match = WIKI_LINK.search("[[20240101120000]]")
        assert match is not None
        assert match.group("url") == "20240101120000"

    def test_no_wiki_link(self) -> None:
        assert WIKI_LINK.search("no links here") is None

    def test_empty_wiki_link(self) -> None:
        assert WIKI_LINK.search("[[]]") is None


class TestMdLink:
    def test_simple_md_link(self) -> None:
        match = MD_LINK.search("[text](url)")
        assert match is not None
        assert match.group("title") == "text"
        assert match.group("url") == "url"

    def test_md_link_with_path(self) -> None:
        match = MD_LINK.search("[my page](path/to/page.md)")
        assert match is not None
        assert match.group("title") == "my page"
        assert match.group("url") == "path/to/page.md"

    def test_multiple_md_links(self) -> None:
        matches = list(MD_LINK.finditer("[a](1) and [b](2)"))
        assert len(matches) == 2
        assert matches[0].group("url") == "1"
        assert matches[1].group("url") == "2"

    def test_no_md_link(self) -> None:
        assert MD_LINK.search("no links here") is None

    def test_md_link_empty_text(self) -> None:
        match = MD_LINK.search("[](url)")
        assert match is not None
        assert match.group("title") == ""
        assert match.group("url") == "url"


class TestEmbedLink:
    @pytest.mark.parametrize(
        ("text", "url", "section", "title"),
        [
            ("![[20211122194827]]", "20211122194827", None, None),
            ("![[20211122194827#Method 1]]", "20211122194827", "Method 1", None),
            ("![[20211122194827|Custom]]", "20211122194827", None, "Custom"),
            (
                "![[20211122194827#Method 1|Custom]]",
                "20211122194827",
                "Method 1",
                "Custom",
            ),
            ("![[notes/my-note]]", "notes/my-note", None, None),
        ],
    )
    def test_matches_embed_syntax(
        self, text: str, url: str, section: str | None, title: str | None
    ) -> None:
        m = EMBED_LINK.search(text)
        assert m is not None
        assert m.group("url") == url
        assert m.group("section") == section
        assert m.group("title") == title

    def test_does_not_match_regular_wiki_link(self) -> None:
        assert EMBED_LINK.search("[[20211122194827]]") is None

    def test_does_not_match_image(self) -> None:
        assert EMBED_LINK.search("![alt](image.png)") is None


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("Plain & simple", "Plain & simple"),
        ("Vec<T>", "Vec&lt;T>"),
        ("[Draft] a {b}", "&#91;Draft&#93; a &#123;b}"),
        ("`a[0] & b`", "<code>a&#91;0&#93; &amp; b</code>"),
        ("Only `code`", "Only `code`"),
        ("`<a>` vs <b>", "<code>&lt;a&gt;</code> vs &lt;b>"),
        ("odd ` <b>", "odd &#96; &lt;b>"),
        (r"\_a\_ \[b\]", r"\_a\_ &#91;b&#93;"),
        (r"\\[b", r"\\&#91;b"),
        ("ends in \\", "ends in &#92;"),
        (r"\(\{a\}\)", r"\(\&#123;a\}\)"),
        (r"$\{a\}$", r"$\&#123;a\}$"),
    ],
)
def test_escape_title_does_not_depend_on_nearby_backticks(
    title: str, expected: str
) -> None:
    assert escape_title(title) == expected
