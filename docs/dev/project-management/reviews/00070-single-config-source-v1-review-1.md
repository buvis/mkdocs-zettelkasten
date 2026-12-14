---
prd: docs/dev/project-management/prds/wip/00070-single-config-source-v1.md
review: 1
date: 2026-12-14
head_sha: b1663b56e8616689900fd1e0449809fecb0d7b55
codex_thread_id: 01a272de-e2a1-7ea2-91de-353fdedbef16
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: eb680317
  carl: 4d0ce1d1
---

# Review: 00070-single-config-source-v1

Diff range: `81fd939..b1663b56e8616689900fd1e0449809fecb0d7b55`

codex_rung_guard: not fired

## Review Summary

Reviewed: 4 completed tasks
PRDs checked: 00070-single-config-source-v1.md

### Agent Status

- Alice: ✅ Available (Claude subagent, consensus lens, engine `legacy`)
- Blake: ✅ Available (Claude subagent, blind lens, PRD-only)
- Bob: ✅ Available (codex, doubt lens D1-D5 + de-slop)
- Carl: ✅ Available (gemini via copilot backend, UI/design specialist)
- Eve: ⏸️ Disabled (doubt_reviewer is `codex`; codex rung guard did not fire — all four tasks were implemented by claude)

Engram pack: ok. Consolidation: `consolidate_findings.py` (script).

