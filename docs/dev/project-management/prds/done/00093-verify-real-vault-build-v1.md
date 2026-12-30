---
eligibility: /usr/bin/false
default_model: opus
model_tier_rationale: Attended only; private data, Docker, a memory cap and production pins. The eligibility command keeps the loop from ever picking it.
---

# Verify the BIM vault build with the candidate pair, then pin the HelmRelease

## Problem

BIM must build through mkdocs-git-sync before the 0.7.0 rollout. The spike (`docs/dev/project-management/spikes/real-vault-build/SPEC.md`, local branch `spike/real-vault-build` at commit `8fbe289`) showed that the vault builds only with the plugin fixes (PRD 00035) and the sync-builder stall fix (buvis/container-images) together, under a 512 MiB cap. That proof needs a private vault checkout, Docker and published artifacts, so no unattended loop can run it. This PRD is the attended part of the old PRD 00091 (split on 2026-12-10). It runs by hand, in two parts around the release in PRD 00094.

## Solution

Part 1, before the stable release: build the candidate plugin wheel, take the candidate sync image, and run a local verifier against an explicit BIM snapshot in Docker, offline, at 512 MiB with swap disabled. A missing input or a failed check blocks the stable release. Part 2, after 0.7.0 and the image are published: re-check the BIM HelmRelease in buvis/clusters, move its pins to the verified versions, and render it locally. The existing release and deployment workflows own publication and rollout. Keep every BIM file, path, output and raw log out of this repo and out of public CI; record only aggregate results.

## Requirements

### Must have
- Inputs: a local BIM checkout (`$BIM_CHECKOUT`) at an explicit snapshot ref (`$BIM_SNAPSHOT`), the candidate wheel (`$PLUGIN_WHEEL`), the candidate sync image with the stall fix (`$SYNC_IMAGE`, by digest), and the rendered Helm values.
- The verifier is `dev/bin/verify-bim-build "$BIM_CHECKOUT" "$BIM_SNAPSHOT" "$PLUGIN_WHEEL" "$SYNC_IMAGE"`. It builds through the candidate image's own app builder with 512 MiB RAM, swap disabled and networking disabled, mounts the checkout read-only and writes only to scratch space.
- Pass means: exit 0 before a 10-minute timeout (guess); zero OOM kills in the cgroup; warning and error diagnostics visible at `LOG_LEVEL=warning`; the `.tpl` asset keeps its URL and bytes; its `.tpl.md` companion renders at `.tpl.html`; every other source-to-destination URL matches the previous release's map.
- The HelmRelease edit happens only after its premise re-check passes.

### Nice to have
- Commit the verifier to this repo so the next release can reuse it, with no BIM data in it.

## Implementation

### Module: Verifier
- **Location**: `dev/bin/verify-bim-build`
- **Responsibility**: Run the capped, offline paired build and check the pass conditions above.
- **Exports**: the command line above

### Module: Deployment pin
- **Location**: `cluster-home/operations/gtd/mkdocs-zettelkasten/helmrelease.yaml` in buvis/clusters
- **Responsibility**: Pin the BIM deployment to the verified plugin version and image digest.
- **Exports**: none

### Dependencies
- Verifier: Depends on PRDs 00035 and 00036 (done) and the sync-builder stall fix in buvis/container-images (merged, image built)
- Deployment pin: Depends on [Verifier] and on the stable release in PRD 00094

## Tasks

### Phase 0: Foundation
- [x] Check the preconditions - Acceptance: PRDs 00035 and 00036 are in `prds/done/`; the container-images stall fix is merged and `$SYNC_IMAGE` names its digest; `$BIM_CHECKOUT` is at `$BIM_SNAPSHOT` (`git -C "$BIM_CHECKOUT" rev-parse HEAD` prints the snapshot ref).
- [x] Build the candidate wheel from `master` - Acceptance: `uv build --wheel` writes one `dist/mkdocs_zettelkasten-*.whl`, and `$PLUGIN_WHEEL` points at it.
- [x] Write or update the verifier and run it on the candidate pair (depends on: the two tasks above) - Acceptance: `dev/bin/verify-bim-build "$BIM_CHECKOUT" "$BIM_SNAPSHOT" "$PLUGIN_WHEEL" "$SYNC_IMAGE"` exits 0 and prints the exit status, peak memory, OOM count, page count and the URL-map result. Paste only those aggregates into this PRD before the stable release.

Phase 0 result (2026-12-28): PASS.

- Candidate pair: wheel `0.6.2.dev623` (`master` at `2ddbfe7`), image `sha256:0be1ebfbfd9c601de0db9f83551fdcfcb8c3a3ba2435cb076964748bc624c1f4`.
- BIM snapshot: `b995eba8e64201a584fd17407e1f14a81ae0fbbe`.
- Exit status 0 in 201 s. Peak memory 427622400 bytes of 536870912, swap 0, OOM kills 0. Two earlier runs of the same pair peaked at 377917440 and 384356352 bytes.
- At `LOG_LEVEL=warning`: 4770 warning lines, 644 error lines (none stops the build). HTML pages: 2541.
- URL map: 2559 sources, 1 changed (the `.tpl.md` companion), its asset kept byte for byte, 0 missing, 0 added, 0 unwritten.
- The previous release's map is MkDocs' own map under the same config: 0.6.1 does not rewrite source URLs and cannot build the vault.
- The verifier mounts a clone of the snapshot read-only, not the checkout, so untracked files stay out.

### Phase 1: Core
- [x] Re-check the HelmRelease premise after the stable release and the image are published (depends on: Phase 0 and the stable release in PRD 00094) - Acceptance: the HelmRelease still owns the BIM deployment and its repository and requirements are the pins being promoted. If the premise changed, skip the pin edit and report it.
- [x] Pin and render the HelmRelease in buvis/clusters (depends on: the premise re-check) - Acceptance: `helm template` on the proposed values shows the verified image digest, the plugin version that PRD 00094 released, and a memory limit of 512Mi. Commit in buvis/clusters through its own workflow; the deployment workflow owns rollout.

Phase 1 result (2026-12-29): DONE.

- Premise held: `bim` HelmRelease in `gtd` still runs chart `mkdocs-git-sync` 0.3.0 with the pinned image and `requirements`. PyPI serves `mkdocs-zettelkasten` 0.7.0.
- Pinned in buvis/clusters commit `65e31f8b1`: image `buvis/mkdocs-git-sync:v0.6.1@sha256:0be1ebfb...c624c1f4` (the verified digest), `mkdocs-zettelkasten==0.7.0`.
- `helm template` shows both pins and a 512Mi limit.
- The `v0.6.1` tag now points to another index digest (`sha256:212335fb...`). The pin uses the verified digest, which the registry still serves.
- The 0.7.0 wheel itself was not re-run through the verifier; Phase 0 used the candidate build `0.6.2.dev623`.

## Success Criteria

- The verifier passed on the candidate pair before the stable release, and the aggregates are recorded here.
- The BIM HelmRelease pins the verified versions and still renders with a 512Mi limit.
- No BIM note, path or raw log is in this repo or in public CI.
