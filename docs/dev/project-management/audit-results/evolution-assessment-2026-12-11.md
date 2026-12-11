# Evolution assessment - mkdocs-zettelkasten - 2026-12-11

The project turns a Markdown vault into a static site with zettel cards and
relationships. Maintainers should be able to build a realistic vault, keep
working note URLs and deploy a release that passed the same checks.

| Capability | Coverage | Evidence or work |
|---|---|---|
| Install and build a theme with cards and navigation | Shipped | `pyproject.toml:31-42`, `mkdocs_zettelkasten/themes/zettelkasten/content.html:24` |
| Build and navigate note relationships | Shipped, with planned fixes | `content.html:248-288`; PRDs 00020, 00030, 00036 |
| Build mixed vaults with plain pages and assets | Planned | PRDs 00035, 00055 |
| Give new users a working example | Shipped, with planned fixes | `docs/20211122195311.md:40-46`; PRD 00040 |
| Publish the demo without development records | Planned | PRD 00015 |
| Publish and deploy a verified candidate | Planned, attended | PRDs 00093 and 00094, plus a corrected sync image |
| Keep large or concurrent vault builds predictable | Inventoried | Revisit with a build profile or a demonstrated concurrency requirement |

The architecture supports the goal. The queue covers the known correctness and
onboarding gaps. Adoption still requires the separate sync image and attended
release and deployment steps.

## Ranked findings

| Severity | Lens | Finding and evidence | Disposition |
|---|---|---|---|
| High | Interface | The inline adapter concatenates optional `site_url` at `mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:53`. An in-memory probe with real MkDocs objects raised `TypeError` on a normal internal link when omitted. Transclusion also assumes it exists at `adapters/transclusion.py:146`. | New. 00036 uses MkDocs destinations and tests builds with and without a canonical URL. |
| High | Robustness | Untyped `year` and tags reach sorting and indexing at `mkdocs_zettelkasten/plugin/services/tags_service.py:86-103,135-152`. Optional note fields can also fail outside the format-error boundary at `entities/zettel.py:334-349,455-479`, `services/zettel_parser.py:30-45` and `services/unlinked_mention_service.py:32-49`. | New. 00055 validates types after 00050 moves the parser. Runtime behavior on these input combinations was assessed from source. |
| Medium | Interface | Relationship code reconstructs directory routes at `mkdocs_zettelkasten/plugin/services/relationship_materializer.py:24-25`, `services/graph_exporter.py:44-51`, `services/preview_exporter.py:27-31` and `features/suggestion_feature.py:54`. A flat MkDocs URL differs in a real `File` probe. Transclusion also reconstructs the route from the raw target at `adapters/transclusion.py:145-151`. | New. 00036 shares assigned routes across render and export consumers. |
| Medium | Security and robustness | Transclusion headers interpolate text and attributes directly at `mkdocs_zettelkasten/plugin/adapters/transclusion.py:145-151`. | New. 00036 requires escaping at that rendering boundary. Source review only. |
| Medium | Operations | The demo renders pages outside navigation. `mkdocs.yml:13-31` has no exclusion and `.github/workflows/docs.yml:38-54` publishes the entire site. A strict local build rendered 20 development pages at the starting commit. | New. 00015 gates removal from rendered output and search. |
| Medium | Downstream | The BIM deployment uses the plugin and sync image under a 512 MiB cap. The local sync image source drains its two build pipes sequentially at `apps/mkdocs-git-sync/container-files/syncer/mkdocs/builder.py:21-27` in buvis/container-images. The spike recorded 2,497 HTML files, 324 MiB peak and zero OOM kills with the modified wrapper. | Tracked in 00035 and hold/00093. Availability of a corrected published image is unverified. |
| Medium | Interface and simplification | Inline resolution scans MkDocs files for a substring at `mkdocs_zettelkasten/plugin/adapters/page_links_to_zettels.py:38-53`. Graph and backlinks use segment lookup and lowest-ID precedence at `services/link_resolver.py:36-44` and `services/zettel_store.py:40-47,60-70`. They can pick different targets. | New. Inventory separate resolution-policy work. 00020 and 00036 preserve target selection to keep behavior changes bounded. |
| Medium | Operations | Builds sharing a docs parent share generated-file locations. `mkdocs_zettelkasten/plugin/services/tags_service.py:51-68,113-126,156-161` and `plugin/pipeline_context.py:34-53` write files that MkDocs reads later. | New. Inventory per-build storage after 00080. A concurrent run was not reproduced. |
| Medium | Onboarding | The demo onboarding sample names an unavailable `tags` plugin at `docs/20211122195311.md:40-46`. The locked MkDocs environment rejected it. `README.md:66` also describes a removed requirements-file step. | New. Expanded 00040 to correct both. |
| Medium | Architecture and history | Parsing and data share a 540-line entity. The parse service wraps the entity constructor at `mkdocs_zettelkasten/plugin/services/zettel_parser.py:30-45`. Passthroughs and duplicate config declarations still raise the cost of a new field. | Tracked in 00050, 00060, 00070. Keep the existing seams. |
| Low | Simplification | Generated MkDocs files have five construction sites. Default mention detection also scans all source-target pairs at `mkdocs_zettelkasten/plugin/services/unlinked_mention_service.py:32-65`. | 00080 consolidates generated files. Profile mentions on a representative vault before committing to an optimization. |
| Low | Operations and history | Stable release-note selection assumes tag order at `.github/workflows/publish.yml:76-80`. Whole-repo pyright reports 68 existing errors while package pyright reports zero. | Manual release repair is tracked in hold/00094. Automation repair is inventoried. 00090 tracks type cleanup. |

