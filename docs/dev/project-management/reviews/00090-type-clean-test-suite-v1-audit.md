# Decision Audit Log: 00090-type-clean-test-suite-v1

PRD: `00090-type-clean-test-suite-v1.md`
Started: 2026-12-24T14:20:46Z
Completed: 2026-12-24T14:20:46Z
Autonomous: 3  |  Deferred: 0  |  Doubts: 0

### [autonomous] 2026-12-24T14:20:46Z

**Decision**: Design choice for PRD 00090 (type-clean the test suite): how to fix 108 test-file pyright errors across 19 files without touching production code or adding suppression comments, and how to handle the PRD premise being stale (68/14) vs the current measurement (108/19).

**Choice**: Fix each error via typing.cast/assert-narrowing at the exact flagged line, widen _make_zettel_mock.path to accept str, fix the backlinks fixture to key by zettel id, add a scoped [tool.pyright] table, and widen the CI/make gate only after fixes land. Covered all 19 files found by a fresh pyright run, not just the PRD premise stale 14-file list; left the PRD text itself unedited (design-solution never edits the PRD).

**Rationale**: The PRD forbids new suppression markers and any mkdocs_zettelkasten/ change, so cast/assert at the exact site is the smallest diff within those constraints; the file-count drift is from later PRDs landing after the premise was measured, so widening scope to match current reality (not the stale list) is required for Phase 1's gate-widening to actually pass.

### [autonomous] 2026-12-24T14:20:46Z

**Decision**: Unrequested refactor: `_make_zettel_mock` is split into `_set_zettel_attrs` (22 positional params) and `_attach_info_rels`. The design says "No change to the body" and "widen in place". Pyright needs only the `path` widening and the two `cast("Any", z)` lines. The split adds about 60 diff lines to a shared fixture helper. Revert to the single function with those two edits

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-24T14:20:46Z

**Decision**: The split also changes behavior in a PRD that promises none. `z.info.links` and `z.info.link_snippets` now alias `z.links` and `z.link_snippets`. Before, a `None` argument produced separate empty containers. Tests that mutate one side now see the change on the other. No current test fails, but it is an unneeded semantic change in shared test infrastructure

**Choice**: auto-fixed

**Rationale**: fixed by review-close
