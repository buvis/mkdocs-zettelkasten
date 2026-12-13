---
prd: docs/dev/project-management/prds/wip/00030-rebuild-safety-regression-tests-v1.md
review: 1
date: 2026-12-13
head_sha: 70a2d40ab9a0eae5a9df11b85b7909786b045b61
codex_thread_id: 01a27171-ae4d-7371-90e5-fea7582d6229
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: 32528128
  carl: 68a4db5b
---

# Review: 00030-rebuild-safety-regression-tests-v1 (cycle 1)

Diff range: `dd1028fd6be27a1ca7ef1a50228f9ac574cd7d68..70a2d40ab9a0eae5a9df11b85b7909786b045b61`

codex_rung_guard: not fired

pack: ok. Consolidation: `consolidate_findings.py` (script). No ledger file exists (cycle 1), so `--ledger`/`--ledger-dismiss` were not passed. Full review of the PRD's whole work range. Carl ran on copilot, model `gemini-3.8-flash`.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [3/4] | 🟠 | `make lint` (and so `make check`) exits non-zero: `ruff format --check` wants to reformat the `GENERATED_NAMES = {...}` line in the python block of the design doc this PRD added. The fix is to wrap the set one element per line, as `tests/e2e/test_docs_dir_not_polluted.py` already does. | docs/dev/project-management/designs/00030-rebuild-safety-regression-tests-v1-design.md:156 | general | ALICE, BOB, CARL |
| R2 | [2/4] | 🟡 | The comparison loop silently skips any zettel id missing from cycle 2 (`if zid not in cycle2: continue`). If a rebuild dropped a note, the test would still pass. Replace it with `assert cycle1.keys() == cycle2.keys()` and drop the `continue`. This follows the "either-or hedge" concern in the checklist. | tests/plugin/test_rebuild_idempotency.py:150 | 1 | ALICE, BLAKE |
| R3 | [1/4] | 🟡 | The `make test` and `make test-e2e` Success Criterion is unverified by me because the test gate shows exit 2 with no summary. The caller should confirm that run. | N/A | general | BLAKE |
| R4 | [1/4] | 🟡 | The rebuild test skips missing IDs, so it can pass if cycle 2 loses all five notes. Assert the fixture IDs in both snapshots before comparing relationships. | tests/plugin/test_rebuild_idempotency.py:149 | 1 | BOB |
| R5 | [1/4] | 🟡 | List equality already checks length and order. Remove the separate length assertion and include the note ID and field in the equality assertion's failure message. | tests/plugin/test_rebuild_idempotency.py:153 | 1 | BOB |
| R6 | [1/4] | 🟡 | The in-memory config registers an unused plugin instance in MkDocs' process-wide cache. Set `plugins: []` for the direct-hook test and update the design's conflicting cache explanations. | tests/plugin/test_rebuild_idempotency.py:87 | 1 | BOB |
| R7 | [1/4] | 🟡 | The e2e suite was not rerun at the reviewed revision, so the PRD's `make test-e2e` gate remains open. Both new tests passed the base replay as the PRD requires. | N/A | general | BOB |
| R8 | [1/4] | 🟡 | Redundant length assertion and loose membership guard can mask dropped zettels across rebuild cycles; replace with direct dict comparison | tests/plugin/test_rebuild_idempotency.py:149 | 1 | CARL |
| R9 | [1/4] | 🟡 | Per-file loop assertion lacks path context in failure message; replace with list comprehension check | tests/e2e/test_docs_dir_not_polluted.py:24 | 2 | CARL |
| R10 | [1/4] | ⚪ | The return value of `plugin.load_config({...})` (errors, warnings) is discarded. An invalid option would be silently ignored. The cycle-1 nonempty assertions catch the practical cases, but an `assert not errors` is cheap. | tests/plugin/test_rebuild_idempotency.py:130 | 1 | ALICE |
| R11 | [1/4] | ⚪ | `docs_dir` and `site_dir` are interpolated unquoted into the YAML f-string. A tmp path with `:`, `#` or a leading special character would break parsing. Quote the values, for example with `json.dumps`. | tests/plugin/test_rebuild_idempotency.py:83 | 1 | ALICE |
| R12 | [1/4] | ⚪ | The non-pollution test passes vacuously if `DOCS_DIR` is missing or empty (`rglob` yields nothing), and the assert gives no failure message. Add `assert DOCS_DIR.is_dir()` and a message naming the offending path. | tests/e2e/test_docs_dir_not_polluted.py:25 | 2 | ALICE |
| R13 | [1/4] | ⚪ | `project-capsule.md` also gets unrelated edits (the "GitHub State" commit count and the lychee failure wording). They are outside this PRD's scope but harmless. | docs/dev/project-management/meta/project-capsule.md:150 | general | ALICE |
| R14 | [1/4] | ⚪ | The docs-dir test has no positive control showing that the five generated names are produced somewhere (for example under `.build/`). It proves only that the names are absent from `docs/`. That is what the spec asks for, but a build that quietly produced nothing would pass too. The sibling e2e tests likely cover that. | tests/e2e/test_docs_dir_not_polluted.py:24 | 2 | BLAKE |
| R15 | [1/4] | 🟡 | 1 touched test(s) pass against the pre-change code: test_generated_pages_never_written_to_docs_dir | tests/e2e/test_docs_dir_not_polluted.py | general | mech-check |
| R16 | [1/4] | 🟡 | 1 touched test(s) pass against the pre-change code: test_serve_rebuild_does_not_duplicate_backlinks | tests/plugin/test_rebuild_idempotency.py | general | mech-check |

