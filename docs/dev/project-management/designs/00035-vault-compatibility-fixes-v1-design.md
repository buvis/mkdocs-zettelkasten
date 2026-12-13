# Design: 00035 vault compatibility fixes

## Architecture fit

All three fixes land inside the existing plugin pipeline, with no new layers:

- **Invalid-note recovery** already lives at the parser boundary
  (`mkdocs_zettelkasten/plugin/services/zettel_parser.py` ->
  `mkdocs_zettelkasten/plugin/entities/zettel.py`). On current `master`,
  `Zettel._parse_core_metadata` already raises `ZettelFormatError` for a raw
  YAML date (or any non-integer) ID, and `ZettelParser.parse_files` already
  catches exactly that exception and routes the file to `invalid_files`
  (ordinary Markdown page, validation-report entry, no zettel features). This
  capability needs **no production code change** — Phase 0 is a regression
  test that locks the already-correct behavior in place (spike fact: "master
  (`298b423`): ids are now validated... raises `ZettelFormatError`").
- **Fence/alias fixes** live in `services/unlinked_mention_service.py`
  (mention search) and `adapters/page_links_to_zettels.py` (link adaptation),
  both already-existing, already-tested modules. Each gets a narrow bug fix
  in an existing private helper, no new module.
- **Collision fallback** lives in `plugin.py`'s `on_files` hook, which already
  owns the `Files` collection mutation pattern (it already removes/re-appends
  `EXCLUDED` files there). The fix extends that same hook, before
  `zettel_service.process_files` runs, per the PRD's "before zettel features
  or MkDocs navigation consume URLs."

## Module placement

All edits to existing files; no new modules.

- `mkdocs_zettelkasten/plugin/services/unlinked_mention_service.py` — fix
  `UnlinkedMentionService._find_mention_in_body`'s fenced-block handling.
- `mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py` — fix
  `adapt_page_links_to_zettels.process_match`'s title default.
- `mkdocs_zettelkasten/plugin/plugin.py` — add collision detection/resolution
  in `ZettelkastenPlugin.on_files`, as a new private method
  `_resolve_output_collisions(files, config)` called right after the
  `EXCLUDED`-files removal and before `self.zettel_service.process_files(...)`.
- `tests/plugin/test_vault_compatibility.py` — new file, the three PRD-named
  regressions (`invalid_zettel_renders_as_markdown`, the Phase 1 target tests
  already live in their own suites per the PRD's task list, so this file
  carries Phase 0's and Phase 2's acceptance tests).
- `tests/plugin/services/test_unlinked_mention_service.py`,
  `tests/plugin/adapters/test_page_links_to_zettels.py` — add the Phase 1
  regression cases to the existing suites (both already exist).
- `CHANGELOG.md` — one `Fixed` entry per `fix(...)` commit (three commits,
  three entries), per AGENTS.md.

## Interfaces & contracts

### Fix A — fenced whitespace-only lines (`unlinked_mention_service.py`)

`UnlinkedMentionService._find_mention_in_body` builds `body_clean` by walking
every character inside a ` ``` ... ``` ` fence and replacing non-newline
characters with `"\x00"`:

```python
body_clean = _FENCED_CODE.sub(
    lambda m: "".join("\n" if c == "\n" else "\x00" for c in m.group()), body
)
```

A fence line that is **whitespace-only in the source** (e.g. a single space)
becomes a line of `"\x00"` characters, which is NOT blank under
`_split_paragraphs`'s `line.strip() == ""` test, while the same line in the
**unmodified** `orig_paragraphs` pass IS blank. The two paragraph lists then
diverge in length, and `zip(orig_paragraphs, cleaned_paragraphs, strict=True)`
raises `ValueError` — this is the exact crash the spike recorded
(`zip(..., strict=True)` on mismatched paragraph lists).

**Fix (revised after dispatch 2 — see Review log)**: a uniform replacement
character (all-`"\x00"` or all-`" "`) cannot work, because it changes the
blank/non-blank status of lines that were not whitespace-only in the
source — e.g. a fence delimiter line like `` ```python `` is non-blank in
`orig_paragraphs` (literal backtick/text characters) but would turn fully
blank under an all-space fill, creating a NEW mismatch where none existed
before. The correct fix preserves each character's **whitespace-ness**,
masking only non-whitespace characters, so a line's blank/non-blank status
after masking exactly matches its blank/non-blank status before masking:

```python
body_clean = _FENCED_CODE.sub(
    lambda m: "".join(c if c.isspace() else "\x00" for c in m.group()), body
)
```

A line that was whitespace-only in the source (every character `.isspace()`,
including a run of plain spaces) stays whitespace-only after masking (every
character is left untouched), so it is blank under `line.strip() == ""` in
**both** `orig_paragraphs` and `cleaned_paragraphs` — the mismatch the spike
recorded. A line with any non-whitespace character (a fence delimiter, a
real code line) still has at least one `"\x00"` after masking, which is
non-blank, matching its non-blank status in `orig_paragraphs` — so no new
mismatch is introduced for lines that were already non-blank. `"\x00"`
cannot accidentally match `WIKI_LINK`, `MD_LINK`, or `_INLINE_CODE` (all
require non-whitespace delimiter characters: `[[`, `[`, `` ` ``), so
`_strip_syntax`'s later substitutions are unaffected — the masking still
prevents fenced code content from registering as a title/ID mention. No
signature change; `_find_mention_in_body`'s contract (`body: str, title_pat:
re.Pattern | None, title: str, id_pat: re.Pattern, id_str: str) -> str |
None`) is unchanged.

### Fix B — unaliased wiki link (`page_links_to_zettels.py`)

`process_match` resolves the link label with:

```python
title = m.groupdict().get("title", url)
```

`WIKI_LINK`'s `title` group is optional
(`(?:\|(?P<title>[^\]]+))?`). When a wiki link carries no `|alias` segment,
the regex still matches and `m.groupdict()` returns `{"title": None, ...}` —
the key is **present with value `None`**, so `dict.get("title", url)` returns
`None`, not the `url` default (the default only applies when the key is
**absent**). Line 49's `title + file_suffix` then does `None + ".md"` ->
`TypeError`, the exact crash the spike recorded ("`None + str`
(`title + file_suffix`) on a wikilink without a title").

**Fix**: use `or` to fall through on `None` as well as a missing key:

```python
title = m.groupdict().get("title") or url
```

(`MD_LINK`'s `title` group is mandatory per its pattern `\[(?P<title>.*?)\]`,
so it can only be `""`, never `None`, when the link text is empty — `or url`
is also the correct fallback there: an empty link label should behave as
"no label given", matching `WIKI_LINK`'s existing fallback instead of
rendering `[](...)`.) No signature change; `adapt_page_links_to_zettels`'s
public contract is unchanged.

Because `title` is shared by both the `WIKI_LINK` and `MD_LINK` substitution
passes (`_process`), this fix also changes behavior for an **empty-label
Markdown link** `[](url)`: today `title` stays `""` and such a link is left
unresolved as `[](url)` (the `title == url_with_suffix` checks at lines
48-49 never match an empty string); after the fix, `"" or url` makes `title`
fall through to `url` the same way a no-alias wiki link now does, so an
empty-label Markdown link to a zettel can resolve like any other unlabeled
link. This is a deliberate, in-scope consequence of the one-line fix (not a
second bug) — keeping `WIKI_LINK` and `MD_LINK` on divergent title-default
rules inside the same shared `process_match` would be the inconsistent
choice. It needs its own regression case (Test strategy outline, below).

### Fix C — asset/note output collision (`plugin.py`)

New private method on `ZettelkastenPlugin`:

```python
def _resolve_output_collisions(self, files: Files, config: MkDocsConfig) -> None:
    """Flatten a colliding documentation page's URL to avoid a directory
    clashing with a same-named static asset's output file."""
```

Called from `on_files`, immediately after the `EXCLUDED`-files removal block
and before `self.zettel_service.process_files(files, config)`:

```python
excluded = [f for f in files if f.inclusion is InclusionLevel.EXCLUDED]
for f in excluded:
    files.remove(f)
try:
    self._resolve_output_collisions(files, config)
    self.zettel_service.process_files(files, config)
    ...
```

Algorithm (runs only when `config["use_directory_urls"]` is truthy — a flat
site has no directory-vs-file collision class to begin with):

1. Build `dest_by_uri: dict[str, File] = {f.dest_uri: f for f in files}` —
   every included file's current flat destination path (MkDocs always
   populates `dest_uri`; for a directory-URL page this is already
   `<slug>/index.html`, for a static asset it is the asset's own path, e.g.
   `foo.tpl`). Also build `required_dirs: set[str]` holding every **ancestor**
   directory any file's `dest_uri` needs to exist (not just the immediate
   parent — `foo.tpl.html/child/index.html` needs both `foo.tpl.html/child`
   AND `foo.tpl.html` to exist as directories, and step 5's own fixture
   needs the latter caught):
   ```python
   required_dirs: set[str] = set()
   for uri in dest_by_uri:
       parent = posixpath.dirname(uri)
       while parent:
           required_dirs.add(parent)
           parent = posixpath.dirname(parent)
   ```
   (dispatch 3 finding: a single `posixpath.dirname(u)` pass only recorded
   the immediate parent, missing a shallower ancestor like `foo.tpl.html`
   when the colliding file sits two or more levels deep — see Review log.)
2. **Snapshot candidate pages before mutating** — `pages = [f for f in files
   if f.is_documentation_page() and f.inclusion is not
   InclusionLevel.EXCLUDED]` (mirrors the `excluded = [f for f in files if
   ...]` snapshot two lines above it; `Files.__iter__` walks a live internal
   list, so removing/appending `files` members while iterating `files`
   itself — rather than this separate snapshot — would skip or revisit
   entries). Iterate `pages`, never `files`, for the rest of this algorithm.
3. For each `page` in `pages`: compute its would-be parent directory name
   from its **destination path**, never its URL —
   `posixpath.dirname(page.dest_uri)` (dest_uri for a directory-URL page is
   already `<slug>/index.html`, so this yields `<slug>`). Using `dest_uri`
   instead of `page.url` matters: `File.url` is a browser-facing URL and may
   be percent-encoded for characters like spaces, while `dest_uri` and an
   asset's `dest_uri` are both plain filesystem-style paths — comparing a
   URL-encoded string against a raw one would silently miss a real
   collision whose source filename contains such a character (dispatch 2
   finding; see Review log). If an asset `asset = dest_by_uri.get(slug)`
   exists and `asset is not page` (the colliding static file occupies the
   exact path the page's directory would need), that page collides.
4. For each colliding page, rebuild its `File` in flat mode and splice it
   into `files` in place (mirrors the existing excluded-file
   remove/append pattern two lines above, so both mutations share one
   style):
   ```python
   from mkdocs.structure.files import File

   flat_file = File(
       path=page.src_path,
       src_dir=page.src_dir,
       dest_dir=page.dest_dir,
       use_directory_urls=False,
       inclusion=page.inclusion,
   )
   files.remove(page)
   files.append(flat_file)
   ```
   `File.src_dir`/`File.dest_dir` are the file's own stored directories
   (documented on the `File` class since the generated-files File API
   expansion), so this reconstructs the same source/destination roots with
   only `use_directory_urls` flipped — the same constructor shape already
   used by `tags_service.add_tags_file_to_build`/`outline_service`/
   `workflow_service`/`validation_service` for generated pages. **Pass
   `inclusion=page.inclusion` explicitly** — `File.__init__`'s `inclusion`
   keyword defaults to `InclusionLevel.UNDEFINED`, so omitting it would
   silently reset a page that was e.g. `DRAFT` back to the default level;
   this build only ever flattens an already-included documentation page, but
   the constructor call must still carry its real inclusion level forward.
   The flat page's new `dest_uri` becomes `<slug>.html` (e.g.
   `foo.tpl.html`), which no longer collides with the asset's `foo.tpl`.
   `page.url` is what inbound Markdown/wiki links resolve through
   (`page_links_to_zettels` looks up `f.url`/`f.src_path`, both still valid
   on the replacement `File`), so existing links keep resolving; only the
   destination route changes.
5. **Double-collision guard**: before step 4's splice, check two things the
   flat destination could conflict with:
   - `other = dest_by_uri.get(flat_file.dest_uri)` — some other file already
     occupies the exact flat path as a **file** (the PRD's own "both routes
     already occupied" error case).
   - `flat_file.dest_uri in required_dirs` — some other file's `dest_uri`
     needs the flat path to exist as a **directory**, at any ancestor depth
     (e.g. a third file at `foo.tpl.html/child/index.html` needs
     `foo.tpl.html` to BE a directory, not just its immediate parent
     `foo.tpl.html/child`; flattening `foo.tpl.md` to the leaf file
     `foo.tpl.html` would collide with that need even though no single
     file's `dest_uri` exactly equals `foo.tpl.html` — dispatch 2/3
     findings; see Review log). Find that `other` file by scanning
     `dest_by_uri` for any `dest_uri` that starts with
     `flat_file.dest_uri + "/"`.

   Either case raises
   `PluginError(f"Zettelkasten: output collision between {flat_file.src_uri} "
   f"and {other.src_uri} at {flat_file.dest_uri}")` — naming both source
   paths, failing the build per the PRD's Error case.
6. After a successful splice, update `dest_by_uri` to drop `page`'s old
   entry and add `flat_file.dest_uri -> flat_file`, and recompute
   `required_dirs` from the updated `dest_by_uri` (the same full
   ancestor-walk as step 1, over every remaining key), so a later `page` in
   the same `pages` loop is checked against this file's resolved state, not
   a stale snapshot.

`PluginError` import: `from mkdocs.exceptions import PluginError` (MkDocs'
existing plugin-error-and-fail-the-build type — no new exception class).
`posixpath` import: standard library, used instead of `os.path` per MkDocs'
own convention for `dest_uri`/`src_uri` manipulation (forward-slash paths
regardless of host OS).

## Data flow

`on_files` already runs once per build, synchronously, in this order:
EXCLUDED-files hide -> **(new) collision resolution** -> zettel/tag
processing -> feature compute/export -> relationship materialization ->
EXCLUDED-files restore. Collision resolution runs first among the mutations
so every downstream consumer (zettel parsing, tag indexing, feature
`compute()`/`export()`, nav building) sees the final, collision-free `Files`
collection — nothing needs to re-run or special-case a later rename. The two
other fixes (fence masking, wiki-link title) are purely internal to their own
function calls inside the existing per-page/per-mention data flow; no new
data moves between components.

## Reuse inventory

- `mkdocs.structure.files.File` constructor with `use_directory_urls=False` —
  already used identically for generated pages in
  `services/tags_service.py:120-125`, `services/outline_service.py:~67`,
  `services/workflow_service.py:~98`, `pipeline_context.py:~51`. Fix C reuses
  the exact same constructor shape, just on an existing source file instead
  of a generated one.
- The `files.remove(f)` / `files.append(f)` splice pattern — already used in
  `plugin.py:180-182` for `EXCLUDED` files. Fix C's collision splice follows
  the same pattern immediately below it.
- `mkdocs.exceptions.PluginError` — MkDocs' own build-failing exception;
  greps: `rg "PluginError"` across `mkdocs_zettelkasten/` returned nothing
  (this plugin does not raise it today), but it is the documented MkDocs
  mechanism for "fail the build with a clear message" and needs no local
  wrapper.
- `_strip_syntax`'s existing space-preserving contract — `Zettel._split_paragraphs`
  elsewhere in the codebase already treats whitespace-only lines as blank
  (`entities/zettel.py` `_split_paragraphs`); Fix A's whitespace-preserving
  mask brings `_FENCED_CODE`'s masking into alignment with that same
  "whitespace-only is blank" rule instead of inventing a new one.
- `File.src_dir`/`File.dest_dir` (stored on every `File` instance, per the
  generated-files File API expansion) — reused for Fix C's `required_dirs`/
  `posixpath.dirname` arithmetic instead of re-deriving directory names from
  `src_path`/`abs_src_path`, which use backslashes on Windows per MkDocs'
  own `src_path` deprecation notice; `dest_uri` is the forward-slash-safe
  attribute to compute on.
- Nothing found for "YAML date ID" / "date-id" handling to reuse beyond what
  `Zettel._parse_core_metadata` already does — greps tried: `rg -n "ZettelFormatError"`,
  `rg -n "int\(raw_id\)"`, `rg -n "_id_format|id_format"` across
  `mkdocs_zettelkasten/`. All confirm the boundary is already correct; Phase 0
  adds a test, not new reuse.

## Alternatives considered

**Fix A (fence masking):**
1. **Chosen**: mask only non-whitespace characters (`c if c.isspace() else
   "\x00"`), leaving whitespace characters untouched. Smallest diff that
   actually preserves blank/non-blank line status for every line, not just
   whitespace-only ones — the uniform-space and uniform-`\x00` variants both
   fail this (see rejected options below and dispatch-2 finding in Review
   log).
2. A uniform fill character, either all-`" "` or all-`"\x00"`. Rejected: both
   change a NON-whitespace-only line's blank status relative to
   `orig_paragraphs` — all-`" "` blanks out fence delimiter/code lines that
   were non-blank in the source; all-`"\x00"` is the original (pre-fix) bug,
   already shown to mismatch on whitespace-only lines. Neither variant can
   satisfy both constraints at once; only masking selectively by
   whitespace-ness can.
3. Normalize both paragraph lists' blank-line test to ignore `\x00` runs
   (e.g. `line.strip(" \x00") == ""`) instead of changing the fill character.
   Rejected: touches two call sites (`_split_paragraphs`'s blank check) for a
   masking artifact that a one-character fill-rule change avoids outright,
   and risks `\x00` leaking into a kept (non-blank) line's content if the
   regex boundary ever shifts.
4. Replace `zip(..., strict=True)` with `zip_longest` and skip unmatched
   trailing entries. Rejected: hides the real defect (the two passes should
   always agree on paragraph count) behind best-effort pairing, risking a
   silently wrong mention snippet instead of a clear crash during
   development; `strict=True` is a correctness assertion worth keeping once
   the actual mismatch is fixed.

**Fix B (wiki-link title default):**
1. **Chosen**: `m.groupdict().get("title") or url`. Smallest diff, matches
   the established `title or url` idiom already used at
   `page_links_to_zettels.py:40` for the initial assignment — this fix makes
   the *only* other title read in the function consistent with it.
2. Give `WIKI_LINK`'s `title` group a regex-level empty-string default
   instead of `None`. Rejected: `re` named groups cannot carry a non-`None`
   "no match" default; would require restructuring the pattern or
   post-processing every caller of `WIKI_LINK`, a much larger diff for the
   same outcome.

**Fix C (collision fallback):**
1. **Chosen**: detect in `on_files`, flatten the colliding page's `File` to
   `use_directory_urls=False`, re-splice into `files`, hard-fail on a
   residual double collision. Smallest diff that preserves the asset
   untouched (PRD requirement) and keeps the note reachable (PRD requirement)
   while staying inside the hook that already owns `Files` mutation.
2. Rename/move the static asset instead of the page. Rejected: the PRD
   requires "Preserve the original asset" bytes *and* route — moving the
   asset changes its URL, which is exactly what must not happen; only the
   note's URL is PRD-permitted to change.
3. Globally set `use_directory_urls: false` in `mkdocs.yml` for the whole
   site. Rejected: far larger blast radius (changes every page's URL
   scheme, breaking existing bookmarks/links site-wide) to fix one
   colliding pair; violates "Keep the source URI stable so inbound... links
   follow the new URL" scoped to the one note.

## Risks & edge cases

- **Likely next change 1**: PRD 00036 ("use mkdocs page URLs") changes how
  relationship links and JSON exports resolve URLs; Fix C's flattened page
  still exposes a normal `File.url`, so that PRD's consumers see an ordinary
  (if flat) URL and need no special case for a collision-resolved page — but
  that PRD's author should know flattening exists as a possible `File.url`
  shape to test against.
- **Likely next change 2**: PRD 00093 (paired verification against the real
  BIM vault) will hit any *further* collision pairs the synthetic fixture
  does not cover (e.g. two static assets with the same stem but different
  extensions, or a page colliding with a directory from a *third* file
  rather than a leaf asset) — the double-collision guard (step 4) turns an
  unanticipated case into a loud build failure naming both paths rather than
  a silent wrong output, which is the safe default for that follow-up to
  build on.
- **Edge case**: a page whose slug collides with an asset only once
  `use_directory_urls` is already `False` site-wide never reaches Fix C's
  check (guarded on `config["use_directory_urls"]`), because flat mode has
  no directory to collide with a file — this mirrors MkDocs' own URL model
  and needs no additional handling.
- **Edge case**: `config["site_url"]` unset (`""` or `None`) — EVERY link
  `page_links_to_zettels.py` rewrites, to EVERY page in the site, uses
  `new_url = config["site_url"] + f.url` (line 53), unconditionally and
  regardless of flattening. This means an unset `site_url` already breaks
  (or already works, by producing a root-relative URL) identically for a
  flattened collision note and for every ordinary zettel page alike — Fix C
  neither creates nor worsens this dependency; it is this codebase's
  existing, uniform link-resolution strategy. The colliding-note fixture
  (Test strategy outline, above) sets a canonical `site_url` deliberately,
  the same way any other link-resolution test in this suite would, not as a
  workaround for something Fix C specifically needs. Testing the adapter's
  general behavior under an unset `site_url` (dispatch 2/3 raised this
  twice) is a pre-existing gap in `page_links_to_zettels.py`'s OWN test
  coverage, orthogonal to the three crash/collision classes this PRD scopes
  — out of scope here, not deferred by oversight.
- **Risk**: the collision check's `posixpath.dirname(page.dest_uri)` assumes
  a directory-URL page's `dest_uri` has the form `<slug>/index.html`. This
  holds for every `use_directory_urls: true` page except the site root
  (`index.md`, `dest_uri` = `"index.html"` with no parent directory);
  `posixpath.dirname("index.html")` yields `""`, which cannot collide with
  any real asset `dest_uri` (`dest_uri` is never empty), so no special-case
  guard is needed for it.

## Test strategy outline

- `tests/plugin/services/test_unlinked_mention_service.py` — add a case with
  a fenced block containing a whitespace-only line, asserting
  `find_unlinked_mentions` returns normally (no `ValueError`) and still finds
  a mention in a paragraph after the fence; keep the existing
  `snippet_escapes`-style case passing unmodified.
- `tests/plugin/adapters/test_page_links_to_zettels.py` — add a wiki-link
  case with no `|alias` segment, asserting the returned title equals the
  target's resolved title (or the raw `url` when unresolved), never raises
  `TypeError`; and a second case for an empty-label Markdown link `[](url)`
  to a zettel, asserting it now resolves the same way (the deliberate
  consequence noted under Fix B above), distinct from the pre-existing case
  (if any) covering a non-empty Markdown label. Also assert, in the same
  pass, that an explicit wiki alias and a non-empty Markdown label are each
  still preserved verbatim and still HTML-escaped where applicable
  (dispatch-2 non-blocker: the existing suite's coverage of preserved,
  non-empty labels must stay green alongside the new empty/absent-label
  cases, not be assumed unaffected).
- `tests/plugin/test_vault_compatibility.py` (new) —
  - `invalid_zettel_renders_as_markdown`: a valid zettel, a page with no
    frontmatter ID, and a note with an unquoted YAML-date ID, run through
    `ZettelParser.parse_files`; assert the date-ID and no-ID files land in
    `invalid_files` (not `valid_zettels`), and a full `mkdocs build` places
    both as ordinary HTML pages plus a path-based `validation.html` entry,
    with the date-ID note absent from any zettel relationship list.
  - `colliding_note`: a fixture site with `use_directory_urls: true`, a
    canonical `site_url`, a static asset `foo.tpl`, and a valid zettel note
    `foo.tpl.md`. Assert: the asset's bytes and route are unchanged; the note
    renders at a flat `foo.tpl.html` route; an inbound Markdown link and a
    wiki link to the note both resolve to the flat route; an unrelated note's
    directory URL is unaffected; a second fixture where both the flat and
    directory routes are already occupied makes the build fail with a
    `PluginError` naming both source paths; and a third fixture adds a file
    whose own flat destination needs `foo.tpl.html` to exist as a
    **directory** (e.g. `foo.tpl.html/child.md`), asserting the build fails
    with a `PluginError` naming the flattened note and that file (the
    directory-vs-file double-collision guard, step 5 above). Include a
    filename containing a space (e.g. `foo bar.tpl` / `foo bar.tpl.md`) in
    one case to exercise the `dest_uri`-based (not URL-encoded) collision
    lookup.
- All three Phase exit criteria additionally require `make check`,
  `make test-e2e`, and `uv run mkdocs build --strict` for the public docs to
  pass (Phase 2 exit criteria), so the implementor runs those before the
  final commit of Phase 2.

## Review log

- Dispatch 1 non-blocking: empty-label `[](url)` Markdown links now resolve
  the same way as unaliased wiki links (deliberate consequence of Fix B,
  not a second defect) — addressed by adding a dedicated regression test
  rather than changing the fix (see Fix B and Test strategy outline above).
- Dispatch 1 question: with the mutate-during-iteration fix applied (snapshot
  `pages` before the loop), does a flattened page ever need re-examination
  within the same `on_files` call? No — each page is visited exactly once
  from the `pages` snapshot; `dest_by_uri` is updated incrementally (step 6)
  only to keep *later* pages' collision checks correct, not to revisit this
  one.
dispatch 1 (claude): cardinal-sin 0, blocker 2, non-blocker 1, question 1
- Dispatch 2 (codex) blocker, fixed: uniform-fill fence masking (space or
  `\x00` for every character) still mismatched paragraph blank-status for
  non-whitespace-only fence lines; fixed by masking only non-whitespace
  characters, preserving each line's original whitespace-ness (Fix A,
  above).
- Dispatch 2 (codex) blocker, fixed: the collision lookup compared a
  URL-encoded `page.url` against a raw `dest_uri` key, which could miss a
  real collision for a source filename with a URL-unsafe character (e.g. a
  space); fixed by deriving the candidate directory from `page.dest_uri`
  (`posixpath.dirname`) throughout, never from `.url` (Fix C step 3, above).
- Dispatch 2 (codex) blocker, fixed: the double-collision guard only caught
  an exact `dest_uri` file match, missing the case where the flattened
  path is needed as a **directory** by a third file; fixed by also checking
  `required_dirs` (Fix C steps 1, 5, 6, above).
- Dispatch 2 (codex) non-blocker, addressed: explicit wiki-alias and
  non-empty Markdown-label preservation were not named in the test
  strategy even though Fix B touches the shared label-resolution code path;
  addressed by adding explicit preservation assertions to the same test
  pass (Test strategy outline, above) rather than changing the fix.
- Dispatch 2 (codex) blocker, rejected: "inbound wiki links can still point
  to the wrong route without `site_url`" — the cited formula
  (`config["site_url"] + f.url` in `page_links_to_zettels.py:53`) is
  existing, untouched code that applies identically to **every** link to
  **every** page, flattened or not; Fix C does not introduce, worsen, or
  depend on this behavior (a flattened page's `f.url` is exactly as
  well-formed as any other page's). This is a pre-existing site-wide
  limitation already named in Risks & edge cases above ("`site_url`
  unset..."), out of scope for a PRD that fixes three named crash/collision
  classes, not the adapter's general link-resolution strategy.
dispatch 2 (codex): cardinal-sin 0, blocker 4, non-blocker 1, question 0
- Dispatch 3 (codex verification) confirmed Fix A and Fix C step 3 sound as
  written.
- Dispatch 3 (codex) blocker, fixed: `required_dirs` built from a single
  `posixpath.dirname(u)` pass only recorded each file's immediate parent,
  missing a shallower ancestor (e.g. `foo.tpl.html` when the colliding file
  lives at `foo.tpl.html/child/index.html`, two levels down); fixed by
  walking every ancestor directory, not just the immediate parent (Fix C
  steps 1, 5, 6, above).
- Dispatch 3 (codex) blocker, rejected (reaffirmed): re-raised the
  `site_url`-unset concern against the rejection of dispatch 2's blocker 4.
  Upheld: `page_links_to_zettels.py:53`'s `config["site_url"] + f.url`
  formula is unconditional and uniform across every page in the site, not
  conditioned on flattening in any way — an unset `site_url` is identically
  a no-op-or-break for a flattened collision note and for any ordinary
  zettel page. Fix C cannot introduce, worsen, or be the fix for a
  site-wide, pre-existing adapter behavior that has nothing to do with
  output-path collisions (expanded rationale: Risks & edge cases above).
result: ok
