# Design: 00040-fix-docs-v1

## Architecture fit

Documentation-only change. No plugin, theme, or test code is touched. Two
files change: `README.md` (root) and `docs/20211122195311.md` (the "Run a
demo" zettel rendered on the published docs site). Both are plain Markdown;
no build-system or config change is needed.

## Module placement

- Edit `README.md` (existing file):
  - Line 36: drop the dead `.local/testscripts/` reference.
  - After the `## Install` section (currently ends at line 11, before
    `## Development` at line 13): insert the new `## Features: default vs
    opt-in` section verbatim from the PRD.
  - Release section (lines 49-68): correct the release description — it
    currently claims the release script "updates the pinned version in
    `.github/workflows/requirements.txt`"; no such file exists and
    `dev/bin/release` only tags and pushes. Replace with an accurate
    description: the release command tags and pushes, and the docs workflow
    (`.github/workflows/docs.yml`) builds via `uv sync` + `uv run mkdocs
    build --strict` from the source checkout — no pinned requirements file
    is involved.
- Edit `docs/20211122195311.md` (existing file):
  - Line 44-46 plugins sample currently lists `tags` and `zettelkasten`.
    `tags` is not a plugin this project ships or locks (the repo's own
    `mkdocs.yml` uses `search` and `zettelkasten`, confirmed by reading
    `mkdocs.yml:18-21`). Replace `tags` with `search` so the sample matches
    the real locked environment.

No new files.

## Interfaces & contracts

**`README.md` line 36** — exact replacement:

- Old: `` **3. Manual acceptance** — build and serve the site from `docs/`, open localhost:8000 in a browser and walk through the checklists in `.local/testscripts/`: ``
- New: `` **3. Manual acceptance** — build and serve the site from `docs/`, open localhost:8000 in a browser and check the pages by hand: ``

(Only the trailing clause changes: `walk through the checklists in
`.local/testscripts/`:` → `check the pages by hand:` — matches the PRD's
exact replacement text and satisfies the Phase 0 task's acceptance regex
`rg -n "check the pages by hand" README.md` returning one line, with
`testscripts|dev/local/tests` returning nothing.)

**`README.md` new section**, inserted immediately after the `## Install`
code fence (after current line 11, before the blank line / `## Development`
heading at line 13) — verbatim block from the PRD:

```markdown
## Features: default vs opt-in

| Feature | Default | Switch |
|---------|---------|--------|
| Zettel cards, tags page, maps of content (MOC) | always on | none |
| Backlinks, unlinked mentions, sequences, outline page | always on | none |
| Validation page | on | plugin option `validation_enabled` |
| Knowledge graph | off | plugin option `graph_enabled` |
| Hover previews | off | plugin option `preview_enabled` |
| Link suggestions | off | plugin option `suggestions_enabled` |
| Workflow dashboard | off | plugin option `workflow_enabled` |
| In-browser editor | off | plugin option `editor_enabled` |
| Math rendering | off | theme option `math_support` |
```

Values verified against source on this design's date:
`mkdocs_zettelkasten/plugin/config.py:22-33` (`validation_enabled: bool =
True`; `graph_enabled`, `preview_enabled`, `suggestions_enabled`,
`workflow_enabled`, `editor_enabled` all `bool = False`) and
`mkdocs_zettelkasten/themes/zettelkasten/mkdocs_theme.yml:21`
(`math_support: false`). Cards/tags/MOC/backlinks/unlinked
mentions/sequences/outline have no config flag — they run unconditionally in
`on_files`, so "always on / none" is correct as written in the PRD.

**`README.md` release section** (lines 49-68) — replace the paragraph that
currently reads:

> The release script updates the pinned version in
> `.github/workflows/requirements.txt` (used by docs deployment), commits,
> tags, and pushes both. Version derives from git tags via hatch-vcs — no
> version field in `pyproject.toml`. This works for pure Python packages.
> Projects with native extensions (like buvis/gems with maturin/Rust) need an
> explicit version in `pyproject.toml` because maturin reads it at build
> time.

with:

> The release command (`dev/bin/release`) tags the version and pushes the
> tag; CI publishes from the tag. The docs workflow
> (`.github/workflows/docs.yml`) builds the site straight from the source
> checkout with `uv sync` and `uv run mkdocs build --strict` — there is no
> pinned requirements file to update. Version derives from git tags via
> hatch-vcs — no version field in `pyproject.toml`. This works for pure
> Python packages. Projects with native extensions (like buvis/gems with
> maturin/Rust) need an explicit version in `pyproject.toml` because maturin
> reads it at build time.

(Keep the existing hatch-vcs/maturin sentences verbatim — they are still
correct and out of scope; only the first sentence, which names the removed
file, changes.)

**`docs/20211122195311.md` lines 44-46** — exact replacement:

- Old:
  ```yaml
  plugins:
  - tags
  - zettelkasten
  ```
- New:
  ```yaml
  plugins:
  - search
  - zettelkasten
  ```

## Data flow

None — static Markdown content read by MkDocs at build time and by GitHub's
README renderer. No runtime behavior changes.

## Reuse inventory

Nothing to reuse: this PRD only edits existing prose/tables in two existing
Markdown files. No helper code, template, or generator exists for README
feature tables (this project's `TagsService`/`ValidationService`/etc. render
pages, not README content) and none is needed — the table is static prose,
not generated.

`nothing found, greps tried`: `rg -n "default.*opt-in|feature.*table" README.md mkdocs_zettelkasten/` (no generator), `rg -n "testscripts" .` (confirms line 36 is the only hit outside this design doc), `rg -n "requirements.txt" .` (confirms no file and no other reference exists outside README.md).

## Alternatives considered

1. **Smallest-diff: three independent find-and-replace edits** (chosen). Each
   of the three fixes (dead test path, feature table insertion, release/quick
   -start correction) is a self-contained text replacement at a known
   location. No restructuring of either file.
2. **Generate the feature table from `config.py` at build time** (e.g. a
   small script or Jinja include). Rejected: the PRD explicitly limits scope
   to `README.md` and `docs/20211122195311.md`, and a generator would touch
   the plugin or add a build step for a 9-row table that changes rarely;
   over-engineered for the PRD's own stated boundary ("Changes are limited to
   `README.md` and `docs/20211122195311.md`").
3. **Rewrite the whole README Development/Release section for clarity**
   while fixing the drift. Rejected: broader than requested; the PRD's Must
   -have list is narrow (one line, one section insert, one paragraph
   correction), and a full rewrite risks collateral drift the PRD does not
   ask for and the Success Criteria's `git diff --stat` check does not
   expect.

Chosen option 1 is also the smallest; no extra size to justify.

## Risks & edge cases

- **Table goes stale again**: the table is static prose; if a future PRD
  flips a default in `config.py` or `mkdocs_theme.yml` without touching
  README, the table drifts again exactly as the PRD describes happened here.
  Likely next change: a future "enable X by default" PRD should update this
  table in the same commit — flag this in the PRD's own audit note, not a
  code guard (out of scope for a docs-only PRD).
  - Rejected now: a CI check that diffs the table against `config.py`/`mkdocs_theme.yml`.
    Flagged for the roadmap since it would prevent `README.md` drift. Out of
    scope for this PRD per "Changes are limited to `README.md` and
    `docs/20211122195311.md`".
- **Quick-start sample still drifts from `mkdocs.yml`** if a future PRD adds
  or removes a plugin from the locked `mkdocs.yml` without touching the demo
  doc. Likely next change: same category as above.
- **Edge case — line 36 wording**: the PRD requires the replacement text
  exactly; the task's acceptance check greps for `check the pages by hand`
  verbatim, so the inserted clause must match PRD wording byte-for-byte
  (case-sensitive `rg`).
- **Edge case — row order in the feature table**: the acceptance check (`rg
  -c` counting 7 config-flag mentions) is satisfied regardless of row order,
  but the Must-have list requires the table "verbatim" — so no reordering or
  rewording is permitted even though the check would not catch it.

## Test strategy outline

No automated tests apply to prose content; `make check` (lint/type checks) is
unaffected since no code changes. Verification is the PRD's own two
task-level checks (`rg` greps named in each task's Acceptance line) plus the
PRD's Success Criteria: `git diff --stat` from the PRD's base commit, limited
to files outside `docs/dev/`, must list only `README.md` and
`docs/20211122195311.md`. Also run `uv run mkdocs build --strict` once at the
end to confirm the edited `docs/20211122195311.md` still renders (it is part
of the published site nav).

## Review log

- non-blocker: `## Interfaces & contracts` asserts "always on / none" for cards/tags-page/MOC rows without citing unconditional-execution code for cards/MOC specifically (only tags/backlinks/mentions/sequence/outline were explicitly checked against feature files). Immaterial — the PRD mandates the table verbatim regardless — but the design overstates its own verification coverage for those two rows.
- question: `## Test strategy outline`'s `uv run mkdocs build --strict` check only builds the real `mkdocs.yml` (untouched, already `search`/`zettelkasten`) — it does not exercise the fenced demo YAML snippet inside `docs/20211122195311.md` that Task 2 actually edits. No concrete mechanism (e.g. extracting the snippet to a temp config and building it) is described to prove the corrected sample works rather than merely reading correct.
- non-blocker: Task 2's PRD acceptance line ("validate it with no errors" / "release description agrees with the script and docs workflow") is inspection-based with no `rg` regex, unlike Task 1's and Task 2's table-count check — an inconsistency in the PRD's own rigor, inherited uncritically by the design.
dispatch 1 (claude): cardinal-sin 0, blocker 0, non-blocker 2, question 1
- non-blocker: `## Test strategy outline` relies solely on `uv run mkdocs build --strict`, which builds the real `mkdocs.yml` (untouched by this PRD) and never exercises the fenced demo YAML inside `docs/20211122195311.md` that Task 2 actually edits — so Task 2's "validate it with no errors" acceptance is inspection-only, not mechanically checked. Suggested (not required) mitigation: extract the demo fence to a temp overlay and build it once. Low cost, proportionate to a trivial docs PRD; not a blocker.
dispatch 2 (claude-fallback): cardinal-sin 0, blocker 0, non-blocker 1, question 0
