---
prd: docs/dev/project-management/prds/wip/00015-exclude-development-docs-from-site-v1.md
review: 1
date: 2026-12-13
head_sha: 26853475376273923048857cdc934bb38eb42a5a
codex_thread_id: 01a2702f-a49e-7a53-b8cb-1ab7f439a8f6
reviewers: alice,blake,bob,carl
agents:
  alice: available
  blake: available
  bob: available
  carl: available
dispatch_rows:
  bob: 727afeb6
  carl: e4307980
---

# Review: 00015-exclude-development-docs-from-site-v1

Diff range: `57f662d865e345a4f7c84639c14e51f89aa72a67..26853475376273923048857cdc934bb38eb42a5a`

codex_rung_guard: not fired

Pack: ok. Consolidation ran via `consolidate_findings.py`. It did not merge paraphrases across files: R1/R2/R4 are one issue (plugin filter changes behavior beyond the demo, 3 voices), R3/R5 are one issue (changelog, 2 voices), R9/R12 are one issue (duplicate dispatch ledger, 2 voices). Carl's raw output carries tool-transcript lines; his only issue line is the all-clear.

## Consolidated Findings

| Ref | Consensus | Severity | Issue | File | Task | Found By |
|-----|-----------|----------|-------|------|------|----------|
| R1 | [1/4] | 🟠 | The shared `on_files` hook removes excluded entries from every vault’s `Files` collection, so other MkDocs hooks can no longer look them up. The PRD limits the behavior change to the demo. Scope the filter to the demo and add a regression for a separate vault using `exclude_docs`. | mkdocs_zettelkasten/plugin/plugin.py:180 | 1 | BOB |
| R2 | [1/4] | 🟡 | Plugin behavior changes for every vault that uses exclude_docs, but the PRD Solution says to leave plugin behavior for other vaults unchanged. The design doc and task contract justify it as a bug fix, since config alone left dev paths in validation.html and the search index. The PRD text itself was never amended. Amend the PRD or record the deviation as a decision. | mkdocs_zettelkasten/plugin/plugin.py:177 | 1 | ALICE |
| R3 | [1/4] | 🟡 | The user-visible fix has no CHANGELOG entry. The design doc calls for a `### Fixed` entry. AGENTS.md requires entries for user-visible changes. The repo has no CHANGELOG.md, so the task told the builder not to create one. These conflict. Resolve by adding the file and entry, or by amending AGENTS.md. | N/A | 1 | ALICE |
| R4 | [1/4] | 🟡 | The change edits plugin runtime code, but the spec says to leave the plugin's behavior for other vaults unchanged. Commit 9d26a87 makes `on_files` remove every file with `InclusionLevel.EXCLUDED` from `files`. That changes behavior for any vault that sets `exclude_docs`. The PRD never authorized it. | mkdocs_zettelkasten/plugin/plugin.py:177 | general | BLAKE |
| R5 | [1/4] | 🟡 | The user-visible plugin fix lacks the changelog entry required by AGENTS.md. Add a `Fixed` entry and reconcile the conflicting task instructions. | mkdocs_zettelkasten/plugin/plugin.py:180 | general | BOB |
| R6 | [1/4] | 🟡 | `_run_on_files` uses a nested callback factory and opaque `zs` and `ts` keys. Patch both services with one snapshot callback and assert the two call-time snapshots directly. | tests/plugin/test_plugin.py:145 | 1 | BOB |
| R7 | [1/4] | 🟡 | The empty-collection test passes with the filter removed because there are no entries to remove. Drop it and retain the mixed-inclusion cases that exercise the filter. | tests/plugin/test_plugin.py:204 | 1 | BOB |
| R8 | [1/4] | 🟡 | Both public-page search checks can pass with only section anchors indexed. Assert the exact page locations required by the design. | tests/e2e/test_public_docs_scope.py:41 | 2 | BOB |
| R9 | [1/4] | 🟡 | Two byte-identical dispatch ledgers are tracked. Check which path Autopilot reads and writes before keeping a single copy. | docs/dev/project-management/autopilot/ledger/dispatch-metrics.jsonl:1 | general | BOB |
| R10 | [1/4] | 🟡 | The capsule says PRD 00015 is active and then says no PRD is in progress. Update the stale catchup line. | docs/dev/project-management/meta/project-capsule.md:131 | general | BOB |
| R11 | [1/4] | 🟡 | The plan puts the required PRD 00015 review after the release steps. Move the review gate into the current PRD step so completion depends on it. | docs/dev/project-management/plans/next-master.md:14 | general | BOB |
| R12 | [1/4] | ⚪ | Unrelated housekeeping is in the diff: a new `.gitignore` for autopilot state, and `dispatch-metrics.jsonl` committed in two identical copies (`autopilot/` and `autopilot/ledger/`). Neither traces to PRD 00015. | docs/dev/project-management/autopilot/dispatch-metrics.jsonl:1 | general | ALICE |
| R13 | [1/4] | ⚪ | The e2e test goes beyond the acceptance criteria. `test_generated_pages_do_not_list_dev_paths` also checks validation.html and tags.html for "project-management", and the search index text for the same string. Harmless, but tied to the plugin change above. | tests/e2e/test_public_docs_scope.py:34 | general | BLAKE |
| R14 | [1/4] | ⚪ | I did not run the "fails before the config edit" half of the acceptance criterion. The assertions look like they would fail without the exclusion, so the criterion looks satisfied. | tests/e2e/test_public_docs_scope.py:24 | general | BLAKE |
| R15 | [1/4] | ⚪ | The supplied `make check` result covers lint, types, and plugin tests. The named build regression and strict build are separate acceptance checks. | N/A | 2 | BOB |

## Alice

Findings R2, R3, R12. Rubric: R1-R4, R6-R8, R10-R13 pass; R9 fail (plugin behavior beyond PRD text). She ran test_plugin (33 passed), the public-docs-scope e2e (5 passed) and ruff (clean).

## Blake

Findings R4, R13, R14. Blind rubric B1-B19: all pass except B6 (plugin runtime edit not named in the spec). He ran the e2e module (5 passed) and a strict build (no errors).

## Bob

Findings R1, R5-R11, R15. Doubt rubric: D1: pass D2: pass D3: pass D4: pass D5: pass

FIX:
- Demo-only scope (R1)
- Missing changelog entry (R5)
- Indirect service snapshots (R6)
- Empty-collection test survives filter removal (R7)
- Search checks accept anchors alone (R8)
- Conflicting capsule status (R10)
- Review gate out of order (R11)

VERIFY:
- Duplicate dispatch ledgers (R9): trace Autopilot readers and writers for both paths. No exact runnable command, not queued.
- Build acceptance (R15): `uv run pytest tests/e2e/test_public_docs_scope.py` and `uv run mkdocs build --strict`. Both were run by Alice and Blake and passed, not queued.

KNOWN:
- (none)

Consensus rubric from Bob: R1: fail R2: fail R3: pass R4: fail R6-R13 pass except R9: fail.

## Carl

[CARL] ✅ No issues found. Carl ran 12 rubric rules, all pass. Backend/model not captured (stderr not recorded). One transcript line shows he ran the e2e module together with tests/plugin in one pytest call, which hit a duplicate `conftest` import error. That is his invocation, not a repo defect: `make check` runs them separately.

Verdict: 15 findings
Tests: 496 passed, 0 failed, 0 skipped (tests/plugin, suite run this cycle; make check exit 0)
