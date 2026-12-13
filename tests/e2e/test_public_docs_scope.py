"""The public site must not publish the development records under docs/dev/."""

import json
from pathlib import Path

import pytest
from conftest import ROOT, ZETTEL_INSTALL, _build_site

FEATURE_PAGE = "20211123212328"  # docs/features/20211123212328.md


@pytest.fixture(scope="module")
def built_site(tmp_path_factory) -> Path:
    # Needs the output directory, which the URL-only default_site fixture hides.
    return _build_site(ROOT / "mkdocs.yml", tmp_path_factory.mktemp("public-scope"))


def _search_docs(site: Path) -> list[dict]:
    docs = json.loads((site / "search" / "search_index.json").read_text())["docs"]
    assert docs, "search index is empty"
    return docs


def test_dev_subtree_is_not_rendered(built_site: Path) -> None:
    assert (built_site / "index.html").is_file()
    assert not (built_site / "dev").exists()


def test_search_index_has_no_dev_locations(built_site: Path) -> None:
    locations = [d["location"] for d in _search_docs(built_site)]
    assert not [loc for loc in locations if loc.startswith("dev/")]


def test_generated_pages_do_not_list_dev_paths(built_site: Path) -> None:
    index_text = (built_site / "search" / "search_index.json").read_text()
    assert "project-management" not in index_text
    for page in ("validation.html", "tags.html"):
        assert "project-management" not in (built_site / page).read_text()


def test_install_guide_is_rendered_and_searchable(built_site: Path) -> None:
    assert (built_site / ZETTEL_INSTALL / "index.html").is_file()
    locations = [d["location"] for d in _search_docs(built_site)]
    assert any(loc.startswith(f"{ZETTEL_INSTALL}/") for loc in locations)


def test_feature_page_is_rendered_and_searchable(built_site: Path) -> None:
    assert (built_site / "features" / FEATURE_PAGE / "index.html").is_file()
    locations = [d["location"] for d in _search_docs(built_site)]
    assert any(loc.startswith(f"features/{FEATURE_PAGE}/") for loc in locations)
