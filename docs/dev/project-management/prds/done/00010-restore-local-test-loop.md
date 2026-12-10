# 00010 — Restore the local test/dev loop

**Phase:** P0 (stop-the-bleeding) · **Depends on:** none · **Size:** XS

## Problem

Every local `make test`, `make test-e2e`, `make run`, and the e2e conftest's
`uv run mkdocs build` subprocess fails immediately with:

```
error: No interpreter found for Python 3.14.6 in managed installations or search path
```

`.python-version:1` pins `3.14.6`. The newest interpreter actually installed on the
maintainer's machine is `3.14.4` (via homebrew/mise); uv has 3.10–3.13. The pin was
committed by a Renovate PR: `692b9b5 chore(deps): update all non-major dependencies to
v3.14.6 (#161)` on 2026-06-13.

CI does not catch this: every CI job passes an explicit `python-version` to setup-uv
(`pr-check.yml:35` matrix, `:46` e2e), which overrides `.python-version`. So the pin
breaks **only local development**, invisibly, and has done so for a month. This is the
direct cause of "I'm postponing testing... it feels out of control": the loop that builds
confidence has been dead.

Proof it is the *only* cause: with an available interpreter, the full suite is green —
`uv run -p 3.14.4 pytest tests/plugin` → 546 passed; `pytest tests/e2e` → 202 passed;
`mkdocs build --strict` → exit 0; `ruff check` → clean.

## Scope (one session)

1. Set `.python-version` to an interpreter that is broadly installable and CI-covered.
   Recommended: `3.14.4` (matches installed homebrew/mise, and CI's `3.14` matrix entry
   resolves to it). If future-proofing is preferred, a `3.12` floor is the safest common
   denominator — CI already special-cases 3.12 for lint/e2e.
2. Stop Renovate from silently re-bumping the interpreter pin. In `renovate.json`, add a
   `packageRules` entry that disables updates for the python-version manager (or the
   `python-version` datasource), OR add `.python-version` to `ignorePaths`. Document the
   choice in the PR body.
3. Verify the loop by running `make test`, `make test-e2e`, and `make run` (build only, no
   need to keep serving) and pasting the pass counts into the PR.

## Out of scope

- Changing the supported Python range in `pyproject.toml` (`>=3.10` stays).
- Any test or source change.

## Acceptance criteria

- `make test` and `make test-e2e` run to completion locally with no interpreter error.
- Reported counts match CI: ≥546 unit, ≥202 e2e passing.
- Renovate can no longer change `.python-version` without an explicit opt-in (demonstrate
  by explaining the `renovate.json` rule).

## Downstream impact

None. Dev-tooling only; no change to the shipped package or the docs site.
