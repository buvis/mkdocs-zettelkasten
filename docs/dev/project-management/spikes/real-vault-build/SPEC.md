# Spike: build a real Obsidian vault without crashing

## Idea (maintainer, 2026-12-05)

The BIM vault (`gitlab.com/buvis/bim`, folder `notes/`) must publish at bim.buvis.net through mkdocs-git-sync. No released version builds it.

## Facts (local builds, 2026-12-05)

- 0.5.0: `git log` runs outside the repo (`not a git repository`). Fixed by `f6d6399` in 0.6.0.
- 0.6.1: one note with frontmatter `id: 2026-11-04` (YAML date) crashes `ZettelStore.update`: `sorted(zettels, key=lambda z: z.id)` compares `date` and `int`.
- 0.6.1, with that note skipped: `adapt_page_links_to_zettels` crashes with `None + str` (`title + file_suffix`) on a wikilink without a title.
- master (`298b423`): ids are now validated (`_parse_core_metadata` raises `ZettelFormatError`), but `unlinked_mention_service._find_mention_in_body` crashes: `zip(..., strict=True)` gets paragraph lists of different lengths.
- 0.5.0 logged notes with invalid frontmatter and went on; 0.6.1 fails the whole build on them.

## Smallest end-to-end outcome

`mkdocs build` of the real vault through master exits 0. Every note the plugin cannot process is logged with its path and skipped, never fatal.

## Guessed contract

- One `try/except` around per-zettel parsing and per-page transforms, logging and skipping, covers every crash class above (guess).
- The three known crashes each get a unit test from a minimal fixture note; the private vault is never a fixture (guess).
- No more than five further crash classes appear before the vault builds (guess).

## Graduates to

A PRD for the fixes, then release 0.7.0 and move `cluster-home/operations/gtd/mkdocs-zettelkasten/helmrelease.yaml` in buvis/clusters to it.
