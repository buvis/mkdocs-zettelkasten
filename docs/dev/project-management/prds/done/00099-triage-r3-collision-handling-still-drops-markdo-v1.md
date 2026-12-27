---
catchup: skip
design: skip
ledger: deferred/202612131200-deferred.json
ledger_key: e82869942a07
source_prd: 00035-vault-compatibility-fixes-v1.md
severity: high
---

# Triage: R3: Collision handling still drops Markdown supplied by an earlier plugin whe...

## Problem

Deferred finding with no PRD owner when this stub was minted: batch `202612131200`, ledger `deferred/202612131200-deferred.json`, type `cap-overflow`, cycle `2`, consensus `1/4`, op_id `3d610faa046d-dd1`, raised against `00035-vault-compatibility-fixes-v1.md`.

Issue: R3: Collision handling still drops Markdown supplied by an earlier plugin when it sets `content_string` on a disk-backed `File`. The replacement copies content only when `src_dir` is None. Preserve the source content override independently of `src_dir` and add a full-build regression with an earlier plugin overriding a disk-backed note. (mkdocs_zettelkasten/plugin/plugin.py:273)

## Solution

Attended triage. A human promotes this finding into a backlog PRD through normal PRD authoring and review, or closes it. Autopilot never drains `docs/dev/project-management/prds/hold/`, and this stub is never auto-promoted.

## Requirements

### Must have
- A triage decision for ledger key `e82869942a07`: a backlog PRD, or closed.

### Nice to have
- None until triage.

## Implementation

### Module: triage
- **Location**: `docs/dev/project-management/prds/hold/`
- **Responsibility**: hold ledger key `e82869942a07` from `00035-vault-compatibility-fixes-v1.md` until a human triages it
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

Closed 2026-12-27 by commit 13fd317, with a full-build regression test.