**Consolidation note (fail loud).** The script reported two suffix-stripped
citation merges. The second (`...-design.md:55 ~ ...-design.md:68`) is correct —
Bob and Carl raised the same ruff-format gate failure. The first
(`plugin.py:107 ~ plugin.py:61`) is **wrong**: it folded Bob's separate
medium-severity log-level-default finding into the high-severity timezone row.
That finding is restored by hand below as R22, so no reviewer finding is lost.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [4/4] | 🟡 | `test_each_scheme_validator_accepts_its_dataclass_default` has no assertion; it only proves nothing raises. It also calls `pre_validation` with a bare dict. Assert `option.run_validation(default) == default` for each option, and assert the validator class for the typed options. | tests/plugin/test_config.py:33 | 2 | ALICE, BLAKE, BOB, mech-check |
| R2 | [2/4] | 🟠 | PRD Risks says moving the reads to `zk_config` "must keep the timezone warnings visible". The reorder breaks that. `_resolve_timezone()` now runs before the logger handler is attached. On every one-shot `mkdocs build`, "Invalid timezone" and "Could not detect system timezone" are logged but never shown. The design doc accepts this regression, but that overrides the PRD wording. A fix that keeps one raw read: build `ZettelkastenConfig(**raw)` first (the `timezone` field falls back to its UTC default), set the level and handler, then call `_resolve_timezone()` and `dataclasses.replace(self.zk_config, timezone=tz)`. This restores the old logging order. | mkdocs_zettelkasten/plugin/plugin.py:107 | 3 | ALICE, BOB |
| R3 | [2/4] | 🟠 | The supplied `make check` result exits 2 because Ruff would reformat Python snippets in the new design document. The check gate is red. | docs/dev/project-management/designs/00070-single-config-source-v1-design.md:55 | general | BOB, CARL |
| R4 | [1/4] | 🟠 | Timezone warnings and errors are lost on the first `on_config`. `_resolve_timezone()` now runs at line 107, before the stream handler is added (lines 118-123). The logger has only a NullHandler and propagate=False, so "Invalid timezone ..." and "Could not detect system timezone" print nothing. I reproduced this with `timezone="Not/A_Real_Zone"`: the INFO line printed, the ERROR did not. The spec's Logger-order risk says the timezone warnings must stay visible, and the original code attached the handler before resolving the zone. | mkdocs_zettelkasten/plugin/plugin.py:107 | general | BLAKE |
| R5 | [1/4] | 🟠 | `test_resolve_timezone_error_still_logs_through_reordered_on_config` fails when run alone (`uv run pytest tests/plugin/test_plugin.py -k reordered`). It passes only when the whole file runs, because an earlier test leaves a StreamHandler on the shared logger singleton. That order dependence hides the regression above. `uv run pytest tests/plugin -q --deselect <that test>` gives 615 passed. | tests/plugin/test_plugin.py:87 | general | BLAKE |
| R6 | [1/4] | 🟡 | The regression test `test_resolve_timezone_error_still_logs_through_reordered_on_config` passes against the pre-change code (fail-first replay). It uses `caplog`, which attaches its own handler, so it cannot detect the lost console visibility that is the real regression. Change it to assert that a `StreamHandler` is attached before the error is emitted, or drop it once the order fix lands. | tests/plugin/test_plugin.py:87 | 3 | ALICE |
| R7 | [1/4] | 🟡 | No test shows that `on_config` hydrates `zk_config` from the raw config with non-default values. `_make_plugin` uses defaults for almost every field, and `log_level` is the only value that differs. Nothing checks that `config["extra"]` no longer receives `transclusion_strip_heading`. `config` is a bare `MagicMock`, so such an assertion would be meaningless there. Task 3 asked for both checks. Add a test with a real dict for `config["extra"]` and with distinct values for `editor_repo`, `log_format` and `minify_js`. | tests/plugin/test_plugin.py:122 | 3 | ALICE |
| R8 | [1/4] | 🟡 | The `on_page_markdown` and `on_post_build` tests set `plugin.zk_config` to a `MagicMock`. A misspelled attribute such as `zk_config.icon_reference` would still pass. Use a real `ZettelkastenConfig(...)` instance in those tests. | tests/plugin/test_plugin.py:290 | 3 | ALICE |
| R9 | [1/4] | 🟡 | The Phase 0 surface records `site/config-surface-before.txt` and `site/config-surface-after.txt` are not on disk, so the diff acceptance cannot be checked. I recomputed the surface on HEAD and compared it with the pre-change scheme (from `ecf6b7a~1`). It is identical: 34 names, same defaults, same option types, with `log_level` as Choice and every other option as Type. | N/A | 1 | BLAKE |
| R10 | [2/4] | 🟡 | The replay shows seven touched plugin tests still pass against the base. The hook tests inject mock typed config, and the timezone test checks record capture rather than configured output. Add a test that loads non-default MkDocs settings, runs `on_config`, and exercises the affected hooks and emitted diagnostics. | tests/plugin/test_plugin.py:87 | 3 | BOB, mech-check |
| R11 | [2/4] | 🟡 | The generator uses `Any` for every option even though both validators share `BaseConfigOption`. Import that type directly and use it for the scheme annotation. (Alice raised the same defect as R15; the consolidator kept them as separate rows, so the consensus is corrected here by hand.) | mkdocs_zettelkasten/plugin/plugin.py:49 | 2 | BOB, ALICE |
| R12 | [1/4] | 🟡 | The design presents a full generator that uses `f.type`, then explains that the generator must use `get_type_hints`. Keep one correct example to remove the conflicting instructions. | docs/dev/project-management/designs/00070-single-config-source-v1-design.md:102 | 2 | BOB |
| R13 | [1/4] | 🟡 | test_each_scheme_validator_accepts_its_dataclass_default has no assertion: it only proves the code does not raise | tests/plugin/test_config.py:33 | general | CARL |
| R14 | [1/4] | 🟡 | Initialize plugin.zk_config in _make_plugin to eliminate repeated MagicMock setup | tests/plugin/test_plugin.py:290 | 3 | CARL |
| R15 | [1/4] | ⚪ | `_build_config_scheme` is typed `tuple[tuple[str, typing.Any], ...]`. The design contract uses `config_options.BaseConfigOption`. The file also has both `import typing` and `from typing import TYPE_CHECKING, cast`. Use `config_options.BaseConfigOption` (annotations are lazy) and drop `import typing`, or import `Any` and `get_type_hints` by name. | mkdocs_zettelkasten/plugin/plugin.py:49 | 2 | ALICE |
| R16 | [1/4] | ⚪ | The `k in ZettelkastenConfig.__dataclass_fields__` guard in the `on_config` comprehension never excludes anything. The scheme is generated from the same fields, so it is dead logic. The design's dispatch-3 review already noted it. Drop the clause and keep `k != "timezone"`. | mkdocs_zettelkasten/plugin/plugin.py:112 | 3 | ALICE |
| R17 | [1/4] | ⚪ | The `site/config-surface-before.txt` and `site/config-surface-after.txt` records that tasks 1 and 2 require do not exist; `site/` is gitignored and the files are absent. The before/after `diff` acceptance cannot be reproduced from the repo. I ran the surface command on HEAD and compared it by eye with the old literal tuple, and it matches. Commit the snapshot somewhere tracked, or note in the PRD that the check was made by hand. | N/A | 1 | ALICE |
| R18 | [1/4] | ⚪ | AGENTS.md invariant 1 still says `[GAP → 00070]` although the raw reads are now gone. Flip it to `[HOLDS]` when the PRD closes. | AGENTS.md:33 | general | ALICE |
| R19 | [1/4] | ⚪ | The comment in `on_config` mentions "the acceptance grep" and the `.items()` workaround. That describes a process artifact, not the code's reason. The comment on the `timezone` override in the scheme builder is acceptable. | mkdocs_zettelkasten/plugin/plugin.py:108 | 3 | BLAKE |
| R20 | [1/4] | ⚪ | The supplied results do not record the required before-and-after comparison for all 34 options. The parity tests check the current scheme against the current dataclass. Compare the snapshots to establish compatibility with the pre-change scheme. | docs/dev/project-management/prds/wip/00070-single-config-source-v1.md:1 | 2 | BOB |
| R21 | [2/4] | ⚪ | All five config tests passed against the base in the supplied replay. The checklist flags this, but old-code passes are expected for tests that pin the public behavior of this refactor. | tests/plugin/test_config.py:8 | 2 | BOB, mech-check |
| R22 | [1/4] | 🟡 | The log-level override repeats the `"INFO"` default. Changing the dataclass default would leave MkDocs on the old value. Read the default from the dataclass field and keep the `Choice` validator. | mkdocs_zettelkasten/plugin/plugin.py:61 | 2 | BOB |

