"""Rules that only a full build with the real theme can prove."""

from __future__ import annotations

import html as html_lib
import io
import json
import logging
from html.parser import HTMLParser
from typing import TYPE_CHECKING
from urllib.parse import quote

import pytest
import yaml
from mkdocs.commands.build import build
from mkdocs.config import load_config

if TYPE_CHECKING:
    from pathlib import Path

_ALL_FEATURES = {
    "graph_enabled": True,
    "preview_enabled": True,
    "suggestions_enabled": True,
    "workflow_enabled": True,
}


def _note(note_id: int, body: str = "Body.", **meta: object) -> str:
    header = yaml.safe_dump({"id": note_id, **meta}, sort_keys=False)
    return f"---\n{header}---\n\n{body}\n"


def _build(
    tmp_path: Path,
    notes: dict[str, str],
    *,
    theme: dict[str, object] | None = None,
    options: dict[str, object] | None = None,
    **config: object,
) -> Path:
    docs_dir = tmp_path / "docs"
    for name, text in notes.items():
        path = docs_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    site_dir = tmp_path / "site"
    settings = {
        "site_name": "fixture",
        "site_url": "https://example.com/",
        "docs_dir": str(docs_dir),
        "site_dir": str(site_dir),
        "theme": {"name": "zettelkasten", **(theme or {})},
        "plugins": [{"zettelkasten": {**_ALL_FEATURES, **(options or {})}}],
        **config,
    }
    build(
        load_config(
            config_file=io.StringIO(yaml.safe_dump(settings)),
            config_file_path=str(tmp_path / "mkdocs.yml"),
        )
    )
    return site_dir


class TestDraftsStayOutOfTheBuiltSite:
    def test_no_built_file_contains_text_of_a_draft(self, tmp_path: Path) -> None:
        site_dir = _build(
            tmp_path,
            {
                "index.md": "# Home\n",
                "20240101000001.md": _note(
                    20240101000001,
                    "Published text. See [[20240101000002]].",
                    title="Published",
                    tags=["shared"],
                ),
                "drafts/20240101000002.md": _note(
                    20240101000002,
                    "DRAFT-BODY links to [[20240101000001]] and names Published.",
                    title="DRAFT-TITLE",
                    tags=["shared", "DRAFT-TAG"],
                    type="fleeting",
                    sequence=20240101000001,
                ),
                "drafts/plain.md": "---\ntitle: DRAFT-PLAIN\ntags: [DRAFT-TAG]\n---\n",
            },
            draft_docs="/drafts/",
        )

        assert (site_dir / "20240101000001" / "index.html").is_file()
        leaks = [
            str(path.relative_to(site_dir))
            for path in site_dir.rglob("*")
            if path.suffix in {".html", ".json"} and "DRAFT-" in path.read_text("utf-8")
        ]
        assert leaks == []


class TestTagsAreCheckedOnceForAllConsumers:
    @pytest.mark.parametrize(
        ("raw", "expected"),
        [
            (5, []),
            ("python", []),
            (None, []),
            ({"a": "b"}, []),
            (["ok", 2024, ["nested"], None], ["ok"]),
        ],
    )
    def test_malformed_tags_build_and_show_only_valid_tags(
        self, tmp_path: Path, raw: object, expected: list[str]
    ) -> None:
        site_dir = _build(
            tmp_path,
            {
                "a.md": _note(20240101000001, title="Alpha", tags=raw),
                "b.md": _note(20240101000002, title="Beta", tags=raw),
            },
        )

        html = (site_dir / "a" / "index.html").read_text("utf-8")
        assert html.count("tags.html#") == len(expected)
        for tag in expected:
            assert f'tags.html#{tag}">#{tag}</a>' in html
        graph = json.loads((site_dir / "graph.json").read_text("utf-8"))
        assert [node["tags"] for node in graph["nodes"]] == [expected, expected]

    def test_configured_tags_key_reaches_header_and_graph(self, tmp_path: Path) -> None:
        site_dir = _build(
            tmp_path,
            {"a.md": _note(20240101000001, title="Alpha", keywords=["ok"], tags=5)},
            options={"tags_key": "keywords"},
        )

        assert '#ok">#ok</a>' in (site_dir / "a" / "index.html").read_text("utf-8")
        graph = json.loads((site_dir / "graph.json").read_text("utf-8"))
        assert graph["nodes"][0]["tags"] == ["ok"]

    def test_notes_with_the_same_filename_keep_their_own_tags(
        self, tmp_path: Path
    ) -> None:
        site_dir = _build(
            tmp_path,
            {
                "note.md": _note(20240101000002, title="Root", tags=["root-tag"]),
                "sub/note.md": _note(20240101000001, title="Sub", tags=["sub-tag"]),
            },
        )

        root = (site_dir / "note" / "index.html").read_text("utf-8")
        sub = (site_dir / "sub" / "note" / "index.html").read_text("utf-8")
        assert '#root-tag">#root-tag</a>' in root
        assert "sub-tag" not in root
        assert '#sub-tag">#sub-tag</a>' in sub
        assert "root-tag" in (site_dir / "tags.html").read_text("utf-8")


