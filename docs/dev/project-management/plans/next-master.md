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
- [ ] Confirm the plugin now ignores exclude_docs files for all vaults (commit 9d26a87); revert it if the PRD's other-vaults-unchanged rule must hold.
- [ ] Decide whether to add a CHANGELOG.md; AGENTS.md requires entries for fix commits but the repo has none.
- [ ] Fix review-1 test gaps for PRD 00015: assert exact page locations in tests/e2e/test_public_docs_scope.py, drop the empty-collection on_files test (deferred, single-voice).
- [ ] Triage hold stub 00095 (scope the on_files exclude filter to the demo, or accept it) and amend PRD 00015 to record the plugin-filter deviation.
