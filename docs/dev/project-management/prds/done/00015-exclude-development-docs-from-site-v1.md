---
default_model: sonnet
model_tier_rationale: This is a site config change with observable build output and search assertions.
---

# Keep development records out of the documentation site

## Problem

The docs workflow uploads the entire MkDocs output. Omitting `docs/dev/` from
navigation still renders those pages and adds them to site search.

## Solution

Exclude `/dev/` in the repository's `mkdocs.yml`. Keep source documents tracked
and leave the plugin's behavior for other vaults unchanged.

### Deviation (recorded 2026-12-13)

Commit 9d26a87 also changed `ZettelkastenPlugin.on_files`, for every vault: the
plugin hides `exclude_docs` files from its own services. `exclude_docs` alone left
dev paths in `validation.html` and in the search index. The first version removed
those files from the shared MkDocs `Files` collection for good. That broke MkDocs
link validation, which looks excluded files up (`Page` logs a link to an excluded
file at INFO, and a missing one as a warning). The plugin now removes them only
while its services run, then puts them back. Hold stub 00095 is closed.

## Requirements

### Must have
- No page from `docs/dev/` renders or appears in the demo search index.
- The install guide and a feature page still render and appear in search.

### Nice to have
- None.

## Implementation

### Module: Demo configuration
- **Location**: `mkdocs.yml`, `tests/e2e/test_public_docs_scope.py`
- **Responsibility**: Apply and verify the site exclusion using the default build fixture.
- **Exports**: Existing public documentation site.

### Dependencies
- Demo configuration: No dependencies.

## Tasks

### Phase 0: Site scope
- [ ] Exclude the development subtree and add a real build regression - Acceptance: `uv run pytest tests/e2e/test_public_docs_scope.py` fails before the config edit and passes after it. Assert the output lacks a `dev/` subtree and no search location starts with `dev/`. Assert the install guide and one feature page are present in both output and search.

## Success Criteria

- `uv run mkdocs build --strict` and the named regression pass.
- Git still tracks the development records.
