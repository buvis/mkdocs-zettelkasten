# 00020 — Make relationship resolution fail loud

**Phase:** P1 (correctness) · **Depends on:** none · **Size:** S

## Problem

Two resolution paths turn a misconfiguration or ambiguous input into a *silently wrong*
result instead of a visible warning. Both violate the project's fail-loud principle.

### A. Unsatisfied feature dependency is dropped silently (finding #6)

`mkdocs_zettelkasten/plugin/feature.py:63-66` resolves declared `depends_on` names with `by_name.get(name)`, which
returns `None` when the dependency is missing or disabled. The `None` is skipped, but the
*dependent* feature stays enabled and runs against the empty-default dicts seeded in
`mkdocs_zettelkasten/plugin/pipeline_context.py:28-31`. Result: an empty graph / dashboard / suggestion set with no
error.

Latent today — every currently depended-on feature is hard-enabled
(`mkdocs_zettelkasten/plugin/features/backlink_feature.py:21-22`,
`mkdocs_zettelkasten/plugin/features/sequence_feature.py:21-22`,
`mkdocs_zettelkasten/plugin/features/unlinked_mention_feature.py:26-27`). But the first person to gate one of those behind a
config flag gets a confidently-empty output and no clue why.

### B. Ambiguous wiki links resolve first-wins with no warning (finding #8)

`mkdocs_zettelkasten/plugin/services/zettel_store.py:44-47` builds a suffix index that keeps the lowest-id zettel per filename
tail. `mkdocs_zettelkasten/plugin/services/link_resolver.py:40-44` then resolves a partial link against it with full
confidence. Two notes named `intro.md` → the link silently points at whichever has the
lower id, and a wrong backlink edge is materialized with no diagnostic.

## Scope (one session)

1. In `resolve_features` (`feature.py`), when a `depends_on` name resolves to `None`
   because the dependency is absent/disabled: either raise a clear `ConfigurationError`
   naming both features, or log a WARNING and disable the dependent. Pick raise if the
   combination is nonsensical, warn+disable if degrading is acceptable — document which and
   why in a one-line comment.
2. In the suffix-index build (`mkdocs_zettelkasten/plugin/services/zettel_store.py:44-47`), detect collisions: when two zettels
   share a filename tail, log a WARNING listing both ids and the shared tail. Keep the
   current first-wins behavior (changing resolution semantics is out of scope) — just make
   it visible.
3. Regression tests:
   - a feature with a `depends_on` pointing at a disabled feature triggers the
     raise/warn path (assert the log record or exception, per choice above);
   - two zettels with a colliding filename tail emit the ambiguity warning.

## Out of scope

- Changing link-resolution *semantics* (e.g. preferring the nearest note). First-wins
  stays; only the silence is fixed.
- Any new config option.

## Acceptance criteria

- Both new tests fail against current `master` and pass with the change (watch them fail
  once).
- No existing test regresses; suite stays green.
- `mkdocs build` on `docs/` still succeeds (the dogfood vault has known ambiguities; the
  warning must not become an error under `--strict`). Verify explicitly.

## Downstream impact

Docs site: may surface new WARNING lines during build for genuinely ambiguous links in
`docs/`. That is the point — but confirm `--strict` still exits 0 (warnings, not errors).
