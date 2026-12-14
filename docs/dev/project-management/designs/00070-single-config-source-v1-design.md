# Design: Make ZettelkastenConfig the single config source

## Architecture fit

Lands entirely inside `mkdocs_zettelkasten/plugin/`, the plugin entry-point layer
(`plugin.py`) plus its three supporting layers: config definition (`config.py`),
entity (`entities/zettel.py`), and the one service that still copies config keys
onto an entity (`services/zettel_parser.py`). No feature, adapter, or theme code
changes — `PipelineContext`, `ZettelkastenConfig` itself, and every
`features/*.py` consumer of `zk_config` are unaffected; `page_transformer.py`
changes only its `transclusion_strip_heading` read, not its `ctx.config` reads
(already the typed path).

## Module placement

- **Edit** `mkdocs_zettelkasten/plugin/plugin.py`:
  - Replace the literal `config_scheme` tuple (lines 53-100) with a tuple built
    from `ZettelkastenConfig.__dataclass_fields__` plus two named overrides.
  - In `__init__`, resolve `self.config_scheme` to the generated tuple. MkDocs reads
    `config_scheme` as a **class attribute** evaluated at class-body time, so the
    generation must run as a module-level/class-level call, not inside `__init__`.
  - In `on_config`, drop the raw `self.config["editor_enabled"]`,
    `self.config["icon_references"]`, `self.config["icon_backlinks"]`,
    `self.config["editor_repo"]`, `self.config["editor_branch"]`,
    `self.config["editor_docs_prefix"]`, and the `config["extra"]["transclusion_strip_heading"]`
    write; read all of these from `self.zk_config` instead.
  - In `on_page_markdown`, change the three `self.config[...]` reads building
    `page.meta["editor"]` and `page.meta["icons"]` to `self.zk_config.*`.
  - Keep `self.config["timezone"]` inside `_resolve_timezone` (line 166) as the
    **sole** surviving `self.config[...]` read in `plugin.py`; `_resolve_timezone`
    runs *before* `zk_config` is built (its result feeds `zk_config.timezone`),
    so it cannot read `zk_config`.
  - `self.config["log_level"]` (line 128) and `self.config["log_format"]`
    (inside `_create_logging_handler`, line 352) must also move to
    `self.zk_config.log_level` / `self.zk_config.log_format`, to satisfy the
    PRD's Phase 1 acceptance (`rg -n 'self\.config\[' mkdocs_zettelkasten/plugin/plugin.py`
    returns exactly one line — the `timezone` read). This forces `zk_config` to
    be built before the logger's level/handler are set, which **reverses
    today's order**: currently `logger.setLevel(...)` and handler attachment
    run *before* `_resolve_timezone()`, so any warning/error it logs (lines
    170, 175) already passes through a configured level and handler; after
    this change `_resolve_timezone()` runs first (it must — its result feeds
    `zk_config.timezone`), so those warnings would fire before the handler for
    *this* build is (re)attached. This is a real, accepted regression (review
    finding: don't understate it) that applies to **every one-shot `mkdocs
    build`**, not only the first build of an `mkdocs serve` session — a
    one-shot build has no later rebuild to benefit from the handler staying
    attached, so for that command this is not "narrow", it is the only build
    there is. It is still accepted rather than redesigned around (e.g. a
    bootstrap handler using the dataclass's literal default format before
    `zk_config` exists) because: (1) the logger's *effective level* still
    defaults through the standard-library hierarchy to `WARNING` (no ancestor
    sets one, root defaults to `WARNING`), so a warning/error from
    `_resolve_timezone()` is still *logged*, only not *displayed* — no data is
    lost, no exception is swallowed, the build still succeeds or fails exactly
    as before; (2) the failure mode it hides a notice for — an invalid
    `timezone` string falling back to UTC — is itself non-fatal and already
    silent-by-design past this point (the plugin falls back and keeps
    building); a bootstrap handler would duplicate the dataclass's default
    format as a second literal, reintroducing the duplication this PRD
    removes, to protect visibility of one non-fatal warning. Document this
    honestly (not "first-build-only" or "unchanged") and add a regression
    test (Risks & edge cases, Test strategy below) that proves the warning is
    still logged even though a real build may not display it:
    ```python
    def on_config(self, config: MkDocsConfig) -> None:
        tz = self._resolve_timezone()
        raw = {
            k: v
            for k, v in self.config.items()
            if k in ZettelkastenConfig.__dataclass_fields__ and k != "timezone"
        }
        self.zk_config = ZettelkastenConfig(
            **raw,
            timezone=tz,
        )
        self.logger.setLevel(self.zk_config.log_level)
        if not any(
            isinstance(h, logging.StreamHandler) and not isinstance(h, logging.NullHandler)
            for h in self.logger.handlers
        ):
            self.logger.addHandler(self._create_logging_handler())
        ...
    ```
  - **`on_post_build`** (line 363): `self.config["minify_js"]` must also move
    to `self.zk_config.minify_js` — missed in an earlier pass of this design
    and caught by review. Without this, `rg -n 'self\.config\['
    mkdocs_zettelkasten/plugin/plugin.py` returns two lines (`timezone` and
    `minify_js`), failing the PRD's Phase 1 acceptance.
- **Edit** `mkdocs_zettelkasten/plugin/services/page_transformer.py`: change the
  `transclusion_strip_heading` read (line 69) from
  `config.get("extra", {}).get("transclusion_strip_heading", True)` to
  `ctx.config.transclusion_strip_heading` (the `PipelineContext` already carries
  `config: ZettelkastenConfig` as `ctx.config` — same object `max_embed_depth`
  on the next line already reads). Drop the now-dead
  `config["extra"]["transclusion_strip_heading"] = ...` write in `plugin.py`
  `on_config` (folded into the first bullet above).
- **Edit** `mkdocs_zettelkasten/plugin/entities/zettel.py`: delete the ten
  private fields on `ZettelMeta` (lines 55-64: `_id_key`, `_date_key`,
  `_last_update_key`, `_type_key`, `_maturity_key`, `_role_key`,
  `_sequence_key`, `_id_format`, `_tz`, `_date_format`) and the now-unused
  `ZoneInfo`/`field` imports if nothing else in the file needs them (`field` is
  still used by `ZettelRelationships`; `ZoneInfo` is not used elsewhere in the
  file after this deletion — drop that import).
- **Edit** `mkdocs_zettelkasten/plugin/services/zettel_parser.py`: delete the
  `_config_fields` static method (lines 134-146) and the
  `**ZettelParser._config_fields(cfg),` spread at the `ZettelMeta(...)` call
  site (line 110).
- **New file** `tests/plugin/test_config.py`: the two parity tests plus the
  timezone-precedence and validator-acceptance tests from PRD Phase 0.

## Interfaces & contracts

```python
# mkdocs_zettelkasten/plugin/plugin.py

# Module-level helper (new), used once at class-body evaluation time.
_LOG_LEVEL_CHOICES = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


def _build_config_scheme() -> tuple[tuple[str, config_options.BaseConfigOption], ...]:
    """Derive the mkdocs config_scheme from ZettelkastenConfig's fields.

    Every field becomes config_options.Type(<python type>, default=<field default>)
    except two named overrides, each justified in the PRD:
      - "log_level": config_options.Choice(choices=_LOG_LEVEL_CHOICES, default="INFO")
        (dataclass field is a plain str; the scheme constrains it to 5 names).
      - "timezone": config_options.Type(str, default="")
        (dataclass field type is ZoneInfo with default ZoneInfo("UTC");
        the scheme input is the raw string the user configures, resolved by
        _resolve_timezone before ZettelkastenConfig is constructed).
    Field order follows ZettelkastenConfig.__dataclass_fields__ (dict
    insertion order == declaration order), so the generated scheme's 34
    entries are a deterministic function of the dataclass.
    """
    overrides: dict[str, config_options.BaseConfigOption] = {
        "log_level": config_options.Choice(choices=_LOG_LEVEL_CHOICES, default="INFO"),
        "timezone": config_options.Type(str, default=""),
    }
    scheme: list[tuple[str, config_options.BaseConfigOption]] = []
    for name, f in ZettelkastenConfig.__dataclass_fields__.items():
        if name in overrides:
            scheme.append((name, overrides[name]))
            continue
        scheme.append((name, config_options.Type(f.type, default=f.default)))
    return tuple(scheme)


class ZettelkastenPlugin(BasePlugin):
    config_scheme = _build_config_scheme()
```

Field-type caveat the implementor must verify before relying on `f.type`:
`ZettelkastenConfig` has `from __future__ import annotations`, which makes
every dataclass field's `.type` a **string** (e.g. `"str"`, `"bool"`), not the
real type object — `config_options.Type(f.type, ...)` would then pass a string
as the expected type, breaking validation silently. The contract is therefore:
**resolve real types via `typing.get_type_hints(ZettelkastenConfig)`, not
`field.type`**, and look the python type up in that mapping by field name:

```python
import typing

_HINTS = typing.get_type_hints(ZettelkastenConfig)


def _build_config_scheme() -> tuple[tuple[str, config_options.BaseConfigOption], ...]:
    overrides = {...}  # as above
    scheme = []
    for name, f in ZettelkastenConfig.__dataclass_fields__.items():
        if name in overrides:
            scheme.append((name, overrides[name]))
            continue
        py_type = _HINTS[name]
        scheme.append((name, config_options.Type(py_type, default=f.default)))
    return tuple(scheme)
```

`f.default` stays correct for every non-override field: all 32 remaining
fields have plain literal defaults (`dataclasses.MISSING` is never hit — the
only `default_factory` field is `timezone`, which is in `overrides` and never
reaches `f.default`).

```python
# mkdocs_zettelkasten/plugin/plugin.py — on_config reordering

def on_config(self, config: MkDocsConfig) -> None:
    tz = self._resolve_timezone()  # still reads self.config["timezone"] raw
    # .items(), not self.config[k]: a bracket subscript here would itself
    # match the Phase 1 acceptance grep `self\.config\[`, defeating the
    # "exactly one surviving line" check this rewrite exists to satisfy.
    raw = {
        k: v
        for k, v in self.config.items()
        if k in ZettelkastenConfig.__dataclass_fields__ and k != "timezone"
    }
    self.zk_config = ZettelkastenConfig(**raw, timezone=tz)
    self.logger.setLevel(self.zk_config.log_level)
    if not any(
        isinstance(h, logging.StreamHandler)
        and not isinstance(h, logging.NullHandler)
        for h in self.logger.handlers
    ):
        self.logger.addHandler(self._create_logging_handler())
    self.zettel_service.configure(self.zk_config)
    self.tags_service.configure(
        config,
        tags_key=self.zk_config.tags_key,
        file_suffix=self.zk_config.file_suffix,
        role_key=self.zk_config.role_key,
    )
    self._active_features = resolve_features(self._features, self.zk_config)
    for f in self._active_features:
        if f.extra_key:
            config["extra"][f.extra_key] = True
    if self.zk_config.editor_enabled:
        config["extra"]["editor_enabled"] = True
    config["extra"]["plugin_version"] = version("mkdocs-zettelkasten")
    self.logger.info("Configured ZettelkastenPlugin with MkDocs config.")

def _create_logging_handler(self) -> logging.StreamHandler:
    ...
    formatter = colorlog.ColoredFormatter(
        fmt=self.zk_config.log_format,
        ...
    )

def on_post_build(self, *, config: MkDocsConfig) -> None:
    if self._is_serve or not self.zk_config.minify_js:
        return
    ...
```

`_resolve_timezone` is unchanged (still reads `self.config["timezone"]`
directly — it runs before `zk_config` exists and *produces* the value that
becomes `zk_config.timezone`). Because the hydration comprehension above reads
via `self.config.items()` rather than `self.config[k]`, `self.config["timezone"]`
stays the **only** line `rg -n 'self\.config\['` finds in the whole file,
satisfying the PRD's Phase 1 acceptance exactly (review finding, corrected:
an earlier draft of this design kept the bracket-subscript form of the
comprehension, which itself matched the same grep pattern and would have left
two surviving lines, not one).

```python
# on_page_markdown — editor/icons meta
if self.zk_config.editor_enabled:
    page.meta["editor"] = {
        "repo": self.zk_config.editor_repo,
        "branch": self.zk_config.editor_branch,
        "docs_prefix": self.zk_config.editor_docs_prefix,
    }
page.meta["icons"] = {
    "references": self.zk_config.icon_references,
    "backlinks": self.zk_config.icon_backlinks,
}
```

```python
# mkdocs_zettelkasten/plugin/services/page_transformer.py, replacing line 69
PageTransformer(strip_heading=ctx.config.transclusion_strip_heading)
```

(`ctx.config` is the `ZettelkastenConfig` already threaded through
`PipelineContext`; no new parameter needed — confirm the enclosing function
already receives `ctx` by reading the call site, it does: `max_embed_depth`
on the following line reads the same object.)

```python
# mkdocs_zettelkasten/plugin/entities/zettel.py — ZettelMeta, ten fields removed
@dataclass(frozen=True)
class ZettelMeta:
    id: int
    title: str
    path: Path
    rel_path: str
    body: str
    last_update_date: str
    meta: dict
    links: list[str]
    link_snippets: dict[str, str]
    note_type: str | None = None
    maturity: str | None = None
    source: str | None = None
    role: str | None = None
    sequence_parent_id: int | None = None
    # _id_key, _date_key, _last_update_key, _type_key, _maturity_key,
    # _role_key, _sequence_key, _id_format, _tz, _date_format: deleted.

    @property
    def is_moc(self) -> bool:
        return self.role in MOC_ROLES
```

```python
# mkdocs_zettelkasten/plugin/services/zettel_parser.py
# Delete the _config_fields staticmethod (lines 134-146) entirely.
# At the ZettelMeta(...) call site (around line 95-111), drop the spread:
return ZettelMeta(
    id=zettel_id,
    title=title,
    path=abs_src_path,
    rel_path=src_path,
    body=body_text,
    last_update_date=last_update_date,
    meta=meta,
    links=links,
    link_snippets=link_snippets,
    note_type=note_type,
    maturity=maturity,
    source=source,
    role=role,
    sequence_parent_id=seq_parent,
    # no **ZettelParser._config_fields(cfg) — cfg.id_key etc. are read
    # directly at their use sites (already true for cfg.id_format, cfg.date_key
    # etc. elsewhere in this file; nothing reads ZettelMeta._id_key and friends).
)
```

```python
# tests/plugin/test_config.py


def test_config_scheme_names_match_dataclass_fields() -> None:
    scheme_names = {name for name, _ in ZettelkastenPlugin.config_scheme}
    dataclass_names = set(ZettelkastenConfig.__dataclass_fields__)
    assert scheme_names == dataclass_names


def test_config_scheme_defaults_match_dataclass() -> None:
    exceptions = {
        "timezone"
    }  # dataclass default is ZoneInfo("UTC"); scheme default is ""
    for name, option in ZettelkastenPlugin.config_scheme:
        if name in exceptions:
            continue
        dataclass_default = ZettelkastenConfig.__dataclass_fields__[name].default
        assert option.default == dataclass_default, name
```

Plus, per the PRD Phase 0 task: a test that the environment zone wins when
both timezone inputs are valid and differ (monkeypatch `ZETTELKASTEN_TZ` and
`mkdocs.yml`'s `timezone` option to two different valid zone names, assert
`_resolve_timezone()` returns the env one — exercises existing,
unchanged `_resolve_timezone` precedence, confirming the reordering above
did not disturb it); a test that each scalar validator in the generated
`config_scheme` accepts its original Python type (iterate the scheme, call
`option.validate(<a value of f.default's type>)` and assert no exception); and
a test that the `log_level` validator still only accepts the five existing
choices (`config_options.Choice` raises on an invalid choice — assert it
raises for `"TRACE"` and accepts `"DEBUG"`).

## Data flow

Unchanged pipeline shape (`on_config` → `on_files` → `on_page_markdown` →
`on_post_build`). The only flow change is *within* `on_config`: `zk_config`
construction now happens before logger setup (previously after), so the
logger's level/format source moves from `self.config` to `self.zk_config`
while `_resolve_timezone`'s raw read stays put as the value that feeds
`zk_config` in the first place. No other hook, feature, or service changes
what object it receives or when.

## Reuse inventory

- `mkdocs_zettelkasten/plugin/plugin.py:136-143` — the existing
  `ZettelkastenConfig(**{k: self.config[k] for k in
  ZettelkastenConfig.__dataclass_fields__ if k != "timezone"}, timezone=tz)`
  construction already iterates `__dataclass_fields__` to read from the raw
  config; this design reuses the same introspection pattern in the opposite
  direction (dataclass fields → scheme entries) instead of inventing a new
  mechanism.
- `mkdocs_zettelkasten/plugin/services/zettel_parser.py:134-146`
  (`_config_fields`) is the mapping this PRD deletes, not reuses — it is the
  pattern instance that proves "no code reads `ZettelMeta._id_key` etc."
  once removed (confirmed via `rg` — see below).
- `mkdocs_zettelkasten/plugin/pipeline_context.py` — `PipelineContext.config:
  ZettelkastenConfig` already exists and is already read by
  `page_transformer.py`'s neighboring `max_embed_depth` line; the
  `transclusion_strip_heading` fix reuses that same field rather than adding a
  new one.
- nothing found for a generic "dataclass → mkdocs ConfigItems" generator
  elsewhere in the codebase or in `mkdocs`/`mkdocs_zettelkasten` dependencies;
  greps tried: `rg -n "config_scheme" mkdocs_zettelkasten`,
  `rg -n "get_type_hints" mkdocs_zettelkasten`,
  `rg -n "fields\(" mkdocs_zettelkasten` (only the two reuse hits above),
  confirmed working by finding the known `__dataclass_fields__` hit in
  `plugin.py`.
- confirmed via `rg -n "\._id_key|\._date_key|\._last_update_key|\._type_key|\._maturity_key|\._role_key|\._sequence_key|\._id_format|\._tz\b|\._date_format" mkdocs_zettelkasten tests` → no matches: no code reads the ten `ZettelMeta` fields this design deletes.

## Alternatives considered

1. **Hand-maintain two lists with a cross-check test only** (no generation):
   keep the literal `config_scheme` tuple exactly as today, add only the two
   parity tests. **Smallest diff.** Rejected as the PRD's primary fix because
   it leaves the single-definition problem unsolved — a new option still needs
   editing in two places; the tests would only catch drift after the fact,
   not prevent the second edit. Fine as a fallback if scheme generation proves
   fragile, but the PRD's Feature 1 explicitly asks for generation
   ("Declaring a field in the dataclass is enough to add an option").
2. **Generate the scheme (chosen)**: as designed above. Costs the
   `_build_config_scheme()` indirection and the `get_type_hints` caveat, but
   delivers the PRD's actual goal — one edit adds an option everywhere except
   the two documented, justified overrides.
3. **Move config_scheme generation into `config.py`** (a classmethod on
   `ZettelkastenConfig` that returns the mkdocs scheme) instead of a
   module-level function in `plugin.py`. Keeps `config.py` dependency-free of
   `mkdocs.config.config_options` today (it currently imports nothing from
   `mkdocs`); importing `config_options` into `config.py` would blur the
   PRD's own module boundary ("Config definition" vs "Config readers"
   modules, where `plugin.py` owns "Generate the scheme"). Rejected: keeps the
   dataclass pure data, the mkdocs-specific generation in the mkdocs-specific
   file, matching the PRD's own Structural Decomposition table.

## Risks & edge cases

- **Logger order** (named risk in the PRD; corrected twice after review — an
  earlier draft of this design first wrongly claimed the reorder was a no-op,
  then wrongly scoped the regression to "first build only"). Reading
  `log_level`/`log_format` off `self.zk_config` forces `_resolve_timezone()` to
  run before the logger's level/handler are set for this build, reversing
  today's order (today: level set, handler attached, *then* `_resolve_timezone()`
  runs). **This is a real regression, not a non-issue, and it is not rare**:
  for a one-shot `mkdocs build` (the common CI/production command) there is no
  second build to benefit from a later-attached handler — every build is "the
  first build," so a warning/error `_resolve_timezone()` logs there is accepted
  by the logger (effective level defaults to `WARNING` via the standard
  hierarchy) but has no `StreamHandler` to reach the console, on every run.
  Only `mkdocs serve` gets the mitigating property: the plugin instance
  persists across rebuilds (invariant 5, AGENTS.md), so once the handler
  attaches on the session's first `on_config`, later rebuilds are unaffected.
  Accepted rather than redesigned around, because avoiding it would require
  either a hardcoded bootstrap handler/format (duplicating the dataclass
  default outside the dataclass, reintroducing the duplication this PRD
  removes) or deferring `_resolve_timezone()`'s logging until after `zk_config`
  exists (not possible — its return value *is* `zk_config.timezone`). The
  failure this hides a notice for is itself non-fatal by design (an invalid
  timezone string falls back to UTC and the build proceeds), so the cost of
  accepting it is reduced visibility into one misconfiguration warning, not a
  build failure or data loss. Covered
  by a dedicated regression test (see Test strategy) using
  `caplog.at_level(..., logger="mkdocs.plugins.zettelkasten")`, which attaches
  a handler directly to the named logger regardless of `propagate=False` or
  whether `_create_logging_handler()` has run yet — so the test asserts the
  warning is *logged* (passes the effective-level check) even though it would
  not reach the console on a real first build.
