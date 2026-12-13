# Assumptions ledger (PRD 00030)

## 1: Add the serve-rebuild idempotency test
- Ivan: `site_url` must be set in the per-cycle config (not mentioned in the design's `_build_config` docstring/example), because `page_links_to_zettels` concatenates it with a page URL unconditionally; used a synthetic `https://example.com/`.
- Ivan: fixture note bodies/frontmatter (exact wording, dates, titles) were chosen freely within the contract's constraints, since the contract only names the required relations, not literal file contents.
