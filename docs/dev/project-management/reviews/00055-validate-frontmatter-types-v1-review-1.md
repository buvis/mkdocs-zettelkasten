---
prd: docs/dev/project-management/prds/wip/00055-validate-frontmatter-types-v1.md
review: 1
date: 2026-12-14
head_sha: 0b9e13b67c1eaf9e2997d63994b8509cd0b4c233
codex_thread_id: 01a27278-5475-7bb2-8aa2-6471b63c1220
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: 66a26be4
  carl: bd902060
---

# Review: 00055-validate-frontmatter-types-v1

Diff range: `4e294ff41a3e889d89507e247df139debcc44f94..HEAD`

codex_rung_guard: not fired

## Review Summary

Reviewed: 2 completed tasks
PRDs checked: 00055-validate-frontmatter-types-v1

### Agent Status

- Alice: ✅ Available (consensus lens, legacy engine)
- Blake: ✅ Available (blind lens, PRD-only)
- Bob: ✅ Available (codex, doubt lens D1-D5 + de-slop)
- Carl: ✅ Available (gemini via copilot backend; also ran `make test-e2e` and `uv run mkdocs build --strict`, both reported passing)

Engram pack: ok. Consolidation: `consolidate_findings.py` (3 rows merged after citation-suffix stripping).

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [3/4] | 🟡 | Catching `ValueError` in `parse_yaml` also catches the `ZettelFormatError("Invalid YAML structure")` raised a few lines above inside the same `try`, because `ZettelFormatError` subclasses `ValueError` (entities/zettel.py:83). A non-dict header is now logged twice (`logger.error`, then `logger.exception` with a traceback). Its message also changes from "Invalid YAML structure" to "Invalid YAML in <path>". The bare `ValueError` is also broader than the contract (`yaml.YAMLError, AttributeError`) and than "unexpected runtime failures still stop the build". Simpler and safer: move the non-dict check and raise below the `try`/`else`, and keep `ValueError` only if it is justified in a comment (PyYAML timestamp construction raises it). | mkdocs_zettelkasten/plugin/services/zettel_parser.py:160 | 1 | ALICE, BLAKE, CARL |
| R2 | [2/4] | 🟡 | Untested behavior. The PRD requires that an ignored tags value or entry is logged with the source path and field name, and no test asserts it (no `caplog`). The design's `title: 0` / `title: false` cases (falsy but non-string must raise) are untested; only `123` and `[a, b]` are. The `TypeError` branch of the sequence parse (e.g. `sequence: [1]`) and the `sequence: true` acceptance are also untested. | tests/plugin/services/test_zettel_parser.py:717 | 1 | ALICE, CARL |
| R3 | [2/4] | 🟡 | Three touched tests pass against the pre-change code (fail-first replay): `empty_title_falls_back_to_alt_title`, `missing_title_falls_back_to_alt_title`, and `valid_note_parses_unchanged`. The design lists them as regression guards, so this is intended and not a tautology. Noted for the record. | tests/plugin/services/test_zettel_parser.py:753 | 1 | ALICE, CARL, mech-check |
| R4 | [1/4] | 🟠 | A note with an impossible date (`date: 2024-02-30`) is now routed to invalid by the parser, but `TagsService.process_metadata` then calls `extract_file_metadata` on that same file. That helper only catches `yaml.YAMLError`, so the `ValueError` escapes and crashes the build. I reproduced it: `extract_file_metadata('a.md', dir)` raises `ValueError: day 30 must be in range 1..29 for month 2 in year 2024`. The parser side was widened (it now catches `ValueError`) and tested with `test_malformed_frontmatter_impossible_date_is_invalid_note`, but the fallback path was not. That leaves the PRD goal "malformed frontmatter must not break vault builds" unmet, and the test only exercises `parse_files`, never a build. Fix: catch `ValueError` in `extract_file_metadata`, or share one YAML-load helper between the two sites, and add a full-build or `process_metadata` test with an impossible date. | mkdocs_zettelkasten/plugin/utils/metadata_utils.py:32 | 2 | ALICE |
| R5 | [1/4] | 🟠 | An invalid note with a YAML value that loads but cannot be constructed (e.g. `d: 2020-13-45`) still crashes the build. The parser now wraps this as `ZettelFormatError`, so the file goes to the invalid list. The tags service then reads it through `extract_file_metadata`, which only catches `OSError`, `UnicodeDecodeError` and `yaml.YAMLError`. I ran the function on such a file and it raised an uncaught `ValueError`. This breaks the "full build keeps every ordinary page" goal. The tests miss it: `tests/plugin/services/test_zettel_parser.py:250` covers only the parser, and the vault fixture at `tests/plugin/test_vault_compatibility.py:95` uses only `tags: not-a-list` and `year: not-a-year`. | mkdocs_zettelkasten/plugin/utils/metadata_utils.py:32 | Phase 1 | BLAKE |
| R6 | [1/4] | 🟠 | A quoted year with 5,000 decimal digits passes `isdecimal()` but exceeds Python's default `int()` conversion limit. The exception aborts tag generation. Use a numeric sort key that supports long decimal strings, such as `Decimal`. | mkdocs_zettelkasten/plugin/services/tags_service.py:172 | 2 | BOB |
| R7 | [1/4] | 🟡 | `test_malformed_frontmatter_full_build_keeps_ordinary_pages_and_builds_tag_map` is 52 lines, over the 50-line limit (mechanical facts block). The second half hand-builds a `MagicMock` config and a separate `TagsService` instead of asserting on the built `tags.html` in `site_dir`. That duplicates `build()` and does not prove the real build's tag page. Split it into a build test and a tag-map test, and read the built tag page directly. | tests/plugin/test_vault_compatibility.py:211 | 2 | ALICE |
| R8 | [1/4] | 🟡 | The integration test does not cover the mix the design promised: the build contains no zettel with a bad `sequence`, no mixed-type tag list, and no malformed `year` on a parsed note. `fallback.md` is invalid only because it has no id, so the full build never exercises a typed-field rejection. It does not show that a typed-field-invalid note "remains available as an ordinary Markdown page" in a real build. | tests/plugin/test_vault_compatibility.py:211 | 2 | ALICE |
| R9 | [1/4] | 🟡 | `_year_sort_key` crashes on a year string of more than 4300 decimal digits. `str.isdecimal()` is true, then `int()` raises `ValueError` (confirmed by running it). The spec says to treat any other year like an absent year (5000), so this input should not crash. | mkdocs_zettelkasten/plugin/services/tags_service.py:172 | Phase 1 | BLAKE |
| R10 | [1/4] | 🟡 | Other consumers of the raw `tags_metadata` still crash on malformed tags. `suggestion_service` runs `set(m.get("tags", []))`. A valid note with `tags: 5`, `tags: [[a]]` or an empty `tags:` (null) raises `TypeError` (checked for `set(5)`). `graph_exporter` passes the raw value through unchanged. The spec's field-level fix only covers `tags_service`, but the problem statement says the build must not break. The tags service could expose sanitized metadata instead. | mkdocs_zettelkasten/plugin/services/suggestion_service.py:38 | Phase 1 | BLAKE |
| R11 | [1/4] | 🟡 | An explicit `title: null` takes the same fallback as an omitted title. The PRD requires present non-string titles to enter the invalid-note path. Check key presence and cover both cases. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:270 | 1 | BOB |
| R12 | [1/4] | 🟡 | An explicit `tags: null` is silently ignored. The PRD requires a warning with the source path and configured field name for unsupported values and entries. Distinguish an absent key from an explicit null and assert the warning fields. | mkdocs_zettelkasten/plugin/services/tags_service.py:136 | 2 | BOB |
| R13 | [1/4] | 🟡 | The YAML exception handler also covers metadata inspection and debug logging. An unexpected `ValueError` or `AttributeError` there becomes an invalid-note diagnostic. Limit exception translation to YAML loading and validate the loaded shape explicitly. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:160 | 1 | BOB |
| R14 | [1/4] | 🟡 | The 52-line full-build test never checks rendered tags or supplies a valid fallback tag. Replace the second parser and mocked service setup with assertions on the generated tags page, and include a bad-sequence note whose page and validation entry must survive. | tests/plugin/test_vault_compatibility.py:211 | 2 | BOB |
| R15 | [1/4] | 🟡 | Negative tag assertions repeat assertions that already check the complete key set. Remove the redundant checks. | tests/plugin/services/test_tags_service.py:215 | 2 | BOB |
| R16 | [1/4] | 🟡 | The impossible-date regression stops at the parser. Verify that fallback metadata extraction also handles the YAML constructor's `ValueError` and preserves the page. | tests/plugin/services/test_zettel_parser.py:250 | 2 | BOB |
| R17 | [1/4] | 🟡 | Three touched tests pass on the baseline. They cover empty-title fallback, missing-title fallback, and unchanged valid-note parsing. This fails the literal R2 gate. | tests/plugin/services/test_zettel_parser.py:190 | 1 | BOB |
| R18 | [1/4] | ⚪ | `_year_sort_key` and `_valid_tags` sit below the class in `tags_service.py` and have no docstrings, while every other function in the module has one. Minor style drift. | mkdocs_zettelkasten/plugin/services/tags_service.py:165 | 2 | ALICE |
| R19 | [1/4] | ⚪ | The `parse_optional_metadata` sequence catch includes `OverflowError`, and `parse_yaml` includes `ValueError`, beyond the design contract. Both are justified by tests (`.inf` and impossible date), but the design doc was not updated to match. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:304 | 1 | ALICE |
| R20 | [1/4] | ⚪ | The sequence check uses `int(raw_seq)`. Floats such as `1.5` and booleans (`True`) are silently accepted and truncated, although the spec says to reject a value "that cannot be parsed as an integer". This is arguable. | mkdocs_zettelkasten/plugin/services/zettel_parser.py:303 | Phase 0 | BLAKE |
| R21 | [1/4] | ⚪ | The design says `title: 0` and `title: false` both fall back and raise. Update the contract paragraph to match the code and the edge-case section. | docs/dev/project-management/designs/00055-validate-frontmatter-types-v1-design.md:77 | 1 | BOB |
| R22 | [1/4] | ⚪ | The supplied `make check` passed with 590 tests and zero skips. The PRD also requires browser tests and a strict site build, whose results are absent from the review evidence. | N/A | general | BOB |
| R23 | [1/4] | ⚪ | CHANGELOG.md only documents tags/year fix and omits the parser boundary frontmatter validation fix | CHANGELOG.md:15 | 1 | CARL |

