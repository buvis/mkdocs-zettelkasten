# MkDocs Zettelkasten release plan
- [x] Finish PRD 00015 in Autopilot and confirm development records are absent from the public site and search.
- [x] Run PRD 00020 to report ambiguous links and invalid dependencies.
- [x] Run PRD 00030 to test rebuild safety.
>>> - [ ] Run PRD 00035 to fix real vault build failures.
  On hold. Resume with attended triage of review findings 00097, 00098, and 00099.
- [x] Run PRD 00036 to use MkDocs page URLs for links and exports.
- [x] Run PRD 00040 to correct setup, defaults, and release docs.
- [ ] Confirm the corrected mkdocs-git-sync image is available by digest from buvis/container-images.
- [ ] Run attended PRD 00093 Phase 0 to verify the candidate pair against the BIM vault.
  On hold until PRD 00035 is complete and the corrected image digest is available.
- [ ] Run attended PRD 00094 to release 0.7.0.
  On hold. The stable release requires PRD 00093 Phase 0 to pass.
- [ ] Run attended PRD 00093 Phase 1 to pin the verified BIM deployment.
  On hold until the stable release is available.
- [x] Run PRDs 00050, 00055, 00060, and 00070 for parser and config work.
- [x] Run PRD 00080 to consolidate generated build output.
- [x] Finish PRD 00090 to type-check the whole repo.
  Review cycle 1 closed both mock findings in d6e1d15. Finalize PRD 00090 in a fresh session.
  - [x] Fix the Ruff formatting failures in the 00090 design doc and rerun `make check`.
  - [x] Close the Autopilot build phase and run the review gate in a fresh session.
- [x] Run backlog PRD 00092 to add a real Zettel test factory after PRD 00090.
- [x] Run the review gate for PRD 00015 in a fresh session (/autopilot:run-autopilot; state next_phase is review).
- [x] Decide on the plugin-wide exclude_docs filter (commit 9d26a87, hold stub 00095): scope it to the demo, or accept it and amend PRD 00015 to record the deviation.
- [x] Decide whether to add a CHANGELOG.md; AGENTS.md requires entries for fix commits but the repo has none.
- [x] Fix review-1 test gaps for PRD 00015: assert exact page locations in tests/e2e/test_public_docs_scope.py, drop the empty-collection on_files test (deferred, single-voice).
- [x] Run the review gate for PRD 00020 in a fresh session.
- [ ] Fix the per-task reviewer in headless sessions: sonnet-run.sh fails with Keychain save error (buvis/agent-plugins#25); PRD 00020 tasks 1 and 3 shipped without it.
- [ ] Add e2e test: a vault using exclude_docs with an included page that links to an excluded page builds under --strict (follow-up of commit 8a8c74a; unit test covers the Files invariant only).
