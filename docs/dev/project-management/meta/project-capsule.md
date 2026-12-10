# Project Capsule: mkdocs-zettelkasten

Generated: 2026-04-04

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
  plugin/                    # Unit tests (~477 tests, ~0.4s)
  e2e/                       # Playwright browser tests (~195 tests, ~35s)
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
3. **on_page_markdown**: Features read pre-materialized relationships from Zettel (read-only, parallel-safe)
4. **on_page_content**: PageTransformer post-processes HTML (transclusion, link resolution)
5. **on_post_build**: GraphExporter writes graph JSON; PreviewExporter writes preview data; JS minification

Theme renders via Jinja2 templates. `content.html` builds file header with metadata badges. `base.html` handles navbar, sidebar, modals. Client-side JS handles graph (D3), previews, copy buttons, settings.

## Active Work

- No PRDs in wip or backlog
- Recent focus: accessibility (graph keyboard nav, focus outlines, SVG ARIA attributes), theme fixes (classList toggling, CSS classes replacing inline styles, settings modal fallback), plugin config (threshold options exposed)

## GitHub State

- **Issues**: 0 open
- **PRs**: 3 open, all Renovate dependency updates (#141 actions/deploy-pages v5, #140 lock file maintenance, #139 astral-sh/setup-uv digest)
- **Active branches**: renovate/actions-deploy-pages-5.x, renovate/lock-file-maintenance
- **Latest release**: v0.6.1 (2026-02-24) — **283 unreleased commits on master**
- **CI**: Green. Last 5 link-check runs all passed. Mid-March failures were link checker flagging GitHub edit-page URLs redirecting to login (not a real issue).

## Project Health

- CI green, no open issues, no stale PRs beyond Renovate.
- 283 unreleased commits since v0.6.1 is significant - a release may be overdue.
- No PRDs queued - project is in maintenance/polish mode.

## Deeper Docs

- Memory files: `~/.claude/projects/.../memory/` (patterns.md, gotchas.md)
- PRDs: `.local/prds/` (backlog/, wip/, done/)
- Test configs: `tests/e2e/configs/`
- Theme config: `mkdocs_zettelkasten/themes/zettelkasten/mkdocs_theme.yml`
