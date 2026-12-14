---
prd: docs/dev/project-management/prds/wip/00050-extract-zettel-parser-v1.md
review: 1
date: 2026-12-14
head_sha: 914637659173403971d111acbcbaaa93ffa6f2a7
codex_thread_id: 01a27254-edd9-7851-a268-ebba0920c741
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: 62e661c5
  carl: 3fdad885
---

# Review: 00050-extract-zettel-parser-v1

Diff range: `047c50693524615279b498f853d0ba467d37fd1e..914637659173403971d111acbcbaaa93ffa6f2a7`

codex_rung_guard: not fired

## Review Summary

Full review (cycle 1) of the parser extraction: the parsing staticmethods moved from
`entities/zettel.py` into `services/zettel_parser.py`, `GitUtil` patch targets were retargeted
across the test suite, a `<script>`-in-body snippet escaping test was added, and the move was
recorded in the deletion ledger. Consensus engine: `legacy` (single Alice subagent). Doubt
reviewer: `codex` (Bob); Eve not activated (no codex-implemented task). Context pack: ok.
Consolidation ran via `consolidate_findings.py`; no ledger existed on cycle 1, so the `--ledger`
flags were omitted.

**The cycle converges.** No CRITICAL (🔴) and no HIGH (🟠) finding was raised by any lens. Blake
passed all 19 blind rules; Bob passed all five doubt-rubric rules. Nineteen 🟡/⚪ rows remain; only
two carry multi-reviewer consensus (R1 and R2), both already-settled or unavoidable-by-construction
observations.

Bob's VERIFY bucket is empty, so no verification-check queue was written for this cycle.

The one mechanical `[MECH]` line (the `or`-hedged assertion in
`test_suggestions_from_shared_tags`) is already represented by rows R10, R12 and R16; `mech-check`
is appended to R12's finders. The fail-first replay found 11 of 11 touched tests failing against
the pre-change code, so this cycle's tests do pin the change.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [3/4] | ⚪ | The stale comment `See also: Zettel._split_paragraphs` at `unlinked_mention_service.py:97` was deliberately deferred and recorded in `202612131200-deferred.json`. The design's review log said the moving task should fix it, so the two records conflict. It is a one-line cosmetic fix. | mkdocs_zettelkasten/plugin/services/unlinked_mention_service.py:97 | 3 | ALICE, BLAKE, BOB |
| R2 | [2/4] | ⚪ | The logger name changed from `mkdocs.plugins.zettelkasten.entities.zettel` to `mkdocs.plugins.zettelkasten.services.zettel_parser`. The PRD says "same ... log records", and the logger name is part of that. The caplog tests only filter by level, so they pass. This is unavoidable for a move, but say so in the ledger or assumptions. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:26 | 3 | ALICE, BLAKE |
| R3 | [1/4] | 🟡 | AGENTS.md still points at code that moved. Invariant 2 cites `entities/zettel.py:418-421` for the snippet escaping (now `services/zettel_parser.py` `make_snippet`, around line 226), and invariant 6 is still tagged `[ASPIRATIONAL → 00050]` with "the entity still hosts the parser". Agents follow these invariants and the entity file is now 244 lines, so the citation points at nothing. Update both entries in the same change set. | AGENTS.md | general | ALICE |
| R4 | [1/4] | 🟡 | The moved methods lost their underscore prefix. The PRD names `_build_meta`, `_parse_yaml`, `_extract_links` and so on, but the code has public `build_meta`, `parse_yaml`, `extract_links`, `make_snippet`, etc. This is defensible, because the parser needs to call `build_meta` from the entity, but it is a literal deviation from the listed names. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:66 | 3 | BLAKE |
| R5 | [1/4] | 🟡 | Moved parser diagnostics now use `mkdocs.plugins.zettelkasten.services.zettel_parser`. Existing filters on `mkdocs.plugins.zettelkasten.entities.zettel` will miss them, which violates the PRD's log-equivalence requirement. Use the original logger name for the moved diagnostics and retain the service logger for `parse_files`. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:25 | 3 | BOB |
| R6 | [1/4] | 🟡 | `_config_fields` hides the `ZettelMeta` keyword arguments behind an untyped dictionary used once. Pass the fields explicitly and compact the adjacent debug call and spacing to keep `build_meta` within 50 lines. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:135 | 3 | BOB |
| R7 | [1/4] | 🟡 | The snippet regression uses plain link text, so it still passes if escaping inside `<mark>` is removed. Put HTML-sensitive characters in the link label and assert the complete escaped snippet with literal expected text. That single assertion also covers the prefix, suffix, and wrapper. | tests/plugin/services/test_zettel_parser.py:72 | 2 | BOB |
| R8 | [1/4] | 🟡 | The PRD requires a hand-off through `Zettel.from_parts`, but the task contract and implementation hand metadata directly to `Zettel.__init__`. Align the PRD and design with the task's explicit constructor contract. | mkdocs_zettelkasten/plugin/entities/zettel.py:88 | general | BOB |
| R9 | [1/4] | 🟡 | The deletion ledger says the entity went from 540 to 251 lines, but its recorded net removal of 296 gives 244 lines, which agrees with the final diff hunk. Correct the end count to 244. | docs/dev/project-management/audit-results/deletion-ledger.md:8 | 5 | BOB |
| R10 | [1/4] | 🟡 | The mechanical check flags an either-or assertion in `test_suggestions_from_shared_tags` that accepts either outcome. The assertion predates this extraction, and Task 3 requires existing assertions to stay unchanged. | tests/plugin/services/test_service_chains.py:379 | general | BOB |
| R11 | [1/4] | 🟡 | A non-integer sequence parent raises `ValueError` during conversion and can escape the parser's `ZettelFormatError` handling. This behavior predates the move, and PRD 00055 owns frontmatter type validation. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:293 | general | BOB |
| R12 | [1/4] | 🟡 | test_suggestions_from_shared_tags hedges with "or": either outcome satisfies it | tests/plugin/services/test_service_chains.py:379 | general | CARL, mech-check |
| R13 | [1/4] | ⚪ | Scope creep: the unused `EXTRA_DIVIDER` constant was deleted from the test module. No retarget needed it and no PRD task or assumption entry records it. It is harmless dead code, but it is outside the surgical-change rule. Restore it or record the reason. | tests/plugin/entities/test_zettel.py:64 | 3 | ALICE |
| R14 | [1/4] | ⚪ | Redundant temporary: `meta = ZettelParser.build_meta(...)` followed by `self._meta = meta` can be `self._meta = ZettelParser.build_meta(...)`. The contract text in the task has the same temporary, so this is optional. | mkdocs_zettelkasten/plugin/entities/zettel.py:97 | 3 | ALICE |
| R15 | [1/4] | ⚪ | `_config_fields` returns a `dict` that is unpacked with `**` into `ZettelMeta(...)`. This loses static checking of the field names compared with the original explicit keywords. It was a style-gate workaround, and it is behaviour-equivalent and documented in assumptions. Acceptable, but explicit keywords would be clearer. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:135 | 3 | ALICE |
| R16 | [1/4] | ⚪ | The pre-existing `[MECH]` hedge (`or`) at `test_service_chains.py:379` is not touched by this diff beyond a patch-string retarget. It is not attributable to this change, but it is still open. | tests/plugin/services/test_service_chains.py:379 | general | ALICE |
| R17 | [1/4] | ⚪ | The code adds two helpers the PRD does not list, `_read_frontmatter` and `_config_fields`. They are behaviour-neutral extractions of the file-read and config-to-meta code. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:114 | 3 | BLAKE |
| R18 | [1/4] | ⚪ | The PRD's patch-target premise (16 targets in 7 files) did not match reality. The commit message reports 18 patches in 8 files, including `tests/plugin/test_vault_compatibility.py`. The PRD instructs reporting the difference, and the commit does. | tests/plugin/test_vault_compatibility.py | 3 | BLAKE |
| R19 | [1/4] | ⚪ | I could not independently confirm the Phase 2 site diff (`site/before` against `site/after`) because those artefacts are not in the tree. The test gate says the suite ran with exit 0, but it gave no counts. | N/A | general | BLAKE |

