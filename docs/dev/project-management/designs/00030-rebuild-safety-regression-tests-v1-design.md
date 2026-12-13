## Architecture fit

Both tests are pure regression guards over code that already exists and is
believed correct; neither adds or changes a layer.

- The idempotency test exercises the plugin's `on_config` → `on_files` →
  `on_page_markdown` sequence (`mkdocs_zettelkasten/plugin/plugin.py`) end to
  end, on ONE `ZettelkastenPlugin` instance, twice — the exact shape
  `mkdocs serve` drives on every file save. It lands in `tests/plugin/`
  because it needs no browser, only a second in-process MkDocs config/files
  cycle.
- The docs-dir non-pollution test is a read-only assertion over the output of
  an existing session-scoped e2e build fixture
  (`tests/e2e/conftest.py`). It lands in `tests/e2e/` because it reuses those
  fixtures rather than invoking MkDocs itself.

Neither test touches `RelationshipMaterializer`, `PipelineContext`, or any
feature/service file. `plugin.py:182-190` (the `_ctx` rebuild each
`on_files`) is the code under test, unmodified.

## Module placement

Two new test files, no production edits.

- **New**: `tests/plugin/test_rebuild_idempotency.py`
- **New**: `tests/e2e/test_docs_dir_not_polluted.py`

## Interfaces & contracts

### `tests/plugin/test_rebuild_idempotency.py`