## Alice

Consensus lens, implementation-aware. Alice confirms the mechanical acceptance
checks pass: the generated scheme gives the same 34 names, defaults and option
types as the old literal tuple; `rg 'self\.config\['` finds only the `timezone`
read; the `ZettelMeta` fields and the `extra` read in `PageTransformer` are gone;
`id_format` appears once, in `config.py`. Her findings are R2, R6, R7, R8, R15,
R16, R17, R18.

R1: fail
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

## Blake

Blind lens, PRD-only prompt. Blake located the code himself and verified:
`config_scheme` is generated from the dataclass with the two documented
overrides; only one raw `self.config[...]` read remains, in `_resolve_timezone`;
no `["extra"]` read remains; `PageTransformer` reads
`ctx.config.transclusion_strip_heading`; the ten private fields are gone from
`ZettelMeta`; the `^\d{14}$` regex appears once, in `config.py:19`. His findings
are R4, R5, R9, R19, and he co-raised R1.

B1: fail
B2: pass
B3: pass
B4: pass
B5: fail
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

Doubt lens (D1-D5 rubric plus de-slop), codex, static-only sandbox. Findings
R2 (co-raised), R3, R10, R11, R12, R20, R21, R22.

### FIX

- Timezone diagnostics bypass the current logging setup | mkdocs_zettelkasten/plugin/plugin.py:107 | Carry the diagnostic out of timezone resolution and emit it after configuring the logger.
- Ruff formatting gate fails | docs/dev/project-management/designs/00070-single-config-source-v1-design.md:55 | Format the Python snippets and rerun `make check`.
- Log-level default is duplicated | mkdocs_zettelkasten/plugin/plugin.py:61 | Derive the `Choice` default from the dataclass field.
- Validator tests miss overly permissive validators and changes to valid log levels | tests/plugin/test_config.py:33 | Assert accepted values, wrong-type rejection, and the exact five log-level choices.
- Hook tests miss the config-to-hook path | tests/plugin/test_plugin.py:87 | Load representative MkDocs settings and assert typed values, template metadata, hook behavior, and diagnostic output.
- Scheme annotations use `Any` | mkdocs_zettelkasten/plugin/plugin.py:49 | Use `BaseConfigOption` for the option values.
- Design examples prescribe conflicting type lookups | docs/dev/project-management/designs/00070-single-config-source-v1-design.md:102 | Keep one generator example using `get_type_hints`.

### VERIFY

- Confirm all 34 option names, defaults, and validator classes match | Run the PRD snapshot command at `81fd939` and the corrected revision. Confirm both snapshots contain 34 entries and run `diff site/config-surface-before.txt site/config-surface-after.txt`. — **not queued: command shape** (it needs a checkout at another revision plus two snapshot writes, not one runnable project check). It stays an ordinary finding; R9, R17 and R20 carry it.

### KNOWN

- The five config parity tests pass against the base | They exercise compatibility behavior that the PRD requires both revisions to share.

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass

## Carl

Gemini via the copilot backend, frontend & design specialist (generalist here —
this PRD touches no UI). Carl independently reproduced the `make check` failure
and ran the plugin suite, `mkdocs build --strict` and `make test-e2e`. Findings
R3 (co-raised), R13, R14. He recorded that `uv run mypy -p mkdocs_zettelkasten`
cannot spawn (`mypy` is not installed) — the Makefile uses pyright, so this is
his own probe failing, not a project defect.

R1: pass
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

## Mechanical checks

- Tautological test shapes: 1 `[MECH]` line — absorbed into R1.
- Fail-first replay: 2 `[MECH]` lines — absorbed into R21 (5 config tests) and R10 (7 plugin tests).
- Mechanical facts block: computed and supplied to every implementation-aware lens; no finding contradicted it.

## Verification-check queue

None written this cycle: the only VERIFY item fails the one-runnable-command
shape rule (see Bob's VERIFY section).

Verdict: 22 findings
Tests: 616 passed, 0 failed, 0 skipped (suite run this cycle via `make typecheck test`, pyright 0 errors; the project gate `make check` itself exits 2 because `make lint` is red at HEAD — ruff format on the design doc's snippets, finding R3 — so it never reaches the tests; one of the 616 is order-dependent, finding R5)
