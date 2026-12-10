# Deletion ledger — mkdocs-zettelkasten

The measurable "we're paying down the tax" signal. There are no external downstream
consumers, so this tracks **internal** LOC removed/relocated by the refactor PRDs. Update
the "Actual" column as each PRD lands.

| PRD | What it removes/relocates | Est. LOC | Actual |
|-----|---------------------------|----------|--------|
| 00050 | Parser staticmethods relocated out of `entities/zettel.py` (entity 540 → ~350) | ~190 moved | — |
| 00060 | Passthrough boilerplate deleted from the Zettel facade (`zettel.py:135-257`) | ~100–125 deleted | — |
| 00070 | Duplicate config keys/`id_format` (`zettel.py:72-81`) + hand-written `config_scheme` decls | ~30–40 deleted | — |
| 00080 | 4 of 5 copies of add-file-to-build + `export_json` misfiled in `pipeline_context` | ~50–60 deleted | — |

**Projected net deletion: ~180–225 lines** (excluding the 00050 parser *relocation*, which
moves ~190 lines rather than deleting them, but frees the churn hotspot).

Secondary signal — churn reduction: `entities/zettel.py` is the #1 churn file (25 non-dep
commits since v0.6.1). Success for the P2 phase is that this file stops appearing at the
top of `git log --name-only | sort | uniq -c | sort -rn` in the next assessment.
