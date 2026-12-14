---
prd: docs/dev/project-management/prds/wip/00036-use-mkdocs-page-urls-v1.md
review: 2
date: 2026-12-14
head_sha: 2efa6281b3ab6f5b67b8a7298719e9ec6682b49f
codex_thread_id: 01a271fb-0cd9-7e02-94e0-4415e51e2c40
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: 0a86fbd9
  carl: a3814174
---

# Review: 00036-use-mkdocs-page-urls-v1

Diff range: `502263e980307493361394c0fe142649f4a6668e..2efa6281b3ab6f5b67b8a7298719e9ec6682b49f`

codex_rung_guard: not fired

## Review Summary

Incremental review (cycle 2) of the rework since cycle 1. Consensus engine: `legacy` (single Alice
subagent). Doubt reviewer: `codex` (Bob, resumed on his cycle-1 thread); Eve not activated. Context
pack: ok. Consolidation ran via `consolidate_findings.py` with `--ledger` and
`--ledger-dismiss BLAKE`.

**The cycle converges.** No CRITICAL and no HIGH finding remains. Every cycle-1 🟠 HIGH is closed:

- **R1 (cycle 1)** — `make check` red on the PRD's own design doc: resolved. `make check` now exits 0
  (ruff lint, `ruff format --check` on 220 files, pyright 0 errors, 575 plugin tests passed).
- **R8 (cycle 1)** — raw `?` in a no-`site_url` inline link: resolved. `_target_url` applies
  `quote(..., safe="/")`, and Alice independently traced MkDocs' `_RelativePathTreeprocessor.path_to_url`
  calling `urlunquote` before resolution, so the encoded link round-trips. The new regression test
  fails against the old code.

The cycle-1 🟡 rows R2, R4, R6 and R17 are also closed (all touched functions are now under 50
lines; `url_with_suffix` is computed once per match in `_resolve_match`).

Twelve findings remain, all 🟡 Medium or ⚪ Low. Medium and Low never block convergence; the
actionable multi-voice ones are swept by the tail sweep.

### Cycle-1 verification checks: both green

Both cycle-1 queued checks were run in the foreground at HEAD during this cycle and recorded in
`00036-use-mkdocs-page-urls-v1-checks-1.json`:

- `make test-e2e` → exit 0, 208 passed, 1 warning, 42.92s.
- `uv run mkdocs build --strict` → exit 0, "Documentation built in 1.16 seconds".

They therefore add no carried-forward finding, and they also settle Bob's R12
("cannot statically verify the browser suite and strict build") as verified rather than open.

### Agent Status

- Alice (consensus, Claude subagent): available. 4 findings (2 🟡, 2 ⚪). All twelve consensus rubric
  rules pass. She ran `make check` and measured function lengths with `ast`.
- Blake (blind lens, PRD-only Claude subagent): available. 5 findings (1 🟡, 4 ⚪); the 🟡 was
  auto-dismissed against the settled ledger. All nineteen blind rubric rules pass. He located the
  code himself again and confirmed the full route contract.
- Bob (doubt lens, codex, resumed thread): available. 5 findings (3 🟡, 2 ⚪) plus the D1-D5 rubric,
  all five pass. He marked consensus rules R1 and R2 fail on evidence he could not execute; the two
  gates behind them were then run green (above).
- Carl (UI/design, gemini via copilot backend): available. **No issues found** — all twelve rubric
  rules pass. He independently ran `make check`, `uv run mkdocs build --strict` and `make test-e2e`
  in his own session and reported none as failed.

### Mechanical checks absorbed

