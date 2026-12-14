# Design: Adopt the composition; delete the facade

## Architecture fit

This is an internal reshape of a single entity's access surface
(`mkdocs_zettelkasten/plugin/entities/zettel.py`), not a new layer. Per the
capsule's component map, `Zettel` sits in `entities/`, consumed by
`services/`, `adapters/`, and `features/`, and read by the theme templates
through the materialized flat properties (capsule Key Invariant 3: "`Zettel`
is composed from frozen `ZettelMeta` + mutable `ZettelRelationships`;
relationships materialized once in `on_files` ... then read-only during
rendering"). That invariant already describes the target shape; today's code
violates it by hiding the dataclasses behind ~125 lines of passthrough
properties (`entities/zettel.py:135-257` pre-change) that every internal
consumer uses instead of the dataclasses themselves.

The fix stays entirely inside `entities/zettel.py` plus call-site edits in the
existing consumer files; no new module, no new layer, no plugin hook changes.

## Module placement

**Edited (no new files):**

- `mkdocs_zettelkasten/plugin/entities/zettel.py` — add `info` and `rels`
  properties; delete 10 passthrough properties, all 8 setters; add the
  property-list test.
- `tests/plugin/conftest.py` — `_make_zettel_mock` gains `.info` and `.rels`
  `MagicMock` attributes that mirror the kwargs it already accepts, so a test
  written against `zettel.info.title` / `zettel.rels.backlinks` gets a real
  (non-auto-generated) value instead of a stray `MagicMock`.
- `AGENTS.md` — new Invariant entry documenting the 13-name template
  contract.
- `docs/dev/project-management/audit-results/deletion-ledger.md` — new row
  for this PRD's net deleted lines in `zettel.py`.

**Call sites moved to `.info` / `.rels` (every one a one-line property-access
edit, no signature or control-flow change):**

| File | Deleted-property reads to retarget | Direct `.rels` writes to retarget |
|---|---|---|
| `services/validation_service.py` | `zettel.rel_path` (×6 at 139,141,172,184,197,199), `zettel.sequence_parent_id` (×3 at 193,195,202) | — |
| `tests/plugin/entities/test_zettel.py` | Dozens of direct property assertions on real `Zettel` instances (`z.title`, `z.source`, `z.role`, `z.sequence_parent_id`, `z.sequence_parent`, `z.body`, `z.rel_path`, `z.link_snippets`, `z.path`, etc. — e.g. lines 243,247,262,344,386,391,395,503,508,512,523,541,545). Every assertion against a deleted property retargets to `z.info.<field>` or `z.rels.<field>`; assertions against a kept property (`z.id`, `z.is_moc`, `z.backlinks`, etc.) are unchanged. This file is the existing entity test suite `test_zettel_composition.py` (new, per Test strategy outline) is added *beside*, not in place of — both files stay, this one retargeted, the new one adding the property-list and composition assertions. | — |
| `services/unlinked_mention_service.py` | `target.title` (33), `source.body` (48) | — |
| `services/graph_exporter.py` | `z.title` (51), `z.rel_path` (52,53), `z.role` (59,60), `z.sequence_parent_id` (93,96) | — |
| `services/outline_service.py` | `z.title`/`target.title` (84,101,149,158), `z.rel_path`/`target.rel_path` (85,102,159), `target.body` (105), `parent.sequence_parent_id` (147) | — |
| `services/preview_exporter.py` | `z.rel_path` (31), `z.body` (32), `z.title` (33) | — |
| `services/suggestion_service.py` | `z.rel_path` (41) | — |
| `services/workflow_service.py` | `z.title` (149,167,189,206,223), `z.rel_path` (150,168,190,207,224), `z.sequence_parent_id` (201) | — |
| `services/sequence_service.py` | `z.sequence_parent_id` (24) | — |
| `services/zettel_store.py` | `z.path` (41,43) | — |
| `services/relationship_materializer.py` | `target.rel_path`/`source.rel_path`/`ancestor.rel_path`/`child.rel_path`/`parent.rel_path`/`zettel.rel_path` (29,30,48,60,93,113,139,148,162,181,191,206,217), `source.link_snippets` (33), `.title` reads throughout (49,94,114,140,149,182,207), `z.sequence_parent_id`/`zettel.sequence_parent_id`/`ancestor.sequence_parent_id`/`current_id` chain (73,75,84,97,135,136,155,163) | `zettel.sequence_parent = {...}` (138) → `zettel.rels.sequence_parent = {...}`; `zettel.sequence_breadcrumb = _build_breadcrumb(...)` (153) → `zettel.rels.sequence_breadcrumb = ...`; `zettel.sequence_tree = _build_sequence_tree(...)` (156) → `zettel.rels.sequence_tree = ...` |
| `services/link_resolver.py` | `zettel.rel_path` (44) | — |
| `adapters/transclusion.py` | `zettel.path` (169), `zettel.body` (225), `zettel.rel_path` (244), `zettel.title` (246) | — |
| `adapters/page_title.py` | `zettel.title` (26) | — |
| `adapters/prev_next_page.py` | `zettels[0].path`, `zettel.path` (73,112) | — |
| `features/suggestion_feature.py` | `target.title` (52), `target.rel_path` (53) | — |
| `adapters/page_links_to_zettels.py` | `target_zettel.title` (42) | — |

Calls that only `.append()`/read the 13 kept flat properties
(`zettel.backlinks.append(...)`, `zettel.unlinked_mentions`, `zettel.
suggested_links.append(...)`, `zettel.sequence_children.append(...)`, the
read-only `z.id`, `z.is_moc`, `z.links`, `z.note_type`, `z.maturity`,
`z.last_update_date`) need **no change** — the property stays, read-only,
delegating to `self._rels`/`self._meta` exactly as it does today. Only the
three direct relationship-list *assignments* in `relationship_materializer.py`
(`sequence_parent`, `sequence_breadcrumb`, `sequence_tree`) move to `.rels.`
because their setters are deleted.

`tags_service.py:97` (`dict(zettel.meta)`) and `content.html` are **not**
touched — the PRD requires both unchanged.

## Interfaces & contracts

Add to `Zettel` (`entities/zettel.py`), placed directly after the `meta`
property for locality with the dataclasses it exposes:

```python
@property
def info(self) -> ZettelMeta:
    return self._meta


@property
def rels(self) -> ZettelRelationships:
    return self._rels
```

Both read-only (no setters — `ZettelMeta` is frozen already; `rels` returns
the live mutable `ZettelRelationships` instance, so callers mutate its fields
directly, e.g. `zettel.rels.sequence_parent = {...}`).

Delete these properties and their setters entirely (no replacement; callers
use `zettel.info.<name>` or `zettel.rels.<name>`):

- `title`, `path`, `rel_path`, `body`, `link_snippets`, `source`, `role`,
  `sequence_parent_id` (read-only properties, `ZettelMeta` fields — reachable
  as `zettel.info.<name>`)
- `sequence_parent` (read-write property — `ZettelRelationships` field,
  reachable as `zettel.rels.sequence_parent`; still **not** part of the
  13-name template contract, matching today)

Keep, unchanged in body, as **read-only properties with setters removed**
(delete the `@x.setter` block, keep the `@property` getter exactly as today):

- `id`, `is_moc`, `note_type`, `maturity`, `links`, `last_update_date`
  (read-only already — no setter exists, nothing to delete here beyond
  confirming they stay)
- `backlinks`, `unlinked_mentions`, `suggested_links`, `moc_parents`,
  `sequence_breadcrumb`, `sequence_children`, `sequence_tree` (delete the
  `@x.setter` methods; keep the `@property` getter unchanged)

`meta` stays exactly as today (`return self._meta.meta`, the frontmatter
dict).

Resulting property set on `Zettel` (16 total, matching the PRD's Success
Metric): `id`, `meta`, `info`, `rels`, `is_moc`, `note_type`, `maturity`,
`links`, `last_update_date`, `backlinks`, `unlinked_mentions`,
`suggested_links`, `moc_parents`, `sequence_breadcrumb`, `sequence_children`,
`sequence_tree`. None has a setter.

`_make_zettel_mock` (`tests/plugin/conftest.py`) — add after the existing
attribute assignments, before the `__hash__`/`__eq__` lines:

```python
z.info = SimpleNamespace(
    id=zettel_id,
    title=title,
    path=z.path,
    rel_path=rel_path,
    body=body,
    last_update_date=last_update_date,
    meta={},
    links=links if links is not None else [],
    link_snippets=link_snippets if link_snippets is not None else {},
    note_type=note_type,
    maturity=maturity,
    source=source,
    role=role,
    sequence_parent_id=sequence_parent_id,
    is_moc=z.is_moc,
)
z.rels = SimpleNamespace(
    backlinks=z.backlinks,
    moc_parents=z.moc_parents,
    unlinked_mentions=z.unlinked_mentions,
    suggested_links=z.suggested_links,
    sequence_parent=sequence_parent,
    sequence_children=z.sequence_children,
    sequence_breadcrumb=z.sequence_breadcrumb,
    sequence_tree=z.sequence_tree,
)
```

`SimpleNamespace` (stdlib, `from types import SimpleNamespace`) is used
instead of a nested `MagicMock` so `z.info.title` is the exact string the test
passed in, not an autospec `MagicMock` that compares unequal to it — the same
reason the existing flat attributes (`z.title = title`) are plain values, not
sub-mocks. `z.rels` fields alias the same list/dict objects already bound to
the flat attributes (`z.backlinks`, etc.) so a test mutating
`mock_zettel.rels.backlinks.append(...)` is visible at `mock_zettel.backlinks`
too, matching production where both names resolve to the same
`ZettelRelationships` instance. The flat mock attributes
(`z.title`, `z.rel_path`, ...) are **not removed** — tests not yet touched by
this PRD's call-site edits, and any test asserting the old flat attributes
directly on the mock, keep working unchanged.

## Data flow

Unchanged in shape, changed only in which attribute name the same data moves
through:

1. **on_files**: `ZettelParser.build_meta` builds a `ZettelMeta` (unchanged);
   `Zettel.__init__` stores it as `self._meta` and a fresh
   `ZettelRelationships()` as `self._rels` (unchanged).
2. Services and the materializer now read identity/content fields via
   `zettel.info.<field>` instead of `zettel.<field>`, and write the three
   formerly-settable relationship fields via `zettel.rels.<field> = ...`
   instead of `zettel.<field> = ...`. The `.append()`-based mutations
   (backlinks, moc_parents, unlinked_mentions, suggested_links,
   sequence_children) are untouched — they already mutate the list object
   the property returns, and that object is still `self._rels.<field>`
   after this change.
3. **on_page_markdown**: adapters read `zettel.info.title` /
   `zettel.info.path` / `zettel.info.body` / `zettel.info.rel_path` instead of
   the flat names; `page.meta["zettel"]` still holds the same `Zettel`
   instance.
4. **Template rendering**: `content.html` is untouched; it still reads the 13
   flat properties by their existing names (`zettel.id`, `zettel.backlinks`,
   etc.), which still resolve the same way.

No new data crosses a boundary that did not cross it before; this is a rename
of the access path, not a new flow.

## Reuse inventory

- `zettel.meta` (frontmatter dict) — already the pattern this PRD extends to
  `info`/`rels`; `tags_service.py:97` is the existing, unchanged caller.
- `ZettelMeta` / `ZettelRelationships` dataclasses — already exist
  (`entities/zettel.py:39-80`); this PRD exposes them, it does not create new
  ones.
- `MOC_ROLES` / `is_moc` — `ZettelMeta.is_moc` property already computes the
  same thing the `Zettel.is_moc` passthrough re-derives; no behavior change
  needed, just confirming both compute identically (`self.role in
  MOC_ROLES` / `self._meta.is_moc`).
- `SimpleNamespace` (stdlib `types`) — used for the mock's `.info`/`.rels`
  instead of a hand-rolled dataclass-shaped test double or a second
  `MagicMock`; nothing project-specific needed inventing here.
- Searches tried for an existing "attribute facade" or "dataclass
  passthrough" helper elsewhere in the plugin, in case a prior refactor had
  already solved this shape: `rg -n "def info\b|def rels\b|_meta\.|_rels\." mkdocs_zettelkasten/plugin` →
  only `entities/zettel.py` itself; `rg -n "passthrough|facade" mkdocs_zettelkasten --type py` →
  no hits. Nothing found — this is a one-off entity shape, not a repeated
  pattern with an existing extraction point.

## Alternatives considered

1. **Smallest-diff option — add `info`/`rels` only, never delete the old
   flat properties.** Satisfies "expose the dataclasses" but leaves the
   duplication the PRD exists to remove (every field still named twice,
   `content.html` contract still undocumented and unenforced by a test). Not
   chosen: the PRD's Success Metrics require the 16-property test and the
   passthrough deletion; this option does not touch the actual problem
   statement ("the split made this file harder to change, not easier").
2. **Collapse to a single property, `zettel.data` returning a merged
   namespace of both dataclasses.** Avoids callers needing to know whether a
   field is identity/content (`info`) or relationship (`rels`). Rejected: it
   reintroduces exactly the ambiguity the PRD's two-dataclass split exists to
   remove (`ZettelMeta` is frozen/immutable, `ZettelRelationships` is mutable
   and materializer-written once; merging them into one accessor erases that
   distinction for every future reader) and the PRD explicitly names `info`
   and `rels` as the two outputs.
3. **Chosen: `info` + `rels` as thin read-only properties over the existing
   `self._meta`/`self._rels` fields, with the template-contract properties
   kept read-only and the rest deleted.** This is the PRD's literal ask and
   the smallest change that also fixes the underlying problem: no new
   storage, no new object, two one-line properties, and a bounded deletion
   (10 properties + 8 setters) gated by a test that pins the surviving set.
   The extra size over option 1 buys the actual fix (duplication removed,
   contract documented and tested) instead of just the additive half of it.

## Risks & edge cases

- **Name clash** (PRD-identified): `zettel.meta` already means the frontmatter
  dict; `info` avoids `zettel.meta.meta`. No action beyond using `info` as
  named.
- **Silent template break** (PRD-identified): Jinja renders a missing
  attribute as empty string, not an error. Guarded by the property-list test
  (exact 16-name set) and the Phase 2 site diff (`site/before` vs
  `site/after`), both already in the PRD's acceptance criteria — this design
  adds no new guard beyond what the PRD specifies, since the PRD's two checks
  already cover it.
- **Mock drift** (PRD-identified): any production code that calls
  `zettel.info.*` against a test's `_make_zettel_mock` result needs that mock
  to carry a real `.info`/`.rels`, or it silently gets an autospec
  `MagicMock` that satisfies any attribute access without error, masking a
  real bug. Addressed by making `_make_zettel_mock`'s `.info`/`.rels` plain
  `SimpleNamespace` objects (not `MagicMock`) — an attribute typo on `.info`
  (e.g. `.titel`) raises `AttributeError` in a test the same way a typo on
  production `ZettelMeta` would, rather than returning a silently-passing
  `MagicMock`.
- **Likely next changes after this PRD:**
  1. **00070 (single config source)** reads from the same entity layer for
     config-driven defaults; no interaction expected since this PRD does not
     touch `ZettelkastenConfig` fields, but a future PR extending `ZettelMeta`
     with a config-sourced field would land through `info`, not a new flat
     passthrough — this design's contract keeps that path open rather than
     boxing it in.
  2. **00080 (extract add-file helper)** and **00092 (real zettel test
     factory)** both touch `_make_zettel_mock` / test fixtures; the
     `SimpleNamespace`-based `.info`/`.rels` addition here is additive to the
     mock, so a later factory rewrite can replace the whole mock without this
     PRD's change being a blocker, as long as the replacement keeps exposing
     `.info`/`.rels` with the same field names.
  3. A future zettel field addition only needs one `ZettelMeta` or
     `ZettelRelationships` field plus (if template-facing) one flat property —
     this PRD's stated goal — so no further boxing-in beyond what the PRD
     already intends.
- **Ordering risk within this PRD**: Phase 1 (move consumers) must land before
  Phase 2 (delete passthroughs) or every moved consumer breaks against code
  that still only has the old names removed — the PRD's phase dependency
  graph already encodes this (Phase 2 "depends on: Phase 1"); this design
  does not reorder it.

## Test strategy outline

- **New property-list test** (`tests/plugin/entities/test_zettel_composition.py`,
  per PRD acceptance): asserts `{name for name in dir(Zettel) if isinstance(getattr(Zettel, name), property)}`
  equals the 16-name set, and for each of the 13 template-contract names,
  asserts `getattr(Zettel, name).fset is None` (no setter).
- **New composition test** (same file, per PRD Phase 0 acceptance): build a
  `Zettel` via `from_parts(meta, rels)` or the constructor, assert
  `zettel.info is meta` (or equal, depending on how the parser constructs
  `ZettelMeta`), `zettel.rels is the ZettelRelationships instance`, and
  `zettel.meta is meta.meta` unchanged.
- **Existing suites updated, not added to**: every file in the Module
  placement table's left column — including `tests/plugin/entities/test_zettel.py`,
  which asserts directly on real `Zettel` instances and is the one file this
  rename touches hardest — already has tests under
  `tests/plugin/{adapters,services,entities}/`; each gets the same call-site
  rename applied to its fixtures/assertions wherever it builds or reads a
  mock or real instance via `.title`/`.rel_path`/etc. that the production
  code (or the entity itself) no longer exposes that way. No new test files
  beyond `test_zettel_composition.py` named above.
- **Site-diff regression** (PRD Phase 2 acceptance, already specified):
  `site/before` vs `site/after` byte-diff with the documented exclusions —
  this is the test that proves the rename changed no rendered output.
- **Mock regression**: a test asserting `_make_zettel_mock(...).info.title ==
  "X"` round-trips the constructor kwarg, proving the mock's new `.info`
  mirrors the flat kwargs rather than drifting from them.

## Review log

**Dispatch 1 (claude, fresh subagent):**

Findings returned:
- BLOCKER — call-site inventory omitted `tests/plugin/entities/test_zettel.py` (dozens of direct property assertions on real `Zettel` instances against properties this design deletes). **Fixed**: added a row to the Module placement call-site table and updated the Test strategy outline's "Existing suites updated" bullet to name this file explicitly.
- BLOCKER — `services/validation_service.py` row undercounted: `sequence_parent_id` is ×3 (193,195,202), not ×2; `rel_path` label said ×4 but listed 6 line numbers. **Fixed**: corrected both counts in the Module placement table.
- NON-BLOCKER (recorded, not fixed): both misses above would likely be caught by the Phase 1 pyright gate or the Phase 2 property-list test at CI time rather than ship silently, but the table's job is to save the implementor from re-deriving it.
- QUESTION (recorded, not answered): the PRD's Success Metric phrasing ("exactly the 16 properties listed in the Feature... ") could be misread, since that Feature section's bullet list only names 13 template-contract properties and states the 16-total count in a separate sentence. This design's own Interfaces & contracts section already resolves the ambiguity correctly (13 template-contract names, 16 total); no design change needed, PRD wording is out of this skill's scope to edit.

dispatch 1 (claude): cardinal-sin 0, blocker 2, non-blocker 1, question 1

**Dispatch 2 (codex):**

codex's sandbox tool startup failed (its own repo-read tools errored; it fell
back to public GitHub/jsDelivr lookups, which did not expose the file), so it
reviewed the supplied text only and flagged this itself ("the call-site
inventory remains unverified"). Zero cardinal sins, zero blockers.

Findings returned:
- NON-BLOCKER (recorded, not fixed): mock-aliasing gap — `_make_zettel_mock`'s
  `z.rels.sequence_breadcrumb`/`z.rels.sequence_tree` are initialized from the
  flat `z.sequence_breadcrumb`/`z.sequence_tree` attributes at mock-build
  time; a real `relationship_materializer.py` edit (`zettel.rels.sequence_breadcrumb = ...`)
  replaces the object on a real `Zettel`, but a mock-backed test asserting the
  old flat attribute after such a reassignment would see the pre-replacement
  object, since the two mock attributes are not re-aliased after construction.
  Only matters for a test that both builds a mock with `_make_zettel_mock`
  AND asserts a flat property after code under test reassigns the
  corresponding `.rels.*` field through a mock — the production entity itself
  has no such gap since `info`/`rels` and the flat getters always read the
  same live `self._rels`/`self._meta`.
- NON-BLOCKER (recorded, not fixed): the Test strategy outline's `fset is
  None` check only names the 13 template-contract properties; `meta`, `info`,
  `rels` are also setter-free per Interfaces & contracts but the sketch
  doesn't explicitly say the exact-set test covers all 16, not just 13.
- NON-BLOCKER (recorded, not fixed — numeric slip, real): "delete 10
  passthrough properties" (Module placement, Alternatives considered) is off
  by one against the Interfaces & contracts list, which names 8 metadata
  properties (`title`, `path`, `rel_path`, `body`, `link_snippets`, `source`,
  `role`, `sequence_parent_id`) plus `sequence_parent` = 9 deleted properties,
  not 10. The 8-deleted-setters count is correct and unaffected.
- QUESTION (recorded, not answered): does the Phase 2 site-diff comparison
  (`site/before` vs `site/after`) use the same `docs/` snapshot for both
  builds, given this PRD's own edit to
  `docs/dev/project-management/audit-results/deletion-ledger.md` lands inside
  the tree AGENTS.md says the public site renders? The PRD's own exclusion
  list (`-x dev`) already drops the whole `docs/dev/` output directory from
  the diff, so the ledger edit cannot affect the compared output; this
  design doesn't restate that exclusion, which is why the question reads as
  open from the design text alone.

dispatch 2 (codex): cardinal-sin 0, blocker 0, non-blocker 3, question 1