## What held up

- Each build replaces the store contents and creates a new context. One materializer owns
  relationship writes (`mkdocs_zettelkasten/plugin/plugin.py:175-194`,
  `services/zettel_service.py:44-49`, `services/relationship_materializer.py:208-219`).
- Backlink and mention snippets escape text before markup insertion
  (`mkdocs_zettelkasten/plugin/entities/zettel.py:418-423`,
  `services/unlinked_mention_service.py:115-124`). Preview text uses text nodes.
  Transclusion checks recursion and depth. None of these checks covers the header boundary above.
- The pinned Python 3.14.4 ran locally. Ruff, package pyright and 493 plugin tests
  passed. All 202 browser tests passed with one fixture deprecation warning.
  The sample strict build passed.

## Change history

In the preceding 12 months, the leading product files by change count were
`plugin.py` (48), `theme.css` (41), `zettel.py` and `base.html` (36 each), and
`content.html` (27). The top fix clusters were theme, plugin, zettel and workflow.
Snippet escaping and highlighting needed consecutive fixes (`2476209`, `84c0ca9`).
Timezone and explicit-date handling also needed follow-ups (`f30c019`, `348dd28`, `f9b1443`).
These sequences favor explicit parser and rendering boundary tests. Theme CSS and
template co-change follows their roles.

## Top three user outcomes

1. Publish mixed vaults and keep note links usable. Complete 00035 and 00036.
2. Deliver a tested plugin release and BIM deployment. Run 00093 Phase 0,
   00094, and 00093 Phase 1 with a corrected sync image.
3. Give publishers a diagnostic for ambiguous links and invalid dependencies.
   Complete 00020.

## Scope and evidence

Catchup completed first. Three read-only auditors grouped the nine lenses within
the available agent slots. The maintainer plan is inferred from the README,
current roadmap and PRDs. The Pages site and the BIM deployment through
buvis/container-images and buvis/clusters are the known consumers. No wider
consumer inventory or private vault rerun was performed.

The [roadmap](roadmap.md) owns live order. The
[dated roadmap](evolution-roadmap-2026-12-11.md) records this assessment's decisions.
