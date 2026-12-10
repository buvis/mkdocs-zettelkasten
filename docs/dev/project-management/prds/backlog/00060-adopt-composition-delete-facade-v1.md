# 00060 — Adopt the composition; delete the facade

**Phase:** P2 (leverage) · **Depends on:** 00050 · **Size:** M

## Problem (finding #3)

The Zettel composition is a facade, not a seam. `ZettelMeta` and `ZettelRelationships` are
real dataclasses (`mkdocs_zettelkasten/plugin/entities/zettel.py:57-97`), but the entity immediately re-flattens them behind
≈125 lines of passthrough: 16 read passthroughs plus 8 property/setter pairs
(`mkdocs_zettelkasten/plugin/entities/zettel.py:135-257`). No call site touches `zettel.meta` or `zettel.rels` — everything
still reads `zettel.backlinks`, `zettel.title`, etc. through the flat surface.

So the decomposition bought duplication (every field named twice) without buying the
decoupling it promised. Adding a metadata field today means editing the dataclass *and* the
passthrough — the split made this file harder to change, not easier.

## Scope (one session)

1. Expose `zettel.meta` and `zettel.rels` as the real access path. Update internal
   consumers (services, adapters, materializer) to read `zettel.meta.title`,
   `zettel.rels.backlinks`, etc.
2. Update the theme templates that read flat fields (`content.html` reads
   `page.meta.zettel.backlinks`, `.unlinked_mentions`, `.suggested_links`,
   `.moc_parents`, `.sequence_*`). Decide the cleanest template surface: either keep a
   *small* curated set of flat properties that templates use (documented as the template
   contract) OR expose `zettel.rels` to templates. Prefer the curated flat set for
   templates (stable contract) and `meta`/`rels` for Python consumers — but delete the
   redundant passthroughs that no one needs.
3. Net-delete the boilerplate: target removing the majority of the ≈125 passthrough lines.

## Out of scope

- Moving the parser (done in 00050).
- Config source-of-truth (00070).

## Acceptance criteria

- `zettel.meta` / `zettel.rels` are the primary Python access path; passthrough count is
  materially reduced (record the LOC deleted in the ledger).
- The template contract (whichever flat fields `content.html` relies on) is documented in
  a comment or `CLAUDE.md` so it is not accidentally removed.
- Full suite green; rendered docs-site HTML unchanged (diff a build before/after).
- The conftest mock (`_make_zettel_mock`) is updated once to match the new surface (ties
  into 00090).

## Downstream impact

None external. Template-contract change is internal to the theme. Verify the docs build
renders backlinks/mentions/suggestions identically.
