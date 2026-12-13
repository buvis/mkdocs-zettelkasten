---
prd: docs/dev/project-management/prds/wip/00030-rebuild-safety-regression-tests-v1.md
review: 2
date: 2026-12-13
head_sha: c82f456a58630c06485e39d0b0c0a03a409f74b0
codex_thread_id: 01a27171-ae4d-7371-90e5-fea7582d6229
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: 4a87154e
  carl: 54397f44
---

# Review: 00030-rebuild-safety-regression-tests-v1 (cycle 2)

Diff range: `70a2d40ab9a0eae5a9df11b85b7909786b045b61..c82f456a58630c06485e39d0b0c0a03a409f74b0`

codex_rung_guard: not fired

pack: ok. Consolidation: `consolidate_findings.py` (script), run with `--ledger` and `--ledger-dismiss BLAKE` against the 12-entry cycle-1 ledger. Incremental review of the rework since cycle 1 (`--since 70a2d40`), with the prior cycle's consolidated findings handed to Alice, Bob and Carl for resolution checks. Bob resumed his cycle-1 codex thread (`--resume-thread 01a27171`). Carl ran on copilot. Carry-forward: the cycle-1 verification-check queue holds one entry (`make test-e2e`) with `result.exit = 0`, so nothing was carried forward as a finding.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [1/4] | 🟡 | The new key check catches notes lost on rebuild, but both cycles can omit note 2 and still pass. The other four notes can populate all five relationship fields, leaving the explicit `1 → 2` backlink untested. Assert that the first snapshot contains all five fixture IDs. | tests/plugin/test_rebuild_idempotency.py:149 | 1 | BOB |
| R2 | [1/4] | ⚪ | The docs-dir test never checks that the default, workflow and graph builds actually generated the five pages elsewhere, such as `site_dir`. If a config change stopped generating them, the test would still pass. The PRD does not require this check. | tests/e2e/test_docs_dir_not_polluted.py:25 | 2 | BLAKE |
| R3 | [1/4] | ⚪ | The idempotency test builds fresh zettels each `on_files`, so it detects duplication only through shared or persisted state. That is what the PRD asks for, but the test has no mutation check proving it would fail if the reset were removed. The assertions also carry no failure messages, apart from the cycle-1 non-empty check. | tests/plugin/test_rebuild_idempotency.py:151 | 1 | BLAKE |
| R4 | [1/4] | ⚪ | The design still describes comparing IDs present in both snapshots. Document the new requirement that both snapshots contain the same IDs. | docs/dev/project-management/designs/00030-rebuild-safety-regression-tests-v1-design.md:141 | 4 | BOB |
| R5 | [1/4] | ⚪ | Both dispatch logs record two successful completions with different end times for each cycle-1 review dispatch. Each dispatch needs one authoritative completion record. | docs/dev/project-management/autopilot/ledger/dispatch-metrics.jsonl:71 | general | BOB |
| R6 | [1/4] | 🟡 | 1 touched test(s) pass against the pre-change code: test_serve_rebuild_does_not_duplicate_backlinks | tests/plugin/test_rebuild_idempotency.py | general | mech-check |

R6 is the absorbed mechanical fail-first replay line from this cycle's context. No CRITICAL and no HIGH finding was raised by any lens this cycle.

## Alice

Implementation-aware consensus lens, incremental. Both cycle-1 blockers are resolved: the design doc's `GENERATED_NAMES` set is now one element per line and `make lint` exits clean (`ruff check` passed, `ruff format --check` reported 208 files already formatted); the silent-skip branch in `tests/plugin/test_rebuild_idempotency.py:149` is gone and replaced by `assert cycle1.keys() == cycle2.keys()`, with the test still passing. She confirmed the rework introduced no regression and changed no production file — the rest of the diff is autopilot state and review artifacts. She re-raised none of the settled entries, and notes she did not run `make test-e2e` herself.

Findings: none.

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

