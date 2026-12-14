---
catchup: force
default_model: opus
model_tier_rationale: Equivalence obligation on the 34-option surface; cites lines in plugin.py and entities/zettel.py that 00035, 00050 and 00060 move.
---

# Make ZettelkastenConfig the single config source

## Overview

### Problem Statement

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
(`mkdocs_zettelkasten/plugin/services/page_transformer.py:85`): two idioms for the same job, side by side.

### Target Users

Maintainers and agents who add or change a plugin option, and users whose `mkdocs.yml` must keep working unchanged.

### Success Metrics

- `test_config_scheme_names_match_dataclass_fields` and `test_config_scheme_defaults_match_dataclass` pass.
- `rg -n 'self\.config\[' mkdocs_zettelkasten/plugin/plugin.py` returns exactly one line: the `timezone` read inside `_resolve_timezone` (today `mkdocs_zettelkasten/plugin/plugin.py:163`).
- The effective option surface (34 names, their defaults and option types) is identical before and after.

## Functional Decomposition

### Capability: One config definition
Declare each option once, in the dataclass, and read it through the typed config.

#### Feature: Generate the mkdocs config scheme from the dataclass
- **Description**: `config_scheme` is built from the fields of `ZettelkastenConfig` (name, default, type).
- **Inputs**: `ZettelkastenConfig` fields and two documented overrides.
- **Outputs**: A `config_scheme` with the same 34 names, defaults and option types as today.
- **Behavior**: Declaring a field in the dataclass is enough to add an option. Two overrides stay explicit, each with a one-line comment that gives its reason. `timezone`: the scheme keeps type `str` with default `""`, because `_resolve_timezone` selects `ZETTELKASTEN_TZ` first, then the configured value, then the system zone, with UTC as the fallback; the dataclass default is `ZoneInfo("UTC")`. `log_level`: the scheme keeps `config_options.Choice` over the five level names; its default is `"INFO"` in both places (checked 2026-12-10), so it is a type override only, not a default exception.

#### Feature: Remove the duplicated key and format fields
- **Description**: `ZettelMeta` stops carrying copies of the config keys and `id_format`.
- **Inputs**: The parser's `ZettelkastenConfig` (after 00050 the parser lives in `mkdocs_zettelkasten/plugin/services/zettel_parser.py`).
- **Outputs**: A `ZettelMeta` without the ten private config fields (`_id_key` through `_date_format`).
- **Behavior**: The parser already reads keys and `id_format` from its config; delete the ten fields and the code that fills them. No code reads them today (checked with `rg` on 2026-12-10).

#### Feature: One read transport
- **Description**: Plugin and service logic read options only through `zk_config` or `ctx.config`.
- **Inputs**: `ZettelkastenConfig` built once in `on_config`.
- **Outputs**: The same logger level and format, editor settings, icons, minify switch and transclusion heading behavior as today.
- **Behavior**: Keep raw access only at configuration hydration. Unpack the option mapping there, keeping the `timezone` lookup in `_resolve_timezone` as the sole subscript read. `PageTransformer` reads `transclusion_strip_heading` from `ctx.config`. `config["extra"]` keeps only values that templates read at render time; Python logic never reads `extra`.

## Structural Decomposition

### Repository Structure

```text
mkdocs_zettelkasten/plugin/
├── config.py                        # Maps to: Generate the mkdocs config scheme from the dataclass
├── plugin.py                        # Maps to: Generate the scheme; One read transport
├── entities/zettel.py               # Maps to: Remove the duplicated key and format fields
└── services/
    ├── zettel_parser.py             # Maps to: Remove the duplicated key and format fields
    └── page_transformer.py          # Maps to: One read transport
tests/plugin/
├── test_config.py                   # new: scheme vs dataclass tests
├── test_plugin.py                   # on_config and on_page_markdown tests
└── services/test_page_transformer.py
```

### Module: Config definition
- **Maps to capability**: One config definition
- **Responsibility**: Hold every option once and derive the mkdocs scheme from it.
- **Exports**:
  - `ZettelkastenConfig` - unchanged fields and defaults
  - `ZettelkastenPlugin.config_scheme` - generated, same surface
- New symbols: `test_config_scheme_names_match_dataclass_fields`, `test_config_scheme_defaults_match_dataclass`

