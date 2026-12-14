# Decision Audit Log: 00070-single-config-source-v1

PRD: `00070-single-config-source-v1.md`
Started: 2026-12-14T05:19:07Z
Completed: 2026-12-14T05:19:07Z
Autonomous: 22  |  Deferred: 1  |  Doubts: 0

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: `test_each_scheme_validator_accepts_its_dataclass_default` has no assertion; it only proves nothing raises. It also calls `pre_validation` with a bare dict. Assert `option.run_validation(default) == default` for each option, and assert the validator class for the typed options.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: PRD Risks says moving the reads to `zk_config` "must keep the timezone warnings visible". The reorder breaks that. `_resolve_timezone()` now runs before the logger handler is attached. On every one-shot `mkdocs build`, "Invalid timezone" and "Could not detect system timezone" are logged but never shown. The design doc accepts this regression, but that overrides the PRD wording. A fix that keeps one raw read: build `ZettelkastenConfig(**raw)` first (the `timezone` field falls back to its UTC default), set the level and handler, then call `_resolve_timezone()` and `dataclasses.replace(self.zk_config, timezone=tz)`. This restores the old logging order.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: The supplied `make check` result exits 2 because Ruff would reformat Python snippets in the new design document. The check gate is red.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: Timezone warnings and errors are lost on the first `on_config`. `_resolve_timezone()` now runs at line 107, before the stream handler is added (lines 118-123). The logger has only a NullHandler and propagate=False, so "Invalid timezone ..." and "Could not detect system timezone" print nothing. I reproduced this with `timezone="Not/A_Real_Zone"`: the INFO line printed, the ERROR did not. The spec's Logger-order risk says the timezone warnings must stay visible, and the original code attached the handler before resolving the zone.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: `test_resolve_timezone_error_still_logs_through_reordered_on_config` fails when run alone (`uv run pytest tests/plugin/test_plugin.py -k reordered`). It passes only when the whole file runs, because an earlier test leaves a StreamHandler on the shared logger singleton. That order dependence hides the regression above. `uv run pytest tests/plugin -q --deselect <that test>` gives 615 passed.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: The replay shows seven touched plugin tests still pass against the base. The hook tests inject mock typed config, and the timezone test checks record capture rather than configured output. Add a test that loads non-default MkDocs settings, runs `on_config`, and exercises the affected hooks and emitted diagnostics.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: The generator uses `Any` for every option even though both validators share `BaseConfigOption`. Import that type directly and use it for the scheme annotation.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: Cycle 1 review: 22 consolidated findings, 4 high (timezone diagnostics lost twice over, red make check, order-dependent test), no critical

**Choice**: auto-fix 7 rows as 4 rework tasks, discard 14 single-voice/mechanical rows to the ledger, defer 1

**Rationale**: No CRITICAL and cycle 1 < cap 2, so rework is allowed; every discard is single-voice medium/low or a computed replay fact a reviewer closed himself

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R11/R15 name one defect (Any instead of BaseConfigOption in the generated scheme) but consolidation kept them as two single-voice rows

**Choice**: corrected R11 to [2/4] found by BOB, ALICE and discarded R15 as merged

**Rationale**: Two reviewers did raise it; the single-voice guard would otherwise drop a two-voice finding on a consolidator artifact

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R1 [3/4]: the timezone regression test pre-attaches caplog.handler, a StreamHandler, so it cannot bind to the on_config handler-ordering it is meant to pin

**Choice**: auto-fix (tail sweep)

**Rationale**: cycle 2 - three voices (Alice, Blake, Bob); mechanical test fix, additive only, swept into a tail-sweep task

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R2 [2/4]: the ruff format pass rewrote the design-doc snippet into a one-element tuple assignment instead of the intended keyword argument

**Choice**: auto-fix (tail sweep)

**Rationale**: cycle 2 - two voices (Alice, Bob); docs-only mechanical fix, swept into a tail-sweep task

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R3: the new non-default-settings test does not assert editor_repo reaches zk_config, nor the absence of transclusion_strip_heading from extra, nor exercise a hook

**Choice**: discard (single-voice)

**Rationale**: cycle 2 - single voice; ledgered, and the swept R1 fix rewrites the same test module

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R4: the log level test rejects one value and accepts one rather than the full five choices

**Choice**: discard (single-voice)

**Rationale**: cycle 2 - single voice; the PRD acceptance is surface parity, independently verified at 34 options by two reviewers

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R5: the non-default settings test uses a dict rather than a loaded mkdocs.yml and stops at on_config

**Choice**: discard (single-voice)

**Rationale**: cycle 2 - single voice; a full mkdocs.yml fixture is new test machinery beyond this behavior-preserving PRD

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R6: the validator test still calls pre_validation with a bare dict

**Choice**: discard (single-voice)

**Rationale**: cycle 2 - single voice; a harmless extra call with no behavior or coverage effect

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R7: the CHANGELOG Fixed entry describes a regression that never shipped

**Choice**: discard (single-voice)

**Rationale**: cycle 2 - single voice low; the entry documents the ordering guarantee, which is accurate

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R8: the site/config-surface-before/after records are absent

**Choice**: discard (single-voice)

**Rationale**: cycle 2 - single voice low; already settled in cycle 1, site/ is gitignored and both reviewers recomputed the surface

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R9: the on_config comment mentions the acceptance grep

**Choice**: discard (single-voice)

**Rationale**: cycle 2 - single voice low, comment wording only; already settled in cycle 1

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R10: on_config no longer writes config[extra][transclusion_strip_heading]

**Choice**: discard (single-voice)

**Rationale**: cycle 2 - single voice low, and the reviewer closed it himself: the removal is what the PRD asks for

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: R11: the design doc logger example still shows the superseded ordering

**Choice**: discard (single-voice)

**Rationale**: cycle 2 - single voice low; the design doc is a historical record of the design pass, not a live contract

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: No test fails against the pre-fix `on_config` order. The reorder fix (cycle-1 R2/R4) is the point of this cycle. Both `test_resolve_timezone_error_still_logs_through_reordered_on_config` and the new `test_on_config_with_non_default_settings_enables_features_and_logs` attach `caplog.handler` to `plugin.logger` by hand. `LogCaptureHandler` subclasses `logging.StreamHandler`, so `on_config` sees a handler and never attaches its own. The timezone ERROR is captured even if `_resolve_timezone()` runs before the handler setup, so these tests pass on the old order. Fix: in the timezone test, don't pre-attach a StreamHandler. Remove the logger's non-Null handlers, call `on_config` with an invalid timezone, and assert a non-Null `StreamHandler` is attached when the ERROR is emitted (for example by patching `_resolve_timezone` with a side effect that records `plugin.logger.handlers`). The test must fail if `_resolve_timezone()` is moved back ahead of the handler setup.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T05:19:07Z

**Decision**: The ruff format pass changed the design doc snippet to `strip_heading = (ctx.config.transclusion_strip_heading,)`. That assigns a one-element tuple, which is truthy even when `transclusion_strip_heading` is `False`, where the intended contract was the keyword argument `strip_heading=ctx.config.transclusion_strip_heading`. Wrap the snippet in a call, such as `PageTransformer(strip_heading=ctx.config.transclusion_strip_heading)`, so the formatter keeps the keyword form and the doc states the right shape. Keep `make lint` green.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [deferred] 2026-12-14T05:19:07Z

**Decision**: AGENTS.md invariant 1 still says `[GAP → 00070]` although the raw reads are now gone. Flip it to `[HOLDS]` when the PRD closes.

**Choice**: deferred

**Rationale**: deferred by review-close
