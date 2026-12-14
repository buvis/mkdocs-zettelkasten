import html
import logging
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from mkdocs.structure.files import File

from mkdocs_zettelkasten.plugin.config import ZettelkastenConfig
from mkdocs_zettelkasten.plugin.entities.zettel import ZettelFormatError
from mkdocs_zettelkasten.plugin.services.zettel_parser import ZettelParser

VALID_CONTENT = "---\nid: 1\ndate: 2024-01-01\n---\n# Title\nBody\n"
INVALID_CONTENT = "---\ntitle: No ID\n---\n# Title\n"
PERMISSIVE_CONFIG = ZettelkastenConfig(id_format=r"^\d+$")


def _make_file(src_path: str, abs_src_path: str, is_doc: bool = True) -> MagicMock:
    f = MagicMock(spec=File)
    f.src_path = src_path
    f.abs_src_path = abs_src_path
    f.is_documentation_page.return_value = is_doc
    return f


class TestZettelParser:
    def test_parses_valid_zettel(self, tmp_path: Path) -> None:
        fp = tmp_path / "valid.md"
        fp.write_text(VALID_CONTENT)
        f = _make_file("valid.md", str(fp))

        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        with patch(
            "mkdocs_zettelkasten.plugin.services.zettel_parser.GitUtil.is_tracked",
            return_value=False,
        ):
            valid, invalid = ZettelParser.parse_files(
                files, zettel_config=PERMISSIVE_CONFIG
            )

        assert len(valid) == 1
        assert len(invalid) == 0
        assert valid[0].id == 1

    def test_invalid_zettel_goes_to_invalid(self, tmp_path: Path) -> None:
        fp = tmp_path / "bad.md"
        fp.write_text(INVALID_CONTENT)
        f = _make_file("bad.md", str(fp))

        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        with patch(
            "mkdocs_zettelkasten.plugin.services.zettel_parser.GitUtil.is_tracked",
            return_value=False,
        ):
            valid, invalid = ZettelParser.parse_files(
                files, zettel_config=PERMISSIVE_CONFIG
            )

        assert len(valid) == 0
        assert len(invalid) == 1

    def test_skips_non_documentation_pages(self) -> None:
        f = _make_file("image.png", "/docs/image.png", is_doc=False)
        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        valid, invalid = ZettelParser.parse_files(files)
        assert len(valid) == 0
        assert len(invalid) == 0

    def test_snippet_escapes_script_tag(self, tmp_path: Path) -> None:
        prefix_raw = "<script>alert(1)</script> see "
        suffix_raw = " for more <b>after</b> text."
        content = (
            "---\nid: 1\ndate: 2024-01-01\n---\n"
            "# Title\n"
            f"{prefix_raw}[[20240101000000|some title]]{suffix_raw}\n"
        )
        fp = tmp_path / "xss.md"
        fp.write_text(content)
        f = _make_file("xss.md", str(fp))

        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        with patch(
            "mkdocs_zettelkasten.plugin.services.zettel_parser.GitUtil.is_tracked",
            return_value=False,
        ):
            valid, invalid = ZettelParser.parse_files(
                files, zettel_config=PERMISSIVE_CONFIG
            )

        assert len(invalid) == 0
        assert len(valid) == 1
        snippet = valid[0].info.link_snippets["20240101000000"]

        # Whole-paragraph line is "# Title " + prefix_raw + link + suffix_raw.
        expected_prefix = html.escape("# Title " + prefix_raw)
        expected_suffix = html.escape(suffix_raw)
        expected = f"{expected_prefix}<mark>some title</mark>{expected_suffix}"

        assert snippet == expected
        assert "<script>" not in snippet
        assert "<b>" not in snippet
        # No raw '<' outside the literal <mark>/</mark> tags: proves both the
        # prefix (script tag) and suffix (bold tag) are escaped, and that the
        # <mark> wrapper itself survives (a mutant dropping it would fail the
        # exact-match assert above too, but this pins it independently).
        without_mark_tags = snippet.replace("<mark>", "").replace("</mark>", "")
        assert "<" not in without_mark_tags
        assert "<mark>some title</mark>" in snippet

    def test_passes_zettel_config(self, tmp_path: Path) -> None:
        content = "---\nzettel_id: 99\ndate: 2024-01-01\n---\n# Title\n"
        fp = tmp_path / "custom.md"
        fp.write_text(content)
        f = _make_file("custom.md", str(fp))

        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        with patch(
            "mkdocs_zettelkasten.plugin.services.zettel_parser.GitUtil.is_tracked",
            return_value=False,
        ):
            valid, _ = ZettelParser.parse_files(
                files,
                zettel_config=ZettelkastenConfig(
                    id_key="zettel_id", id_format=r"^\d+$"
                ),
            )

        assert len(valid) == 1
        assert valid[0].id == 99


