## Architecture fit

Both changes land in the existing parse/service boundary, not in the entity
(invariant 6: entity holds data, parser parses). `ZettelParser` already owns
the invalid-note diagnostic path (`parse_files` catches `ZettelFormatError`
and routes the file to `invalid_files`); this PRD widens the set of inputs
that path rejects without changing its shape. `TagsService._create_tag_map`
already owns tag-map construction for both parsed-zettel metadata and
fallback (`extract_file_metadata`) metadata — the same dict shape feeds both,
so one filter in `_create_tag_map` covers both sources per the PRD's
requirement ("Apply this to both parsed notes and fallback metadata").

## Module placement

Edits only, no new files:

- `mkdocs_zettelkasten/plugin/services/zettel_parser.py`
  - `ZettelParser.parse_yaml` — broaden the caught exception type.
  - `ZettelParser.parse_core_metadata` — reject a non-string `title`.
  - `ZettelParser.parse_optional_metadata` — reject a `sequence` value that
    is not parseable as an integer.
- `mkdocs_zettelkasten/plugin/services/tags_service.py`
  - `TagsService._create_tag_map` — filter tag entries, add a numeric year
    sort key.
- `tests/plugin/services/test_zettel_parser.py` — new tests.
- `tests/plugin/services/test_tags_service.py` — new tests.
- `tests/plugin/test_vault_compatibility.py` — one full-build integration
  test with mixed-validity notes.
- `CHANGELOG.md` — one `### Fixed` bullet.

## Interfaces & contracts

### `ZettelParser.parse_yaml(header: str, path: Path) -> dict` (existing signature, unchanged)

Replace the except clause:

```python
except (yaml.YAMLError, AttributeError) as err:
```

`yaml.YAMLError` is the common base of every PyYAML parse-time exception
(`ScannerError`, `ParserError`, `ComposerError`, `ConstructorError`,
`ReaderError`, …); `ScannerError` is already a subclass, so this is a
strict widening, not a behavior change for inputs already covered. Keep
`AttributeError` (defends a `safe_load` call on a non-text `header`, which
cannot happen given today's caller but costs nothing to retain). The
raised `ZettelFormatError` message and the `logger.exception` call are
unchanged.

### `ZettelParser.parse_core_metadata(meta: dict, alt_title: str, path: Path, cfg: ZettelkastenConfig) -> tuple[int, str]` (existing signature, unchanged)

Current title branch:

```python
if meta.get("title"):
    title = meta["title"]
elif alt_title:
    ...
```

New branch, inserted before the existing one:

```python
raw_title = meta.get("title")
if raw_title is not None and not isinstance(raw_title, str):
    logger.error("Title %r is not a string in %s", raw_title, path)
    msg = f"Title {raw_title!r} is not a string"
    raise ZettelFormatError(msg)

if raw_title:
    title = raw_title
elif alt_title:
    title = alt_title
else:
    title = ZettelParser.generate_filename_title(path, cfg.id_format)
```

`raw_title is not None` (not `meta.get("title")`) is deliberate: an empty
string or `0`/`False` title must still fall through to the existing
alt-title/filename fallback, not raise — only a genuinely non-string,
present value is malformed. A YAML `title: false` reads as `bool`, which
is non-string, so it raises per the PRD's "non-string title" requirement;
`title: 0` (int) also raises.

### `ZettelParser.parse_optional_metadata(meta: dict, cfg: ZettelkastenConfig) -> tuple[...]` (existing signature, unchanged)

Current:

```python
raw_seq = meta.get(cfg.sequence_key)
seq_parent = int(raw_seq) if raw_seq is not None else None
```

New:

```python
raw_seq = meta.get(cfg.sequence_key)
if raw_seq is None:
    seq_parent = None
else:
    try:
        seq_parent = int(raw_seq)
    except (ValueError, TypeError) as err:
        logger.error("Sequence %r is not a valid integer in %s", raw_seq, path)
        msg = f"Sequence {raw_seq!r} is not a valid integer"
        raise ZettelFormatError(msg) from err
```

`parse_optional_metadata` has no `path` parameter today (`meta, cfg` only).
Add `path: Path` as its third positional parameter — its sole call site in
`build_meta` already has `abs_src_path` in scope:

```python
note_type, maturity, source, role, seq_parent = ZettelParser.parse_optional_metadata(
    meta, cfg, abs_src_path
)
```

`int(raw_seq)` with a `bool` (`True`/`False`) succeeds today (`int(True) ==
1`) and this design does not change that — the PRD's acceptance targets
"a sequence value that cannot be parsed as an integer", and `int()` accepts
bools by Python's own numeric-tower rule. No new rejection for bools here;
that treatment is specific to tag-map year sorting below, a separate
field with its own requirement line.

### `TagsService._create_tag_map(self) -> dict[str, list[dict[str, Any]]]` (existing signature, unchanged)

Current:

```python
tag_map = defaultdict(list)
for meta in sorted(self.metadata, key=lambda x: x.get("year", 5000)):
    if tags := meta.get(self.tags_key):
        for tag in tags:
            tag_map[tag].append(meta)
```

New, using two new module-level helpers (private, `_`-prefixed, no class
state needed):

```python
tag_map = defaultdict(list)
for meta in sorted(self.metadata, key=_year_sort_key):
    for tag in _valid_tags(
        meta.get(self.tags_key), meta.get("src_path", "?"), self.tags_key
    ):
        tag_map[tag].append(meta)
```

```python
def _year_sort_key(meta: dict[str, Any]) -> int:
    year = meta.get("year", 5000)
    if isinstance(year, bool):
        return 5000
    if isinstance(year, int):
        return year
    if isinstance(year, str) and year.isdecimal():
        return int(year)
    return 5000


def _valid_tags(raw_tags: Any, src_path: str, field_name: str) -> list[str]:
    if not isinstance(raw_tags, list):
        if raw_tags is not None:
            logger.warning(
                "Ignoring unsupported %s value in %s: %r",
                field_name,
                src_path,
                raw_tags,
            )
        return []
    valid = []
    for entry in raw_tags:
        if isinstance(entry, str) and entry:
            valid.append(entry)
        else:
            logger.warning(
                "Ignoring unsupported %s entry in %s: %r",
                field_name,
                src_path,
                entry,
            )
    return valid
```

Both helpers take the metadata dict's own `src_path` key (already written
by both `process_metadata` branches — `meta["src_path"] = file.src_path` —
before the dict reaches `self.metadata`), not a parameter threaded through
`_create_tag_map`'s signature, since that signature is public-ish (used
directly by `test_custom_tags_key`) and the PRD does not ask to change it.
`year.isdecimal()` (not `.isdigit()`) excludes superscript/fraction digit
glyphs that `isdigit()` accepts but `int()` rejects, matching "strings of
decimal digits" in the requirement text exactly.

