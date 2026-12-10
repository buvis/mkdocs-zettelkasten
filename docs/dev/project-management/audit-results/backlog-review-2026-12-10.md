# Backlog review - mkdocs-zettelkasten - 2026-12-10

Verdict: GO (0 Blocking open after the decision walk of 2026-12-10; the rewritten PRDs were checked by `check_links.py` and `ground_prd.py`, not by a fresh review pass). Was: NO-GO (18 Blocking open).

Mode: report-only (steps 1-7). No PRD was edited, moved or renamed. Law read at runtime from `~/.agents/skills/create-prd/SKILL.md` and `assets/{minimal,standard,example_prd_rpg}.md`; budget and tier rules from the installed `autopilot` 0.10.0 `plan-tasks` skill (steps 4-4.7, 5.5).

Short form: eight of nine PRDs (00020-00090) are evolution-assessment briefs, not create-prd PRDs. They follow no template, have no `-v{n}` suffix, and cite files by bare basename. PRD 00091 follows the standard template but spans three repos and a private vault, and it must run before the release PRD 00040, not after it.

## Map

Map after the decision walk (2026-12-10). The map this review started from is in git history (commit 18f5a05); the Findings below describe that state.

| # | PRD | template | lines | subsystems | depends on | verdict |
|---|-----|----------|-------|------------|------------|---------|
| 00020 | fail-loud-relationship-resolution-v1 | minimal | 79 | `plugin/feature.py`, `services/zettel_store.py`, tests | none | READY |
| 00030 | rebuild-safety-regression-tests-v1 | minimal | 70 | `tests/plugin`, `tests/e2e` | none | READY |
| 00035 | vault-compatibility-fixes-v1 (was 00091 Phase 0) | standard | 121 | `plugin.py`, `services/zettel_parser.py`, `services/unlinked_mention_service.py`, `adapters/page_links_to_zettels.py`, tests | none | READY |
| 00040 | fix-docs-v1 (was fix-docs-and-cut-release) | minimal | 71 | `README.md` | none | READY |
| 00050 | extract-zettel-parser-v1 | standard | 146 | `entities/zettel.py`, `services/zettel_parser.py`, tests | none | READY |
| 00060 | adopt-composition-delete-facade-v1 | standard | 157 | `entities/zettel.py`, services, adapters, `AGENTS.md`, tests | 00050 | READY |
| 00070 | single-config-source-v1 | standard | 154 | `plugin.py`, `config.py`, `entities/zettel.py`, `services/page_transformer.py`, tests | 00050 | READY |
| 00080 | extract-add-file-helper-v1 | minimal | 70 | `pipeline_context.py`, 4 services, 3 features, new `utils/build_output.py` | none | READY |
| 00090 | type-clean-test-suite-v1 | minimal | 67 | 14 test files, `pyproject.toml`, `.github/workflows/pr-check.yml`, `Makefile` | none (runs after 00020 and 00060, which touch some of the same tests) | READY |
| 00092 | real-zettel-test-factory-v1 (new, from 00090 Scope item 2) | minimal | 60 | `tests/plugin/conftest.py` and 15 named test files | 00060 | READY |
| hold/00093 | verify-real-vault-build-v1 (new, from 00091 Phase 2) | minimal | 59 | private BIM vault, Docker, `dev/bin/verify-bim-build`, buvis/clusters HelmRelease | 00035, container-images stall fix; Phase 1 after 00094 | HOLD (attended, `eligibility: /usr/bin/false`) |
| hold/00094 | cut-release-v1 (new, from 00040 Scope items 3-4) | minimal | 64 | tags, TestPyPI, PyPI, GitHub Release | 00030, 00035, 00040, 00093 Phase 0 | HOLD (attended, `eligibility: /usr/bin/false`) |

Context: `done/` holds 00010 only. `hold/` was created on 2026-12-10. `wip/`, `discovery/` and `intake/` do not exist. Sequence numbers are unique across what exists. No stray non-PRD file is in `backlog/`. Old 00091 Phase 1 (sync-builder stall fix) is now a dated bullet under Gaps in `buvis/container-images` `docs/dev/project-management/audit-results/backlog-review-2026-12-10.md`.

## Findings

### Blocking

Structure and naming (lens A, step 1 hygiene)

