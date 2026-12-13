---
prd: docs/dev/project-management/prds/wip/00035-vault-compatibility-fixes-v1.md
review: 2
date: 2026-12-14
head_sha: 07f2d2cbfb1f184fdc16aac6e62a27433c5428af
codex_thread_id: 01a271ac-abdd-7f63-a9a3-9befacc3e6d2
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: b36e7a4b
  carl: 7320cf2f
---

# Review: 00035-vault-compatibility-fixes-v1 (cycle 2)

Diff range: `583dcfc2d4b03fe87b9746bd2f3c1c7b67b04b22..07f2d2cbfb1f184fdc16aac6e62a27433c5428af`

codex_rung_guard: not fired

pack: ok. Consolidation: `consolidate_findings.py` (script), run with `--ledger docs/dev/project-management/reviews/00035-vault-compatibility-fixes-v1-ledger.json --ledger-dismiss BLAKE`. Incremental review of the cycle-1 rework commits (`--since 583dcfc`); Bob resumed his cycle-1 codex thread (`--resume-thread 01a271ac`). Carl ran on copilot, backend model `gemini-3.8-flash`. Carry-forward: none — both entries of `00035-vault-compatibility-fixes-v1-checks-1.json` (`make test-e2e`, `uv run mkdocs build --strict`) recorded exit 0.

**Merge note (fail loud).** `consolidate_findings.py` warned that it merged row R1 across citations that matched only after suffix stripping: `tests/plugin/test_vault_compatibility.py:317 ~ :302`. Both Alice and Bob describe the same defect (the exact-file collision test asserts only the destination substring), so the merge is correct here and R1's `[2/4]` cell is genuine agreement.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [2/4] | 🟡 | The new exact-file collision test asserts `"foo.tpl.html" in caplog.text`. The error message already contains the flat destination `at foo.tpl.html`, so the assert passes even if `other.src_uri` were not named. It does not prove both source paths are reported. Assert the full `between foo.tpl.md and foo.tpl.html` phrase. | tests/plugin/test_vault_compatibility.py:317 | 7 | ALICE, BOB |
| R2 | [1/4] | 🟠 | The R2 fix also changes existing Markdown link behavior. `has_explicit_label` now stops title substitution for every link with a non-empty label. Before, `[note.md](note.md)` and `[note](note.md)` were rewritten to the zettel title. Now the label is kept. The PRD says "Keep the current resolution rules" and scopes the label-preservation requirement to wiki aliases. The rework deleted the existing test `test_md_link_substitutes_zettel_title` and replaced it with `test_md_link_label_equal_to_target_preserved`, which asserts the opposite. This changes rendered output for existing vaults. Either restrict the fix to `WIKI_LINK` matches, for example by checking which group matched, and restore the old test. Or record the Markdown change as a deliberate decision in the PRD and the CHANGELOG. | mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:50 | 5 | ALICE |
| R3 | [1/4] | 🟠 | Collision handling still drops Markdown supplied by an earlier plugin when it sets `content_string` on a disk-backed `File`. The replacement copies content only when `src_dir` is `None`. Preserve the source content override independently of `src_dir` and add a full-build regression with an earlier plugin overriding a disk-backed note. | mkdocs_zettelkasten/plugin/plugin.py:273 | 4 | BOB |
| R4 | [1/4] | 🟡 | The Markdown-link rendering change has no CHANGELOG entry. Rework commit 53730f4 is a `fix(adapters)` commit, and the user-visible effect on `[x](x.md)` links is unrecorded. | CHANGELOG.md:12 | 5 | ALICE |
| R5 | [1/4] | 🟡 | The old double-collision fixture and the nested-child fixture now cover the same directory-conflict branch. Keep the nested-child fixture for ancestor coverage and the static HTML fixture for the exact-file branch. | tests/plugin/test_vault_compatibility.py:284 | 7 | BOB |
| R6 | [1/4] | ⚪ | The `content_bytes` copy rebuilds a generated `File` without `generated_by`. For an `abs_src_path`-backed generated file it also reads the file eagerly. This is minor. Copying `generated_by` would keep the file's metadata. | mkdocs_zettelkasten/plugin/plugin.py:277 | 4 | ALICE |
| R7 | [1/4] | ⚪ | The flattened replacement `File` is rebuilt from `src_path`, `src_dir`, `dest_dir` and `inclusion` only. For a page generated in memory (no `src_dir`), only `content_bytes` is copied, so other file attributes such as `generated_by` are dropped. This is only reachable when an earlier plugin generates a colliding page, and no spec scenario requires it. | mkdocs_zettelkasten/plugin/plugin.py:266 | general | BLAKE |
| R8 | [1/4] | ⚪ | The collision check only treats a `dest_uri` that exactly matches a documentation page's directory-URL slug as a collision, and the flat-mode fallback applies only to documentation pages. This matches the "verified collision class" limit in the spec. Occupancy of the flat route by an excluded file is not checked, which is correct because excluded files are hidden at that point. I found no defect here. | mkdocs_zettelkasten/plugin/plugin.py:245 | general | BLAKE |
| R9 | [1/4] | ⚪ | I could not verify `make check`, `make test-e2e` and `uv run mkdocs build --strict` myself. The test gate gave no counts, only exit 0. I ran the three named plugin test files (test_vault_compatibility.py, test_unlinked_mention_service.py, test_page_links_to_zettels.py): 42 passed. The `-k` selectors in the PRD all match existing tests (`invalid_zettel_renders_as_markdown`, `colliding_note`, `fence_whitespace`, `snippet_escapes`, `wiki_link`). | N/A | general | BLAKE |
| R10 | [1/4] | ⚪ | The fence escaping test passes against the cycle-1 baseline because that revision already contains the fence fix. This revision adds a preservation check, and changing the established escaping behavior is outside Task 6. | tests/plugin/services/test_unlinked_mention_service.py:304 | 6 | BOB, mech-check |
| R11 | [1/4] | ⚪ | The collision happy-path and exact-file tests pass against the cycle-1 baseline. They fill coverage gaps for behavior already present in that revision, and changing the collision behavior to make them fail first is outside Task 7. | tests/plugin/test_vault_compatibility.py:239 | 7 | BOB, mech-check |
| R12 | [1/4] | ⚪ | The dispatch log records two completion times for each of the same Bob and Carl dispatch IDs. Correcting duplicate completion records belongs to the Autopilot telemetry workflow, outside this plugin PRD. | docs/dev/project-management/autopilot/dispatch-metrics.jsonl:98 | general | BOB |

