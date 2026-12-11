---
catchup: force
default_model: sonnet
model_tier_rationale: Transcription per call site (rename plus import) in 15 named files; the risk is weakening existing tests, so each task pins an rg -c premise, forbids removing assert lines, and makes the implementer leave a mock-dependent test alone and report it.
---

# Replace the MagicMock zettel helper with a real-Zettel test factory

## Problem

The suite leans on `MagicMock` Zettels via `_make_zettel_mock` (`tests/plugin/conftest.py`), so **every new Zettel field must be manually added to the mock**: brittle, and the reason several type errors in the suite existed (finding #10, split out of PRD 00090 on 2026-12-10). A `MagicMock` also answers any attribute, so a test can pass against a field the real entity no longer has. On 2026-12-10, `rg -c "_make_zettel_mock" tests` counted 279 lines in 15 test files plus the definition in `tests/plugin/conftest.py`.

## Solution

Add a factory, `_build_zettel`, beside the mock in `tests/plugin/conftest.py`. It takes the same keyword-only parameters as `_make_zettel_mock` and returns a real `Zettel` built with `Zettel.from_parts` from a `ZettelMeta` and a `ZettelRelationships`, so a new field is added in one place and checked by the real types. Then migrate the 15 named files from the mock to the factory, a rename per call site plus the import, and delete the mock when no user is left. The scope is bounded to the files named below; a file not in the list is out of scope even if it starts using the mock later. This PRD runs after 00060, so the factory builds the `info` and `rels` surface that 00060 leaves.

## Requirements

### Must have
- `_build_zettel` in `tests/plugin/conftest.py` returns a real `Zettel` and accepts every keyword `_make_zettel_mock` accepts at the time this PRD runs.
- Migrate every call that can use a real zettel in these 15 files: `tests/plugin/adapters/test_prev_next_page.py`, `tests/plugin/adapters/test_transclusion.py`, `tests/plugin/test_preview_exporter.py`, `tests/plugin/services/test_backlink_processor.py`, `tests/plugin/services/test_link_resolver.py`, `tests/plugin/services/test_zettel_store.py`, `tests/plugin/services/test_sequence_service.py`, `tests/plugin/services/test_zettel_service.py`, `tests/plugin/services/test_validation_service.py`, `tests/plugin/services/test_tags_service.py`, `tests/plugin/services/test_workflow_service.py`, `tests/plugin/services/test_suggestion_service.py`, `tests/plugin/services/test_unlinked_mention_service.py`, `tests/plugin/services/test_outline_service.py`, `tests/plugin/services/test_graph_exporter.py`.
- Normalize a supplied path with `Path(path)`. Use `Path(rel_path)` when the caller omits it. Allow a caller to supply raw metadata at construction so tags tests can preserve read-only properties.
- No `assert` line is removed or changed in a migrated file.
- A test that needs `MagicMock` behavior from its zettel (a call assertion on it, an attribute the real `Zettel` does not have, or a write the real `Zettel` rejects that cannot move to factory setup) stays on the mock; the run reports each such test by name.
- `_make_zettel_mock` is deleted only when `rg -l "_make_zettel_mock" tests` lists `tests/plugin/conftest.py` alone.

### Nice to have
- None.

## Implementation

### Module: Test factory
- **Location**: `tests/plugin/conftest.py`, `tests/plugin/entities/test_zettel_composition.py`
- **Responsibility**: Build real, populated zettels for tests.
- **Exports**: `_build_zettel()`
- New symbols: `_build_zettel`, `test_build_zettel_returns_populated_real_zettel`

### Module: Migrated tests
- **Location**: `tests/plugin/adapters/test_prev_next_page.py`, `tests/plugin/adapters/test_transclusion.py`, `tests/plugin/test_preview_exporter.py`, `tests/plugin/services/test_backlink_processor.py`, `tests/plugin/services/test_link_resolver.py`, `tests/plugin/services/test_zettel_store.py`, `tests/plugin/services/test_sequence_service.py`, `tests/plugin/services/test_zettel_service.py`, `tests/plugin/services/test_validation_service.py`, `tests/plugin/services/test_tags_service.py`, `tests/plugin/services/test_workflow_service.py`, `tests/plugin/services/test_suggestion_service.py`, `tests/plugin/services/test_unlinked_mention_service.py`, `tests/plugin/services/test_outline_service.py`, `tests/plugin/services/test_graph_exporter.py`
- **Responsibility**: Use the factory instead of the mock; keep every assertion.
- **Exports**: none (tests)

### Dependencies
- Test factory: Depends on PRD 00060 for the real zettel surface and PRD 00090 for the whole-repo type gate.
- Migrated tests: Depends on [Test factory]

## Tasks

### Phase 0: Foundation
- [ ] Add `_build_zettel` and its test (no deps) - Acceptance: `uv run pytest tests/plugin/entities/test_zettel_composition.py -k test_build_zettel_returns_populated_real_zettel` passes. The test builds a zettel with every keyword set and asserts it is a `Zettel` (not a `MagicMock`) and that each value reads back through the real surface, with path values normalized.

### Phase 1: Core
- [ ] Migrate the adapter and plugin-level files (depends on: Phase 0). Premise: `rg -c "_make_zettel_mock"` gives 9, 16 and 14 lines for `tests/plugin/adapters/test_prev_next_page.py`, `tests/plugin/adapters/test_transclusion.py` and `tests/plugin/test_preview_exporter.py` (2026-12-10); if a count changed, migrate what exists and report the new count. - Acceptance: `rg -n "_make_zettel_mock" tests/plugin/adapters/test_prev_next_page.py tests/plugin/adapters/test_transclusion.py tests/plugin/test_preview_exporter.py` returns only the reported mock-dependent tests, `git diff -U0 --` on the three files shows no removed line that starts with `assert` after indentation, and `uv run pytest tests/plugin/adapters tests/plugin/test_preview_exporter.py` passes.
- [ ] Migrate the seven small service files (depends on: Phase 0). Premise: `rg -c "_make_zettel_mock"` gives 8, 17, 12, 2, 2, 2 and 2 lines for `tests/plugin/services/test_backlink_processor.py`, `tests/plugin/services/test_link_resolver.py`, `tests/plugin/services/test_zettel_store.py`, `tests/plugin/services/test_sequence_service.py`, `tests/plugin/services/test_zettel_service.py`, `tests/plugin/services/test_validation_service.py` and `tests/plugin/services/test_tags_service.py`; same rule on a changed count. - Acceptance: `rg -n "_make_zettel_mock"` on the seven files returns only the reported mock-dependent tests, `git diff -U0 --` on them shows no removed `assert` line, and `uv run pytest` on the seven files passes.
- [ ] Migrate the five large service files (depends on: Phase 0). Premise: `rg -c "_make_zettel_mock"` gives 42, 45, 43, 37 and 28 lines for `tests/plugin/services/test_workflow_service.py`, `tests/plugin/services/test_suggestion_service.py`, `tests/plugin/services/test_unlinked_mention_service.py`, `tests/plugin/services/test_outline_service.py` and `tests/plugin/services/test_graph_exporter.py`; same rule on a changed count. - Acceptance: `rg -n "_make_zettel_mock"` on the five files returns only the reported mock-dependent tests, `git diff -U0 --` on them shows no removed `assert` line, and `uv run pytest` on the five files passes.
- [ ] Delete `_make_zettel_mock` if no user is left (depends on: the three migration tasks) - Acceptance: when `rg -l "_make_zettel_mock" tests` lists only `tests/plugin/conftest.py`, the definition is gone and `rg -n "_make_zettel_mock" tests` returns nothing; otherwise the definition stays and the report names every remaining user.

## Success Criteria

- `make test` passes and `uv run pyright` exits 0.
- The migrated tests use the shared factory. The report names any remaining mock callers and why their setup needs the mock.
