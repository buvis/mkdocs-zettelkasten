# Decision Audit Log: 00055-validate-frontmatter-types-v1

PRD: `00055-validate-frontmatter-types-v1.md`
Started: 2026-12-14T03:18:53Z
Completed: 2026-12-14T03:18:53Z
Autonomous: 10  |  Deferred: 1  |  Doubts: 0

### [autonomous] 2026-12-14T03:18:53Z

**Decision**: design for 00055 (malformed frontmatter type validation)

**Choice**: inline type checks in ZettelParser (non-string title and non-numeric sequence raise ZettelFormatError; parse_yaml widened from ScannerError to yaml.YAMLError) plus a TagsService._create_tag_map filter/sort-key pair for tags and year; reused the existing invalid-note path rather than a new exception type

**Rationale**: matches the PRD literally and keeps the diff minimal; 2/3 review dispatches ran (codex sandbox outage degraded dispatch 2 to claude-fallback), zero cardinal/blocking findings, so dispatch 3 was not needed. Non-blockers left unfixed: negative-sign digit-string years default to 5000 instead of sorting; sequence: true is accepted via int(True)==1 rather than rejected like boolean years.

### [autonomous] 2026-12-14T03:18:53Z

**Decision**: Catching `ValueError` in `parse_yaml` also catches the `ZettelFormatError("Invalid YAML structure")` raised a few lines above inside the same `try`, because `ZettelFormatError` subclasses `ValueError` (entities/zettel.py:83). A non-dict header is now logged twice (`logger.error`, then `logger.exception` with a traceback). Its message also changes from "Invalid YAML structure" to "Invalid YAML in <path>". The bare `ValueError` is also broader than the contract (`yaml.YAMLError, AttributeError`) and than "unexpected runtime failures still stop the build". Simpler and safer: move the non-dict check and raise below the `try`/`else`, and keep `ValueError` only if it is justified in a comment (PyYAML timestamp construction raises it).

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T03:18:53Z

**Decision**: Untested behavior. The PRD requires that an ignored tags value or entry is logged with the source path and field name, and no test asserts it (no `caplog`). The design's `title: 0` / `title: false` cases (falsy but non-string must raise) are untested; only `123` and `[a, b]` are. The `TypeError` branch of the sequence parse (e.g. `sequence: [1]`) and the `sequence: true` acceptance are also untested.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T03:18:53Z

**Decision**: A note with an impossible date (`date: 2024-02-30`) is now routed to invalid by the parser, but `TagsService.process_metadata` then calls `extract_file_metadata` on that same file. That helper only catches `yaml.YAMLError`, so the `ValueError` escapes and crashes the build. I reproduced it: `extract_file_metadata('a.md', dir)` raises `ValueError: day 30 must be in range 1..29 for month 2 in year 2024`. The parser side was widened (it now catches `ValueError`) and tested with `test_malformed_frontmatter_impossible_date_is_invalid_note`, but the fallback path was not. That leaves the PRD goal "malformed frontmatter must not break vault builds" unmet, and the test only exercises `parse_files`, never a build. Fix: catch `ValueError` in `extract_file_metadata`, or share one YAML-load helper between the two sites, and add a full-build or `process_metadata` test with an impossible date.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T03:18:53Z

**Decision**: An invalid note with a YAML value that loads but cannot be constructed (e.g. `d: 2020-13-45`) still crashes the build. The parser now wraps this as `ZettelFormatError`, so the file goes to the invalid list. The tags service then reads it through `extract_file_metadata`, which only catches `OSError`, `UnicodeDecodeError` and `yaml.YAMLError`. I ran the function on such a file and it raised an uncaught `ValueError`. This breaks the "full build keeps every ordinary page" goal. The tests miss it: `tests/plugin/services/test_zettel_parser.py:250` covers only the parser, and the vault fixture at `tests/plugin/test_vault_compatibility.py:95` uses only `tags: not-a-list` and `year: not-a-year`.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T03:18:53Z

**Decision**: A quoted year with 5,000 decimal digits passes `isdecimal()` but exceeds Python's default `int()` conversion limit. The exception aborts tag generation. Use a numeric sort key that supports long decimal strings, such as `Decimal`.

**Choice**: auto-fixed

**Rationale**: fixed by review-close

### [autonomous] 2026-12-14T03:18:53Z

**Decision**: R4/R5/R16: extract_file_metadata does not catch the YAML constructor ValueError, so an impossible date (date: 2024-02-30) crashes the full build even though the parser now routes the note to invalid_files

**Choice**: auto-fix (rework task created)

**Rationale**: reproduced in this session: extract_file_metadata raised ValueError: day 30 must be in range 1..29 for month 2 in year 2024. Defeats the PRD goal that malformed frontmatter must not break vault builds.

### [autonomous] 2026-12-14T03:18:53Z

**Decision**: R6/R9: _year_sort_key calls int() on any isdecimal() string, so a year string over 4300 digits raises ValueError and aborts tag generation

**Choice**: auto-fix (rework task created)

**Rationale**: reproduced in this session: int('9'*5000) raises ValueError under Python's default int_max_str_digits. The PRD requires any other year value to fall back to the 5000 default key, not to crash.

### [autonomous] 2026-12-14T03:18:53Z

**Decision**: R22: the PRD success criteria also require make test-e2e and uv run mkdocs build --strict, whose results were absent from the review evidence

**Choice**: routed to verification: make test-e2e; uv run mkdocs build --strict

**Rationale**: queued in docs/dev/project-management/reviews/00055-validate-frontmatter-types-v1-checks-1.json for the work phase step-7 verification pass. Carl reported both passing during his own review run, but that evidence is a reviewer claim, not a recorded gate result.

### [autonomous] 2026-12-14T03:18:53Z

**Decision**: 15 of 23 consolidated rows were single-voice medium/low or duplicates of a higher-severity row

**Choice**: discarded (ledgered)

**Rationale**: review-close refuses a single-voice medium/low fix task by design; each discard is recorded in docs/dev/project-management/reviews/00055-validate-frontmatter-types-v1-ledger.json with its reason, so a re-raise next cycle is auto-dismissed. Four rework tasks carry the 3-of-4, 2-of-4 and three HIGH findings.

### [deferred] 2026-12-14T03:18:53Z

**Decision**: Other consumers of the raw `tags_metadata` still crash on malformed tags. `suggestion_service` runs `set(m.get("tags", []))`. A valid note with `tags: 5`, `tags: [[a]]` or an empty `tags:` (null) raises `TypeError` (checked for `set(5)`). `graph_exporter` passes the raw value through unchanged. The spec's field-level fix only covers `tags_service`, but the problem statement says the build must not break. The tags service could expose sanitized metadata instead.

**Choice**: deferred

**Rationale**: deferred by review-close
