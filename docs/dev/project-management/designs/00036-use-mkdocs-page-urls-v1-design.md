# Design: Use MkDocs page URLs for links and exports

## Architecture fit

`on_files` already runs `_resolve_output_collisions` before `zettel_service.process_files`
(`plugin.py:186-187`), so by the time `PipelineContext` is built, every `File` in `files`
carries its final `dest_uri`/`url` (flat or directory, including 00035's per-collision flat
fallback). This work adds one lookup, built once in `on_files` right after collision
resolution, and threads it through `PipelineContext` so every renderer and exporter reads
destinations from it instead of re-deriving a URL from `rel_path` + `file_suffix`. No new
pipeline phase, no new feature — this is a substitution inside the existing `on_files` /
`on_page_markdown` data flow (`AGENTS.md` invariant 3: materialization still happens once,
in `on_files`).

## Module placement

- **Edit** `mkdocs_zettelkasten/plugin/pipeline_context.py` — add `url_by_rel_path:
  dict[str, str]` field to `PipelineContext` and a `url_for(rel_path: str) -> str` method.
- **Edit** `mkdocs_zettelkasten/plugin/plugin.py` — build the lookup in `on_files` right
  after `_resolve_output_collisions` returns, pass it into `PipelineContext(...)`.
- **Edit** `mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py` — resolve via a
  source-relative Markdown link (`mkdocs.utils.get_relative_url(f.src_uri,
  page.file.src_uri)`, letting MkDocs's own link treeprocessor do the final resolution)
  when `site_url` is unset, absolute `site_url + f.url` when set; split/re-append `#fragment`
  and pass a pure-anchor link through unresolved.
- **Edit** `mkdocs_zettelkasten/plugin/adapters/transclusion.py` — add `files: Files` and
  `page: Page` parameters (keep `site_url: str | None`); resolve the embed header link via
  `File.url_relative_to` when `site_url` is unset (a raw-HTML header is never re-processed
  by MkDocs's treeprocessor, so this one computation is final); HTML-escape `display_title`
  and the href.
- **Edit** `mkdocs_zettelkasten/plugin/services/page_transformer.py` — pass `files` and
  `page` into `adapt_transclusion` instead of `site_url=config["site_url"]`.
- **Edit** `mkdocs_zettelkasten/plugin/services/relationship_materializer.py` — replace
  `_zettel_url(rel_path, file_suffix)` with `ctx.url_for(rel_path)`; drop the `file_suffix`
  parameters that existed only to feed `_zettel_url`.
- **Edit** `mkdocs_zettelkasten/plugin/services/graph_exporter.py` — `GraphExporter.export`
  takes `url_for: Callable[[str], str]` instead of `file_suffix`.
- **Edit** `mkdocs_zettelkasten/plugin/services/preview_exporter.py` — `PreviewExporter.export`
  takes `url_for: Callable[[str], str]` instead of `file_suffix`.
- **Edit** `mkdocs_zettelkasten/plugin/features/graph_feature.py`,
  `preview_feature.py`, `suggestion_feature.py` — call sites pass `ctx.url_for` instead of
  `ctx.config.file_suffix`.
- **New** `tests/plugin/test_page_urls.py`.
- **Edit** `CHANGELOG.md` — one `Fixed` entry in the fix commit (Phase 1 task).

## Interfaces & contracts

```python
# mkdocs_zettelkasten/plugin/pipeline_context.py
@dataclass
class PipelineContext:
    ...
    url_by_rel_path: dict[str, str] = field(default_factory=dict)

    def url_for(self, rel_path: str) -> str:
        """Site-relative URL (File.url) for a zettel's rel_path.

        Falls back to the old directory-URL derivation only if rel_path is
        absent from the map (never true for a zettel in the current build —
        the map is built from the same `files` the store was built from).
        """
        if rel_path in self.url_by_rel_path:
            return self.url_by_rel_path[rel_path]
        logger.warning(
            "No File.url for rel_path %s; falling back to directory-URL guess", rel_path
        )
        return rel_path.removesuffix(self.config.file_suffix) + "/"
```

`url_for`'s fallback uses `self.config.file_suffix` (the plugin's configured suffix, not a
literal `.md`) — a customized `file_suffix` must not silently break the never-expected
fallback path.

`url_by_rel_path` is built from `files` right after `_resolve_output_collisions`, while
the `on_files` hook's EXCLUDED files are still hidden (`plugin.py:182-184`, restored in the
`finally` at 210-213). Excluded files are therefore absent from the map by construction —
correct, since an excluded file is never a zettel and never a link/backlink target, so
`url_for` is never called with its `rel_path`.

