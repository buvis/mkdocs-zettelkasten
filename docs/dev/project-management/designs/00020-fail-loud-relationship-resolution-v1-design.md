# Design: Make relationship resolution fail loud (PRD 00020)

## Architecture fit

Both changes sit in the plugin core, before any per-feature work runs.

- `feature.py:resolve_features` is called once from `ZettelkastenPlugin.on_config` (`plugin.py:149`). An exception raised there propagates unchanged to mkdocs, which wraps it as a `BuildError` and aborts the build (non-zero exit). `on_config` has no try/except around the call.
- `services/zettel_store.py:ZettelStore._rebuild_indexes` builds the suffix index inside `update()`, called from `on_files`. Its module logger is `mkdocs.plugins.zettelkasten.services.zettel_store`, a child of the plugin logger, which has `propagate = False` (`plugin.py:240`). A WARNING there reaches the plugin logger's handlers but not the mkdocs strict counter, matching the PRD's strict-build note.

## Module placement

All edits to existing files; no new files.

- `mkdocs_zettelkasten/plugin/feature.py` - edit `resolve_features`.
- `mkdocs_zettelkasten/plugin/services/zettel_store.py` - edit `_rebuild_indexes`.
- `tests/plugin/test_feature.py` - replace `test_missing_dependency_ignored` and `test_disabled_dependency_skipped`.
- `tests/plugin/test_plugin.py` - add `test_on_config_raises_plugin_error_for_missing_dependency`.
- `tests/plugin/services/test_zettel_store.py` - add `test_colliding_filename_tail_logs_warning`.
- `CHANGELOG.md` - one Fixed bullet under `[Unreleased]`.

## Interfaces & contracts

`resolve_features(features: list[Feature], config: ZettelkastenConfig) -> list[Feature]` - signature unchanged. New import in `feature.py` (runtime, not under `TYPE_CHECKING`): `from mkdocs.exceptions import PluginError`.

Behavior: while visiting an enabled feature `f`, for each `dep` in `f.depends_on`, if `dep not in by_name` (disabled or not registered) raise

```python
PluginError(
    f"Feature '{f.name}' depends on '{dep}', which is disabled or not registered"
)
```

The `if f is not None` guard in `visit` is removed: `visit` is only entered for enabled names, or for deps already checked against `by_name`. Circular dependencies still raise `ValueError("Circular feature dependency: <name>")` unchanged.

`ZettelStore._rebuild_indexes(self) -> None` - signature unchanged. In the suffix loop, when `key in suffix_index` (a zettel never repeats a key within its own path, so no same-object guard), call

```python
logger.warning(
    "Ambiguous filename tail '%s': zettel %s and zettel %s share it; using zettel %s",
    "/".join(key),
    suffix_index[key].id,
    z.id,
    suffix_index[key].id,
)
```

The first-wins choice is kept (zettels are iterated in ascending id, so the held zettel has the lower id). Warning is per colliding key, so two notes sharing a deeper tail warn once per shared tail length.

Tests (names exact):
- `test_missing_dependency_raises_plugin_error`, `test_disabled_dependency_raises_plugin_error` in `tests/plugin/test_feature.py`: `pytest.raises(PluginError)`, message contains both feature names.
- `test_on_config_raises_plugin_error_for_missing_dependency` in `tests/plugin/test_plugin.py`.
- `test_colliding_filename_tail_logs_warning` in `tests/plugin/services/test_zettel_store.py`: capture handler attached to the store logger (`mkdocs_zettelkasten.plugin.services.zettel_store.logger`).

## Data flow

`on_config` -> `resolve_features(self._features, zk_config)` -> enabled list -> per feature, dependency check against enabled names -> raise or append in dependency order -> `_active_features`.

`on_files` -> `ZettelStore.update(zettels)` -> sort by id -> `_rebuild_indexes` -> per zettel, per path tail, set-if-absent else warn -> `get_by_partial_path` returns the held (lowest-id) zettel.

## Reuse inventory

- `mkdocs.exceptions.PluginError` (installed mkdocs 1.6.1): reuse as the error type; no custom exception.
- `logger` already defined in `zettel_store.py`: reuse for the warning.
- Existing tests `test_missing_dependency_ignored`, `test_disabled_dependency_skipped` in `tests/plugin/test_feature.py`: replaced, not duplicated.
- Existing stub-feature helper in `tests/plugin/test_feature.py` and plugin construction in `tests/plugin/test_plugin.py`: reuse for new tests.
- Greps tried: `rg "PluginError|BuildError" mkdocs_zettelkasten` (nothing in the plugin yet), `rg "depends_on" mkdocs_zettelkasten`, `rg "suffix_index"`.

## Alternatives considered

1. Smallest diff (chosen): raise in `visit` when a dep is missing; one `logger.warning` in the suffix loop. About 8 changed lines.
2. Pre-validation pass: loop all enabled features checking deps before the DFS. Gives all errors at once but adds a loop and duplicates the by_name lookup. Extra size buys only multi-error reporting, not required.
3. Warn-and-disable the dependent feature. Rejected by the PRD (silent degradation, no warn-and-disable path).

## Risks & edge cases

- A third-party or future feature that depends on an optional feature now breaks the build until config enables both. Intended.
- Rebuilds under `mkdocs serve` re-log collision warnings on every `update`; noisy for large vaults with many duplicate names. Acceptable; a once-per-pair dedupe is a later option.
- The warning follows the plugin's `log_level` (the store logger inherits it); `log_level: ERROR` hides it.
- Next likely changes: nearest-note preference for ambiguous links (would reuse the same collision detection point), a config switch to promote the warning to an error, and optional dependencies. None is blocked: the check is local to `visit` and the warning is a single call.

## Test strategy outline

- Feature tests: stub features, one with `depends_on` naming a feature that is absent, one naming a feature whose `is_enabled` is False. Assert `PluginError` and both names in the message. Fail first against the old code.
- Plugin test: set the plugin's feature list to those stubs, call `on_config`, expect `PluginError`.
- Store test: two zettels with the same tail `intro` in different dirs, capture handler on the store logger (call `setLevel(logging.WARNING)` on it and remove the handler in a `finally`), assert a WARNING naming `intro` and both ids, and `get_by_partial_path("intro")` returns the lower id.
- Full: the three files, `make test`, `uv run mkdocs build --strict`.

## Review log

dispatch 1 (claude): cardinal-sin 0, blocker 0, non-blocker 4, question 1
- non-blocker: several warnings per shared deeper tail, re-logged each serve rebuild (accepted; PRD says "each time a tail is already held")
- non-blocker: same-object guard was dead code (removed)
- non-blocker: warning follows log_level (added to Risks)
- non-blocker: store test must pin logger level and remove handler (added to Test strategy)
- question: dependency check precedes recursion, so guard removal is safe (no change)

dispatch 2 (codex): cardinal-sin 0, blocker 0, non-blocker 4, question 1
- non-blocker: PluginError already subclasses BuildError, wording in Architecture fit imprecise (no change to contract)
- non-blocker: strict-build collision case not tested end to end (covered by `mkdocs build --strict` success criterion)
- non-blocker: store test should restore previous logger level in `finally`
- non-blocker: codex could not read local checkout; Claude dispatch 1 verified the code claims
- question: a tail shared by three notes warns twice, once per later note (accepted, implied by "each time a tail is already held")