## Alice

Verified: `uv run pytest tests/plugin` gives 577 passed. `ruff check` is clean. No leftover
references to the moved helpers or to `entities.zettel.GitUtil` except one stale comment. The moved
bodies match the originals apart from the renames. The `html.escape` calls on prefix, link text and
suffix in `make_snippet` are preserved. The function-local import in `Zettel.__init__` avoids the
cycle. The entity is 244 lines. Alice did not re-run the site diff (`site/before` vs `site/after`).

Findings: R3, R1, R13, R2, R14, R15, R16.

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

## Blake

Blind lens (PRD-only). Read the code and diffed it against the pre-move entity at `8b3e2a6~1`;
re-ran the entity and parser tests: 91 passed. Did not rerun the site diff, so byte-stable site
output rests on the test gate only.

Verified: the entity is 245 lines (limit 350) with no `yaml`/`safe_load`/`parse_frontmatter`/
`GitUtil` references; no `plugin.entities.zettel.GitUtil` patch target survives anywhere in `tests/`
or the package (control search for `GitUtil` still hits, so the pattern works); the
`Zettel(abs_src_path, src_path, zettel_config=...)` signature is unchanged and delegates through a
function-local import (`entities/zettel.py:94`), so there is no circular import; the moved logic
matches the original line for line, including `html.escape` on prefix, link text and suffix before
the `<mark>` insertion (`services/zettel_parser.py:233`); the new
`test_snippet_escapes_script_tag` exists (`tests/plugin/services/test_zettel_parser.py:72`) and
asserts the exact escaped snippet plus the absence of a raw `<script>`; the deletion ledger's 00050
row records 296 lines removed against baseline ref `047c506`.

Findings: R4, R17, R2, R1, R18, R19.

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

## Bob

Doubt lens (codex, static-only sandbox; inlined prompt, 141 KB).

FIX: R5, R6, R7, R8, R9.
VERIFY: (none).
KNOWN: R10, R11, R1.

R1: pass
R2: fail
R3: pass
R4: pass
R6: pass
R7: fail
R8: pass
R9: fail
R10: fail
R11: pass
R12: pass
R13: pass

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass

## Carl

Backend: copilot (`gemini-run.sh`, exit 0). Carl executed `make check`,
`uv run mkdocs build --strict`, `make test-e2e` and the targeted snippet escaping test, and read
both moved modules end to end. He raised one finding.

Findings: R12.

R1: pass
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

Verdict: 19 findings
Tests: 577 passed, 0 failed, 0 skipped (suite run this cycle; `make check` exit 0, counts read from this cycle's gate log — this project's gate emits no `PASS/FAIL/SKIP/EXIT` summary line, so `review-stage` reported "counts unavailable")