```python
# mkdocs_zettelkasten/plugin/plugin.py, inside on_files, after _resolve_output_collisions
url_by_rel_path = {f.src_path: f.url for f in files}
self._ctx = PipelineContext(
    ...,
    url_by_rel_path=url_by_rel_path,
)
```

`File.src_path` is the same string `Zettel.rel_path` is built from
(`ZettelParser.parse_files` passes `file.src_path` straight into `ZettelMeta.rel_path`,
`zettel.py:311`), so the map key always matches. Built once per `on_files` run — rebuilt
every call per invariant 5 (`AGENTS.md`), nothing persists across rebuilds.

```python
# mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py
def adapt_page_links_to_zettels(
    markdown: str,
    page: Page,
    config: MkDocsConfig,
    files: Files,
    zettel_lookup: Callable[[str], Zettel | None],
    file_suffix: str = ".md",
) -> str:
    ...
    url_path, _, fragment = url.partition("#")
    if not url_path:
        # Pure same-page anchor (`[Jump](#section)`): no file to resolve, and MkDocs's
        # own treeprocessor already handles a same-page `#fragment` href untouched.
        return f"[{title}]({url})"
    for f in files:
        url_with_suffix = (
            url_path + file_suffix if not url_path.endswith(file_suffix) else url_path
        )
        ...
        if url_with_suffix in f.src_path:
            ...
            site_url = config["site_url"]
            if site_url:
                new_url = site_url.rstrip("/") + "/" + f.url
            else:
                from mkdocs.utils import get_relative_url

                new_url = get_relative_url(f.src_uri, page.file.src_uri)
            if fragment:
                new_url = f"{new_url}#{fragment}"
            return f"[{title}]({new_url})"
```

No signature change here — `page` and `files` are already parameters; only the `new_url`
construction changes, plus the fragment split/re-append and the empty-path guard above.

**Strict-build link validation (corrected after dispatch-3 verification caught a real bug
in an earlier draft).** The earlier draft emitted `f.url_relative_to(page.file)` — a
URL-space-relative string computed from both files' already-final `File.url` — directly as
the Markdown link target. That is wrong: MkDocs's `_RelativePathTreeprocessor`
(`mkdocs/structure/pages.py`) runs on every rendered `<a href>` produced from Markdown
syntax (not raw HTML — see the transclusion note below) and resolves a relative href as a
path relative to the current page's **source** `src_uri`, via
`_target_uri(src_uri, path) = posixpath.join(dirname(src_uri), path)`, THEN re-emits the
final href itself via `get_relative_url(target_file.url, self.file.url)` — the same
computation a resolved href would need, but done a second time. Handing it an
already-URL-relative string makes the treeprocessor treat that URL-space path as a
source-space path, which resolves to the wrong file or, for a path with no matching source
file (exactly the flat/collision-fallback case this PRD cares about), fails strict-mode
validation (`Doc file ... contains a link ... but the target is not found`). The fix:
emit a **source-relative Markdown link** to the target's `src_uri` —
`mkdocs.utils.get_relative_url(f.src_uri, page.file.src_uri)` — and let MkDocs's own
treeprocessor do the one correct resolution to `target_file.url`, exactly as it already
does for a hand-written `[text](other.md)` link. This also means the no-`site_url` branch
no longer needs `File.url_relative_to` at all — it needs the source-relative path, not the
URL-relative one. `Success Criteria`'s `uv run mkdocs build --strict` requirement is
covered by running both `test_page_urls.py` builds (Phase 0 and Phase 1) with
`strict: true` in their fixture configs, so a regression here fails the test suite rather
than only being asserted by argument.

**Fragment preservation (PRD Must-have, previously silently broken).** Today's code builds
`url_with_suffix` from the *whole* captured `url` group, including any `#section` the
author wrote (`[[note#section]]` or `[title](note.md#section)`). `WIKI_LINK`'s and
`MD_LINK`'s `url` group both capture the fragment verbatim (`utils/patterns.py:4-7` has no
fragment-stripping group), so `url_with_suffix` becomes e.g. `"note#section.md"`, which
never matches any `f.src_path` substring — the link falls through to the unresolved
`return f"[{title}]({url})"` branch today. The fix splits `url` into `url_path`/`fragment`
via `str.partition("#")` *before* building `url_with_suffix`, matches on `url_path`, and
re-appends `#{fragment}` to the resolved `new_url`. This is a pre-existing bug the PRD's
"preserve URL fragments" Must-have surfaces, not a regression this design introduces — it
is fixed here because the PRD requires it and the fix sits on the same line being touched
anyway.