## Alice

Consensus lens (legacy engine). Eight findings: one 🟠 (fallback metadata path still crashes a build on an impossible date), four 🟡 (over-wide `ValueError` catch re-wrapping `ZettelFormatError`, oversized integration test asserting through mocks rather than the built page, integration fixture missing the promised malformed mix, untested logging/falsy-title/sequence branches), three ⚪.

R1: fail
R2: pass
R3: pass
R4: fail
R6: pass
R7: pass
R8: pass
R9: pass
R10: pass
R11: pass
R12: fail
R13: pass

## Blake

Blind lens (PRD-only, found the code himself). Confirms both phases implemented and all 13 `malformed_frontmatter` tests pass, then names three paths that still crash a build: `extract_file_metadata` not catching the YAML constructor's `ValueError`, `_year_sort_key` on a >4300-digit decimal year, and other raw-`tags` consumers (`suggestion_service`, `graph_exporter`). Did not run `make check`, `make test-e2e` or the strict build.

B1: fail
B2: pass
B3: pass
B4: pass
B5: fail
B6: pass
B7: pass
B8: pass
B9: pass
B10: fail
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

Doubt lens (codex, D1-D5 + de-slop), static-only sandbox with the context and diff inlined.

R1: fail
R2: fail
R3: pass
R4: pass
R6: pass
R7: fail
R8: pass
R9: fail
R10: fail
R11: pass
R12: fail
R13: pass

