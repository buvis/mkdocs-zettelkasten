# 00070 — Make ZettelkastenConfig the single config source

**Phase:** P2 (leverage) · **Depends on:** 00050 · **Size:** M

## Problem (findings #4, #5)

Configuration is defined and read in inconsistent ways, so adding one option is a
multi-file chore with drift risk.

**Defined in three places (finding #4):**
- `config_scheme` in `mkdocs_zettelkasten/plugin/plugin.py:50-97` (the mkdocs option declarations),
- `ZettelkastenConfig` dataclass in `mkdocs_zettelkasten/plugin/config.py:8-42` (the typed defaults),
- key/format fields duplicated in `ZettelMeta` (`mkdocs_zettelkasten/plugin/entities/zettel.py:72-81`; `id_format`
  `^\d{14}$` is a third copy of the same regex).

**Read via two transports (finding #5):** 10 options bypass the typed `zk_config` and are
read from the raw mkdocs config dict (`mkdocs_zettelkasten/plugin/plugin.py:125`,
`mkdocs_zettelkasten/plugin/plugin.py:152-156`,
`mkdocs_zettelkasten/plugin/plugin.py:219-227`,
`mkdocs_zettelkasten/plugin/plugin.py:252`,
`mkdocs_zettelkasten/plugin/plugin.py:263`). In one
function, `transclusion_strip_heading` round-trips through `config["extra"]`
(`mkdocs_zettelkasten/plugin/services/page_transformer.py:82-84`) while `max_embed_depth` arrives via `ctx.config`
(`mkdocs_zettelkasten/plugin/services/page_transformer.py:85`) — two idioms for the same job, side by side.

## Scope (one session)

1. Make `ZettelkastenConfig` the single source of truth. Generate the mkdocs
   `config_scheme` from the dataclass fields (name + default + type), so declaring an
   option once in the dataclass is sufficient. Keep any option that needs mkdocs-specific
   validation as an explicit override, documented.
2. Remove the duplicated key/format constants from `ZettelMeta`: inject the key names and
   `id_format` from `ZettelkastenConfig` into the parser (now in `zettel_parser.py` after
   00050), rather than re-defaulting them on the meta dataclass.
3. Unify config reads: every plugin/service read goes through the typed `zk_config` (or
   `ctx.config`). Reserve `config["extra"]` strictly for values templates need at render
   time; nothing in Python logic reads `extra`.

## Out of scope

- Adding or renaming any user-facing option (surface stays identical — verify by diffing
  the effective option set).
- The parser move (00050) and facade removal (00060).

## Acceptance criteria

- Adding a hypothetical new option requires editing exactly one place (the dataclass) plus
  docs — demonstrate in the PR description with a walk-through.
- No option is read from the raw mkdocs dict in plugin logic; `grep` for the raw-dict
  access pattern returns only template-facing `extra` usage.
- `id_format`/key names exist once. Full suite green; strict build exit 0; the effective
  config surface is unchanged.

## Downstream impact

User-visible **only if** an option name/default accidentally changes — which the acceptance
criteria forbid. Verify the 34-option surface is identical before/after. Docs config page
should still match.