`meta.get("year", 5000)` keeps using the literal key `"year"` (not a
configurable key) — unchanged from today; the PRD does not ask for a
`year_key` config option.

## Data flow

Parser path: `ZettelParser.build_meta` → `parse_core_metadata` /
`parse_optional_metadata` raise `ZettelFormatError` on a malformed value →
caught in `parse_files`'s existing `try/except ZettelFormatError` → file
routed to `invalid_files`, logged at `debug`, otherwise built and rendered
as an ordinary Markdown page (unchanged control flow, just two more raise
sites feeding the same catch).

Tags path: `TagsService.process_metadata` collects one dict per file,
either from `ZettelStore` (already-parsed, already-valid `Zettel.meta`) or
from `extract_file_metadata` (raw YAML, no `ZettelFormatError` gate — any
dict survives, including one with a malformed `tags`/`year`). Both land in
`self.metadata` with the same shape. `_create_tag_map` is the single choke
point both paths cross before rendering, so filtering there (not in
`process_metadata`) satisfies "apply this to both parsed notes and
fallback metadata" with one change instead of two.

## Reuse inventory

- `mkdocs_zettelkasten/plugin/entities/zettel.py:83` — `ZettelFormatError`
  (existing invalid-note exception type), reused as-is for both new parser
  raise sites; no new exception type needed.
- `mkdocs_zettelkasten/plugin/services/zettel_parser.py:149-166` —
  `parse_yaml`'s existing `try/except` structure, widened rather than
  replaced.
- `mkdocs_zettelkasten/plugin/utils/metadata_utils.py:32` —
  `extract_file_metadata` already catches `yaml.YAMLError` broadly for the
  fallback-metadata path; this design's `parse_yaml` widening brings the
  parser path to the same breadth, closing the asymmetry rather than
  introducing a new pattern.
- `tests/plugin/test_vault_compatibility.py` — existing fixture/assertion
  style (`_make_file`, `_parse`, `_RELATION_FIELDS`) for the one new
  integration test; no new test helper needed beyond what the module
  already has.

