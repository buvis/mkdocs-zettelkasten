---
prd: docs/dev/project-management/prds/wip/00080-extract-add-file-helper-v1.md
review: 1
date: 2026-12-14
head_sha: 33940b7a03c1ff92bfd0826677746f27a36b5d34
codex_thread_id: 01a27322-5a7e-7752-a595-a454b0d557a8
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: f5db2633
  carl: d3005428
---

# Review: 00080-extract-add-file-helper-v1

Diff range: `6948240c00b1dec4bf84d3d24d0a8faff75af302..33940b7a03c1ff92bfd0826677746f27a36b5d34`

codex_rung_guard: not fired

## Review Summary

Reviewed: 4 completed tasks (full review, cycle 1)
PRDs checked: 00080-extract-add-file-helper-v1.md
Scope: full review of the PRD's whole work range.

### Agent Status

- Alice: ✅ Available (Claude subagent, consensus lens, engine `legacy`)
- Blake: ✅ Available (Claude subagent, blind lens, PRD-only)
- Bob: ✅ Available (codex, doubt lens D1-D5 + de-slop, fresh thread `01a27322`)
- Carl: ✅ Available (gemini via copilot backend, UI/design specialist)
- Eve: ⏸️ Disabled (`doubt_reviewer` is `codex`; the codex rung guard did not fire — every task was implemented by claude or the orchestrator)

Engram pack: ok. Consolidation: `consolidate_findings.py` (script). No settled-decisions ledger (cycle 1). No mechanical `[MECH]` findings: 10 test functions checked for tautological shapes (none flagged); fail-first replay ran 0 touched tests because the new test file cannot be collected at base (its module does not exist there), which is the correct fail-first signal.