### Module: Config readers
- **Maps to capability**: One config definition
- **Responsibility**: Read options through the typed config only.
- **Exports**:
  - No interface change

### Module: Zettel metadata
- **Maps to capability**: One config definition
- **Responsibility**: Carry parsed note data only; the parser gets keys and `id_format` from its config.
- **Exports**:
  - `ZettelMeta` - without the ten private config fields

## Dependency Graph

### Foundation Layer (Phase 0)
No dependencies - built first.

- **Config definition**: the dataclass and the generated scheme.

### Core Layer (Phase 1)
- **Config readers**: Depends on [Config definition].

### Integration Layer (Phase 2)
- **Zettel metadata**: Depends on [Config definition]; runs after 00050 has moved the parser.

## Implementation Phases

### Phase 0: Foundation
**Goal**: The scheme is generated from the dataclass and the surface is unchanged.

**Tasks**:
- [ ] Record the option surface on unmodified code (no deps) - Acceptance: `uv run python -c "from mkdocs_zettelkasten.plugin.plugin import ZettelkastenPlugin as P; print(sorted((k, repr(o.default), type(o).__name__) for k, o in P.config_scheme))"` writes 34 entries to `site/config-surface-before.txt` before any production change.
- [ ] Generate `config_scheme` from `ZettelkastenConfig` with the two overrides (depends on: the surface record) - Acceptance: `uv run pytest tests/plugin/test_config.py` passes. `test_config_scheme_names_match_dataclass_fields` asserts that the scheme names equal the dataclass field names. `test_config_scheme_defaults_match_dataclass` asserts equal defaults for every name except a named exception list that holds only `timezone`. Test that the environment zone wins when both timezone inputs are valid and differ. Also assert each MkDocs scalar validator accepts its original Python type and the log level validator accepts exactly the existing choices. The same command as the record, written to `site/config-surface-after.txt`, gives a file that `diff site/config-surface-before.txt site/config-surface-after.txt` reports as identical. `rg -n "config_options\." mkdocs_zettelkasten/plugin` returns at most 3 lines (one generic declaration plus the two overrides).

**Exit Criteria**: One definition; identical surface.

### Phase 1: Core
**Goal**: Every option read goes through the typed config.

**Tasks**:
- [ ] Move the raw reads in `plugin.py` and the `extra` read in `PageTransformer` to `zk_config` and `ctx.config` (depends on: Phase 0) - Acceptance: `rg -n 'self\.config\[' mkdocs_zettelkasten/plugin/plugin.py` returns exactly one line, which reads `self.config["timezone"]` inside `_resolve_timezone`. `rg -nP '\["extra"\]\[[^\]]+\](?!\s*=)|\.get\("extra"' mkdocs_zettelkasten/plugin` returns nothing (today it finds the `PageTransformer` read). `uv run pytest tests/plugin/test_plugin.py tests/plugin/services/test_page_transformer.py` passes.

**Exit Criteria**: One read transport.

### Phase 2: Integration
**Goal**: The key and format fields exist once.

**Tasks**:
- [ ] Delete the ten private config fields from `ZettelMeta` and the code that fills them (depends on: Phase 0) - Acceptance: `rg -nF '^\d{14}$' mkdocs_zettelkasten` returns one line, in `mkdocs_zettelkasten/plugin/config.py` (three today), and `uv run pytest tests/plugin/entities tests/plugin/services/test_zettel_parser.py` passes.

**Exit Criteria**: `make test`, `make test-e2e` and `uv run mkdocs build --strict` pass, and the docs config page still lists the same options.

## Test Strategy

### Critical Scenarios
- **Happy path**: A `mkdocs.yml` that sets several options → Expected: the same `zk_config` values as before.
- **Edge case**: `timezone` unset, `ZETTELKASTEN_TZ` unset → Expected: the system zone, or UTC when none is found, as today.
- **Error case**: An invalid `log_level` value → Expected: mkdocs rejects it at config validation, as today through `config_options.Choice`.

## Risks

- **Logger order**: `on_config` sets the log level and the handler before `zk_config` exists, and `_resolve_timezone` logs warnings. Moving those reads to `zk_config` must keep the timezone warnings visible.
- **Surface drift**: A generated scheme can change an option type silently. The surface record and diff in Phase 0 catch it.
- **Stale citations**: Line numbers above move when 00035, 00050 and 00060 land; `catchup: force` re-reads the code first.