```python
from __future__ import annotations

import io
from pathlib import Path

from mkdocs.config import load_config
from mkdocs.config.defaults import MkDocsConfig
from mkdocs.structure.files import get_files

from mkdocs_zettelkasten.plugin.plugin import ZettelkastenPlugin


def _write_fixture_notes(docs_dir: Path) -> None:
    """Five notes wired so every covered relation is nonempty after one
    cycle, each pair chosen so it does not collide with another relation's
    exclusion rule (verified against the real code, not asserted):

    - note A (id 1, tag ``zettelkasten``) links to note B (id 2, tag
      ``zettelkasten``) via an explicit-alias wiki link ``[[2|Note B]]``, so
      B gets ``backlinks`` from A.
    - note A's body also mentions note D's title ("Note D") in plain prose
      (unlinked), so D gets ``unlinked_mentions``.
    - note C (id 3, ``role: moc``) links to note A via ``[[1|Note A]]``, so A
      gets ``moc_parents``.
    - note B and note D (ids 2 and 4) share the ``zettelkasten`` tag and are
      NOT directly linked to each other (unlike A/B, which are excluded from
      their own tag-overlap suggestion by ``SuggestionService._already_linked``
      — verified in ``suggestion_service.py``: any pair already in
      ``linked_pairs`` is skipped before the Jaccard check). Jaccard on a
      single shared tag is 1.0, clearing the default 0.3 confidence
      threshold, so B gets D (and D gets B) in ``suggested_links``.
    - note E (id 5) sets ``sequence_parent_id`` to A's id (1) via the
      configured ``sequence_key`` (``sequence: 1`` in E's frontmatter, using
      the plugin's default ``sequence_key: "sequence"`` meaning "my parent's
      id", per ``sequence_service.py``'s ``children[z.sequence_parent_id]``
      grouping), giving A a nonempty ``sequence_children``.

    Confirmed end-to-end against the real plugin (not just read from source):
    cycle 1 on this fixture set produces backlinks=1 (ids 1,2), moc_parents=1
    (id 1), unlinked_mentions=1 (id 4), suggested_links nonempty on ids 1, 2
    and 4 (id 1's comes from the A-D shared-tag overlap, not from the A-C
    link, which `_already_linked` excludes exactly as this doc's "Suggestion-
    fixture pair must not be already-linked" risk note describes),
    sequence_children=1 (id 1) — every one of the five fields nonempty on at
    least one id.
    """


def _build_config(docs_dir: Path, site_dir: Path, config_path: Path) -> MkDocsConfig:
    """Builds a SELF-CONTAINED config from an in-memory YAML string via
    ``load_config(config_file=io.StringIO(yaml_text), config_file_path=str(config_path))`` —
    deliberately NOT ``config_file=None``. Verified against the installed
    mkdocs source (``mkdocs/config/base.py``): ``config_file=None`` falls
    back to opening ``mkdocs.yml``/``mkdocs.yaml`` from the **current working
    directory**, which during a normal `pytest` run from the repo root IS
    this repo's real `mkdocs.yml` (`theme: zettelkasten`, a `nav` pointing at
    real `docs/` files, `plugins: [search, zettelkasten: {...}]`) — a
    cwd-dependent, repo-content-dependent config the test must not inherit.
    The in-memory YAML sets only ``site_name``, ``docs_dir``, ``site_dir``,
    ``theme: {name: mkdocs}`` (the built-in theme, so no real theme templates
    are needed) and ``plugins: [zettelkasten]`` with no options (options are
    set once, directly on the shared plugin instance — see ``_run_cycle``
    below — not through this per-cycle config). Called with NO extra
    ``.validate()`` afterward: ``load_config`` validates internally and a
    second manual call re-converts already-converted fields (e.g.
    ``exclude_docs``) and raises a spurious ``ValidationError`` (confirmed
    while drafting this design).
    """


def _run_cycle(
    plugin: ZettelkastenPlugin, docs_dir: Path, site_dir: Path, config_path: Path
) -> dict[int, dict[str, list]]:
    """One full on_config -> on_files -> on_page_markdown pass on the SAME
    pre-built ``plugin`` instance, using a FRESH config (``_build_config``)
    and FRESH ``Files`` (``get_files(config)``) each call — exactly as
    ``mkdocs serve`` does per rebuild.

    Deliberately does NOT route the config's own ``plugins:`` list through
    MkDocs' plugin-instantiation path to get a plugin object: MkDocs'
    ``Plugins`` config option (verified in ``mkdocs/config/config_options.py``,
    ``load_plugin_with_namespace``) constructs a BRAND-NEW plugin instance
    every time a config is built/validated, which would silently test two
    independent plugin instances across the two cycles instead of the one
    instance the PRD's whole premise (state surviving a rebuild on one
    instance) requires. Instead: the caller creates `ZettelkastenPlugin()`
    ONCE and calls ``plugin.load_config({"suggestions_enabled": True,
    "id_format": r"^\\d+$"})`` (``BasePlugin.load_config``, the same
    option-validation entrypoint MkDocs itself calls, here invoked directly)
    ONCE, before the first cycle — never per cycle. Each ``_run_cycle`` call
    then calls ``plugin.on_config(config)`` / ``plugin.on_files(files,
    config=config)`` / ``plugin.on_page_markdown(...)`` directly on that one
    instance, with the per-cycle config/files only supplying the MkDocs-level
    objects (docs_dir, Files), never a second plugin object.

    Drives ``on_page_markdown`` for every zettel page (not just on_files) so
    a regression in page-time mutation is covered too, not only on_files-time
    materialization.

    Returns a COPY of each zettel's five relationship lists, keyed by zettel
    id: ``{"backlinks": [...], "unlinked_mentions": [...], "moc_parents": [...],
    "suggested_links": [...], "sequence_children": [...]}``. Copying
    (``list(...)`` per field) is required before cycle 2 runs, since cycle 2
    may replace or mutate the same underlying ``Zettel`` objects in
    ``plugin.zettel_service.store``.
    """


def test_serve_rebuild_does_not_duplicate_backlinks(tmp_path: Path) -> None:
    """Build fixture notes once. Run ``_run_cycle`` twice on one
    ``ZettelkastenPlugin()`` instance. For each of the five relation fields,
    on every zettel id present in both snapshots: assert equal length AND
    equal content (``assert cycle1[zid][field] == cycle2[zid][field]``) —
    content equality catches reordering/duplication that a bare length check
    would miss.
    """
```

