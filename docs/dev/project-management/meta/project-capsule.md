# Project Capsule: mkdocs-zettelkasten

Generated: 2026-12-14

## Purpose

MkDocs plugin + theme that adds Zettelkasten features (backlinks, graph, sequences, unlinked mentions, previews) to a Markdown-based knowledge base.

## Stack

- Python 3.10+, MkDocs 1.6
- Jinja2 templates, vanilla JS, CSS (no framework)
- GitPython for git metadata, pymdown-extensions for Markdown
- rjsmin for JS minification
- Build: hatchling + hatch-vcs (version from git tags)
- Dev: ruff (lint), pyright (types), pytest + pytest-playwright (e2e)
- Package manager: `uv` (not poetry)

## Component Map

```
mkdocs_zettelkasten/
  plugin/                    # MkDocs plugin (Python)
    plugin.py                # Entry point — ZettelkastenPlugin(BasePlugin)
    config.py                # Plugin config dataclass
    constants.py             # Shared constants
    pipeline_context.py      # Per-build shared state
    feature.py               # Feature base class + resolution
    features/                # Feature implementations (one per file)
      backlink_feature.py    # Backlinks
      graph_feature.py       # Knowledge graph
      outline_feature.py     # Page outline/TOC
      preview_feature.py     # Hover previews
      sequence_feature.py    # Zettel sequences (prev/next)
      suggestion_feature.py  # Related note suggestions
      unlinked_mention_feature.py
      validation_feature.py  # Zettel integrity checks
      workflow_feature.py    # Workflow states
    services/                # Business logic
      backlink_processor.py  # Backlink extraction & normalization
      graph_exporter.py      # Graph JSON export
      link_resolver.py       # Wiki-link resolution
      unlinked_mention_service.py
      relationship_materializer.py  # Materializes backlinks/suggestions/sequences onto Zettel entities
      outline_service.py
      page_transformer.py    # HTML post-processing
      preview_exporter.py    # Preview snippet export
      sequence_service.py
      suggestion_service.py
      tags_service.py        # Tag page generation
      validation_service.py
      workflow_service.py
      zettel_parser.py       # Frontmatter → Zettel entity
      zettel_service.py      # Zettel lifecycle
      zettel_store.py        # In-memory zettel registry
    adapters/                # Glue: page-level transforms (links→zettels, titles, prev/next, transclusion)
    entities/
      zettel.py              # Core domain entity
    templates/               # Jinja2 templates for generated pages
    utils/                   # Shared utilities
  themes/zettelkasten/       # MkDocs custom theme
    base.html                # Master template (navbar, layout)
    content.html             # File header (metadata, breadcrumbs, tags)
    main.html                # Page content wrapper
    graph.html               # Graph visualization page
    settings-modal.html      # Theme settings (color scheme, code theme)
    search-modal.html, keyboard-modal.html, color-schemes.html, ...
    css/
      base.css               # Typography, reset, core styles
      layout.css             # Grid, sidebar, navbar
      theme.css              # Component styles, file header
      graph.css, preview.css, embed.css, math.css
      schemes/               # Color scheme CSS files
      vendor/                # Font Awesome, etc.
    js/
      base.js                # Theme toggle, keyboard shortcuts
      copyable.js            # Copy buttons on code blocks
      graph.js               # D3 force graph
      preview.js             # Hover previews
      settings-modal.js      # Settings modal logic
      editor.js              # Editor integration
      vendor/                # D3, etc.
    fonts/, img/, locales/

tests/
  plugin/                    # Plugin tests
  e2e/                       # Playwright browser tests
    configs/                 # Config overlays (INHERIT-based)
  scripts/                   # Test helper scripts

dev/                         # Dev tooling
docs/                        # Sample Zettelkasten content (used as test site)
```

## Key Invariants

