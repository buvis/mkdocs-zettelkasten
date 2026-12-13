import logging
from pathlib import Path

from mkdocs_zettelkasten.plugin.services import zettel_store as zettel_store_module
from mkdocs_zettelkasten.plugin.services.zettel_store import ZettelStore
from tests.plugin.conftest import _make_zettel_mock


class TestZettelStore:
    def test_empty_store(self) -> None:
        store = ZettelStore()
        assert store.zettels == []

    def test_update_sorts_by_id(self) -> None:
        z1 = _make_zettel_mock(3, path=Path("/docs/c.md"))
        z2 = _make_zettel_mock(1, path=Path("/docs/a.md"))
        z3 = _make_zettel_mock(2, path=Path("/docs/b.md"))

        store = ZettelStore([z1, z2, z3])
        ids = [z.id for z in store.zettels]
        assert ids == [1, 2, 3]

    def test_deduplicates_by_id(self) -> None:
        z1 = _make_zettel_mock(1, path=Path("/docs/a.md"))
        z2 = _make_zettel_mock(1, path=Path("/docs/a.md"))

        store = ZettelStore([z1, z2])
        assert len(store.zettels) == 1

    def test_get_by_path(self) -> None:
        z = _make_zettel_mock(1, path=Path("/docs/note.md"))
        store = ZettelStore([z])

        assert store.get_by_path(Path("/docs/note.md")) is z
        assert store.get_by_path(Path("/docs/other.md")) is None

    def test_get_by_partial_path(self) -> None:
        z = _make_zettel_mock(1, path=Path("/docs/sub/note.md"))
        store = ZettelStore([z])

        assert store.get_by_partial_path("note.md") is z
        assert store.get_by_partial_path("nonexistent.md") is None

    def test_partial_path_no_substring_match(self) -> None:
        z = _make_zettel_mock(1, path=Path("/docs/foobar.md"))
        store = ZettelStore([z])

        assert store.get_by_partial_path("foo.md") is None

    def test_partial_path_exact_stem_match(self) -> None:
        z = _make_zettel_mock(1, path=Path("/docs/foo.md"))
        store = ZettelStore([z])

        assert store.get_by_partial_path("foo.md") is z
        assert store.get_by_partial_path("foo") is z

    def test_partial_path_dir_segment_match(self) -> None:
        z = _make_zettel_mock(1, path=Path("/docs/dir/foo.md"))
        store = ZettelStore([z])

        assert store.get_by_partial_path("dir/foo") is z
        assert store.get_by_partial_path("dir/foo.md") is z
        assert store.get_by_partial_path("foo") is z

    def test_partial_path_rejects_wrong_dir(self) -> None:
        z = _make_zettel_mock(1, path=Path("/docs/other/foo.md"))
        store = ZettelStore([z])

        assert store.get_by_partial_path("dir/foo.md") is None

    def test_colliding_filename_tail_logs_warning(self) -> None:
        low = _make_zettel_mock(7, path=Path("/docs/a/intro.md"))
        high = _make_zettel_mock(12, path=Path("/docs/b/intro.md"))
        near_miss = _make_zettel_mock(20, path=Path("/docs/c/intro-two.md"))
        records: list[logging.LogRecord] = []

        class _Capture(logging.Handler):
            def emit(self, record: logging.LogRecord) -> None:
                records.append(record)

        handler = _Capture()
        store_logger = logging.getLogger(zettel_store_module.logger.name)
        previous_level = store_logger.level
        store_logger.addHandler(handler)
        store_logger.setLevel(logging.WARNING)
        try:
            store = ZettelStore([high, near_miss, low])
        finally:
            store_logger.setLevel(previous_level)
            store_logger.removeHandler(handler)

        warnings = [r for r in records if r.levelno == logging.WARNING]
        assert len(warnings) == 1
        message = warnings[0].getMessage()
        assert "'intro'" in message
        assert "7" in message
        assert "12" in message
        assert "intro-two" not in message
        assert store.get_by_partial_path("intro") is low