### `tests/e2e/test_docs_dir_not_polluted.py`

```python
from pathlib import Path

GENERATED_NAMES = {
    "tags.md",
    "outline.md",
    "validation.md",
    "workflow.md",
    "graph.json",
}
DOCS_DIR = Path(__file__).resolve().parents[2] / "docs"


def test_generated_pages_never_written_to_docs_dir(
    default_site, workflow_site, graph_site
) -> None:
    """Depend on the three fixtures (forces the default, workflow and graph
    site builds to run via the existing session-scoped ``_build_site``
    subprocess fixtures in ``tests/e2e/conftest.py`` — the fixture values
    themselves, URLs of already-shut-down-at-teardown servers, are not read).
    Walk ``DOCS_DIR`` with ``Path.rglob("*")`` and assert no file's ``.name``
    is in ``GENERATED_NAMES``.
    """
```

No new production symbols. No changes to `ZettelkastenConfig`, `PipelineContext`, or any service.

## Data flow

**Idempotency test:** build `ZettelkastenPlugin()` once, call
`plugin.load_config({...})` once. Per cycle: `_build_config` (fresh,
self-contained MkDocsConfig) → `plugin.on_config(config)` (resolves
features, calls `zettel_service.configure`/`tags_service.configure`) →
`get_files(config)` → `plugin.on_files(files, config=config)` (full
`ZettelService.process_files` → `BacklinkProcessor`/`SuggestionService`/
`SequenceService`/`UnlinkedMentionService` →
`RelationshipMaterializer.materialize_all`, rebuilding `plugin._ctx` per
`plugin.py:182-190`) → `plugin.on_page_markdown` per zettel page → snapshot
the five relationship lists. Repeat on the SAME `plugin` instance with a
second fresh config/files pair (same `plugin`, never a new one); diff
snapshots.

**Docs-dir test:** the three e2e fixtures already run `mkdocs build` via
subprocess into an isolated `tmp_path_factory` site dir; this test adds no
build step, only a filesystem assertion against the repo's checked-in
`docs/` tree after those builds complete.

## Reuse inventory

- `tests/plugin/services/test_service_chains.py` — the fixture-note-as-string
  pattern (frontmatter + body written to `tmp_path`) and the convention of
  wiring notes so every relation is exercised. Reused for note design, not
  imported (that file drives services directly against a `PipelineContext`,
  not the full plugin event sequence this PRD needs).
- `tests/plugin/test_plugin.py` — confirms `ZettelkastenPlugin()` is the
  right class and that `on_config`/`on_files`/`on_page_markdown` are its
  three hook methods, but every test there uses `MagicMock()` configs and
  dict-shaped `plugin.config`, not a real `MkDocsConfig`/`Files` cycle — nothing
  there to call directly.
- `tests/e2e/conftest.py` — `default_site`, `workflow_site`, `graph_site`
  fixtures (session-scoped, build once via subprocess). Reused as-is (pass
  them as test parameters) for the docs-dir test; no new fixture needed.
- Nothing found for "build a real self-contained MkDocsConfig for in-process
  plugin testing" outside this design's own exploration; greps tried:
  `rg "load_config" tests/`, `rg "MkDocsConfig(" tests/`,
  `rg "get_files(" tests/` — all empty. The pattern above
  (`load_config(config_file=io.StringIO(yaml_text), ...)`, plugin instance
  built separately from the config) is standard MkDocs test usage, not
  project-specific, so there was nothing in-repo to find.

## Alternatives considered

1. **Drive two full `mkdocs build` subprocesses (like the e2e fixtures) and
   diff their generated `graph.json`/exported artifacts.** Smallest-diff
   version of "prove two cycles agree" using only existing e2e machinery —
   but it can only compare exported JSON, not the in-memory `Zettel.backlinks`
   etc. lists the PRD explicitly names, and two subprocess builds add ~2x the
   e2e suite's build time for one test. Rejected: doesn't test the named
   fields.