**Transclusion headers are raw HTML, never re-processed by the treeprocessor above.** The
embed header (`<div class="zettel-embed-header"><a href=...>`) is inserted as a literal raw
HTML string into the Markdown source. Python-Markdown's default HTML-block handling stashes
a raw HTML block verbatim (`htmlStash`) and re-inserts it into the final output unparsed —
it is never turned into a real `<a>` tree element, so `_RelativePathTreeprocessor` (which
only walks elements Markdown itself parsed) never sees or rewrites it. `File.url_relative_to`
is therefore still correct here: this href is the final, only computation of its URL, with
no second resolution pass to collide with.

```python
# mkdocs_zettelkasten/plugin/adapters/transclusion.py
def adapt_transclusion(
    markdown: str,
    zettel_lookup: Callable[[str], Zettel | None],
    files: Files,
    page: Page,
    site_url: str | None,
    file_suffix: str = ".md",
    *,
    strip_heading: bool = True,
    max_embed_depth: int = 5,
    _depth: int = 0,
    _embed_stack: frozenset[str] | None = None,
) -> str:
    def _process(text: str) -> str:
        return EMBED_LINK.sub(
            lambda m: _resolve_embed(
                m,
                zettel_lookup,
                files,
                page,
                site_url,
                file_suffix,
                strip_heading,
                max_embed_depth,
                _depth,
                _embed_stack or frozenset(),
            ),
            text,
        )

    return process_outside_code_blocks(markdown, _process)


def _resolve_embed(
    m: Match,
    zettel_lookup: Callable[[str], Zettel | None],
    files: Files,
    page: Page,
    site_url: str | None,
    file_suffix: str,
    strip_heading: bool,
    max_embed_depth: int,
    depth: int,
    embed_stack: frozenset[str],
) -> str:
    ...
    target_file = next((f for f in files if f.src_path == zettel.rel_path), None)
    if target_file is None:
        link_url = url
    elif site_url:
        link_url = site_url.rstrip("/") + "/" + target_file.url
    else:
        link_url = target_file.url_relative_to(page.file)
    display_title = title_override or zettel.title
    header = (
        '<div class="zettel-embed-header">'
        f'<a href="{html.escape(link_url, quote=True)}">{html.escape(display_title)}</a>'
        "</div>"
    )
```

