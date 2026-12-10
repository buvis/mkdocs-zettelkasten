---
default_model: sonnet
model_tier_rationale: README-only; the replacement line and the whole table are given verbatim, and each task has an rg check.
---

# Fix README drift: manual-test path and default vs opt-in features

## Problem

Two small doc-drift items should be fixed before the next release (findings #11, #12):
- `README.md:36` sends the maintainer to `.local/testscripts/` for manual acceptance
  checklists. That path does not exist; the real location is `dev/local/tests/` (gitignored).
- The README/docs do not state which features are **on by default** vs **opt-in**. From
  `config.py`: on by default = cards, backlinks, unlinked mentions, tags, outline,
  sequences, MOC, validation. Opt-in = graph, preview, suggestions, workflow, editor,
  math. A user installing for the first time should know this.

## Solution

Drop the dead reference and add one table. Checked on 2026-12-10: neither `.local/testscripts/` nor `dev/local/tests/` exists in the checkout, and the old checklists were moved to the local trash on 2026-08-26. So line 36 loses the path instead of pointing at another missing one. The table goes into `README.md` (not the docs site), and each row names where its default comes from: a plugin option in `mkdocs_zettelkasten/plugin/config.py`, a theme option in `mkdocs_zettelkasten/themes/zettelkasten/mkdocs_theme.yml`, or no switch at all (the feature's `is_enabled` returns `True`). The release cut that used to share this PRD is now the attended PRD 00094.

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
- No other file changes.

### Nice to have
- None.

## Implementation

### Module: README
- **Location**: `README.md`
- **Responsibility**: Tell a first-time user how to test by hand and which features need a switch.
- **Exports**: none (documentation)

### Dependencies
- README: No dependencies (foundation)

## Tasks

### Phase 0: Foundation
- [ ] Drop the dead manual-test path from line 36 (no deps). Premise: `rg -n "testscripts" README.md` returns line 36; if it returns nothing, skip and report. - Acceptance: `rg -n "testscripts|dev/local/tests" README.md` returns nothing, and `rg -n "check the pages by hand" README.md` returns one line.

### Phase 1: Core
- [ ] Insert the default vs opt-in section from Requirements after the Install section (depends on: Phase 0). Premise: `mkdocs_zettelkasten/plugin/config.py` still sets `validation_enabled` to `True` and the other five plugin options in the table to `False`, and the theme still sets `math_support` to false; if a value changed, write that row from the current value and report the change. - Acceptance: `rg -n "^## Features: default vs opt-in$" README.md` returns one line, and `rg -c "validation_enabled|graph_enabled|preview_enabled|suggestions_enabled|workflow_enabled|editor_enabled|math_support" README.md` returns 7.

## Success Criteria

- Both task checks pass.
- `git diff --stat` from the PRD's base commit, limited to files outside `docs/dev/`, lists only `README.md`.
