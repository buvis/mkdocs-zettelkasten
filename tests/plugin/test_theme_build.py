"""Rules that only a full build with the real theme can prove."""

from __future__ import annotations

import io
from typing import TYPE_CHECKING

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
