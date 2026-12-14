# Decision Audit Log: 00036-use-mkdocs-page-urls-v1

PRD: `00036-use-mkdocs-page-urls-v1.md`
Started: 2026-12-14T01:20:15Z
Completed: 2026-12-14T01:20:15Z
Autonomous: 15  |  Deferred: 0  |  Doubts: 0

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: 00036 needs a HOW design before planning

**Choice**: built a url_by_rel_path map from File.url once in on_files (post-00035-collision-fallback), exposed as ctx.url_for(); inline links emit a source-relative Markdown link so MkDocs own treeprocessor resolves the final URL; transclusion/relationship/graph/preview/suggestion consumers read ctx.url_for directly

**Rationale**: 3 review dispatches (claude, codex, codex-verify), all findings resolved in the doc, 0 open blockers

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: `make lint` (and so the PRD's `make check` success criterion) fails on a file this PRD range adds. The design doc was added by commit 0c90d00, "record build state for 00036", inside the 9cc2f55..HEAD range, so "pre-existing" does not hold. Run `ruff format` on it (or exclude `docs/dev` from the format check) so the gate is green

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: `_resolve_embed` is now 75 lines and `adapt_page_links_to_zettels` is 59 lines (computed). This diff added about 14 and 16 lines to them. Extract the href choice (`site_url` set, `site_url` unset via `url_relative_to`, or no target file) into a small helper such as `_embed_href(target_file, url, site_url, page)`, and lift the new match-resolution branch out of `process_match`. Behaviour stays the same and both fall under 50 lines

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: `PageTransformer.transform` is 77 lines (computed). It was already over the limit and this diff adds 2 more. Fix it only if the rework loop is already open, because the extra lines are two call-site arguments

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: `test_relationship_routes_exporters_handle_empty_store` passes against the pre-change code (fail-first replay). It does pin "empty store never calls `url_for`", but it cannot catch the regression this PRD fixes. The other replay passers are signature-only edits to old tests, which pass by design. Fold the empty-store case into an exporter test that uses a store with real zettels, or accept it as a guard

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: `adapt_page_links_to_zettels` is 59 lines and rebuilds the same suffix-adjusted target for every file. Compute it once per match and move the match callback out of the adapter to meet the 50-line limit.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: The no-`site_url` branch inserts a raw source path into a Markdown link. A selected file with `?` in its name is parsed as a path plus a query, so MkDocs cannot resolve the intended file. Percent-encode the source-relative path before appending the fragment.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: R7: the PRD success criteria also name make test-e2e and uv run mkdocs build --strict, which this cycle's test gate did not cover

**Choice**: routed to verification: queued 'make test-e2e' and 'uv run mkdocs build --strict' in 00036-use-mkdocs-page-urls-v1-checks-1.json; they run in the rework work phase's step-7 verification pass, no task created

**Rationale**: Medium/Low finding whose remedy is a named runnable command; the work phase re-runs these anyway, so a task would duplicate the pass

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: R1: make check fails on the PRD's own design doc, which the build session recorded as a pre-existing finding out of scope

**Choice**: auto-fix: refuted the pre-existing claim and queued the fix as rework

**Rationale**: git log 9cc2f55..HEAD on that path returns commit 0c90d00, so the file entered the tree inside this PRD's own work range; make check is a PRD success criterion, so the gate must be green before the PRD closes

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: R3: test_suggestions_from_shared_tags hedges with an or assertion, raised by three reviewers plus the mechanical shape check

**Choice**: discarded, recorded in the settled-decisions ledger

**Rationale**: the test and its assertion are pre-existing and sit in a file this diff does not touch; all three finders scope it outside the PRD, and rewriting it would breach the surgical-changes rule

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: test_relationship_routes_exporters_handle_empty_store passes against pre-change code and cannot catch the url_for regression

**Choice**: accepted as invariant guard, no change

**Rationale**: the regression is already covered by test_relationship_routes_graph_exporter_uses_passed_url_for and sibling tests using real zettels + custom url_for; this test's sole job is pinning empty-store never-calls-url_for, which it does correctly

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: Cycle 2 converged: no unresolved CRITICAL or HIGH; both cycle-1 queued verification checks (make test-e2e, uv run mkdocs build --strict) run green at HEAD 2efa628

**Choice**: converge and tail-sweep the two multi-voice medium findings (R1 strict-build fixture for a reserved-character filename, R3+R5 remove the _run_core_adapters forwarding wrapper)

**Rationale**: cycle-1 HIGHs R1 (make check red) and R8 (raw ? in no-site_url link) are both fixed and verified; ten remaining findings are single-voice medium/low and were ledgered as discarded

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: Cycle-2 rows R3 (BOB, page_transformer.py:112) and R5 (ALICE, page_transformer.py:107) describe one defect two lines apart, which consolidate_findings.py did not fold

**Choice**: merged R5 into R3 as a two-voice finding and swept it; R5 ledgered as a duplicate, not as single-voice

**Rationale**: discarding both as single-voice would have dropped a defect two reviewers independently raised; the gate's paraphrase match is on issue text plus file

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: The R8 regression test only checks the encoded string, not that MkDocs resolves it. It uses mocked `File` objects and asserts `%3F` is present and `?` is absent. No real strict build, and nothing with a space or non-ASCII name, shows the encoded link reaching the file. I verified the resolution by reading MkDocs source. The earlier finding asked for a strict-build regression, and a fixture file named `a?b.md` in `tests/plugin/test_page_urls.py` would add it.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T01:20:15Z

**Decision**: `_run_core_adapters` only forwards arguments between two single-caller helpers named after step numbers. Call intent-named helpers directly from `transform` and have the second return only the processed Markdown. The adapter order and 50-line limit can both be preserved.

**Choice**: auto-fixed

**Rationale**: fixed by review-close