The context file's two mechanical blocks produced **no** `[MECH]` lines this cycle: zero tautological
test shapes among the 11 checked test functions, and the fail-first replay reports 1 touched test
run, 1 failed against base, 0 passed — the new reserved-character regression does pin the change.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [2/4] | 🟡 | The R8 regression test only checks the encoded string, not that MkDocs resolves it. It uses mocked `File` objects and asserts `%3F` is present and `?` is absent. No real strict build, and nothing with a space or non-ASCII name, shows the encoded link reaching the file. I verified the resolution by reading MkDocs source. The earlier finding asked for a strict-build regression, and a fixture file named `a?b.md` in `tests/plugin/test_page_urls.py` would add it. | tests/plugin/adapters/test_page_links_to_zettels.py:148 | 3 | ALICE, BOB |
| R2 | [1/4] | 🟡 | `_lookup_embed_zettel` and `_extract_embed_body` return tuples whose second element means two different things. It is a zettel key on success and warning HTML on failure, and `_extract_embed_body` uses `""` as a sentinel. `_resolve_embed` then carries a variable named `zettel_key_or_warning`. A cleaner shape is to return `Zettel \| str` (a string meaning "warning"), or to return `None` and let the caller build the warning. Behavior would not change. | mkdocs_zettelkasten/plugin/adapters/transclusion.py:140 | 3 | ALICE |
| R3 | [1/4] | 🟡 | `_run_core_adapters` only forwards arguments between two single-caller helpers named after step numbers. Call intent-named helpers directly from `transform` and have the second return only the processed Markdown. The adapter order and 50-line limit can both be preserved. | mkdocs_zettelkasten/plugin/services/page_transformer.py:112 | 5 | BOB, ALICE |
| R4 | [1/4] | 🟡 | Prior R5 remains open. The empty-store exporter test still stands alone, and the earlier replay showed that it passes against the pre-change code. Fold the invariant into a test that also exercises a resolved route. | tests/plugin/test_page_urls.py:638 | 6 | BOB |
| R5 | [1/4] | ⚪ | **Merged into R3 by the decision gate** (same defect, cited two lines apart, so `consolidate_findings.py` did not fold it): `_run_core_adapters` only calls `_run_steps_1_to_3` and then `_run_steps_4_to_6`, so it is needless indirection. `transform` can call the two helpers directly. The step-number names also describe position and not intent. | mkdocs_zettelkasten/plugin/services/page_transformer.py:107 | 5 | ALICE |
| R6 | [1/4] | ⚪ | `_maybe_recurse_embed` takes 11 positional parameters plus one keyword-only parameter. The same context (`zettel_lookup`, `files`, `page`, `site_url`, `file_suffix`) is threaded through `adapt_transclusion`, `_resolve_embed` and `_maybe_recurse_embed`. A small context dataclass would shrink the signatures. This is optional and not a rework blocker. | mkdocs_zettelkasten/plugin/adapters/transclusion.py:114 | 3 | ALICE |
| R7 | [1/4] | ⚪ | Embed header href for a `![[id#section]]` embed carries no fragment, and the embed header never uses the fragment from the link. The spec says to preserve URL fragments, which clearly applies to inline links. Inline links do preserve fragments (page_links_to_zettels.py:55). The embed behaviour is likely unchanged from before, so I count it as a minor gap. | mkdocs_zettelkasten/plugin/adapters/transclusion.py:65 | Phase 0 | BLAKE |
| R8 | [1/4] | ⚪ | Spec lists `content.html` as a rendering module, but it is unchanged. It uses `{{x.url\|url}}` on the now-correct site-relative URLs, so this works. It is a spec/diff mismatch, not a defect. | mkdocs_zettelkasten/themes/zettelkasten/content.html:258 | general | BLAKE |
| R9 | [1/4] | ⚪ | Phase 0 changed more than the PRD named: the adapters and page_transformer were split into helpers (commits 428a00b and 8ad54c9) to meet the 50-line style limit. Behaviour looks preserved, and I found no new options, flags or dependencies. This is low-grade scope drift only. | mkdocs_zettelkasten/plugin/services/page_transformer.py:36 | general | BLAKE |
| R10 | [1/4] | ⚪ | I could not confirm the "failed on old behavior" acceptance claim from the repo. Phase 0 and Phase 1 landed together with their tests, and I did not check out the pre-fix commit. | tests/plugin/test_page_urls.py | general | BLAKE |
| R11 | [1/4] | ⚪ | The transclusion refactor uses the suffix-adjusted lookup key in missing-target and circular-reference warnings. This changes the displayed target from what the author wrote. Add the suffix inside the lookup helper and retain the original target for diagnostics. | mkdocs_zettelkasten/plugin/adapters/transclusion.py:156 | 3 | BOB |
| R12 | [1/4] | ⚪ | Cannot statically verify: the browser suite and public-site strict build on the reviewed revision. Both checks remain queued in the review artifact. | N/A | general | BOB |

**Decision-gate consolidation note.** R3 (BOB, `page_transformer.py:112`) and R5 (ALICE,
`page_transformer.py:107`) are one defect — the `_run_core_adapters` forwarding wrapper — raised by
two reviewers two lines apart, which `consolidate_findings.py` could not fold. The gate merges them
under R3 (Found By: BOB, ALICE) and records R5 as a duplicate, so the defect is swept as a
two-voice finding rather than discarded twice as single-voice.

### Auto-dismissed (ledger)

- [BLAKE] 🟡 PipelineContext.url_for silently falls back to the old directory-URL guess (rel_path minus suffix + "/") with only a warning when a rel_path is missing from the map. This is a fail-open path that can emit a wrong route in a public JSON contract. The comment says it is "never true", so raising would be safer. | File: mkdocs_zettelkasten/plugin/pipeline_context.py:46 — single-voice; the fallback is a deliberate, warned-on design decision recorded in the design doc

## Alice

Consensus lens, implementation-aware, incremental. 4 findings (2 🟡, 2 ⚪) — rows R1, R2, R5, R6
above. She confirmed every cycle-1 finding resolved and found no regression.

What she checked:

