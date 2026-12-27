from __future__ import annotations

import io
from typing import TYPE_CHECKING, cast
from unittest.mock import MagicMock, patch

import pytest
from mkdocs.commands.build import build
from mkdocs.config import load_config
from mkdocs.structure.files import File

from mkdocs_zettelkasten.plugin.config import ZettelkastenConfig
from mkdocs_zettelkasten.plugin.services.tags_service import TagsService
from mkdocs_zettelkasten.plugin.services.zettel_parser import ZettelParser
from mkdocs_zettelkasten.plugin.services.zettel_store import ZettelStore

if TYPE_CHECKING:
    from pathlib import Path

    from mkdocs.config.defaults import MkDocsConfig

    from mkdocs_zettelkasten.plugin.plugin import ZettelkastenPlugin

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

_VALID_TAGGED_ZETTEL = """---
id: 20261201
date: 2026-12-01
title: Tagged Zettel
tags: [alpha, beta]
---

Body of tagged zettel.
"""

_MALFORMED_TAGS_ZETTEL = """---
id: 20261202
date: 2026-12-02
title: Malformed Tags Zettel
tags: not-a-list
---

Body of malformed-tags zettel.
"""

_FALLBACK_MALFORMED_PAGE = """---
title: Fallback Page
tags: not-a-list
year: not-a-year
---

# Fallback Page

Ordinary page without an id.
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
        "mkdocs_zettelkasten.plugin.services.zettel_parser.GitUtil.is_tracked",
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

        assert [z.info.rel_path for z in valid] == ["valid.md"]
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

        plugin = cast("ZettelkastenPlugin", config.plugins["zettelkasten"])
        zettels = {z.info.rel_path: z for z in plugin.zettel_service.store.zettels}
        assert sorted(zettels) == ["linker.md", "mentioner.md", "valid.md"]
        target = zettels["valid.md"]
        assert [r["title"] for r in target.backlinks] == ["Dated Notes Index"]
        assert [r["title"] for r in target.unlinked_mentions] == ["Mentioner"]
        assert [r["title"] for r in target.sequence_children] == ["Dated Notes Index"]
        for field in _RELATION_FIELDS:
            for ref in getattr(target, field):
                assert ref["title"] != "Dated Note", field
                assert "dated-id" not in ref["url"], field

    def test_malformed_frontmatter_full_build_keeps_ordinary_pages_and_builds_tag_map(
        self, tmp_path: Path
    ) -> None:
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        (docs_dir / "valid-tags.md").write_text(_VALID_TAGGED_ZETTEL)
        (docs_dir / "malformed-tags.md").write_text(_MALFORMED_TAGS_ZETTEL)
        (docs_dir / "fallback.md").write_text(_FALLBACK_MALFORMED_PAGE)
        site_dir = tmp_path / "site"
        config = _build_config(docs_dir, site_dir, tmp_path / "mkdocs.yml")

        build(config)

        for page in ("valid-tags", "malformed-tags", "fallback"):
            assert (site_dir / f"{page}.html").is_file(), page

        report = (site_dir / "validation.html").read_text()
        assert "Invalid files" in report
        assert "fallback.md" in report

        valid_f = _make_file("valid-tags.md", str(docs_dir / "valid-tags.md"))
        malformed_f = _make_file(
            "malformed-tags.md", str(docs_dir / "malformed-tags.md")
        )
        fallback_f = _make_file("fallback.md", str(docs_dir / "fallback.md"))
        valid, invalid = _parse([valid_f, malformed_f, fallback_f])

        assert [z.info.rel_path for z in valid] == [
            "valid-tags.md",
            "malformed-tags.md",
        ]
        assert [f.src_path for f in invalid] == ["fallback.md"]

        store = ZettelStore(valid)
        files = MagicMock()
        files.__iter__ = lambda self: iter([valid_f, malformed_f, fallback_f])

        tags_config = MagicMock()
        tags_config.get = lambda key, default=None: {
            "tags_filename": "tags.md",
            "tags_folder": str(tmp_path / "tagsout"),
            "tags_template": None,
        }.get(key, default)
        tags_config.__getitem__ = lambda self, key: {
            "docs_dir": str(docs_dir),
            "site_dir": str(site_dir),
        }[key]

        svc = TagsService()
        svc.configure(tags_config)
        svc.process_metadata(files, store)
        tag_map = svc._create_tag_map()

        assert set(tag_map) == {"alpha", "beta"}
        assert "not-a-list" not in tag_map


_COLLIDING_ASSET_BODY = "template asset body\n"

_COLLIDING_NOTE = """---
id: 20261107
date: 2026-11-07
title: Colliding Note
---

