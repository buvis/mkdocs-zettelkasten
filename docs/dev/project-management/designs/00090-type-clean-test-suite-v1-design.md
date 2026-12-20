# Design: Type-clean the test suite

## Architecture fit

Test-only change. No plugin or theme layer is touched — the PRD's own Must-
have "no production file under `mkdocs_zettelkasten/` changes" holds
throughout (this is a PRD requirement, not an `AGENTS.md` invariant).
Two surfaces change:

1. **Test files** under `tests/plugin/`, `tests/e2e/`, `tests/scripts/` — each
   gets pyright-satisfying types at its mock/fixture boundaries, with the
   runtime object construction unchanged.
2. **Tooling config** — `pyproject.toml` (new `[tool.pyright]` table),
   `.github/workflows/pr-check.yml`, and `Makefile` — widen the pyright
   invocation from `mkdocs_zettelkasten/` to the whole repo and teach pyright
   where the `dev/scripts/` import root lives.

**Re-measurement note (binds the Phase 0 task's premise).** The PRD's premise
says "68 errors in 14 files, re-measured 2026-12-10." A fresh `uv run pyright`
at design time (2026-12-14) reports **108 errors in 19 files** — five files
not in the PRD's list (`tests/plugin/utils/test_build_output.py`,
`tests/plugin/test_config.py`, `tests/plugin/test_rebuild_idempotency.py`,
`tests/plugin/test_vault_compatibility.py`, `tests/plugin/test_page_urls.py`)
have pyright errors now, from PRDs landing after the PRD's measurement. This
design covers every error pattern found in the current `uv run pyright`
output, including those five files, so Phase 0's task is not narrowed to the
stale 14-file list — the task's own premise line ("report any file outside
the list") is satisfied by widening scope to match, not by treating the
extra files as out-of-scope. This design deliberately does **not** edit the
PRD (design-solution never edits the PRD per its own contract) — the
decision is: the PRD's premise and Location list stay as written (68/14,
stale), and this design's Module placement table below is the authoritative
file set for planning and implementation; a planner reading only the PRD
without this design would under-size the work, which is exactly why the
design doc, not a PRD edit, is the fix for that gap. If the PRD's Location
list gates write access for the task's executor at implementation time, add
the five extra files to it then. **Fixing a reported error can surface a
new one pyright was hiding behind it** (Pattern G below is a concrete case):
treat 108/19 as a floor, not a target count, and re-run `uv run pyright`
until it exits 0 rather than stopping once every currently-listed line is
addressed.

## Module placement

No new files. Edits only, grouped by the error pattern each file needs (a
file may need more than one pattern):

| File | Pattern(s) |
|---|---|
| `tests/plugin/conftest.py` | A (widen `_make_zettel_mock` `path` param), E (dunder assignment via a typed target) |
| `tests/plugin/test_feature.py` | B (annotate `_StubFeature.extra_key`), C (construct a real `ZettelkastenConfig()` instead of `None`) |
| `tests/plugin/test_plugin.py` | D (type the dict literal as `MkDocsConfig`) |
| `tests/plugin/test_config.py` | D (type the dict literal as `Config`), F (import `ValidationError` from `mkdocs.config.base`) |
| `tests/plugin/test_page_urls.py` | G (type the plugin lookup as `ZettelkastenPlugin`, then H — see Interfaces) |
| `tests/plugin/test_vault_compatibility.py` | G (type the plugin lookup as `ZettelkastenPlugin`) |
| `tests/plugin/test_rebuild_idempotency.py` | H (narrow `File \| None` / `str \| None` before use) |
| `tests/plugin/adapters/test_prev_next_page.py` | A (callers pass `str`, now accepted) |
| `tests/plugin/adapters/test_transclusion.py` | M (build a real `Files`, not a `cast`), H (narrow `str \| None` before `in`) |
| `tests/plugin/services/test_page_transformer.py` | D (type `list[MagicMock]` as `list[Feature]`) |
| `tests/plugin/services/test_parallel_safety.py` | H (narrow `LinkMap \| None`), D (type the dict literal as `MkDocsConfig`) |
| `tests/plugin/services/test_service_chains.py` | H (narrow `LinkMap \| None` and `.resolved` access) |
| `tests/plugin/services/test_validation_service.py` | I (fix `backlinks` fixture keys to `int`) |
| `tests/plugin/services/test_zettel_service.py` | H (narrow before `.id` access) |
| `tests/plugin/utils/test_build_output.py` | D (type `SimpleNamespace` as `PipelineContext`, dict as `MkDocsConfig`), C (type the deliberate `None` `files` arg), H (narrow `File \| None` attrs) |
| `tests/plugin/utils/test_metadata_utils.py` | N (annotate `caplog: pytest.LogCaptureFixture`, drop its now-dead existing ignores) |
| `tests/e2e/test_transclusion.py` | H (narrow `str \| None` before `in`) |
| `tests/scripts/test_check_contrast.py` | J (pyright resolves via new `extraPaths`, no file edit needed) |
| `tests/scripts/test_import_obsidian.py` | J (same) |
| `pyproject.toml` | K (new `[tool.pyright]` table with `extraPaths`) |
| `.github/workflows/pr-check.yml`, `Makefile` | L (drop the `mkdocs_zettelkasten` scope argument) |

