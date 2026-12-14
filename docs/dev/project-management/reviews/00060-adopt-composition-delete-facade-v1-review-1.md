---
prd: docs/dev/project-management/prds/wip/00060-adopt-composition-delete-facade-v1.md
review: 1
date: 2026-12-14
head_sha: b62a0cecf4ee61e8fdac51713b84bed7f99472a9
codex_thread_id: 01a272b1-ed81-7383-922b-23bcca261121
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: c6addc10
  carl: 07afcd78
---

# Review: 00060-adopt-composition-delete-facade-v1

Diff range: `8c70c974eb61255b14440e77d11e1825331f4106..b62a0cecf4ee61e8fdac51713b84bed7f99472a9`

codex_rung_guard: not fired

Scope: full review (cycle 1), diff scoped to the PRD's whole work range.
Consensus engine: legacy (single Alice subagent).
Context pack: ok.
Doubt reviewer: codex (Bob). Eve not active (guard not fired, no codex-implemented task).

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [2/4] | 🟡 | Materializer still reads and writes relationships through the flat properties, not `zettel.rels`. The PRD says "The materializer writes through `zettel.rels`" and that consumers read relationships through `rels`. Only the `sequence_breadcrumb`, `sequence_tree` and `sequence_parent` assignments use `rels`. The other writes are `zettel.backlinks.append`, `zettel.moc_parents.append`, `zettel.sequence_children.append`, `zettel.unlinked_mentions.append` and `zettel.suggested_links.append`. Reads such as `len(zettel.backlinks)` are flat too. Behaviour is identical because the lists are the same objects, but this deviates from the stated behaviour. | mkdocs_zettelkasten/plugin/services/relationship_materializer.py:52 | general | BLAKE, BOB |
| R2 | [2/4] | ⚪ | I could not reproduce the byte-identical site-diff. `site/before` and `site/after` are absent from the worktree, so Task 7's proof leaves no durable evidence. What I did check: `git diff` of `mkdocs_zettelkasten/themes` and `tags_service.py` between the baseline and HEAD is empty, so the template and `dict(zettel.meta)` are untouched. `rg` found no remaining flat reads of the deleted names in `mkdocs_zettelkasten/`, `tests/` or the theme templates. | N/A | 7 | ALICE, BOB |
| R3 | [1/4] | 🟡 | `_make_zettel_mock` grew from about 58 to 86 lines (mechanical block), over the 50-line limit. The `.info`/`.rels` block is a pure kwargs mirror and the design mandated it, but the function is now one long assignment list. Split it, e.g. `_make_info(...)` and `_make_rels(...)` helpers returning the two SimpleNamespaces, or build `info` from the same dict that feeds the flat attributes. | tests/plugin/conftest.py:10 | 5 | ALICE |
| R4 | [1/4] | 🟡 | The design's "Mock regression" test is missing. The design says to assert `_make_zettel_mock(...).info.title == "X"` and to pin that `.info` and `.rels` mirror the flat kwargs. No test pins it. The flat attributes (`z.title`, `z.rel_path`, ...) also stay on the mock, so a mock-backed test that sets or reads a flat name passes against an API `Zettel` no longer has. Add one small test that checks `.info` and `.rels` against the kwargs, or drop the dead flat attributes now that every consumer reads `.info`. | tests/plugin/conftest.py:41 | 5 | ALICE |
| R5 | [1/4] | 🟡 | The shared-tag suggestion test accepts either outcome. Require the fixture's expected source, target, and reason so the test fails when the suggestion is missing. | tests/plugin/services/test_service_chains.py:379 | general | BOB |
| R6 | [2/4] | 🟡 | The valid-sequence test can pass when validation skips the parent lookup. Assert that the store receives a lookup for parent ID 2 as well as checking that validation reports no broken sequence. Mechanical replay: `test_valid_sequence_not_flagged` passes against the pre-change code. | tests/plugin/services/test_validation_service.py:171 | 3 | BOB, mech-check |
| R7 | [1/4] | 🟡 | The 86-line mock factory builds separate default containers for `links` and `link_snippets`. Initialize the nested fields from `z.links` and `z.link_snippets` and group the existing assignments by metadata and relationships to simplify the factory. | tests/plugin/conftest.py:10 | 5 | BOB |
| R8 | [2/4] | 🟡 | test_suggestions_from_shared_tags hedges with `or`: either outcome satisfies it | tests/plugin/services/test_service_chains.py:379 | general | CARL, mech-check |
| R9 | [1/4] | ⚪ | Stale section comment: `# -- Relationship properties (read-write) --` now sits above getters with no setters. Rename it to read-only. | mkdocs_zettelkasten/plugin/entities/zettel.py:156 | 6 | ALICE |
| R10 | [1/4] | ⚪ | AGENTS.md invariant 8 names the enforcing test as `test_zettel_composition.py::test_zettel_flat_properties_are_the_template_contract`. The test is a method of `TestZettelFacade`, so the real pytest node id is `...::TestZettelFacade::test_zettel_flat_properties_are_the_template_contract`. A copy-pasted `pytest` command would select nothing. Fix the id in the doc, or hoist the test to module level. | AGENTS.md:17 | 8 | ALICE |
| R11 | [1/4] | ⚪ | The ledger row says "the 8 `info`/`rels` property insertions replace the deleted passthroughs". Only 5 of the 8 inserted diff lines are new (2 property bodies plus a blank and decorator). The other 3 are the `links` property re-added by diff alignment. The net -60 figure is correct (68 deleted, 8 inserted, matching the diffstat); only the explanation is loose. | docs/dev/project-management/audit-results/deletion-ledger.md:9 | 8 | ALICE |
| R12 | [1/4] | ⚪ | Mechanical hedge: `test_suggestions_from_shared_tags` asserts `100 in suggestions or 200 in suggestions`, though the comment says suggestions should exist in both directions. The diff did not touch this test, but the retargeted `suggestion_service.py` path runs through it. Tighten it to `and`, after confirming the service really emits both directions. | tests/plugin/services/test_service_chains.py:379 | general | ALICE |
| R13 | [1/4] | ⚪ | Consumers read metadata that stays in the contract through the flat properties (`note_type`, `maturity`, `links`, `is_moc`) instead of `zettel.info`. The PRD says internal consumers read metadata through `zettel.info`. These names are kept in the contract, so nothing breaks, but the "consumers use info" rule is only partly followed. | mkdocs_zettelkasten/plugin/services/workflow_service.py:122 | general | BLAKE |
| R14 | [1/4] | ⚪ | `_make_zettel_mock` still sets the deleted flat attributes (`z.title`, `z.rel_path`, `z.path`, `z.body`, `z.role`, `z.source`, `z.sequence_parent_id`, `z.link_snippets`, `z.sequence_parent`) next to `info` and `rels`. A mock-based test could therefore pass while production code reads a removed property. The property-list test and pyright cover this, so the risk is small. | tests/plugin/conftest.py:41 | general | BLAKE |
| R15 | [1/4] | ⚪ | I did not rerun the Phase 2 site diff (`mkdocs build --strict` before and after, then `diff -r`). I can only confirm the necessary part: `git diff 8c70c97 HEAD -- mkdocs_zettelkasten/themes` is empty, so `content.html` is unchanged. The ledger records that baseline ref. | N/A | general | BLAKE |
| R16 | [1/4] | ⚪ | The design summary says ten properties were deleted and calls the nested fixtures `MagicMock` objects. The diff removes nine properties and uses `SimpleNamespace`. Correct the summary and state that the setter test checks all 16 properties. | docs/dev/project-management/designs/00060-adopt-composition-delete-facade-v1-design.md:24 | general | BOB |
| R17 | [1/4] | ⚪ | The supplied `make check` log records 609 passing tests. The separate Phase 2 browser gate has no recorded result in the review evidence. | N/A | general | BOB |
| R18 | [1/4] | ⚪ | Seven migrated tests still pass on the baseline. They cover label preservation, existing headings, and unchanged metadata behavior. The composition and property-list tests pin the new access contract. | N/A | general | BOB |
| R19 | [1/4] | ⚪ | The project capsule records that malformed tags can still crash suggestion and graph generation. This input-validation gap predates the access-path change. | docs/dev/project-management/meta/project-capsule.md:130 | general | BOB |
| R20 | [1/4] | ⚪ | The malformed-frontmatter build test spans 55 lines. The diff only retargets a property read and wraps its assertion. | tests/plugin/test_vault_compatibility.py:211 | general | BOB |
| R21 | [1/4] | 🟡 | Mechanical replay: 3 touched tests pass against the pre-change code — `test_md_link_label_equal_to_target_preserved`, `test_wiki_link_alias_equal_to_target_preserved`, `test_wiki_link_alias_equal_to_target_with_suffix_preserved`. They do not pin this change. | tests/plugin/adapters/test_page_links_to_zettels.py | general | mech-check |
| R22 | [1/4] | 🟡 | Mechanical replay: 2 touched tests pass against the pre-change code — `test_preserve_existing_h1`, `test_ignore_leading_whitespace_in_h1`. They do not pin this change. | tests/plugin/adapters/test_page_title.py | general | mech-check |
| R23 | [1/4] | 🟡 | Mechanical replay: 2 touched tests pass against the pre-change code — `test_meta_properties_read_only`, `test_meta_property_still_the_frontmatter_dict`. They do not pin this change. | tests/plugin/entities/test_zettel_composition.py | general | mech-check |