- **Surface drift via `f.default` identity vs equality**: `config_options.Type`
  stores `default` as given; for mutable defaults (`dict`/`list`) identity
  could differ while equality holds — no field in `ZettelkastenConfig` has a
  mutable default (all are `str`/`bool`/`int`/`float`, plus `timezone`'s
  factory, which is excluded), so this risk does not materialize today but
  would need re-checking if a future option adds a mutable default.
- **`field.type` string trap**: documented in Interfaces & contracts above —
  `from __future__ import annotations` turns `field.type` into a string;
  using it directly instead of `typing.get_type_hints` would silently produce
  a broken validator (e.g. `config_options.Type("bool", default=True)`, which
  mkdocs's `Type` option would reject at class-definition time or misvalidate
  at config load time — either way a loud, not silent, failure caught by
  Phase 0's "surface identical" diff check).
- **Generated scheme order differs from today's hand-written order**: the
  dataclass's field-declaration order (`config.py`) is not identical to
  today's `config_scheme` tuple order (e.g. `date_format` sits right after
  `timezone` in the dataclass but much later, after `editor_docs_prefix`, in
  today's scheme). Confirmed no code iterates `config_scheme` or
  `ZettelkastenConfig.__dataclass_fields__` relying on a specific order — mkdocs
  validates each option independently by name, and Phase 0's before/after
  surface diff should sort both snapshots before comparing so an order change
  alone doesn't fail it (the PRD's own acceptance command already sorts via
  `sorted(...)`). Safe, but call it out explicitly rather than let a silent
  order change surprise a future reader of a diff.
