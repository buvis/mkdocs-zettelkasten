---
prd: docs/dev/project-management/prds/wip/00035-vault-compatibility-fixes-v1.md
review: 1
date: 2026-12-14
head_sha: 583dcfc2d4b03fe87b9746bd2f3c1c7b67b04b22
codex_thread_id: 01a271ac-abdd-7f63-a9a3-9befacc3e6d2
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: 00b45fbf
  carl: 9157e4be
---

# Review: 00035-vault-compatibility-fixes-v1 (cycle 1)

Diff range: `7d6e61714078115afbc6754c561fce67a41e0d69..583dcfc2d4b03fe87b9746bd2f3c1c7b67b04b22`

codex_rung_guard: not fired

pack: ok. Consolidation: `consolidate_findings.py` (script), run without `--ledger` (cycle 1, no settled-decisions ledger exists yet). Full review of the PRD's whole work range (`--since 7d6e617`). Carl ran on copilot, model `gemini-3.8-flash`. Bob ran on codex and emitted FIX/VERIFY/KNOWN buckets plus his five `D{n}` verdicts. Carry-forward: none (cycle 1 has no prior check queue).

**Merge note (fail loud).** `consolidate_findings.py` warned that it merged row R1 across citations that matched only after suffix stripping: `tests/plugin/test_vault_compatibility.py:1239 ~ :1158 ~ :229 ~ :230 ~ :271 ~ :277`. Those were three distinct test-coverage gaps in one file, not one finding. R1's issue text below therefore enumerates all three sub-items verbatim so rework addresses each; its four-of-four consensus cell is the merge's, and only the first sub-item was raised by all four lenses.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [4/4] | 🟡 | Test-coverage gaps in the collision fixture, merged by the consolidator: (a) the exact-file branch of the double-collision guard (`dest_by_uri.get(flat_file.dest_uri)` hitting a static `foo.tpl.html`) has no test — `test_colliding_note_both_flat_and_dir_routes_occupied_raises` uses `foo.tpl.html.md`, which maps to `foo.tpl.html/index.html` and only exercises the `required_dirs` branch the ancestor test already covers; add a fixture with a static file at exactly `foo.tpl.html` and assert the build aborts naming both source paths. (b) The PRD's Phase 2 acceptance requires asserting an inbound **Markdown** link as well as a wiki link; fixture `_OTHER_NOTE` carries only `[[foo.tpl|Colliding Note]]`, so add `[text](foo.tpl.md)` and assert it renders `https://example.com/foo.tpl.html`. (c) Compare the preserved asset with `read_bytes()` to verify exact byte preservation. | tests/plugin/test_vault_compatibility.py:1239 | 3 | ALICE, BLAKE, BOB, CARL |
| R2 | [2/4] | 🟠 | Explicit wiki alias equal to the target text is overwritten, contrary to the spec ("Preserve explicit labels even when the alias equals the target text"). `[[target\|target]]` and `[[target.md\|target.md]]` against a resolved zettel both render as `[Target Title](...)`, the same as the unaliased `[[target]]`. The cause is that `title = m.groupdict().get("title") or url` makes an absent alias and an explicit identical alias indistinguishable; the later `title == url_with_suffix or title + file_suffix == url_with_suffix` check then substitutes the zettel title. Track whether the group matched, for example `m.group("title") is None`, and only substitute the zettel title in that case. No test covers an explicit alias equal to the target. | mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:40 | 2 | BLAKE, BOB |
| R3 | [2/4] | 🟡 | `_resolve_output_collisions` is 54 lines, over the 50-line limit (confirmed by the ast line counts). Extract the double-collision guard (the `other` lookup and the `PluginError` raise) into a helper, e.g. `_find_occupant(flat_file, dest_by_uri, required_dirs)`, and return early on `other is None`. | mkdocs_zettelkasten/plugin/plugin.py:226 | 3 | ALICE, CARL |
| R4 | [1/4] | 🟠 | Reconstructing a colliding `File` drops in-memory Markdown supplied by a preceding MkDocs plugin. Preserve the original source content and file metadata when changing the destination. Add a collision test with a generated Markdown page. | mkdocs_zettelkasten/plugin/plugin.py:247 | 3 | BOB |
| R5 | [1/4] | 🟡 | `_resolve_output_collisions` is 54 lines and rebuilds the ancestor set after every replacement. After the exact-path lookup misses, scan the current destination map once for a path with the flat destination as its directory prefix. This removes the redundant index and preserves both collision checks. | mkdocs_zettelkasten/plugin/plugin.py:226 | 3 | BOB |
| R6 | [1/4] | 🟡 | The added ordinary-alias test repeats the existing alias test and passes in the baseline replay. Replace it with the alias-equals-target case required by the PRD. | tests/plugin/adapters/test_page_links_to_zettels.py:118 | 2 | BOB, mech-check |
| R7 | [1/4] | 🟡 | The added escaping test repeats the existing escaping test and passes in the baseline replay. Keep the existing test and check escaped snippet text in the new fence regression. | tests/plugin/services/test_unlinked_mention_service.py:340 | 2 | BOB, mech-check |
| R8 | [1/4] | ⚪ | Redundant assertion: `(site_dir / "other" / "index.html").is_file()` repeats the `read_text()` call two lines above, so it cannot fail independently. Remove it. | tests/plugin/test_vault_compatibility.py:1222 | 3 | ALICE |
| R9 | [1/4] | ⚪ | `files.append(flat_file)` moves the flattened note to the end of the `Files` list, which can change its position in auto-generated nav. The PRD says all other routes stay unchanged, and the design chose append, so this follows the spec. A replace-in-place splice would keep the order. Consider that, or note it as known behavior. | mkdocs_zettelkasten/plugin/plugin.py:736 | 3 | ALICE |
| R10 | [1/4] | ⚪ | The flattened note is removed and appended at the end of `Files`. For a site without an explicit `nav`, this can change the auto-nav position of that one note, which the "all other URLs unchanged" claim does not cover. `File(...)` is also rebuilt from `src_path` only, so any content-backed (generated) file in `files` at that point would lose its content. This is low risk because generated pages are added after the hook, but nothing guards it. | mkdocs_zettelkasten/plugin/plugin.py:268 | 3 | BLAKE |
| R11 | [1/4] | ⚪ | The `or url` fallback also changes empty-label Markdown links (`[](note.md)`). The spec names only wiki aliases, and a test was added for this case. The change is small, but it goes beyond the stated contract. | mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:40 | 2 | BLAKE |
| R12 | [1/4] | ⚪ | The changelog says empty-label Markdown links previously crashed. They previously stayed unresolved. Describe the wiki-link crash fix and the new Markdown resolution behavior. | CHANGELOG.md:12 | 2 | BOB |
| R13 | [1/4] | ⚪ | Phase 2 exit evidence covers `make check`. Record the results of `make test-e2e` and `uv run mkdocs build --strict` for the reviewed revision. | N/A | 3 | BOB |
| R14 | [1/4] | ⚪ | Both invalid-note tests pass in the baseline replay as Phase 0 requires. They characterize the existing parser and full-build behavior. Changing production code to make them fail first is outside Task 1. | tests/plugin/test_vault_compatibility.py:129 | 1 | BOB, mech-check |
| R15 | [1/4] | ⚪ | Six existing hook tests pass in the baseline replay after their config fixtures gained `use_directory_urls`. They cover existing hook behavior. Making them exercise collision resolution would change their purpose, which is outside Task 3. | tests/plugin/test_plugin.py:140 | 3 | BOB, mech-check |

