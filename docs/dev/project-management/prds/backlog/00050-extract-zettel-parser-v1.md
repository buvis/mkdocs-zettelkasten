# 00050 — Extract the Zettel parser from the entity

**Phase:** P2 (leverage — the root-cause refactor) · **Depends on:** none · **Size:** M

## Problem (finding #2)

`entities/zettel.py` is 540 LOC — the only Python file over 400 — and the #1 churn file
since v0.6.1 (25 non-dependency commits). It is four things at once:

- a data entity (the composed `ZettelMeta` + `ZettelRelationships`),
- the frontmatter/YAML parser (`_build_meta` 70 LOC, `_parse_yaml`),
- the link + snippet extractor (`_extract_links`, `_make_snippet`, `mkdocs_zettelkasten/plugin/entities/zettel.py:411-421`),
- git-date resolution (`_determine_last_update_date`).

Everything spans roughly `mkdocs_zettelkasten/plugin/entities/zettel.py:263-540`. Because parsing lives inside the entity,
*every* frontmatter/format feature must open this file, which is why change concentrates
here. `services/zettel_parser.py` is currently just a try/except shell around the entity
constructor (`mkdocs_zettelkasten/plugin/services/zettel_parser.py:36-40`) — the natural home for the parsing logic, currently
empty.

This is the root cause behind findings #2–#4: a seam that was started (the dataclasses
exist) but never finished.

## Scope (one session)

1. Move the parsing staticmethods out of `entities/zettel.py` into
   `services/zettel_parser.py`: `_build_meta`, `_parse_yaml`, `_extract_links`,
   `_make_snippet`/snippet building, `_determine_last_update_date`. The entity keeps only
   data + trivial derived properties (e.g. `is_moc`).
2. The parser service produces a fully-populated `ZettelMeta` (and relationships scaffold)
   and hands it to the entity, rather than the entity parsing itself in `__init__`.
3. Preserve the **snippet HTML-escaping invariant** exactly (`html.escape` before inserting
   `<mark>`, see `mkdocs_zettelkasten/plugin/entities/zettel.py:418-421`) — this is a security boundary; the `|safe` template
   sinks depend on it. Add/keep a test that a `<script>` in body text is escaped in the
   produced snippet.
4. Keep all existing tests passing; update imports where tests reach into the moved
   staticmethods (SLF001 is already allowed in test config).

## Out of scope

- Changing the composition facade (that is 00060) — for this PRD, the entity may keep its
  current passthroughs; only the *parser* moves.
- Config source-of-truth (00070).
- Any behavior change: this is a pure move + reseat.

## Acceptance criteria

- `entities/zettel.py` drops below ~350 LOC and contains no YAML/frontmatter parsing.
- The snippet-escaping regression test still passes.
- Full suite green; `mkdocs build --strict` exit 0.
- Deletion ledger updated with the LOC moved out of the entity.

## Downstream impact

None external. Internal seam only. The docs site build output must be byte-stable — verify
by diffing a build before/after (no rendered-HTML changes expected).
