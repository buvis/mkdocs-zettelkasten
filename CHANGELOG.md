# Changelog

## [Unreleased]

### Fixed

- **zettel store**: warn when two notes share a filename tail, so wiki links that resolve ambiguously are no longer silent
- **features**: stop the build with a `PluginError` when an enabled feature depends on a disabled or missing feature, instead of silently running it against empty data
- **plugin**: keep `exclude_docs` files in the MkDocs file collection, so MkDocs reports a link to an excluded page as excluded, not as missing
- **plugin**: stop an excluded source file from overriding a generated page with the same path
- **unlinked mentions**: stop a whitespace-only line inside a fenced code block from crashing or misaligning mention detection
- **link adapter**: stop an unaliased wiki link or empty-label Markdown link from crashing link resolution
- **plugin**: flatten a note's output URL when it collides with a same-named static asset's directory, instead of failing the build
