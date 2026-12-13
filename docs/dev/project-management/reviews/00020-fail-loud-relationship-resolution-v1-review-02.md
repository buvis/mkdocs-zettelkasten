---
prd: docs/dev/project-management/prds/wip/00020-fail-loud-relationship-resolution-v1.md
review: 2
date: 2026-12-13
head_sha: 3beb8c4073271fa886fa010c366aea7f5fd71493
codex_thread_id: 01a2713a-e15f-72c0-a40b-ccb88538c876
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: 567a9b39
  carl: 6c3da121
---

# Review: 00020-fail-loud-relationship-resolution-v1 (cycle 2)

Diff range: `65f2231860ed742ca891e1abcf96559aa2f118a1..3beb8c4073271fa886fa010c366aea7f5fd71493`

codex_rung_guard: not fired

pack: ok. Consolidation: `consolidate_findings.py` (script), ledger passed with `--ledger-dismiss BLAKE` (no Blake row was auto-dismissed). Incremental review of the cycle-1 rework; Bob resumed his cycle-1 codex thread.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [2/4] | 🟠 | Prior finding D1 (excluded file restored over a generated page with the same `src_uri`) is fixed in code but has no regression test. The product change is sound: `generated_uris` is read after `compute`/`export`, and the restore loop skips any claimed `src_uri`. It also avoids the mkdocs `Files.append` DeprecationWarning for a duplicate `src_uri`. The diff touches no test function. The fail-first replay was skipped, and `rg` finds no test in `tests/plugin/test_plugin.py` that holds an excluded `tags.md` while a generated `tags.md` is appended. Cycle-1 Bob asked for this regression: "Add a regression for an excluded source and generated tags page with the same URI." Without it, reverting the `if f.src_uri not in generated_uris` guard breaks nothing. Add a test beside `test_on_files_hides_excluded_files_from_services_only`. Build `Files` with an EXCLUDED `tags.md`, give `tags_service.process_files` a side effect that appends a generated `tags.md`, then assert `files.src_uris["tags.md"]` is the generated file. | tests/plugin/test_plugin.py:194 | 4 | ALICE, CARL |
| R2 | [2/4] | 🟡 | The `on_files` restore loop drops an excluded source without a log line. A user who excludes `tags.md` and also has the tags feature on gets no hint that the excluded file was shadowed by a generated page. The project fail-loud principle favors one `self.logger.debug` or `info` naming the skipped `src_uri`. Optional. | mkdocs_zettelkasten/plugin/plugin.py:209 | 4 | ALICE, BOB |
| R3 | [1/4] | 🟡 | `generated_uris` copies every URI in `Files` and includes ordinary source files. Check each excluded URI directly against `files.src_uris`. | mkdocs_zettelkasten/plugin/plugin.py:207 | 4 | BOB |
| R4 | [1/4] | ⚪ | Colliding zettels sharing a multi-segment tail (e.g. x/a/intro.md and y/a/intro.md) log one WARNING per shared suffix level ("intro" and "a/intro"), so one pair can produce several warnings. This matches the spec's "each time a filename tail is already held", but it may add noise in the dogfood vault. | mkdocs_zettelkasten/plugin/services/zettel_store.py:44 | 3 | BLAKE |
| R5 | [1/4] | ⚪ | The test for the collision warning only checks a single-segment tail ("intro"). It does not cover the per-level multi-warning behaviour or a repeat rebuild. | tests/plugin/services/test_zettel_store.py:71 | 3 | BLAKE |
| R6 | [1/4] | ⚪ | The branch history for plugin.py includes unrelated excluded-file restore changes (commits 8a8c74a and a70ea53). They are outside this PRD's scope, but I found no PRD-20 code in them. | mkdocs_zettelkasten/plugin/plugin.py:125 | general | BLAKE |
| R7 | [1/4] | ⚪ | Both dispatch metrics files record two completions with different durations for each of the same two reviewer IDs, making the recorded duration ambiguous. | docs/dev/project-management/autopilot/ledger/dispatch-metrics.jsonl:34 | general | BOB |