1. Plugin entry point registered as `zettelkasten` in `[project.entry-points."mkdocs.plugins"]`
2. Features are resolved via `resolve_features()` — order matters for pipeline phases
3. `Zettel` is composed from frozen `ZettelMeta` + mutable `ZettelRelationships`; relationships materialized once in `on_files` via `RelationshipMaterializer`, then read-only during rendering
4. `is_moc` property: True when `role in {"moc", "index", "hub", "structure"}`
5. Config overlays must re-specify full `plugins:` block (not merged by MkDocs INHERIT)
6. Config overlays must set `docs_dir` explicitly (resolved relative to overlay, not parent)
7. Dark mode: inline `<script>` in `<head>` reads localStorage then matchMedia, sets `data-theme`
8. CSS uses rem units (base 16px), never px for sizing (per project conventions)
9. Both `.highlight` and `.codehilite` classes must be handled (pymdownx.superfences vs codehilite)
10. JS minification via rjsmin on `on_post_build`, skipped during `mkdocs serve`
11. E2E: `emulate_media(color_scheme=)` must be called BEFORE `page.goto()` for dark mode
12. E2E: opacity transitions need `wait_for_timeout()`, not `wait_for(state="visible")`

## Data Flow

1. **on_config**: Plugin reads config, resolves features, initializes services
2. **on_files**: ZettelService parses all markdown files → Zettel entities stored in ZettelStore; TagsService generates tag pages; BacklinkProcessor, SuggestionService, SequenceService, UnlinkedMentionService compute relationships; RelationshipMaterializer stamps results onto Zettel entities (all mutation happens here)
3. **on_page_markdown**: PageTransformer expands links and transclusions from the prepared store. Templates read materialized relationships.
4. **on_post_build**: Minifies site JavaScript outside serve mode. Graph and preview exports run in `on_files` before Markdown rendering.

Theme renders via Jinja2 templates. `content.html` builds file header with metadata badges. `base.html` handles navbar, sidebar, modals. Client-side JS handles graph (D3), previews, copy buttons, settings.

## Active Work

### Batch 202612131200

- [x] 00015-exclude-development-docs-from-site-v1 (1 review cycle)
- [x] 00020-fail-loud-relationship-resolution-v1 (2 review cycles)
- [x] 00030-rebuild-safety-regression-tests-v1 (2 review cycles) — test-only PRD proving two guarantees already believed true: serve-rebuild does not duplicate per-zettel relationship lists, and generated pages never land under `docs/`. Both held on unmodified code; no production change.
- [x] 00036-use-mkdocs-page-urls-v1 (2 review cycles) — resolved note destinations now read `File.url`; covers directory URLs, flat URLs, and an unset `site_url` (PRD 00036 / invariant 7 in AGENTS.md is now [HOLDS]).
- [x] 00040-fix-docs-v1 (1 review cycle) — docs-only: dropped dead manual-test path reference, added default-vs-opt-in feature table, corrected quick-start/release instructions in README.md and docs/20211122195311.md.
- [x] 00050-extract-zettel-parser-v1 (1 review cycle) — moved parsing staticmethods from the `Zettel` entity into `services/zettel_parser.py` (`ZettelParser.build_meta` + 12 helpers); entity trimmed to 350 lines, byte-stable site build, deletion ledger updated.
- [ ] 00035-vault-compatibility-fixes-v1 (parked, `prds/hold/`) — plugin fixes split from old PRD 00091: invalid-zettel-ID recovery, fenced/unaliased wiki-link fixes, static-asset/note output collision fallback. Stalled; awaits attended un-park.
- [x] 00055-validate-frontmatter-types-v1 (1 review cycle) — frontmatter type validation hardened in `zettel_parser.py`/`tags_service.py`; malformed `tags:` no longer crashes the build. Other raw-`tags_metadata` consumers (`suggestion_service.py`, `graph_exporter.py`) still crash on malformed tags — deferred (hold stub candidate).
- [x] 00060-adopt-composition-delete-facade-v1 (1 review cycle) — `zettel.info`/`zettel.rels` now expose the real dataclasses; the ~125-line flat passthrough is deleted, leaving the 16-property template contract (invariant 8 in AGENTS.md) as the only flat surface; byte-stable rendered output confirmed.
- [x] 00070-single-config-source-v1 (2 review cycles) — `zk_config` is the single source of truth for plugin options; raw `config["extra"]` reads for `transclusion_strip_heading` removed, timezone-warning logging order preserved across the reorder (AGENTS.md invariant 1 → [HOLDS], deferred as a doc follow-up).
- [x] 00080-extract-add-file-helper-v1 (1 review cycle) — consolidated the five near-identical "materialize a generated file and register it with mkdocs" copies into `plugin/utils/build_output.py`; `pipeline_context.py` now has no file I/O; byte-identical site build confirmed against the pre-change baseline.
- [x] 00090-type-clean-test-suite-v1 (1 review cycle) — whole repo, tests included, type-checks clean; `make` and CI run unscoped Pyright.
- [ ] 00092-real-zettel-test-factory-v1 (backlog)