- [00020] A: filename `00020-fail-loud-relationship-resolution-v1.md` (suffix added 2026-12-10) had no `-v{n}` suffix, and the body follows no create-prd template (headings are `Problem / Scope (one session) / Out of scope / Acceptance criteria / Downstream impact`; no `## Requirements`, `### Module:`, `### Dependencies`, `## Tasks` with `- [ ]` lines, `## Success Criteria`) -> fails as: selection break (filename shape) and wrong-TDD lock-in (no task line carries an `Acceptance:` clause, so plan-tasks invents them). Fix: rename to `00020-fail-loud-relationship-resolution-v1.md`; rewrite on `assets/minimal.md` (Problem, Solution, Requirements, Implementation with one Module block per touched file, Dependencies, Tasks with one `- [ ] ... - {acceptance}` line per Scope item, Success Criteria).
- [00030] A: same defect (`00030-rebuild-safety-regression-tests-v1.md`, suffix added 2026-12-10; same five free-form headings) -> fails as: selection break, wrong-TDD lock-in. Fix: rename to `...-v1.md`; rewrite on `assets/minimal.md`; name both test files in a Module `Location`.
- [00040] A: same defect (`00040-fix-docs-and-cut-release.md`) -> fails as: selection break, wrong-TDD lock-in. Fix: rename to `...-v1.md`; rewrite the docs half on `assets/minimal.md` (see the split under Reshapes).
- [00050] A: same defect (`00050-extract-zettel-parser-v1.md`, suffix added 2026-12-10). Multi-module refactor squeezed into a brief -> fails as: selection break, wrong-TDD lock-in, coverage-gate block (no `#### Feature:` headings for reviewers to key). Fix: rename to `...-v1.md`; rewrite on `assets/standard.md` with Feature blocks "Move parsing into the parser service" and "Preserve snippet HTML escaping", a Repository Structure tree, Module blocks, Dependency Graph, phased tasks with `Acceptance:`.
- [00060] A: same defect (`00060-adopt-composition-delete-facade-v1.md`, suffix added 2026-12-10) -> fails as: selection break, wrong-TDD lock-in, coverage-gate block. Fix: rename to `...-v1.md`; rewrite on `assets/standard.md`.
- [00070] A: same defect (`00070-single-config-source-v1.md`, suffix added 2026-12-10) -> fails as: selection break, wrong-TDD lock-in, coverage-gate block. Fix: rename to `...-v1.md`; rewrite on `assets/standard.md`.
- [00080] A: same defect (`00080-extract-add-file-helper-v1.md`, suffix added 2026-12-10) -> fails as: selection break, wrong-TDD lock-in. Fix: rename to `...-v1.md`; rewrite on `assets/minimal.md`.
- [00090] A: same defect (`00090-type-clean-test-suite-v1.md`, suffix added 2026-12-10) -> fails as: selection break, wrong-TDD lock-in. Fix: rename to `...-v1.md`; rewrite on `assets/minimal.md` (or `standard.md` if the factory work stays in).

Grounding resolution (step 1 mechanical, `ground_prd.py`: 28 `missing`, 3 `unresolved`, 0 `unverified`)

The cited line ranges are correct (spot-checked by hand, see Skipped for what was not opened). The rows fail because the paths are bare basenames, which the Path rule also forbids.

- [00020] D: 8 `missing` citations (`feature.py:63-64`, `pipeline_context.py:28-31`, `backlink_feature.py:21-22`, `sequence_feature.py:21-22`, `unlinked_mention_feature.py:26-27`, `zettel_store.py:44-47` twice, `link_resolver.py:40-44`) -> fails as: stall on a dangling citation. Fix: prefix each with its repo-relative directory: `mkdocs_zettelkasten/plugin/feature.py`, `mkdocs_zettelkasten/plugin/pipeline_context.py`, `mkdocs_zettelkasten/plugin/features/{backlink,sequence,unlinked_mention}_feature.py`, `mkdocs_zettelkasten/plugin/services/{zettel_store,link_resolver}.py`.
- [00030] D: 1 `missing` (`plugin.py:182-190`) and 2 `unresolved` (`test_serve_rebuild_does_not_duplicate_backlinks`, `test_generated_pages_never_written_to_docs_dir`, new and not declared) -> fails as: stall on a dangling citation. Fix: write `mkdocs_zettelkasten/plugin/plugin.py:182-190`; list both test names on a `New symbols:` line in the Module block.
- [00050] D: 4 `missing` (`zettel.py:418-421` twice, `zettel.py:263-540`, `zettel_parser.py:36-40`) -> fails as: stall on a dangling citation. Fix: prefix `mkdocs_zettelkasten/plugin/entities/zettel.py` and `mkdocs_zettelkasten/plugin/services/zettel_parser.py`.
- [00060] D: 2 `missing` (`zettel.py:57-97`, `zettel.py:135-257`) -> fails as: stall on a dangling citation. Fix: prefix `mkdocs_zettelkasten/plugin/entities/`.
- [00070] D: 6 `missing` (`plugin.py:50-97`, `config.py:9-42`, `zettel.py:72-81`, `plugin.py:125,152-156,219-227,252,263`, `page_transformer.py:82-84`, `page_transformer.py:85`) -> fails as: stall on a dangling citation. Fix: prefix `mkdocs_zettelkasten/plugin/`, `.../entities/`, `.../services/`; split the comma list into one `path:range` citation per range.
- [00080] D: 5 `missing` (`pipeline_context.py:34-53`, `outline_service.py:56-69`, `validation_service.py:107-121`, `workflow_service.py:86-100`, `tags_service.py:113+`) -> fails as: stall on a dangling citation. Fix: prefix `mkdocs_zettelkasten/plugin/` and `mkdocs_zettelkasten/plugin/services/`; write `tags_service.py:113-126` in place of `113+`.
- [00090] D: 2 `missing` (`pr-check.yml:23` twice) -> fails as: stall on a dangling citation. Fix: write `.github/workflows/pr-check.yml:23`.