Greps tried (verb/noun synonyms per the PRD's three touch points):
- `rg -n "isinstance.*str" mkdocs_zettelkasten/plugin` — no existing
  "reject non-string value" helper to reuse; each call site in the
  codebase checks its own field inline, matching the pattern this design
  adds.
- `rg -n "sort.*key=|sorted\(" mkdocs_zettelkasten/plugin` — only the one
  `_create_tag_map` sort call and the theme's unrelated template sorts; no
  existing numeric-year-key helper.
- `rg -n "YAMLError|ScannerError|ParserError" mkdocs_zettelkasten/plugin` —
  confirms `metadata_utils.py` is the only other YAML-parsing call site,
  already on the wide `yaml.YAMLError` catch this design copies into
  `zettel_parser.py`.
- `rg -n "def.*tags|tags_key" mkdocs_zettelkasten/plugin/services` —
  confirms `_create_tag_map` is the only tag-list consumer; no second
  call site needs the same filter duplicated.

## Alternatives considered

1. **Filter tags/year in `process_metadata` instead of `_create_tag_map`.**
   Rejected as the larger-diff option: `process_metadata` writes `self.metadata`
   directly from two branches (store-backed and fallback), so the filter
   would need to run twice (or via a shared call either branch makes) for
   no behavioral gain — `_create_tag_map` is already the single place both
   branches converge before the tag map exists, and nothing else reads
   `self.metadata`'s raw `tags`/`year` fields before that point.
2. **Smallest-diff version: only widen `parse_yaml`'s except clause,
   leave title/sequence/tags/year untouched.** This alone satisfies the
   PRD's first bullet but none of the other three Must-haves (non-string
   title, non-string sequence, tag/year type-safety) — rejected because
   the PRD explicitly requires all four, not just the YAML-parse bullet.
3. **Raise a new, more specific exception subclass per malformed field
   (e.g. `ZettelTitleError`, `ZettelSequenceError`) instead of reusing
   `ZettelFormatError`.** Rejected: `parse_files`'s catch is
   `except ZettelFormatError`, so a new subclass of it would work
   transparently, but the PRD's acceptance criterion is behavioral
   ("enters the existing invalid-note diagnostic path"), not a new
   diagnostic category, and no caller distinguishes failure causes today.
   Adding subclasses now is unused flexibility for a need that has not
   appeared.

**Chosen:** the per-field inline checks above (closest to alternative 2,
extended to cover all four Must-haves) plus the `_create_tag_map` filter
(alternative over 1). The extra size over the smallest-diff option buys
the three additional Must-have guarantees the PRD requires; nothing beyond
that is added.

## Risks & edge cases

- **Edge case — `title: 0` or `title: false`.** `0` and `False` are falsy,
  so the OLD `if meta.get("title"):` branch would have silently fallen
  through to `alt_title`/filename generation rather than using the literal
  value, for both strings and non-strings alike. The new code's `raw_title
  is not None and not isinstance(raw_title, str)` check runs before the
  truthiness branch specifically to raise on these non-string cases rather
  than silently falling through, matching "a non-string title... enters
  the existing invalid-note diagnostic path" literally. An empty string
  title (`title: ""`) stays falsy-but-string, so it still falls through to
  alt_title/filename, unchanged from today.
- **Edge case — `sequence: true`.** Not rejected (see contract note above);
  flagged here rather than silently accepted because a future tightening
  of "integer" to exclude bools is a likely next ask once this PRD's
  tests reveal the gap — not blocking this PRD, which asks only for
  values "that cannot be parsed as an integer".
- **Likely next change 1:** a `year_key` config option (today's `"year"`
  is a bare literal key, unlike `tags_key`/`role_key` which are
  configurable). This design does not add one — doing so now would be
  speculative; the PRD does not ask for it, and no call site needs it yet.
  A future PRD adding it would touch only `_year_sort_key`'s one literal
  and `TagsService.configure`.
- **Likely next change 2:** the same "accept only nonempty strings, log
  and skip the rest" treatment extended to other list-shaped frontmatter
  fields beyond `tags` (e.g. a future multi-value field). `_valid_tags` is
  written generically enough (`field_name` parameter) to be reused
  directly for that, but is not pulled into a shared utils module now —
  one call site does not justify relocation.
- **Boxed-in risk:** none identified. `_valid_tags`/`_year_sort_key` are
  module-level functions in `tags_service.py`, not methods, so promoting
  them to a shared location later is a pure move, not a redesign.

## Test strategy outline

`tests/plugin/services/test_zettel_parser.py` (Phase 0 acceptance,
`-k malformed_frontmatter`):

- `test_malformed_frontmatter_invalid_yaml_syntax_is_invalid_note` —
  header text that raises a PyYAML exception other than `ScannerError`
  (e.g. a duplicate-key `ConstructorError`, or a tab-indentation
  `ScannerError` already covered today) goes through `ZettelParser.parse_files`
  and lands in `invalid_files`, not `valid_zettels`.
- `test_malformed_frontmatter_non_string_title_is_invalid_note` — `title:
  42` and `title: [a, b]` each produce an invalid file via `parse_files`;
  a companion case with `title: 0` and `title: false` must still raise
  (falsy-but-non-string), proving the `is not None` branch ordering.
- `test_malformed_frontmatter_empty_title_falls_back_to_alt_title` —
  `title: ""` with a body `# Alt Title` still parses as valid, using
  `alt_title` (regression guard on the "don't raise on falsy-but-string"
  edge case above).
