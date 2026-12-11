---
default_model: sonnet
model_tier_rationale: Test-only; both test files, both test names and the asserted fields are pinned, and the Premise tells the implementer to stop rather than change production code.
---

# Prove rebuild safety with regression tests

## Problem

The maintainer's specific fear ("the latest features feel out of control", finding #7) maps to one
untested behavior: **does running the plugin twice with the same plugin instance (as `mkdocs serve`
does on every file save) stay correct?** The relationship features (backlinks, unlinked
mentions, moc_parents, suggestions, sequence trees) all populate per-zettel lists during `on_files`. If any of that state is not reset on re-entry, a serve rebuild would
accumulate duplicates.

The current behavior is believed correct (`mkdocs_zettelkasten/plugin/plugin.py:182-190` rebuilds the pipeline
context `_ctx` each `on_files`), but **no test proves it.** Separately, generated pages are
written to a gitignored `.build/` dir and added via mkdocs `File` objects (verified safe),
but nothing guards against a regression that starts writing them into `docs/`.

Without these two tests, every new relationship feature is a fresh chance to reintroduce a
rebuild-duplication bug that unit tests (single-pass) will never catch. That is the source
of the "out of control" feeling, and it is closeable with tests.

## Solution

Add two guarantee tests that pass on the current code. The first drives the plugin through two full `on_config → on_files → on_page_markdown` cycles on one plugin instance and one source set. Each cycle gets fresh MkDocs config, files and pages, as in `mkdocs serve`. Compare copies of the relationship data, since the second cycle may replace or mutate shared state. The second builds the sites that produce every generated page and asserts that none of them landed under the source `docs/` tree. The tests protect the behavior; they do not change it. Out of scope: fixing any bug these tests reveal (see the Premise) and reworking the `.build/` output location.

## Requirements

### Must have
- Premise: both guarantees hold on the current code. If a new test fails against unmodified production code, stop and report the failing assertion; do not change production code.
- `test_serve_rebuild_does_not_duplicate_backlinks` asserts that a zettel's `backlinks`, `unlinked_mentions`, `moc_parents`, `suggested_links` and `sequence_children` have the same length and content after cycle 2 as after cycle 1. Enable suggestions and make every covered relation nonempty on at least one fixture note. Use explicit aliases for fixture wiki links so the test does not depend on the 00035 alias fix.
- `test_generated_pages_never_written_to_docs_dir` asserts that no `tags.md`, `outline.md`, `validation.md`, `workflow.md` or `graph.json` exists anywhere under `docs/` after the default, workflow and graph sites are built.
- No production file changes.

### Nice to have
- None.

## Implementation

### Module: Serve-rebuild idempotency test
- **Location**: `tests/plugin/test_rebuild_idempotency.py`
- **Responsibility**: Run two plugin cycles on one instance and compare the per-zettel relationship lists. Reuse the harness style of `tests/plugin/services/test_service_chains.py`.
- **Exports**: none (test module)
- New symbols: `test_serve_rebuild_does_not_duplicate_backlinks`

### Module: Docs-dir non-pollution test
- **Location**: `tests/e2e/test_docs_dir_not_polluted.py`
- **Responsibility**: Use the session-scoped `default_site`, `workflow_site` and `graph_site` fixtures from `tests/e2e/conftest.py`, then search `docs/` for the five generated names.
- **Exports**: none (test module)
- New symbols: `test_generated_pages_never_written_to_docs_dir`

### Dependencies
- Serve-rebuild idempotency test: No dependencies (foundation)
- Docs-dir non-pollution test: No dependencies (foundation)

## Tasks

### Phase 0: Foundation
- [ ] Add the serve-rebuild idempotency test (no deps) - Acceptance: `uv run pytest tests/plugin/test_rebuild_idempotency.py -k test_serve_rebuild_does_not_duplicate_backlinks` passes with no production change. A failure on unmodified code is a Premise failure: stop and report the assertion.

### Phase 1: Core
- [ ] Add the docs-dir non-pollution test (no deps) - Acceptance: `uv run pytest tests/e2e/test_docs_dir_not_polluted.py -k test_generated_pages_never_written_to_docs_dir` passes with no production change. A failure on unmodified code is a Premise failure: stop and report the assertion.

## Success Criteria

- Both named tests pass on the current code. No file under `mkdocs_zettelkasten/` changes: `git diff --stat` from the PRD's base commit, limited to `mkdocs_zettelkasten`, is empty.
- `make test` and `make test-e2e` pass.
