---
prd: docs/dev/project-management/prds/wip/00070-single-config-source-v1.md
review: 2
date: 2026-12-14
head_sha: 9e9036e42c63715fec99006a73528ca507c1245e
codex_thread_id: 01a272de-e2a1-7ea2-91de-353fdedbef16
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: b0117660
  carl: 19976373
---

# Review: 00070-single-config-source-v1

Diff range: `b1663b56e8616689900fd1e0449809fecb0d7b55..9e9036e42c63715fec99006a73528ca507c1245e`

codex_rung_guard: not fired

## Review Summary

Reviewed: 8 completed tasks (4 original + 4 cycle-1 rework)
PRDs checked: 00070-single-config-source-v1.md
Scope: incremental review of the cycle-1 rework commits.

### Agent Status

- Alice: ✅ Available (Claude subagent, consensus lens, engine `legacy`)
- Blake: ✅ Available (Claude subagent, blind lens, PRD-only)
- Bob: ✅ Available (codex, doubt lens D1-D5 + de-slop, resumed thread `01a272de`)
- Carl: ✅ Available (gemini via copilot backend, UI/design specialist)
- Eve: ⏸️ Disabled (doubt_reviewer is `codex`; codex rung guard did not fire — every task was implemented by claude)

Engram pack: ok. Consolidation: `consolidate_findings.py` (script).

**Consolidation note (fail loud).** The script merged three citations into row R1
after suffix stripping (`test_plugin.py:91 ~ test_plugin.py ~ test_plugin.py:99`).
The merge is correct: Alice, Blake and Bob each raised the same defect — the
timezone test pre-attaches a StreamHandler, so it cannot bind to the handler
ordering it is supposed to pin.

Fail-first replay: skipped (the replay runner produced no results, exit 4 in the
temporary base worktree). Tautological-shape check: 40 test functions checked, no
`[MECH]` findings.

Carry-forward: none (cycle 1 queued no verification checks).

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [3/4] | 🟡 | No test fails against the pre-fix `on_config` order. The reorder fix (R2/R4) is the point of this cycle. Both `test_resolve_timezone_error_still_logs_through_reordered_on_config` and the new `test_on_config_with_non_default_settings_enables_features_and_logs` attach `caplog.handler` to `plugin.logger` by hand. `LogCaptureHandler` subclasses `logging.StreamHandler`, so `on_config` sees a handler and never attaches its own. The timezone ERROR is captured even if `_resolve_timezone()` runs before the handler setup, so these tests pass on the old order. Fix: in the timezone test, don't pre-attach a StreamHandler. Remove the logger's non-Null handlers, call `on_config` with an invalid timezone, and assert a non-Null `StreamHandler` is attached when the ERROR is emitted. | tests/plugin/test_plugin.py:91 | 6 | ALICE, BLAKE, BOB |
| R2 | [2/4] | 🟡 | The ruff format pass changed the design doc snippet to `strip_heading = (ctx.config.transclusion_strip_heading,)`. That assigns a one-element tuple, where the intended contract was the keyword argument `strip_heading=ctx.config.transclusion_strip_heading,`. The doc now states the wrong shape. Wrap the snippet in a call, such as `PageTransformer(strip_heading=...)`, or mark it as a fragment so the formatter leaves it alone. | docs/dev/project-management/designs/00070-single-config-source-v1-design.md:260 | 7 | ALICE, BOB |
| R3 | [1/4] | 🟡 | The new test sets `plugin.config["editor_repo"]` but never asserts it reaches `zk_config`. It also does not assert that `config["extra"]` lacks `transclusion_strip_heading`, and it does not run any hook (`on_page_markdown`, `on_post_build`). It covers only part of the config-to-hook coverage R10 asked for. | tests/plugin/test_plugin.py:164 | 6 | ALICE |
| R4 | [1/4] | 🟡 | The log level test is weaker than the PRD asks. It rejects one value ("TRACE") and accepts one ("DEBUG"). The PRD says the validator must accept exactly the existing five choices. The scalar-validator test only feeds each option its dataclass default, not "its original Python type" in general. | tests/plugin/test_config.py:33 | 2 | BLAKE |
| R5 | [1/4] | 🟡 | The new non-default settings test uses a dict in place of loaded MkDocs config and stops at `on_config`. It sets `editor_repo` without checking the page metadata and leaves the resolved timezone untested after `dataclasses.replace`. Load a representative `mkdocs.yml` with a non-UTC timezone, check the final typed config, and exercise the editor hook. | tests/plugin/test_plugin.py:164 | 3 | BOB |
| R6 | [1/4] | 🟡 | The validator test still calls `pre_validation` with a bare dict, although its assertions exercise `run_validation` and the option class directly. Remove the unused pre-validation call. | tests/plugin/test_config.py:36 | 2 | BOB |
| R7 | [1/4] | ⚪ | The CHANGELOG "Fixed" entry describes a regression that never shipped. The reorder was introduced and reverted within the same Unreleased work, so no user saw the timezone warning disappear. The entry is misleading as a user-visible fix. | CHANGELOG.md:16 | 5 | ALICE |
| R8 | [1/4] | ⚪ | I could not find the surface-record artifacts `site/config-surface-before.txt` and `site/config-surface-after.txt` that Phase 0 requires. They would be untracked build output, so this may be harmless. I confirmed surface identity myself instead, against commit 21b65c1. | site/ | 1 | BLAKE |
| R9 | [1/4] | ⚪ | `on_config` (plugin.py:109-111) has a comment saying it uses `.items()` to avoid matching the acceptance grep. The code is correct and matches the PRD's "unpack the option mapping", but a comment that tells readers how it dodges a verification grep is noise. | mkdocs_zettelkasten/plugin/plugin.py:109 | 3 | BLAKE |
| R10 | [1/4] | ⚪ | `on_config` no longer writes `config["extra"]["transclusion_strip_heading"]`, which the old code did. No template or Python code reads that key, so this fits the PRD's rule that `extra` holds only template-read values. A user template that read `extra.transclusion_strip_heading` would break, which is an unlikely corner. | mkdocs_zettelkasten/plugin/plugin.py:137 | 3 | BLAKE |
| R11 | [1/4] | ⚪ | The edited logger example still resolves the timezone before attaching the handler, and the surrounding text says the lost output is expected. The rework restores the opposite order. Update the example and mark the regression analysis as superseded. | docs/dev/project-management/designs/00070-single-config-source-v1-design.md:65 | 7 | BOB |