Consolidation note: R2, R4 and R8 describe the same `if zid not in cycle2: continue` defect but were kept as separate rows by the script (different line anchors, 149 / 150). They are treated as one defect at the decision gate. R15 and R16 are the absorbed mechanical fail-first replay lines.

## Alice

Both new tests pass, and the idempotency test fails when cross-cycle state leaks: Alice patched `ZettelParser.parse_files` in a throwaway script to return cached `Zettel` objects across cycles, and the idempotency test then raised an `AssertionError`. She treated the fail-first replay pass as expected for guard tests whose Premise is "already true on unmodified code", not as tautology. She confirmed no production file changed, that `ruff check`/`ruff format --check` are clean on both new test files, that the e2e configs use `docs_dir: ../../../docs` with `.build` outside `docs/`, and that `make lint` fails only on the design doc.

Findings: R1, R2, R10, R11, R12, R13.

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

Blind lens, PRD only. Both required tests exist and pass on the current code; no production file changed; no spec violation found. He ran each named test individually (1 passed each), confirmed `git diff --stat 65c0652^ HEAD -- mkdocs_zettelkasten` is empty, and verified the three e2e fixtures exist in `tests/e2e/conftest.py` and that the workflow/graph configs point at the repo's real `docs/`. He did not run `make test` or `make test-e2e` and says so, because the staged test gate reported counts unavailable.

Findings: R2, R3, R14.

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

Doubt lens (codex, static-only sandbox), with the de-slop lens and the D1-D5 rubric. Findings: R1, R4, R5, R6, R7.

FIX:
- Formatting gate fails — docs/dev/project-management/designs/00030-rebuild-safety-regression-tests-v1-design.md:156 — Apply Ruff formatting to the fenced Python example.
- Missing notes evade comparison — tests/plugin/test_rebuild_idempotency.py:149 — Assert both snapshot key sets equal `{1, 2, 3, 4, 5}` and remove the skip branch.
- Length assertion repeats list equality — tests/plugin/test_rebuild_idempotency.py:153 — Use one equality assertion with the note ID and field.
- Config loads an unused cached plugin — tests/plugin/test_rebuild_idempotency.py:87 — Use `plugins: []` and update the design to describe the actual setup.

VERIFY:
- Confirm the e2e acceptance gate after rework — run `make test-e2e` and confirm `test_generated_pages_never_written_to_docs_dir` passes.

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

Backend `copilot`, model `gemini-3.8-flash` (recorded from the runner's stderr; no native fallback). Carl independently reproduced the `ruff format --check` failure on the design doc and ran `make lint`, `make typecheck`, `make test`, `make test-e2e` and `uv run mkdocs build --strict`. Findings: R1, R8, R9.

Carl also reported, outside the consolidated table, that `uv run pytest tests/` (the whole tree in one run, which no Makefile target does) fails collection with an import-file mismatch between `tests/e2e/test_transclusion.py` and `tests/plugin/adapters/test_transclusion.py`. Verified pre-existing and unrelated to this PRD: both files predate the PRD base commit (`git log` shows their last touches at 61563b2 / 61d1582), and `make test` and `make test-e2e` scope their runs to one tree each, so neither target hits it.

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

- Mechanical facts: computed for both new test files; no finding in this cycle contradicts the computed line counts (`_run_cycle` 27 lines, `test_serve_rebuild_does_not_duplicate_backlinks` 31 lines, `test_generated_pages_never_written_to_docs_dir` 10 lines — all inside the 50-line limit).
- Tautological test shapes: 2 test functions in 2 test files checked, no `[MECH]` line.
- Fail-first replay: 2 touched tests ran against the base commit `dd1028fd6be2`, 0 failed, 2 passed. Both produced a `[MECH]` line, absorbed as R15 and R16.

## Verification-check queue

One entry written to `docs/dev/project-management/reviews/00030-rebuild-safety-regression-tests-v1-checks-1.json`: Bob's VERIFY item, command `make test-e2e`, source `bob`. It is a single project test command, so it was queued rather than left as an ordinary finding.

## Test gate provenance

`make check` is the project gate. It ran this cycle at HEAD `70a2d40` through `review-stage`, and again through `autopilot verify`, and **exited 2 both times** — it aborts in its first step (`lint`) on the `ruff format --check` failure that finding R1 names, so the suite never runs under it and no counts line exists. `last-verification.json` was therefore not written. The counts below come from running `make test` (`uv run pytest tests/plugin/`) directly at the same HEAD: `498 passed in 0.93s`, ruff `check` clean, basedpyright clean. `make test-e2e` was run by Carl this cycle but its counts are not reproduced here; it is the queued check above and is re-run in the rework pass.

Verdict: 16 findings
Tests: 498 passed, 0 failed, 0 skipped (suite run this cycle)
