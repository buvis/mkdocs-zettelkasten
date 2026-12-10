# Portfolio sweep 2026-12-10

Read-only check of the 41 gita-registered repos for the issues fixed in this repo on
2026-12-10 (4de39ab, 1a99c06, e0cf545, 1c52fd2, plus branch protection). Nothing outside
this repo was changed.

## Same causes as mkdocs-zettelkasten

| # | Issue | Other repos |
|---|-------|-------------|
| 1 | Legacy tz names (`US/Eastern` etc.) fail on ubuntu 26.04 runners | None. Only hits: copies of this session's CI logs in `cellar`'s `.claude` backup. |
| 2 | ruff 0.17 findings under `select = ["ALL"]` block lock maintenance | None. No other repo selects ALL. |
| 3 | `.pre-commit-config.yaml` pins ruff apart from `uv.lock` | **gems**: hook v0.16.3, lock 0.17.6. Same drift; fix as in 1a99c06. |
| 5 | Test jobs not required, so bot PRs merge red | **feedback**: protected, no required checks. (Corrected: **gems** `test` and **container-images** `Test` are gate jobs that already need every CI job. #639, #652, #663 merged with all builds green; only `renovate/artifacts` failed, see #669.) |

Checks for #1 and #3: `sweep.py` (skill sweep-fix) and a `rg --hidden` pass. Sweep #1 control
verified at 4de39ab. `strict` (up to date) cannot be read without admin; not checked.

## Stuck dependency PRs with other causes

- **container-images** #516, #580: `npm ci` fails, lock out of sync with `package.json`
  for `exchanger` and `koolna-webui`. Renovate cannot regenerate `package-lock.json` there
  (`renovate/artifacts`); lock maintenance PRs merge without those updates.
- **container-images** #585 (Node 26): `koolna-node` lacks `libatomic.so.1`. Fixed on the
  branch 2026-12-10.
- **gems** #336, **engram** #15: tree-sitter-language-pack v2 changed `ProcessConfig`
  (`structure` argument); mypy and tests fail. Needs code changes.
- **gems** #340 (Dependabot, cryptography): `uv.lock` not updated, `--locked` fails everywhere.
  Relocked on the branch 2026-12-10. Dependabot's `pip` ecosystem never updates `uv.lock`.
- **gems** #342 (walkdir v3, Rust): the `dot` failure was a Python 3.11 test bug that master
  fixed in 48012561; master merged into the branch 2026-12-10. No walkdir change needed.
- **agent-plugins** #15, #16, #17, #23: `test_ci_autopilot_wired_with_python312_and_complete_pinned_plugins_job`
  asserts pinned CI versions, so every bump fails it.
- **ovcaq** #1 (onboarding): CI runs macOS-only code on Linux (`renameatx_np`).
- **home** #93, #96 and **feedback** #2-#7: green, "Automerge: Enabled", but the repos run no CI
  checks. Renovate does not automerge without passing checks unless `ignoreTests` is set.
- **clusters** #4511 (lock maintenance): green, auto-merge on, BEHIND since 2026-06-15. The
  branch has two manual "Merge branch 'master'" commits (2026-05-06, 2026-06-09), so Renovate
  treats it as edited and no longer rebases it. Do not use "Update branch" on Renovate
  automerge PRs under a strict rule.
- Renovate onboarding PRs never merged, so Renovate is inactive: **claude-git-ferry** #2,
  **claude-plugins** #1, **claude-agoge** #1, **mcp-servers** #1, **ovcaq** #1.

## Issues opened

buvis/gems#347 (pre-commit ruff), buvis/gems#349 and
buvis/engram#16 (tree-sitter v2), buvis/container-images#669 (npm lockfiles), buvis/clusters#5118 (#4511),
buvis/home#97 and buvis/feedback#11 (no CI), buvis/agent-plugins#31 (pinned-version test),
buvis/claude-git-ferry#3, buvis/claude-plugins#2, buvis/claude-agoge#2, buvis/mcp-servers#2
(onboarding), buvis/ovcaq#2 (Linux CI), buvis/agent-skills#54 (sweep-fix hidden files).
Closed as wrong: buvis/gems#348 and buvis/container-images#668 (required checks already gate
every job).

## Gaps

- sweep-fix's `sweep.py` runs `rg` without `--hidden`, so it never reads `.github/` or
  `.pre-commit-config.yaml`; sweep #3 returned 8 hits, all agent logs in gems. Fix belongs in
  `buvis/agent-skills`.
- Not on GitHub or no origin, so no PR/protection check: jink, calcard-mcp, agoge-gym,
  codex-plugins, tower, mirror (GitLab). `tbouska/bobiste` does not resolve on GitHub.