Executability, coherence, grounding, collisions

- [00020] B: Scope item 1 leaves the behaviour to the implementer: "either raise a clear `ConfigurationError` naming both features, or log a WARNING and disable the dependent. Pick raise if ... warn+disable if ...". `ConfigurationError` does not exist in the repo (`ground_prd` `unresolved`; `rg ConfigurationError` finds nothing). Acceptance repeats the fork: "assert the log record or exception, per choice above" -> fails as: wrong-TDD lock-in (the test author picks one branch, the implementer may pick the other). Fix: pin one. Recommended: "log a WARNING naming the dependent and the missing dependency, and drop the dependent from the returned list" (matches Out of scope "no new config option" and adds no new exception type); delete the raise branch and the `ConfigurationError` name.
- [00030] B: "If either *fails*, stop and escalate: a live rebuild bug exists" and Out of scope "file it as a new P0/P1 PRD" need a human mid-run -> fails as: unattended hang. Fix: replace with a Premise line per create-prd's Premise rule: "Premise: both guarantees hold on the current code. If a new test fails against unmodified production code, stop and report the failing assertion; do not change production code." The loop then stalls the PRD cleanly.
- [00040] B: Scope item 4 and Acceptance need a human and external publication: "Install the rc into a scratch venv, build a tiny sample vault, eyeball cards + backlinks", "skim `git log v0.6.1..HEAD` to choose the bump", "An rc is published to TestPyPI and smoke-tested", "Stable release published", "Verify the published GitHub Release changelog reads sensibly before announcing" -> fails as: unattended hang (tag push triggers PyPI publication, an irreversible external action; human eyeballing is the acceptance test). Fix: HOLD the release half for an attended run; keep only Scope items 1-2 (README) in an autopilot PRD. See Reshapes.
- [00040] E: order break against 00091. 00091 Problem Statement: "BIM must build through mkdocs-git-sync before the 0.7.0 rollout"; spike SPEC "Graduates to: A PRD for the fixes, then release 0.7.0". 00040 Scope 4 cuts that minor release (`release --pre rc1 minor` from v0.6.1 gives 0.7.0) and drains first because 00040 < 00091 -> fails as: order break (the release ships without the crash fixes it exists to carry). Fix: move the plugin-fix part of 00091 to a number below the release PRD, and add it to the release PRD's `Depends on`. See Reshapes.
- [00060] D/B: the PRD says "No call site touches `zettel.meta` or `zettel.rels`" and asks to "Expose `zettel.meta` and `zettel.rels` as the real access path". `Zettel.meta` already exists as a property that returns the raw frontmatter dict (`mkdocs_zettelkasten/plugin/entities/zettel.py:158-160`, backed by `ZettelMeta.meta: dict` at line 64) and has a caller (`mkdocs_zettelkasten/plugin/services/tags_service.py:96`: `dict(zettel.meta)`). `zettel.meta.title` as specified would break that caller, and the result would have `zettel.meta.meta` -> fails as: wrong-TDD lock-in (tests written for `zettel.meta.title` encode a contract that collides with a live one). Fix: author picks the names and the PRD states them. Recommended: keep `Zettel.meta` (the frontmatter dict) unchanged and expose the dataclasses as `zettel.info` or keep the existing private names made public (`zettel.zmeta`, `zettel.rels`); correct the "no call site" sentence.
- [00060] B: Scope item 2 defers a decision: "Decide the cleanest template surface: either keep a *small* curated set of flat properties ... OR expose `zettel.rels` to templates"; Acceptance is adjectives: "passthrough count is materially reduced", "whichever flat fields `content.html` relies on", "the majority of the ≈125 passthrough lines" -> fails as: rework thrash (reviewer and implementer cannot agree on "materially"). Fix: pin the curated set to exactly the fields `content.html` reads today (`backlinks`, `unlinked_mentions`, `suggested_links`, `moc_parents`, `sequence_breadcrumb`, `sequence_children`, `sequence_tree`, `last_update_date`; verified with `rg` on `themes/zettelkasten/content.html`), state "every other passthrough property is deleted", and make the acceptance a test that asserts the property list.
- [00070] B: Acceptance is not checkable in the loop: "demonstrate in the PR description with a walk-through" (the loop opens no PR), "`grep` for the raw-dict access pattern returns only template-facing `extra` usage" (pattern not given), "verify by diffing the effective option set" (no command) -> fails as: rework thrash. Fix: replace with named tests: `test_config_scheme_names_match_dataclass_fields` (the 34 names in `config_scheme` equal `ZettelkastenConfig.__dataclass_fields__`), `test_config_scheme_defaults_match_dataclass` and the command `rg -n 'self\.config\[' mkdocs_zettelkasten/plugin/plugin.py` returning only the `on_config` construction of `zk_config` and the logger setup lines.
- [00090] B/F: Scope item 2 is unbounded: "provide a real-`Zettel` factory (or a typed builder)", "Migrate the most brittle call sites; leave genuinely interaction-focused mocks alone". `_make_zettel_mock` has about 320 uses across 16 test files (`rg -c`). Acceptance: "demonstrate with the composition surface from 00060 if merged" and "CI lint job runs unscoped pyright and passes" (CI is not reachable from the loop) -> fails as: rework thrash (no reviewer can decide when "most brittle" is done), with a plan-expansion stall risk. Fix: author bounds it. Recommended: split. Keep 00090 to Scope items 1 and 3 with acceptance "`uv run pyright` exits 0" and "`.github/workflows/pr-check.yml` and `Makefile` `typecheck` both run `uv run pyright`"; move the factory to its own PRD that names the files to migrate.
- [00091] B: three tasks write outside this repository. Repository Structure lists `container-images/apps/mkdocs-git-sync/...` and `clusters/cluster-home/operations/gtd/mkdocs-zettelkasten/helmrelease.yaml`; Module blocks say "The change belongs to buvis/container-images" and "The HelmRelease belongs to buvis/clusters"; Phase 1's only task starts "In container-images, ..." -> fails as: unattended hang (the write-scope fence denies writes outside the project; the loop commits, reviews and gates in one repo only). Fix: split by repo. See Reshapes.
- [00091] B: Phase 2 and Success Metrics need inputs the session cannot reach: "`dev/bin/verify-bim-build "$BIM_CHECKOUT" "$BIM_SNAPSHOT" "$PLUGIN_WHEEL" "$SYNC_IMAGE"`", "The candidate wheel builds the spike's BIM snapshot ... Docker runs offline at 512 MiB", "depends on: successful paired build and published artifact availability", and the Phase 2 Exit Criteria "The capped verifier ... pass" -> fails as: unattended hang (private vault checkout, a built candidate image, Docker, and artifacts that exist only after a human-run release). Fix: move the paired verification and the pin update to an attended PRD in `hold/`; the autopilot part keeps only the verifier script with a synthetic-fixture acceptance, or drops the script.
- [00091] E: cross-invalidation with 00050 in the current order. 00091 pins "Keep the existing format error boundary in `mkdocs_zettelkasten/plugin/services/zettel_parser.py:26-45`"; 00050 (lower number, runs first) rewrites that file ("Move the parsing staticmethods ... into `services/zettel_parser.py`") -> fails as: stall (premise check on a citation that 00050 moved). Fix: resolved by the renumber under Reshapes (plugin fixes run before 00050). If the order stays, cite by symbol (`ZettelParser.parse_files`, `except ZettelFormatError`) and set `catchup: force`.

