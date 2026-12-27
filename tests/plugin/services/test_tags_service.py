import logging
from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from mkdocs_zettelkasten.plugin.services.tags_service import (
    TagsService,
    _year_sort_key,
)
from mkdocs_zettelkasten.plugin.services.zettel_store import ZettelStore
from tests.plugin.conftest import _build_zettel


class TestTagsService:
    def _make_config(self, docs_dir: str, site_dir: str = "/tmp/site") -> MagicMock:
        config = MagicMock()
        config.get = lambda key, default=None: {
            "tags_filename": "tags.md",
            "tags_folder": docs_dir,
            "tags_template": None,
        }.get(key, default)
        config.__getitem__ = lambda self, key: {
            "docs_dir": docs_dir,
            "site_dir": site_dir,
        }[key]
        return config

    def test_process_metadata(self, tmp_path: Path) -> None:
        md = tmp_path / "note.md"
        md.write_text("---\nid: 1\ntags:\n  - python\n  - testing\n---\nBody\n")

        f = MagicMock()
        f.src_path = "note.md"

        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config)
        svc.process_metadata(files)

        assert len(svc.metadata) == 1
        assert svc.metadata[0]["tags"] == ["python", "testing"]

    def test_custom_tags_key(self, tmp_path: Path) -> None:
        md = tmp_path / "note.md"
        md.write_text("---\nid: 1\nlabels:\n  - alpha\n---\nBody\n")

        f = MagicMock()
        f.src_path = "note.md"

        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config, tags_key="labels")
        svc.process_metadata(files)

        tag_map = svc._create_tag_map()
        assert "alpha" in tag_map

    def test_generate_tags_file(self, tmp_path: Path) -> None:
        md = tmp_path / "note.md"
        md.write_text("---\nid: 1\ntags:\n  - demo\n---\nBody\n")

        f = MagicMock()
        f.src_path = "note.md"

        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config)
        svc.process_metadata(files)
        svc.generate_tags_file()

        output = tmp_path / "tags.md"
        assert output.exists()
        content = output.read_text()
        assert "demo" in content

    def test_configure_creates_folder(self, tmp_path: Path) -> None:
        target = tmp_path / "build_output"
        config = MagicMock()
        config.get = lambda key, default=None: {
            "tags_filename": "tags.md",
            "tags_folder": str(target),
            "tags_template": None,
        }.get(key, default)
        config.__getitem__ = lambda self, key: {
            "docs_dir": str(tmp_path),
            "site_dir": str(tmp_path / "site"),
        }[key]

        svc = TagsService()
        svc.configure(config)

        assert target.exists()
        assert target.is_dir()

    def test_configure_resolves_relative_folder(self, tmp_path: Path) -> None:
        docs = tmp_path / "docs"
        docs.mkdir()
        config = MagicMock()
        config.get = lambda key, default=None: {
            "tags_filename": "tags.md",
            "tags_folder": ".build",
            "tags_template": None,
        }.get(key, default)
        config.__getitem__ = lambda self, key: {
            "docs_dir": str(docs),
            "site_dir": str(tmp_path / "site"),
        }[key]

        svc = TagsService()
        svc.configure(config)

        assert svc.tags_folder == tmp_path / ".build"

    def test_process_files_chains_metadata_and_tags(self, tmp_path: Path) -> None:
        md = tmp_path / "note.md"
        md.write_text("---\nid: 1\ntags:\n  - alpha\n---\nBody\n")

        f = MagicMock()
        f.src_path = "note.md"

        files = MagicMock()
        files.__iter__ = lambda self: iter([f])
        files.__len__ = lambda self: 1

        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config)
        svc.process_files(files)

        # metadata extracted
        assert len(svc.metadata) == 1
        assert svc.metadata[0]["tags"] == ["alpha"]

        # tags file generated
        output = tmp_path / "tags.md"
        assert output.exists()
        assert "alpha" in output.read_text()

        # tags file added to build via files.append
        files.append.assert_called_once()

    def test_moc_featured_as_entry_points(self, tmp_path: Path) -> None:
        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config, role_key="role")
        svc.metadata = [
            {
                "id": 1,
                "title": "MOC Note",
                "tags": ["python"],
                "role": "moc",
                "src_path": "moc.md",
            },
            {
                "id": 2,
                "title": "Regular Note",
                "tags": ["python"],
                "src_path": "regular.md",
            },
        ]
        svc.generate_tags_file()

        content = (tmp_path / "tags.md").read_text()
        assert "Entry points" in content
        assert "[MOC Note]" in content
        # MOC should only appear in entry points, not in the regular list
        assert content.count("MOC Note") == 1
        # Regular note should appear in the regular list
        assert "[Regular Note]" in content

    def test_process_metadata_uses_configured_suffix_for_store_lookup(
        self, tmp_path: Path
    ) -> None:
        z = _build_zettel(
            1,
            title="Note",
            rel_path="note.txt",
            path=Path("/docs/note.txt"),
            meta={"id": 1, "title": "Note", "tags": ["demo"]},
        )
        store = ZettelStore([z])

        f = MagicMock()
        f.src_path = "note.txt"
        f.abs_src_path = "/docs/note.txt"

        files = MagicMock()
        files.__iter__ = lambda self: iter([f])

        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config, file_suffix=".txt")
        svc.process_metadata(files, store)

        assert len(svc.metadata) == 1
        assert svc.metadata[0]["title"] == "Note"

    def test_malformed_frontmatter_tag_map_ignores_unsupported_tags_value(
        self, tmp_path: Path
    ) -> None:
        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config)
        svc.metadata = [
            {"title": "Bad", "tags": "not-a-list", "src_path": "bad.md"},
            {"title": "Good", "tags": ["python"], "src_path": "good.md"},
        ]

        tag_map = svc._create_tag_map()

        assert tag_map == {"python": [svc.metadata[1]]}
        assert "n" not in tag_map
        assert "o" not in tag_map
        assert "not-a-list" not in tag_map

    def test_malformed_frontmatter_tag_map_ignores_unsupported_tag_entries(
        self, tmp_path: Path
    ) -> None:
        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config)
        svc.metadata = [
            {
                "title": "Mixed",
                "tags": ["python", 42, "", "ok"],
                "src_path": "mixed.md",
            },
            {"title": "Empty", "tags": [], "src_path": "empty.md"},
        ]

        tag_map = svc._create_tag_map()

        assert set(tag_map) == {"python", "ok"}
        assert tag_map["python"] == [svc.metadata[0]]
        assert tag_map["ok"] == [svc.metadata[0]]
        assert 42 not in tag_map
        assert "" not in tag_map

    def test_ignoring_unsupported_tags_value_logs_source_path_and_field_name(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config)
        svc.metadata = [
            {"title": "Bad", "tags": "not-a-list", "src_path": "bad.md"},
            {"title": "Good", "tags": ["python"], "src_path": "good.md"},
        ]

        with caplog.at_level(logging.WARNING):
            svc._create_tag_map()

        warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert len(warnings) == 1
        message = warnings[0].getMessage()
        assert "bad.md" in message
        assert "tags" in message
        assert "good.md" not in message

    def test_ignoring_unsupported_tag_entry_logs_source_path_and_configured_field_name(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config, tags_key="labels")
        svc.metadata = [
            {"title": "Weird", "labels": ["ok", 42], "src_path": "weird.md"},
        ]

        with caplog.at_level(logging.WARNING):
            svc._create_tag_map()

        warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
        assert len(warnings) == 1
        message = warnings[0].getMessage()
        assert "weird.md" in message
        assert "labels" in message
        assert message.count("tags") == 0

    def test_malformed_frontmatter_year_sort_handles_mixed_year_types(
        self, tmp_path: Path
    ) -> None:
        svc = TagsService()
        config = self._make_config(str(tmp_path))
        svc.configure(config)
        svc.metadata = [
            {"title": "year2020", "year": 2020, "tags": ["shared"]},
            {"title": "year1999str", "year": "1999", "tags": ["shared"]},
            {"title": "yearbool", "year": True, "tags": ["shared"]},
            {"title": "yearbadstr", "year": "not-a-year", "tags": ["shared"]},
            {"title": "noyear", "tags": ["shared"]},
        ]

        tag_map = svc._create_tag_map()

        titles = [m["title"] for m in tag_map["shared"]]
        assert titles == [
            "year1999str",
            "year2020",
            "yearbool",
            "yearbadstr",
            "noyear",
        ]


class TestYearSortKey:
    def test_plain_int_year(self) -> None:
        assert _year_sort_key({"year": 2020}) == 2020

    def test_decimal_string_year(self) -> None:
        assert _year_sort_key({"year": "2020"}) == 2020

    def test_missing_year_sorts_last(self) -> None:
        assert _year_sort_key({}) == 5000

    def test_oversized_decimal_string_year_does_not_raise(self) -> None:
        huge_year = "9" * 5000
        key = _year_sort_key({"year": huge_year})
        assert key == Decimal(huge_year)
