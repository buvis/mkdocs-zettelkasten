---
catchup: force
default_model: opus
model_tier_rationale: Link and JSON output are public contracts. The change spans render entry points and must preserve working URLs.
---

# Use MkDocs page URLs for links and exports

## Problem

Inline links concatenate the optional site URL with a MkDocs file URL. An unset
site URL can stop an otherwise valid build. Relationship links and several JSON
exports rebuild URLs from source paths and assume directory URLs. The assumption
also breaks a note that gets a flat destination under PRD 00035.

## Solution

Use the destination URL assigned by MkDocs for each resolved page. Preserve
existing resolution rules and working rendered links.

## Requirements

### Must have

- Read each route from `File.url` after the files hook applies the 00035 collision fallback.
- Inline links and transclusion headers preserve correct absolute URLs when configured and resolve relative to the containing page when `site_url` is absent.
- Backlinks, mentions, MOC parents, sequences, suggestions, graph and preview use the destination for each resolved file. Graph and preview JSON keep site-relative URL fields and preserve their existing shape.
- Preserve URL fragments and explicit link labels. Escape transclusion header text and attributes at the HTML boundary.
- Keep target selection unchanged. Resolver unification is inventoried in the evolution roadmap.

### Nice to have

- None.

## Implementation

### Module: Build URL lookup
- **Location**: `mkdocs_zettelkasten/plugin/plugin.py`, `mkdocs_zettelkasten/plugin/pipeline_context.py`
- **Responsibility**: Make source-to-destination URL lookup available per build.
- **Exports**: Existing plugin hooks.

### Module: Page rendering
- **Location**: `mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py`, `mkdocs_zettelkasten/plugin/adapters/transclusion.py`, `mkdocs_zettelkasten/plugin/services/page_transformer.py`, `mkdocs_zettelkasten/themes/zettelkasten/content.html`
- **Responsibility**: Render navigable links using resolved destinations.
- **Exports**: Existing HTML output fields.

### Module: Relationship output
- **Location**: `mkdocs_zettelkasten/plugin/services/relationship_materializer.py`, `mkdocs_zettelkasten/plugin/services/graph_exporter.py`, `mkdocs_zettelkasten/plugin/services/preview_exporter.py`, `mkdocs_zettelkasten/plugin/features/graph_feature.py`, `mkdocs_zettelkasten/plugin/features/preview_feature.py`, `mkdocs_zettelkasten/plugin/features/suggestion_feature.py`
- **Responsibility**: Share the lookup across relationship consumers.
- **Exports**: Existing relationship lists and JSON schema.

### Module: Regression contract
- **Location**: `tests/plugin/test_page_urls.py`, `CHANGELOG.md`
- **Responsibility**: Test real MkDocs builds with synthetic notes and record the fix.
- **Exports**: None.

### Dependencies
- Build URL lookup: PRD 00035 must assign the final per-file routes first.
- Page rendering and Relationship output: Depend on Build URL lookup.
- Regression contract: Covers both consumers.

## Tasks

### Phase 0: Build routes
- [ ] Use resolved MkDocs URLs for inline links and embed headers - Acceptance: `uv run pytest tests/plugin/test_page_urls.py -k page_rendering` passes after failing on the old behavior. Test nested notes and index pages with directory URLs on and off, a link fragment, and builds with and without a canonical site URL. Each effective link reaches the intended page and the embed header escapes HTML.

### Phase 1: Relationship routes
- [ ] Use the same destinations for relationship links and exported records (depends on: Phase 0) - Acceptance: `uv run pytest tests/plugin/test_page_urls.py -k relationship_routes` passes after failing on the old behavior. A note sent to a flat URL by 00035 has a working backlink to it, and the graph, preview and suggestion JSON identify that route. Cover all relationship URL fields with the synthetic fixture and verify an unrelated directory URL stays the same. Add a Fixed entry to `CHANGELOG.md` in the fix commit.

## Success Criteria

- Tests exercise both new failure paths through normal MkDocs builds.
- `make check`, `make test-e2e` and `uv run mkdocs build --strict` pass.
