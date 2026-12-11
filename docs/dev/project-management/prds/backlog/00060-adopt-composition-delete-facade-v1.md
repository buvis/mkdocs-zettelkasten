---
catchup: force
default_model: opus
model_tier_rationale: Cross-cutting shape change across services, adapters, the materializer and the test mock, with byte-stable rendered output.
---

# Adopt the composition; delete the facade

## Overview

### Problem Statement

The Zettel composition is a facade, not a seam (finding #3). `ZettelMeta` and `ZettelRelationships` are
real dataclasses (`mkdocs_zettelkasten/plugin/entities/zettel.py:57-97`), but the entity immediately re-flattens them behind
≈125 lines of passthrough: 16 read passthroughs plus 8 property/setter pairs
(`mkdocs_zettelkasten/plugin/entities/zettel.py:135-257`). No call site reads the dataclasses: `zettel.rels` does not exist, and `zettel.meta` is something else, the raw frontmatter dict (`mkdocs_zettelkasten/plugin/entities/zettel.py:158-160`).
Its one caller copies it: `zettel.meta` at `mkdocs_zettelkasten/plugin/services/tags_service.py:96`.
Everything else still reads `zettel.backlinks`, `zettel.title`, etc. through the flat surface.

So the decomposition bought duplication (every field named twice) without buying the
decoupling it promised. Adding a metadata field today means editing the dataclass *and* the
passthrough; the split made this file harder to change, not easier.

### Target Users

Maintainers and agents who add a zettel field, and theme authors who rely on the fields `content.html` reads.

### Success Metrics

- `test_zettel_flat_properties_are_the_template_contract` passes: `Zettel` has exactly the 16 properties listed in the Feature "Keep the template contract, delete the rest".
- `mkdocs_zettelkasten/themes/zettelkasten/content.html` is unchanged, and the site diff in Phase 2 exits 0.
- The deletion ledger records the passthrough lines deleted.

## Functional Decomposition

### Capability: Zettel access surface
Python code reads the dataclasses; templates read a fixed set of flat properties.

#### Feature: Expose the dataclasses as info and rels
- **Description**: `zettel.info` returns the `ZettelMeta`; `zettel.rels` returns the `ZettelRelationships`. `zettel.meta` stays the frontmatter dict, unchanged.
- **Inputs**: A `Zettel` built by the parser.
- **Outputs**: Read-only properties `info` and `rels`; the relationship lists stay mutable through `zettel.rels`.
- **Behavior**: Internal consumers (services, adapters, features, the materializer) read metadata through `zettel.info` (for example `zettel.info.title`) and relationships through `zettel.rels` (for example `zettel.rels.backlinks`). The materializer writes through `zettel.rels`. `zettel.id` stays the identity used by hashing, equality and the stores.

#### Feature: Keep the template contract, delete the rest
- **Description**: Keep exactly the flat properties that `content.html` reads today; delete every other passthrough property and every setter.
- **Inputs**: `content.html`, read with `rg -o "zettel\.\w+|\['zettel'\]\.\w+" mkdocs_zettelkasten/themes/zettelkasten/content.html` on 2026-12-10 (13 distinct names).
- **Outputs**: 13 read-only flat properties: `id`, `is_moc`, `note_type`, `maturity`, `links`, `last_update_date`, `backlinks`, `unlinked_mentions`, `suggested_links`, `moc_parents`, `sequence_breadcrumb`, `sequence_children`, `sequence_tree`. With `meta`, `info` and `rels`, `Zettel` has 16 properties.
- **Behavior**: Delete `title`, `path`, `rel_path`, `body`, `link_snippets`, `source`, `role`, `sequence_parent_id`, `sequence_parent` and all eight setters. The backlog review listed 8 template fields; the template also reads `id` (two places), `is_moc`, `note_type`, `maturity` and `links`, so those stay. Document the 13 names as the template contract in `AGENTS.md` under Invariants.

## Structural Decomposition

### Repository Structure

```text
mkdocs_zettelkasten/plugin/
├── entities/zettel.py                        # Maps to: both features
├── adapters/
│   ├── page_links_to_zettels.py              # consumer
│   ├── page_ref.py                           # consumer
│   ├── page_title.py                         # consumer
│   ├── prev_next_page.py                     # consumer
│   └── transclusion.py                       # consumer
├── features/suggestion_feature.py            # consumer
└── services/
    ├── backlink_processor.py                 # consumer
    ├── graph_exporter.py                     # consumer
    ├── link_resolver.py                      # consumer
    ├── outline_service.py                    # consumer
    ├── preview_exporter.py                   # consumer
    ├── relationship_materializer.py          # writer through rels
    ├── sequence_service.py                   # consumer
    ├── suggestion_service.py                 # consumer
    ├── tags_service.py                       # keeps dict(zettel.meta)
    ├── unlinked_mention_service.py           # consumer
    ├── validation_service.py                 # consumer
    ├── workflow_service.py                   # consumer
    ├── zettel_service.py                     # consumer
    └── zettel_store.py                       # consumer
mkdocs_zettelkasten/themes/zettelkasten/content.html   # read only, must not change
tests/plugin/
├── conftest.py                               # _make_zettel_mock, updated once
├── entities/                                 # property-list test and passthrough tests
├── adapters/
└── services/
AGENTS.md                                     # template contract under Invariants
docs/dev/project-management/audit-results/deletion-ledger.md
```

### Module: Zettel entity
- **Maps to capability**: Zettel access surface
- **Responsibility**: Hold the two dataclasses and expose `info`, `rels`, `meta` and the 13 template properties.
- **Exports**:
  - `Zettel.info`, `Zettel.rels` - the dataclasses
  - `Zettel.meta` - the frontmatter dict, unchanged
- New symbols: `test_zettel_flat_properties_are_the_template_contract`

### Module: Consumers
- **Maps to capability**: Zettel access surface
- **Responsibility**: Read and write zettel data through `info` and `rels`.
- **Exports**:
  - No interface change

## Dependency Graph

### Foundation Layer (Phase 0)
No dependencies - built first.

- **Zettel entity**: adds `info` and `rels` beside the old surface.

### Core Layer (Phase 1)
- **Consumers**: Depends on [Zettel entity]; move to `info` and `rels`.

### Integration Layer (Phase 2)
- **Zettel entity**: Depends on [Consumers]; delete the old passthroughs once no consumer uses them.

## Implementation Phases

### Phase 0: Foundation
**Goal**: The new access path exists and the baseline build is recorded.

**Tasks**:
- [ ] Record the baseline Git ref and build on unmodified code (no deps) - Acceptance: The baseline ref is captured and `uv run mkdocs build --strict --site-dir site/before` exits 0 before any production file changes.
- [ ] Add `info` and `rels` to `Zettel` (no deps) - Acceptance: `uv run pytest tests/plugin/entities/test_zettel_composition.py` passes with new cases asserting that `zettel.info` is the `ZettelMeta`, `zettel.rels` is the `ZettelRelationships`, and `zettel.meta` is still the frontmatter dict.

**Exit Criteria**: Both access paths work side by side.

### Phase 1: Core
**Goal**: Every Python consumer uses `info` and `rels`.

**Tasks**:
- [ ] Move the consumers in the tree to `info` and `rels`. Update `_make_zettel_mock` and tests that read or assign removed properties on real zettels in the same phase (depends on: Phase 0) - Acceptance: `uv run pytest tests/plugin/adapters tests/plugin/services tests/plugin/entities` passes and `uv run pyright mkdocs_zettelkasten/` exits 0.

**Exit Criteria**: No consumer needs a property that Phase 2 deletes.

### Phase 2: Integration
**Goal**: The facade is gone and the output is unchanged.

**Tasks**:
- [ ] Delete the passthroughs that are not in the template contract, delete all setters, and add the property-list test (depends on: Phase 1) - Acceptance: `uv run pytest tests/plugin/entities/test_zettel_composition.py -k test_zettel_flat_properties_are_the_template_contract` passes. It asserts that the set of `property` names on `Zettel` equals the 16 names in the Feature "Keep the template contract, delete the rest" and that each has no setter.
- [ ] Prove the rendered site is unchanged (depends on: Phase 2 delete) - Acceptance: `git diff --quiet <baseline-ref> -- mkdocs_zettelkasten/themes/zettelkasten/content.html` exits 0, `uv run mkdocs build --strict --site-dir site/after` exits 0, and `diff -r -I 'Build Date UTC' -x dev -x search -x sitemap.xml -x sitemap.xml.gz -x validation.html site/before site/after` exits 0. The excluded paths render this repo's own `docs/dev/` tree.
- [ ] Record the contract and the deletion (depends on: Phase 2 delete) - Acceptance: `rg -n "backlinks.*sequence_tree|template contract" AGENTS.md` finds the Invariants entry that lists the 13 names, and the 00060 row of `docs/dev/project-management/audit-results/deletion-ledger.md` has an Actual value equal to the net lines deleted from `mkdocs_zettelkasten/plugin/entities/zettel.py`.

**Exit Criteria**: `make test`, `make test-e2e` and `uv run mkdocs build --strict` pass.

## Test Strategy

### Critical Scenarios
- **Happy path**: A zettel page renders backlinks, mentions, suggestions, MOC parents and sequence blocks → Expected: HTML identical to the baseline.
- **Edge case**: `TagsService` copies `dict(zettel.meta)` → Expected: the same frontmatter dict as before.
- **Error case**: Code that still reads a deleted property such as `zettel.title` → Expected: pyright reports it and the property-list test fails if the property comes back.

## Risks

- **Name clash**: `zettel.meta` already means the frontmatter dict; the dataclass is `zettel.info` to avoid `zettel.meta.meta`.
- **Silent template break**: Jinja renders a missing attribute as empty. The property-list test and the site diff guard the 13 names.
- **Mock drift**: Production code reading `zettel.info.title` from `_make_zettel_mock` gets a `MagicMock` unless the mock sets `info`; the mock update is part of Phase 1.
