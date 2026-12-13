from pathlib import Path

import pytest

GENERATED_NAMES = {
    "tags.md",
    "outline.md",
    "validation.md",
    "workflow.md",
    "graph.json",
}
DOCS_DIR = Path(__file__).resolve().parents[2] / "docs"


@pytest.mark.usefixtures("default_site", "workflow_site", "graph_site")
def test_generated_pages_never_written_to_docs_dir() -> None:
    """Depend on the three fixtures (forces the default, workflow and graph
    site builds to run via the existing session-scoped ``_build_site``
    subprocess fixtures in ``tests/e2e/conftest.py`` -- the fixture values
    themselves, URLs of already-shut-down-at-teardown servers, are not read).
    Walk ``DOCS_DIR`` with ``Path.rglob("*")`` and assert no file's ``.name``
    is in ``GENERATED_NAMES``.
    """
    for path in DOCS_DIR.rglob("*"):
        assert path.name not in GENERATED_NAMES
