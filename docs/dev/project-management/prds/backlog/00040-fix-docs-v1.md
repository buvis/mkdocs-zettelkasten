---
default_model: sonnet
model_tier_rationale: Docs-only. The changes follow the checked-in config, release script and docs workflow.
---

# Fix README drift: setup, feature defaults and release

## Problem

Fix the setup and release guides before the next release (findings #11, #12):
- The README links to a removed manual-test directory.
- The quick-start sample enables a plugin absent from the locked environment. The README release procedure names a requirements file removed from the docs workflow.
- The README/docs do not state which features are **on by default** vs **opt-in**. From
  `config.py`: on by default = cards, backlinks, unlinked mentions, tags, outline,
  sequences, MOC, validation. Opt-in = graph, preview, suggestions, workflow, editor,
  math. A user installing for the first time should know this.

## Solution

Drop the dead reference, add a feature table, and correct the quick start and release guide. The feature table goes into `README.md`. Its defaults come from `mkdocs_zettelkasten/plugin/config.py`, `mkdocs_zettelkasten/themes/zettelkasten/mkdocs_theme.yml`, or the always-enabled features. The release cut stays in attended PRD 00094.

## Requirements

### Must have
- `README.md` names no manual-test path that does not exist. Line 36 replaces "walk through the checklists in `.local/testscripts/`:" with "check the pages by hand:".
- `README.md` has this section, verbatim, directly after the Install section:

```markdown
## Features: default vs opt-in

| Feature | Default | Switch |
|---------|---------|--------|
| Zettel cards, tags page, maps of content (MOC) | always on | none |
| Backlinks, unlinked mentions, sequences, outline page | always on | none |
| Validation page | on | plugin option `validation_enabled` |
| Knowledge graph | off | plugin option `graph_enabled` |
| Hover previews | off | plugin option `preview_enabled` |
| Link suggestions | off | plugin option `suggestions_enabled` |
| Workflow dashboard | off | plugin option `workflow_enabled` |
| In-browser editor | off | plugin option `editor_enabled` |
| Math rendering | off | theme option `math_support` |
```

- The table matches the code defaults on the day the task runs.
- The quick-start sample uses `search` and `zettelkasten`. The README states that the release command tags and pushes, and the docs workflow builds from the source checkout.
- Changes are limited to `README.md` and `docs/20211122195311.md`.

### Nice to have
- None.

## Implementation

### Module: Setup and release docs
- **Location**: `README.md`, `docs/20211122195311.md`
- **Responsibility**: Tell a first-time user how to test by hand and which features need a switch.
- **Exports**: none (documentation)

### Dependencies
- Setup and release docs: No dependencies (foundation)

## Tasks

### Phase 0: Foundation
- [ ] Drop the dead manual-test path from line 36 (no deps). Premise: `rg -n "testscripts" README.md` returns line 36; if it returns nothing, skip and report. - Acceptance: `rg -n "testscripts|dev/local/tests" README.md` returns nothing, and `rg -n "check the pages by hand" README.md` returns one line.

### Phase 1: Core
- [ ] Insert the default vs opt-in section from Requirements after the Install section (depends on: Phase 0). Premise: `mkdocs_zettelkasten/plugin/config.py` still sets `validation_enabled` to `True` and the other five plugin options in the table to `False`, and the theme still sets `math_support` to false; if a value changed, write that row from the current value and report the change. - Acceptance: `rg -n "^## Features: default vs opt-in$" README.md` returns one line, and `rg -c "validation_enabled|graph_enabled|preview_enabled|suggestions_enabled|workflow_enabled|editor_enabled|math_support" README.md` returns 7.

- [ ] Correct quick-start and release instructions (no deps). Premise: confirm the YAML still lists `tags` and the release paragraph still cites the removed workflow requirements file; skip and report any premise that changed. - Acceptance: load the sample MkDocs configuration in the locked environment and validate it with no errors; check that the README no longer names the removed requirements file and that its release description agrees with the script and docs workflow.

## Success Criteria

- Both task checks pass.
- `git diff --stat` from the PRD's base commit, limited to files outside `docs/dev/`, lists only `README.md` and `docs/20211122195311.md`.