- `make check` green: ruff lint and format, pyright 0 errors, 575 plugin tests passed (574 plus the
  one new test). `ruff format --check .` reports 220 files already formatted.
- Function lengths measured with `ast`: `_resolve_embed` 47, `_resolve_match` 45, `_run_steps_1_to_3`
  37, `_run_steps_4_to_6` 35. Largest touched file 246 lines. Both prior over-limit functions are now
  compliant.
- The percent-encoding fix is correct end to end: MkDocs' `_RelativePathTreeprocessor.path_to_url`
  calls `urlunquote(path)` before resolving, so `%`, spaces and non-ASCII names round-trip.
- She did not run `make test-e2e` or `uv run mkdocs build --strict` (both were run by this cycle's
  verification pass and by Carl, green).

```
R1: pass
R2: pass
R3: pass
R4: pass
R6: pass
R7: pass
R8: pass
R9: pass
R10: pass
R11: pass
R12: pass
R13: pass
```

## Blake

Blind lens — PRD only, no diff, no file list, no review history, no design doc. 5 findings
(1 🟡 auto-dismissed against the ledger, 4 ⚪) — rows R7, R8, R9, R10 above. All nineteen blind rubric
rules pass.

What he verified by reading the code:

- **Build URL lookup:** `plugin.py:187` builds `url_by_rel_path` from `File.url` after
  `_resolve_output_collisions` (the 00035 flatten fallback); `PipelineContext.url_for` exposes it.
- **Inline links:** absolute via `site_url.rstrip("/") + "/" + f.url`, else page-relative through
  `get_relative_url`, percent-encoded. Fragments and explicit labels preserved; target selection
  unchanged.
- **Embed headers:** `target_file.url` with `site_url`, else `url_relative_to(page.file)`; both href
  and title escaped with `html.escape`.
- **Relationship output:** backlinks, MOC parents, sequence parent, children, breadcrumb and tree,
  unlinked mentions and suggestions all use `url_for`; graph, preview and `suggestions.json` likewise,
  shapes unchanged. No leftover `removesuffix(...) + "/"` URL derivations remain in plugin code.
- **Tests:** he ran `tests/plugin/test_page_urls.py` narrowly — 60 passed.
- **CHANGELOG:** a Fixed-style entry is present at `CHANGELOG.md:14`.
- **Not confirmed:** the "failed on old behavior" half of the acceptance criteria (row R10), and the
  strict build's exit code from his own session (this cycle's verification pass confirms it).

```
B1: pass
B2: pass
B3: pass
B4: pass
B5: pass
B6: pass
B7: pass
B8: pass
B9: pass
B10: pass
B11: pass
B12: pass
B13: pass
B14: pass
B15: pass
B16: pass
B17: pass
B18: pass
B19: pass
```

## Bob

Doubt lens (codex, resumed on his cycle-1 thread), carrying the D1-D5 rubric and the de-slop lens.
5 findings (3 🟡, 2 ⚪) — rows R1, R3, R4, R11, R12 above.

FIX:
- Exercise reserved-character routing through MkDocs — tests/plugin/adapters/test_page_links_to_zettels.py:148 — Add a real `?` filename to the strict fixture and assert that the rendered link reaches it with `site_url` unset.
- Preserve the original target in warnings — mkdocs_zettelkasten/plugin/adapters/transclusion.py:156 — Apply `file_suffix` only to the argument passed to `zettel_lookup`.
- Remove the forwarding wrapper — mkdocs_zettelkasten/plugin/services/page_transformer.py:112 — Call the two helpers directly, name them by purpose, and keep the existing adapter order and logging.
- Close prior R5 — tests/plugin/test_page_urls.py:638 — Fold the empty-store assertion into a test that also verifies the resolved route.

VERIFY:
- Confirm the remaining release gates on the reviewed revision — Run `make test-e2e` and `uv run mkdocs build --strict`. The supplied `make check` passed with 575 tests. **Both were run in this cycle and both passed** (exit 0; 208 e2e tests, strict build clean).

KNOWN:
- (none)

His consensus-rubric R1 and R2 `fail` lines rest on gates he cannot execute in the static sandbox;
both were run green in this cycle, so they do not stand as unresolved findings.

```
R1: fail
R2: fail
R3: pass
R4: pass
R6: pass
R7: pass
R8: pass
R9: pass
R10: pass
R11: pass
R12: pass
R13: pass

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass
```

## Carl

Frontend & design specialist (gemini, copilot backend). **No issues found.** He read the context, the
full rework diff and the three touched source files, then ran `make check`,
`uv run mkdocs build --strict` and `make test-e2e` in his own session; none was reported failed.

```
R1: pass
R2: pass
R3: pass
R4: pass
R6: pass
R7: pass
R8: pass
R9: pass
R10: pass
R11: pass
R12: pass
R13: pass
```

Verdict: 12 findings
Tests: 575 passed, 0 failed, 0 skipped (suite run this cycle)
