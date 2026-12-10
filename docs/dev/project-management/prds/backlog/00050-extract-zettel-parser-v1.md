---
catchup: force
default_model: opus
model_tier_rationale: Pure move with an equivalence obligation (byte-stable site output) across a security boundary (snippet HTML escaping).
---

# Extract the Zettel parser from the entity

## Overview

### Problem Statement

`entities/zettel.py` is 540 LOC (the only Python file over 400) and the #1 churn file
since v0.6.1 (25 non-dependency commits, finding #2). It is four things at once:

- a data entity (the composed `ZettelMeta` + `ZettelRelationships`),
- the frontmatter/YAML parser (`_build_meta` 70 LOC, `_parse_yaml`),
- the link + snippet extractor (`_extract_links`, `_make_snippet`, `mkdocs_zettelkasten/plugin/entities/zettel.py:411-421`),
- git-date resolution (`_determine_last_update_date`).

Everything spans roughly `mkdocs_zettelkasten/plugin/entities/zettel.py:263-540`. Because parsing lives inside the entity,
*every* frontmatter/format feature must open this file, which is why change concentrates
here. `services/zettel_parser.py` is currently just a try/except shell around the entity
constructor (`mkdocs_zettelkasten/plugin/services/zettel_parser.py:36-40`), the natural home for the parsing logic, currently
empty.

This is the root cause behind findings #2-#4: a seam that was started (the dataclasses
exist) but never finished.

### Target Users

Maintainers and agents who add a frontmatter or format feature, and every docs-site reader, whose rendered pages must not change.

### Success Metrics

- `wc -l < mkdocs_zettelkasten/plugin/entities/zettel.py` prints at most 350.
- `rg -n "import yaml|safe_load|parse_frontmatter|GitUtil" mkdocs_zettelkasten/plugin/entities/zettel.py` returns nothing.
- The site diff in Phase 2 exits 0: no rendered-HTML change.
- The snippet-escaping tests pass, including the new `<script>` case.

## Functional Decomposition

### Capability: Zettel parsing
Turn a Markdown file into a populated zettel in the parser service; the entity holds data.

#### Feature: Move parsing into the parser service
- **Description**: The parser service builds the `ZettelMeta` and hands it to the entity; the entity no longer parses itself in `__init__`.
- **Inputs**: A documentation file's absolute path and source path, and a `ZettelkastenConfig`.
- **Outputs**: A `Zettel` holding a fully populated `ZettelMeta` and an empty `ZettelRelationships`, or `ZettelFormatError` for a file that is not a valid zettel (unchanged).
- **Behavior**: Move every staticmethod of the entity's parsing section into `mkdocs_zettelkasten/plugin/services/zettel_parser.py`: `_build_meta`, `_parse_yaml`, `_find_alt_title`, `_extract_links`, `_split_paragraphs`, `_make_snippet`, `_parse_core_metadata`, `_parse_optional_metadata`, `_generate_filename_title`, `_determine_last_update_date`, `_get_initial_candidate_date`, `_get_revision_date`, `_get_mtime`. The entity keeps data plus trivial derived properties (for example `is_moc`). Reuse `Zettel.from_parts` (`mkdocs_zettelkasten/plugin/entities/zettel.py:115-124`) as the hand-over seam. The design step decides whether `Zettel(abs_src_path, src_path, zettel_config=...)` stays as a thin delegate or every caller moves to the parser; either way all current callers keep working. No behavior change: same ids, titles, links, snippets, dates and log records.

#### Feature: Preserve snippet HTML escaping
- **Description**: Link snippets stay HTML-escaped before `<mark>` insertion; this is a security boundary for the `|safe` sinks in the theme.
- **Inputs**: Body text that contains HTML, including a `<script>` element, around a link.
- **Outputs**: A snippet in which every character of the body text is escaped and only the `<mark>` wrapper is raw HTML.
- **Behavior**: Keep `html.escape` on the prefix, the link text and the suffix before the `<mark>` insertion exactly as in `mkdocs_zettelkasten/plugin/entities/zettel.py:418-421`.

## Structural Decomposition

### Repository Structure

```text
mkdocs_zettelkasten/plugin/
├── entities/zettel.py                 # Maps to: Zettel parsing (data only after the move)
└── services/zettel_parser.py          # Maps to: Move parsing into the parser service; Preserve snippet HTML escaping
tests/
├── conftest.py                        # GitUtil patch target
└── plugin/
    ├── entities/test_zettel.py
    ├── entities/test_zettel_last_updated_date.py
    ├── entities/test_zettel_composition.py
    └── services/
        ├── test_parallel_safety.py
        ├── test_service_chains.py
        ├── test_zettel_parser.py
        └── test_zettel_service.py
docs/dev/project-management/audit-results/deletion-ledger.md
```

### Module: Zettel entity
- **Maps to capability**: Zettel parsing
- **Responsibility**: Hold `ZettelMeta` and `ZettelRelationships`; expose today's properties.
- **Exports**:
  - `Zettel`, `ZettelMeta`, `ZettelRelationships`, `ZettelFormatError` - unchanged names and import path

