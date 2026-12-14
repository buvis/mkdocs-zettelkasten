---
catchup: force
default_model: sonnet
model_tier_rationale: The parser and tags each have a bounded input contract. Synthetic fixtures exercise those boundaries independently.
---

# Keep malformed frontmatter from breaking vault builds

## Problem

Some YAML values pass loading and fail later during mention scanning, sequence
parsing or tag generation. Tags also process fallback metadata from ordinary
Markdown pages, so parser validation alone leaves a build failure path.

## Solution

Handle malformed optional values where typed note data is created or the tags
index consumes raw metadata. Keep the existing parse result and validation
report for invalid notes.

## Requirements

### Must have
- Wrap PyYAML parse failures in the existing `ZettelFormatError` path. Unexpected runtime failures still stop the build.
- A non-string title or a sequence value that cannot be parsed as an integer enters the existing invalid-note diagnostic path. The file remains available as an ordinary Markdown page.
- In tags, accept only list entries that are nonempty strings. Ignore an unsupported tags value or entry and log the source path and field name. Apply this to both parsed notes and fallback metadata.
- For tag ordering, sort integer years and strings of decimal digits by numeric value. Treat booleans and all other year values like an absent year, with the current default ordering key of 5000.

### Nice to have
- None.

## Implementation

### Module: Zettel parser
- **Location**: `mkdocs_zettelkasten/plugin/services/zettel_parser.py`, `tests/plugin/services/test_zettel_parser.py`
- **Responsibility**: Reject malformed note values at the parse boundary.
- **Exports**: Existing parser interface.

### Module: Tag inputs
- **Location**: `mkdocs_zettelkasten/plugin/services/tags_service.py`, `tests/plugin/services/test_tags_service.py`, `tests/plugin/test_vault_compatibility.py`, `CHANGELOG.md`
- **Responsibility**: Preserve tag generation for mixed vaults.
- **Exports**: Existing tag data and page.

### Dependencies
- Zettel parser: Depends on PRD 00050 for the parser location.
- Tag inputs: Depends on PRD 00035 for the vault build fixture.

## Tasks

### Phase 0: Parser boundary
- [ ] Handle malformed YAML and typed note fields - Acceptance: `uv run pytest tests/plugin/services/test_zettel_parser.py -k malformed_frontmatter` passes after failing against the baseline. Verify YAML parse errors and numeric titles or nonnumeric sequence values enter the invalid-file result with a path, while a valid note parses unchanged.

### Phase 1: Tags and integration
- [ ] Keep tag indexing and page rendering working with mixed metadata - Acceptance: `uv run pytest tests/plugin/services/test_tags_service.py tests/plugin/test_vault_compatibility.py -k malformed_frontmatter` passes after failing against the baseline. Assert the tag map for mixed years, scalar tags and mixed tag lists, and assert a full build keeps every ordinary page while reporting invalid notes. Add a Fixed entry to `CHANGELOG.md` in the fix commit.

## Success Criteria

- `make check`, `make test-e2e` and `uv run mkdocs build --strict` pass.