### Non-blocking

- [00020] B: acceptance "`mkdocs build` on `docs/` still succeeds ... Verify explicitly" gives no command. Fix: "`uv run mkdocs build --strict` exits 0".
- [00020] B: "Both new tests fail against current `master` and pass with the change" is correct fail-first wording; keep it, but name the tests (for example `test_dependent_feature_disabled_when_dependency_missing`, `test_colliding_filename_tail_logs_warning`).
- [00030] B: test names are given as "e.g."; the test location is a preference ("Prefer a plugin-level or service-chain test"). Fix: pin both names and both files (`tests/plugin/test_rebuild_idempotency.py`, `tests/e2e/test_docs_dir_not_polluted.py` or the chosen existing files).
- [00040] D: "From `config.py`: on by default = cards, backlinks, unlinked mentions, tags, outline, sequences, MOC, validation. Opt-in = graph, preview, suggestions, workflow, editor, math." `mkdocs_zettelkasten/plugin/config.py` has flags only for `validation_enabled`, `editor_enabled`, `graph_enabled`, `preview_enabled`, `suggestions_enabled`, `workflow_enabled`. Cards, tags, outline, sequences, MOC and math have no flag there. Fix: say which rows come from `config.py` and which are always-on features or theme options, so the table is not invented.
- [00040] C: Scope item 1 is a fork ("point at the correct manual-test location, or drop the reference if those checklists are intentionally local-only") and item 2 too ("the README (or the docs config page)"). Fix: pick one each.
- [00040] D: "313 commits sit unreleased since v0.6.1 (59 feat, 82 fix)" is a July count; `project-capsule.md` says 283 (April). Drop the number or recount at execution.
- [00050] B: "drops below ~350 LOC" is approximate; "byte-stable - verify by diffing a build before/after" has no command; "Deletion ledger updated" names no path (the roadmap says `dev/local/deletion-ledger.md`; the file is `docs/dev/project-management/audit-results/deletion-ledger.md`). Fix: "`wc -l` of the entity is at most 350", a `diff -r` of two `site/` builds, and the real ledger path.
- [00050] D: the PRD does not mention that `Zettel.from_parts(meta, rels)` already exists (`entities/zettel.py:115-124`) and is the hand-over seam Scope item 2 asks for. Add a `Reuse:` note.
- [00050] B: full gate in the PRD-level acceptance is fine; keep "Full suite green; `mkdocs build --strict` exit 0" in Success Criteria only (Gate rule), not on task lines after the rewrite.
- [00060] C: "documented in a comment or `CLAUDE.md`": `CLAUDE.md` is a pointer to `AGENTS.md` in this repo. Fix: "documented in `AGENTS.md` under Invariants".
- [00060] B: "rendered docs-site HTML unchanged (diff a build before/after)" has no command. Same fix as 00050.
- [00070] B: "Generate the mkdocs `config_scheme` from the dataclass fields (name + default + type)" does not cover the two fields where scheme and dataclass differ today: `timezone` (scheme `str` default `""`, dataclass `ZoneInfo` default UTC; `plugin.py:74` vs `config.py:20`) and `log_level` (scheme `Choice`). The PRD's "explicit override, documented" clause should name both.
- [00070] D: "the 34-option surface" is correct today (34 entries in `config_scheme`, 34 dataclass fields).
- [00080] B: helper name and signature are open ("e.g. `utils/build_output.py`", "returns/registers the mkdocs `File`", "or alongside it"). The design step can settle it, but the PRD should pin the file path because the Path rule needs it. "byte-identical before/after (diff them)" has no command.
- [00090] G: `Makefile:20` (`typecheck: uv run pyright mkdocs_zettelkasten/`) is scoped the same way as `pr-check.yml:23`; the PRD changes only CI. After it, `make check` and CI disagree. Add the Makefile line to Scope item 3.
- [00090] D: "68 errors across `tests/`" was not re-measured in this review.
- [00091] A: two `(guess)` markers remain ("before its 10-minute timeout (guess)", "report the conflicting paths and preserve the build failure (guess)"). Two is under create-prd's gate of three, but plan-tasks freezes them as written. Resolve both.
- [00091] A: field labels use `·` (`- **Description** · ...`, `**Goal** · ...`) where `assets/standard.md` uses `:`. Headings match the template; change the separator to `:` to match the template wording.
- [00091] C: Path rule. The Repository Structure tree is rooted at `mkdocs-zettelkasten/` with sibling roots `container-images/` and `clusters/`, so paths are not repo-relative. The lane classifier falls back to `full`. After the split, root the tree at the repo.
- [00091] C: Success Metrics bullet 3 (".tpl asset keeps its URL and bytes ... Compare the destination maps") is a BIM-vault fact; the synthetic equivalent is in the Phase 0 `colliding_note` test. Say which one gates the autopilot part.
- [all 00020-00090] B: no frontmatter. create-prd step 5.6 decides `default_model` for every PRD. See Frontmatter tuning.
- [all 00020-00090] hygiene: the eight files are untracked in git (`git status`: `??`), as are `audit-results/`, `meta/` and `prds/done/`; `AGENTS.md` is modified; `master` is 14 commits ahead of `origin/master`. create-prd step 6 commits PRDs on the default branch. Commit and push before a drain so lifecycle moves have history.
- [set] E: terminology and pointer drift. `roadmap.md` ("the ordering authority") does not list 00091 and cites `dev/local/evolution-findings.md` and `dev/local/deletion-ledger.md`, both now under `docs/dev/project-management/audit-results/`. `project-capsule.md` (2026-04-04) says "No PRDs in wip or backlog" and "PRDs: `.local/prds/`".
- [set] E: same-file contention, compatible but order-sensitive: `entities/zettel.py` (00050, then 00060 and 00070), `plugin.py` (00070, 00091), `tests/plugin/conftest.py` `_make_zettel_mock` (00060 "updated once", 00090 replaces mocks). Line citations in 00060 and 00070 into `zettel.py` go stale once 00050 lands; cite by symbol or set `catchup: force` on both.

