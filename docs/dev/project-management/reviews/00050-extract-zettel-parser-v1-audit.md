# Decision Audit Log: 00050-extract-zettel-parser-v1

PRD: `00050-extract-zettel-parser-v1.md`
Started: 2026-12-14T02:25:57Z
Completed: 2026-12-14T02:25:57Z
Autonomous: 21  |  Deferred: 0  |  Doubts: 0

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: PRD 00050 design: parser extraction approach

**Choice**: Chose verbatim move of parsing staticmethods from Zettel entity into ZettelParser service (rename by dropping leading underscore); Zettel.__init__ delegates via function-local import to avoid circular import.

**Rationale**: Smallest diff satisfying the no-behavior-change and LOC success metrics; two review dispatches (claude + claude-fallback, codex unavailable) found zero cardinal sins/blockers. Open non-blockers: update stale Zettel._split_paragraphs comment in unlinked_mention_service.py:97; GitUtil patch count is 17 across 8 files not PRDs stated 16/7 (already flagged in design Risks); no direct unit tests added for newly-public ZettelParser statics.

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R1 stale 'See also: Zettel._split_paragraphs' comment in unlinked_mention_service.py:97

**Choice**: no task (settled deferral)

**Rationale**: cycle 1: already an open batch deferral in 202612131200-deferred.json; Task 3 deferred it deliberately

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R3 AGENTS.md invariant 2 citation and invariant 6 aspirational tag point at the pre-move entity

**Choice**: discarded

**Rationale**: cycle 1: single-voice medium

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R4 moved methods dropped the PRD's underscore prefix

**Choice**: discarded

**Rationale**: cycle 1: single-voice medium; the entity must call build_meta

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R5 moved parser diagnostics log under the service logger name

**Choice**: discarded

**Rationale**: cycle 1: single-voice medium; R2 records the change instead

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R6 _config_fields hides ZettelMeta keywords behind an untyped dict

**Choice**: discarded

**Rationale**: cycle 1: single-voice medium; style-gate workaround already in assumptions

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R7 snippet regression uses plain link text

**Choice**: discarded

**Rationale**: cycle 1: single-voice medium; the test does assert the exact escaped snippet

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R8 PRD names Zettel.from_parts but the code uses Zettel.__init__

**Choice**: discarded

**Rationale**: cycle 1: single-voice medium; the task contract specified __init__ and the signature is unchanged

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R9 deletion ledger end line count 251 vs net removal 244

**Choice**: discarded

**Rationale**: cycle 1: single-voice medium

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R10 either-or assertion in test_suggestions_from_shared_tags

**Choice**: discarded

**Rationale**: cycle 1: single-voice medium; pre-existing, Task 3 required assertions to stay unchanged

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R11 non-integer sequence parent raises ValueError outside ZettelFormatError handling

**Choice**: discarded

**Rationale**: cycle 1: single-voice medium; predates the move, PRD 00055 owns it

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R12 test_suggestions_from_shared_tags hedges with or (mech-check)

**Choice**: discarded

**Rationale**: cycle 1: single-voice medium; pre-existing assertion, same defect as R10/R16

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R13 unused EXTRA_DIVIDER constant deleted from the test module

**Choice**: discarded

**Rationale**: cycle 1: single-voice low

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R14 redundant temporary in Zettel.__init__

**Choice**: discarded

**Rationale**: cycle 1: single-voice low; the task contract carries the same temporary

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R15 _config_fields dict unpacked into ZettelMeta loses static field checking

**Choice**: discarded

**Rationale**: cycle 1: single-voice low; behaviour-equivalent and documented

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R16 pre-existing MECH hedge at test_service_chains.py:379 still open

**Choice**: discarded

**Rationale**: cycle 1: single-voice low; not attributable to this change

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R17 two helpers the PRD does not list (_read_frontmatter, _config_fields)

**Choice**: discarded

**Rationale**: cycle 1: single-voice low; behaviour-neutral extractions

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R18 PRD patch-target premise 16/7 vs actual 18/8

**Choice**: discarded

**Rationale**: cycle 1: single-voice low; the PRD asked for the difference to be reported and the commit does

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R19 Phase 2 site diff artefacts not in the tree

**Choice**: discarded

**Rationale**: cycle 1: single-voice low; Task 4 recorded the comparison, the artefacts are build scratch

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: R2 logger name moved from entities.zettel to services.zettel_parser

**Choice**: swept (tail sweep)

**Rationale**: cycle 1: multi-voice low, converged cycle; record the logger-name change in the deletion ledger

### [autonomous] 2026-12-14T02:25:57Z

**Decision**: The logger name changed from `mkdocs.plugins.zettelkasten.entities.zettel` to `mkdocs.plugins.zettelkasten.services.zettel_parser`. The PRD says "same ... log records", and the logger name is part of that. The caplog tests only filter by level, so they pass. This is unavoidable for a move, but say so in the ledger or assumptions.

**Choice**: auto-fixed

**Rationale**: fixed by review-close