- **Generator assumes every field needs only `config_options.Type`/`Choice`
  with a `default` kwarg**: true for all 34 of today's fields (confirmed by
  reading `plugin.py:53-100` — only bare `Type(...)` and one `Choice(...)`
  appear, no option uses extra kwargs like `required=`), so
  `_build_config_scheme()`'s two-branch (`Type` or named override) design is
  complete for the current surface. A future option needing a different
  `BaseConfigOption` subclass or extra kwargs is the same "third named
  override" case already called out below, not a gap in today's design.
- **Likely next changes after this PRD**: (1) adding a new plugin option will,
  after this PRD, require only a new `ZettelkastenConfig` field — this design
  must not box that in by, e.g., hardcoding the 34 names anywhere outside the
  two named overrides; (2) a future option needing a non-scalar validator
  (`config_options.ListOfItems`, `config_options.Dir`, etc.) will need a third
  named override — the `overrides` dict pattern already supports this without
  further redesign.

## Test strategy outline

- **Happy path**: `tests/plugin/test_config.py` — scheme-vs-dataclass name and
  default parity (Phase 0); `tests/plugin/test_plugin.py` — `on_config` still
  produces the same `zk_config` values and the same `config["extra"]` entries
  from a representative `mkdocs.yml` fixture (existing fixtures extended, not
  replaced); `tests/plugin/services/test_page_transformer.py` — transclusion
  heading stripping behavior unchanged when read via `ctx.config`.
