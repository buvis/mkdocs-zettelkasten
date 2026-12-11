# Evolution roadmap — mkdocs-zettelkasten

This file is the **ordering authority**. PRDs live in `backlog/` numbered so that the
lowest number runs first (matching the `/run-autopilot` backlog drain). No PRD depends on
a higher-numbered one — verified below.

Sources: [July findings](evolution-findings.md) and [December assessment](evolution-assessment-2026-12-11.md).

## The shape of the plan

You lost confidence and stalled the release. The fastest cure is not "fix everything" —
it's **restore the loop, prove safety, ship, then improve at leisure.** So the release is
sequenced right after 00040, *before* the leverage refactors, not after them.

```
P0  restore loop     00010, 00015  ──►  restore local checks and exclude dev output
P1  correctness      00020, 00030, 00035, 00036  ──►  fail loud, prove rebuild safety, fix vault builds and URLs
docs                 00040  ──►  README fixes before the release
SHIP (attended)      hold/00093 Phase 0 ──► hold/00094 ──► hold/00093 Phase 1  ──►  verify, release, pin
P2  leverage         00050 ──► 00055, 00060, 00070  ──►  finish the Zettel seam (root-cause fix)
P3  simplify         00080
hygiene              00090, 00092
```

**Minimum path to a release you trust: 00010 → 00015 → 00030 → 00035 → 00036 → 00040, then the attended
00093 Phase 0 and 00094.** 00020 is cheap insurance worth doing first. Everything from 00050
down is post-release growth investment and can be drained whenever.

The release and the BIM verification sit in `prds/hold/` with `eligibility: /usr/bin/false`,
so the loop never picks them; a human runs them (split from the old 00040 and 00091 on
2026-12-10).

## Execution order

| # | Phase | PRD | Addresses | Depends on | Session size |
|---|-------|-----|-----------|------------|--------------|
| 00010 | P0 | ✅ DONE 2026-07-10 (commit 6de4071) — Restore the local test/dev loop | Finding #1 | — | XS (1 line + guard) |
| 00015 | P0 | Exclude development records from public Pages output | December assessment | None | S |
| 00020 | P1 | Make relationship resolution fail loud | Findings #6, #8 | — | S |
| 00030 | P1 | Prove rebuild safety with regression tests | Finding #7 | — | S–M |
| 00035 | P1 | Fix the plugin crashes that block the BIM vault build | Spike `real-vault-build` | — | M |
| 00036 | P1 | Use MkDocs page URLs for links and exports | December assessment | 00035 | M |
| 00040 | docs | Fix setup, feature defaults and release docs | Finding #12 | — | XS |
| 00050 | P2 | Extract the Zettel parser from the entity | Finding #2 | — | M (root-cause) |
| 00055 | P2 | Validate frontmatter in the parser and tags | December assessment | 00035, 00050 | S |
| 00060 | P2 | Adopt the composition; delete the facade | Finding #3 | 00050 | M |
| 00070 | P2 | Make ZettelkastenConfig the single config source | Findings #4, #5 | 00050 | M |
| 00080 | P3 | Extract the add-file-to-build helper | Finding #9 | — | S |
| 00090 | Hygiene | Type-clean the test suite | Finding #10 | — | S |
| 00092 | Hygiene | Replace the MagicMock zettel helper with a real-Zettel test factory | Finding #10 | 00060, 00090 | M |
| hold/00093 | SHIP (attended) | Verify the BIM vault build, then pin the HelmRelease | Spike `real-vault-build` | 00035, 00036 and the corrected sync image; Phase 1 also 00094 | S |
| hold/00094 | SHIP (attended) | Cut the 0.7.0 release | Findings #11, #12 | 00015, 00030, 00035, 00036, 00040, 00093 Phase 0 | S |

All unattended PRD dependencies point to lower numbers. With 00093 split
into phases, Phase 0 precedes 00094 and Phase 1 follows it. Hold PRDs do not
block parser and maintenance work in the unattended queue.

## Downstream impact

The Pages demo builds from this repo. The BIM deployment in buvis/clusters
consumes the plugin through mkdocs-git-sync from buvis/container-images.
The candidate verification needs a corrected sync image and the 00035/00036
plugin fixes. PyPI users get both fixes through the attended release.

## Guardrails and follow-up

- Root `AGENTS.md` records the build and rendering invariants.
- The [deletion ledger](deletion-ledger.md) tracks infrastructure and code removed.
- The [December roadmap snapshot](evolution-roadmap-2026-12-11.md) records
  inventoried work and what would justify scheduling it.