_PAYLOAD = "<img src=x onerror=alert(1)>"


class _LiveHandlers(HTMLParser):
    """Collects elements that would run a test payload on load, on a click or on hover."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        for name, value in attrs:
            payload = "window.a" in (value or "")
            if name == "onerror" or (payload and name.startswith("on")):
                self.found.append(tag)
            if payload and name == "href" and (value or "").startswith("javascript:"):
                self.found.append(tag)


def _pages_with_live_handlers(site_dir: Path) -> dict[str, list[str]]:
    live = {}
    for path in site_dir.rglob("*.html"):
        parser = _LiveHandlers()
        parser.feed(path.read_text("utf-8"))
        if parser.found:
            live[str(path.relative_to(site_dir))] = parser.found
    return live


class TestNoteMetadataIsShownAsText:
    @pytest.mark.parametrize("nav_position", ["sidebar", "top"])
    def test_html_in_metadata_is_never_live(
        self, tmp_path: Path, nav_position: str
    ) -> None:
        site_dir = _build(
            tmp_path,
            {
                "index.md": "# Home\n",
                "hostile.md": _note(
                    20240101000001,
                    "Mentions Plain Target. See [[heading]].",
                    title=f"T {_PAYLOAD}",
                    tags=[f"tag{_PAYLOAD}", "shared"],
                    type=f"type{_PAYLOAD}",
                    maturity=f"m{_PAYLOAD}",
                ),
                "sub/heading.md": _note(
                    20240101000002,
                    f"# Use `{_PAYLOAD}` & more\n\nSee [[hostile]] and [[plain]].",
                    sequence=20240101000001,
                ),
                "sub/deep/plain.md": _note(
                    20240101000003,
                    "Body.",
                    title="Plain Target",
                    tags=["shared", f"tag{_PAYLOAD}"],
                    sequence=20240101000002,
                ),
                "map.md": _note(
                    20240101000004,
                    "[[hostile]] [[heading]] [[plain]]",
                    title=f"Map {_PAYLOAD}",
                    role="moc",
                ),
            },
            theme={"nav_position": nav_position},
        )

        assert _pages_with_live_handlers(site_dir) == {}

        # The reader still sees the title, escaped once.
        hostile = (site_dir / "hostile" / "index.html").read_text("utf-8")
        assert "T &lt;img src=x onerror=alert(1)&gt;</h1>" in hostile
        heading = (site_dir / "sub" / "heading" / "index.html").read_text("utf-8")
        assert "&amp; more - fixture</title>" in heading
        assert "&amp;lt;" not in heading
        assert "&amp;amp;" not in heading

    @pytest.mark.parametrize(
        "title",
        [f"The `{_PAYLOAD}` tag", f"Two ` lines\n\n{_PAYLOAD}\n\n` here"],
    )
    def test_backticks_around_a_title_do_not_make_its_html_live(
        self, tmp_path: Path, title: str
    ) -> None:
        site_dir = _build(
            tmp_path,
            {
                "a.md": _note(20240101000001, "A stray `x [[b]] here.", title="Alpha"),
                "b.md": _note(20240101000002, title=title),
            },
        )

        assert _pages_with_live_handlers(site_dir) == {}

    def test_markdown_in_metadata_or_a_filename_adds_no_link_or_attribute(
        self, tmp_path: Path
    ) -> None:
        link = "[t](javascript:window.a=1)"
        title = "x](javascript:window.a=1) [y **b**{: onclick=window.a=1 }"
        site_dir = _build(
            tmp_path,
            {
                "a.md": _note(20240101000001, "See [[b]].", title="Alpha", role="moc"),
                "b.md": _note(
                    20240101000002,
                    title=title,
                    tags=[link],
                    type=link,
                    maturity=link,
                    sequence=20240101000001,
                ),
                "fence.md": _note(20240101000003, title=f"z\n```\n{link}", role="moc"),
                "map.md": _note(
                    20240101000004, "[[fence]] [[b]]", title=title, role="moc"
                ),
                "p) [z](javascript:window.a=1) (q.md": _note(
                    20240101000005, tags=["ok"]
                ),
                "javascript:window.a=(1)/x.md": _note(
                    20240101000006, title="Gamma", tags=["ok"], role="moc"
                ),
                "javascript&#58;window.a=(1)/y.md": _note(
                    20240101000007, title="Delta", tags=["ok"], role="moc"
                ),
            },
            markdown_extensions=["attr_list"],
        )

        assert _pages_with_live_handlers(site_dir) == {}
        # The link to the note still works and shows the whole title.
        html = (site_dir / "a" / "index.html").read_text("utf-8")
        assert '<a href="https://example.com/b/">x](javascript:window.a=1) [y ' in (
            html.replace("&#91;", "[").replace("&#93;", "]")
        )

    @pytest.mark.parametrize(
        ("title", "shown"),
        [
            (r"The \_\_init\_\_ method", "The __init__ method"),
            (r"\[Draft\] plan", "[Draft] plan"),
            ("`__init__` in dict[str]", "<code>__init__</code> in dict[str]"),
            (
                r"Area \(\frac{a}{b} \in \{1, 2\}\)",
                r'Area <span class="arithmatex">\(\frac{a}{b} \in \{1, 2\}\)</span>',
            ),
            (
                r"Set $\{1, 2\}$",
                r'Set <span class="arithmatex">\(\{1, 2\}\)</span>',
            ),
        ],
    )
    def test_escapes_code_and_math_in_a_title_keep_their_meaning(
        self, tmp_path: Path, title: str, shown: str
    ) -> None:
        site_dir = _build(
            tmp_path,
            {
                "a.md": _note(20240101000001, "See [[b]].", title="Alpha"),
                "b.md": _note(
                    20240101000002, title=title, tags=["ok"], type="fleeting"
                ),
            },
            markdown_extensions=[{"pymdownx.arithmatex": {"generic": True}}],
        )

        for page in ("a/index.html", "b/index.html", "tags.html", "workflow.html"):
            html = html_lib.unescape((site_dir / page).read_text("utf-8"))
            assert f">{shown}</" in html, page

    @pytest.mark.parametrize("title", [{}, {"title": None}, {"title": ""}])
    def test_tags_page_names_a_note_without_a_title_by_its_heading(
        self, tmp_path: Path, title: dict[str, object]
    ) -> None:
        note = _note(20240101000001, "# Alpha\n", tags=["ok"], **title)
        site_dir = _build(tmp_path, {"a (1).md": note})

        assert ">Alpha</a></li>" in (site_dir / "tags.html").read_text("utf-8")

    def test_tags_page_names_a_page_without_id_and_title_by_its_path(
        self, tmp_path: Path
    ) -> None:
        site_dir = _build(tmp_path, {"a (1).md": "---\ntags: [ok]\n---\n\nBody.\n"})

        assert ">a (1).md</a></li>" in (site_dir / "tags.html").read_text("utf-8")

    def test_generated_pages_link_to_a_filename_with_punctuation(
        self, tmp_path: Path
    ) -> None:
        name = "a (1) [x] #2 100% ž"
        site_dir = _build(
            tmp_path, {f"{name}.md": _note(20240101000001, title="A", tags=["ok"])}
        )

        for page in ("tags.html", "workflow.html", "validation.html"):
            html = (site_dir / page).read_text("utf-8")
            assert f'href="{quote(name)}/"' in html, page

    def test_code_in_a_title_is_shown_as_code(self, tmp_path: Path) -> None:
        site_dir = _build(
            tmp_path,
            {
                "a.md": _note(20240101000001, "See [[b]].", title="Alpha"),
                "b.md": _note(20240101000002, title="The `<details>` tag"),
            },
        )

        shown = "The <code>&lt;details&gt;</code> tag"
        for name in ("a", "b"):
            html = (site_dir / name / "index.html").read_text("utf-8")
            assert shown in html.replace("&lt;details>", "&lt;details&gt;")

    def test_link_text_in_a_validation_message_is_escaped(self, tmp_path: Path) -> None:
        site_dir = _build(
            tmp_path,
            {"a.md": _note(20240101000001, "See [[no<b>such]].", title="Alpha")},
        )

        html = (site_dir / "a" / "index.html").read_text("utf-8")
        assert "<li>Broken link: no&lt;b&gt;such</li>" in html


class TestFilenamesCannotAddScripts:
    def test_editor_settings_are_data_for_any_filename(self, tmp_path: Path) -> None:
        name = 'q",z:window.a=1,y:"<script>.md'
        site_dir = _build(
            tmp_path,
            {name: _note(20240101000001, title="Alpha")},
            options={"editor_enabled": True, "editor_repo": "owner/repo"},
        )

        (page,) = [
            p
            for p in site_dir.rglob("index.html")
            if "__zettelkasten_editor" in p.read_text("utf-8")
        ]
        html = page.read_text("utf-8")
        settings = html.split("window.__zettelkasten_editor=")[1].split(";</script>")[0]
        assert json.loads(settings) == {
            "repo": "owner/repo",
            "branch": "master",
            "docsPrefix": "docs",
            "srcPath": name,
            "editUrl": "",
        }

    def test_edit_link_adds_no_attribute(self, tmp_path: Path) -> None:
        site_dir = _build(
            tmp_path,
            {
                'q" onmouseover="window.a=1" x=".md': _note(
                    20240101000001, title="Alpha"
                )
            },
            repo_url="https://github.com/owner/repo",
        )

        assert _pages_with_live_handlers(site_dir) == {}


class TestUnknownColorSchemeFallsBack:
    def test_removed_scheme_warns_and_uses_the_default(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        logger = logging.getLogger("mkdocs.plugins.zettelkasten")
        logger.addHandler(caplog.handler)
        try:
            site_dir = _build(
                tmp_path, {"index.md": "# Home\n"}, theme={"color_scheme": "nord"}
            )
        finally:
            logger.removeHandler(caplog.handler)

        html = (site_dir / "index.html").read_text("utf-8")
        assert "schemes/nord" not in html
        assert "css/schemes/solarized.css" in html
        assert "nord" in caplog.text
        assert "solarized" in caplog.text

    @pytest.mark.parametrize("home", ["docs", "overrides"])
    def test_scheme_supplied_by_the_user_is_kept(
        self, tmp_path: Path, home: str
    ) -> None:
        scheme = tmp_path / home / "css" / "schemes" / "mine.css"
        scheme.parent.mkdir(parents=True)
        scheme.write_text(":root {}\n", encoding="utf-8")
        theme: dict[str, object] = {"color_scheme": "mine"}
        if home == "overrides":
            theme["custom_dir"] = str(tmp_path / home)

        site_dir = _build(tmp_path, {"index.md": "# Home\n"}, theme=theme)

        assert "css/schemes/mine.css" in (site_dir / "index.html").read_text("utf-8")
        assert (site_dir / "css" / "schemes" / "mine.css").is_file()
