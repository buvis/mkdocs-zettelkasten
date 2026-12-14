---
prd: docs/dev/project-management/prds/wip/00036-use-mkdocs-page-urls-v1.md
review: 1
date: 2026-12-14
head_sha: 502263e980307493361394c0fe142649f4a6668e
codex_thread_id: 01a271fb-0cd9-7e02-94e0-4415e51e2c40
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: 24d4f647
  carl: 3cca8df0
---

# Review: 00036-use-mkdocs-page-urls-v1

Diff range: `9cc2f55a5921bf7c0ca37bda2a52ebbb03643931..502263e980307493361394c0fe142649f4a6668e`

codex_rung_guard: not fired

## Review Summary

Consensus engine: `legacy` (single Alice subagent). Doubt reviewer: `codex` (Bob); Eve not
activated. Context pack: ok. Consolidation ran via `consolidate_findings.py` (no ledger file
exists on cycle 1, so the two `--ledger` flags were omitted).

The implementation is sound in substance: all four reviewers independently confirm that every
route now comes from MkDocs `File.url` through `PipelineContext.url_for`, that no caller is left
on an old signature, that no other code rebuilds URLs from source paths, and that the new
`tests/plugin/test_page_urls.py` suite drives real strict MkDocs builds across four config
matrices (directory URLs on/off x `site_url` set/unset). Alice measured 117 of 123 touched tests
failing against the base commit, so the suite genuinely pins the new behavior.

The cycle does not converge. Two 🟠 HIGH findings remain open:

- **R1**, raised by three of the four reviewers — `make check`, which the PRD names as a success criterion, fails. The
  failing file is the PRD's own design doc, whose Python snippets `ruff format` wants reformatted.
  The build session recorded this as "pre-existing and out of scope"; that is refuted. `git log
  9cc2f55..HEAD -- docs/dev/project-management/designs/00036-use-mkdocs-page-urls-v1-design.md`
  returns `0c90d00`, so the file entered the tree inside this PRD's own work range. The PRD's gate
  is red on a file this PRD added.
- **R8**, raised by the doubt lens alone — the no-`site_url` inline-link branch inserts a raw source-relative path into a
  Markdown link, so a source filename containing a URI delimiter (`?`, `#`) is mis-parsed and the
  intended file never resolves.

### Agent Status

- Alice (consensus, Claude subagent): available. 8 findings.
- Blake (blind lens, PRD-only Claude subagent): available. 4 findings, all B1-B19 rubric rules pass.
  He located the code himself and confirmed the route contract without seeing the diff.
- Bob (doubt lens, codex): available. 14 findings plus the D1-D5 rubric, all five pass. Thread id
  captured for cycle 2 resume.
- Carl (UI/design, gemini via copilot backend): available. 5 findings. Of note, Carl also ran
  `make test-e2e` and `uv run mkdocs build --strict` inside his own session and neither was marked
  failed; only `make check` failed for him, on the same design-doc formatting as R1. That is
  reviewer-side evidence, not a recorded gate result, so both commands stay queued as cycle-1
  verification checks.

### Mechanical checks absorbed