**Build-phase note carried into this review:** tasks 2 and 3 both recorded `review: failed:runner_unavailable` for their per-task review (a known OAuth/Keychain environment limitation, not a code defect), so the PRD-level lenses above are the only review coverage of those two diffs. Alice and Bob both read them; the task-2 Ivan deviation (`ctx`/`config` typed `Any` instead of `PipelineContext`/`MkDocsConfig`) was independently re-found by both and is row R1 below.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [2/4] | 🟡 | `export_json` types `ctx` and `config` as `Any`. The pre-change function and the design contract used `PipelineContext` and `MkDocsConfig` under `TYPE_CHECKING`. The Any typing is a type-safety regression (assumptions.md records it as Ivan's workaround, not a design choice). Restore the two TYPE_CHECKING imports. `Path` can then move under `TYPE_CHECKING` too, and `Path(ctx.tags_folder) / filename` can go back to `ctx.tags_folder / filename`, which is the original behavior. | mkdocs_zettelkasten/plugin/utils/build_output.py:28 | 2 | ALICE, BOB |
| R2 | [2/4] | 🟡 | The deletion-ledger row misstates the sizes. It says the helper is "13 lines" and its tests "170 lines". The files are 32 and 181 lines (13 is the coverage statement count). The +213 total is correct, but the parts do not sum to it. The row also uses internal jargon ("Devon's 3-exploit strengthening pass"). The 50 net lines removed from the five files is correct (62 deleted, 12 inserted). The overall result is +163 lines against the PRD's "~50-60 deleted" projection, which the row does say. | docs/dev/project-management/audit-results/deletion-ledger.md:11 | 4 | ALICE, BOB |
| R3 | [1/4] | 🟡 | `WorkflowService.add_to_build` (guard plus the new `add_generated_file_to_build` call) has no unit test. `tests/plugin` coverage reports workflow_service.py lines 89-92 as missed. The design doc claims "equivalent classes in the validation/workflow/tags service tests" exist, but `rg add_to_build tests` only finds test_outline_service.py. The design names argument transposition (`src_dir` vs `site_dir`) as the main risk. For workflow, only the gitignored before/after site diff and e2e would catch it. Add one test that asserts the appended File has `src_path=="workflow.md"`, `abs_src_path` under `output_folder` and `dest` under `site_dir`. | mkdocs_zettelkasten/plugin/services/workflow_service.py:92 | 3 | ALICE |
| R4 | [1/4] | 🟡 | Phase 1 acceptance `rg -n "import json\|write_text\|File" mkdocs_zettelkasten/plugin/pipeline_context.py` is meant to return nothing. It still returns two lines, where the word "File" appears in text only: the docstring at pipeline_context.py:36 and the log message at pipeline_context.py:45 (both say "File.url"). The module has no json import, no File import and no file I/O, so the intent is met. The literal check is not. | mkdocs_zettelkasten/plugin/pipeline_context.py:36 | 3 | BLAKE |
| R5 | [1/4] | 🟡 | The design claims the site comparison proves equivalence for all five registration paths, but the prescribed command excludes `validation.html`. Limit the proof claim to outputs covered by the command. | docs/dev/project-management/designs/00080-extract-add-file-helper-v1-design.md:291 | 4 | BOB |
| R6 | [1/4] | 🟡 | The main registration test checks only the destination prefix and repeats a property already guaranteed by the exact URL assertion. Assert the exact destination path and remove the trailing-slash assertion. | tests/plugin/utils/test_build_output.py:41 | 2 | BOB |
| R7 | [1/4] | 🟡 | Passing `None` as `Files` tests an incidental `AttributeError` for a caller outside the typed contract. Remove that case and retain the export tests for serialization and filesystem failures. | tests/plugin/utils/test_build_output.py:90 | 2 | BOB |
| R8 | [1/4] | ⚪ | Some tests pin Python or third-party behavior, not this change's intent. `test_surfaces_error_when_files_collection_is_missing` asserts the `AttributeError` raised by calling `.append` on None. `test_replaces_existing_file_with_same_path` pins mkdocs `Files.append` replace semantics, including a suppressed DeprecationWarning, so it may break on an mkdocs upgrade. `assert not added.url.endswith("/")` repeats the `added.url == expected_url` check on the line above it. They are not tautological, because all of them fail at base on the missing module, but they are low value and fragile. | tests/plugin/utils/test_build_output.py:90 | 2 | ALICE |
| R9 | [1/4] | ⚪ | The PRD lists tests/plugin/test_pipeline_context.py and tests/plugin/services/test_outline_service.py as call sites to touch. Neither changed, and nothing there needs it, since no test imports `export_json` from the old location. This is a spec-versus-diff mismatch with no functional effect. | tests/plugin/test_pipeline_context.py | 3 | BLAKE |
| R10 | [1/4] | ⚪ | I could not replay the before/after site diff, because `site/before` is gitignored and does not persist. The deletion ledger's claim of "byte-identical, exit 0" is unverified from my side. I did run `uv run mkdocs build --strict --site-dir /tmp/blake-site-after` on HEAD, but I did not check its exit code, so I can't call it a pass. My narrow test run (`tests/plugin/services`, `tests/plugin/test_pipeline_context.py`, `tests/plugin/utils`) gave 346 passed. I did not rerun the full suite or e2e, per the test gate. | docs/dev/project-management/audit-results/deletion-ledger.md:11 | 4 | BLAKE |

## Alice

Consensus lens (implementation-aware). Findings: R1, R2 (shared with Bob), R3, R8.

Checks Alice ran: `uv run pytest tests/plugin` → 632 passed; `ruff check` clean; the `File(...)` construction is now only in `build_output.py`; `pipeline_context.py` has no `json` import, no `write_text`, no `File(` construction; no stale `pipeline_context.export_json` references; the five call-site argument orders match the original code. She did not re-run the before/after site diff or e2e (site dirs are gitignored).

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

Blind lens (PRD-only; located the code himself). Findings: R4, R9, R10.

Confirmed correct by Blake: one generated-file `File(...)` construction, in `add_generated_file_to_build` (build_output.py:11), with `path`/`src_dir`/`dest_dir`/`use_directory_urls=False` and the append; the four service call sites (outline:61, validation:112, workflow:92, tags:119) all call the helper with unchanged method names and intact `RuntimeError` guards; `export_json` moved to build_output.py:28 with the same write-then-register order and the three feature imports updated; `pipeline_context.py` net 26 deleted lines with `export_json` and the json/`MkDocsConfig`/`Files` imports gone; both required test names present in `tests/plugin/utils/test_build_output.py`; the deletion-ledger row's 12-inserted/62-deleted figure matches `git diff --numstat`; no `.build/` location change, no new generated files, no new dependencies, no extra parameters.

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
B15: fail
B16: pass
B17: pass
B18: pass
B19: pass

## Bob

Doubt lens (D1-D5) plus de-slop, codex, static-only sandbox. Findings: R1, R2 (shared with Alice), R5, R6, R7.

R1: pass
R2: pass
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

FIX:
- Restore the export contract — mkdocs_zettelkasten/plugin/utils/build_output.py:28 — restore both type annotations and use `ctx.tags_folder / filename` directly.
- Correct the deletion ledger — docs/dev/project-management/audit-results/deletion-ledger.md:11 — record 163 net lines added, with 32 helper lines and 181 test lines.
- Narrow the equivalence claim — docs/dev/project-management/designs/00080-extract-add-file-helper-v1-design.md:291 — state that the comparison excludes the rendered validation page.
- Strengthen the registration assertion — tests/plugin/utils/test_build_output.py:41 — check the exact destination and remove the redundant slash check.
- Remove the invalid collection case — tests/plugin/utils/test_build_output.py:90 — retain the supported export failure tests.

VERIFY:
- (none)

KNOWN:
- (none)

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass

## Carl

UI/design specialist (gemini via the copilot backend). `[CARL] ✅ No issues found`. He read the context, pack and diff, ran `make check`, `make test-e2e`, `uv run mkdocs build --strict`, `uv run pytest tests/plugin/utils/test_build_output.py`, the pipeline_context leftover-import check, and read the five call sites, the three features and the deletion ledger. No frontend or design surface changed in this diff.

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

Verdict: 10 findings
Tests: 632 passed, 0 failed, 0 skipped (suite run this cycle)
