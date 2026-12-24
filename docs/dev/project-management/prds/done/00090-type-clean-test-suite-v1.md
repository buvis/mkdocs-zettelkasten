---
default_model: sonnet
model_tier_rationale: Mechanical annotations in test code; the gate is one command (`uv run pyright` exits 0) and the two config lines are given verbatim.
---

# Type-clean the test suite

## Problem

`pyright` reports **0 errors on the shipped package** (`mkdocs_zettelkasten/`) but **68
errors across `tests/`** (finding #10; re-measured 2026-12-10: 68 errors in 14 files). CI does not catch them: the lint job runs
`pyright mkdocs_zettelkasten/` (`.github/workflows/pr-check.yml:23`), scoped to the package. So the test
suite's type story is quietly broken.

The errors cluster in a few patterns:
- `_make_zettel_mock` accepts a too-narrow `path` type: call sites pass `str` where a
  `Path | PurePosixPath | None` is declared (`tests/plugin/adapters/test_prev_next_page.py`
  and others),
- `on_post_build`/`on_files` test calls pass a plain `dict` where `MkDocsConfig` is
  expected (`tests/plugin/test_plugin.py`),
- dev-script tests can't resolve their imports (`tests/scripts/test_check_contrast.py`,
  `tests/scripts/test_import_obsidian.py`).

## Solution

Fix the mechanical type errors in the test files, then widen both type gates to the whole repo so they go green-to-green. `.github/workflows/pr-check.yml` and the `Makefile` `typecheck` target both run `uv run pyright`, so `make check` and CI agree. CI is not reachable from the loop, so the gate change is checked in the files, not by a CI run. The real-`Zettel` test factory that used to be Scope item 2 is now its own PRD, 00092. Out of scope: rewriting passing tests that aren't type-broken, and changing production types.

## Requirements

### Must have
- `uv run pyright` (whole repo, unscoped) exits 0.
- The type-check step in `.github/workflows/pr-check.yml` reads `      - run: uv run pyright` (scope argument removed).
- The `typecheck` target in `Makefile` reads a tab followed by `uv run pyright` (scope argument removed).
- No new suppression comment (a pyright or mypy ignore marker) is added; fix the types instead.
- No production file under `mkdocs_zettelkasten/` changes.

### Nice to have
- None.

## Implementation

### Module: Test type fixes
- **Location**: `tests/plugin/conftest.py`, `tests/plugin/test_feature.py`, `tests/plugin/test_plugin.py`, `tests/plugin/adapters/test_prev_next_page.py`, `tests/plugin/adapters/test_transclusion.py`, `tests/plugin/services/test_page_transformer.py`, `tests/plugin/services/test_parallel_safety.py`, `tests/plugin/services/test_service_chains.py`, `tests/plugin/services/test_validation_service.py`, `tests/plugin/services/test_zettel_service.py`, `tests/plugin/utils/test_metadata_utils.py`, `tests/e2e/test_transclusion.py`, `tests/scripts/test_check_contrast.py`, `tests/scripts/test_import_obsidian.py`, `pyproject.toml`
- **Responsibility**: Make the 14 files with pyright errors (measured 2026-12-10) type-clean: widen `_make_zettel_mock`'s `path` parameter to accept `str`, type the mkdocs-config test doubles, and let pyright resolve the dev-script imports (through `pyproject.toml` if a path setting is needed).
- **Exports**: none (test code)

### Module: Type gates
- **Location**: `.github/workflows/pr-check.yml`, `Makefile`
- **Responsibility**: Run pyright on the whole repo in CI and in `make check`.
- **Exports**: none

### Dependencies
- Test type fixes: No dependencies (foundation)
- Type gates: Depends on [Test type fixes]

## Tasks

### Phase 0: Foundation
- [ ] Fix the test type errors (no deps). Premise: `uv run pyright` reports errors only in the 14 files listed under Test type fixes (68 errors on 2026-12-10; PRDs 00020 and 00060 edit some of these files first). Re-measure first; fix every error it reports, and report any file outside the list. - Acceptance: `uv run pyright` exits 0, no added line in `git diff -U0 -- tests pyproject.toml` matches the regex `(type|pyright):\s*ignore`, and `uv run pytest tests/plugin tests/scripts` passes.

### Phase 1: Core
- [ ] Widen both gates to the whole repo (depends on: Phase 0) - Acceptance: `rg -n "pyright mkdocs_zettelkasten" .github/workflows/pr-check.yml Makefile` returns nothing, and `rg -n "uv run pyright$" .github/workflows/pr-check.yml Makefile` returns one line in each file.

## Success Criteria

- `uv run pyright` exits 0 and `make check` passes.
- Both gate files run `uv run pyright` with no scope argument.
