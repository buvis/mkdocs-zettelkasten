---
prd: docs/dev/project-management/prds/wip/00092-real-zettel-test-factory-v1.md
review: 1
date: 2026-12-24
head_sha: f4145752f789eb029132c19dcb19ad75dc63809f
codex_thread_id: 01a2a87f-f49b-72d3-88fe-1b46a5851d64
reviewers: alice,blake,bob
agents:
  alice: available
  blake: available
  bob: available
  carl: unavailable
dispatch_rows:
  bob: b3c83d31
  carl: 9d1b2322
---

# Review: 00092-real-zettel-test-factory-v1

Diff range: `66aa5b3d9a4589020ac8360af7842e46083f97cb..f4145752f789eb029132c19dcb19ad75dc63809f`

codex_rung_guard: not fired

Reviewed: 5 completed tasks.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [2/3] | 🟡 | `_build_zettel` is 55 lines, over the 50-line limit (PRD 00090 split the sibling mock for the same limit). Move the `ZettelRelationships(...)` construction (lines 159-170) into a small `_build_rels` helper and keep the public signature and the identity semantics for supplied collections | tests/plugin/conftest.py:117 | 1 | ALICE, BOB |
| R2 | [2/3] | 🟡 | The assumptions ledger was overwritten for PRD 00092, which drops the recorded entries for PRDs 00035, 00036, 00050, 00080 and 00090 that earlier commits had appended. Restore them and append the 00092 section | docs/dev/project-management/meta/assumptions.md:1 | general | ALICE, BOB |
| R3 | [2/3] | ⚪ | The refreshed GitHub State paragraph contradicts itself ("382 commits since v0.6.1" at line 156, "380 commits since that tag" at line 157) and still says the open PR is "not blocking 00080". Update both to match the 2026-12-24 check | docs/dev/project-management/meta/project-capsule.md:157 | general | ALICE, BOB |
| R4 | [1/3] | 🟡 | `_populated_collections()` returns `dict[str, Any]`. Unpacking it bypasses Pyright checks on every relationship argument. Use a typed mapping with the existing reference types so missing keys and invalid values fail type checking. | tests/plugin/entities/test_zettel_composition.py:222 | 1 | BOB |
| R5 | [1/3] | ⚪ | Not verified, no defect found: "no assert line removed or changed" needs a diff, which this blind lane must not read; B1 and B15 fail only for this reason ("cannot evaluate counts as fail"). Clear them with `git diff -U0 <base> --` on the 15 migrated files and look for removed `assert` lines | N/A | general | BLAKE |
| R6 | [1/3] | ⚪ | `_make_zettel_mock` and `_finish_zettel_mock` stay only because the mock's own self-test uses them. This follows the deletion rule, because that file is outside the 15, but the run report must name it as the remaining user; a follow-up can delete the mock and its test together | tests/plugin/test_zettel_mock.py:1 | 5 | BLAKE |
| R7 | [1/3] | ⚪ | A migrated file still hand-builds a `MagicMock` zettel in `_make_page` (only `.id` is set), where `_build_zettel(zettel_id)` would work. It is not a `_make_zettel_mock` call, so no requirement is broken, but it keeps the any-attribute risk the PRD describes | tests/plugin/adapters/test_prev_next_page.py:22 | 2 | BLAKE |
| R8 | [1/3] | ⚪ | The metadata default test accepts any false value. Check `links == []`, `link_snippets == {}` and `meta == {}` explicitly. Keep the identity checks. | tests/plugin/entities/test_zettel_composition.py:307 | 1 | BOB |
| R9 | [1/3] | ⚪ | The design describes mock paths as `PurePosixPath`, although its review log confirms explicit string paths remained strings. Distinguish supplied paths from default paths. | docs/dev/project-management/designs/00092-real-zettel-test-factory-v1-design.md:88 | general | BOB |
| R10 | [1/3] | ⚪ | `test_non_numeric_prefix_skipped` supplies `0`, whose string representation contains only digits. It exercises a short ID without proving rejection of a nonnumeric prefix. This predates the migration, whose contract prohibits changing these inputs. | tests/plugin/services/test_workflow_service.py:310 | 4 | BOB |
| R11 | [1/3] | 🟡 | 4 touched test(s) pass against the pre-change code: test_index_page_returns_first_zettel, test_zettel_navigation, test_first_zettel_has_homepage_as_prev, test_last_zettel_has_no_next | tests/plugin/adapters/test_prev_next_page.py | general | mech-check |
| R12 | [1/3] | 🟡 | 11 touched test(s) pass against the pre-change code: test_embeds_full_note, test_embed_header_links_to_source, test_alias_overrides_header_text, test_strips_h1_when_configured, test_keeps_h1_when_strip_disabled, test_section_embed +5 more | tests/plugin/adapters/test_transclusion.py | general | mech-check |
| R13 | [1/3] | 🟡 | 3 touched test(s) pass against the pre-change code: test_build_zettel_returns_populated_real_zettel, test_build_zettel_keeps_supplied_empty_collections, test_build_zettel_defaults_are_empty_and_not_shared | tests/plugin/entities/test_zettel_composition.py | general | mech-check |
| R14 | [1/3] | 🟡 | 4 touched test(s) pass against the pre-change code: test_creates_backlinks, test_no_backlinks_for_unresolved, test_multiple_sources_to_same_target, test_ignores_ids_not_in_store | tests/plugin/services/test_backlink_processor.py | general | mech-check |
| R15 | [1/3] | 🟡 | 20 touched test(s) pass against the pre-change code: test_single_zettel_no_links, test_two_zettels_with_link, test_broken_link_skipped, test_duplicate_edges_deduplicated, test_tags_from_metadata, test_tags_missing_for_zettel +14 more | tests/plugin/services/test_graph_exporter.py | general | mech-check |
| R16 | [1/3] | 🟡 | 9 touched test(s) pass against the pre-change code: test_basic_resolution, test_broken_links_collected, test_self_links_included, test_multiple_links_to_same_target_deduplicated, test_external_links_skipped, test_non_default_file_suffix +3 more | tests/plugin/services/test_link_resolver.py | general | mech-check |
| R17 | [1/3] | 🟡 | 16 touched test(s) pass against the pre-change code: test_writes_outline_file, test_renders_sequence_outlines, test_moc_entries_in_document_order, test_preview_text, test_entry_metadata, test_skips_unresolvable_links +10 more | tests/plugin/services/test_outline_service.py | general | mech-check |
| R18 | [1/3] | 🟡 | 17 touched test(s) pass against the pre-change code: test_no_suggestions_for_isolated_note, test_shared_link_produces_suggestion, test_shared_link_reason_format, test_already_linked_excluded, test_reverse_link_excluded, test_shared_tags_produce_suggestion +11 more | tests/plugin/services/test_suggestion_service.py | general | mech-check |
| R19 | [1/3] | 🟡 | 1 touched test(s) pass against the pre-change code: test_process_metadata_uses_configured_suffix_for_store_lookup | tests/plugin/services/test_tags_service.py | general | mech-check |
| R20 | [1/3] | 🟡 | 23 touched test(s) pass against the pre-change code: test_finds_title_mention, test_case_insensitive, test_skips_self_mention, test_skips_already_linked, test_skips_mention_inside_wiki_link, test_skips_mention_inside_md_link +17 more | tests/plugin/services/test_unlinked_mention_service.py | general | mech-check |
| R21 | [1/3] | 🟡 | 2 touched test(s) pass against the pre-change code: test_broken_sequence_detected, test_valid_sequence_not_flagged | tests/plugin/services/test_validation_service.py | general | mech-check |
| R22 | [1/3] | 🟡 | 31 touched test(s) pass against the pre-change code: test_counts_by_type, test_counts_by_maturity, test_total_and_connection_counts, test_includes_fleeting, test_excludes_non_fleeting, test_stale_flag +25 more | tests/plugin/services/test_workflow_service.py | general | mech-check |
| R23 | [1/3] | 🟡 | 1 touched test(s) pass against the pre-change code: test_partial_path_lookup_uses_configured_suffix | tests/plugin/services/test_zettel_service.py | general | mech-check |
| R24 | [1/3] | 🟡 | 9 touched test(s) pass against the pre-change code: test_update_sorts_by_id, test_deduplicates_by_id, test_get_by_path, test_get_by_partial_path, test_partial_path_no_substring_match, test_partial_path_exact_stem_match +3 more | tests/plugin/services/test_zettel_store.py | general | mech-check |
| R25 | [1/3] | 🟡 | 10 touched test(s) pass against the pre-change code: test_export_returns_correct_structure, test_excerpt_truncated_at_200_chars, test_headings_skipped, test_blank_lines_skipped, test_markdown_links_stripped, test_wiki_links_stripped +4 more | tests/plugin/test_preview_exporter.py | general | mech-check |