Mechanical absorption: the context's fail-first replay block produced four `[MECH]` 🟡 lines; each matched an existing row naming the same test file and tests, so `mech-check` was appended to R6, R7, R14 and R15 rather than adding new rows. The tautological-shape detector found nothing.

One 🟠 HIGH (R2) is a direct PRD-behavior gap and one 🟠 HIGH (R4) is a robustness gap in the same collision hook. No 🔴 CRITICAL was raised by any lens.

## Alice

[ALICE] 🟡 `_resolve_output_collisions` is 54 lines, over the 50-line limit (confirmed by the ast line counts). Extract the double-collision guard into a helper, e.g. `_find_occupant(flat_file, dest_by_uri, required_dirs)`, and return early on `other is None`. | File: mkdocs_zettelkasten/plugin/plugin.py:226 | Task: 3
[ALICE] 🟡 The exact-file branch of the double-collision guard has no test; `test_colliding_note_both_flat_and_dir_routes_occupied_raises` uses `foo.tpl.html.md`, exercising only the `required_dirs` branch. Add a fixture with a static file at exactly `foo.tpl.html`. | File: tests/plugin/test_vault_compatibility.py:1239 | Task: 3
[ALICE] 🟡 The PRD requires an inbound Markdown link and a wiki link both resolve to the flat route; `_OTHER_NOTE` has only a wiki link. Add `[text](foo.tpl.md)` and assert the rendered page points at `https://example.com/foo.tpl.html`. | File: tests/plugin/test_vault_compatibility.py:1158 | Task: 3
[ALICE] ⚪ Redundant assertion: `(site_dir / "other" / "index.html").is_file()` repeats the `read_text()` call two lines above. | File: tests/plugin/test_vault_compatibility.py:1222 | Task: 3
[ALICE] ⚪ `files.append(flat_file)` moves the flattened note to the end of the `Files` list, which can change auto-nav position. Follows the design; consider a replace-in-place splice or note it as known behavior. | File: mkdocs_zettelkasten/plugin/plugin.py:736 | Task: 3

Verification: ran the four touched test files (73 passed). Fix A (`isspace` mask), Fix B (`get("title") or url`) and the CHANGELOG entries match the PRD and design. The replay's pass-against-pre-change tests are intentional characterization and preservation tests.

R1: fail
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

