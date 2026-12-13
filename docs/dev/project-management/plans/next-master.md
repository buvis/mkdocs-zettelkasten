# MkDocs Zettelkasten release plan
- [x] Finish PRD 00015 in Autopilot and confirm development records are absent from the public site and search.
>>> - [ ] Run PRD 00020 to report ambiguous links and invalid dependencies.
- [ ] Run PRD 00030 to test rebuild safety.
- [ ] Run PRD 00035 to fix real vault build failures.
- [ ] Run PRD 00036 to use MkDocs page URLs for links and exports.
- [ ] Run PRD 00040 to correct setup, defaults, and release docs.
- [ ] Confirm the corrected mkdocs-git-sync image is available by digest from buvis/container-images.
- [ ] Run attended PRD 00093 Phase 0 to verify the candidate pair against the BIM vault.
- [ ] Run attended PRD 00094 to release 0.7.0.
- [ ] Run attended PRD 00093 Phase 1 to pin the verified BIM deployment.
- [ ] After release, run PRDs 00050, 00055, 00060, and 00070 in order for parser and config work.
- [ ] Run PRDs 00080, 00090, and 00092 in order for build output and test cleanup.
- [x] Run the review gate for PRD 00015 in a fresh session (/autopilot:run-autopilot; state next_phase is review).
- [x] Decide on the plugin-wide exclude_docs filter (commit 9d26a87, hold stub 00095): scope it to the demo, or accept it and amend PRD 00015 to record the deviation.
- [x] Decide whether to add a CHANGELOG.md; AGENTS.md requires entries for fix commits but the repo has none.
- [x] Fix review-1 test gaps for PRD 00015: assert exact page locations in tests/e2e/test_public_docs_scope.py, drop the empty-collection on_files test (deferred, single-voice).
- [ ] Run the review gate for PRD 00020 in a fresh session (/autopilot:run-autopilot; state next_phase is review). Build is done (3/3 tasks), PRD is in wip/.
- [ ] Fix the per-task reviewer in headless sessions: sonnet-run.sh fails with Keychain save error (buvis/agent-plugins#25); PRD 00020 tasks 1 and 3 shipped without it.
- [ ] Add e2e test: a vault using exclude_docs with an included page that links to an excluded page builds under --strict (follow-up of commit 8a8c74a; unit test covers the Files invariant only).