2. **Call `zettel_service`/`backlink_processor` etc. directly twice, as
   `test_service_chains.py` does, bypassing `plugin.on_config`/`on_files`.**
   Smaller diff than the chosen design (no `MkDocsConfig`/`Files` construction
   needed) — but it skips `plugin.py:182-190`, which is the exact line the
   PRD's Problem section names as the unverified rebuild-reset behavior.
   Rejected: tests around the code in question, not the code in question.
3. **Chosen: drive the real plugin through two in-process
   `on_config → on_files → on_page_markdown` cycles on one pre-built plugin
   instance, via a self-contained `load_config(config_file=io.StringIO(...))`
   + `get_files` per cycle, no subprocess.** Covers the exact named lines and
   the exact named fields, stays in-process (fast, no `uv run mkdocs build`
   subprocess needed), and matches how `mkdocs serve` actually re-enters the
   plugin. The extra size over option 2 (building a real `MkDocsConfig`, and
   keeping one plugin instance outside MkDocs' own per-config plugin
   instantiation) buys coverage of the one line (`plugin.py:182-190`) the PRD
   is about.

## Risks & edge cases

- **Fixture ID format**: the permissive `id_format` passed directly to
  `plugin.load_config({"id_format": r"^\d+$", ...})` (once, before cycle 1 —
  see `## Interfaces & contracts`) must match the fixture notes' short
  numeric IDs; a mismatch silently drops the note from `ZettelStore` rather
  than raising, so the test would report empty relation lists instead of
  failing clearly. Mitigate by asserting each relation list is nonempty on
  cycle 1 (already required before diffing cycle 1 vs cycle 2) — a dropped
  note shows up immediately as that assertion failing, not as a confusing
  diff mismatch.
- **Config isolation**: `load_config(config_file=None, ...)` falls back to
  opening `mkdocs.yml`/`mkdocs.yaml` from the current working directory
  (confirmed against the installed mkdocs source) — during a normal
  `pytest` run from the repo root that is this repo's own `mkdocs.yml`
  (real theme, real `nav`, real `plugins:` list). The design therefore
  builds the per-cycle config from an in-memory YAML string via
  `load_config(config_file=io.StringIO(yaml_text), config_file_path=...)`
  instead, so the test's config is self-contained and does not depend on cwd
  or on this repo's own `mkdocs.yml` staying compatible with a fixture
  `docs_dir`.
- **One plugin instance across cycles, not one per config**: do not read the
  plugin instance back out of the per-cycle config's own `plugins:` list.
  MkDocs' `Plugins.load_plugin` (`mkdocs/config/config_options.py`) actually
  CACHES a constructed plugin instance (in `plugin_cache`, attached to the
  shared `Plugins` config-option object, which lives for the whole pytest
  process) whenever the plugin defines `on_startup` or `on_shutdown` — and
  `ZettelkastenPlugin.on_startup` is defined (`plugin.py`), so it qualifies.
  That means a naive "pull the plugin from `cfg['plugins']` each cycle"
  approach would not even reliably get a fresh instance, making its
  single-instance behavior an accident of this cache rather than a design
  guarantee — and the cache persisting across the whole test session could
  pollute other tests. The design sidesteps this entirely: it never reads
  `cfg['plugins']` for the plugin object. It builds `ZettelkastenPlugin()`
  itself, once, calls `BasePlugin.load_config()` on it once, and calls
  `on_config`/`on_files`/`on_page_markdown` on that one instance directly
  each cycle; the per-cycle MkDocs config's own `plugins:` entry is inert
  boilerplate (needed only to keep the YAML schema realistic) and is never
  consulted for the instance under test.
