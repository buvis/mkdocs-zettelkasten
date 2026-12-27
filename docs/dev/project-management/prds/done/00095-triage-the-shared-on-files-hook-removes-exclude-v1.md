---
catchup: skip
design: skip
ledger: deferred/202612131200-deferred.json
ledger_key: 3dd501b0b11f
source_prd: 00015-exclude-development-docs-from-site-v1.md
severity: 🟠
---

# Triage: The shared on_files hook removes excluded entries from every vault Files coll...

## Problem

Deferred finding with no PRD owner when this stub was minted: batch `202612131200`, ledger `deferred/202612131200-deferred.json`, type `deferred_decision`, cycle `1`, raised against `00015-exclude-development-docs-from-site-v1.md`.

Issue: The shared on_files hook removes excluded entries from every vault Files collection, so other MkDocs hooks can no longer look them up. The PRD limits the behavior change to the demo. Scope the filter to the demo and add a regression for a separate vault using exclude_docs.

## Solution

Attended triage. A human promotes this finding into a backlog PRD through normal PRD authoring and review, or closes it. Autopilot never drains `docs/dev/project-management/prds/hold/`, and this stub is never auto-promoted.

## Requirements

### Must have
- A triage decision for ledger key `3dd501b0b11f`: a backlog PRD, or closed.

### Nice to have
- None until triage.

## Implementation

### Module: triage
- **Location**: `docs/dev/project-management/prds/hold/`
- **Responsibility**: hold ledger key `3dd501b0b11f` from `00015-exclude-development-docs-from-site-v1.md` until a human triages it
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

Closed 2026-12-27. Commit 8a8c74a already keeps excluded files in the shared collection and hides them from the plugin services only.