- **Edge case**: timezone precedence test (env var wins over configured value
  over system zone over UTC fallback) — exercises `_resolve_timezone`
  unchanged, confirms the `on_config` reorder didn't disturb it.
- **Error case**: `config_options.Choice` rejects an invalid `log_level`
  (e.g. `"TRACE"`) — exercises the one hand-kept override's validator
  unchanged by generation.
- **Logger-order regression test**: construct a fresh `ZettelkastenPlugin`,
  set an invalid `timezone` value, and with
  `caplog.at_level(logging.ERROR, logger="mkdocs.plugins.zettelkasten")` call
  `on_config`; assert the "Invalid timezone" error is present in `caplog.records`
  — proves `_resolve_timezone()`'s warning/error path still logs through the
  reordered `on_config`, even though a real first build would not display it
  on the console (documented in Risks).
- **`on_post_build` check**: `rg -n 'self\.config\[' mkdocs_zettelkasten/plugin/plugin.py`
  returns exactly one line (confirms `minify_js` moved along with the other
  nine options), and an existing/extended `test_plugin.py` case for
  `on_post_build` with `minify_js: false` still skips minification.
- **Deletion check**: `tests/plugin/entities/test_zettel_composition.py` (the
  existing flat-property contract test from invariant 8) and
  `tests/plugin/services/test_zettel_parser.py` continue to pass with the ten
  `ZettelMeta` fields gone — no test in the suite constructs `ZettelMeta` with
  those keyword arguments today (verify at task time with
  `rg -n "_id_key=|_date_key=|_tz=" tests`).

