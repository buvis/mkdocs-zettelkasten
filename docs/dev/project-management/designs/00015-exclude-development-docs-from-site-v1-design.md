# Design: Keep development records out of the documentation site

## Architecture fit

Two layers. (1) MkDocs core: `exclude_docs` (MkDocs >= 1.5; project resolves 1.6.1) marks matching
files `InclusionLevel.EXCLUDED`, so they are not rendered, copied or put in the `search` index
as pages. (2) The plugin: in MkDocs 1.6 excluded files are **not** removed from `Files`; they are
still passed to `on_files` (`mkdocs/structure/files.py`, `Files.__iter__` yields them;
only `documentation_pages()` filters). The plugin iterates `Files` directly
(`zettel_parser.py:30-31` checks `is_documentation_page()`, which ignores inclusion;
`tags_service.py:87`; `page_links_to_zettels.py:42`), so excluded files still become
invalid/valid zettels and feed generated pages.

Measured on 2026-12-13 with a scratch config adding only `exclude_docs: /dev/`: the build
succeeds and renders no `dev/` pages, but `validation.html` lists ~40 `dev/project-management/...`
paths as links and `search/search_index.json` indexes that validation page's text. Config alone
therefore does not meet the PRD intent. Decision: also drop excluded files from `Files` at the
top of the plugin's `on_files`, one place, so every service, generated page and adapter is blind
to them. This is a deliberate, small change to plugin behavior: other vaults that use
`exclude_docs` stop leaking excluded notes into tags, validation, backlinks and graph. It is a
bug fix, not a feature, and vaults without `exclude_docs` are unaffected (`not_in_nav` and draft
inclusion levels are not touched).

`docs/dev/` stays tracked in git: exclusion is build-time only.

## Module placement

- Edit `mkdocs.yml`: add top-level `exclude_docs: |` with `/dev/` (anchored to `docs_dir`).
- Edit `mkdocs_zettelkasten/plugin/plugin.py` `on_files`: first statement removes excluded files.
- New `tests/e2e/test_public_docs_scope.py`: build-output regression. Needs the output dir
  (`default_site` yields only a URL, `tests/e2e/conftest.py:47`), so a module-scoped
  `built_site` fixture builds the default `ROOT/mkdocs.yml` via `conftest._build_site`. No browser.
- Edit `tests/plugin/` (the existing on_files/plugin test module found by the planner with
  `rg "on_files" tests/plugin`): one unit test that excluded files never reach the store.
- `CHANGELOG.md`: `### Fixed` entry, `**plugin**: files excluded with exclude_docs no longer
  appear in tags, validation or relationship pages`. Commit type `fix`.

## Interfaces & contracts

`mkdocs.yml` addition (verbatim):

```yaml
exclude_docs: |
  /dev/
```

`plugin.py`, first lines of `ZettelkastenPlugin.on_files(self, files: Files, /, *, config: MkDocsConfig) -> None`:

```python
for excluded in [f for f in files if f.inclusion is InclusionLevel.EXCLUDED]:
    files.remove(excluded)
```

(`File.inclusion` is `InclusionLevel`; `Files.remove(file)` exists in 1.6.
`pyproject.toml` pins `mkdocs>=1.6,<2`. Not `is_excluded()`: it also matches `DRAFT`,
which `mkdocs serve` still shows. Correction made during work, 2026-12-13.)

Test module `tests/e2e/test_public_docs_scope.py`, names verbatim:

```text
import json
from pathlib import Path

import pytest
from conftest import ROOT, ZETTEL_INSTALL, _build_site

FEATURE_PAGE = "20211123212328"  # docs/features/20211123212328.md

@pytest.fixture(scope="module")
def built_site(tmp_path_factory) -> Path: ...   # _build_site(ROOT / "mkdocs.yml", tmp_path_factory.mktemp("public-scope"))

def test_dev_subtree_is_not_rendered(built_site: Path) -> None: ...       # index.html exists AND not (built_site / "dev").exists()
def test_search_index_has_no_dev_locations(built_site: Path) -> None: ...  # docs non-empty AND no location startswith "dev/"
def test_generated_pages_do_not_list_dev_paths(built_site: Path) -> None: ...  # "project-management" absent from validation.html and tags.html and from search_index.json text
def test_install_guide_is_rendered_and_searchable(built_site: Path) -> None: ...  # f"{ZETTEL_INSTALL}/index.html" and location f"{ZETTEL_INSTALL}/"
def test_feature_page_is_rendered_and_searchable(built_site: Path) -> None: ...   # f"features/{FEATURE_PAGE}/index.html" and location f"features/{FEATURE_PAGE}/"
```