Mechanical blocks absorbed: 1 tautological-shape line (folded into R8) and 4 fail-first replay lines (R6 merge plus R21-R23). Replay totals: 66 touched tests ran, 58 failed against base, 8 passed.

Verification-check queue: not written. Bob's VERIFY items are sourced from the codex lens, and `source: "bob"` is reserved (`agents/bob.md` defines no VERIFY bucket of its own); Eve did not run, so no doubt-lens queue entry exists this cycle. Both of Bob's VERIFY items survive as ordinary findings (R2/R15, R17).

## Alice

Consensus lens, implementation-aware. Findings R3, R4, R9, R10, R11, R12, R2.

Overall: the migration is complete and faithful to the PRD and design. `Zettel` has exactly the 16 properties, none with a setter. `info` and `rels` return the live `_meta` and `_rels` instances. The three materializer writes go through `.rels`. The new property-list test would fail against the old code. No behavior regressions, security issues, debug leftovers or skipped tests. The 8 touched tests that pass against pre-change code are retargeted negative cases or explicit "unchanged" guards, so they are benign.

R1: pass
R2: pass
R3: pass
R4: pass
R6: pass
R7: pass
R8: pass
R9: pass
R10: pass
R11: pass
R12: fail
R13: pass

## Blake

Blind lens, PRD-only prompt (no diff, no file list, no history). Findings R1, R13, R14, R15.

