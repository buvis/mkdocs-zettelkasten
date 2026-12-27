# Changelog

## [Unreleased]

### Fixed

- **theme**: go back to the configured color scheme when the browser remembers one that no longer exists
- **theme**: show HTML in note titles, tags, types, maturity and link text as text, so that note metadata cannot run scripts in the page
- **tags**: check `tags` once for all pages, so a value that is not a list of text no longer stops the build or shows up letter by letter in the note header
- **tags**: use the configured `tags_key` in the note header, the graph and suggestions too
- **tags**: list each note with its own tags when notes in different folders share a filename
- **plugin**: keep `draft_docs` pages out of a build: their text, titles and tags no longer reach the tags page, backlinks, the graph, previews, suggestions or generated pages. `mkdocs serve` still shows them
- **zettel store**: warn when two notes share a filename tail, so wiki links that resolve ambiguously are no longer silent
- **features**: stop the build with a `PluginError` when an enabled feature depends on a disabled or missing feature, instead of silently running it against empty data
- **plugin**: keep `exclude_docs` files in the MkDocs file collection, so MkDocs reports a link to an excluded page as excluded, not as missing
- **plugin**: stop an excluded source file from overriding a generated page with the same path
- **unlinked mentions**: stop a whitespace-only line inside a fenced code block from crashing or misaligning mention detection
- **link adapter**: stop an unaliased wiki link or empty-label Markdown link from crashing link resolution
- **link adapter**: keep a wiki link alias that equals its target (`[[note|note]]`), instead of replacing it with the zettel title
- **plugin**: flatten a note's output URL when it collides with a same-named static asset's directory, instead of failing the build
- **plugin**: point backlinks, MOC parents, sequence links, unlinked mentions, suggestions, `graph.json`, `previews.json` and `suggestions.json` at the real MkDocs page URL, so they reach flat-URL sites and flattened pages
- **tags**: ignore malformed `tags`/`year` frontmatter values instead of crashing the tags page or the build
- **plugin**: show the "Invalid timezone" / "Could not detect system timezone" warning again on a one-shot `mkdocs build`