### Questions

- [00050] Does `Zettel(abs_src_path, src_path, zettel_config=...)` keep working after the move? Scope item 2 says the parser "hands it to the entity, rather than the entity parsing itself in `__init__`", and item 4 says "Keep all existing tests passing". Tests and `services/zettel_parser.py:36-40` construct `Zettel(...)` directly. State whether the constructor stays as a thin delegate or is removed and callers move to `Zettel.from_parts`.
- [00091] Does this repo get a `CHANGELOG.md`? The tree lists `mkdocs-zettelkasten/CHANGELOG.md` and Phase 0 Exit Criteria says "the plugin's user-visible fixes appear in its changelog", but no such file exists, no task creates it, and `AGENTS.md` says "the release changelog is auto-generated" from conventional commits.
- [00040] Is the release meant to be 0.7.0 with the BIM fixes in it (00091's reading), or a release of the July state first (the roadmap's "ship, then improve" reading)? The order break above assumes the former because the spike says so.
- [00091] Where do the container-images and clusters parts go: PRDs in those repos' own backlogs, or one attended hand-off?

## Reshapes

- Split 00091 into three. Reason: three repos, a private input and a human-run release in one PRD; only Phase 0 is runnable by the loop here. (a) Plugin vault-compatibility fixes (Phase 0, the three tasks and their tests) stay in this repo as an autopilot PRD. (b) The sync-builder stall fix (Phase 1) becomes a PRD in `buvis/container-images`' backlog. (c) Paired verification and the HelmRelease pin (Phase 2) become an attended PRD in `hold/`, after the release.
- Renumber part (a) below the release. Reason: order break with 00040 and cross-invalidation with 00050. It needs a number between 00030 and 00040 (for example 00035) or the release PRD moves to the tail. Update `roadmap.md` in the same change.
- Split 00040. Reason: mixed concerns and attended-only work. The README path fix and the default/opt-in table are an autopilot PRD (small; candidate to merge into the 00091 part (a) PRD only if the author accepts unrelated diffs, otherwise keep separate with `design: skip`). The release cut (rc, smoke test, stable, changelog check) is attended: move to `hold/` and run by hand after part (a) and 00030.
- Split 00090. Reason: mechanical type fixes plus CI scope are bounded; the real-`Zettel` factory migration is not. Factory becomes its own PRD after 00060.
- Adjacency: 00050, 00060, 00070 are already consecutive on `entities/zettel.py`. Keep them so.

