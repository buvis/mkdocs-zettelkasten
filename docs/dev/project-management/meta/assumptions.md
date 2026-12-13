# Assumptions ledger (PRD 00035)

## 1: Characterize date-ID rejection and ordinary Markdown output for invalid notes
- Tess: the full-build fixture needs two extra valid notes (beyond the invalid ones) so backlinks/mentions have something non-trivial to materialize onto.
- Tess: `use_directory_urls: false` produces `<name>.html` output paths for fixture pages (not `<name>/index.html`).
- Tess: `validation.html` lists invalid files as plain path-based entries (filename text present in the page), not as a structured table with specific CSS hooks.
- Tess: `LinkRef`/`SuggestionRef`/`SequenceRef` relation objects expose their fields as dict-like keys (`title`, `url`) for assertion purposes.