FIX:
- Long decimal year aborts tag sorting — mkdocs_zettelkasten/plugin/services/tags_service.py:172 — Use an exact numeric key that handles long digit strings and add a regression case.
- Explicit null title bypasses validation — mkdocs_zettelkasten/plugin/services/zettel_parser.py:270 — Check key presence and test null alongside an omitted title.
- Explicit null tags bypass logging — mkdocs_zettelkasten/plugin/services/tags_service.py:136 — Check key presence and test warnings for unsupported values and entries.
- YAML handler catches failures outside loading — mkdocs_zettelkasten/plugin/services/zettel_parser.py:160 — Narrow the handler and check the loaded shape explicitly.
- Full-build test misses rendered tags and repeats setup — tests/plugin/test_vault_compatibility.py:211 — Assert the generated tags page, the bad-sequence page, and its validation entry from one build.
- Redundant tag assertions — tests/plugin/services/test_tags_service.py:215 — Keep the full-map or full-key assertions and remove the implied checks.
- Contradictory title rules in the design — docs/dev/project-management/designs/00055-validate-frontmatter-types-v1-design.md:77 — State that empty strings fall back and that `0` and `false` raise.

VERIFY:
- Impossible-date fallback — Add a full-build case with `date: 2024-02-30` and run `uv run pytest tests/plugin/test_vault_compatibility.py -k malformed_frontmatter`. Assert the HTML page and validation entry both exist.
- Remaining PRD gates — Run `make test-e2e` and `uv run mkdocs build --strict` against the reviewed revision.

KNOWN:
- Three compatibility guards pass on the baseline — Changing their assertions solely to force a baseline failure falls outside their purpose of preserving existing behavior. The other ten touched tests failed on replay.

D1: pass
D2: pass
D3: pass
D4: pass
D5: pass

## Carl

Gemini lens via the copilot backend (frontend & design specialist; no UI surface in this diff, so he reviewed as a generalist). He ran the touched tests, `make check`, `make test-e2e` and `uv run mkdocs build --strict` himself and reported all passing. Four findings, all overlapping other lenses or ⚪.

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

## Mechanical checks

- Tautological test shapes: none found.
- Fail-first replay: 13 touched tests ran, 10 failed against base, 3 passed (absorbed into R3). 0 test files uncollectable at base.
- Mechanical facts block: `test_malformed_frontmatter_full_build_keeps_ordinary_pages_and_builds_tag_map` computes at 52 lines (R7/R14 cite it correctly).

Verdict: 23 findings
Tests: 590 passed, 0 failed, 0 skipped (suite run this cycle; `make check` exit 0, counts read from this cycle's gate log — this project's gate emits no `PASS/FAIL/SKIP/EXIT` summary line, so `review-stage` reported "counts unavailable")