## Gaps

- No runnable path to the release: after the splits the release is attended work with no checklist PRD. The attended PRD in `hold/` should carry the exact commands.
- 00030 can discover a live rebuild bug; nothing in the backlog fixes it. Accepted by design ("file it as a new PRD"), but the release then waits on a PRD that does not exist.
- The container-images builder fix has no PRD in that repo. Without it the BIM build still stalls on pipe backpressure, whatever lands here.
- `Makefile` `typecheck` stays package-scoped after 00090 (two patterns).
- No PRD refreshes `roadmap.md`, `project-capsule.md` or the stale `dev/local/` pointers. The evolution assessment is from 2026-07-09; consider `/assess-evolution` after the release, not before.
- Fix-type PRDs and regression tests: 00020 and 00091 both require them. No gap.

## End state after this batch

If every PRD ran as intended (after the fixes above): resolution failures are loud, serve rebuilds and `.build/` output are guarded by tests, the three BIM crash classes are fixed with synthetic regressions, the entity holds data while `zettel_parser.py` parses, config has one definition, generated-file registration has one helper, and pyright covers tests. What still lacks: the 0.7.0 release itself, the sync-builder fix and the cluster pin (all outside the loop), a test-side `Zettel` factory unless 00090 is split and both halves run, and current project docs (roadmap, capsule). Run as-is today, the batch would stall or thrash on eight PRDs for structure alone and release before the vault fixes.

## Frontmatter tuning

| PRD | suggestion | why |
|-----|------------|-----|
| 00020 | `default_model: sonnet` + `model_tier_rationale` | once the raise/warn choice is pinned, edits are small and tests fail loudly |
| 00030 | `lane: solo`, `design: skip`, `default_model: sonnet` | test-only, names no production path |
| 00040 (docs half) | `design: skip`, `catchup: skip` | README-only |
| 00050 | `default_model: opus` | equivalence obligation ("pure move", "byte-stable") |
| 00060 | `default_model: opus`, `catchup: force` | cross-cutting shape change across services, adapters, templates; cites `zettel.py` lines that 00050 moves |
| 00070 | `default_model: opus`, `catchup: force` | equivalence obligation on the 34-option surface; cites `zettel.py` and `plugin.py` lines that earlier PRDs move |
| 00080 | `default_model: opus` | equivalence obligation ("output bytes must be identical") |
| 00090 | `default_model: sonnet` | mechanical annotations once the factory is split out |
| 00091 | keep `default_model: opus`; after the split, drop the cross-repo rationale text | the URL-fallback and fence fixes still carry an equivalence obligation |

## Checks not run or not verified

