# Deletion ledger — mkdocs-zettelkasten

Track internal lines removed or relocated and workarounds removed from known downstreams.
Update Actual after each PRD lands.

| PRD | What it removes/relocates | Est. LOC | Actual |
|-----|---------------------------|----------|--------|
| 00050 | Parser staticmethods relocated out of `entities/zettel.py` (entity 540 → 251 lines) | ~190 moved | 296 lines removed from entity (300 deleted / 4 inserted, measured against baseline ref `047c50693524615279b498f853d0ba467d37fd1e`); relocated into `services/zettel_parser.py`, not deleted overall. Known side effect: the module logger name changed from `mkdocs.plugins.zettelkasten.entities.zettel` to `mkdocs.plugins.zettelkasten.services.zettel_parser` (`zettel_parser.py:26`) — unavoidable for the move, noted here since the PRD's "same log records" goal covers logger identity too; existing `caplog` tests filter by level only, so none broke. |
| 00060 | Passthrough boilerplate deleted from the Zettel facade (`zettel.py:135-257`) | ~100–125 deleted | 60 net lines removed from entity (68 deleted / 8 inserted, measured against baseline ref `8c70c974eb61255b14440e77d11e1825331f4106`); the 8 `info`/`rels` property insertions replace the deleted passthroughs, no relocation elsewhere. Rendered-site proof note: the task's own `site/before`/`site/after` build output is gitignored and does not persist past the session that produced it, so later review cannot replay the byte-diff. Re-verified independently instead: `git diff --quiet 8c70c974eb61255b14440e77d11e1825331f4106 -- mkdocs_zettelkasten/themes mkdocs_zettelkasten/plugin/services/tags_service.py` exits 0 (templates and `dict(zettel.meta)` usage untouched), and `rg` finds no remaining flat reads of the deleted passthrough names under `mkdocs_zettelkasten/`, `tests/`, or the theme templates. |
| 00070 | Duplicate config keys/`id_format` (`zettel.py:72-81`) + hand-written `config_scheme` decls | ~30–40 deleted | — |
| 00080 | 4 of 5 copies of add-file-to-build + `export_json` misfiled in `pipeline_context` | ~50–60 deleted | 50 net lines removed from `pipeline_context.py` + the 4 service files (62 deleted / 12 inserted, measured against baseline ref `6948240c00b1dec4bf84d3d24d0a8faff75af302`); offset by +213 net lines for the new `utils/build_output.py` helper (32 lines) and its test suite (`tests/plugin/utils/test_build_output.py`, 181 lines, strengthened against 3 adversarial exploits), so the PRD's net change across all 7 touched files is +163 lines overall. Rendered-site proof: `uv run mkdocs build --strict --site-dir site/after` on the fully edited tree, diffed against the Phase-0 `site/before` baseline with `diff -r -I 'Build Date UTC' -x dev -x search -x sitemap.xml -x sitemap.xml.gz -x validation.html site/before site/after` — exits 0, byte-identical output confirmed. |

**Projected net deletion: ~180–225 lines** (excluding the 00050 parser *relocation*, which
moves ~190 lines rather than deleting them, but frees the churn hotspot).

Secondary signal — churn reduction: `entities/zettel.py` is the #1 churn file (25 non-dep
commits since v0.6.1). Success for the P2 phase is that this file stops appearing at the
top of `git log --name-only | sort | uniq -c | sort -rn` in the next assessment.

## Downstream workarounds

| PRD | Consumer | Workaround | Estimated removal | Actual |
|---|---|---|---:|---|
| 00035 | BIM verification spike | Local collision adapter in spike commit 8fbe289 | 23 lines in the adapter body | Pending. The adapter is a spike workaround. |
| 00036 | BIM and Pages demo | Independent directory URL reconstruction in plugin renderers and exporters | Measure after implementation | Pending |
| 00093 | buvis/container-images and buvis/clusters | Sync builder fix and deployment pin | 0 plugin-owned downstream lines | Image and deployment work stay in their repos |
