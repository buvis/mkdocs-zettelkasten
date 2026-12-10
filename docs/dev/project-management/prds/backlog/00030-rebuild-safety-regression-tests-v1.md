# 00030 — Prove rebuild safety with regression tests

**Phase:** P1 (correctness) · **Depends on:** none · **Size:** S–M

## Problem (finding #7)

The maintainer's specific fear — "the latest features feel out of control" — maps to one
untested behavior: **does running the plugin twice on the same store (as `mkdocs serve`
does on every file save) stay correct?** The relationship features (backlinks, unlinked
mentions, moc_parents, suggestions, sequence trees) all *append* to per-zettel lists
during `on_files`. If any of that state is not reset on re-entry, a serve rebuild would
accumulate duplicates.

The current behavior is believed correct — `mkdocs_zettelkasten/plugin/plugin.py:182-190` rebuilds the pipeline
context `_ctx` each `on_files` — but **no test proves it.** Separately, generated pages are
written to a gitignored `.build/` dir and added via mkdocs `File` objects (verified safe),
but nothing guards against a regression that starts writing them into `docs/`.

Without these two tests, every new relationship feature is a fresh chance to reintroduce a
rebuild-duplication bug that unit tests (single-pass) will never catch. That is the source
of the "out of control" feeling, and it is closeable with tests.

## Scope (one session)

1. **Serve-rebuild idempotency test.** Drive the plugin through two full
   `on_config → on_files → on_page_markdown` cycles against the same source set (mirroring
   what serve does), then assert that a zettel's `backlinks`, `unlinked_mentions`,
   `moc_parents`, `suggested_links`, and `sequence_children` have identical length and
   content after cycle 2 as after cycle 1 — no duplication, no growth. Prefer a
   plugin-level or service-chain test (see `tests/plugin/services/test_service_chains.py`
   for the existing harness) over a full e2e for speed.
2. **Docs-dir non-pollution test.** After a build, assert that no generated artifact
   (`tags.md`, `outline.md`, `validation.md`, `workflow.md`, `graph.json`) has appeared
   under the source `docs/` tree. An e2e-level check using the existing session-scoped
   build fixture is the natural home.

## Out of scope

- Fixing any bug these tests might reveal — see the Premise under Acceptance criteria (the
  point of this PRD is the *guarantee*, established while the behavior is believed
  correct).
- Reworking the `.build/` output location.

## Acceptance criteria

- Both tests pass on current `master` (they encode a guarantee, not a bug fix — so they
  pass green, and their value is preventing future regressions).
- Premise: both guarantees hold on the current code. If a new test fails against
  unmodified production code, stop and report the failing assertion; do not change
  production code.
- Tests are named for the rule they enforce (e.g.
  `test_serve_rebuild_does_not_duplicate_backlinks`,
  `test_generated_pages_never_written_to_docs_dir`).
- New symbols: `test_serve_rebuild_does_not_duplicate_backlinks`, `test_generated_pages_never_written_to_docs_dir`

## Downstream impact

None (test-only). Indirectly protects the docs site from a rebuild-duplication regression.
