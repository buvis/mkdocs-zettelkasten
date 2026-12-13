---
prd: docs/dev/project-management/prds/wip/00020-fail-loud-relationship-resolution-v1.md
review: 1
date: 2026-12-13
head_sha: 65f2231860ed742ca891e1abcf96559aa2f118a1
codex_thread_id: 01a2713a-e15f-72c0-a40b-ccb88538c876
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: 9407c1e6
  carl: 2ad36535
---

# Review: 00020-fail-loud-relationship-resolution-v1

Diff range: `2f2d507963453e1e0f122288c2d5d18d6df06418..65f2231860ed742ca891e1abcf96559aa2f118a1`

codex_rung_guard: not fired

pack: ok. Consolidation: `consolidate_findings.py` (script), no ledger (cycle 1).

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [1/4] | 🟠 | Restoring an excluded file can replace a generated file at the same `src_uri`. If tags processing registers `tags.md` while an excluded source `tags.md` is hidden, the restore loop can put the excluded source back over the generated page. | mkdocs_zettelkasten/plugin/plugin.py:188 | general | BOB |
| R2 | [1/4] | 🟡 | The collision test checks ID substrings and the lookup result, so it still passes if the warning reports the wrong winner. Assert the full warning message or its ordered arguments. | tests/plugin/services/test_zettel_store.py:94 | 3 | BOB |
| R3 | [1/4] | 🟡 | The test looks up the store logger by the name of the logger it already imports. Use `zettel_store_module.logger` directly. | tests/plugin/services/test_zettel_store.py:82 | 3 | BOB |
| R4 | [1/4] | ⚪ | The new `try/finally` in `on_files` restores excluded files when `process_files` raises, but no test covers that path. Add one test with a service that raises, then assert `files.src_uris` still holds the excluded entries. | mkdocs_zettelkasten/plugin/plugin.py:183 | general | ALICE |
| R5 | [1/4] | ⚪ | The id assertions in the warning test are bare substring checks (`"7" in message`, `"12" in message`). An implementation that swapped the held and new ids, or named the wrong zettel in "using zettel", would still pass. Assert the record args or the full message, for example `warnings[0].args[1:] == (7, 12, 7)`. | tests/plugin/services/test_zettel_store.py:516 | 3 | ALICE |
| R6 | [1/4] | ⚪ | Scope: the diff range also carries the earlier `exclude_docs` fix. That is the `on_files` hide-then-restore change, the tightened e2e assertions, the third CHANGELOG bullet, the PRD 00015 deviation note, and the removal of hold stub 00095. None of it traces to PRD 00020. It is coherent and documented, so no action is needed beyond keeping it out of the 00020 acceptance scope. | N/A | general | ALICE |
| R7 | [1/4] | ⚪ | A filename tail can contain line breaks or terminal control characters. The warning renders them verbatim, which can split or obscure the diagnostic. | mkdocs_zettelkasten/plugin/services/zettel_store.py:49 | 3 | BOB |
| R8 | [1/4] | ⚪ | The evidence reports 497 passing checks and clean lint and type checks. It supplies no exit result for the required strict site build. | docs/dev/project-management/prds/wip/00020-fail-loud-relationship-resolution-v1.md:79 | general | BOB |

## Alice

Consensus lens (legacy engine). Three ⚪ Low findings (R4, R5, R6). Confirmed the three PRD 00020 behaviors match the design contract: the `PluginError` message names both features, the ambiguous-tail warning names the tail and both ids, and first-wins is kept. Confirmed removing the `f is not None` guard in `visit` is safe. Reported `uv run mkdocs build --strict` finished with no error but flagged her own check as unverified (no exit-code read, no known-hit control for the log search). Fail-first replay: all 6 touched tests fail against base.

R1: pass
R2: pass
R3: pass
R4: pass
R6: pass
R7: pass
R8: pass
R9: pass
R10: pass
R11: pass
R12: pass
R13: pass

## Blake

Blind lens (PRD-only, no diff). No issues found. Located the code himself and ran the three target test files (53 tests passed). Verified: `PluginError` on missing or disabled dependency with both names in the message and no warn-and-disable path; `resolve_features` signature and the circular-dependency `ValueError` untouched; the error reaching `on_config` with no try/except; first-wins kept on an ambiguous tail with a WARNING naming the tail, both ids and the winner; no new config option; the three test files; both CHANGELOG entries. Excluded commit 8a8c74a as PRD 00015's work.

B1-B19: all pass.

## Bob

Doubt lens (codex, static sandbox) plus de-slop. Five findings (R1, R2, R3, R7, R8).

FIX:
- Generated file replacement — `mkdocs_zettelkasten/plugin/plugin.py:188` — Restore excluded files only when their `src_uri` is vacant. Add a regression for an excluded source and generated tags page with the same URI.
- Warning winner assertion — `tests/plugin/services/test_zettel_store.py:94` — Assert the warning identifies 7 as the winner and 12 as the other zettel.
- Redundant logger lookup — `tests/plugin/services/test_zettel_store.py:82` — Attach the handler to the imported logger directly.
- Control characters in warning text — `mkdocs_zettelkasten/plugin/services/zettel_store.py:49` — Render the filename tail with `%r` so control characters appear as escapes.

VERIFY:
- Strict site build — Run `uv run mkdocs build --strict` at the reviewed revision and confirm exit status 0.

KNOWN:
- (none)

R1: fail
R2: pass
R3: pass
R4: fail
R6: pass
R7: fail
R8: pass
R9: pass
R10: pass
R11: pass
R12: pass
R13: pass

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass

Note on his rubric fails: R1 (test coverage) and R4 (integration) trace to his R1 finding about the restore loop; R7 (input validation) traces to his control-character finding. Both are recorded as findings above.

## Carl

Gemini backend (copilot CLI). No issues found. He ran `make check`, `uv run mkdocs build --strict` and `make test-e2e` himself and read `feature.py`, `plugin.py`, `zettel_store.py`, `conftest.py` and the store tests.

Carl also surfaced a pre-existing repo fact outside this diff: bare `uv run pytest` fails collection with an import-file mismatch between `tests/e2e/test_transclusion.py` and `tests/plugin/adapters/test_transclusion.py` (same module basename). `make check` scopes pytest to `tests/plugin/` and is unaffected. Not raised as a finding against this diff.

R1: pass
R2: pass
R3: pass
R4: pass
R6: pass
R7: pass
R8: pass
R9: pass
R10: pass
R11: pass
R12: pass
R13: pass

## Mechanical checks

- Tautological test shapes: 58 test functions checked in 4 files, no `[MECH]` line.
- Fail-first replay: 6 touched tests ran against base, 6 failed, 0 passed (1 base test file could not be collected, its tests fail there). Command: `uv run pytest`.

Verdict: 8 findings
Tests: 497 passed, 0 failed, 0 skipped (suite run this cycle)