## Interfaces & contracts

**Pattern A — widen `_make_zettel_mock`'s `path` parameter** (`tests/plugin/conftest.py:15`):

```python
path: str | Path | PurePosixPath | None = None
```

No change to the body (`z.path = path if path is not None else PurePosixPath(rel_path)`
already accepts any of the three). This is the one signature PRD 00090 names
explicitly; it also clears every `test_prev_next_page.py` error (callers pass
plain `str` literals).

**Pattern B — annotate `_StubFeature.extra_key`** (`tests/plugin/test_feature.py:11`):

```python
self.extra_key: str | None = None
```

Without the annotation pyright infers the narrowed literal type `None`, which
fails the `Feature` protocol's `extra_key: str | None` (protocol fields are
invariant). This one-line annotation is the entire fix for every
`_StubFeature is incompatible with protocol "Feature"` finding in that file.
(Checked: `depends_on=()` is also unannotated, and the `Feature` protocol
requires `depends_on: tuple[str, ...]`, but annotating `extra_key` alone is
confirmed sufficient — no `depends_on` mismatch surfaces after it, so no
further annotation is needed here.)

**Pattern C — construct a real object instead of typing a deliberate `None`,
where the real object is free to build; `cast` only where the test's intent
specifically requires passing `None`.**

`tests/plugin/test_feature.py`, every `resolve_features([...], None)` call:
`ZettelkastenConfig()` takes no required arguments, so build the real thing —


```python
from mkdocs_zettelkasten.plugin.config import ZettelkastenConfig

...
resolve_features([], ZettelkastenConfig())
```

— rather than lying to the type checker about a `None` the stub's
`is_enabled` would ignore anyway. **Exception:**
`tests/plugin/utils/test_build_output.py:92` passes `None` as `files` *on
purpose*, to assert that `add_generated_file_to_build` raises `AttributeError`
on a missing `Files` object — here a real `Files()` would defeat the test's
own point, so this is the one site that keeps a `cast`:

```python
from typing import cast

...
add_generated_file_to_build(cast("Files", None), ...)
```