Blind lens, PRD only. No spec violation found. He ran `uv run pytest tests/plugin/test_rebuild_idempotency.py` (1 passed) and `uv run pytest tests/e2e/test_docs_dir_not_polluted.py` (1 passed, 4.86s), confirmed `tests/e2e/conftest.py`'s `_build_site` uses `check=True` so the e2e fixture really builds the three sites, verified `git diff --stat 65c0652~1 HEAD -- mkdocs_zettelkasten` is empty (no production change), and swept with `rg --no-ignore --hidden` for the five generated names under `docs/`, finding none. He walked both pinned test names and locations against the PRD line by line, including the new cross-cycle key assertion at line 149, and found no extra features, new dependencies or out-of-scope changes. He did not rerun the full suites, citing the staged test-gate block.

Findings: R2, R3 (both ⚪).

B1: pass
B2: pass
B3: pass
B4: pass
B5: pass
B6: pass
B7: pass
B8: pass
B9: pass
B10: pass
B11: pass
B12: pass
B13: pass
B14: pass
B15: pass
B16: pass
B17: pass
B18: pass
B19: pass

## Bob

Doubt lens (codex, static-only sandbox), resumed on his cycle-1 thread, with the de-slop lens and the D1-D5 rubric. Findings: R1, R4, R5.

FIX:
- Both cycles can omit note 2. At `tests/plugin/test_rebuild_idempotency.py:149`, assert that cycle 1 contains IDs 1 through 5 and retain the cycle-to-cycle key check.
- The design omits the key check. At `docs/dev/project-management/designs/00030-rebuild-safety-regression-tests-v1-design.md:141`, document the key check before the list comparison.
- Two completion records share each review dispatch ID. At `docs/dev/project-management/autopilot/ledger/dispatch-metrics.jsonl:71`, keep one completion per dispatch and mirror the correction in the companion log.

VERIFY:
- (none)

KNOWN:
- (none)

R1: pass
R2: fail
R3: pass
R4: pass
R6: pass
R7: pass
R8: pass
R9: fail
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

Backend `copilot` (recorded from the runner's stderr; no native fallback). Carl read both test files and the rework diff, then ran `make lint`, `make typecheck`, `make test`, `make check`, `make test-e2e` and `uv run mkdocs build --strict`, and confirmed `git diff --stat dd1028fd6be2..HEAD -- mkdocs_zettelkasten` is empty. All commands passed.

Findings: none.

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

- Mechanical facts: computed for the changed test file; no finding in this cycle contradicts the computed line counts.
- Tautological test shapes: no `[MECH]` line.
- Fail-first replay: 1 touched test replayed against the base commit `70a2d40`, 0 failed, 1 passed — absorbed as R6. This is the same premise-gated fact the cycle-1 ledger already settled (the PRD's Premise requires the guarantee to hold on unmodified production code and forbids any production change), and Alice demonstrated in cycle 1 that the test does fail when cross-cycle state leaks.

## Verification-check queue

Bob's VERIFY bucket is empty this cycle and no other doubt lens ran, so no entry was queued and no `-checks-2.json` file was written. The cycle-1 queue entry (`make test-e2e`) already passed with exit 0, and Carl independently re-ran `make test-e2e` at this HEAD.

## Test gate provenance

`make check` is the project gate. It ran this cycle at HEAD `c82f456` through `review-stage` and again through `autopilot verify`, and **exited 0 both times**, but neither run emitted a PASS/FAIL/SKIP summary line that `cli/gate.py`'s `TESTS_RE` accepts, so `autopilot verify` returned exit 3 (`counts unavailable`) and wrote no `last-verification.json`. The counts below come from running `make test` (`uv run pytest tests/plugin/`) directly at the same HEAD: `498 passed in 0.51s`, ruff `check` clean, ruff `format --check` clean, basedpyright clean. Carl additionally ran `make test-e2e` and `uv run mkdocs build --strict` at this HEAD; both passed.

Verdict: 6 findings
Tests: 498 passed, 0 failed, 0 skipped (suite run this cycle)
