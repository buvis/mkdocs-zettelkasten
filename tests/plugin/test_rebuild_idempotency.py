from __future__ import annotations

import io
from typing import TYPE_CHECKING

from mkdocs.config import load_config
from mkdocs.structure.files import get_files
from mkdocs.structure.pages import Page

from mkdocs_zettelkasten.plugin.plugin import ZettelkastenPlugin

if TYPE_CHECKING:
    from pathlib import Path

    from mkdocs.config.defaults import MkDocsConfig


_FIXTURE_NOTES = {
    "1.md": """---
id: 1
date: 2024-01-01
tags: [zettelkasten]
title: Note A
---

See [[2|Note B]] for details. Note D is also relevant here.
""",
    "2.md": """---
id: 2
date: 2024-01-02
tags: [zettelkasten]
title: Note B
---

Content of note B.
""",
    "3.md": """---
id: 3
date: 2024-01-03
role: moc
title: Note C
---

Parent referencing [[1|Note A]].
""",
    "4.md": """---
id: 4
date: 2024-01-04
tags: [zettelkasten]
title: Note D
---

Content of note D.
""",
    "5.md": """---
id: 5
date: 2024-01-05
sequence: 1
title: Note E
---

Content of note E.
""",
}


def _write_fixture_notes(docs_dir: Path) -> None:
    """Five notes wired so every covered relation is nonempty after one
    cycle, each pair chosen so it does not collide with another relation's
    exclusion rule.
    """
    for name, content in _FIXTURE_NOTES.items():
        (docs_dir / name).write_text(content)


def _build_config(docs_dir: Path, site_dir: Path, config_path: Path) -> MkDocsConfig:
    """Builds a self-contained config from in-memory YAML, never touching the
    repo's own mkdocs.yml.
    """
    yaml_text = f"""
site_name: fixture
site_url: https://example.com/
docs_dir: {docs_dir}
site_dir: {site_dir}
theme:
  name: mkdocs
plugins:
  - zettelkasten
"""
    return load_config(
        config_file=io.StringIO(yaml_text), config_file_path=str(config_path)
    )


def _run_cycle(
    plugin: ZettelkastenPlugin, docs_dir: Path, site_dir: Path, config_path: Path
) -> dict[int, dict[str, list]]:
    """One full on_config -> on_files -> on_page_markdown pass on the SAME
    plugin instance, as mkdocs serve does per rebuild.
    """
    config = _build_config(docs_dir, site_dir, config_path)
    plugin.on_config(config)
    files = get_files(config)
    plugin.on_files(files, config=config)

    for zettel in plugin.zettel_service.store.zettels:
        file_obj = files.get_file_from_path(zettel.info.rel_path)
        assert file_obj is not None
        page = Page(title=None, file=file_obj, config=config)
        page.read_source(config)
        markdown = page.markdown
        assert markdown is not None
        plugin.on_page_markdown(markdown, page=page, config=config, files=files)

    snapshot: dict[int, dict[str, list]] = {}
    for zettel in plugin.zettel_service.store.zettels:
        snapshot[zettel.id] = {
            "backlinks": list(zettel.backlinks),
            "unlinked_mentions": list(zettel.unlinked_mentions),
            "moc_parents": list(zettel.moc_parents),
            "suggested_links": list(zettel.suggested_links),
            "sequence_children": list(zettel.sequence_children),
        }
    return snapshot


def test_serve_rebuild_does_not_duplicate_backlinks(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    _write_fixture_notes(docs_dir)

    plugin = ZettelkastenPlugin()
    plugin.load_config({"suggestions_enabled": True, "id_format": r"^\d+$"})

    site_dir = tmp_path / "site"
    config_path = tmp_path / "mkdocs.yml"

    cycle1 = _run_cycle(plugin, docs_dir, site_dir, config_path)
    cycle2 = _run_cycle(plugin, docs_dir, site_dir, config_path)

    fields = [
        "backlinks",
        "unlinked_mentions",
        "moc_parents",
        "suggested_links",
        "sequence_children",
    ]

    for field in fields:
        assert any(cycle1[zid][field] for zid in cycle1), f"{field} empty in cycle1"

    assert cycle1.keys() == cycle2.keys()

    for zid in cycle1:
        for field in fields:
            assert len(cycle1[zid][field]) == len(cycle2[zid][field])
            assert cycle1[zid][field] == cycle2[zid][field]