- **Suggestion-fixture pair must not be already-linked**: `SuggestionService`
  excludes any pair already present in `linked_pairs` from its shared-tag
  Jaccard suggestion (confirmed in `suggestion_service.py`:
  `_jaccard_suggestions` calls `_already_linked` before scoring), so a
  directly-linked pair (e.g. A/B, linked for the backlink assertion) cannot
  also be the fixture's `suggested_links` pair. The fixture uses a SEPARATE,
  not-directly-linked pair (B/D) sharing the `zettelkasten` tag for the
  suggestion assertion — confirmed end-to-end against the real plugin while
  drafting this design (B and D both get a nonempty `suggested_links`
  pointing at each other).
- **Wiki-link alias syntax**: `WIKI_LINK` is `\[\[(?P<url>[^\]|]+)(?:\|(?P<title>[^\]]+))?\]\]`
  (`mkdocs_zettelkasten/plugin/utils/patterns.py`) — `[[2|Note B]]` resolves
  `url=2`, `title=Note B`. The PRD's "use explicit aliases" requirement is
  satisfied by always supplying the `|title` half, so the test fixture never
  depends on the bare-ID-without-alias resolution path PRD 00035 touches.
- **Next likely changes**: (1) a future relationship feature (e.g. a new
  `## Interfaces & contracts`-style sequence or tag relation) joins the five
  already covered — extend `_run_cycle`'s snapshot dict with the new field
  rather than writing a parallel test; (2) PRD 00035's alias fix changes
  bare-ID wiki-link resolution — this test's explicit-alias fixture is
  deliberately unaffected by that change, so it needs no update when 00035
  lands; (3) a `.build/` output relocation (noted explicitly out of scope
  here) would require updating `GENERATED_NAMES`' implicit assumption that
  all five generated files currently land outside `docs/` only because
  `on_files` registers them via `File` objects pointing at `.build/`, not
  because `docs/` is walked — the non-pollution test's `rglob` would still
  catch a regression regardless of where the correct output moves to.
- This design makes no production change; a failure of either named test
  against unmodified code is a Premise failure (the PRD's own Must-have) and
  must stop the build rather than be worked around in the test.

## Test strategy outline

- `uv run pytest tests/plugin/test_rebuild_idempotency.py -k test_serve_rebuild_does_not_duplicate_backlinks` —
  must pass with zero production diff. On failure against unmodified code,
  stop and report the failing assertion (Premise).
- `uv run pytest tests/e2e/test_docs_dir_not_polluted.py -k test_generated_pages_never_written_to_docs_dir` —
  same Premise gate; needs the `default_site`, `workflow_site`, `graph_site`
  e2e fixtures, so it needs `make test-e2e`'s environment (playwright browsers
  not required for this particular test, only the subprocess build + a
  filesystem walk, but it shares the e2e conftest and session scope).
- `make test` and `make test-e2e` both pass overall (PRD Success Criteria).
- `git diff --stat` restricted to `mkdocs_zettelkasten/` from the PRD's base
  commit stays empty throughout.

## Review log

- non-blocker: the docs-dir non-pollution test's `default_site`/`workflow_site`/`graph_site` fixtures build against this repo's real checked-in `docs/` tree (only `site_dir` is isolated), so a concurrent `mkdocs serve` writing into `docs/` during a test run could theoretically trip the assertion for reasons unrelated to a plugin regression. Accepted as-is for this tiny PRD; not worth an isolated fixture tree.
- question: the per-cycle YAML's `plugins: [zettelkasten]` entry is inert boilerplate (the test never reads the instance back out of `cfg['plugins']`) — now called out explicitly in `_build_config`'s docstring and the "One plugin instance across cycles" risk note so a reader doesn't wonder why it's there.
dispatch 1 (claude): cardinal-sin 0, blocker 3, non-blocker 1, question 1
dispatch 2 (claude-fallback): cardinal-sin 0, blocker 0, non-blocker 2, question 1
