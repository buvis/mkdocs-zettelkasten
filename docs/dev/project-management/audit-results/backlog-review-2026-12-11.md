# Backlog review - mkdocs-zettelkasten - 2026-12-11

Verdict: GO for unattended planning. Zero open Blocking findings.
The release and deployment remain attended work in `hold/`.

## Map

| PRD | Template | Subsystem | PRD dependencies | Verdict |
|---|---|---|---|---|
| 00015 | Minimal | Demo output scope | None | READY |
| 00020 | Minimal | Feature and wiki link resolution | None | READY |
| 00030 | Minimal | Rebuild regression tests | None | READY |
| 00035 | Standard | Vault parsing, wiki links and output collisions | None | READY |
| 00036 | Minimal | Page and relationship URLs | 00035 | READY |
| 00040 | Minimal | README and quick-start docs | None | READY |
| 00050 | Standard | Zettel parser | None | READY |
| 00055 | Minimal | Frontmatter types and tags | 00035, 00050 | READY |
| 00060 | Standard | Zettel composition | 00050 | READY |
| 00070 | Standard | Plugin config | 00050 | READY |
| 00080 | Minimal | Generated-build files | None | READY |
| 00090 | Minimal | Test typing and gates | None | READY |
| 00092 | Minimal | Test factory | 00060, 00090 | READY |

00010 is done. 00093 and 00094 remain on hold. The `wip/` and
`discovery/` directories are absent. Sequence numbers are unique.

## Findings and decisions applied

| Lens and evidence | Disposition |
|---|---|
| A/B, 00050 Core tasks required tests to pass after removing their GitUtil patch target and before retargeting patches. | Blocking. Move the code and retarget patches in one task. Preserve the existing constructor signature through delegation and measure relocation from the captured baseline. |
| B/C, 00070 Generate scheme described the wrong timezone precedence and compared only the validator wrapper type. | Blocking. Pin environment-first precedence, test both inputs together, and check scalar validators and log-level choices. Keep raw reads at config hydration. |
| C/E, 00035 Phase 2 promised inbound navigation while relationship consumers still synthesize directory URLs. | Blocking. Gate 00035 on a valid colliding note, both ordinary inbound link forms, unchanged routes and a clear error for double occupancy. Require 00036 before the candidate pair and release. |
| C/D, 00092 Must have simultaneously required all 15 files to stop using the mock and allowed exceptions. `tests/plugin/services/test_tags_service.py:178-184` assigns raw metadata, which 00060 makes read-only. | Blocking. Move metadata and path normalization into factory setup, allow documented exceptions where needed, and name 00090 as a dependency for unscoped pyright. |
| B/D, 00020 Phase 1 relies on logging that does not propagate to root. | Capture warnings at the store logger. Include the required changelog entry in the fix commit. |
| B/D, 00030 Must have did not specify fresh config, files and pages or populated relations. | Exercise two build cycles around one plugin with fresh inputs, explicit wiki aliases and immutable nonempty snapshots. |
| C/D, 00035 Phase 0 owns behavior the parser already provides. The alias test could miss an explicit alias equal to the target. | Keep an invalid-note characterization through the normal build and pin the explicit alias case. Include changelog entries when behavior changes. |
| D/H, 00040 Problem cites a missing local directory as the replacement. The quick start and release guide also disagree with the shipped config and release flow. | Expand the docs-only scope to both public guides. Check the sample with locked MkDocs. |
| C/D, 00060 Core updates mock setup but existing tests use real zettels and removed properties. | Migrate both in the same phase. Compare the template against the captured baseline ref. |
| D/E, 00080 Must have assumes tags has a setup guard and forbids unrelated File construction. | Preserve existing guards and gate the one constructor for generated files only. |
| D, 00090 Must have ties type-gate edits to literal line numbers. | Match the gate commands by content. Remeasure the test errors as the PRD directs. |
| G/H, the demo outputs development records and malformed optional YAML values can abort other stages. | Keep 00015 and 00055 as distinct sessions. Add 00015 to the attended release preflight. |

## Sizing, order and model tiers

The review used the live create-prd templates and installed plan-tasks 0.10.0,
steps 4 through 4.7. The 13 backlog PRDs span 45 to 157 lines. Every task has
an acceptance clause. A rough full-PRD bound using identified existing paths
plus twice the PRD text came to about 56K to 88K tokens, below the 150K task
threshold. Actual task estimates and Qwen eligibility belong to planning.

Keep the existing model floors. No explicit lane overrides were added.
Keep 00050, 00055, 00060 and 00070 in dependency order. A vault source can be
tested with synthetic files in every backlog PRD. The real BIM verification,
release and deployment steps stay in hold. No splits, merges or renumbers.

## End state

After the batch, the demo excludes development pages, build failures produce
clear diagnostics, malformed inputs stay bounded, and relationship views
follow actual page routes. Maintainers get parser and config seams with
test coverage and a type gate for the full suite. The sync image and attended
release and deployment still need their own verification.

## Verification

Three read-only auditors split manual grounding across the original 10 PRDs.
The brush pass reviewed all eight lenses and grounded the three new PRDs
inline. Citation and grounding scans found zero active PRD findings. The
grounding tool expects directories to exist, so the scan used `backlog/` and
`hold/`; there was no `wip/` to scan. No autopilot plan or implementation ran.
