---
eligibility: /usr/bin/false
default_model: opus
model_tier_rationale: Attended only; tag pushes publish to TestPyPI and PyPI, which cannot be undone. The eligibility command keeps the loop from ever picking it.
---

# Cut the 0.7.0 release

## Problem

Many commits sit unreleased since v0.6.1 (findings #11, #12), and users are stuck on a version that predates every feature in the 2026-07-09 assessment. BIM needs a release that carries the vault fixes (PRD 00035). The release cut used to share PRD 00040 with two README fixes; it was split out on 2026-12-10 because it publishes to TestPyPI and PyPI and needs a human to smoke-test and read the result. No loop runs it. This PRD runs after the 00035 vault fixes, the 00036 page URL fixes, the 00030 rebuild-safety tests and the 00040 docs fixes, and its stable step waits for the paired verification in PRD 00093 Phase 0.

## Solution

Run the existing release flow by hand: pre-flight on a clean `master`, a release candidate to TestPyPI with a smoke test, then the stable release to PyPI and a check of the GitHub Release notes. `dev/bin/release` tags `HEAD` and pushes; `.github/workflows/publish.yml` publishes a tag that contains `rc` to TestPyPI and any other tag to PyPI, and creates the GitHub Release only for a stable tag. Known defect (checked 2026-12-10): `publish.yml` takes the previous tag as the second line of `git tag --sort=-v:refname`, and git sorts `v0.7.0rc1` above `v0.7.0`. For the stable tag the notes range is then `v0.7.0..v0.7.0`, and the release body has a title only. Task 12 checks for this and repairs the notes. Out of scope: any code change; if pre-flight finds a real bug, stop and file a fix PRD.

## Requirements

### Must have
- Every command runs from the repo root on `master`, with a clean work tree.
- The bump is minor (0.6.1 to 0.7.0) unless task 5 finds a reason to stop.
- The rc is on TestPyPI and passes the smoke test before the stable tag.
- The stable tag waits for PRD 00093 Phase 0 to pass.
- The GitHub Release for the stable tag lists the commits since v0.6.1.

### Nice to have
- Fix the `publish.yml` previous-tag defect through its own fix PRD before this release, so task 12 needs no repair.

## Implementation

### Module: Release flow
- **Location**: `dev/bin/release`, `.github/workflows/publish.yml`, `README.md` (Release section)
- **Responsibility**: Tag, publish and announce a version. This PRD changes none of these files.
- **Exports**: tags `v0.7.0rc1` and `v0.7.0`

### Dependencies
- Release flow: Depends on PRDs 00015, 00030, 00035, 00036 and 00040 (done) and on PRD 00093 Phase 0 (passed) for the stable step

## Tasks

### Phase 0: Foundation
- [x] 1. Make sure PRDs 00015, 00030, 00035, 00036 and 00040 are in `prds/done/`. - Acceptance: each file is there. If one is not, stop.
- [x] 2. Update `master`: `git switch master`, then `git pull --ff-only`. - Acceptance: `git status --porcelain` prints nothing.
- [x] 3. Run the gates: `make check`, then `make test-e2e`, then `uv run mkdocs build --strict`. - Acceptance: all three exit 0. If one fails on a real bug, stop and file a fix PRD.
- [x] 4. Count the changes: `git log --no-merges --format=%s v0.6.1..HEAD | rg -c "^feat"`. - Acceptance: the count is 1 or more, so the bump is minor.
- [x] 5. Look for breaking changes: `git log --no-merges --format='%s%n%b' v0.6.1..HEAD | rg -n "^\w+(\([^)]*\))?!:|BREAKING CHANGE"`. - Acceptance: no output. If there is output, keep the minor bump (the major version is 0) and note each breaking change for task 13.
- [x] 6. Preview the rc: `dev/bin/release --dry-run --pre rc1 minor`. - Acceptance: the output is `0.6.1 -> 0.7.0rc1 (tag: v0.7.0rc1)`.

### Phase 1: Core
- [x] 7. Warning: the next step pushes a tag, and the tag publishes to TestPyPI. You cannot delete a TestPyPI version. Push the rc: `dev/bin/release --pre rc1 minor`. - Acceptance: the output is `Released v0.7.0rc1`, and `gh run list --workflow publish.yml --limit 1` shows the run as completed with success.
- [x] 8. Download the rc wheel only, without dependencies from TestPyPI: `uvx pip download --no-deps --index-url https://test.pypi.org/simple/ mkdocs-zettelkasten==0.7.0rc1 -d /tmp/zk-rc-wheel`. - Acceptance: one `mkdocs_zettelkasten-0.7.0rc1-py3-none-any.whl` is in `/tmp/zk-rc-wheel`.
- [x] 9. Install it into a scratch venv, with dependencies from PyPI: `uv venv /tmp/zk-rc`, then `uv pip install --python /tmp/zk-rc /tmp/zk-rc-wheel/mkdocs_zettelkasten-0.7.0rc1-py3-none-any.whl`. - Acceptance: `/tmp/zk-rc/bin/python -c "import importlib.metadata as m; print(m.version('mkdocs-zettelkasten'))"` prints `0.7.0rc1`.
- [x] 10. Build and serve the dogfood vault with the rc: `/tmp/zk-rc/bin/mkdocs build --strict -f mkdocs.yml --site-dir /tmp/zk-rc-site`, then `python3 -m http.server --directory /tmp/zk-rc-site 8000`. Open `http://localhost:8000/`. - Acceptance: the build exits 0; a zettel page shows its card with ID, title and date; a note that other notes link to shows its backlinks. Stop the server.

### Phase 2: Integration
- [x] 11. Make sure PRD 00093 Phase 0 passed and its aggregates are recorded. Then preview and push the stable tag. Warning: the push publishes to PyPI, and a PyPI version cannot be replaced. Run `dev/bin/release --dry-run`, then `dev/bin/release`. - Acceptance: the dry run prints `0.7.0rc1 -> 0.7.0 (tag: v0.7.0)`; the release prints `Released v0.7.0`; `gh run list --workflow publish.yml --limit 1` shows success; `curl -s https://pypi.org/pypi/mkdocs-zettelkasten/json | jq -r .info.version` prints `0.7.0`.
- [x] 12. Check the release notes: `gh release view v0.7.0 --json body --jq .body`. If the body has no line that starts with `## `, repair it: `git log --no-merges --format='- %s (%h)' v0.6.1..v0.7.0 > /tmp/zk-notes.md`, then `gh release edit v0.7.0 --notes-file /tmp/zk-notes.md`. - Acceptance: the body lists the commits since v0.6.1.
- [x] 13. Read the notes once from start to end, and add any breaking change from task 5. - Acceptance: the notes read sensibly before you announce the release. Then run PRD 00093 Phase 1 (the HelmRelease pin).

## Success Criteria

- `v0.7.0rc1` is on TestPyPI and passed the smoke test before `v0.7.0` was tagged.
- `v0.7.0` is on PyPI, and its GitHub Release lists the commits since v0.6.1.
- No file outside `docs/dev/` changed during the release.

## Release record, 2026-12-29

- PRD 00093 Phase 0 passed. The package source and `pyproject.toml` did not change from the tested commit `2ddbfe7`.
- Finished the pending merge of `origin/master` into `master`. The lock file matched `9353679` exactly. Both signed tags point to `a709a61`.
- Preflight passed with 685 plugin tests, 210 browser tests and a strict site build. The first browser run lacked Chromium. The full rerun passed with one pytest fixture warning. The demo build logged six link and embed warnings.
- The candidate push advanced `master` before the seven checks ran. [All seven checks](https://github.com/buvis/mkdocs-zettelkasten/actions/runs/52528955536) passed on the tagged commit before stable publication.
- [TestPyPI publication](https://github.com/buvis/mkdocs-zettelkasten/actions/runs/52528914683) passed. The downloaded wheel matched the build artifact. A clean environment reported `0.7.0rc1` and built the demo under `--strict`. Chromium showed the ID, title and date on note `20260224212155`. Its backlink opened the features map.
- [Stable publication](https://github.com/buvis/mkdocs-zettelkasten/actions/runs/52530268049) passed. [PyPI](https://pypi.org/project/mkdocs-zettelkasten/0.7.0/) and GitHub listed the same wheel and source hashes as CI. All 156 package files matched the candidate.
- The scan found 63 feature commits and no breaking change markers. The [release notes](https://github.com/buvis/mkdocs-zettelkasten/releases/tag/v0.7.0) include the editor branch, ID and color scheme changes from the changelog. Commit `e40165a` fixed the previous tag selection. Added the two omitted refactors and verified all 606 non-merge commits since `v0.6.1`.
