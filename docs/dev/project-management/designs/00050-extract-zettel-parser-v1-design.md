# Design: Extract the Zettel parser from the entity

## Architecture fit

This is a pure intra-layer move inside the plugin's `entities/` and
`services/` layers (`AGENTS.md` invariant 6, `[ASPIRATIONAL -> 00050]`):
parsing logic currently hosted by `entities/zettel.py` moves to
`services/zettel_parser.py`, where `plugin.py`'s data-flow docs already say
parsing belongs ("Entity holds data, parser parses"). No new layer, no new
module, no change to `on_files` orchestration or to `RelationshipMaterializer`
(invariant 5, `[HOLDS]`) — `ZettelRelationships` is untouched and still
materialized once, after parsing, exactly as today.

## Module placement

- **Edit** `mkdocs_zettelkasten/plugin/entities/zettel.py`: delete the
  "Parsing (static helpers)" section (lines 260-540 in the current file,
  everything from `_build_meta` through `_get_mtime`). Keep the dataclasses
  (`ZettelMeta`, `ZettelRelationships`), `ZettelFormatError`, `Zettel`'s
  properties, `__hash__`/`__eq__`, and `from_parts`. `Zettel.__init__` becomes
  a thin delegate (below). Drop the now-unused imports this section alone
  used: `yaml`, `yaml.scanner.ScannerError`, `html`, `re` (`re` is reused
  nowhere else in the trimmed file — verify at edit time), `convert_string_to_date`,
  `parse_frontmatter`, `GitUtil`, `MD_LINK`/`WIKI_LINK`, `truncate_around`.
  Keep `logging`, `dataclasses`, `TYPE_CHECKING`/`TypedDict`, `ZoneInfo`
  (used by `ZettelMeta._tz`'s default factory), `ZettelkastenConfig`,
  `MOC_ROLES`.
- **Edit** `mkdocs_zettelkasten/plugin/services/zettel_parser.py`: add a new
  `staticmethod` `build_meta` (the moved `_build_meta`, renamed — see
  Interfaces) plus the twelve staticmethods it calls, verbatim bodies, with
  every internal `Zettel._foo(...)` call rewritten to `ZettelParser._foo(...)`.
  `ZettelParser.parse_files` keeps its existing signature and body.
- **No new files.** `ZettelMeta`, `ZettelRelationships`, `ZettelFormatError`,
  `Zettel` keep their existing import path
  (`mkdocs_zettelkasten.plugin.entities.zettel`) — nothing downstream
  (`zettel_service.py`, `relationship_materializer.py`, features, adapters)
  changes its imports.

## Interfaces & contracts

**Entity (`entities/zettel.py`):**

```python
class Zettel:
    def __init__(
        self,
        abs_src_path: Path,
        src_path: str,
        zettel_config: ZettelkastenConfig | None = None,
    ) -> None:
        cfg = zettel_config or ZettelkastenConfig()
        meta = ZettelParser.build_meta(abs_src_path, src_path, cfg)
        self._meta = meta
        self._rels = ZettelRelationships()
```

Import `ZettelParser` **inside `__init__`** (function-local import), not at
module level — `services/zettel_parser.py` imports `Zettel` from this module
already (`from mkdocs_zettelkasten.plugin.entities.zettel import Zettel,
ZettelFormatError`), so a module-level import back from the entity would be
circular (PRD Risks: "Circular import"). `from_parts` is unchanged and is the
seam the parser uses to hand a populated `ZettelMeta` back without touching
`__init__`'s signature at all — in practice `ZettelParser.parse_files` can
either keep calling `Zettel(abs_src_path, src_path, zettel_config=...)` (via
the thin delegate above) or call `ZettelParser.build_meta(...)` directly and
wrap the result with `Zettel.from_parts(meta)`. Keep `parse_files` calling the
`Zettel(...)` constructor unchanged — do not introduce the `from_parts` path
in `parse_files` itself, since the PRD's acceptance criteria name no change
to `ZettelParser.parse_files`'s body beyond what the retarget task requires.

**Parser (`services/zettel_parser.py`), new staticmethods, same bodies and
signatures as today's `Zettel` staticmethods, moved and renamed by dropping
the leading underscore (none are part of any public contract — all were
`Zettel._foo`, private helpers only `Zettel` itself called):**

```python
class ZettelParser:
    @staticmethod
    def build_meta(
        abs_src_path: Path,
        src_path: str,
        cfg: ZettelkastenConfig,
    ) -> ZettelMeta: ...  # was Zettel._build_meta

    @staticmethod
    def parse_yaml(header: str, path: Path) -> dict: ...  # was _parse_yaml
    @staticmethod
    def find_alt_title(body: list[str]) -> str: ...  # was _find_alt_title
    @staticmethod
    def extract_links(
        body: list[str],
    ) -> tuple[list[str], dict[str, str]]: ...  # was _extract_links
    @staticmethod
    def split_paragraphs(body: list[str]) -> list[str]: ...  # was _split_paragraphs
    @staticmethod
    def make_snippet(paragraph: str, match: re.Match) -> str: ...  # was _make_snippet
    @staticmethod
    def parse_core_metadata(
        meta: dict,
        alt_title: str,
        path: Path,
        cfg: ZettelkastenConfig,
    ) -> tuple[int, str]: ...  # was _parse_core_metadata
    @staticmethod
    def parse_optional_metadata(
        meta: dict,
        cfg: ZettelkastenConfig,
    ) -> tuple[
        str | None, str | None, str | None, str | None, int | None
    ]: ...  # was _parse_optional_metadata
    @staticmethod
    def generate_filename_title(
        path: Path, id_format: str
    ) -> str: ...  # was _generate_filename_title
    @staticmethod
    def determine_last_update_date(
        meta: dict,
        zettel_id: int,
        path: Path,
        rel_path: str,
        cfg: ZettelkastenConfig,
    ) -> str: ...  # was _determine_last_update_date
    @staticmethod
    def get_initial_candidate_date(
        meta: dict,
        zettel_id: int,
        cfg: ZettelkastenConfig,
    ) -> dt.datetime: ...  # was _get_initial_candidate_date
    @staticmethod
    def get_revision_date(
        path: Path, tz: ZoneInfo
    ) -> dt.datetime: ...  # was _get_revision_date
    @staticmethod
    def get_mtime(path: Path, tz: ZoneInfo) -> dt.datetime: ...  # was _get_mtime
```

Every call site inside these bodies that referenced `Zettel._other_helper(...)`
is rewritten to `ZettelParser.other_helper(...)` (e.g. `_build_meta`'s calls
to `Zettel._parse_yaml`, `Zettel._extract_links`, `Zettel._find_alt_title`,
`Zettel._parse_core_metadata`, `Zettel._determine_last_update_date`,
`Zettel._parse_optional_metadata`; `_extract_links`'s calls to
`Zettel._split_paragraphs`/`Zettel._make_snippet`; `_make_snippet`'s none;
`_parse_core_metadata`'s call to `Zettel._generate_filename_title`;
`_determine_last_update_date`'s calls to `Zettel._get_initial_candidate_date`/
`Zettel._get_revision_date`; `_get_revision_date`'s call to `Zettel._get_mtime`).
`ZettelFormatError` is still raised from these bodies — import it from
`entities.zettel` as `zettel_parser.py` already does.

**New imports `zettel_parser.py` needs** (currently absent there, present only
in `entities/zettel.py` today): `datetime as dt`, `html`, `re`,
`yaml`/`yaml.scanner.ScannerError`, `zoneinfo.ZoneInfo`,
`mkdocs_zettelkasten.plugin.constants.MOC_ROLES` is **not** needed (that stays
entity-side, `is_moc` is untouched), `utils.date_utils.convert_string_to_date`,
`utils.frontmatter.parse_frontmatter`, `utils.git_utils.GitUtil`,
`utils.patterns.MD_LINK`/`WIKI_LINK`, `utils.snippet_utils.truncate_around`.

**Snippet escaping (Feature: Preserve snippet HTML escaping):** `make_snippet`
keeps the exact body of today's `_make_snippet` — the `html.escape` calls on
`prefix`, `escaped_link` (the link text) and `suffix` before the `<mark>`
insertion — unmoved logic, only the module and name change. No new escaping
code; the existing test suite plus the new `test_snippet_escapes_script_tag`
(Phase 0) are the only verification this feature needs.

**`GitUtil` patch retarget:** every test that patches
`"mkdocs_zettelkasten.plugin.entities.zettel.GitUtil.is_tracked"` or
`"...GitUtil.get_revision_date_for_file"` must retarget to
`"mkdocs_zettelkasten.plugin.services.zettel_parser.GitUtil.is_tracked"` /
`"...zettel_parser.GitUtil.get_revision_date_for_file"` — `unittest.mock.patch`
patches the name in the module that imports it, and after the move that
module is `zettel_parser`, not `entities.zettel`, since `entities/zettel.py`
drops the `GitUtil` import entirely.

## Data flow

Unchanged at every call site outside the two touched files.
`ZettelParser.parse_files(files, zettel_config)` still returns
`(valid_zettels, invalid_files)` to `ZettelService` (`on_files`), which still
hands zettels into `ZettelStore`, and `RelationshipMaterializer.materialize_all`
still runs after parsing completes, reading `ZettelMeta`/writing
`ZettelRelationships` exactly as before (invariant 3, `[HOLDS]`). Inside the
moved code, the call graph is identical — `build_meta` calls the same helpers
in the same order it does today, now as `ZettelParser.foo` instead of
`Zettel._foo`, and returns the same `ZettelMeta`. `Zettel.__init__` becomes a
one-line forward to `ZettelParser.build_meta` instead of calling `self._build_meta`
(today it already calls its own staticmethod via `self._build_meta`, so this
is a cross-module call where before it was intra-class).

## Reuse inventory

- `mkdocs_zettelkasten/plugin/services/zettel_parser.py` — the existing (empty)
  seam. `ZettelParser.parse_files` is reused unchanged; the new static methods
  are added beside it in the same class.
- `Zettel.from_parts` (`entities/zettel.py:115-124`) — already the hand-over
  seam the PRD names; not newly built, only newly *usable* from outside the
  class now that `ZettelMeta` is built by a sibling module instead of `self`.
- `~/.claude/rules-library/rationalizations.md` is absent on this host, so
  the reuse sweep used plain verb/noun pairs instead of its synonym sets:
  `rg -n "_build_meta|_parse_yaml|_extract_links|_make_snippet" mkdocs_zettelkasten`
  confirms every call site of the methods being moved is inside
  `entities/zettel.py` and `tests/` (patch targets only) — nothing else in
  `mkdocs_zettelkasten/` calls these staticmethods directly, so the move has
  no other production call site to update beyond the entity and the parser.
  `rg -n "class ZettelParser|def parse_" mkdocs_zettelkasten/plugin/services/zettel_parser.py`
  confirms today's file is exactly the one-method shell the PRD describes —
  nothing else to reconcile there.
- No new parsing logic is written; nothing to search for beyond confirming
  the move's boundaries above.

## Alternatives considered

1. **(chosen) Move the staticmethods verbatim, rename by dropping the leading
   underscore, keep `Zettel.__init__` as a one-line delegate.** Smallest diff
   that satisfies the PRD's "no behavior change" success metric and its LOC
   target; every helper keeps its own name and shape, so the git history
   this PRD cites (#2 churn file, 25 commits) stays attributable to the same
   logical units post-move.
2. **Smallest-diff variant: move the methods but keep the leading underscore
   (`ZettelParser._build_meta` etc.) instead of renaming.** Marginally
   smaller diff (no rename), but it misrepresents the result: these are the
   parser's *public* operations once they live in `services/zettel_parser.py`
   next to the already-public `parse_files` — leaving them prefixed with `_`
   reads as private-inside-ZettelParser, which they are not meant to be (a
   future PRD, e.g. a frontmatter-type validator, is a plausible caller of
   `parse_yaml` directly). Rejected: costs nothing to rename now, costs a
   second rename-only PRD later if deferred.
3. **Introduce a `ParsedZettel`/intermediate DTO so the parser never imports
   `ZettelMeta` from the entity module, fully inverting the dependency.**
   Rejected: the PRD's Dependency Graph already settles this the other way
   (entity depends on parser, parser depends on nothing new) and its
   Interfaces section fixes `ZettelMeta`/`ZettelFormatError` as entity-owned,
   unchanged names and import path. A DTO layer is a larger diff for no
   requirement in this PRD and would itself need the next PRD's attention
   (00070, single-config-source) to avoid duplicating `ZettelkastenConfig`
   wiring. Out of scope here.

## Risks & edge cases

- **Circular import** (PRD-named risk): `services/zettel_parser.py` imports
  `Zettel`/`ZettelFormatError` from `entities/zettel.py` at module level today;
  after the move `entities/zettel.py` must import `ZettelParser` from
  `services/zettel_parser.py` to implement `__init__`'s delegate. A
  module-level import on either side closes the cycle. Fix: import
  `ZettelParser` **inside** `Zettel.__init__` (function-local), not at module
  level — Python resolves it lazily on first call, after both modules have
  finished loading. Confirmed necessary and sufficient: `zettel_parser.py`'s
  own module-level import of `Zettel` has nothing to wait on, since
  `entities/zettel.py` no longer imports `zettel_parser` at its own module
  level.
- **`GitUtil` patch count is 17 across 8 files, not 16 across 7** (measured
  this session, `rg -n "plugin\.entities\.zettel\.GitUtil" tests`): the PRD's
  task 1.1 names 7 files; `tests/plugin/test_vault_compatibility.py:101` is an
  eighth, patching `GitUtil.is_tracked` the same way. The task's own Premise
  line covers this ("If the count differs, retarget what exists and report
  the difference") — retarget all 8 files' patches, including this one, and
  report the count difference in the task's completion note. No design
  change needed; flagging so the work session does not stop at 7.
- **Next likely changes this design should not box in:** (1) PRD 00055
  (validate frontmatter types) will add validation logic — it belongs beside
  `parse_yaml`/`parse_core_metadata` in the parser, which is now possible
  because that's where parsing already lives; this design does not add any
  parser-internal coupling that would resist a new validation step between
  `parse_yaml` and `parse_core_metadata`. (2) PRD 00070 (single config
  source) will want every `cfg.<field>` read centralized — the moved methods
  keep taking `cfg: ZettelkastenConfig` as a plain parameter, same as today,
  so that PRD can change how `cfg` is obtained without touching these
  signatures. (3) A future parser method could reasonably need to report
  which specific field failed (structured errors, not just `ZettelFormatError`
  with a string) — this design keeps `ZettelFormatError` exactly as-is,
  deferring that to whichever PRD asks for it.
- **Hidden output change** (PRD-named risk): covered by the PRD's own Phase 2
  site-diff gate; no design mitigation beyond moving the bodies verbatim
  (no logic rewrite, only renames and the module boundary).

## Test strategy outline

- Phase 0's new `test_snippet_escapes_script_tag` in
  `tests/plugin/services/test_zettel_parser.py` targets whichever call the
  test suite uses to reach snippet building — since `ZettelParser` has no
  `make_snippet`-calling entry point of its own in today's file, the test
  must go through `Zettel(...)`/`ZettelParser.parse_files` end-to-end (parse a
  fixture note whose body holds `<script>alert(1)</script>` beside a link,
  then assert on `zettel.link_snippets[url]`), not call `make_snippet`
  directly — matching the PRD's own acceptance wording ("The test parses a
  note...").
- Existing tests in `tests/plugin/entities/test_zettel.py`,
  `test_zettel_last_updated_date.py`, `test_zettel_composition.py`, and the
  four `tests/plugin/services/test_*.py` files the PRD names are the
  regression net for "same ids, titles, links, snippets, dates" — unchanged
  assertions, only `GitUtil` patch targets move (see Risks).
- The Phase 2 site diff (`site/before` vs `site/after`) is the end-to-end
  proof that no rendered page changed; this design adds no test beyond what
  the PRD's own Phase 0/1/2 acceptance criteria already specify.

## Review log

- non-blocker: `services/unlinked_mention_service.py:97` has a comment
  `See also: Zettel._split_paragraphs (...)` that will reference a name that
  no longer exists after the move (`ZettelParser.split_paragraphs`). Not a
  behavior change, but the moving task should update this comment.
- non-blocker: the function-local `import ZettelParser` inside `Zettel.__init__`
  re-resolves via `sys.modules` on every zettel instantiation; negligible cost
  (sub-millisecond even at thousands of zettels), informational only.
- question: PRD Phase 1's acceptance Premise line still says "7 files"; the
  design's Risks section already corrects this to 8 and tells the work
  session not to stop at 7 — confirm the implementor reads Risks, not just
  the task bullet.
- question: Alternative 2's rejection (keep `_`-prefix) leans on a judgment
  call (future caller in PRD 00055) rather than a strict "pure refactor"
  reading; disclosed explicitly in the alternative's own write-up, not a
  hidden decision.
dispatch 1 (claude): cardinal-sin 0, blocker 0, non-blocker 2, question 2
dispatch 2: codex unavailable, Claude fallback
- non-blocker: no direct unit tests are added for the newly-public
  `ZettelParser` staticmethods (`parse_yaml`, `extract_links`, etc.); they
  stay exercised only transitively through `Zettel(...)`/`parse_files`, same
  as today. Consistent with "pure refactor, no behavior change"; worth a
  follow-up PRD if these gain direct callers later.
dispatch 2 (claude-fallback): cardinal-sin 0, blocker 0, non-blocker 1, question 0
