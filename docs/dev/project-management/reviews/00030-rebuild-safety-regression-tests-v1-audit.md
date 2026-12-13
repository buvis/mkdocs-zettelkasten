# Decision Audit Log: 00030-rebuild-safety-regression-tests-v1

PRD: `00030-rebuild-safety-regression-tests-v1.md`
Started: 2026-12-13T22:32:37Z
Completed: 2026-12-13T22:32:37Z
Autonomous: 14  |  Deferred: 0  |  Doubts: 0

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: design

**Choice**: approved design for PRD 00030: two regression tests, no production change; idempotency test builds ZettelkastenPlugin() once and drives it through two on_config/on_files/on_page_markdown cycles with fresh self-contained MkDocsConfig (in-memory YAML, not config_file=None) each; docs-dir test reuses existing e2e site fixtures

**Rationale**: review (1 Claude + 1 Claude-fallback; codex sandbox unavailable both dispatches) found and fixed 3 blockers in dispatch 1 (config isolation via cwd mkdocs.yml fallback, plugin-instance identity across cfg[plugins], suggestion fixture reusing an already-linked pair); dispatch 2 found 0 blockers, only doc-accuracy nits, now fixed

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R1 (3/4, high): make lint and make check exit non-zero because ruff format --check wants to reformat the GENERATED_NAMES block in the design doc this PRD added

**Choice**: auto-fix in cycle 1 rework

**Rationale**: Clear mechanical fix in a doc this PRD created, additive-only, no signature/schema change; it is the only unresolved HIGH and blocks convergence

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R2/R4/R8 (one defect, 2/4 across reviewers, medium): the cycle-1 vs cycle-2 comparison loop skips any zettel id missing from cycle 2, so a rebuild that dropped a note would still pass

**Choice**: auto-fix in cycle 1 rework

**Rationale**: Clear mechanical fix: assert the snapshot key sets are equal and drop the continue branch; three reviewers named the same line

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R3 and R7 (medium): the PRD Success Criterion that make test and make test-e2e pass is unconfirmed at the reviewed revision

**Choice**: routed to verification: make test-e2e

**Rationale**: Bob's VERIFY item names the exact command; queued in 00030-rebuild-safety-regression-tests-v1-checks-1.json and run by the rework pass step 7, so no task is created for it

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R15 and R16 (medium, mech-check): both new tests pass against the pre-change code in the fail-first replay

**Choice**: discarded

**Rationale**: Premise-gated regression tests: the PRD requires both guarantees to already hold on unmodified production code and forbids production changes, so a base-commit pass is the specified outcome. Alice additionally proved the idempotency test can fail by patching ZettelParser.parse_files to leak state across cycles. Recorded in the ledger.

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R5, R6, R9, R10, R11, R12, R13, R14 (medium and low, each 1/4): assorted single-reviewer test-polish and scope notes

**Choice**: discarded

**Rationale**: Single-voice Medium or Low under the Phase 5 classification rule: never a task. All eight recorded in 00030-rebuild-safety-regression-tests-v1-ledger.json so a re-raise is auto-dismissed next cycle

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: `make lint` (and so `make check`) exits non-zero: `ruff format --check` wants to reformat the `GENERATED_NAMES = {...}` line in the python block of the design doc this PRD added. The fix is to wrap the set one element per line, as `tests/e2e/test_docs_dir_not_polluted.py` already does.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: The comparison loop silently skips any zettel id missing from cycle 2 (`if zid not in cycle2: continue`). If a rebuild dropped a note, the test would still pass. Replace it with `assert cycle1.keys() == cycle2.keys()` and drop the `continue`. This follows the "either-or hedge" concern in the checklist.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R1 cycle 2: both cycles could omit note 2 from the rebuild snapshots (tests/plugin/test_rebuild_idempotency.py:149)

**Choice**: discard

**Rationale**: single-voice [1/4]; the in-test fixture always creates notes 1-5, so neither cycle can omit note 2

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R2 cycle 2: docs-dir test has no positive control that the five pages are generated elsewhere (tests/e2e/test_docs_dir_not_polluted.py:25)

**Choice**: discard

**Rationale**: single-voice [1/4]; the reviewer itself states the PRD does not require it, out of scope

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R3 cycle 2: idempotency test has no mutation check proving it would fail without the reset (tests/plugin/test_rebuild_idempotency.py:151)

**Choice**: discard

**Rationale**: single-voice [1/4]; Alice demonstrated in cycle 1 that the test fails when cross-cycle state leaks

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R4 cycle 2: design doc still describes the old both-snapshots-intersection comparison (designs/00030-...-design.md:141)

**Choice**: discard

**Rationale**: single-voice [1/4]; the design doc is a per-PRD build artifact, and the PRD acceptance criteria name the tests, not the design prose

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R5 cycle 2: duplicate completion records per review dispatch id in dispatch-metrics.jsonl

**Choice**: discard

**Rationale**: single-voice [1/4] and out of scope; harness telemetry, not this PRD's work, and the PRD forbids changes outside its two test files

### [autonomous] 2026-12-13T22:32:37Z

**Decision**: R6 cycle 2: mech-check fail-first replay, test_serve_rebuild_does_not_duplicate_backlinks passes against pre-change code

**Choice**: discard

**Rationale**: settled deferral from cycle 1: premise-gated regression test; the PRD requires the guarantee to already hold on unmodified production code
