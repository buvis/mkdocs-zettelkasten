# Decision Audit Log: 00020-fail-loud-relationship-resolution-v1

PRD: `00020-fail-loud-relationship-resolution-v1.md`
Started: 2026-12-13T21:30:58Z
Completed: 2026-12-13T21:30:58Z
Autonomous: 8  |  Deferred: 2  |  Doubts: 0

### [autonomous] 2026-12-13T21:30:58Z

**Decision**: R1: restoring an excluded file can replace a generated file at the same src_uri (plugin.py:188)

**Choice**: fix in rework cycle 1

**Rationale**: bounded mechanical fix: restore only when the src_uri is vacant, plus a regression test; a HIGH blocks convergence

### [autonomous] 2026-12-13T21:30:58Z

**Decision**: R2/R5: the ambiguous-tail collision test asserts id substrings, so it passes even if the warning names the wrong winner

**Choice**: fix in rework cycle 1

**Rationale**: raised by Bob and Alice as one defect at two line references, so not single-voice; mechanical test assertion fix

### [autonomous] 2026-12-13T21:30:58Z

**Decision**: R3, R4, R6, R7: single-voice medium/low findings (logger lookup, untested finally path, scope note, control characters in the warning)

**Choice**: discarded, ledgered

**Rationale**: single-voice [1/4] medium/low; recorded in the settled-decisions ledger so a re-raise is auto-dismissed

### [autonomous] 2026-12-13T21:30:58Z

**Decision**: R8: no exit result recorded for the required strict site build

**Choice**: routed to verification: uv run mkdocs build --strict

**Rationale**: queued in 00020-fail-loud-relationship-resolution-v1-checks-1.json; the work phase step 7 verification pass runs it, so no task is created

### [autonomous] 2026-12-13T21:30:58Z

**Decision**: Restoring an excluded file can replace a generated file at the same `src_uri`. If tags processing registers `tags.md` while an excluded source `tags.md` is hidden, the restore loop can put the excluded source back over the generated page.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-13T21:30:58Z

**Decision**: R2/R5 reclassified from fix to discard

**Choice**: discarded, ledgered

**Rationale**: review-close enforces the single-voice rule on the Consensus cell ([1/4]) and refused the batch (single_voice_fix); my merge of the two rows into one 2-voice defect does not override that gate

### [autonomous] 2026-12-13T21:30:58Z

**Decision**: Cycle-2 findings R3-R7 (one medium, four low), each raised by a single reviewer

**Choice**: discarded as single-voice and appended to the settled-decisions ledger

**Rationale**: Classification: single-voice Medium or Low is discarded, never a task; each is recorded in reviews/00020-...-ledger.json so a re-raise is auto-dismissed

### [autonomous] 2026-12-13T21:30:58Z

**Decision**: Cycle-1 queued check 'uv run mkdocs build --strict' had no recorded result

**Choice**: ran the check at HEAD 3beb8c4 (exit 0) and stamped the result into reviews/00020-...-checks-1.json

**Rationale**: An entry with no result carries forward as a finding; running it settles the PRD's strict-build acceptance criterion with evidence instead of deferring an unrun check

### [deferred] 2026-12-13T21:30:58Z

**Decision**: PRD 00020 cycle-2 R1: the excluded-file restore guard (plugin.py:203-210, commit a70ea53) is correct but has no regression test. Add a test beside test_on_files_hides_excluded_files_from_services_only that builds Files with an excluded tags.md, has tags_service.process_files append a generated tags.md, and asserts files.src_uris['tags.md'] is the generated file.

**Rationale**: rework cap reached with this finding unresolved

### [deferred] 2026-12-13T21:30:58Z

**Decision**: PRD 00020 cycle-2 R2: the on_files restore loop skips an excluded source silently when a generated page claimed its src_uri; add one debug/info log line naming the skipped src_uri.

**Rationale**: rework cap reached with this finding unresolved
