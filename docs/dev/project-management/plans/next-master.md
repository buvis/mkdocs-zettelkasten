# MkDocs Zettelkasten release plan

Scope: Release 0.7.0 and run BIM on it.

- [x] Close PRD 00035: fix review findings 00098 and 00099
  00098: `[note](note.md)` shows the note title again; wiki aliases keep their label.
  00099: a flattened page keeps content that an earlier plugin set on a disk-backed file.
  Also close review-2 findings R1 (weak assert) and R4 (changelog), then retire 00035 and 00097-00099.
- [x] Fix the six QA findings that block 0.7.0
  Source: `docs/dev/project-management/audit-results/agoge-2026-12-24.md`. Decided 2026-12-27: these six, then also 16-19 (next step).
  - [x] 1: draft notes leak into previews, backlinks, graph and tags
  - [x] 5: a non-list `tags:` value stops the build
  - [x] 7: HTML in title, heading, tags, type or maturity runs as script
  - [x] 14: an unknown `color_scheme` gives a missing stylesheet; list the 8 removed schemes
  - [x] 15: record the new `editor_branch` default as a breaking change
  - [x] 37: add Added, Changed and Removed to the changelog for everything since 0.6.1
- [x] Settle the QA report before the first push of `master`
  The repo is public. The report (commit 2e1cfeb) is unpushed. `dev/bin/release` pushes `master` too.
  Decided 2026-12-27: fix the open security findings 16-19, then publish the report with `master`.
  Fixed: 16 (00a4fcf), 17 (e21af65), 18 (695969e), 19 (b22feb6, be063da), and 50 (9fd957b, same function as 19).
- [x] Fix the sync builder stall in buvis/container-images and record the image digest
  `apps/mkdocs-git-sync/container-files/syncer/mkdocs/builder.py` reads all of stdout, then stderr.
  Inherit both streams, keep the exit code, add a bounded test whose child writes 1 MiB to stderr.
  Fixed in commit e5b7b0cd (image 0.6.1), pushed 2026-12-27. The Test run passed.
  Released as `buvis/mkdocs-git-sync:v0.6.1` (also `latest`), amd64 and arm64, digest:
  `sha256:0be1ebfbfd9c601de0db9f83551fdcfcb8c3a3ba2435cb076964748bc624c1f4`
  Open for the user: rerun Release 52085615976 (clara, #793) there. The push of e5b7b0cd cancelled it.
- [x] Run attended PRD 00093 Phase 0: verify the candidate pair against the BIM vault
  Needs PRD 00035 in `prds/done/` and the image digest.
- [x] Run attended PRD 00094: release 0.7.0
  Needs PRD 00093 Phase 0 to pass. Its release candidate step pushes `master`.
- [x] Run attended PRD 00093 Phase 1: pin the verified BIM deployment
  Needs the stable release.

## After the release

- [x] Add a regression test for the excluded-file restore guard (hold stub 00096)
- [ ] Check that BIM builds on 0.7.0 after the rollout (waiting for the user)
  Wait check: ask: Run: kubectl -n gtd get hr bim. Ready must be True and https://bim.buvis.net must load a note page.
  Why: buvis/clusters commit 65e31f8b1 pinned 0.7.0 and image digest 0be1ebfb. The sandbox has no cluster access.
  Do: after Flux reconciles, confirm HelmRelease `bim` in namespace `gtd` is Ready and https://bim.buvis.net serves pages.
>>> - [ ] Resolve links in the References section when site_url is not set
  `- source:: [[b]]` renders `href="b.md"` (404): `page_ref.py` uses its own Markdown instance.
  Found in review 2026-12-27. Sites with `site_url` are not affected; 0.6.1 failed without it.
  Fixed in 3606f98: MkDocs relative-path treeprocessor on the References Markdown instance.
  Test: `tests/plugin/test_page_urls.py::test_references_section_links_reach_intended_page` (failed 2/4 before).
- [ ] Stop reporting a working [[note#section]] link as broken
  run: session
  parallel: links mkdocs_zettelkasten/plugin/services/link_resolver.py tests/plugin/services/test_link_resolver.py CHANGELOG.md
  check: PYTEST_ADDOPTS= PYTHONDONTWRITEBYTECODE=1 uv run --isolated --frozen pytest -q -p no:cacheprovider --no-cov tests/plugin/services/test_link_resolver.py::TestLinkResolver::test_fragment_keeps_backlink tests/plugin/services/test_backlink_processor.py tests/plugin/test_page_urls.py
  In `test_fragment_keeps_backlink`, prove that a link to a heading resolves to the note,
  gives it a backlink and adds no broken link. Keep missing targets detectable.
  Keep test, coverage and hook caches private to this worktree.
  `LinkResolver.resolve` looks up the link with its `#section`, so the target gets no backlink.
  Found in review 2026-12-27. 0.6.1 reported the same links as broken.
- [ ] Add an e2e test: `exclude_docs` with a link to an excluded page builds under `--strict`
  run: session
  parallel: links tests/e2e/test_excluded_link.py
  check: PYTEST_ADDOPTS= PYTHONDONTWRITEBYTECODE=1 uv run --isolated --frozen pytest -q -p no:cacheprovider --no-cov tests/e2e/test_excluded_link.py::test_strict_build_accepts_link_to_excluded_page
  Build a small site in `tmp_path` with an ordinary Markdown link to an excluded page.
  Assert that the strict build succeeds and the excluded page stays out of the output.
  Keep test, coverage and hook caches private to this worktree.
  Follow-up of commit 8a8c74a; the unit test covers the Files invariant only.

## Done

- [x] Finish PRD 00015 in Autopilot and confirm development records are absent from the public site and search.
- [x] Run PRD 00020 to report ambiguous links and invalid dependencies.
- [x] Run PRD 00030 to test rebuild safety.
- [x] Run PRD 00036 to use MkDocs page URLs for links and exports.
- [x] Run PRD 00040 to correct setup, defaults, and release docs.
- [x] Run PRDs 00050, 00055, 00060, and 00070 for parser and config work.
- [x] Run PRD 00080 to consolidate generated build output.
- [x] Finish PRD 00090 to type-check the whole repo.
- [x] Run backlog PRD 00092 to add a real Zettel test factory after PRD 00090.
- [x] Run the review gates for PRDs 00015 and 00020 in fresh sessions.
- [x] Decide on the plugin-wide exclude_docs filter (commit 9d26a87, hold stub 00095).
- [x] Decide whether to add a CHANGELOG.md.
- [x] Fix review-1 test gaps for PRD 00015.
