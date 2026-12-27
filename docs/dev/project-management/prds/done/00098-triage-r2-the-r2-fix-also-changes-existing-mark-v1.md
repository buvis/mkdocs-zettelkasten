---
catchup: skip
design: skip
ledger: deferred/202612131200-deferred.json
ledger_key: 85382b0e6b36
source_prd: 00035-vault-compatibility-fixes-v1.md
severity: high
---

# Triage: R2: The R2 fix also changes existing Markdown link behavior. `has_explicit_la...

## Problem

Deferred finding with no PRD owner when this stub was minted: batch `202612131200`, ledger `deferred/202612131200-deferred.json`, type `cap-overflow`, cycle `2`, consensus `1/4`, op_id `3d610faa046d-dd0`, raised against `00035-vault-compatibility-fixes-v1.md`.

Issue: R2: The R2 fix also changes existing Markdown link behavior. `has_explicit_label` now stops title substitution for every Markdown link with a non-empty label, so `[note.md](note.md)` and `[note](note.md)` keep their label instead of being rewritten to the zettel title. The PRD scopes label preservation to wiki aliases and says to keep the current resolution rules. The rework deleted `test_md_link_substitutes_zettel_title` and replaced it with `test_md_link_label_equal_to_target_preserved`, which asserts the opposite. Restrict the fix to WIKI_LINK matches and restore the old test, or record the Markdown change deliberately in the PRD and the CHANGELOG. (mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:50)

## Solution

Attended triage. A human promotes this finding into a backlog PRD through normal PRD authoring and review, or closes it. Autopilot never drains `docs/dev/project-management/prds/hold/`, and this stub is never auto-promoted.

## Requirements

### Must have
- A triage decision for ledger key `85382b0e6b36`: a backlog PRD, or closed.

### Nice to have
- None until triage.

## Implementation

### Module: triage
- **Location**: `docs/dev/project-management/prds/hold/`
- **Responsibility**: hold ledger key `85382b0e6b36` from `00035-vault-compatibility-fixes-v1.md` until a human triages it
- **Exports**: none

### Dependencies
- triage: No dependencies (foundation)

## Tasks

### Phase 0: Foundation
- [ ] triage: promote to backlog or close - Acceptance: this file is no longer under docs/dev/project-management/prds/hold/

### Phase 1: Core
No implementation tasks until attended triage.

## Success Criteria

- This file is no longer under `docs/dev/project-management/prds/hold/`.

## Triage result

Closed 2026-12-27 by commit 13fd317: the label rule covers wiki aliases only, and the old test is back.