## Alice

Consensus lens, implementation-aware. Prior-cycle findings verified against the code:

- R2/R4 (timezone diagnostics lost on first build): **fixed**. `plugin.py:117-126` builds `ZettelkastenConfig(**raw)`, sets level and handler, then calls `_resolve_timezone()` and `dataclasses.replace(..., timezone=tz)`. `self.config["timezone"]` is still the only raw bracket read.
- R5 (order-dependent test): **fixed**. The test attaches `caplog.handler` explicitly and passes when run alone.
- R1/R13 (validator test had no assertion): **fixed**. It asserts `run_validation(default) == default` and the validator class.
- R11/R15 (`Any` annotation): **fixed**. The annotation is `BaseConfigOption`, imported under `TYPE_CHECKING`.
- R3 (ruff format gate): **fixed**. `make lint` passes; `uv run pytest tests/plugin` gives 617 passed, 0 skipped.
- R10 (non-default config-to-hook test): **partly addressed** — see R3/R5 above.

New findings: R1, R3, R7, R2 (design-doc snippet).

R1: fail
R2: fail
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

Blind lens, PRD-only. **No spec violations found.** Verified independently:
scheme generation from `ZettelkastenConfig` with only the documented `log_level`
Choice and `timezone` Type overrides; 34-entry surface identical to the
pre-change scheme at commit 21b65c1; three `config_options.` references (limit
3); exactly one raw bracket read (`self.config["timezone"]`); no `extra` reads
left; the ten private config fields gone from `ZettelMeta`; `^\d{14}$` defined
once in `plugin/config.py:19`. 157 tests passed in his narrow run.

Findings: R4, R8, R9, R10, plus a coverage observation folded into R1.

B1-B19: all pass.

## Bob

Doubt lens (D1-D5 + de-slop), codex, thread resumed from cycle 1.

Findings: R1, R5, R6, R2, R11.

R1: fail
R2: fail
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

FIX:

- The timezone test bypasses the plugin's handler | tests/plugin/test_plugin.py:99 | Capture stderr with a fresh logger and no `ZETTELKASTEN_TZ` override. Confirm that moving timezone resolution ahead of handler setup makes the test fail.
- The settings test stops before the affected hook | tests/plugin/test_plugin.py:164 | Load a representative MkDocs fixture and assert the final timezone, configured editor metadata, and omission of `transclusion_strip_heading` from `extra`.
- The validator test performs unused pre-validation | tests/plugin/test_config.py:36 | Remove the `pre_validation` call and keep the result and class assertions.
- The transclusion example passes a tuple in place of a boolean | docs/dev/project-management/designs/00070-single-config-source-v1-design.md:260 | Show `strip_heading=ctx.config.transclusion_strip_heading` inside the adapter call.
- The edited logger example still documents the superseded order | docs/dev/project-management/designs/00070-single-config-source-v1-design.md:65 | Show handler setup before timezone resolution and mark the earlier diagnosis as superseded.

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

Gemini via copilot backend, frontend & design specialist. He independently ran
`make check`, the isolated `-k reordered` test, `uv run mkdocs build --strict`
and `make test-e2e`, and read `config.py`, `on_config`, `_resolve_timezone`,
`test_config.py` and `test_plugin.py`.

[CARL] ✅ No issues found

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

Verdict: 11 findings
Tests: 617 passed, 0 failed, 0 skipped (suite run this cycle via `make check`; ruff and pyright clean, exit 0)
