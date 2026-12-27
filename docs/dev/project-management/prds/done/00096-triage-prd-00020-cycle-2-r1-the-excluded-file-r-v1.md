---
catchup: skip
design: skip
ledger: deferred/202612131200-deferred.json
ledger_key: 3a90515ac37a
source_prd: 00020-fail-loud-relationship-resolution-v1.md
severity: high
---

# Triage: PRD 00020 cycle-2 R1: the excluded-file restore guard (plugin.py:203-210, com...

## Problem

Deferred finding with no PRD owner when this stub was minted: batch `202612131200`, ledger `deferred/202612131200-deferred.json`, type `cap-overflow`, cycle `2`, consensus `2/4`, raised against `00020-fail-loud-relationship-resolution-v1.md`.

Issue: PRD 00020 cycle-2 R1: the excluded-file restore guard (plugin.py:203-210, commit a70ea53) is correct but has no regression test. Add a test beside test_on_files_hides_excluded_files_from_services_only that builds Files with an excluded tags.md, has tags_service.process_files append a generated tags.md, and asserts files.src_uris["tags.md"] is the generated file.

## Solution

Attended triage. A human promotes this finding into a backlog PRD through normal PRD authoring and review, or closes it. Autopilot never drains `docs/dev/project-management/prds/hold/`, and this stub is never auto-promoted.

## Requirements

### Must have
- A triage decision for ledger key `3a90515ac37a`: a backlog PRD, or closed.

### Nice to have
- None until triage.

## Implementation

### Module: triage
- **Location**: `docs/dev/project-management/prds/hold/`
- **Responsibility**: hold ledger key `3a90515ac37a` from `00020-fail-loud-relationship-resolution-v1.md` until a human triages it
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

Closed 2026-12-27 by commit 480da7b: `test_on_files_generated_page_wins_over_excluded_source`
fails when the guard is removed.