### Module: Zettel parser
- **Maps to capability**: Zettel parsing
- **Responsibility**: Read, validate and parse a Markdown file into a `Zettel`.
- **Exports**:
  - `ZettelParser.parse_files()` - unchanged signature and result
- New symbols: `test_snippet_escapes_script_tag`

## Dependency Graph

### Foundation Layer (Phase 0)
No dependencies - built first.

- **Zettel parser**: receives the moved staticmethods; depends on nothing new.

### Core Layer (Phase 1)
- **Zettel entity**: Depends on [Zettel parser]; drops the parsing section once the parser owns it.

### Integration Layer (Phase 2)
- **Tests and ledger**: Depend on [Zettel entity, Zettel parser].

## Implementation Phases

### Phase 0: Foundation
**Goal**: A baseline site build and the escaping guard exist before any code moves.

**Tasks**:
- [ ] Record the baseline build on unmodified code (no deps) - Acceptance: `uv run mkdocs build --strict --site-dir site/before` exits 0 before any production file changes.
- [ ] Add the `<script>` escaping test (no deps) - Acceptance: `uv run pytest tests/plugin/services/test_zettel_parser.py -k test_snippet_escapes_script_tag` passes. The test parses a note whose body holds `<script>alert(1)</script>` next to a link and asserts that the snippet contains `&lt;script&gt;` and no raw `<script>`.

**Exit Criteria**: `site/before` exists and the escaping test passes on the current code.

### Phase 1: Core
**Goal**: The parser service owns parsing; the entity holds data.

**Tasks**:
- [ ] Move the parsing staticmethods into `mkdocs_zettelkasten/plugin/services/zettel_parser.py` (depends on: Phase 0) - Acceptance: `uv run pytest tests/plugin/services/test_zettel_parser.py tests/plugin/entities` passes, `wc -l < mkdocs_zettelkasten/plugin/entities/zettel.py` prints at most 350, and `rg -n "import yaml|safe_load|parse_frontmatter|GitUtil" mkdocs_zettelkasten/plugin/entities/zettel.py` returns nothing.
- [ ] Retarget the test patches of `GitUtil` (depends on: Phase 1 move). Premise: `rg -c "plugin\.entities\.zettel\.GitUtil" tests` counts 16 patch targets in 7 files, measured 2026-12-10: `tests/conftest.py`, `tests/plugin/entities/test_zettel.py`, `tests/plugin/entities/test_zettel_last_updated_date.py`, `tests/plugin/services/test_parallel_safety.py`, `tests/plugin/services/test_service_chains.py`, `tests/plugin/services/test_zettel_parser.py`, `tests/plugin/services/test_zettel_service.py`. If the count differs, retarget what exists and report the difference. Point each patch at the module that imports `GitUtil` after the move. Change no assertion. - Acceptance: `rg -n "plugin\.entities\.zettel\.GitUtil" tests` returns nothing, and `uv run pytest tests/plugin/entities tests/plugin/services/test_parallel_safety.py tests/plugin/services/test_service_chains.py tests/plugin/services/test_zettel_parser.py tests/plugin/services/test_zettel_service.py` passes.

**Exit Criteria**: The entity holds no parsing code and the named tests pass.

### Phase 2: Integration
**Goal**: Prove the move changed nothing a reader sees, and record it.

**Tasks**:
- [ ] Compare the site with the baseline (depends on: Phase 1) - Acceptance: `uv run mkdocs build --strict --site-dir site/after` exits 0, and `diff -r -I 'Build Date UTC' -x dev -x search -x sitemap.xml -x sitemap.xml.gz -x validation.html site/before site/after` exits 0. The excluded paths render this repo's own `docs/dev/` tree, which the autopilot run itself changes.
- [ ] Record the move in the deletion ledger (depends on: Phase 1) - Acceptance: the 00050 row of `docs/dev/project-management/audit-results/deletion-ledger.md` has an Actual value equal to the line count moved out of the entity (`git diff --numstat` on `mkdocs_zettelkasten/plugin/entities/zettel.py`).

**Exit Criteria**: `make test` and `uv run mkdocs build --strict` pass, and the site diff exits 0.

## Test Strategy

### Critical Scenarios
- **Happy path**: A valid zettel parses → Expected: the same `ZettelMeta` field values as before the move.
- **Edge case**: Body text with `<script>`, `&` and `>` around a link → Expected: escaped text and one raw `<mark>` wrapper.
- **Error case**: A file with no frontmatter, an unclosed header or a non-integer id → Expected: `ZettelFormatError`, and `ZettelParser.parse_files` lists the file as invalid (unchanged).

## Risks

- **Patch targets**: Tests patch `GitUtil` through the entity module; a missed one fails loudly with `AttributeError`, so the retarget task lists them.
- **Hidden output change**: A moved helper could change a title, date or snippet. The site diff against the Phase 0 baseline catches it.
- **Circular import**: The parser imports the entity. If the constructor stays as a delegate, the entity must not import the parser at module level.
