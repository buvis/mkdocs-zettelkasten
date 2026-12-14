# Assumptions ledger (PRD 00035)

## 1: Characterize date-ID rejection and ordinary Markdown output for invalid notes
- Tess: the full-build fixture needs two extra valid notes (beyond the invalid ones) so backlinks/mentions have something non-trivial to materialize onto.
- Tess: `use_directory_urls: false` produces `<name>.html` output paths for fixture pages (not `<name>/index.html`).
- Tess: `validation.html` lists invalid files as plain path-based entries (filename text present in the page), not as a structured table with specific CSS hooks.
- Tess: `LinkRef`/`SuggestionRef`/`SequenceRef` relation objects expose their fields as dict-like keys (`title`, `url`) for assertion purposes.

## 00036: Use MkDocs page URLs for links and exports
### Task 1: Phase 0 - Build routes
- Ivan: `get_relative_url` is imported at module level in `page_links_to_zettels.py`, not inside the branch as the contract snippet shows - the behavior is the same, avoids a local import.
- Ivan: the fixture uses vault-root-relative link paths (e.g. `notes/nested.md#deep-section`), matching the plugin's substring-match convention.
- Ivan: the `site_url` fixture uses a subpath (`https://example.com/sub/`) to exercise the prefix join.
- Ivan: the `url_for` fallback warning is asserted only via its return value, not via `caplog` (the plugin logger sets `propagate=False`).
- Ivan (test-fix pass): real `mkdocs.structure.files.File` objects are an acceptable minimal fake for `files`/`page` in `test_transclusion.py`, matching existing convention elsewhere in the test suite.

### Task 2: Phase 1 - Relationship routes
- Tess: for the root `index.md` in directory-URL mode, MkDocs `File.url` is `./`, not the empty string `_page_url` gives; `_expected` maps `""` to `./` and confirmed `ctx.url_for` returns `./` on the real build.
- Tess: a MOC is set with frontmatter `role: moc`; a sequence parent with `sequence: <parent id>`; unlinked mentions, graph, preview and suggestions are enabled via the `graph_enabled`/`preview_enabled`/`suggestions_enabled` plugin options.
- Tess: the exporters take `url_for` as the 4th positional argument (graph) and the 2nd positional argument (preview); a `url_for` failure propagates unchanged (no fallback) - the brief's "surface errors" rule read as applying here too.
- Ivan: `materialize_backlinks` keeps its existing `file_suffix` parameter (needed for snippet lookup) and adds `url_for` as a new 4th argument, rather than dropping `file_suffix` as the design doc's 3-arg signature literally shows; `materialize_sequences`/`materialize_unlinked_mentions`/`materialize_suggestions` drop `file_suffix` entirely as specified.
- Ivan: `ctx.url_for` (built in task 1) is already populated when `RelationshipMaterializer.materialize_all` and the graph/preview/suggestion feature `compute()`/`export()` calls run.
- Orchestrator: three pre-existing unit test files outside task 2's listed file set (`test_relationship_materializer.py`, `test_graph_exporter.py`, `test_preview_exporter.py`, plus `test_service_chains.py`) called the old `file_suffix`-based signatures and broke as a direct, unavoidable consequence of this task's Contract-mandated API change; updated their call sites to pass an equivalent `url_for` lambda so the full suite stays green, since this repo's pre-commit hook always runs the full suite and blocks a separate red-state test commit.

## 00050: Extract the Zettel parser from the entity
### Task 2: Add the <script> escaping test
- Tess: used a wiki link (`[[20240101000000|some title]]`) rather than a markdown link for the escaping test, since the link type was unspecified and wiki links are simplest to key `link_snippets` by.
- Tess: the paragraph splitter merges the `# Title` heading line into the same paragraph as the following content line (no blank line between them); built the expected prefix as `"# Title " + prefix_raw` to match - confirmed correct by the test passing.

### Task 3: Move parsing staticmethods into ZettelParser and retarget GitUtil patches
- Ivan: removed the `datetime as dt` import from the trimmed entity file because nothing left in it uses that import; the task's drop list did not name it.
- Ivan: wrapped a renamed call in parentheses in `build_meta` because the line went past the length limit after renaming - a format-only change.
- Ivan (style-gate fix): the per-function line limit is 50 lines (not stated in the task); split `build_meta` to 46 lines via two new private helpers.
- Ivan (style-gate fix): passing config fields via `**dict` unpacking is equivalent to explicit keyword arguments, since `ZettelMeta` receives the same keyword names and values either way.

## 00080: Extract add-file helper
### Task 2: Add the build-output helper module and its tests
- Ivan: typed `ctx`/`config` in `export_json` as `Any` instead of `PipelineContext`/`MkDocsConfig` - could not resolve the exact import without reading `pipeline_context.py`, which was outside his file allowlist for this task; functionally equivalent.

### Task 3: Replace the five copies with the helper and move export_json
- Ivan: `add_generated_file_to_build` returns the appended File - the contract implies this through `new_file.src_path`, and tests pass.
- Ivan: no change was needed to `tests/plugin/test_pipeline_context.py` - it has no `export_json` tests and no `url_for` tests, only 6 dataclass-default tests.
- Ivan: import placement follows isort order (utils after services, `build_output` first among utils) - the contract named the line but not its position.

## 00090: Type-clean the test suite
### Task 1: Fix the 19 files with pyright test-type errors
- Ivan: `test_prev_next_page.py` needed no direct edit - Pattern A (widening `_make_zettel_mock`'s `path` param in `conftest.py`) was confirmed by pyright to clear all of that file's errors on its own, exactly as the design doc stated.
- Ivan: in `tests/e2e/test_transclusion.py`, the actual pyright error at line 42 was `TARGET_ID in header_link.get_attribute("href")` (not the `page.heading_id` example given literally in the dispatch text) - applied Pattern H's local-variable-then-assert shape to the real error pyright reported, since the dispatch itself said to re-measure and fix whatever pyright reports.
- Ivan: `tests/plugin/test_page_urls.py` line 428's `relationship_site` fixture (not literally named `relationship_ctx`) is the fixture Pattern G describes by line number; added the optional `assert` there anyway for runtime clarity, even though not required for pyright.
- Ivan (style-gate fix): the 50-line-per-function limit is the project's documented convention (no explicit threshold given in the dispatch); split the 86-line `_make_zettel_mock` into three helpers, keeping its public signature, parameter order and defaults unchanged since no test or task text asked to change the interface.