[BLAKE] 🟠 Explicit wiki alias equal to the target text is overwritten, contrary to the spec. `[[target|target]]` and `[[target.md|target.md]]` against a resolved zettel both render as `[Target Title](...)`. Track whether the alias group matched (`m.group("title") is None`) instead of inferring from text equality. No test covers it. | File: mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:40 | Task: 1
[BLAKE] 🟡 Phase 2 acceptance asks for an assertion on inbound Markdown links as well as wiki links; the `colliding_note` tests only check a wiki link. | File: tests/plugin/test_vault_compatibility.py:229 | Task: 3
[BLAKE] ⚪ The flattened note is removed and appended at the end of `Files`, which can change auto-nav position; `File(...)` is rebuilt from `src_path` only, so a content-backed file would lose its content. Low risk, but unguarded. | File: mkdocs_zettelkasten/plugin/plugin.py:268 | Task: 3
[BLAKE] ⚪ The `or url` fallback also changes empty-label Markdown links (`[](note.md)`), beyond the stated wiki-alias contract. | File: mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:40 | Task: 2

Checked and fine: the fence mask keeps whitespace and masks only non-whitespace, so paragraph pairing stays strict and HTML escaping is unchanged; `zettel_parser.py` is untouched, keeping the `ZettelFormatError` boundary; the collision hook runs before `process_files` and only with directory URLs, keeps `src_path` stable, and raises `PluginError` naming both source paths; 40 tests in the three named files pass.

B1: fail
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
B16: fail
B17: pass
B18: pass
B19: pass

## Bob

FIX:
[BOB] 🟠 An explicit wiki alias equal to the target text can still be replaced by the zettel title. Keep the captured label separate from the fallback and test `[[target|target]]` with a different zettel title. | File: mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:48 | Task: 2
[BOB] 🟠 Reconstructing a colliding `File` drops in-memory Markdown supplied by a preceding MkDocs plugin. Preserve the original source content and file metadata when changing the destination. | File: mkdocs_zettelkasten/plugin/plugin.py:247 | Task: 3
[BOB] 🟡 The collision build fixture only supplies a wiki link. Add a Markdown link with a distinct label and assert both rendered links target `foo.tpl.html`. Compare the asset with `read_bytes()`. | File: tests/plugin/test_vault_compatibility.py:230 | Task: 3
[BOB] 🟡 The exact-file collision test creates `foo.tpl.html.md`, which exercises the same guard as the ancestor test. Use a static `foo.tpl.html` and assert the diagnostic names both source paths. | File: tests/plugin/test_vault_compatibility.py:271 | Task: 3
[BOB] 🟡 `_resolve_output_collisions` is 54 lines and rebuilds the ancestor set after every replacement. Scan the current destination map once for a path with the flat destination as its directory prefix. | File: mkdocs_zettelkasten/plugin/plugin.py:226 | Task: 3
[BOB] 🟡 The added ordinary-alias test repeats the existing alias test and passes in the baseline replay. Replace it with the alias-equals-target case required by the PRD. | File: tests/plugin/adapters/test_page_links_to_zettels.py:118 | Task: 2
[BOB] 🟡 The added escaping test repeats the existing escaping test and passes in the baseline replay. | File: tests/plugin/services/test_unlinked_mention_service.py:340 | Task: 2
[BOB] ⚪ The changelog says empty-label Markdown links previously crashed. They previously stayed unresolved. | File: CHANGELOG.md:12 | Task: 2

VERIFY:
[BOB] ⚪ Phase 2 exit evidence covers `make check`. Record the results of `make test-e2e` and `uv run mkdocs build --strict` for the reviewed revision. | File: N/A | Task: 3

KNOWN:
[BOB] ⚪ Both invalid-note tests pass in the baseline replay as Phase 0 requires. They characterize existing parser and full-build behavior. | File: tests/plugin/test_vault_compatibility.py:129 | Task: 1
[BOB] ⚪ Six existing hook tests pass in the baseline replay after their config fixtures gained `use_directory_urls`. | File: tests/plugin/test_plugin.py:140 | Task: 3

R1: fail
R2: fail
R3: pass
R4: fail
R6: pass
R7: pass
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

Backend: copilot, model `gemini-3.8-flash`. Carl independently ran the four touched test files, `make check`, `make test-e2e` and `uv run mkdocs build --strict`, and probed `File('foo.tpl.html.md', ...).dest_uri` to confirm the exact-file branch stays unexercised.

[CARL] 🟡 Function `_resolve_output_collisions` is 54 lines (exceeds 50-line limit); extract the double-collision check into a helper. | File: mkdocs_zettelkasten/plugin/plugin.py:226 | Task: 3
[CARL] 🟡 Test `test_colliding_note_both_flat_and_dir_routes_occupied_raises` uses `foo.tpl.html.md` (directory URL `foo.tpl.html/index.html`) instead of static asset `foo.tpl.html`, leaving the exact-file collision branch unexercised. | File: tests/plugin/test_vault_compatibility.py:277 | Task: 3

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

Verdict: 15 findings
Tests: 512 passed, 0 failed, 0 skipped (suite run this cycle; `make check` exit 0, counts read from this cycle's gate log — this project's gate emits no `PASS/FAIL/SKIP/EXIT` summary line, so `review-stage` reported "counts unavailable" and `last-verification.json` was not written by `autopilot verify`)
