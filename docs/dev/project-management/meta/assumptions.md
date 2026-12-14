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
