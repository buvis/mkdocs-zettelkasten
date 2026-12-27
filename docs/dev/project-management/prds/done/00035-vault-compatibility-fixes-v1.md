---
default_model: opus
model_tier_rationale: The URL fallback and the fence fix must preserve existing URLs, snippets and escaping for every other page.
---

# Fix the plugin crashes that block the BIM vault build

## Overview

### Problem Statement

BIM must build through mkdocs-git-sync before the 0.7.0 rollout. The spike reproduced two plugin crashes, an output path collision, and a sync wrapper stall. With both plugin fixes, one URL fallback, and continuous output draining, the local Linux ARM64 build produced 2,497 HTML files under a 512 MiB cap. The run through the modified wrapper peaked at 324 MiB.

Spike reference is `docs/dev/project-management/spikes/real-vault-build/SPEC.md` on local branch `spike/real-vault-build` at commit `8fbe289`. Rebuild the changes from the contract below. The private BIM snapshot is never an input to this PRD. Keep its files, paths, output, and raw logs out of the repo and public CI.

This PRD carries the plugin fixes only (split from the old PRD 00091 on 2026-12-10). The sync-builder stall fix belongs to buvis/container-images. The paired verification with the private vault and the HelmRelease pin are the attended PRD 00093. The release is the attended PRD 00094, which runs after this one.

### Target Users

Maintainers who deploy an existing vault with mkdocs-git-sync, and readers who depend on the site's existing URLs.

### Success Metrics

- Named regressions below pass on synthetic Markdown fixtures.
- The `.tpl` asset keeps its URL and bytes, and its `.tpl.md` companion renders at `.tpl.html`. The synthetic colliding-note test (Phase 2) gates this PRD. The same check on the BIM vault belongs to PRD 00093.

## Functional Decomposition

### Capability: Vault compatibility
Keep a real vault building when some notes are not valid zettels, use unusual Markdown, or collide with a static file.

#### Feature: Recover from invalid zettel IDs and preserve Markdown pages
- **Description**: Keep the existing parse-and-skip behavior through a full build.
- **Inputs**: A valid zettel, a page without an ID, and a note whose unquoted date ID loads as a YAML date.
- **Outputs**: A zettel collection with only the valid note, a validation entry with the malformed note's path, and HTML pages for all three inputs.
- **Behavior**: Exclude invalid notes from zettel features and keep them available as ordinary Markdown pages. Preserve path-based validation diagnostics. Keep the existing format error boundary: `ZettelParser.parse_files` and its `except ZettelFormatError` clause. Unexpected runtime exceptions still fail the build.

#### Feature: Handle code fences and unaliased wiki links
- **Description**: Preserve paragraph pairing during mention searches and assign link labels that can be rendered.
- **Inputs**: A fenced block with whitespace-only lines, plain text after the fence, and wiki links with or without aliases.
- **Outputs**: A mention snippet from the matching prose paragraph and the expected wiki link label and URL.
- **Behavior**: Preserve whitespace and line boundaries in fenced text before splitting paragraphs. Retain strict pairing and HTML escaping. For an absent wiki alias, use the target title when resolved to a zettel and the target text otherwise. Preserve explicit labels even when the alias equals the target text. Keep the current resolution rules. See `mkdocs_zettelkasten/plugin/services/unlinked_mention_service.py:56-74` and `mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:38-63`.

#### Feature: Avoid a static asset and note output collision
- **Description**: Preserve the original asset and render the colliding note at a distinct URL.
- **Inputs**: Included MkDocs files with directory URLs enabled, including a static file that occupies the proposed parent directory of a note's index page.
- **Outputs**: The original asset route, a flat HTML route for the note, and the original routes for all other pages.
- **Behavior**: Resolve the collision before zettel features or MkDocs navigation consume URLs. For the colliding note only, use MkDocs' per-file flat URL mode. Keep the source URI stable so inbound Markdown and wiki links follow the new URL. PRD 00036 covers relationship links and JSON exports. If the flat destination is already occupied by another included file, stop the build with an error naming both source paths.

## Structural Decomposition

### Repository Structure

