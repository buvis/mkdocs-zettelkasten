# AGENTS.md — mkdocs-zettelkasten

See [the roadmap](docs/dev/project-management/audit-results/roadmap.md) for the execution order
and [the project capsule](docs/dev/project-management/meta/project-capsule.md) for project state.

## Orientation

A Zettelkasten **theme + plugin** for MkDocs. It renders pages as zettel cards with
backlinks, and runs entirely at `mkdocs build` / `mkdocs serve` time — there is no server.

- Plugin: `mkdocs_zettelkasten/plugin/` — `plugin.py` (5 hooks, orchestrator),
  `features/` (one per capability, declare `depends_on`), `services/` (the real logic),
  `entities/zettel.py` (the domain model), `adapters/` (markdown-render transforms),
  `utils/`, `templates/` (generated pages).
- Theme: `mkdocs_zettelkasten/themes/zettelkasten/` — html templates, `css/` (25 schemes),
  `js/`.
- Data flow: `on_files` builds a `PipelineContext`; each feature's `compute()` writes only
  its own context field; `RelationshipMaterializer.materialize_all` is the **sole** writer
  onto zettels; the theme reads the materialized fields.

## Running things (READ THIS FIRST)

Use `uv`. Run `make check` for lint, package type checks and plugin tests.
Run `make test-e2e` for browser tests and `uv run mkdocs build --strict` for the public site.

If `uv run` fails with *"No interpreter found for Python <X>"*, `.python-version` names an
interpreter you don't have installed. Fix the pin (see PRD 00010) — do not work around it
per-command. CI overrides the pin with explicit `python-version` inputs, so a broken pin is
invisible in CI and only bites local dev.

## Invariants (what agents most often get wrong)

Marked **[HOLDS]** (true today, keep it that way) or **[GAP → PRD]** (not yet enforced;
fixing it is queued).

1. **Config single-source [GAP → 00070].** `ZettelkastenConfig` (`plugin/config.py`) is
   the intended single source of truth for options and defaults. Do **not** read options
   from the raw mkdocs config dict in plugin logic — use the typed `zk_config` / `ctx.config`.
   `config["extra"]` is for template-facing values only. (Today some reads still bypass
   this; don't add new ones.)
2. **Snippet escaping [HOLDS].** Backlink/mention snippets are rendered with `{{ ... |safe }}`
   in `content.html`, so they bypass autoescape. Any value sent to a `|safe` sink MUST be
   HTML-escaped at build time before `<mark>` insertion (see `entities/zettel.py:418-421`
   and `services/unlinked_mention_service.py:117-123`). Never pass unescaped zettel body
   text to a `|safe` sink. Add a `<script>`-in-body escaping test when you touch snippets.
3. **Fail loud on resolution [GAP → 00020].** An unsatisfied `depends_on` must raise
   `PluginError`. Ambiguous wiki links must warn and keep the current deterministic choice.
   Both currently resolve silently.
4. **Generated pages go to `.build/` [HOLDS].** `tags.md`, `outline.md`, `validation.md`,
   `workflow.md`, `graph.json` are written to a gitignored `.build/` and registered via
   mkdocs `File` objects. Never write generated artifacts into the source `docs/` tree.
5. **Rebuild idempotency [HOLDS, guard incoming → 00030].** The plugin instance persists
   across `mkdocs serve` rebuilds. Per-zettel relationship lists (backlinks, mentions,
   moc_parents, suggested_links, sequence_*) must be rebuilt each `on_files`, never
   appended across rebuilds. The pipeline context `_ctx` is rebuilt per `on_files`
   (`plugin.py:182-190`) — keep it that way.
6. **Entity holds data, parser parses [ASPIRATIONAL → 00050].** Parsing should live in
   `services/zettel_parser.py`, not in `entities/zettel.py`. Until 00050 lands, the entity
   still hosts the parser; don't add more parsing logic to the entity.
7. **Page destinations [GAP → 00036].** Use MkDocs `File.url` for resolved note destinations.
   Cover directory URLs, flat URLs and an unset `site_url` when changing link rendering.
8. **Zettel template contract [HOLDS].** `themes/zettelkasten/content.html` reads exactly
   13 flat properties off `Zettel`: `id`, `is_moc`, `note_type`, `maturity`, `links`,
   `last_update_date`, `backlinks`, `unlinked_mentions`, `suggested_links`, `moc_parents`,
   `sequence_breadcrumb`, `sequence_children`, `sequence_tree`. Everything else — identity
   and content fields (`title`, `path`, `rel_path`, `body`, `link_snippets`, `source`,
   `role`, `sequence_parent_id`) and relationship internals (`sequence_parent`) — is reached
   via `zettel.info.<name>` (`ZettelMeta`) or `zettel.rels.<name>` (`ZettelRelationships`),
   never as a flat property. None of the 16 properties on `Zettel` (the 13 above plus
   `meta`, `info`, `rels`) has a setter. Enforced by
   `tests/plugin/entities/test_zettel_composition.py::test_zettel_flat_properties_are_the_template_contract`.

## Conventions

- Working docs (plans, PRDs, this assessment) live in tracked
  `docs/dev/project-management/`; disposable assets live in globally ignored
  `docs/dev/tmp/`. PRDs: `docs/dev/project-management/prds/backlog/`, numbered lowest-runs-first.
- Use conventional commits. Add the required `CHANGELOG.md` entry for user-visible changes.
  GitHub Release notes are generated from commits.
- Keep private vault inputs and raw build logs out of the repo. The public site currently
  renders `docs/dev/`; PRD 00015 tracks the exclusion.