`Files` stays a plain, unguarded import here — `test_build_output.py`
already imports `Files` (and `File`) at module level and calls `Files([...])`
at runtime in nine other places, so moving it under `TYPE_CHECKING` would
break those call sites (ruff's own `TC004` flags exactly this mistake). The
quoted-string form of the `cast` argument is still load-bearing regardless
(see the ruff blocker in Pattern D below) — only the import-placement half
of that rule doesn't apply when the name is already needed at runtime.

**Existing suppression comments in the repo (do not extend, do not remove
here, except where an edit below makes one provably dead).**
`tests/plugin/utils/test_date_utils.py:58,81` carries the same "deliberate
`None`" shape Pattern C/the `test_build_output.py:92` exception cover.
`tests/plugin/entities/test_zettel_composition.py` (not
`tests/plugin/test_zettel_composition.py` — correct path) and
`tests/plugin/services/test_parallel_safety.py:175,178` carry a different-
shaped `[misc]` suppression (frozen-attribute assignment on a dataclass),
unrelated to any pattern in this design. Building real objects (Pattern C)
or casting explicitly (its one exception, Pattern D) is this PRD's pattern
precisely *because* the PRD forbids adding new suppressions, not because
the old ones are wrong — leave all of the above in place; a follow-up (PRD
00092 is the natural home, since it already touches these mock/factory
boundaries) can reconcile the styles repo-wide. (Pattern N below is the one
case where fixing *this* PRD's errors incidentally makes an *existing*
suppression dead, not these.)

**Pattern D — type a test double as the production parameter type via a
quoted `typing.cast`, with the type-only import under `TYPE_CHECKING`.**
Applies at every call site where a test passes `dict`, `SimpleNamespace`, or
`list[MagicMock]` where the callee's signature names a concrete MkDocs or
plugin type (`MkDocsConfig`, `Config`, `PipelineContext`, `Files`,
`list[Feature]`). **The quoting and the `TYPE_CHECKING` guard are not style
— `pyproject.toml`'s `[tool.ruff.lint] select = ["ALL"]` has no `TC` (flake8-
type-checking) exemption, and an unquoted `cast(X, ...)` with `X` imported
at module level fails `TC006`/`TC002`,** which `make check`'s lint step
would then catch as new lint errors this PRD introduces (production code
already uses the quoted form: `mkdocs_zettelkasten/plugin/plugin.py:354`,
`cast("str", ...)`). Example (`tests/plugin/test_plugin.py:192`):

```python
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from mkdocs.config.defaults import MkDocsConfig
...
plugin.on_config(cast("MkDocsConfig", {"extra": {}}))
```

Same shape — quoted `cast("Type", ...)` — for `test_config.py`
(`cast("Config", {...})` for `pre_validation`), `test_build_output.py`
(`cast("PipelineContext", SimpleNamespace(...))`), `test_parallel_safety.py`
(`cast("MkDocsConfig", {})`), and `test_page_transformer.py`
(`cast("list[Feature]", [MagicMock(), ...])`). `test_page_urls.py` and
`test_vault_compatibility.py` already have a `TYPE_CHECKING` block to
extend rather than add.

**Guard the type import under `TYPE_CHECKING` only when the name is not
already imported at runtime elsewhere in the same file.** `MkDocsConfig` and
`PipelineContext` aren't runtime-imported in any of the files above, so they
go under `TYPE_CHECKING` as shown. **Exception: `test_build_output.py`
already imports `Files` (and `File`) at module level and calls `Files([...])`
at runtime in nine places (lines 34, 48, 61, 77, 112, 131, 149, 163, 175)**
— moving that import under `TYPE_CHECKING` would raise `NameError` at every
one of those call sites, and ruff's own `TC004` ("move import out of a
type-checking block") flags exactly this mistake. For `test_build_output.py`'s
`cast("Files", None)` (the one exception to Pattern C, above) and its other
`cast("MkDocsConfig", {...})` sites: keep the existing runtime
`from mkdocs.structure.files import File, Files` import as-is and
add only a `TYPE_CHECKING`-guarded `MkDocsConfig` import — quote every cast
regardless of which import style backs it; only the import's placement
depends on whether the file already needs that name at runtime. Each call
site keeps its existing dict/SimpleNamespace/MagicMock literal; only the
call expression gains the `cast(...)` wrapper. No runtime behavior changes
— `cast` is erased at runtime, and a quoted cast argument is just a string
literal pyright parses, needing no `from __future__ import annotations` in
the file (only two of the files touched here have that import; it is
unrelated to whether `cast("Type", ...)` works).

**Pattern E — dunder assignment via a quoted `cast("Any", ...)`**
(`tests/plugin/conftest.py:93-94`):

```python
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from typing import Any
...
cast("Any", z).__hash__ = lambda _self: hash(zettel_id)
cast("Any", z).__eq__ = lambda _self, other: getattr(other, "id", None) == zettel_id
```