Consolidation note: R1 merged Alice's `tests/plugin/test_plugin.py:194` with Carl's `tests/plugin/test_plugin.py:214` after suffix stripping (same file, same defect).

## Alice

Consensus lens (legacy engine). Two findings (R1 🟠, R2 ⚪ — consolidated to 🟡 with Bob). Verified the cycle-1 🟠 (R1 of cycle 1) is fixed in code at `mkdocs_zettelkasten/plugin/plugin.py:203-210`: `generated_uris` is read after `compute`/`export`, the restore loop skips any claimed `src_uri`, and the `finally` still runs when a feature raises. Flagged that the fix ships with no regression test — reverting the guard breaks nothing. Confirmed the rework introduces no regression: features now run while excluded files are hidden, and no `export` reads `files` apart from append-only calls. Ran `uv run pytest tests/plugin/test_plugin.py`: 33 passed. CHANGELOG bullet present. No debug leftovers. `on_files` is 36 lines.

R1: fail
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

Blind lens (PRD-only, no diff, no history). Three ⚪ findings (R4, R5, R6), none against PRD 00020 acceptance criteria. Located the code himself and re-verified every PRD 00020 behavior: `PluginError` on a missing or disabled dependency naming both feature and dependency with no warn-and-disable path; `on_config` with no try/except; the per-tail WARNING naming the shared tail and both ids with lowest-id first-wins kept; no new config option; the replacement tests in `test_feature.py`, `test_plugin.py` and `test_zettel_store.py`; both CHANGELOG entries. Ran the three target test files: 53 passed. No Blake finding was ledger-dismissed.

B1-B19: all pass.

## Bob

Doubt lens (codex, static sandbox, resumed cycle-1 thread) plus de-slop. Three findings (R2, R3, R7).

FIX:
- Missing collision regression — `mkdocs_zettelkasten/plugin/plugin.py:209` — Add a test that registers a generated page at an excluded source URI. Assert that the generated page survives and that an unrelated excluded source is restored.
- Redundant URI snapshot — `mkdocs_zettelkasten/plugin/plugin.py:207` — Check `excluded_file.src_uri not in files.src_uris` inside the restore loop.
- Conflicting dispatch completions — `docs/dev/project-management/autopilot/ledger/dispatch-metrics.jsonl:34` — Reconcile IDs `9407c1e6` and `2ad36535` against the original dispatch results and retain one completion per ID in both copies.

VERIFY:
- (none)

KNOWN:
- (none)

R1: fail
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

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass

## Carl

Gemini backend (copilot CLI, model gemini-3.8-flash). One 🟡 finding, the same missing regression test Alice raised (merged into R1). He ran `make check`, a branch-coverage run on `plugin.py`, `uv run mkdocs build --strict` and `make test-e2e` himself, and probed mkdocs `Files.append` duplicate-`src_uri` behavior directly.

R1: fail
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

- Tautological test shapes: 0 test functions in 0 test files (the rework diff touches no test file), no `[MECH]` line.
- Fail-first replay: skipped (the diff touches no test function).

## Carry-forward checks (cycle 1)

- `uv run mkdocs build --strict` (queued cycle 1, Bob): run this cycle at HEAD `3beb8c4`, **exit 0**. The cycle-1 queue entry is stamped with that result, so it carries no finding forward.

## Test gate provenance

`make check` ran this cycle at HEAD and exited 0, but it emits no `PASS/FAIL/SKIP/EXIT` summary line, so both `review-stage` and `autopilot verify` reported `counts unavailable` and `last-verification.json` was not written. The counts below are read from the gate log `docs/dev/tmp/gate-00020-c2.log:113` (`497 passed in 0.66s`), plus ruff `All checks passed!` and basedpyright `0 errors, 0 warnings`.

Verdict: 7 findings
Tests: 497 passed, 0 failed, 0 skipped (suite run this cycle)