Mechanical absorption: the context's fail-first replay block produced two `[MECH]` 🟡 lines; each matched an existing row naming the same test file and tests, so `mech-check` was appended to R10 and R11 rather than adding new rows. The tautological-shape detector found nothing.

### Auto-dismissed (ledger)

- [BLAKE] 🟡 Markdown-link label behavior changed beyond the spec. The old `title == url` heuristic is gone, so `[note.md](note.md)` now keeps its label instead of getting the zettel title. The old test `test_md_link_substitutes_zettel_title` was rewritten to `test_md_link_label_equal_to_target_preserved` to match. The spec only says to preserve explicit wiki alias labels and to "keep the current resolution rules", so this is an unrequested change in user-visible output for existing vaults. The CHANGELOG entry only mentions unaliased wiki and empty-label Markdown links, not this change. | File: mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:38 — single-voice; the reviewer confirms a test covers the behaviour and judges it small, and the PRD's URL-compatibility risk asks only that existing URLs survive, which an empty label did not produce before

**Dismissal note (fail loud).** This auto-dismissal is visible rather than silent on purpose: the matched ledger entry was settled in cycle 1 about *empty-label* Markdown links, while Blake and Alice both now describe the *non-empty-label* substitution change the cycle-1 rework introduced. Alice's independently raised R2 carries the same defect and is NOT dismissed, so the issue is adjudicated by the decision gate on its merits.

Two 🟠 HIGH findings survive this cycle (R2, R3). No 🔴 CRITICAL was raised by any lens. Both cycle-1 🟠 HIGHs (R2 alias preservation, R4 in-memory content) were verified resolved for their specified scope; R2 above and R3 above are new regressions/residuals of those fixes.

## Alice

[ALICE] 🟠 The R2 fix also changes existing Markdown link behavior. `has_explicit_label` now stops title substitution for every link with a non-empty label. Before, `[note.md](note.md)` and `[note](note.md)` were rewritten to the zettel title. Now the label is kept. The PRD says "Keep the current resolution rules" and scopes the label-preservation requirement to wiki aliases. The rework deleted the existing test `test_md_link_substitutes_zettel_title` and replaced it with `test_md_link_label_equal_to_target_preserved`, which asserts the opposite. This changes rendered output for existing vaults. Either restrict the fix to `WIKI_LINK` matches, for example by checking which group matched, and restore the old test. Or record the Markdown change as a deliberate decision in the PRD and the CHANGELOG. | File: mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:50 | Task: 5
[ALICE] 🟡 The Markdown-link rendering change has no CHANGELOG entry. Rework commit 53730f4 is a `fix(adapters)` commit, and the user-visible effect on `[x](x.md)` links is unrecorded. | File: CHANGELOG.md:12 | Task: 5
[ALICE] 🟡 The new exact-file collision test asserts `"foo.tpl.html" in caplog.text`. The error message already contains the flat destination `at foo.tpl.html`, so the assert passes even if `other.src_uri` were not named. It does not prove both source paths are reported. Assert the full `between foo.tpl.md and foo.tpl.html` phrase. | File: tests/plugin/test_vault_compatibility.py:317 | Task: 7
[ALICE] ⚪ The `content_bytes` copy rebuilds a generated `File` without `generated_by`. For an `abs_src_path`-backed generated file it also reads the file eagerly. This is minor. Copying `generated_by` would keep the file's metadata. | File: mkdocs_zettelkasten/plugin/plugin.py:277 | Task: 4