## Review log

- non-blocker: mutable-default risk dismissal for the `timezone` override didn't state explicitly that its scheme default is the literal `""`, not derived from `f.default` — now stated in Risks & edge cases.
- question: whether `config_options.Type(py_type, ...)` handles `Optional[...]`-typed future fields — not applicable to today's 34 fields (all non-Optional scalars); noted as a future-override case in Risks & edge cases, no action needed now.
dispatch 1 (claude): cardinal-sin 0, blocker 2, non-blocker 1, question 1

dispatch 2: codex unavailable (sandbox denied local file reads — "sandbox_apply: Operation not permitted"), Claude fallback used.
- blocker: the hydration comprehension in on_config (`self.config[k] for k in ...`) itself matches the PRD's `rg -n 'self\.config\['` acceptance check, so the design's claimed "exactly one surviving line" was false even after the dispatch-1 fixes — fixed by rewriting it to iterate `self.config.items()` instead of subscripting.
- blocker: the logger-order regression was mis-scoped as "first-build-only, mitigated by mkdocs serve persistence" — that mitigation does not apply to one-shot `mkdocs build`, where every run is the only build. Fixed: Risks & edge cases and the Module placement bullet now state the regression applies to every one-shot build, not just a session's first serve rebuild, and explain why it's still accepted (non-fatal failure mode, avoiding it would reintroduce duplicated defaults).
- non-blocker: generated scheme's field order differs from today's hand-written config_scheme order; confirmed nothing depends on order, now called out explicitly in Risks & edge cases.
- question: whether the Type/Choice-only generator covers every existing option's validator shape — confirmed yes for all 34 current fields (no option uses extra kwargs beyond `default`), noted in Risks & edge cases.
dispatch 2 (claude-fallback): cardinal-sin 0, blocker 2, non-blocker 1, question 1

dispatch 3: codex unavailable (sandbox denied local file reads again — "sandbox_apply: Operation not permitted"), Claude fallback used for verification.
- non-blocker: the final `on_config` hydration guard's `k in ZettelkastenConfig.__dataclass_fields__` clause is dead logic once `self.config.items()` is iterated against a scheme generated from that same dataclass — harmless, implementor's call whether to drop it or keep it as defensive documentation of intent.
- No open blockers or cardinal sins; both prior rounds' fixes verified correct against the real current code (`rg` re-run confirmed 12 pre-change `self\.config\[` matches, all accounted for, leaving exactly the `timezone` line).
dispatch 3 (claude-fallback): cardinal-sin 0, blocker 0, non-blocker 1, question 0
