# Decision Audit Log: 00060-adopt-composition-delete-facade-v1

PRD: `00060-adopt-composition-delete-facade-v1.md`
Started: 2026-12-14T04:13:45Z
Completed: 2026-12-14T04:13:45Z
Autonomous: 10  |  Deferred: 0  |  Doubts: 0

### [autonomous] 2026-12-14T04:13:45Z

**Decision**: design for 00060: how to expose ZettelMeta/ZettelRelationships and trim the passthrough surface

**Choice**: Adopted info/rels thin read-only properties over the existing dataclasses; deleted 9 passthrough properties and 8 setters, kept 13 template-contract properties read-only. 2 review dispatches (claude, codex): 2 blockers fixed in dispatch 1 (missing test_zettel.py call-site row, miscounted validation_service.py line refs), 0 blockers in dispatch 2 (codex sandbox tools failed, reviewed supplied text only). Non-blockers recorded in the design review log, not fixed: mock .rels aliasing staleness risk, setter-check scope note, a 10-vs-9 deleted-property count slip in two prose paragraphs.

**Rationale**: PRD 00060 names info/rels explicitly as the two outputs; this is the smallest change that also fixes the stated problem (duplication, undocumented contract).

### [autonomous] 2026-12-14T04:13:45Z

**Decision**: cycle 1: 19 single-voice medium/low findings (R3,R4,R5,R7,R9,R10,R11,R12,R13,R14,R15,R16,R17,R18,R19,R20,R21,R22,R23)

**Choice**: discarded, recorded in the settled-decisions ledger

**Rationale**: single-voice [1/4] medium/low rows are discarded, never tasked; R21-R23 are mechanical fail-first replay rows on a behavior-preserving refactor, whose tests pass against pre-change code by design

### [autonomous] 2026-12-14T04:13:45Z

**Decision**: cycle 1 R1 [2/4]: materializer still appends to and reads relationship lists through the flat properties instead of zettel.rels

**Choice**: auto-fix, swept into the converged cycle's tail sweep

**Rationale**: Additive one-line access-path edits; behaviour is already identical (same list objects), but the PRD states the materializer works through rels

### [autonomous] 2026-12-14T04:13:45Z

**Decision**: cycle 1 R2 [2/4]: Task 7's byte-identical site-diff proof left no durable evidence (site/before and site/after absent from the worktree)

**Choice**: auto-fix, swept into the converged cycle's tail sweep

**Rationale**: PRD success metric 2 depends on this proof; re-running the before/after build and diff is bounded and additive

### [autonomous] 2026-12-14T04:13:45Z

**Decision**: cycle 1 R6 [2/4]: test_valid_sequence_not_flagged passes against the pre-change code and permits a skipped parent lookup

**Choice**: auto-fix, swept into the converged cycle's tail sweep

**Rationale**: Mechanical replay confirms the test does not pin this change; tightening the assertion is additive

### [autonomous] 2026-12-14T04:13:45Z

**Decision**: cycle 1 R8 [2/4]: test_suggestions_from_shared_tags hedges with 'or', so either outcome satisfies it

**Choice**: auto-fix, swept into the converged cycle's tail sweep

**Rationale**: Mechanically detected tautological shape confirmed by a reviewer; the test runs the retargeted suggestion_service path and cannot fail as written

### [autonomous] 2026-12-14T04:13:45Z

**Decision**: Materializer still reads and writes relationships through the flat properties, not `zettel.rels`. The PRD says "The materializer writes through `zettel.rels`" and that consumers read relationships through `rels`. Only the `sequence_breadcrumb`, `sequence_tree` and `sequence_parent` assignments use `rels`. The other writes are `zettel.backlinks.append`, `zettel.moc_parents.append`, `zettel.sequence_children.append`, `zettel.unlinked_mentions.append` and `zettel.suggested_links.append`. Reads such as `len(zettel.backlinks)` are flat too. Behaviour is identical because the lists are the same objects, but this deviates from the stated behaviour.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T04:13:45Z

**Decision**: I could not reproduce the byte-identical site-diff. `site/before` and `site/after` are absent from the worktree, so Task 7's proof leaves no durable evidence. What I did check: `git diff` of `mkdocs_zettelkasten/themes` and `tags_service.py` between the baseline and HEAD is empty, so the template and `dict(zettel.meta)` are untouched. `rg` found no remaining flat reads of the deleted names in `mkdocs_zettelkasten/`, `tests/` or the theme templates.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T04:13:45Z

**Decision**: The valid-sequence test can pass when validation skips the parent lookup. Assert that the store receives a lookup for parent ID 2 as well as checking that validation reports no broken sequence. Mechanical replay: `test_valid_sequence_not_flagged` passes against the pre-change code.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T04:13:45Z

**Decision**: test_suggestions_from_shared_tags hedges with `or`: either outcome satisfies it

**Choice**: auto-fixed

**Rationale**: fixed by review-close