- `prds/wip/`, `prds/hold/`, `discovery/`, `intake/` do not exist; overlap-with-wip and depends-on-hold checks had nothing to read. `ground_prd.py` exits 2 when given the missing `wip/` path, so it was re-run on `backlog/` only.
- `check_links.py`: ran, 0 findings, 0 scan errors.
- Lens D ran inline for all nine PRDs (the skill suggests subagents above about 8 PRDs; none were dispatched).
- Not re-measured: pyright error count (00090 "68"), unreleased commit counts (00040), test pass counts, `mkdocs build --strict` result, whether plugin WARNINGs count under `--strict` (00020), existence of `dev/local/tests/` (00040, gitignored).
- Line citations opened and confirmed by hand: `feature.py:63-64`, `zettel_store.py:44-47`, `plugin.py:50-97,125,152-156,182-190,219-227,252,263`, `config.py:9-42`, `zettel.py:57-97,135-257,418-421`, `zettel_parser.py:36-40`, `pipeline_context.py:34-53`, the four `add_to_build` sites, `README.md:36`, `pr-check.yml:23`, and 00091's three citations. Not opened: `pipeline_context.py:28-31`, `backlink_feature.py:21-22`, `sequence_feature.py:21-22`, `unlinked_mention_feature.py:26-27`, `link_resolver.py:40-44`, `page_transformer.py:82-85`, `zettel.py:72-81` beyond the dataclass listing.
- 00091 cross-repo facts were spot-checked only: `builder.py` drains stdout before stderr and `test_builder.py` has three tests (premise holds today); `helmrelease.yaml` has a 512Mi limit and image tag v0.6.0. The spike branch `spike/real-vault-build` contains commit `8fbe289`; its diff was not read.
- `autopilot check-plan` behaviour on a PRD with zero `- [ ]` task lines (all of 00020-00090 today) was not tested.
- The write-scope fence claim for 00091 rests on the documented behaviour of `enforce_write_scope.py`; it was not exercised.

## Decisions applied

Applied 2026-12-10 by a follow-up pass. Scope: Blocking findings that need no author decision. 8 of 26 Blocking closed; 18 stay open (8 lens A template rewrites, 00070 B, and the 9 findings that need the author). Since this pass, the Mode line above is history: seven PRDs (00020, 00030, 00050-00090) were renamed and edited.

- [00020] A: rename applied (`00020-fail-loud-relationship-resolution-v1.md`). Template rewrite deferred: re-authoring job. Stays open.
- [00030] A: rename applied (`00030-rebuild-safety-regression-tests-v1.md`). Template rewrite deferred: re-authoring job. Stays open.
- [00040] A: skipped. The PRD has verdict HOLD (split first); not renamed, not edited. Stays open.
- [00050] A: rename applied (`00050-extract-zettel-parser-v1.md`). Template rewrite deferred: re-authoring job. Stays open.
- [00060] A: rename applied (`00060-adopt-composition-delete-facade-v1.md`). Template rewrite deferred: re-authoring job. Stays open.
- [00070] A: rename applied (`00070-single-config-source-v1.md`). Template rewrite deferred: re-authoring job. Stays open.
- [00080] A: rename applied (`00080-extract-add-file-helper-v1.md`). Template rewrite deferred: re-authoring job. Stays open.
- [00090] A: rename applied (`00090-type-clean-test-suite-v1.md`). Template rewrite deferred: re-authoring job. Stays open.
- [00020] D: applied. All 8 citations carry repo-relative paths. One range widened, `feature.py:63-64` to `63-66`: with the path fixed, `ground_prd.py` still failed the row because `depends_on` (named on the same PRD line) first occurs on line 65.
- [00030] D: applied. Path prefixed; both test names declared on a `New symbols:` line under Acceptance criteria (the PRD has no Module block until the rewrite).
- [00050] D: applied. Paths prefixed. One range widened, `zettel.py:418-421` to `411-421` on PRD line 12, so that it holds `_make_snippet` (defined on line 411), which the same PRD line names.
- [00060] D: applied.
- [00070] D: applied. Paths prefixed; the comma list is now five `path:range` citations. One range widened, `config.py:9-42` to `8-42`, so that it holds the `class ZettelkastenConfig` line.
- [00080] D: applied. `tags_service.py:113+` is now `113-126` (the `add_tags_file_to_build` body up to `files.append`; checked in the file).
- [00090] D: applied (both occurrences).
- [00030] B: applied. The "stop and escalate" sentence is now a Premise bullet with the recommended wording; the Out of scope bullet points at the Premise and no longer asks to file a new PRD.
- [00070] B: deferred, needs the author. The proposed acceptance contradicts the code and the PRD in two places. (1) `test_config_scheme_defaults_match_dataclass` cannot pass for `timezone`: the scheme default is `""` (`mkdocs_zettelkasten/plugin/plugin.py:74`) and the dataclass default is `ZoneInfo("UTC")` (`mkdocs_zettelkasten/plugin/config.py:20`), and the PRD keeps "explicit override" options without naming them. (2) The allowed-lines list for `rg -n 'self\.config\[' mkdocs_zettelkasten/plugin/plugin.py` omits `plugin.py:163` (`self.config["timezone"]` in `_resolve_timezone`), which must stay a raw read because `zk_config` is built from its result. The author must name the exceptions first.
- Not touched (need the author): [00020] B, [00040] B, [00040] E, [00060] D/B, [00060] B, [00090] B/F, [00091] B (two), [00091] E. Non-blocking findings, Questions and Reshapes were not touched.

Checks after the edits: `check_links.py` 0 findings, 0 scan errors. `ground_prd.py` on `backlog/`: 0 `missing`, 1 `unresolved` (`ConfigurationError` in 00020, part of the open [00020] B finding). No in-repo citation of the old file names exists outside this report.