`MagicMock`'s type stub declares `__hash__`/`__eq__` with the `object`
signature, which the lambda's signature doesn't match; `cast("Any", z)`
targets only these two assignment lines, not the whole mock. (`Any` itself
is cheap enough that an unguarded `from typing import Any` at module level
is also fine stylistically, but keeping it under `TYPE_CHECKING` alongside
`cast` avoids a one-off exception to the rule the row above states.)

**Pattern F — stop importing `ValidationError` through the private re-export**
(`tests/plugin/test_config.py:48`):

```python
from mkdocs.config.base import ValidationError
...
with pytest.raises(ValidationError):
```

Replaces `with pytest.raises(config_options.ValidationError):`. Verified:
`mkdocs.config.base.ValidationError` is the class `config_options` was
re-exporting; `mkdocs.config.base` is the module pyright accepts as the
export site (the `config_options` import trips the private-import-usage
check because it isn't in that module's `__all__`).

**Pattern G — type an `MkDocsConfig.plugins[...]` lookup as the concrete
plugin class via a quoted `typing.cast`** (`tests/plugin/test_page_urls.py:310,428,602`
and `tests/plugin/test_vault_compatibility.py:200`):

```python
from typing import TYPE_CHECKING, cast

if TYPE_CHECKING:
    from mkdocs_zettelkasten.plugin.plugin import ZettelkastenPlugin
...
plugin = cast("ZettelkastenPlugin", config.plugins["zettelkasten"])
ctx = plugin._ctx
assert ctx is not None
```

`config.plugins["zettelkasten"]` is typed `BasePlugin[Unknown]` by MkDocs'
own `PluginCollection.__getitem__`; the concrete subclass is runtime-correct
but erased by the collection's generic typing. `test_page_urls.py`'s
`relationship_ctx` fixture (already typed `-> Any`) gets the same `cast`
inside the fixture body so its return value stays accurate, not because its
own declared type needs to change. **The `assert ctx is not None` line is
required only at `test_page_urls.py:310`**: `ZettelkastenPlugin._ctx` is
declared `PipelineContext | None` (`mkdocs_zettelkasten/plugin/plugin.py:100`),
and today's `BasePlugin[Unknown]` error is hiding that optionality from
pyright — once Pattern G's `cast` removes that error, the direct
`ctx.url_by_rel_path[rel]` / `ctx.url_for(...)` accesses right below line
310 trip `reportOptionalMemberAccess`/`reportOptionalSubscript` unless
narrowed first. This is this PRD's clearest instance of "fixing a reported
error surfaces a new one behind it" (Architecture fit, above) — apply the
`assert` as part of the same edit at line 310, not as a follow-up re-run.
Lines 428 and 602 return `ctx` into an already-`Any`-typed value
(`relationship_ctx -> Any`, and a `tuple[Any, Path, bool]` at 428) without
dereferencing it there, so the cast alone clears them with no new optional-
access error; add the same `assert` at 428 anyway for runtime clarity (it's
one line, and every later use of that `ctx` in the test body benefits), but
it is not required for pyright to pass there. `test_vault_compatibility.py:200`'s
`.zettel_service` attribute is not declared `Optional`, so it needs no
`assert` at all.

**Pattern H — narrow an `X | None` before member/operator use.** Applies to
every optional-member-access/operator finding (`test_rebuild_idempotency.py`,
`test_service_chains.py`, `test_parallel_safety.py`, `test_zettel_service.py`,
`test_build_output.py`, `tests/e2e/test_transclusion.py`, and
`test_transclusion.py` (adapters) lines 51-52 — **not** `test_metadata_utils.py`,
which is Pattern N only). Add an `assert x is not None` immediately before
the first access in each case — e.g. `tests/e2e/test_transclusion.py:42`:

```python
note_id = page.heading_id  # str | None
assert note_id is not None
assert "20260223124437" in note_id
```

and `tests/plugin/test_rebuild_idempotency.py:108`:

```python
file_obj = files.get_file_from_path("note.md")
assert file_obj is not None
page = Page(None, file=file_obj, config=cfg)
```

**Chained-call sites need a local variable before the `assert` can narrow
anything** — `tests/plugin/utils/test_build_output.py:138` and `:160` call
`files.get_file_from_path(...).abs_src_path` inline, and `:120-124` compares
`added` (itself `File | None`) before its first attribute access at `:121`.
Pull the call result into a local first, then assert, then use the local:

```python
added = files.get_file_from_path("generated/x.json")
assert added is not None
assert added.abs_src_path == ...
```

An `assert` is a real runtime check (it fails loudly if the fixture setup
ever stops producing the value), not a suppression — this is the same
pattern `tests/plugin/services/test_service_chains.py`'s eight
`"resolved" is not a known attribute of "None"` findings and
`test_zettel_service.py:124`'s `.id` finding resolve with.

**Pattern I — fix `test_validation_service.py`'s `backlinks` fixture to key
by each zettel's own `id`**, matching `ValidationService.validate`'s real
signature (`backlinks: dict[int, list[...]]`, unchanged by this PRD):

```python
vs.validate(store, {z1.id: [z1]}, [], [])  # was {"a.md": [z1]}
...
vs.validate(store, {z1.id: [z1], z2.id: [z2]}, [], [])  # the two-zettel case, line 179
```

This is a genuine test-data bug, not just a missing annotation:
`ValidationService._check_orphans`
(`mkdocs_zettelkasten/plugin/services/validation_service.py:128-140`) builds
`targeted_ids = set(backlinks.keys())` and compares it against each
`zettel.id` — so the key **is** dereferenced, and the string keys today
(`"a.md"`) never match any `int` id, meaning **every zettel in these 9
tests is already an orphan today**, not the reverse. None of the 9 tests
asserts on orphan issues, though (each filters `vs.get_issues(...)` on
`check == "stale_fleeting"` / `"missing_type"` / `"broken_sequence"`), so the
corrected keying is a real fixture-semantics change — from "this zettel has
no backlinks" to "this zettel has the backlink(s) given" — that happens to
be harmless for every current assertion. Re-verify that at implementation
time rather than trusting this description; key every occurrence by the
already-constructed zettel's own `.id` (`z1.id`, `z2.id`), never a hardcoded
integer, so each of the 9 occurrences stays self-consistent whatever id its
`_make_zettel(...)` call used.

**Pattern J — no file edit; `extraPaths` resolves the import.** Covered by K below.

**Pattern K — `pyproject.toml`: new `[tool.pyright]` table, scoped to the
same paths the repo actually has Python in:**

```toml
[tool.pyright]
include = ["mkdocs_zettelkasten", "tests", "dev/scripts"]
extraPaths = ["dev/scripts"]
```

