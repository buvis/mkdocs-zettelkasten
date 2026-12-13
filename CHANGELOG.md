# Changelog

## [Unreleased]

### Fixed

- **zettel store**: warn when two notes share a filename tail, so wiki links that resolve ambiguously are no longer silent
- **features**: stop the build with a `PluginError` when an enabled feature depends on a disabled or missing feature, instead of silently running it against empty data