- `test_malformed_frontmatter_nonnumeric_sequence_is_invalid_note` —
  `sequence: not-a-number` produces an invalid file.
- `test_malformed_frontmatter_valid_note_parses_unchanged` — a note with
  no malformed fields still produces the same `ZettelMeta` as before this
  change (title, sequence, id, dates all set), guarding against the
  `parse_optional_metadata` signature change breaking the happy path.

Run first against the current baseline to confirm the new assertions fail
(malformed-YAML non-`ScannerError` case, non-string title, nonnumeric
sequence), then implement and confirm they pass — per the PRD's `uv run
pytest ... -k malformed_frontmatter` acceptance command.

`tests/plugin/services/test_tags_service.py` and
`tests/plugin/test_vault_compatibility.py` (Phase 1 acceptance,
`-k malformed_frontmatter`):

- `test_malformed_frontmatter_tag_map_ignores_unsupported_tags_value` —
  `tags: "not-a-list"` (a bare scalar) on one note, `tags: [python, 42, "",
  "ok"]` (mixed-type list) on another: `_create_tag_map` must include
  `"ok"`/`"python"` and exclude the scalar-tags note entirely and the `42`/
  `""` entries from the mixed list.
- `test_malformed_frontmatter_year_sort_key_handles_mixed_year_types` —
  metadata entries with `year: 2020` (int), `year: "1999"` (digit string),
  `year: true` (bool), `year: "not-a-year"` (non-digit string), and no
  `year` key at all: assert the sorted order places `1999` before `2020`
  before the three default-5000 entries (bool/non-digit/absent), and that
  none raises.
- `test_malformed_frontmatter_full_build_keeps_ordinary_pages` (in
  `test_vault_compatibility.py`, following the existing
  `TestInvalidZettelRendersAsMarkdown` pattern) — a small vault mixing: a
  valid zettel, a zettel with malformed `tags`, a non-zettel Markdown page
  with malformed fallback `tags`/`year`, and an invalid zettel (bad
  sequence). Assert the full build succeeds, every ordinary page renders,
  `validation.html` reports the invalid zettel, and `tags.md` contains the
  valid tags from both the zettel and the fallback-metadata page while
  omitting the malformed entries.

Add the `CHANGELOG.md` `### Fixed` entry in the same commit as the Phase 1
task, per the PRD's Phase 1 acceptance line.

## Review log

non-blocking (dispatch 1): negative-sign digit strings in year sorting (`_year_sort_key`, `str.isdecimal()`) fall to the 5000 default rather than sorting numerically. Unlikely in practice (zettelkasten years aren't BCE); not fixed.
question (dispatch 1): `sequence: true` is accepted via `int(True) == 1` rather than rejected, even though booleans are explicitly rejected for `year`. The design defers this citing the PRD's literal "cannot be parsed as an integer" wording; not fixed.
dispatch 1 (claude): cardinal-sin 0, blocker 0, non-blocker 1, question 1
non-blocking (dispatch 2, codex unavailable, claude fallback): the doc's "strict widening" claim for `yaml.YAMLError` doesn't enumerate which subclasses are newly caught (`ParserError`, `ComposerError`, `ConstructorError`, `ReaderError`); not fixed, informational only.
non-blocking (dispatch 2): the design doesn't restate the PRD's exact `uv run pytest ... -k malformed_frontmatter` acceptance commands verbatim per phase; the Test strategy section already maps 1:1 to both phases' acceptance lines, so left as-is.
question (dispatch 2): does the parser ever write a `"year"` key, so store-backed zettels hit `_year_sort_key` the same way as fallback metadata? Verified: `ZettelMeta.meta` (read via `Zettel.meta`, entities/zettel.py:47/146) is the raw parsed-YAML dict from `parse_yaml`, so a `year:` frontmatter key survives into `zettel.meta["year"]` unchanged, exactly like fallback metadata's raw dict (`rg -n '"year"' mkdocs_zettelkasten/plugin` shows no writer besides the one reader in `tags_service.py:136` — confirming it is a pass-through field, not parser-computed). No design change needed.
dispatch 2 (claude-fallback): cardinal-sin 0, blocker 0, non-blocker 2, question 1