Verified independently: `zettel.py` carries exactly the 16 contract properties with no setters; `info`/`rels`/`meta` behave as specified; no remaining flat reads of the nine deleted names anywhere in `mkdocs_zettelkasten/plugin`; `tags_service.py:97` keeps `dict(zettel.meta)`; the property-list test exists and asserts the exact 16-name set plus `fset is None`; `AGENTS.md:62` records the 13-name template contract; the deletion-ledger 00060 Actual (60 net lines) matches `git diff --shortstat` (+8/-68).

B1: pass
B2: pass
B3: pass
B4: pass
B5: pass
B6: pass
B7: pass
B8: pass
B9: pass
B10: pass
B11: pass
B12: pass
B13: pass
B14: pass
B15: pass
B16: pass
B17: pass
B18: pass
B19: pass

## Bob

Doubt lens (codex, static sandbox) plus de-slop. Findings R1, R2, R5, R6, R7, R16, R17, R18, R19, R20.

FIX:
- Shared-tag test accepts either outcome — tests/plugin/services/test_service_chains.py:379 — Assert the expected source, target, and shared-tag reason.
- Valid-sequence test permits a skipped lookup — tests/plugin/services/test_validation_service.py:171 — Assert the store receives `get_by_id(2)` and validation reports no broken sequence.
- Mock factory exceeds 50 lines and duplicates defaults — tests/plugin/conftest.py:10 — Reuse the flat containers and group fixture setup to bring each function within the limit.
- PRD and task instructions differ on relationship writes — mkdocs_zettelkasten/plugin/services/relationship_materializer.py:51 — Document that field assignment uses `rels` and existing in-place mutations may use flat getters.
- Design summary disagrees with the implementation — docs/dev/project-management/designs/00060-adopt-composition-delete-facade-v1-design.md:24 — Record nine deleted properties, `SimpleNamespace` fixtures, and setter checks for all 16 properties.

VERIFY:
- Baseline comparison result — Check the original strict baseline build record for `8c70c974eb61255b14440e77d11e1825331f4106`, confirm `content.html` matches that ref, and verify exit 0 from `diff -r -I 'Build Date UTC' -x dev -x search -x sitemap.xml -x sitemap.xml.gz -x validation.html site/before site/after` using the captured outputs. (Not queued: no single runnable command — the shape rule forbids the composite.)
- Phase 2 browser gate — Confirm an exit-0 `make test-e2e` result for `b62a0cecf4ee61e8fdac51713b84bed7f99472a9`. (Not queued: no doubt-lens source exists this cycle; `source: "bob"` is reserved.)

KNOWN:
- Seven baseline-passing tests — They preserve existing behavior. Changing their expected outcomes would expand the refactor.
- Malformed tags can still crash the exporters — The capsule records this as deferred input validation. The diff changes only the Zettel access path.
- The 55-line vault test predates this refactor — Splitting the integration scenario would expand a property-access migration.

R1: pass
R2: fail
R3: pass
R4: pass
R6: pass
R7: fail
R8: pass
R9: fail
R10: pass
R11: pass
R12: fail
R13: pass

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass

## Carl

Frontend & design specialist (gemini via copilot backend). One finding (R8). Carl independently ran `uv run pytest tests/plugin`, `make check`, `uv run pyright mkdocs_zettelkasten/`, `uv run mkdocs build --strict` and `make test-e2e`.

R1: pass
R2: fail
R3: pass
R4: pass
R6: pass
R7: pass
R8: pass
R9: pass
R10: pass
R11: pass
R12: pass
R13: pass

Verdict: 23 findings
Tests: 609 passed, 0 failed, 0 skipped (suite run this cycle; `make check` exit 0, counts read from this cycle's gate log — this project's gate emits no `PASS/FAIL/SKIP/EXIT` summary line, so `autopilot verify` reported counts unavailable and `last-verification.json` was not written)