**`site_url` stays a parameter**, typed `str | None` to match `config["site_url"]`'s actual
type (correction from an earlier draft of this design, which both dropped the parameter on
the mistaken premise that an embed header link is never absolute, and then — once restored
— mistyped it as `str`, which `MkDocsConfig["site_url"]` is not: it is `None` when unset).
The PRD's "Inline links and transclusion headers preserve correct absolute URLs when
configured" Must-have applies to embed headers too, not only inline links, so the embed
header needs the same `site_url`-set/unset branch `page_links_to_zettels.py` has. The
recursive self-call inside `_resolve_embed` (today's `transclusion.py:134-142`) keeps
passing `site_url` through, now alongside the new `files`/`page` arguments, shown explicitly
in `adapt_transclusion`'s `_process` closure above. `import html` is added to
`transclusion.py`.

```python
# mkdocs_zettelkasten/plugin/services/page_transformer.py, step 3 call site
markdown = _run(
    "adapt_transclusion",
    adapt_transclusion,
    markdown,
    zettel_service.get_zettel_by_partial_path,
    files,
    page,
    config["site_url"],
    file_suffix=zettel_service.file_suffix,
    strip_heading=config.get("extra", {}).get("transclusion_strip_heading", True),
    max_embed_depth=ctx.config.max_embed_depth,
)
```

```python
# mkdocs_zettelkasten/plugin/services/relationship_materializer.py
def materialize_backlinks(
    zettel: Zettel, backlinks: dict[int, list[Zettel]], url_for: Callable[[str], str]
) -> None:
    ...
    backlink: LinkRef = {
        "url": url_for(source.rel_path),
        "title": source.title,
        "snippet": snippet,
    }


def materialize_sequences(
    zettel: Zettel,
    sequence_children: dict[int, list[int]],
    store: ZettelStore,
    url_for: Callable[[str], str],
) -> None: ...
def materialize_unlinked_mentions(
    zettel: Zettel,
    unlinked_mentions: dict[int, list[tuple[int, str]]],
    store: ZettelStore,
    url_for: Callable[[str], str],
) -> None: ...
def materialize_suggestions(
    zettel: Zettel,
    suggestions: dict[int, list[dict]],
    store: ZettelStore,
    url_for: Callable[[str], str],
) -> None: ...


class RelationshipMaterializer:
    @staticmethod
    def materialize_all(ctx: PipelineContext) -> None:
        store = ctx.store
        for zettel in store.zettels:
            materialize_backlinks(zettel, ctx.backlinks, ctx.url_for)
            materialize_sequences(zettel, ctx.sequence_children, store, ctx.url_for)
            materialize_unlinked_mentions(
                zettel, ctx.unlinked_mentions, store, ctx.url_for
            )
            materialize_suggestions(zettel, ctx.suggestions, store, ctx.url_for)
```

`_zettel_url(rel_path, file_suffix)` is deleted — every call site now calls `url_for(rel_path)`
directly. `_find_snippet` is unaffected (it never built a URL).

**MOC parents reuse `materialize_backlinks`'s own `backlink` dict**, unchanged from today:
`materialize_backlinks` already does `if source.is_moc: zettel.moc_parents.append(backlink)`
(`relationship_materializer.py:54-55`) with the SAME `backlink` object whose `"url"` this
design changes to `url_for(source.rel_path)` — a MOC parent is never built from a second,
separate URL construction, so there is no extra wiring needed for it beyond the backlink
fix above. `test_page_urls.py` Phase 1 asserts a rendered MOC-parent link to a flattened
note resolves correctly, exercising this shared path explicitly.

```python
# mkdocs_zettelkasten/plugin/services/graph_exporter.py
class GraphExporter:
    def export(
        self,
        store: ZettelStore,
        tags_metadata: list[dict[str, Any]],
        backlinks: dict[int, list[Zettel]],
        url_for: Callable[[str], str],
    ) -> dict: ...

    @staticmethod
    def _build_nodes(
        store: ZettelStore,
        tags_by_path: dict[str, list[str]],
        url_for: Callable[[str], str],
    ) -> tuple[list[dict[str, Any]], set[str]]:
        ...
        node["url"] = url_for(z.rel_path)
```

```python
# mkdocs_zettelkasten/plugin/services/preview_exporter.py
class PreviewExporter:
    def export(
        self,
        store: ZettelStore,
        url_for: Callable[[str], str],
        *,
        max_excerpt_length: int = 200,
    ) -> dict:
        ...
        url = url_for(z.rel_path)
```

```python
# mkdocs_zettelkasten/plugin/features/graph_feature.py, compute()
self._graph_data = self._exporter.export(ctx.store, ctx.tags_metadata, ctx.backlinks, ctx.url_for)

# preview_feature.py, compute() (mirrors graph_feature's pattern)
self._preview_data = self._exporter.export(ctx.store, ctx.url_for, max_excerpt_length=...)

# suggestion_feature.py, export()
"target_url": ctx.url_for(target.rel_path),
```

JSON field names, shapes and the `/graph.json`, `/preview.json`/`/suggestions.json`
top-level structures are unchanged — only the string each `url`/`target_url` field holds
changes from a re-derived directory-URL guess to `File.url` (still site-relative, e.g.
`"notes/foo/"` under directory URLs, `"notes/foo.html"` for a flat/collision-fallback page).

## Data flow

1. `on_files`: `_resolve_output_collisions` mutates `files` in place (00035's fallback already
   runs here) → `url_by_rel_path = {f.src_path: f.url for f in files}` is built from the
   now-final `files` → `zettel_service.process_files` parses zettels (unaffected,
   `rel_path` still comes from `file.src_path`) → `PipelineContext(..., url_by_rel_path=...)`
   is constructed → `RelationshipMaterializer.materialize_all(ctx)` and every feature's
   `compute()`/`export()` read `ctx.url_for(...)` instead of re-deriving.
2. `on_page_markdown` → `PageTransformer.transform`: `adapt_transclusion` and
   `adapt_page_links_to_zettels` now also receive `files` (transclusion did not before).
   `adapt_page_links_to_zettels` emits a source-relative Markdown link (`get_relative_url`
   on `src_uri`s) when `site_url` is unset, so MkDocs's own treeprocessor does the final
   `on_page_markdown`-downstream resolution to `target_file.url`; `adapt_transclusion`'s raw
   HTML header uses `File.url_relative_to` (URL-relative) directly, since its header is
   never treeprocessed. Both use `site_url + f.url`/`site_url + target_file.url` for the
   `site_url`-set case. Both already had `files` available via `page_transformer.py`'s own
   parameters except transclusion, which gains it through the new call-site argument.

## Reuse inventory

- `mkdocs.structure.files.File.url_relative_to(other)` — wraps `mkdocs.utils.get_relative_url`;
  exactly "resolve relative to the containing page" from the PRD. Verified present in the
  installed `mkdocs` (`uv run python3 -c "from mkdocs.structure.files import File;
  import inspect; print(inspect.getsource(File.url_relative_to))"`). No helper needs writing.
- `html.escape` — already the project's HTML-escaping convention at an HTML-insertion
  boundary (`zettel.py:418-421`, `unlinked_mention_service.py:117-120`); reused for the
  transclusion header instead of introducing a second escaping style.
- `File.src_path` ↔ `Zettel.rel_path` — already the same string by construction
  (`zettel.py:311`, `zettel_parser.py:37-38`); no new identity/lookup key needed, confirmed
  by reading both call paths rather than assumed.
- Greps tried for an existing URL-lookup helper before writing `url_for`: `rg "def.*url_for|url_lookup|url_by"` across `mkdocs_zettelkasten/` — nothing found; this capability does not exist yet.

## Alternatives considered

1. **Smallest-diff option: patch only `page_links_to_zettels.py`'s `site_url`-unset crash**,
   leave transclusion and relationship/export URLs on the old `rel_path`-derived scheme.
   Fixes the literal "unset site URL can stop the build" sentence but leaves every other
   PRD requirement (00035 flat-URL correctness for backlinks/graph/preview, transclusion
   header links) unaddressed. Rejected: the PRD's Must-haves explicitly cover backlinks,
   mentions, graph, preview, suggestions and transclusion, not just inline links.
2. **Build the lookup inside each consumer** (each feature/materializer walks `files` itself
   to find its own `File.url`). Avoids touching `PipelineContext`. Rejected: duplicates an
   O(files) scan per zettel per consumer (6+ call sites) where the chosen design does it
   once in `on_files`; also each consumer would need its own `files` parameter threaded in,
   which is more signature churn than adding one field to the context every consumer
   already receives.
3. **Chosen: one `url_by_rel_path` map built once in `on_files`, exposed as
   `ctx.url_for()`.** Builds on the context object every consumer already holds, costs one
   dict comprehension over `files` (already iterated once per build by `_resolve_output_collisions`),
   and gives every call site the same one-line substitution (`_zettel_url(...)` →
   `url_for(...)`). The extra size over option 1 buys every relationship/export consumer
   getting 00035-correct URLs from the same single source of truth, with no per-consumer
   drift risk.

## Risks & edge cases

- **A zettel with no matching `File` in `url_by_rel_path`.** Should not happen — the map is
  built from the exact `files` the zettel store is parsed from, in the same `on_files` call,
  before any rebuild can swap `files` out from under it (invariant 5). `url_for`'s fallback
  branch (the old derivation) exists only as a defensive default, not an expected path; the
  regression tests (`tests/plugin/test_page_urls.py`) do not need to exercise it.
- **`site_url` set to a subpath** (e.g. `https://example.test/docs/`; MkDocs validates
  `site_url` as a full URL with scheme and host, so a bare `/docs/` is rejected at config
  load and never reaches this code) — `page_links_to_zettels.py`'s existing
  `config["site_url"] + f.url` concatenation already handles a subpath host today; unchanged
  behavior, only the crash-on-`None` path changes.
- **A zettel's `rel_path` is absent from `url_by_rel_path`** — logged as a `logger.warning`
  naming the `rel_path` when `url_for`'s fallback branch is taken, so a future path-identity
  mismatch surfaces in the build log instead of silently shipping a stale directory-URL
  guess with no diagnostic.
- **Likely next changes:** (1) PRD 00070 (single config source) will want `url_for` sourced
  through `ZettelkastenConfig`/`ctx.config` rather than a bespoke `PipelineContext` field —
  this design keeps `url_for` as a thin method so that move is a relocation, not a
  rewrite. (2) The resolver-unification item the PRD defers ("Resolver unification is
  inventoried in the evolution roadmap") will likely want `url_for` reachable from
  wherever target selection moves to; keeping it on `ctx` (already passed everywhere target
  selection runs) avoids boxing that move in. (3) A future "copy URL" or "permalink" UI
  feature would reuse `ctx.url_for` directly rather than re-deriving — this design does not
  need to anticipate it further, the method is already general enough.
- **Edge case already in PRD scope:** a note flattened by 00035's collision fallback must
  get a working backlink from every zettel that links to it. Because `url_for` reads
  `File.url` post-collision-resolution, this falls out of the design for free — no special
  casing needed, which is itself worth testing explicitly (`test_page_urls.py` Phase 1
  acceptance criterion already requires it).

## Test strategy outline

Both tasks run real `mkdocs build` calls against synthetic fixture docs (the project's
existing e2e/integration style — `tests/plugin/` already builds against fixture configs),
not unit-level mocks of `File`/`Files`, so the test proves the actual MkDocs URL contract
holds:

Both fixture configs set `strict: true` so a strict-build regression (the PRD's Success
Criteria `uv run mkdocs build --strict`) fails the test itself, not only a separate manual
check.

- **Phase 0 (`-k page_rendering`):** nested notes + an index page, built once with
  `use_directory_urls: true` and once with `false`; assert inline links and embed headers
  land on the right rendered page in both. A `[[note#section]]` / `[title](note.md#section)`
  link keeps its `#section` fragment on the resolved href (regression test for the
  pre-existing fragment-matching bug this design also fixes). A pure same-page anchor link
  (`[Jump](#section)`) is left unresolved (regression test for the empty-path guard). A
  build with no `site_url`
  configured succeeds (regression for the reported crash) and produces a relative link for
  both an inline link and an embed header; a build with `site_url` set produces an absolute
  one for both. Embed header title/href are HTML-escaped when the target title contains
  `<`/`&`.
- **Phase 1 (`-k relationship_routes`):** a synthetic fixture that reproduces 00035's
  collision (a note and a same-named static asset) so one note gets a flat URL; assert a
  third note's rendered backlink AND a MOC note's rendered moc-parent link to it both
  resolve to the flat URL, and that `graph.json`, `preview.json` and `suggestions.json`
  (the json export files, not an endpoint) carry that same flat URL in their
  `url`/`target_url` fields. A fourth, uncollided note's directory URL is asserted unchanged
  in all three JSON files, proving the substitution didn't alter the common case.
  `CHANGELOG.md` gets its `Fixed` entry in this task's commit.

## Review log

Non-blocker: recursive `adapt_transclusion` self-call in `_resolve_embed` must also switch
`site_url, file_suffix` to `files, page, file_suffix` — fixed by adding an explicit note in
`## Interfaces & contracts`.
Non-blocker: `url_for`'s fallback hardcoded `.md` instead of the configured `file_suffix` —
fixed, now reads `self.config.file_suffix`.
Question: whether `url_by_rel_path` should include EXCLUDED files hidden during `on_files` —
answered in `## Interfaces & contracts`: excluded files are correctly absent, they are never
zettels or link targets.

dispatch 1 (claude): cardinal-sin 0, blocker 0, non-blocker 2, question 1

Blocker: `url_relative_to` embedded directly without re-verifying strict-build link
resolution — addressed by adding an explicit "Strict-build link validation is not a risk
here" note and strict-mode fixture configs in the test plan.
Blocker: transclusion header dropped the absolute-`site_url` branch — fixed, `site_url`
restored as a parameter to `adapt_transclusion`/`_resolve_embed`, same branch as inline
links.
Blocker: inline/wiki links dropped `#fragment` on resolution (a pre-existing bug the PRD's
fragment-preservation Must-have surfaces) — fixed, `url.partition("#")` splits the fragment
before matching and re-appends it to the resolved URL.
Blocker: materializer contract didn't show MOC-parent wiring — fixed with an explicit note
that MOC parents reuse `materialize_backlinks`'s own `backlink` dict, no separate wiring
needed; added an explicit MOC-parent test assertion.
Non-blocker: `url_for` fallback silently hid a route-map miss — fixed, added a
`logger.warning` naming the `rel_path`.
Non-blocker: `/docs/` isn't a valid bare `site_url` in MkDocs — fixed, example corrected to
`https://example.test/docs/`.

dispatch 2 (codex): cardinal-sin 0, blocker 4, non-blocker 2, question 0

Blocker: `f.url_relative_to(page.file)` fed directly into a Markdown link target gets
mis-resolved a second time by MkDocs's own `_RelativePathTreeprocessor`, which treats a
relative href as a path relative to the page's *source* `src_uri`, not its final URL —
breaking (and strict-build-failing) exactly the flat/collision-fallback case this PRD
targets. Fixed: the no-`site_url` inline-link branch now emits a source-relative Markdown
link (`mkdocs.utils.get_relative_url(f.src_uri, page.file.src_uri)`) and lets MkDocs's own
treeprocessor do the one correct resolution, instead of pre-resolving to a URL-relative
string. Confirmed by reading the installed `mkdocs.structure.pages._RelativePathTreeprocessor`
source directly (`path_to_url`/`_target_uri`/`_possible_target_uris`). Transclusion's embed
header keeps `File.url_relative_to` as-is: it is raw HTML, stashed verbatim by
Python-Markdown and never reaches the treeprocessor, so there is no second resolution pass
to collide with there — documented explicitly so a reader doesn't "fix" it the same way.
Blocker: a pure-fragment link (`[Jump](#section)`, empty path) would be looked up as if its
path were `.md` and could match the wrong file. Fixed: an empty `url_path` after the
`#`-partition returns the original link unresolved before the file-matching loop runs.
Blocker: `adapt_transclusion`/`_resolve_embed` typed `site_url: str`, but
`config["site_url"]` is `None` when unset — fixed, typed `str | None`; also added the
explicit `_process` closure showing the `files`/`page`/`site_url` forwarding into
`_resolve_embed` so an implementor isn't left to infer the recursive call's new argument
order.

dispatch 3 (codex): cardinal-sin 0, blocker 0, non-blocker 0, question 0

