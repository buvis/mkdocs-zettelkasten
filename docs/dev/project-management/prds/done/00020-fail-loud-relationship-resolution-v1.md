---
default_model: sonnet
model_tier_rationale: The exception type, message content and warning content are pinned; each behavior has a named fail-first test, and the two existing tests to replace are named with an rg -c premise.
---

# Make relationship resolution fail loud

## Problem

Two resolution paths turn a misconfiguration or ambiguous input into a *silently wrong*
result instead of a visible warning. Both violate the project's fail-loud principle.

**A. Unsatisfied feature dependency is dropped silently (finding #6).**
`mkdocs_zettelkasten/plugin/feature.py:63-66` resolves declared `depends_on` names with `by_name.get(name)`, which
returns `None` when the dependency is missing or disabled. The `None` is skipped, but the
*dependent* feature stays enabled and runs against the empty-default dicts seeded in
`mkdocs_zettelkasten/plugin/pipeline_context.py:28-31`. Result: an empty graph / dashboard / suggestion set with no
error.

Latent today: every currently depended-on feature is hard-enabled
(`mkdocs_zettelkasten/plugin/features/backlink_feature.py:21-22`,
`mkdocs_zettelkasten/plugin/features/sequence_feature.py:21-22`,
`mkdocs_zettelkasten/plugin/features/unlinked_mention_feature.py:26-27`). But the first person to gate one of those behind a
config flag gets a confidently-empty output and no clue why.

**B. Ambiguous wiki links resolve first-wins with no warning (finding #8).**
`mkdocs_zettelkasten/plugin/services/zettel_store.py:44-47` builds a suffix index that keeps the lowest-id zettel per filename
tail. `mkdocs_zettelkasten/plugin/services/link_resolver.py:40-44` then resolves a partial link against it with full
confidence. Two notes named `intro.md` → the link silently points at whichever has the
lower id, and a wrong backlink edge is materialized with no diagnostic.

## Solution

A missing dependency stops the build. `resolve_features` raises mkdocs' own `mkdocs.exceptions.PluginError` when an enabled feature lists a dependency that no enabled feature provides. mkdocs logs a `mkdocs.exceptions.BuildError` raised from `on_config` and aborts, so `mkdocs build` exits non-zero (checked in the installed mkdocs 1.6.1 on 2026-12-10). An ambiguous filename tail stays first-wins, but the suffix-index build logs a WARNING for it. Out of scope: changing link-resolution semantics (for example preferring the nearest note) and any new config option.

## Requirements

### Must have
- `resolve_features` raises `mkdocs.exceptions.PluginError` when an enabled feature names in `depends_on` a feature that is disabled or absent. The message names the dependent feature and the missing dependency. There is no warn-and-disable path.
- The error passes through `ZettelkastenPlugin.on_config` unchanged, so `mkdocs build` stops with a non-zero exit.
- The suffix-index build logs a WARNING each time a filename tail is already held by another zettel. The record names the shared tail and both zettel ids.
- The suffix index keeps today's first-wins choice (the lowest id).
- No new config option.

### Nice to have
- None.

## Implementation

### Module: Feature resolution
- **Location**: `mkdocs_zettelkasten/plugin/feature.py`, `tests/plugin/test_feature.py`, `tests/plugin/test_plugin.py`
- **Responsibility**: Order the enabled features and stop the build when a declared dependency is not enabled.
- **Exports**: `resolve_features()` (signature unchanged)
- New symbols: `test_missing_dependency_raises_plugin_error`, `test_disabled_dependency_raises_plugin_error`, `test_on_config_raises_plugin_error_for_missing_dependency`

### Module: Suffix index
- **Location**: `mkdocs_zettelkasten/plugin/services/zettel_store.py`, `tests/plugin/services/test_zettel_store.py`, `CHANGELOG.md`
- **Responsibility**: Index zettels by filename tail and report each ambiguous tail.
- **Exports**: `ZettelStore` (interface unchanged)
- New symbols: `test_colliding_filename_tail_logs_warning`

### Dependencies
- Feature resolution: No dependencies (foundation)
- Suffix index: No dependencies (foundation)

## Tasks

### Phase 0: Foundation
- [ ] Raise `mkdocs.exceptions.PluginError` for a missing or disabled dependency (no deps). Premise: `tests/plugin/test_feature.py` holds `test_missing_dependency_ignored` and `test_disabled_dependency_skipped`, which assert the old silent behavior; re-check with `rg -c "def test_missing_dependency_ignored|def test_disabled_dependency_skipped" tests/plugin/test_feature.py` (expect 2). If the count differs, skip the replacement and report it. Replace them with `test_missing_dependency_raises_plugin_error` and `test_disabled_dependency_raises_plugin_error`. - Acceptance: `uv run pytest tests/plugin/test_feature.py -k raises_plugin_error` passes and failed once against the unchanged `resolve_features`. Each test asserts `pytest.raises(mkdocs.exceptions.PluginError)` and that the message contains both feature names.
- [ ] Prove the error stops the plugin (no deps) - Acceptance: `uv run pytest tests/plugin/test_plugin.py -k test_on_config_raises_plugin_error_for_missing_dependency` passes. The test sets the plugin's feature list to a feature whose dependency is disabled, calls `on_config`, and asserts `mkdocs.exceptions.PluginError` with both names in the message.

### Phase 1: Core
- [ ] Warn on a colliding filename tail (no deps) - Acceptance: `uv run pytest tests/plugin/services/test_zettel_store.py -k test_colliding_filename_tail_logs_warning` passes and failed once against the unchanged index build. Two zettels share the tail "intro". Attach the capture handler to the store logger so the assertion works with propagation disabled. Assert a WARNING that names "intro" and both ids, and that `get_by_partial_path("intro")` still returns the lower-id zettel. Record the user-visible diagnostics under Fixed in `CHANGELOG.md` in the fix commit.

## Success Criteria

- `uv run pytest tests/plugin/test_feature.py tests/plugin/test_plugin.py tests/plugin/services/test_zettel_store.py` passes.
- `make test` passes.
- `uv run mkdocs build --strict` exits 0 on `docs/`. The dogfood vault may print new WARNING lines for ambiguous tails; they stay warnings, because the plugin logger does not propagate to the mkdocs strict counter.
