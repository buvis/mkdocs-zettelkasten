# 00040 — Fix docs drift and cut the release

**Phase:** SHIP · **Depends on:** 00010 (loop), 00030 (rebuild safety) · **Size:** S

## Problem (findings #11, #12)

313 commits sit unreleased since v0.6.1 (59 feat, 82 fix). Nothing is broken — the suite
is green and the strict build passes — but a month of unshipped work with no cut release is
its own confidence drain, and users are stuck on a version that predates every feature in
this assessment.

Two small doc-drift items should be fixed as release pre-flight:
- `README.md:36` sends the maintainer to `.local/testscripts/` for manual acceptance
  checklists. That path does not exist; the real location is `dev/local/tests/` (gitignored).
- The README/docs do not state which features are **on by default** vs **opt-in**. From
  `config.py`: on by default = cards, backlinks, unlinked mentions, tags, outline,
  sequences, MOC, validation. Opt-in = graph, preview, suggestions, workflow, editor,
  math. A user installing for the first time should know this.

This PRD is the ship gate: it depends on the confidence path (00010 + 00030) being done.

## Scope (one session)

1. Fix `README.md:36` to point at the correct manual-test location, or drop the reference
   if those checklists are intentionally local-only.
2. Add a short "Default vs opt-in features" table to the README (or the docs config page),
   sourced from `config.py` defaults.
3. Pre-flight the release: run `make test` and `make test-e2e` (must be green post-00010),
   confirm `mkdocs build --strict` exits 0, and skim `git log v0.6.1..HEAD` to choose the
   bump (this is a **minor** — many additive features, no breaking API change observed).
4. Cut a release candidate first: `release --pre rc1 minor` (publishes to TestPyPI per the
   README release flow). Install the rc into a scratch venv, build a tiny sample vault,
   eyeball cards + backlinks. Then `release` to strip the suffix and publish stable to PyPI.

## Out of scope

- Any code change beyond docs. If pre-flight reveals a real bug, stop and file a P0 PRD.
- Rewriting the docs site content.

## Acceptance criteria

- README no longer references a nonexistent path.
- Default-vs-opt-in is documented.
- An rc is published to TestPyPI and smoke-tested before the stable tag.
- Stable release published; GitHub Release auto-changelog generated from conventional
  commits (per the existing `publish.yml` flow).

## Downstream impact

**User-visible — this is the release.** PyPI users receive every feature since v0.6.1. The
docs site redeploys from the tagged version. Verify the published GitHub Release changelog
reads sensibly before announcing.
