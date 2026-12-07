---
default_model: opus
model_tier_rationale: Preserve existing URL and rendering behavior across repos and verify subprocess output under backpressure.
---

# Build and publish the BIM vault

## Overview

### Problem Statement

BIM must build through mkdocs-git-sync before the 0.7.0 rollout. The spike reproduced two plugin crashes, an output path collision, and a sync wrapper stall. With both plugin fixes, one URL fallback, and continuous output draining, the local Linux ARM64 build produced 2,497 HTML files under a 512 MiB cap. The run through the modified wrapper peaked at 324 MiB.

Spike reference is `docs/dev/project-management/spikes/real-vault-build/SPEC.md` on local branch `spike/real-vault-build` at commit `8fbe289`. Rebuild the changes from the contract below. The private BIM snapshot is an opt-in acceptance input. Keep its files, paths, output, and raw logs out of the repo and public CI.

### Target Users

Maintainers who deploy an existing vault with mkdocs-git-sync, and readers who depend on the site's existing URLs.

### Success Metrics

- Named regressions below pass on synthetic Markdown and subprocess fixtures.
- The candidate wheel builds the spike's BIM snapshot through the candidate image's own builder. Docker runs offline at 512 MiB with swap disabled. The run exits 0 before its 10-minute timeout (guess) and the cgroup records zero OOM kills. The build remains successful with the snapshot's existing diagnostic messages.
- The `.tpl` asset keeps its URL and bytes. Its `.tpl.md` companion renders at `.tpl.html`. Compare the destination maps and require every other URL to match.

## Functional Decomposition

### Capability: Vault compatibility

#### Feature: Recover from invalid zettel IDs and preserve Markdown pages
- **Description** · Keep the existing parse-and-skip behavior through a full build.
- **Inputs** · A valid zettel, a page without an ID, and a note whose unquoted date ID loads as a YAML date.
- **Outputs** · A zettel collection with only the valid note, a validation entry with the malformed note's path, and HTML pages for all three inputs.
- **Behavior** · Exclude invalid notes from zettel features and keep them available as ordinary Markdown pages. Preserve path-based validation diagnostics. Keep the existing format error boundary in `mkdocs_zettelkasten/plugin/services/zettel_parser.py:26-45`. Unexpected runtime exceptions still fail the build.

#### Feature: Handle code fences and unaliased wiki links
- **Description** · Preserve paragraph pairing during mention searches and assign link labels that can be rendered.
- **Inputs** · A fenced block with whitespace-only lines, plain text after the fence, and wiki links with or without aliases.
- **Outputs** · A mention snippet from the matching prose paragraph and the expected wiki link label and URL.
- **Behavior** · Preserve whitespace and line boundaries in fenced text before splitting paragraphs. Retain strict pairing and HTML escaping. For an absent wiki alias, use the target title when resolved to a zettel and the target text otherwise. Preserve explicit labels and current resolution rules. See `mkdocs_zettelkasten/plugin/services/unlinked_mention_service.py:56-74` and `mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:38-63`.

#### Feature: Avoid a static asset and note output collision
- **Description** · Preserve the original asset and render the colliding note at a distinct URL.
- **Inputs** · Included MkDocs files with directory URLs enabled, including a static file that occupies the proposed parent directory of a note's index page.
- **Outputs** · The original asset route, a flat HTML route for the note, and the original routes for all other pages.
- **Behavior** · Resolve the collision before zettel features or MkDocs navigation consume URLs. For the colliding note only, use MkDocs' per-file flat URL mode. Keep the source URI stable so links to the note follow the new URL. If the flat destination is also occupied, report the conflicting paths and preserve the build failure (guess).

### Capability: Sync builder and rollout verification

#### Feature: Stream child output without a pipe stall
- **Description** · Let the shipped builder finish even when MkDocs emits more output than a pipe can hold.
- **Inputs** · The existing MkDocs configuration path and a command that emits output on both streams.
- **Outputs** · Streaming diagnostics visible at the deployed warning log level, and the original success or failure status.
- **Behavior** · Let the child inherit stdout and stderr. Keep the missing-config error and propagate nonzero child exits through the existing exception contract. The container logger must show warning and error diagnostics when `LOG_LEVEL=warning`.

#### Feature: Verify both candidates together
- **Description** · Prove the paired artifacts meet the BIM deployment's limit before release promotion.
- **Inputs** · Local BIM checkout and explicit spike snapshot ref, candidate plugin wheel, candidate sync image, and rendered Helm values.
- **Outputs** · Exit status, cgroup memory measurements, and path and asset assertions. Record only aggregate results.
- **Behavior** · Build via the candidate image's app builder, with 512 MiB RAM, swap disabled, and networking disabled while the private checkout is mounted. Scope build writes to scratch space. A missing input or failed assertion blocks release promotion. Keep the existing 0.7.0 release workflow responsible for tagging and publication.

## Structural Decomposition

### Repository Structure

```text
mkdocs-zettelkasten/
├── mkdocs_zettelkasten/plugin/
│   ├── adapters/page_links_to_zettels.py
│   ├── services/unlinked_mention_service.py
│   └── plugin.py
├── tests/plugin/
│   ├── adapters/test_page_links_to_zettels.py
│   ├── services/test_unlinked_mention_service.py
│   └── test_vault_compatibility.py
├── dev/bin/verify-bim-build
└── CHANGELOG.md
container-images/
└── apps/mkdocs-git-sync/
    ├── container-files/syncer/mkdocs/builder.py
    ├── container-files/syncer/tests/test_builder.py
    └── CHANGELOG.md
clusters/
└── cluster-home/operations/gtd/mkdocs-zettelkasten/helmrelease.yaml
```