```text
mkdocs_zettelkasten/plugin/
├── adapters/page_links_to_zettels.py      # Maps to: Handle code fences and unaliased wiki links
├── services/unlinked_mention_service.py   # Maps to: Handle code fences and unaliased wiki links
├── services/zettel_parser.py              # Maps to: Recover from invalid zettel IDs (boundary kept)
└── plugin.py                              # Maps to: Avoid a static asset and note output collision
CHANGELOG.md
tests/plugin/
├── adapters/test_page_links_to_zettels.py
├── services/test_unlinked_mention_service.py
└── test_vault_compatibility.py
```

### Module: Plugin and regression fixtures
- **Maps to capability**: Vault compatibility
- **Responsibility**: Preserve page rendering, note lookup, and build-time diagnostics across the three failure cases.
- **Exports**:
  - Existing MkDocs plugin hooks and validation report (no new public interface)

## Dependency Graph

### Foundation Layer (Phase 0)
No dependencies - built first.

- **Plugin and regression fixtures**: No dependency on the sync builder or cluster configuration.

### Core Layer (Phase 1)
- Fence and alias fixes are independent of the invalid-note task.

### Integration Layer (Phase 2)
- The collision fix is independent of the earlier tasks.

## Implementation Phases

### Phase 0: Foundation
**Goal**: Invalid notes build as ordinary pages under normal MkDocs entry points.

**Tasks**:
- [ ] Characterize date-ID rejection, diagnostics, and ordinary Markdown output for invalid notes (no deps) - Acceptance: `uv run pytest tests/plugin/test_vault_compatibility.py -k invalid_zettel_renders_as_markdown` passes with the existing parser boundary. Assert that the page and its path-based entry in `validation.html` exist and that it is absent from zettel relationships.

**Exit Criteria**: The invalid-note regression passes.

### Phase 1: Core
**Goal**: Mention search and wiki links survive fenced blocks and missing aliases.

**Tasks**:
- [ ] Fix code-fence masking and missing wiki aliases (no deps) - Acceptance: `uv run pytest tests/plugin/services/test_unlinked_mention_service.py -k 'fence_whitespace or snippet_escapes'` and `uv run pytest tests/plugin/adapters/test_page_links_to_zettels.py -k 'wiki_link'`. The new regressions must reproduce the crash or wrong output on the affected baseline.

**Exit Criteria**: The fence and alias regressions pass, and the snippet-escaping test still passes.

### Phase 2: Integration
**Goal**: A static asset and a note that want the same output path both survive.

**Tasks**:
- [ ] Resolve the asset collision in the plugin's files hook (no deps) - Acceptance: `uv run pytest tests/plugin/test_vault_compatibility.py -k colliding_note`. Build a fixture site with a canonical site URL and a valid colliding zettel. Assert asset bytes, note output, inbound Markdown and wiki links, the other note's directory URL, and a clear failure if both output routes are occupied.

**Exit Criteria**: The named regressions pass, and `make check`, `make test-e2e` and `uv run mkdocs build --strict` for the public docs pass. Each conventional `fix(...)` commit includes a Fixed entry in `CHANGELOG.md`.

## Test Strategy

### Critical Scenarios
- **Happy path**: A valid note renders with directory URLs and linked zettel metadata → Expected: unchanged URL and metadata.
- **Edge case**: A `.tpl` asset and `.tpl.md` note both render or copy at their required destinations. Plain pages and date-ID notes render without entering the zettel store → Expected: every other URL unchanged.
- **Error case**: Both the flat and the directory route of a colliding note are occupied → Expected: the build fails and names the conflicting paths.

## Risks

- **Private data**: Fixtures are synthetic. Never copy a BIM note, path or log into the repo or public CI.
- **URL compatibility**: Compare source-to-destination mappings and preserve existing asset bytes. Limit the fallback to the verified collision class.

## Closure

Closed 2026-12-27 after attended triage. Commit 13fd317 fixes the two findings that survived review cycle 2:
R2 (stub 00098) and R3 (stub 00099). It also closes R1 (weak assert) and R4 (changelog).
`make check` (641 tests), `make test-e2e` and `uv run mkdocs build --strict` passed on that commit.