Body of the colliding note.
"""

_OTHER_NOTE = """---
id: 20261108
date: 2026-11-08
title: Other Note
---

Links to [[foo.tpl|Colliding Note]].
"""

_MD_LINK_NOTE = """---
id: 20261110
date: 2026-11-10
title: Md Link Note
---

Links to [Colliding Note](foo.tpl.md).
"""

_CHILD_NOTE = """---
id: 20261109
date: 2026-11-09
title: Child Note
---

Body of the child note.
"""


# Runs before the plugin and replaces the text of a file that exists on disk.
_CONTENT_OVERRIDE_HOOK = """from mkdocs.plugins import event_priority


@event_priority(100)
def on_files(files, config):
    page = files.get_file_from_path("foo.tpl.md")
    page.content_string = "Body set by an earlier plugin."
    return files
"""


def _build_collision_config(
    docs_dir: Path, site_dir: Path, config_path: Path, hook: Path | None = None
) -> MkDocsConfig:
    yaml_text = f"""
site_name: fixture
site_url: https://example.com/
docs_dir: {docs_dir}
site_dir: {site_dir}
use_directory_urls: true
theme:
  name: mkdocs
plugins:
  - zettelkasten:
      id_format: '{_PERMISSIVE_ID}'
"""
    if hook is not None:
        yaml_text += f"hooks: [{hook}]\n"
    return load_config(
        config_file=io.StringIO(yaml_text), config_file_path=str(config_path)
    )


class TestCollidingNoteOutputFlattening:
    def test_colliding_note_flattens_and_asset_and_links_survive(
        self, tmp_path: Path
    ) -> None:
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        (docs_dir / "foo.tpl").write_bytes(_COLLIDING_ASSET_BODY.encode())
        (docs_dir / "foo.tpl.md").write_text(_COLLIDING_NOTE)
        (docs_dir / "other.md").write_text(_OTHER_NOTE)
        (docs_dir / "md-link.md").write_text(_MD_LINK_NOTE)
        site_dir = tmp_path / "site"
        config = _build_collision_config(docs_dir, site_dir, tmp_path / "mkdocs.yml")

        build(config)

        asset_path = site_dir / "foo.tpl"
        assert asset_path.is_file()
        assert asset_path.read_bytes() == _COLLIDING_ASSET_BODY.encode()

        flat_html = site_dir / "foo.tpl.html"
        assert flat_html.is_file()
        assert "Body of the colliding note" in flat_html.read_text()

        other_html = (site_dir / "other" / "index.html").read_text()
        assert "https://example.com/foo.tpl.html" in other_html

        assert (site_dir / "other" / "index.html").is_file()

        md_link_html = (site_dir / "md-link" / "index.html").read_text()
        assert "https://example.com/foo.tpl.html" in md_link_html

    def test_colliding_note_space_in_filename_uses_dest_uri_not_url(
        self, tmp_path: Path
    ) -> None:
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        (docs_dir / "foo bar.tpl").write_text(_COLLIDING_ASSET_BODY)
        (docs_dir / "foo bar.tpl.md").write_text(_COLLIDING_NOTE)
        site_dir = tmp_path / "site"
        config = _build_collision_config(docs_dir, site_dir, tmp_path / "mkdocs.yml")

        build(config)

        assert (site_dir / "foo bar.tpl").is_file()
        assert (site_dir / "foo bar.tpl.html").is_file()

    def test_colliding_note_both_flat_and_dir_routes_occupied_raises(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        from mkdocs.exceptions import Abort

        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        (docs_dir / "foo.tpl").write_text(_COLLIDING_ASSET_BODY)
        (docs_dir / "foo.tpl.md").write_text(_COLLIDING_NOTE)
        (docs_dir / "foo.tpl.html.md").write_text(_OTHER_NOTE)
        site_dir = tmp_path / "site"
        config = _build_collision_config(docs_dir, site_dir, tmp_path / "mkdocs.yml")

        with pytest.raises(Abort):
            build(config)
        assert "foo.tpl.md" in caplog.text
        assert "foo.tpl.html.md" in caplog.text

    def test_colliding_note_flat_destination_exact_file_occupied_raises(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        from mkdocs.exceptions import Abort

        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        (docs_dir / "foo.tpl").write_text(_COLLIDING_ASSET_BODY)
        (docs_dir / "foo.tpl.md").write_text(_COLLIDING_NOTE)
        (docs_dir / "foo.tpl.html").write_text(_COLLIDING_ASSET_BODY)
        site_dir = tmp_path / "site"
        config = _build_collision_config(docs_dir, site_dir, tmp_path / "mkdocs.yml")

        with pytest.raises(Abort):
            build(config)
        assert "between foo.tpl.md and foo.tpl.html at foo.tpl.html" in caplog.text

    def test_colliding_note_ancestor_directory_occupied_raises(
        self, tmp_path: Path, caplog: pytest.LogCaptureFixture
    ) -> None:
        from mkdocs.exceptions import Abort

        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        (docs_dir / "foo.tpl").write_text(_COLLIDING_ASSET_BODY)
        (docs_dir / "foo.tpl.md").write_text(_COLLIDING_NOTE)
        child_dir = docs_dir / "foo.tpl.html"
        child_dir.mkdir()
        (child_dir / "child.md").write_text(_CHILD_NOTE)
        site_dir = tmp_path / "site"
        config = _build_collision_config(docs_dir, site_dir, tmp_path / "mkdocs.yml")

        with pytest.raises(Abort):
            build(config)
        assert "foo.tpl.md" in caplog.text
        assert "foo.tpl.html/child.md" in caplog.text

    def test_colliding_note_preserves_in_memory_content_from_earlier_plugin(
        self, tmp_path: Path
    ) -> None:
        from mkdocs.structure.files import Files

        from mkdocs_zettelkasten.plugin.plugin import ZettelkastenPlugin

        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        site_dir = tmp_path / "site"
        config = _build_collision_config(docs_dir, site_dir, tmp_path / "mkdocs.yml")

        (docs_dir / "foo.tpl").write_text(_COLLIDING_ASSET_BODY)
        asset = File(
            "foo.tpl",
            src_dir=str(docs_dir),
            dest_dir=str(site_dir),
            use_directory_urls=config.use_directory_urls,
        )
        generated_page = File(
            "foo.tpl.md",
            src_dir=None,
            dest_dir=str(site_dir),
            use_directory_urls=config.use_directory_urls,
        )
        generated_page.content_string = "Body supplied in memory, no file on disk.\n"
        files = Files([asset, generated_page])

        plugin = ZettelkastenPlugin()
        plugin._resolve_output_collisions(files, config)

        flattened = next(f for f in files if f.src_uri == "foo.tpl.md")
        assert flattened.dest_uri == "foo.tpl.html"
        assert flattened.src_dir is None
        assert flattened.content_string == "Body supplied in memory, no file on disk.\n"

    def test_colliding_note_keeps_content_override_of_disk_backed_file(
        self, tmp_path: Path
    ) -> None:
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        (docs_dir / "foo.tpl").write_text(_COLLIDING_ASSET_BODY)
        (docs_dir / "foo.tpl.md").write_text(_COLLIDING_NOTE)
        hook = tmp_path / "override_hook.py"
        hook.write_text(_CONTENT_OVERRIDE_HOOK)
        site_dir = tmp_path / "site"
        config = _build_collision_config(
            docs_dir, site_dir, tmp_path / "mkdocs.yml", hook=hook
        )

        build(config)

        html = (site_dir / "foo.tpl.html").read_text()
        assert "Body set by an earlier plugin" in html
        assert "Body of the colliding note" not in html

    def test_unrelated_note_directory_url_unaffected(self, tmp_path: Path) -> None:
        docs_dir = tmp_path / "docs"
        docs_dir.mkdir()
        (docs_dir / "foo.tpl").write_text(_COLLIDING_ASSET_BODY)
        (docs_dir / "foo.tpl.md").write_text(_COLLIDING_NOTE)
        (docs_dir / "other.md").write_text(_OTHER_NOTE)
        site_dir = tmp_path / "site"
        config = _build_collision_config(docs_dir, site_dir, tmp_path / "mkdocs.yml")

        build(config)

        assert (site_dir / "other" / "index.html").is_file()
        assert not (site_dir / "other.html").is_file()
