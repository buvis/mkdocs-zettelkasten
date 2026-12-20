---
prd: docs/dev/project-management/prds/wip/00090-type-clean-test-suite-v1.md
review: 1
date: 2026-12-20
head_sha: 92533135c0d15952ab3c6d27daed833b111ee4c3
reviewers: alice,blake,bob
agents:
  alice: available
  blake: available
  bob: available
  carl: unavailable
dispatch_rows:
  bob: 75bb453c
  carl: dec176cb
---

# Review: 00090-type-clean-test-suite-v1

Diff range: `15e41cbe755406131382f54fc896d9f64f0a1dea..92533135c0d15952ab3c6d27daed833b111ee4c3`

codex_rung_guard: not fired

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [2/3] | 🟡 | Unrequested refactor: `_make_zettel_mock` is split into `_set_zettel_attrs` (22 positional params) and `_attach_info_rels`. The design says "No change to the body" and "widen in place". Pyright needs only the `path` widening and the two `cast("Any", z)` lines. The split adds about 60 diff lines to a shared fixture helper. Revert to the single function with those two edits | tests/plugin/conftest.py:14 | 1 | ALICE, BOB |
| R2 | [2/3] | 🟡 | The split also changes behavior in a PRD that promises none. `z.info.links` and `z.info.link_snippets` now alias `z.links` and `z.link_snippets`. Before, a `None` argument produced separate empty containers. Tests that mutate one side now see the change on the other. No current test fails, but it is an unneeded semantic change in shared test infrastructure | tests/plugin/conftest.py:77 | 1 | ALICE, BOB |
| R3 | [1/3] | ⚪ | `_set_zettel_attrs` takes 21 positional parameters, which is easy to misorder. A call site passing the wrong order would still pass pyright for same-typed fields (`title` and `rel_path`, for example). This goes away if the refactor is reverted | tests/plugin/conftest.py:14 | 1 | ALICE |
| R4 | [1/3] | ⚪ | Pattern I changes the nine `validate` fixtures from `"a.md"` keys to `z.id` keys. The diff shows no assertion that pins the new keying. For example, no test checks that a keyed zettel is not reported as an orphan. This is harmless and the PRD accepts it, but the fixture correction is untested | tests/plugin/services/test_validation_service.py:106 | 1 | ALICE |
| R5 | [1/3] | ⚪ | Five edited test files are not in the PRD's file list: `tests/plugin/test_config.py`, `tests/plugin/test_page_urls.py`, `tests/plugin/test_rebuild_idempotency.py`, `tests/plugin/test_vault_compatibility.py` and `tests/plugin/utils/test_build_output.py`. The spec said to report such files, and the commit message ("19 test files") understates the count. | tests/plugin/utils/test_build_output.py:98 | 1 | BLAKE |
| R6 | [1/3] | ⚪ | In `tests/plugin/services/test_validation_service.py`, the `vs.validate(...)` dict keys changed from `"a.md"` to `z1.id`. This is a type fix, but it edits test inputs. The tests still pass, so I can't tell whether the keys had any effect. | tests/plugin/services/test_validation_service.py:106 | 1 | BLAKE |
| R7 | [1/3] | ⚪ | `pyproject.toml:65` adds `[tool.pyright]` with `include` and `extraPaths = ["dev/scripts"]`. The spec allows this ("through `pyproject.toml` if a path setting is needed"), so it is not scope creep. | pyproject.toml:65 | 1 | BLAKE |
| R8 | [1/3] | ⚪ | The new design doc keeps wrong or stale examples. Pattern H cites `page.heading_id`, which does not exist; the assumptions log says the real error was `get_attribute("href")`. Pattern M says "the design's working name `_page_and_files` above was wrong". Pattern G calls the line-428 fixture `relationship_ctx`, but its name is `relationship_site`. The data-flow section says "493 plugin tests". A future reader of this durable record (PRD 00092 uses it as a map) gets wrong names. | docs/dev/project-management/designs/00090-type-clean-test-suite-v1-design.md | general | BOB |
| R9 | [1/3] | ⚪ | The plan step says "Autopilot still records task 2 in progress". The review context shows both tasks as completed, so the note is stale. | docs/dev/project-management/plans/next-master.md | general | BOB |
| R10 | [1/3] | ⚪ | The e2e test changed (an `href` local and an `assert href is not None`), but none of the supplied runs executed it. Only `make check`, pyright and the plugin/scripts suites ran. | tests/e2e/test_transclusion.py:42 | 1 | BOB |
| R11 | [1/3] | ⚪ | The diff range has unrelated dependency bumps: the `upload-pages-artifact` SHA, `action-gh-release` v3.1.0 and playwright 1.66.0 in `uv.lock`. They came in with the master merge (dc39e0f / 71288e6), not with PRD work. | .github/workflows/docs.yml | general | BOB |
| R12 | [1/3] | ⚪ | The fail-first replay shows that 58 touched tests pass against the base code. This is expected: the PRD changes only types, and its edits keep behavior the same by design. | N/A | 1 | BOB |
| R13 | [1/3] | 🟡 | 1 touched test(s) pass against the pre-change code: test_transform_calls_feature_adapt_page | tests/plugin/services/test_page_transformer.py | general | mech-check |
| R14 | [1/3] | 🟡 | 1 touched test(s) pass against the pre-change code: test_transform_does_not_mutate_rels | tests/plugin/services/test_parallel_safety.py | general | mech-check |
| R15 | [1/3] | 🟡 | 9 touched test(s) pass against the pre-change code: test_backlinks_computed, test_backlink_targets_resolve, test_unlinked_mentions_detected, test_unlinked_mentions_have_snippets, test_graph_nodes_and_edges, test_graph_preserves_zettel_metadata +3 more | tests/plugin/services/test_service_chains.py | general | mech-check |
| R16 | [1/3] | 🟡 | 9 touched test(s) pass against the pre-change code: test_stale_fleeting_detected, test_recent_fleeting_not_flagged, test_permanent_note_not_flagged_as_stale, test_missing_type_detected, test_typed_note_not_flagged_as_missing, test_broken_sequence_detected +3 more | tests/plugin/services/test_validation_service.py | general | mech-check |
| R17 | [1/3] | 🟡 | 1 touched test(s) pass against the pre-change code: test_partial_path_lookup_uses_configured_suffix | tests/plugin/services/test_zettel_service.py | general | mech-check |
| R18 | [1/3] | 🟡 | 2 touched test(s) pass against the pre-change code: test_each_scheme_validator_accepts_its_dataclass_default, test_log_level_choice_rejects_invalid_value | tests/plugin/test_config.py | general | mech-check |
| R19 | [1/3] | 🟡 | 9 touched test(s) pass against the pre-change code: test_empty_list, test_filters_disabled, test_preserves_order_no_deps, test_sorts_by_dependency, test_deep_dependency_chain, test_missing_dependency_raises_plugin_error +3 more | tests/plugin/test_feature.py | general | mech-check |
| R20 | [1/3] | 🟡 | 4 touched test(s) pass against the pre-change code: test_page_rendering_context_maps_rel_path_to_file_url | tests/plugin/test_page_urls.py | general | mech-check |
| R21 | [1/3] | 🟡 | 11 touched test(s) pass against the pre-change code: test_on_config_with_non_default_settings_enables_features_and_logs, test_on_files_delegates, test_on_files_sets_validation_count, test_on_files_skips_validation_count_when_disabled, test_on_files_exports_graph_json, test_on_files_exports_previews_json +5 more | tests/plugin/test_plugin.py | general | mech-check |
| R22 | [1/3] | 🟡 | 1 touched test(s) pass against the pre-change code: test_invalid_zettel_renders_as_markdown_full_build | tests/plugin/test_vault_compatibility.py | general | mech-check |
| R23 | [1/3] | 🟡 | 8 touched test(s) pass against the pre-change code: test_surfaces_error_when_files_collection_is_missing, test_export_json_writes_utf8_json_and_registers_it, test_writes_only_into_ctx_tags_folder, test_overwrites_stale_longer_file_completely +2 more | tests/plugin/utils/test_build_output.py | general | mech-check |
| R24 | [1/3] | 🟡 | 2 touched test(s) pass against the pre-change code: test_no_frontmatter_logs_debug, test_unclosed_frontmatter_logs_warning | tests/plugin/utils/test_metadata_utils.py | general | mech-check |

