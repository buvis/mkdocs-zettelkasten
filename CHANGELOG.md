# Changelog

## [Unreleased]

### Added

- **notes**: show the note type and maturity as badges, read from `type` and `maturity` (`type_key`, `maturity_key`)
- **moc**: treat a note with `role: moc`, `index`, `hub` or `structure` as a map of content: own header, link count, "Part of" line on the notes it links to, first place on the tags page (`role_key`)
- **sequences**: build note sequences from the parent ID in `sequence`: breadcrumb, branches, tree view, separate graph edges and a check for missing parents (`sequence_key`)
- **outline**: generate an outline page with every map of content and every sequence, ready to copy as transclusions
- **backlinks**: show the text around the link under each backlink
- **unlinked mentions**: list notes that name the title of the current note without a link (`min_mention_title_length`)
- **suggestions**: suggest related notes that are not linked yet (`suggestions_enabled`, `max_suggestions`, `suggestion_confidence_threshold`)
- **workflow**: add a dashboard page for notes that need work (`workflow_enabled`, `fleeting_stale_days`, `review_stale_days`)
- **graph**: add a toolbar with filters, search, neighborhood focus and color modes, keyboard control, and a graph link in the navbar
- **validation**: group the report by type of problem and show the problems of a note in its header
- **theme**: go to the previous or next page with the left and right arrow keys
- **theme**: add the color schemes andromeda, eink, noctis, panda, sepia, synthwave, vesper and vitesse
- **config**: add `max_excerpt_length` for previews and `max_embed_depth` for nested transclusions

### Changed

- **deps**: require Python 3.11.5 or newer and use PyMdown Extensions 14

- **editor**: BREAKING: `editor_branch` is now `master` by default, it was `main`. Set `editor_branch: main` if the editor must keep saving to `main`
- **notes**: BREAKING: a note is valid only when its ID is a number that matches `id_format`. The validation report lists the notes that are not
- **notes**: report a note as invalid when its `title` is not text (`title: 2024`, write `title: "2024"`)
- **theme**: show the navigation in a sidebar by default. Set `nav_position: top` in the theme options to get the navbar menus back
- **theme**: collapse the secondary note metadata on small screens
- **graph**: lay out large graphs faster
- **build**: minify the theme scripts during a build, which adds the dependency `rjsmin`. Set `minify_js: false` to turn it off
- **dependencies**: allow `pymdown-extensions` 11, 12 and 13

### Removed

- **theme**: BREAKING: remove the color schemes atom-one-monokai, ayu, material, nord, one, poimandres, selenized and tokyo-night. A site that still names one gets a warning and the solarized scheme. Set `color_scheme` to another scheme, or keep the old stylesheet as `css/schemes/<name>.css` in your `docs_dir` or `custom_dir`
- **theme**: remove the option `navigation_depth`, which had no effect

### Fixed

- **plugin**: keep `draft_docs` pages out of a build: their text, titles and tags no longer reach the tags page, backlinks, the graph, previews, suggestions or generated pages. `mkdocs serve` still shows them
- **theme**: show HTML in note titles, tags, types, maturity and link text as text, instead of adding it to the page
- **theme**: show links and attribute lists in note titles, tags and types as text, also on the tags, outline, workflow and validation pages
- **editor**: treat a filename with quotes or brackets as text in the editor settings and in the edit link
- **editor**: clear the GitHub token from the input field after use, so that other scripts on the page cannot read it there
- **import_obsidian**: skip linked files and folders that lead out of the vault and name them, instead of copying the files behind them
- **import_obsidian**: skip hidden files such as plugin settings and trashed notes, instead of copying them into the docs
- **tags**: show the heading of a note whose `title` is empty, or that has no `title` and has punctuation in its filename
- **tags**: check `tags` once for all pages, so a value that is not a list of text no longer stops the build or shows up letter by letter in the note header
- **tags**: use the configured `tags_key` in the note header, the graph and suggestions too
- **tags**: list each note with its own tags when notes in different folders share a filename
- **theme**: go back to the configured color scheme when the browser remembers one that no longer exists
- **zettel store**: warn when two notes share a filename tail, so wiki links that resolve ambiguously are no longer silent
- **features**: stop the build with a `PluginError` when an enabled feature depends on a disabled or missing feature, instead of silently running it against empty data
- **plugin**: keep `exclude_docs` files in the MkDocs file collection, so MkDocs reports a link to an excluded page as excluded, not as missing
- **plugin**: stop an excluded source file from overriding a generated page with the same path
- **unlinked mentions**: stop a whitespace-only line inside a fenced code block from crashing or misaligning mention detection
- **link adapter**: stop an unaliased wiki link or empty-label Markdown link from crashing link resolution
- **link adapter**: build a site that does not set `site_url`, instead of crashing on the first link to a note
- **references**: resolve links to notes in the References section of a site that does not set `site_url`, instead of linking to the Markdown file (404)
- **link adapter**: keep a wiki link alias that equals its target (`[[note|note]]`), instead of replacing it with the zettel title
- **plugin**: flatten a note's output URL when it collides with a same-named static asset's directory, instead of failing the build
- **plugin**: point backlinks, MOC parents, sequence links, unlinked mentions, suggestions, `graph.json`, `previews.json` and `suggestions.json` at the real MkDocs page URL, so they reach flat-URL sites and flattened pages
- **tags**: ignore malformed `tags`/`year` frontmatter values instead of crashing the tags page or the build
- **plugin**: show the "Invalid timezone" / "Could not detect system timezone" warning again on a one-shot `mkdocs build`