def _parse_one(tmp_path: Path, filename: str, content: str) -> tuple[list, list]:
    fp = tmp_path / filename
    fp.write_text(content)
    f = _make_file(filename, str(fp))

    files = MagicMock()
    files.__iter__ = lambda self: iter([f])

    with patch(
        "mkdocs_zettelkasten.plugin.services.zettel_parser.GitUtil.is_tracked",
        return_value=False,
    ):
        return ZettelParser.parse_files(files, zettel_config=PERMISSIVE_CONFIG)


class TestMalformedFrontmatter:
    def test_malformed_frontmatter_invalid_yaml_syntax_is_invalid_note(
        self, tmp_path: Path
    ) -> None:
        # "? [a, b]\n: value" is a YAML mapping whose key is a list, which is
        # unhashable: yaml.safe_load raises yaml.constructor.ConstructorError,
        # not yaml.scanner.ScannerError, for this header.
        content = (
            "---\n? [a, b]\n: value\nid: 1\ndate: 2024-01-01\n---\n# Title\nBody\n"
        )

        valid, invalid = _parse_one(tmp_path, "bad-yaml.md", content)

        assert valid == []
        assert [f.src_path for f in invalid] == ["bad-yaml.md"]

    def test_malformed_frontmatter_non_string_title_int_is_invalid_note(
        self, tmp_path: Path
    ) -> None:
        content = "---\nid: 1\ndate: 2024-01-01\ntitle: 123\n---\n# Alt\nBody\n"

        valid, invalid = _parse_one(tmp_path, "int-title.md", content)

        assert valid == []
        assert [f.src_path for f in invalid] == ["int-title.md"]

    def test_malformed_frontmatter_non_string_title_list_is_invalid_note(
        self, tmp_path: Path
    ) -> None:
        content = "---\nid: 2\ndate: 2024-01-01\ntitle: [a, b]\n---\n# Alt\nBody\n"

        valid, invalid = _parse_one(tmp_path, "list-title.md", content)

        assert valid == []
        assert [f.src_path for f in invalid] == ["list-title.md"]

    def test_malformed_frontmatter_empty_title_falls_back_to_alt_title(
        self, tmp_path: Path
    ) -> None:
        content = '---\nid: 3\ndate: 2024-01-01\ntitle: ""\n---\n# Alt Title\nBody\n'

        valid, invalid = _parse_one(tmp_path, "empty-title.md", content)

        assert invalid == []
        assert len(valid) == 1
        assert valid[0].info.title == "Alt Title"

    def test_malformed_frontmatter_missing_title_falls_back_to_alt_title(
        self, tmp_path: Path
    ) -> None:
        content = "---\nid: 4\ndate: 2024-01-01\n---\n# Another Alt\nBody\n"

        valid, invalid = _parse_one(tmp_path, "no-title.md", content)

        assert invalid == []
        assert len(valid) == 1
        assert valid[0].info.title == "Another Alt"

    def test_malformed_frontmatter_nonnumeric_sequence_is_invalid_note(
        self, tmp_path: Path
    ) -> None:
        content = (
            "---\nid: 5\ndate: 2024-01-01\nsequence: not-a-number\n---\n# Title\nBody\n"
        )

        valid, invalid = _parse_one(tmp_path, "bad-sequence.md", content)

        assert valid == []
        assert [f.src_path for f in invalid] == ["bad-sequence.md"]

    def test_malformed_frontmatter_valid_note_parses_unchanged(
        self, tmp_path: Path
    ) -> None:
        content = (
            "---\nid: 6\ndate: 2024-01-01\ntitle: Good Note\nsequence: 7\n---\n"
            "# Title\nBody\n"
        )

        valid, invalid = _parse_one(tmp_path, "good.md", content)

        assert invalid == []
        assert len(valid) == 1
        assert valid[0].id == 6
        assert valid[0].info.title == "Good Note"
        assert valid[0].info.sequence_parent_id == 7

    def test_malformed_frontmatter_infinite_sequence_is_invalid_note(
        self, tmp_path: Path
    ) -> None:
        content = "---\nid: 7\ndate: 2024-01-01\nsequence: .inf\n---\n# Title\nBody\n"

        valid, invalid = _parse_one(tmp_path, "inf-sequence.md", content)

        assert valid == []
        assert [f.src_path for f in invalid] == ["inf-sequence.md"]

    def test_malformed_frontmatter_impossible_date_is_invalid_note(
        self, tmp_path: Path
    ) -> None:
        content = "---\nid: 8\ndate: 2024-02-30\n---\n# Title\nBody\n"

        valid, invalid = _parse_one(tmp_path, "impossible-date.md", content)

        assert valid == []
        assert [f.src_path for f in invalid] == ["impossible-date.md"]

    def test_malformed_frontmatter_zero_title_is_invalid_note(
        self, tmp_path: Path
    ) -> None:
        content = "---\nid: 9\ndate: 2024-01-01\ntitle: 0\n---\n# Alt\nBody\n"

        valid, invalid = _parse_one(tmp_path, "zero-title.md", content)

        assert valid == []
        assert [f.src_path for f in invalid] == ["zero-title.md"]

    def test_malformed_frontmatter_false_title_is_invalid_note(
        self, tmp_path: Path
    ) -> None:
        content = "---\nid: 10\ndate: 2024-01-01\ntitle: false\n---\n# Alt\nBody\n"

        valid, invalid = _parse_one(tmp_path, "false-title.md", content)

        assert valid == []
        assert [f.src_path for f in invalid] == ["false-title.md"]

    def test_malformed_frontmatter_list_sequence_is_invalid_note(
        self, tmp_path: Path
    ) -> None:
        content = "---\nid: 11\ndate: 2024-01-01\nsequence: [1]\n---\n# Title\nBody\n"

        valid, invalid = _parse_one(tmp_path, "list-sequence.md", content)

        assert valid == []
        assert [f.src_path for f in invalid] == ["list-sequence.md"]

    def test_malformed_frontmatter_bool_sequence_is_accepted_as_one(
        self, tmp_path: Path
    ) -> None:
        content = "---\nid: 12\ndate: 2024-01-01\nsequence: true\n---\n# Title\nBody\n"

        valid, invalid = _parse_one(tmp_path, "bool-sequence.md", content)

        assert invalid == []
        assert len(valid) == 1
        assert valid[0].info.sequence_parent_id == 1


class TestParseYaml:
    def test_non_dict_header_raises_invalid_yaml_structure(self) -> None:
        with pytest.raises(ZettelFormatError, match="Invalid YAML structure"):
            ZettelParser.parse_yaml("- just\n- a\n- list\n", Path("note.md"))

    def test_non_dict_header_logs_once(self, caplog: pytest.LogCaptureFixture) -> None:
        with caplog.at_level(logging.DEBUG), pytest.raises(ZettelFormatError):
            ZettelParser.parse_yaml("- just\n- a\n- list\n", Path("note.md"))

        error_records = [r for r in caplog.records if r.levelno >= logging.ERROR]
        assert len(error_records) == 1
        assert error_records[0].levelname == "ERROR"

    def test_impossible_date_raises_invalid_yaml(self) -> None:
        with pytest.raises(ZettelFormatError, match="Invalid YAML in"):
            ZettelParser.parse_yaml("date: 2024-02-30\n", Path("note.md"))