### Decision walk 2026-12-10

The author's decisions, applied the same day. All 18 open Blocking findings are closed.

1. Template rewrites: 00020, 00030, 00080, 00090 rewritten on `minimal.md`; 00050, 00060, 00070 on `standard.md`. Numbers, slugs, the author's Problem and the earlier citation fixes kept; every task line has an acceptance. Closes the seven lens A findings for those PRDs.
2. [00020] B: pinned to raise. A missing or disabled dependency raises `mkdocs.exceptions.PluginError` (exists in the installed mkdocs 1.6.1; subclass of `BuildError`, which `mkdocs build` turns into a non-zero exit) with both feature names in the message. Warn branch and `ConfigurationError` deleted. The two existing tests that assert the silent skip are replaced, and an `on_config` test is added.
3. [00060] D/B and B: `Zettel.meta` (frontmatter dict) stays; the dataclasses are exposed as `zettel.info` and `zettel.rels`; the "no call site" sentence corrected. The template surface is the flat properties `content.html` reads today, re-verified with `rg`: 13, not the 8 this review listed (also `id`, `is_moc`, `note_type`, `maturity`, `links`). Every other passthrough is deleted; a test asserts the exact list. `catchup: force` set.
4. [00070] B: `test_config_scheme_defaults_match_dataclass` has one named exception, `timezone` (scheme `""`, resolved by `_resolve_timezone`; dataclass `ZoneInfo("UTC")`). `log_level` is not an exception: both defaults are `"INFO"` (checked by script over all 34 options); it differs in type only. The `rg 'self\.config\['` check allows `mkdocs_zettelkasten/plugin/plugin.py:163` (verified: `or self.config["timezone"]` inside `_resolve_timezone`) as the only raw read. `catchup: force` set.
5. [00050]: `catchup: force` set. 00050, 00060, 00070 stay consecutive.
6. [00030]: the "stop and escalate" Premise line kept.
7. [00040] A, B, E: split. `00040-fix-docs-and-cut-release.md` renamed with `git mv` to `00040-fix-docs-v1.md` (it was tracked, not untracked) and rewritten on `minimal.md`: drop the dead `.local/testscripts/` reference (no replacement path exists in the checkout) and add the default vs opt-in table with each row's source. The release cut is the new attended `prds/hold/00094-cut-release-v1.md` (`eligibility: /usr/bin/false`) with exact commands for pre-flight, rc to TestPyPI, smoke test, bump choice, stable release and release-notes check. It depends on 00030, 00035, 00040 and 00093 Phase 0. It records a found defect: `publish.yml` picks the previous tag with `git tag --sort=-v:refname`, which sorts `v0.7.0rc1` above `v0.7.0`, so the stable release notes come out empty; task 12 checks and repairs them.
8. [00091] B (two) and E: split in three. (a) `git mv` to `00035-vault-compatibility-fixes-v1.md`, plugin fixes only, so it runs before 00040 and 00050; the boundary is cited by symbol (`ZettelParser.parse_files`, `except ZettelFormatError`). The verifier script was dropped here (a synthetic run would still need Docker) and moved to 00093. (b) The sync-builder stall fix is a dated bullet under Gaps in `buvis/container-images` `docs/dev/project-management/audit-results/backlog-review-2026-12-10.md` (left uncommitted in that repo). (c) Paired verification, verifier run and HelmRelease pin are the attended `prds/hold/00093-verify-real-vault-build-v1.md` (`eligibility: /usr/bin/false`).
9. [00090] B/F: split. 00090 keeps Scope items 1 and 3 plus the `Makefile` line; acceptance is `uv run pyright` exits 0 and both `pr-check.yml` and `Makefile` run `uv run pyright` (checked in the files). Re-measured: 68 errors in 14 files. The factory is the new `00092-real-zettel-test-factory-v1.md`, bounded to the 15 files that `rg` lists as `_make_zettel_mock` users (279 lines).
10. `roadmap.md`: execution table and shape updated for 00035, 00040 (docs only), 00092 and the two hold PRDs; dependency sanity line rewritten. Its stale `dev/local/` pointers were not touched.

Checks after the decision walk: `check_links.py` 0 findings, 0 scan errors. `ground_prd.py` on `backlog/` and `hold/`: 366 rows, 0 `missing`, 0 `unresolved`, exit 0.

Still open (not Blocking): Question [00050] (does the `Zettel(...)` constructor stay as a thin delegate) is left to the design step. Question [00091] on `CHANGELOG.md` is moot for 00035 (the path was dropped; the repo auto-generates release notes), but the global changelog rule and this repo's practice still disagree. 00035 keeps one `(guess)` and 00093 one. Optional frontmatter from Frontmatter tuning (`lane`, `design: skip`, `catchup: skip`) was not applied. The `docs/dev/` tree, these PRDs included, is rendered into the public docs site.