The context file's two mechanical test-check blocks produced four `[MECH]` lines. Each landed on a
consolidated row that already names the same test file and test, so `mech-check` joins their
finders: R3 (`test_suggestions_from_shared_tags` hedges with `or`), R5 and R14/R15 (touched tests
that pass against the pre-change code). No mechanical line needed its own row.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [3/4] | 🟠 | `make lint` (and so the PRD's `make check` success criterion) fails on a file this PRD range adds. The design doc was added by commit 0c90d00, "record build state for 00036", inside the 9cc2f55..HEAD range, so "pre-existing" does not hold. Run `ruff format` on it (or exclude `docs/dev` from the format check) so the gate is green | docs/dev/project-management/designs/00036-use-mkdocs-page-urls-v1-design.md | general | ALICE, BOB, CARL |
| R2 | [3/4] | 🟡 | `_resolve_embed` is now 75 lines and `adapt_page_links_to_zettels` is 59 lines (computed). This diff added about 14 and 16 lines to them. Extract the href choice (`site_url` set, `site_url` unset via `url_relative_to`, or no target file) into a small helper such as `_embed_href(target_file, url, site_url, page)`, and lift the new match-resolution branch out of `process_match`. Behaviour stays the same and both fall under 50 lines | mkdocs_zettelkasten/plugin/adapters/transclusion.py:102 | 1 | ALICE, BOB, CARL |
| R3 | [3/4] | 🟡 | `test_suggestions_from_shared_tags` hedges with `or`, so either outcome satisfies it (mech shape block). It is an untouched, existing test outside this diff's changes, so this is a note only | tests/plugin/services/test_service_chains.py:379 | general | ALICE, BOB, CARL, mech-check |
| R4 | [2/4] | 🟡 | `PageTransformer.transform` is 77 lines (computed). It was already over the limit and this diff adds 2 more. Fix it only if the rework loop is already open, because the extra lines are two call-site arguments | mkdocs_zettelkasten/plugin/services/page_transformer.py:43 | 1 | ALICE, BOB |
| R5 | [2/4] | 🟡 | `test_relationship_routes_exporters_handle_empty_store` passes against the pre-change code (fail-first replay). It does pin "empty store never calls `url_for`", but it cannot catch the regression this PRD fixes. The other replay passers are signature-only edits to old tests, which pass by design. Fold the empty-store case into an exporter test that uses a store with real zettels, or accept it as a guard | tests/plugin/test_page_urls.py:2464 | 2 | ALICE, BOB, mech-check |
| R6 | [2/4] | 🟡 | `adapt_page_links_to_zettels` is 59 lines and rebuilds the same suffix-adjusted target for every file. Compute it once per match and move the match callback out of the adapter to meet the 50-line limit. | mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:30 | 1 | BOB, CARL |
| R7 | [2/4] | ⚪ | The PRD success criteria also name `make test-e2e` and `uv run mkdocs build --strict`. The test gate I was given covers only `make test` (574 passed). Graph and preview JSON `url` values for the root page changed from `index/` to `./`, and flat pages now give `foo.tpl.html`. The e2e suite and `graph.js` (`root + hit.url`) consume these, so please confirm e2e passes before closing | N/A | general | ALICE, BOB |
| R8 | [1/4] | 🟠 | The no-`site_url` branch inserts a raw source path into a Markdown link. A selected file with `?` in its name is parsed as a path plus a query, so MkDocs cannot resolve the intended file. Percent-encode the source-relative path before appending the fragment. | mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:68 | 1 | BOB |
| R9 | [1/4] | 🟡 | The `target_file is None` branch in `_resolve_embed` (falls back to the raw `url` as the href) has no test. The `url_for` fallback warning is asserted only through its return value (documented in `assumptions.md`), not through the log. Add one unit test for the missing-File embed header, which should still be HTML-escaped | mkdocs_zettelkasten/plugin/adapters/transclusion.py:157 | 1 | ALICE |
| R10 | [1/4] | 🟡 | CHANGELOG records only the Phase 1 relationship and JSON fix. The Phase 0 user-visible fixes have no Fixed entry: inline links and embed headers no longer crash or break when `site_url` is unset, they follow flat URLs and flattened pages, and embed header text and attributes are now HTML-escaped. The PRD's "record the fix" is only partly met. | CHANGELOG.md:14 | general | BLAKE |
| R11 | [1/4] | 🟡 | Section transclusions render the requested body section, but the header href drops its fragment. Preserve the target heading's rendered anchor in both URL modes and assert it in a real build. | mkdocs_zettelkasten/plugin/adapters/transclusion.py:157 | 1 | BOB |
| R12 | [1/4] | 🟡 | A resolved embed with no matching `File` silently uses the author's target as a raw HTML href. HTML escaping protects the attribute syntax but leaves URL schemes intact. Log the missing route and render the header as escaped text. | mkdocs_zettelkasten/plugin/adapters/transclusion.py:158 | 1 | BOB |
| R13 | [1/4] | 🟡 | The relationship fixture uses the stock `mkdocs` theme. The backlink and MOC tests check relationship records and destination files, so they can pass even if the zettelkasten theme emits broken links. Build with the zettelkasten theme and resolve both rendered hrefs from the receiving page. | tests/plugin/test_page_urls.py:377 | 2 | BOB |
| R14 | [1/4] | 🟡 | `test_empty_store` passes against the base revision. It covers the existing empty graph contract. | tests/plugin/services/test_graph_exporter.py:23 | general | BOB, mech-check |
| R15 | [1/4] | 🟡 | `test_no_sequence`, `test_no_mentions`, `test_no_suggestions`, and `test_missing_target_skipped` pass against the base revision. They cover existing behavior when no destination is resolved. | tests/plugin/services/test_relationship_materializer.py:89 | general | BOB, mech-check |
| R16 | [1/4] | 🟡 | The exporter tests repeat the same lookup contract with two arbitrary prefixes and three exception types. Keep one remapped-route case and one missing-route case per exporter in the existing unit suites. | tests/plugin/test_page_urls.py:585 | 2 | BOB |
| R17 | [1/4] | 🟡 | url_with_suffix is redundantly recomputed on every iteration of the file search loop | mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:49 | 1 | CARL |
| R18 | [1/4] | ⚪ | With `site_url` set, the root index page has `File.url == "./"`, so the absolute href becomes `https://example.com/sub/./` (inline links and embed headers). It is valid and the tests normalise it through `urljoin`. Optionally strip a leading `./`, or special-case it, so the emitted URL is canonical | mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:70 | 1 | ALICE |
| R19 | [1/4] | ⚪ | `PipelineContext.url_for` falls back to guessing a directory URL (`rel_path` minus suffix plus "/") when a `rel_path` is missing from the map. That is the old behavior the PRD replaces. It logs a warning, which fails a `--strict` build, but a non-strict build silently emits a possibly dead route. The tests also lock the guess in, via `url_for("missing/note.md") == "missing/note/"`. | mkdocs_zettelkasten/plugin/pipeline_context.py:46 | 2 | BLAKE |
| R20 | [1/4] | ⚪ | Relationship tests assert ctx fields, JSON and `url_for` values, and that the flattened output file exists. No test checks the rendered backlink or MOC `<a href>` in the page HTML (the `\|url` filter in `content.html`). The Phase 1 "working backlink" claim therefore rests on data plus an existence check, not on a rendered-href round trip. | tests/plugin/test_page_urls.py:433 | 2 | BLAKE |
| R21 | [1/4] | ⚪ | `graph.js` and `preview.js` build navigation as `base_url + hit.url`, and `base_url` has no trailing slash. This may produce hrefs like `..notes/x/` for non-root pages. It is pre-existing JS, and the JSON shape and site-relative contract are preserved as the PRD requires, so I did not count it against the PRD. Flagging it because the exports are now the "identified route" consumers. | mkdocs_zettelkasten/themes/zettelkasten/js/graph.js:115 | general | BLAKE |

## Alice

Consensus lens, implementation-aware. 8 findings (1 🟠, 4 🟡, 3 ⚪) — rows R1, R2, R3, R4, R5, R7,
R9, R18 above.

Notes on what she checked:

- No caller of the changed signatures is left on the old form. `adapt_transclusion`, the four
  `materialize_*` functions, `GraphExporter.export`, `PreviewExporter.export` and the three
  features are all updated, and there are no remaining `_zettel_url` references.
- Keeping `file_suffix` on `materialize_backlinks` is a justified, documented deviation from the
  contract, because `_find_snippet` needs it.
- The real-build tests run strict across 4 config matrices (directory URLs on and off, with and
  without `site_url`). They cover fragments, pure anchors, the flattened collision page, HTML
  escaping, and all relationship URL fields plus the three JSON exports. 117 of 123 touched tests
  fail against the base commit.

```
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
R12: fail
R13: pass
```

## Blake

Blind lens — PRD only, no diff, no file list, no review history, no design doc. He located the
code himself. 4 findings (1 🟡, 3 ⚪) — rows R10, R19, R20, R21 above. All nineteen blind rubric
rules pass.

What he verified by reading the code:

- **Route source:** `plugin.py:186-187` builds `url_by_rel_path` from `File.url` after
  `_resolve_output_collisions` and after excluded files are removed, so it picks up the 00035
  flatten fallback. The map is rebuilt per `on_files`.
- **Inline links** (`page_links_to_zettels.py:52-82`): with `site_url` set, the link is
  `site_url.rstrip("/") + "/" + f.url`. Without it, the link is `get_relative_url(f.src_uri,
  page.file.src_uri)`, which MkDocs' own link processor resolves. Fragments and explicit labels are
  preserved; pure `#anchor` links pass through; target selection is unchanged.
- **Transclusion header** (`transclusion.py:157-171`): uses `target_file.url` when `site_url` is
  set, otherwise `url_relative_to(page.file)`. `html.escape` is applied to both the href attribute
  and the display text.
- **Relationship output:** `relationship_materializer.py` uses `ctx.url_for` for backlinks, MOC
  parents, sequence parent, children, breadcrumb and tree, unlinked mentions and suggestions.
  `graph_exporter.py:52`, `preview_exporter.py:31` and `suggestion_feature.py:53` use it for the
  JSON fields, shapes unchanged. `content.html` is untouched and still applies the `|url` filter.
- **Other URL builders:** no other code in `mkdocs_zettelkasten/` rebuilds URLs from source paths.
- **Not verified:** the "failed on old behavior" half of the acceptance criteria, since he did not
  re-run the old code.

```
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
```

## Bob

Doubt lens (codex), carrying the D1-D5 rubric and the de-slop lens. 14 findings (1 🟠, 11 🟡,
2 ⚪) — rows R1, R2, R3, R4, R5, R6, R7, R8, R11, R12, R13, R14, R15, R16 above.

FIX:
- Preserve URI delimiters in source filenames — mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:68 — Percent-encode the source-relative path and add a strict-build regression.
- Preserve the section anchor in embed headers — mkdocs_zettelkasten/plugin/adapters/transclusion.py:157 — Append the rendered heading ID and assert the resulting href with and without `site_url`.
- Handle an embed route lookup miss explicitly — mkdocs_zettelkasten/plugin/adapters/transclusion.py:158 — Log the missing source path and emit escaped header text without a link.
- Verify rendered relationship links — tests/plugin/test_page_urls.py:377 — Use the zettelkasten theme and resolve the rendered backlink and MOC hrefs to the flattened page.
- Remove redundant empty-store route coverage — tests/plugin/test_page_urls.py:638 — Keep the existing graph empty-store test.
- Consolidate repeated exporter cases — tests/plugin/test_page_urls.py:585 — Keep one custom route and one lookup failure per exporter in the unit suites.
- Simplify the inline adapter — mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:30 — Compute the lookup key once per link and move the match callback out of the adapter.
- Shorten the embed resolver — mkdocs_zettelkasten/plugin/adapters/transclusion.py:102 — Extract route lookup and escaped header rendering into one function.

VERIFY:
- Confirm the remaining PRD gates — Run `make check`, `make test-e2e`, and `uv run mkdocs build --strict` against the public site. The supplied `make test` passed 574 tests with zero failures or skips.

KNOWN:
- The shared-tags assertion hedges — tests/plugin/services/test_service_chains.py:379 — The assertion predates the PRD and its test body is outside the URL changes.
- The graph empty-store test passes against the base — tests/plugin/services/test_graph_exporter.py:23 — The existing empty graph contract is outside the URL regression.
- Four relationship tests pass against the base — tests/plugin/services/test_relationship_materializer.py:89 — Their existing no-destination behavior is outside the URL regression.
- The page transformer exceeds 50 lines — mkdocs_zettelkasten/plugin/services/page_transformer.py:43 — Refactoring the existing orchestration is outside the adapter call change.
- Lint reports a design document formatting defect — docs/dev/project-management/designs/00036-use-mkdocs-page-urls-v1-design.md:1 — Bob was told the lint result was pre-existing; the decision gate refuted that (see R1).

```
R1: fail
R2: fail
R3: pass
R4: fail
R6: pass
R7: fail
R8: pass
R9: fail
R10: fail
R11: pass
R12: fail
R13: pass

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass
```

## Carl

Frontend & design specialist (gemini, copilot backend). 5 findings (1 🟠, 4 🟡) — rows R1, R2, R3,
R6, R17 above. He independently ran `make check` (failed, exit 2, on the same design-doc
formatting), `uv run pyright` plus `uv run pytest tests/plugin/`, `uv run mkdocs build --strict`
and `make test-e2e`; only `make check` was reported failed.

```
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
```

Verdict: 21 findings
Tests: 574 passed, 0 failed, 0 skipped (suite run this cycle)