Prior-finding verification (cycle 1): R1(a), R1(b), R1(c), R2, R3, R4, R6 and R7 all verified resolved. `_resolve_output_collisions` is now 49 lines with `_find_occupant` extracted. Alice ran `uv run pytest tests/plugin -q`: 514 passed; she did not run `make test-e2e` or the strict build.

R1: pass
R2: pass
R3: pass
R4: pass
R6: pass
R7: pass
R8: pass
R9: fail
R10: pass
R11: pass
R12: pass
R13: pass

## Blake

[BLAKE] 🟡 Markdown-link label behavior changed beyond the spec. The old `title == url` heuristic is gone, so `[note.md](note.md)` now keeps its label instead of getting the zettel title. The old test `test_md_link_substitutes_zettel_title` was rewritten to `test_md_link_label_equal_to_target_preserved` to match. The spec only says to preserve explicit wiki alias labels and to "keep the current resolution rules", so this is an unrequested change in user-visible output for existing vaults. The CHANGELOG entry only mentions unaliased wiki and empty-label Markdown links, not this change. | File: mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:38 | Task: general *(auto-dismissed by the ledger; see the note above)*
[BLAKE] ⚪ The flattened replacement `File` is rebuilt from `src_path`, `src_dir`, `dest_dir` and `inclusion` only. For a page generated in memory (no `src_dir`), only `content_bytes` is copied, so other file attributes such as `generated_by` are dropped. This is only reachable when an earlier plugin generates a colliding page, and no spec scenario requires it. | File: mkdocs_zettelkasten/plugin/plugin.py:266 | Task: general
[BLAKE] ⚪ The collision check only treats a `dest_uri` that exactly matches a documentation page's directory-URL slug as a collision, and the flat-mode fallback applies only to documentation pages. This matches the "verified collision class" limit in the spec. Occupancy of the flat route by an excluded file is not checked, which is correct because excluded files are hidden at that point. I found no defect here. | File: mkdocs_zettelkasten/plugin/plugin.py:245 | Task: general
[BLAKE] ⚪ I could not verify `make check`, `make test-e2e` and `uv run mkdocs build --strict` myself. The test gate gave no counts, only exit 0. I ran the three named plugin test files (test_vault_compatibility.py, test_unlinked_mention_service.py, test_page_links_to_zettels.py): 42 passed. The `-k` selectors in the PRD all match existing tests (`invalid_zettel_renders_as_markdown`, `colliding_note`, `fence_whitespace`, `snippet_escapes`, `wiki_link`). | File: N/A | Task: general

Spec compliance: invalid-ID recovery, the fence fix, the alias fix and the collision fix all match the PRD; the CHANGELOG carries Fixed entries for the three fixes.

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

FIX:

[BOB] 🟠 Collision handling still drops Markdown supplied by an earlier plugin when it sets `content_string` on a disk-backed `File`. The replacement copies content only when `src_dir` is `None`. Preserve the source content override independently of `src_dir` and add a full-build regression with an earlier plugin overriding a disk-backed note. | File: mkdocs_zettelkasten/plugin/plugin.py:273 | Task: 4
[BOB] 🟡 The exact-file test can pass if the diagnostic omits the second source path. `foo.tpl.html` also appears as the destination. Assert the complete collision message, including both source paths and the destination. | File: tests/plugin/test_vault_compatibility.py:302 | Task: 7
[BOB] 🟡 The old double-collision fixture and the nested-child fixture now cover the same directory-conflict branch. Keep the nested-child fixture for ancestor coverage and the static HTML fixture for the exact-file branch. | File: tests/plugin/test_vault_compatibility.py:284 | Task: 7

VERIFY:

- (none)

KNOWN:

[BOB] ⚪ The fence escaping test passes against the cycle-1 baseline because that revision already contains the fence fix. This revision adds a preservation check, and changing the established escaping behavior is outside Task 6. | File: tests/plugin/services/test_unlinked_mention_service.py:304 | Task: 6
[BOB] ⚪ The collision happy-path and exact-file tests pass against the cycle-1 baseline. They fill coverage gaps for behavior already present in that revision, and changing the collision behavior to make them fail first is outside Task 7. | File: tests/plugin/test_vault_compatibility.py:239 | Task: 7
[BOB] ⚪ The dispatch log records two completion times for each of the same Bob and Carl dispatch IDs. Correcting duplicate completion records belongs to the Autopilot telemetry workflow, outside this plugin PRD. | File: docs/dev/project-management/autopilot/dispatch-metrics.jsonl:98 | Task: general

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
R12: pass
R13: pass

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass

## Carl

Ran on copilot, backend model `gemini-3.8-flash`. Carl read the scoped diff and the review context in pages, read the three touched source files, and ran the touched test files, `make check`, `make test-e2e` and `uv run mkdocs build --strict` himself.

[CARL] ✅ No issues found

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
R12: pass
R13: pass

Verdict: 12 findings
Tests: 514 passed, 0 failed, 0 skipped (suite run this cycle; `make check` exit 0, counts read from this cycle's gate log — this project's gate emits no `PASS/FAIL/SKIP/EXIT` summary line, so `autopilot verify` reported counts unavailable and `last-verification.json` was not written)