Search index path `built_site / "search" / "search_index.json"`, key `docs`, entry key `location`.
Assertions assume default `use_directory_urls` (mkdocs.yml sets none).

## Data flow

`mkdocs build` -> `docs_dir` scan -> `exclude_docs` marks `dev/**` EXCLUDED (still in `Files`)
-> plugin `on_files` removes EXCLUDED files first -> `ZettelService`, `TagsService`, features and
generated `.build/` pages (tags, validation) see only included files -> render -> `search` indexes
rendered pages -> `site/`.

## Reuse inventory

- `tests/e2e/conftest.py:_build_site`, `ROOT`, `ZETTEL_INSTALL`.
- MkDocs `exclude_docs`, `File.inclusion`, `InclusionLevel.is_excluded`, `Files.remove`.
- Greps tried: `exclude_docs`, `inclusion`, `is_documentation_page`, `for .* in files`, `rglob|os.walk|glob(` over `mkdocs_zettelkasten/plugin`. Nothing handles inclusion today.

## Alternatives considered

1. **Config only (`exclude_docs`).** Smallest diff, but measured to leave dev paths in
   `validation.html` and the search index. Rejected on evidence.
2. **Config + one filter in `on_files` (chosen).** Smallest diff that meets the intent; one
   place; fixes the same leak for every vault using `exclude_docs`. Extra size buys correctness.
3. Config + per-consumer filters (parser, tags, adapters). More code, easy to miss a consumer.
4. Move `docs/dev/` out of `docs_dir`. Breaks the tracked `docs/dev/project-management/` convention.
5. Disable validation in the demo. Loses a demo feature that e2e tests use.

## Risks & edge cases

- Another consumer reading `docs/` from disk (not via `Files`) would bypass the filter. Greps found none (`metadata_utils.extract_file_metadata` is called with paths from `Files` only, and the filter runs before).
- Wiki links from public pages to excluded notes become unresolved; `mkdocs build --strict` guards. No public page references dev (`rg "dev/|project-management" docs --glob '!docs/dev/**'` is empty).
- `exclude_docs` explicit `nav` entries are not used by this repo.
- Likely next changes: PRD 00036 (use MkDocs page URLs) and 00020 (fail loud on resolution) both read `Files`; the early filter makes them simpler. Nothing here boxes them in.
- Rollback is reverting the commit; no stateful change.
- Fail-first: before the edits the generated-pages test fails (dev paths present) and the dev-output test passes only after `exclude_docs`; run the module before any edit and record which tests fail.

## Test strategy outline

Fail-first run of the new e2e module before edits (expect `test_generated_pages_do_not_list_dev_paths` and `test_search_index_has_no_dev_locations` red). Add `exclude_docs` only: dev-output and locations turn green, generated-pages stays red (proves the config-only gap). Add the `on_files` filter: all green. Unit test in `tests/plugin/` builds a `Files` containing an EXCLUDED file and asserts it is absent from `Files` and the store after `on_files`. Then `make check`, `uv run mkdocs build --strict`, and `git ls-files docs/dev` non-empty.

## Review log

dispatch 1 (claude): cardinal-sin 0, blocker 0, non-blocker 4, question 2
- Reviewed the config-only draft. Its non-blockers (vacuous-pass guard, directory-URL assumption, rollback, extra build) are adopted above; its question that generated pages derive from filtered Files was wrong: measured otherwise, see Architecture fit.
dispatch 2 (codex): cardinal-sin 0, blocker 0, non-blocker 0, question 3
- Codex (no local tool access) correctly flagged that MkDocs 1.6 keeps EXCLUDED files in `Files` and that plugin consumers may leak; verified by a scratch build, design revised (filter in `on_files`).
- question: explicit `nav` entry to an excluded file is not used here.
- question: test should use the deployment config; it does (`ROOT / "mkdocs.yml"`).