## Decision gate

- Sweep R1 and R2 together. R3 duplicates the positional argument risk. Preserve the 50-line limit and the old independent defaults.
- R4 and R6 concern typed fixture keys. The orphan check compares zettel.id with backlink keys. Existing tests test_no_issues_when_all_linked and test_orphan_detected cover both outcomes.
- R5 lists the five extra test files required by remeasurement. The range changes 16 test files directly. R7 covers all tracked Python sources.
- R8 historical examples are superseded by the task assumptions and actual checks. Correct R9 in the plan. Queue R10 for direct execution. R11 is unrelated merge history.
- R12 and the 12 mechanical replay rows are expected for type-only edits. Replay ran 59 tests against base, 58 passed, one failed and one file could not collect. Pyright checks the type changes.
- No production diff or new suppressions. Both gate commands match. Pyright reported zero errors and plugin plus script tests passed (685). The raw pytest summary needed conversion for Autopilot verify.

## Cycle 1 follow-up

Task 3, d6e1d15, removed the positional forwarding and restored independent defaults. The new tests failed once before the fix (1 failed, 1 passed), then both passed. Pat (Claude Code claude-sonnet-5-5 high, dispatch 9ca1e50b) confirmed both closures. Retained the shorter docstring because restoring four lines would exceed the 50-line limit. Style and split checks were clean.

After the fix, make check passed 634 tests with zero Pyright errors. Plugin and script tests passed 687. The strict site build passed. All 208 browser tests passed and the queued header-link test passed separately. One existing PytestRemovedIn10Warning concerns the session-scoped base_url fixture. Check the fixture provider before upgrading to pytest 10.

## Alice

Claude Code claude-sonnet-5-5, high. R1-R4. Seven transclusion browser tests passed.

## Blake

Claude Code claude-sonnet-5-5, high, blind. R5-R7. All 19 blind checks passed.

## Bob

The nested CLI guard returned 3 for Bob and optional Carl. Carl did not run. Bob used Claude Code claude-opus-5-5 high with the full inlined prompt (R1 and R8-R12). Independent native Codex Bob also identified R1 and R2, specifically the duplicated signature and the shared mutable defaults. Counted once per lens. Both reported the same five doubt verdicts. The installed rubric names these D1-D5.

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass

Verdict: 24 findings
Tests: 632 passed, 0 failed, 0 skipped (suite run this cycle)