### Module: Plugin and regression fixtures
- **Maps to capability** · Vault compatibility
- **Responsibility** · Preserve page rendering, note lookup, and build-time diagnostics across the three failure cases.
- **Exports** · Existing MkDocs plugin hooks and validation report.
- New symbols: `test_vault_compatibility.py`

### Module: Sync builder
- **Maps to capability** · Sync builder and rollout verification
- **Responsibility** · Run MkDocs to completion and preserve its diagnostics and failure status.
- **Exports** · Existing builder entry point. The change belongs to buvis/container-images and has its own repo-local checks.

### Module: Verification and rollout
- **Maps to capability** · Sync builder and rollout verification
- **Responsibility** · Exercise the candidate artifacts together and keep the deployment pins aligned with the verified versions.
- **Exports** · The verification command and local Helm validation. The HelmRelease belongs to buvis/clusters.
- New symbols: `verify-bim-build`

## Dependency Graph

### Foundation Layer (Phase 0)
- **Plugin and regression fixtures** · No dependency on sync builder or cluster configuration.

### Core Layer (Phase 1)
- **Sync builder** · No code dependency on the plugin. Uses normal MkDocs CLI behavior and produces the image needed for integration.

### Integration Layer (Phase 2)
- **Verification and rollout** · Depends on [Plugin and regression fixtures, Sync builder]. The eventual HelmRelease pin update also depends on the published artifacts.

## Implementation Phases

### Phase 0: Foundation

**Goal** · Build the synthetic vault under normal MkDocs entry points.

**Tasks**:
- [ ] Preserve date-ID rejection, diagnostics, and ordinary Markdown output for invalid notes (no deps) - Acceptance: `uv run pytest tests/plugin/test_vault_compatibility.py -k invalid_zettel_renders_as_markdown`. Assert that the page and its path-based validation entry exist and that it is absent from zettel relationships.
- [ ] Fix code-fence masking and missing wiki aliases (no deps) - Acceptance: `uv run pytest tests/plugin/services/test_unlinked_mention_service.py -k 'fence_whitespace or snippet_escapes'` and `uv run pytest tests/plugin/adapters/test_page_links_to_zettels.py -k 'wiki_link'`. The new regressions must reproduce the crash or wrong output on the affected baseline.
- [ ] Resolve the asset collision in the plugin's files hook (no deps) - Acceptance: `uv run pytest tests/plugin/test_vault_compatibility.py -k colliding_note`. Build a fixture site. Assert asset bytes, note output and inbound link, the other note's directory URL, and a clear failure if both output routes are occupied.

**Exit Criteria** · The named regressions pass and the plugin's user-visible fixes appear in its changelog.

### Phase 1: Core

**Goal** · Make verbose MkDocs builds finish through the packaged sync builder.

**Tasks**:
- [ ] In container-images, inherit subprocess output and keep child exit propagation. Premise for replacing the current Popen mock tests is that the builder still drains stdout before stderr and the test file still has three builder tests. Recheck both before replacement. If either premise changed, skip replacement and report the drift. (no code deps) - Acceptance: `python -m pytest apps/mkdocs-git-sync/container-files/syncer/tests/test_builder.py`. Add a bounded child-process regression that writes 1 MiB to stderr before its completion marker. Assert stderr is visible at warning level and a nonzero exit is still propagated.

**Exit Criteria** · The subprocess regression passes through the normal builder method, and the image changelog records the stall fix.

### Phase 2: Integration

**Goal** · Verify the candidate pair and prepare the deployment pins.

**Tasks**:
- [ ] Add a local verifier for the exact snapshot ref, wheel and image (depends on: Phases 0 and 1) - Acceptance: `dev/bin/verify-bim-build "$BIM_CHECKOUT" "$BIM_SNAPSHOT" "$PLUGIN_WHEEL" "$SYNC_IMAGE"`. It checks the timeout, output routes, preserved asset bytes, the cgroup limit and OOM counters, and warning visibility with the deployed log level. Keep the snapshot and logs local.
- [ ] Prepare the clusters pin update for the existing BIM HelmRelease (depends on: successful paired build and published artifact availability) - Acceptance: Before editing, recheck that the HelmRelease still owns the BIM deployment and that its repository and requirements are the pins being promoted. If the premise changed, skip the pin edit and report it. Render the proposed values locally with `helm template` and assert that the verified image digest and the plugin version are in use and the limit remains 512 MiB. The existing release and deployment workflows own publication and rollout.

**Exit Criteria** · The capped verifier, `make check`, `make test-e2e`, and `uv run mkdocs build --strict` for the public docs pass. The private vault build uses the deployed non-strict settings. Candidate verification must precede rollout. Retain the spike reference until the implementation lands.

## Test Strategy

### Critical Scenarios
- **Happy path** · A valid note renders with directory URLs and linked zettel metadata.
- **Edge case** · A `.tpl` asset and `.tpl.md` note both render or copy at their required destinations. Plain pages and date-ID notes render without entering the zettel store.
- **Error case** · A child that exits nonzero gives the sync wrapper the same failure status after its diagnostics have streamed.

## Risks

- **Production drift** · Recheck the chart and image pins before preparing promotion. Verify on the deployment architecture and under its memory cap.
- **Private data** · Keep the vault out of Docker build contexts, public CI, and tracked fixtures. Keep raw diagnostic logs local.
- **URL compatibility** · Compare source-to-destination mappings and preserve existing asset bytes. Limit fallback to the verified collision class.