Plain `[tool.pyright]` with no `include` makes pyright walk every `.py` file
on disk regardless of `.gitignore` (pyright doesn't read it), which would
catch any stray script under the git-ignored `docs/dev/tmp/` or a tracked
`docs/dev/project-management/spikes/` throwaway — neither exists today
(checked: nothing outside `mkdocs_zettelkasten/`, `tests/`, and
`dev/scripts/` currently matches `*.py`), so this is a latent risk this
PRD's own gate-widening would otherwise introduce, not a current failure.
`extraPaths` is still needed alongside `include` — it is what makes
`import check_contrast` resolve as a top-level module from inside
`dev/scripts/`; `include` only decides which files pyright *checks*, not
where it looks for importable modules. This makes pyright resolve `from
check_contrast import ...` and `from import_obsidian import ...` the same
way `sys.path.insert(...)` already makes them resolve at runtime (that
`sys.path.insert` in `test_check_contrast.py` stays — it's the runtime fix;
`extraPaths` is the type-checker-only counterpart, not a replacement) — no
test file changes needed for `test_check_contrast.py` / `test_import_obsidian.py`.

**Pattern L — gate files, unscope the pyright invocation:**

`.github/workflows/pr-check.yml`, the lint job step:

```yaml
      - run: uv run pyright
```

`Makefile`, the `typecheck` target:

```makefile
typecheck:
	uv run pyright
```

Both currently read `uv run pyright mkdocs_zettelkasten/` (`Makefile:20`,
`pr-check.yml:23`); drop the scope argument so both run the whole repo. This
is Phase 1 of the PRD's own task list, strictly after Phase 0's fixes land
(a widened gate run before the fixes land would fail on the very code
Phase 0 is fixing).

**Pattern M — build a real `Files` instead of casting a list, inside the
existing `_files_and_page` helper** (`tests/plugin/adapters/test_transclusion.py:13-18`;
the design's working name "`_page_and_files`" above was wrong — the real
helper is `_files_and_page`, returns `(files, page)` in that order, and
every one of its 13 call sites already unpacks `files, page = _files_and_page(...)`,
so the fix changes what `files` *is*, never the call sites):

```python
from mkdocs.structure.files import File, Files


def _files_and_page(*src_paths: str) -> tuple[Files, MagicMock]:
    """Real MkDocs Files for the given sources plus a page rendered from index.md."""
    files = Files(
        [File(p, "/docs", "/site", use_directory_urls=True) for p in src_paths]
    )
    page = MagicMock()
    page.file = File("index.md", "/docs", "/site", use_directory_urls=True)
    return files, page
```

13 of this file's 15 errors are a `list[File]` passed where
`adapt_transclusion` expects `Files` (not a `dict`/`SimpleNamespace`
mismatch, so it's distinct from Pattern D). `adapt_transclusion` only
iterates `files` (`mkdocs_zettelkasten/plugin/adapters/transclusion.py:244`),
so constructing a real `Files([...])` around the existing `File` list is
both the honest fix and less code than a `cast`, and no call site changes.
The remaining 2 errors in this file (`str | None` used with `in`, lines
51-52) are Pattern H.

**Pattern N — annotate `caplog` with its real pytest type, and drop the
suppressions that become dead once it's typed** (`tests/plugin/utils/test_metadata_utils.py:47,63`):

```python
import pytest
...
def test_...(self, caplog: pytest.LogCaptureFixture) -> None:
```

(replacing `caplog: object`; `pytest` is not currently imported in this
file — add it). The two `caplog.at_level(...)` suppression comments on
lines 51 and 67 are **live today** (they're why pyright currently reports
only 3 errors in this file — 55, 59, 70 — not 5; the two on 51/67 already
suppress their line). The suppressions on lines 56, 60, and 71 are already
dead before this change. Once `caplog` is correctly typed, `caplog.records`
and `caplog.at_level(...)` both resolve and **all five** become dead
(suppressing nothing that still errors); **delete all
five as part of this edit**. This is not "adding a suppression marker" (the
PRD's constraint on *new* ones) — removing dead ones nets the diff negative
on that axis and satisfies the Phase 0 acceptance check by construction,
since there is nothing left to match on those lines.

## Data flow

No runtime data flow changes anywhere — every fix is either (a) a type
annotation/signature widening that accepts a strictly larger set of already-
valid runtime values (Pattern A, B), (b) a `cast` that changes pyright's
belief about an expression's type without touching the expression's runtime
value (Pattern C, D, E, G), (c) an `assert` that narrows a type and also adds
a real (passing, given current fixtures) runtime check (Pattern H), (d) a
corrected literal test fixture value that must match the production
signature's real key type (Pattern I), or (e) tooling config read only by
`pyright`/CI/`make`, never by the application (Pattern K, L). `make check`'s
493 plugin tests and 202 e2e tests, and the strict docs build, are the
regression backstop — Pattern I is the only one where fixture *values*
change, so it's the one pattern whose test assertions need a second look
(done above) rather than a mechanical type-only diff.

## Reuse inventory

- `tests/plugin/conftest.py:_make_zettel_mock` — the one helper the PRD names
  directly; reused (widened in place), not duplicated.
- `typing.cast` — stdlib, already imported in several test files
  (`tests/plugin/test_page_urls.py` already imports `Any` from `typing`); no
  new dependency.
- Greps run (verb/noun synonyms per the reuse-sweep convention; no
  `rules-library/rationalizations.md` present on this host for this repo, so
  these are my own synonym sets):
  - `rg -n "pyright" pyproject.toml Makefile .github/workflows/pr-check.yml` →
    found the two existing scoped invocations (Pattern L) and confirmed no
    prior `[tool.pyright]` table exists (nothing found searching for that
    table header).
  - `rg -n "class Feature\b|extra_key|class _StubFeature"
    tests/plugin/test_feature.py mkdocs_zettelkasten/plugin/feature.py` →
    located the `Feature` protocol and the stub (Pattern B/C).
  - `rg -n "ValidationError" tests/plugin/test_config.py` and a `uv run
    python3 -c "..."` probe of `mkdocs.config.config_options.ValidationError`'s
    `__module__` → confirmed `mkdocs.config.base` as the public export
    (Pattern F).
  - `rg -n "_ctx" tests/plugin/test_page_urls.py` and `rg -n "zettel_service"
    tests/plugin/test_vault_compatibility.py` → both are attribute access on
    the same `BasePlugin[Unknown]` shape (Pattern G); nothing suggests a
    second, different root cause.
  - `rg -n "pyright" tests/scripts/test_check_contrast.py` → confirmed no
    existing per-file path hack to reuse or remove; the `sys.path.insert`
    already in the file stays (it's the runtime fix; `extraPaths` is the
    type-checker-only counterpart, not a replacement).

## Alternatives considered

1. **Per-line suppression comments naming the checker, at every error site.**
   Smallest possible diff. Rejected: the PRD explicitly forbids adding any
   new suppression marker ("fix the types instead"), and suppressions would
   leave every one of these call sites silently untyped again the next time
   someone touches them.
2. **Change the production signatures to accept the looser test-double types**
   (e.g. `resolve_features(features: list[Feature], config:
   ZettelkastenConfig | None)`, or have `on_config` accept `dict`). Rejected:
   the PRD forbids any change under `mkdocs_zettelkasten/`, and it would
   widen production APIs to accept inputs that are never valid outside tests.
3. **`cast` + `assert`-narrowing at each test-double call site, widen only the
   one helper the PRD names (`_make_zettel_mock`), fix the one genuine test-
   data bug (Pattern I), and add the one tooling config line
   (`extraPaths`)** — chosen. This is the smallest diff that satisfies both
   "fix the types" and "no production change": every fix is either a `cast`/
   `assert` at the exact line pyright flagged, or (Pattern A, I) a change the
   PRD or the production contract already specifies. The "smallest-diff"
   option above (suppression comments) is smaller in line count but forbidden
   by the PRD; this option is the smallest diff *within the PRD's own
   constraints*.

## Risks & edge cases

- **The 108-vs-68 drift (see Architecture fit) is itself the main risk**: if
  Phase 0's implementor re-measures and only fixes the original 14-file list,
  `uv run pyright` still won't exit 0 and Phase 1's gate-widening would ship
  a gate that immediately fails `make check`/CI on the five newer files. The
  task's own premise line already requires re-measuring and reporting files
  outside the list — this design's file table above is what "report" should
  resolve to: fix all 19, not just the original 14.
- **Pattern I is the one place a wrong fix could silently break a test's
  intent** (changing what a fixture's data means, not just its declared
  type) — re-verify at implementation time that no assertion in
  `test_validation_service.py` reads the `backlinks` keys as paths before
  applying the int-key fix broadly.
- **Next likely changes after this PRD:**
  1. PRD 00092 (real-`Zettel` test factory, already split out) will likely
     retire some of today's `MagicMock`/`cast` test doubles in favor of real
     `Zettel` instances — this design's `cast()` sites are exactly the
     places 00092 will touch, so naming them precisely here (rather than
     leaving them as unlabeled suppressions) gives 00092 a map of what to
     replace.
  2. A future CI run of the now-whole-repo `uv run pyright` is the first
     time this gate runs against **new** test code the loop writes for other
     PRDs; nothing in this design special-cases that — the gate is supposed
     to catch it, which is the PRD's whole point.
  3. If MkDocs' own `PluginCollection` stubs ever start returning a properly
     narrowed type from `__getitem__` (a real possibility — generic
     `TypedDict`-style plugin registries are a common upstream type-stub
     improvement), Pattern G's `cast` calls become redundant, not wrong;
     nothing here boxes that future change in.
- **Nothing in this design makes a future production-type change harder**:
  every `cast`/`assert` is local to its test file and keyed to the
  production signature it targets, so a real production signature change
  later will make pyright re-flag exactly the sites that need updating.

## Test strategy outline

No new tests are added — this PRD's acceptance criteria are already test
*execution* gates, not new test *cases*:

- `uv run pyright` exits 0 (whole repo) — the primary gate, checked after
  every file in the Module placement table is edited.
- `uv run ruff check` and `uv run ruff format --check` both exit 0 — this
  design's `cast(...)` sites are only correct if quoted with their type
  import under `TYPE_CHECKING` (Pattern D's ruff-blocker note); run this
  gate alongside pyright on every edited file, not only at the end, since a
  lint failure here means a specific site was written unquoted.
- `uv run pytest tests/plugin tests/scripts` passes — proves every `cast`/
  `assert`/fixture-key change (Pattern C-I) preserved runtime behavior; this
  is the regression check for the one pattern (I) that touches fixture
  *values*.
- `make check` passes (lint + type + the above tests) — the PRD's Phase 1
  acceptance criterion, run only after Phase 0's fixes land, since Phase 1
  widens the same gate Phase 0 is making pass.
- The PRD's own acceptance line for Phase 0 — that the diff adds no line
  matching a checker-suppression pattern in `tests`/`pyproject.toml` — holds
  by construction: this design introduces zero new suppression comments
  (`cast`/`assert` are ordinary runtime expressions, not comments a checker
  reads specially); Pattern N's five deletions make the diff net negative
  on that count, not merely zero.
- `rg -n "pyright mkdocs_zettelkasten" .github/workflows/pr-check.yml
  Makefile` returns nothing, and `rg -n "uv run pyright$"
  .github/workflows/pr-check.yml Makefile` returns one line in each file —
  Phase 1's acceptance criteria, verified mechanically post-edit.
- E2E (`tests/e2e/test_transclusion.py`'s Pattern H fix) is covered by
  `make test-e2e` per `AGENTS.md`, not by the `pytest tests/plugin
  tests/scripts` line above — note this for the task executor since the
  PRD's own acceptance line only re-runs the plugin/scripts suites.

## Review log

- Dispatch 1 non-blockers (recorded, not further acted on beyond the fixes above):
  the `test_import_obsidian.py` import is actually resolved at runtime via
  `tests/scripts/conftest.py`'s own `sys.path` setup, not that file's own
  `sys.path.insert` line — a wording nuance only, `extraPaths` still fixes the
  pyright-side resolution identically.
- Dispatch 1 questions: the `depends_on` open question raised here was
  resolved in dispatch 2 (confirmed no mismatch; folded into Pattern B above).
dispatch 1 (claude): cardinal-sin 0, blocker 1, non-blocker 5, question 1
- Dispatch 2 (codex) hit a sandbox failure before reading any file
  (`sandbox-exec: sandbox_apply: Operation not permitted`) and returned zero
  findings with "Review blocked" — a genuine outage, not a clean review;
  degraded to a Claude fallback for dispatch 2 per this skill's fallback rule.
- Dispatch 2 non-blockers not already folded into the Interfaces/Risks
  sections above: `tests/plugin/utils/test_date_utils.py:58,81` carries the
  same deliberate-`None` shape as the `test_build_output.py:92` exception to
  Pattern C — left alone, per the "existing suppressions" note above.
dispatch 2 (claude-fallback): cardinal-sin 0, blocker 1, non-blocker 7, question 2
- Dispatch 3 (codex) hit the same sandbox failure as dispatch 2
  (`sandbox-exec` could not start); degraded to a Claude fallback per this
  skill's fallback rule, which applies to every codex dispatch.
- Dispatch 3 confirmed the dispatch-2 ruff blocker's intended fix (quoted
  casts, `TYPE_CHECKING`-guarded imports) is applied correctly in Patterns
  C/D/E/G, but found the fix had introduced a new, narrower instance of the
  same mistake at `test_build_output.py`'s `Files` import (now corrected
  above) and a minor inaccurate claim about `from __future__ import
  annotations` (also corrected above; it was never load-bearing for
  `cast("Type", ...)` — a quoted cast argument is just a string literal).
dispatch 3 (claude-fallback): cardinal-sin 0, blocker 1, non-blocker 1, question 0