Observations: PRD 00015 also needed a plugin-level filter that drops
MkDocs-EXCLUDED files at the top of `on_files`; `exclude_docs` alone left dev
paths in `validation.html` and the search index. Review deferred scoping that
filter to the demo (hold stub 00095).
- The [roadmap](../audit-results/roadmap.md) owns order. Vault compatibility
  and route correctness precede the attended release.
- The local vault spike records synthetic fix directions and aggregate measurements.
  Preserve its commits while candidate verification depends on them.

## Related context

Topic: "master Extract the add-file-to-build helper" (PRD 00080's title; no feature branch — working on master).
- `mkdocs_zettelkasten/plugin/services/outline_service.py:56-69` and `workflow_service.py:86-100` — two of the five `add_to_build` copies the PRD names directly.
- `tests/plugin/services/test_outline_service.py:64-88` — existing `TestAddToBuild` coverage to mirror in the new helper's tests.
- No prior-session work on 00080 itself found (hits are the PRD file, a same-topic line in another repo's transcript, and the call sites it targets).
Portfolio staleness (`engram status --scope portfolio`): exit 1 — `discovery:mkdocs-zettelkasten` and `decision:mkdocs-zettelkasten` indexes are current for this repo; other repos' memory/transcript tables show scattered stale/dead rows, unrelated to this PRD.

## GitHub State

Checked 2026-12-14. Zero open issues. One open PR (#207, Renovate: `pymdown-extensions` `>=10,<14` → `>=14,<15`), carrying a Renovate artifact-update-problem comment and the only failing check on master-targeting branches (`PR check` on that branch); not blocking 00080. CodeQL, Dependency Graph and docs green on master. Latest release is v0.6.1
(2026-02-24), with 380 commits since that tag.
The last recorded link-check failure (run 35851140188, 2026-09-23) was redirects from doc edit links to GitHub login — a lychee false positive on auth-walled edit URLs, not a real broken link.

## Project Health

- `make check`, 493 plugin tests, 202 browser tests and the strict docs build passed.
  Whole-repo pyright has 68 existing errors covered by PRD 00090.
- The installed package and the real BIM pipeline have different gates.
  Candidate verification needs both a plugin wheel and a corrected sync image.
- Move URL handling to MkDocs's assigned routes. Flat URLs otherwise work for
  ordinary navigation while relationship exports can still point at directory routes.
- The docs workflow publishes the entire site output. Current navigation
  hides development pages from the menu only. PRD 00015 tracks exclusion.

## Project Memories

- A full serve rebuild gets fresh files and config around one plugin instance.
  Test fresh objects against immutable snapshots of the materialized relationships.
- Keep private vault files and raw logs outside the repository. Record aggregate
  results in the spike or attended verification PRD.
