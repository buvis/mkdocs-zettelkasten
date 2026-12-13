from __future__ import annotations

import io
from typing import TYPE_CHECKING
from unittest.mock import MagicMock, patch

from mkdocs.commands.build import build
from mkdocs.config import load_config
from mkdocs.structure.files import File

from mkdocs_zettelkasten.plugin.config import ZettelkastenConfig
from mkdocs_zettelkasten.plugin.services.zettel_parser import ZettelParser

if TYPE_CHECKING:
    from pathlib import Path

    from mkdocs.config.defaults import MkDocsConfig

# 8 digits: valid under ^\d+$, invalid under the default ^\d{14}$ format.
_VALID_NOTE = """---
id: 20261104
date: 2026-11-04
title: Alpha Topic
---

Body of the valid zettel.
"""

_NO_ID_PAGE = """---
title: Plain Page
---

# Plain Page

Links to [[valid|Alpha Topic]] and mentions Alpha Topic.
"""

# Unquoted YAML date: shares the digits of the valid id, parses as datetime.date.
_DATE_ID_NOTE = """---
id: 2026-11-04
date: 2026-11-04
title: Dated Note
sequence: 20261104
tags: [zettelkasten]
---

# Dated Note

Links to [[valid|Alpha Topic]] and mentions Alpha Topic again.
"""

_LINKER_NOTE = """---
id: 20261105
date: 2026-11-05
title: Dated Notes Index
sequence: 20261104
tags: [zettelkasten]
---

See [[valid|Alpha Topic]].
"""

_MENTIONER_NOTE = """---
id: 20261106
date: 2026-11-06
title: Mentioner
---

Alpha Topic is relevant here.
"""

_PERMISSIVE_ID = r"^\d+$"
_RELATION_FIELDS = [
    "backlinks",
    "unlinked_mentions",
    "moc_parents",
    "suggested_links",
    "sequence_children",
]


def _make_file(src_path: str, abs_src_path: str) -> MagicMock:
    f = MagicMock(spec=File)
    f.src_path = src_path
    f.abs_src_path = abs_src_path
    f.is_documentation_page.return_value = True
    return f


def _write_three_notes(docs_dir: Path) -> None:
    (docs_dir / "valid.md").write_text(_VALID_NOTE)
    (docs_dir / "no-id.md").write_text(_NO_ID_PAGE)
    (docs_dir / "dated-id.md").write_text(_DATE_ID_NOTE)


def _parse(file_objs: list) -> tuple[list, list]:
    files = MagicMock()
    files.__iter__ = lambda self: iter(file_objs)
    with patch(
        "mkdocs_zettelkasten.plugin.entities.zettel.GitUtil.is_tracked",
        return_value=False,
    ):
        return ZettelParser.parse_files(
            files, zettel_config=ZettelkastenConfig(id_format=_PERMISSIVE_ID)
        )


def _build_config(docs_dir: Path, site_dir: Path, config_path: Path) -> MkDocsConfig:
    yaml_text = f"""
site_name: fixture
site_url: https://example.com/
docs_dir: {docs_dir}
site_dir: {site_dir}
use_directory_urls: false
theme:
  name: mkdocs
plugins:
  - zettelkasten:
      id_format: '{_PERMISSIVE_ID}'
      suggestions_enabled: true
"""
    return load_config(
        config_file=io.StringIO(yaml_text), config_file_path=str(config_path)
    )


class TestInvalidZettelRendersAsMarkdown:
    def test_invalid_zettel_renders_as_markdown_parser_routes_date_id_to_invalid(
        self, tmp_path: Path
    ) -> None:
        _write_three_notes(tmp_path)
        valid_f = _make_file("valid.md", str(tmp_path / "valid.md"))
        no_id_f = _make_file("no-id.md", str(tmp_path / "no-id.md"))
        dated_f = _make_file("dated-id.md", str(tmp_path / "dated-id.md"))

        valid, invalid = _parse([valid_f, no_id_f, dated_f])

        assert [z.rel_path for z in valid] == ["valid.md"]
        assert valid[0].id == 20261104
        assert [f.src_path for f in invalid] == ["no-id.md", "dated-id.md"]
        assert _parse([]) == ([], [])

    def test_invalid_zettel_renders_as_markdown_full_build(
        self, tmp_path: Path
    ) -> None:
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        _write_three_notes(docs_dir)
        (docs_dir / "linker.md").write_text(_LINKER_NOTE)
        (docs_dir / "mentioner.md").write_text(_MENTIONER_NOTE)
        site_dir = tmp_path / "site"
        config = _build_config(docs_dir, site_dir, tmp_path / "mkdocs.yml")

        build(config)

        for page in ("valid", "no-id", "dated-id"):
            assert (site_dir / f"{page}.html").is_file(), page
        assert "mentions Alpha Topic again" in (site_dir / "dated-id.html").read_text()

        report = (site_dir / "validation.html").read_text()
        assert "Invalid files" in report
        assert "no-id.md" in report
        assert "dated-id.md" in report

        plugin = config.plugins["zettelkasten"]
        zettels = {z.rel_path: z for z in plugin.zettel_service.store.zettels}
        assert sorted(zettels) == ["linker.md", "mentioner.md", "valid.md"]
        target = zettels["valid.md"]
        assert [r["title"] for r in target.backlinks] == ["Dated Notes Index"]
        assert [r["title"] for r in target.unlinked_mentions] == ["Mentioner"]
        assert [r["title"] for r in target.sequence_children] == ["Dated Notes Index"]
        for field in _RELATION_FIELDS:
            for ref in getattr(target, field):
                assert ref["title"] != "Dated Note", field
                assert "dated-id" not in ref["url"], field
