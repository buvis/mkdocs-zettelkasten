# Evolution roadmap — mkdocs-zettelkasten

This file is the **ordering authority**. PRDs live in `backlog/` numbered so that the
lowest number runs first (matching the `/run-autopilot` backlog drain). No PRD depends on
a higher-numbered one — verified below.

Source: `dev/local/evolution-findings.md` (2026-07-09).

## The shape of the plan

You lost confidence and stalled the release. The fastest cure is not "fix everything" —
it's **restore the loop, prove safety, ship, then improve at leisure.** So the release is
sequenced right after 00040, *before* the leverage refactors, not after them.

```
P0  restore loop     00010  ──►  the one thing blocking you today
P1  correctness      00020, 00030, 00035  ──►  fail loud, prove rebuild safety, fix the BIM vault crashes
docs                 00040  ──►  README fixes before the release
SHIP (attended)      hold/00093 Phase 0 ──► hold/00094 ──► hold/00093 Phase 1  ──►  verify, release, pin
P2  leverage         00050 ──► 00060, 00070  ──►  finish the Zettel seam (root-cause fix)
P3  simplify         00080
hygiene              00090, 00092
```

**Minimum path to a release you trust: 00010 → 00030 → 00035 → 00040, then the attended
00093 Phase 0 and 00094.** 00020 is cheap insurance worth doing first. Everything from 00050
down is post-release growth investment and can be drained whenever.

The release and the BIM verification sit in `prds/hold/` with `eligibility: /usr/bin/false`,
so the loop never picks them; a human runs them (split from the old 00040 and 00091 on
2026-12-10).

## Execution order

| # | Phase | PRD | Addresses | Depends on | Session size |
|---|-------|-----|-----------|------------|--------------|
| 00010 | P0 | ✅ DONE 2026-07-10 (commit 6de4071) — Restore the local test/dev loop | Finding #1 | — | XS (1 line + guard) |
| 00020 | P1 | Make relationship resolution fail loud | Findings #6, #8 | — | S |
| 00030 | P1 | Prove rebuild safety with regression tests | Finding #7 | — | S–M |
| 00035 | P1 | Fix the plugin crashes that block the BIM vault build | Spike `real-vault-build` | — | M |
| 00040 | docs | Fix the README docs drift | Finding #12 | — | XS |
| 00050 | P2 | Extract the Zettel parser from the entity | Finding #2 | — | M (root-cause) |
| 00060 | P2 | Adopt the composition; delete the facade | Finding #3 | 00050 | M |
| 00070 | P2 | Make ZettelkastenConfig the single config source | Findings #4, #5 | 00050 | M |
| 00080 | P3 | Extract the add-file-to-build helper | Finding #9 | — | S |
| 00090 | Hygiene | Type-clean the test suite | Finding #10 | — | S |
| 00092 | Hygiene | Replace the MagicMock zettel helper with a real-Zettel test factory | Finding #10 | 00060 | M |
| hold/00093 | SHIP (attended) | Verify the BIM vault build, then pin the HelmRelease | Spike `real-vault-build` | 00035; Phase 1 also 00094 | S |
| hold/00094 | SHIP (attended) | Cut the 0.7.0 release | Findings #11, #12 | 00030, 00035, 00040, 00093 Phase 0 | S |

Dependency sanity: 00060→00050 (lower ✓), 00070→00050 (lower ✓), 00092→00060 (lower ✓),
00094→00030,00035,00040 (lower ✓), 00094→00093 Phase 0 (lower ✓). The one forward edge,
00093 Phase 1→00094, is inside the attended pair and is run by hand in that order. The
hold PRDs never enter the loop, so the refactors from 00050 down do not wait for them.

## Downstream impact

There are **no external downstream consumers** — a scan of the `buvis` org found no repo
that depends on this theme/plugin, and no local checkout consumes it. The only downstreams
are (a) the in-repo dogfood docs site (`docs/`, deployed to GitHub Pages) and (b) PyPI end
users on the next release. Per-PRD downstream notes reflect that: most changes are
internal; only 00035 (vault fixes), 00094 (release) and 00070 (config surface) are
user-visible.

## Guardrails produced alongside this roadmap

- `CLAUDE.md` (repo root, new): the invariants that would have prevented the worst
  findings — the config source-of-truth rule, the `|safe`-must-escape rule, the fail-loud
  resolution rule, and the "generated pages go to `.build/`, never `docs/`" rule.
- `dev/local/deletion-ledger.md`: the LOC each refactor PRD removes.