## Decision gate

- No critical or high finding. The cycle converges.
- Sweep R1 and R3 (two voices each).
- R2 is rejected. The ledger is per-plan: the first completed task of a plan replaces the file (`work/references/attempt-logging.md`, Assumption ledger). The earlier entries stay in git history (edca89a).
- R4 to R10 are single-voice medium or low findings and are discarded per policy.
- R5 is answered: the diff of `tests/` has no removed line that starts with `assert`.
- R6 is the expected result of the deletion rule. Remaining mock user: `tests/plugin/test_zettel_mock.py` (both of its tests test the mock itself).
- R11 to R25 are expected. The PRD changes only tests, so the tests pass against the base production code. The replay overlays the new `conftest.py`, so the factory's own tests pass there too.

## Alice

Claude subagent, consensus lens. R1, R2, R3. Rubric: R12 fail (R1 above), all other rules pass.

## Blake

Claude subagent, blind lens. R5, R6, R7. Rubric: B1 and B15 fail only because the assert check needs a diff, all other rules pass.

## Bob

Codex, doubt and de-slop lens. R1 to R4 and R8 to R10. Rubric: R2 and R12 fail, all other rules pass. No VERIFY item, so no check is queued.

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass

## Carl

Did not run. The dispatch failed twice with exit 1: backend copilot, `Model "gemini-3.8-flash" is not available`. The runner did not return its permanent-unavailability code 4, so Carl is not latched for the batch. The diff has no user interface change.

Verdict: 25 findings
Tests: 637 passed, 0 failed, 0 skipped (suite run this cycle)
