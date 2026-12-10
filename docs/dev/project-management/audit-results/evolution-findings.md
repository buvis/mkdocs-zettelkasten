# Evolution assessment — mkdocs-zettelkasten

Date: 2026-07-09 · Base: v0.6.1 · Head: master (313 commits ahead, 0 released)

## Verdict (answering the four questions)

**Have we broken the true promise?** No. `pip install` + a minimal config still renders
pages as zettel cards with backlinks, and it does so correctly. All 748 tests pass
(546 unit + 202 e2e), `mkdocs build --strict` exits 0, ruff is clean, and pyright reports
0 errors on the shipped package. The nine content features added since v0.6.1 are wired
through one clean pipeline, not bolted on.

**Is the code still maintainable?** Mostly yes. The Feature-architecture migration
*landed completely* — there is no half-built dual code path. The debt that exists is
localized and nameable: one 540-line entity file doing four jobs, a composition that was
introduced but never actually adopted (≈125 lines of passthrough), and configuration
defined in three places. None of this is rot; all of it is one weekend of focused work.

**Where's the growth unlock?** Finish the seam that was started. The Zettel entity still
hosts its own parser and re-flattens its own composed parts. Extracting the parser,
exposing `meta`/`rels`, and making the config dataclass the single source of truth turns
the #1 churn file into a boring data class and makes every future feature cheaper.

**Why does it feel out of control?** One concrete, committed reason and one discipline gap:

1. **`.python-version` pins `3.14.6`, which is installed nowhere on your machine.**
   A Renovate PR (#161, "update all non-major dependencies to v3.14.6", 2026-06-13) bumped
   it. Since then every `make test`, `make test-e2e`, and `make run` dies with
   *"No interpreter found for Python 3.14.6"* before a single test runs. CI stays green
   because every CI job passes an explicit `python-version` to setup-uv (`pr-check.yml:35,46`),
   overriding the pin. So the loop that would give you confidence has been broken for a
   month, invisibly. **This is the single highest-value fix in this document.**
2. **313 unreleased commits.** Nothing is broken, but a month of unshipped work with no
   release cut is its own low-grade anxiety. The release is cheap (auto-changelog from
   conventional commits) once the loop is restored.

With the interpreter available, the whole suite is green in ~52s. The features work. The
confidence problem is a tooling problem wearing a code-quality mask.

---

## What the architecture gets right (do not "fix" these)

- **The Feature migration is complete, not half-landed.** Features write only their own
  `ctx` field in `compute()`; `RelationshipMaterializer.materialize_all` is the *sole*
  writer onto zettels, called once (`plugin.py:194`); the old mutation adapters were
  deleted with their tests (commit a81d195, −835 lines). The surviving `adapt_page`
  no-ops are documented protocol stubs, not a second code path.
- **Layering is genuinely clean.** `entities/` and `utils/` import zero mkdocs; features
  never import each other and declare dependencies enforced by a topological sort
  (`feature.py:46-74`).
- **The shared LinkMap works as designed.** Resolved once per build and reused by
  backlinks, suggestions, unlinked mentions, and validation — no duplicate resolution.
- **Test seams are excellent.** 67 of 72 test files import no mkdocs types; services take
  plain `(store, dicts, thresholds)` params.
- **XSS is handled.** Jinja `autoescape=True` (`jinja_utils.py:20,30`); both `|safe`
  snippet sinks escape at build time before inserting `<mark>` (`zettel.py:418-421`,
  `unlinked_mention_service.py:117-123`); the only non-vendor `innerHTML` sink writes a
  hardcoded keycode map (`base.js:195`).
- **Sensible defaults.** The opinionated/heavy features (graph, preview, suggestions,
  workflow dashboard, editor) are all opt-in (`config.py:23,30-33`). A fresh install gets
  cards + backlinks + unlinked mentions + tags + outline + sequences + validation.

---

## Ranked findings (all NEW — no prior backlog existed)

Severity is calibrated to *this* project (solo, static-site build plugin). "Critical"
here means "blocks the maintainer from working," not "data loss."

| # | Sev | Lens | Defect | Evidence | Why it matters | Fix direction |
|---|-----|------|--------|----------|----------------|---------------|
| 1 | **Critical** | Tooling | `.python-version` pins an interpreter installed nowhere locally; all `make test/test-e2e/run` fail before running | `.python-version:1` = `3.14.6`; committed by Renovate #161 (692b9b5); local max is 3.14.4 | The local test loop — the thing that restores confidence — has been dead for a month; invisible in CI | Set to `3.14.4` (or a broadly-installed floor); stop Renovate from bumping it (`renovate.json`) |
| 2 | **High** | Arch | `entities/zettel.py` is 540 LOC = entity + parser + snippet + git-date logic | `zettel.py:263-540`; #1 churn file (25 non-dep touches since v0.6.1) | Every frontmatter/format feature must land in this one file; it is where change concentrates | Move parsing staticmethods into `services/zettel_parser.py`; entity holds data only |
| 3 | **Med** | Arch | Composition is a facade: `ZettelMeta`/`ZettelRelationships` exist but are re-flattened behind ≈125 passthrough lines; no call site uses the parts | `zettel.py:57-97` (real), `zettel.py:135-257` (16 reads + 8 property/setter pairs) | The split added boilerplate without buying a seam; the decoupling it promised never happened | Expose `zettel.meta` / `zettel.rels`; delete the passthroughs behind one template pass |
| 4 | **Med** | Arch | Options are defined in 3 places that can silently drift | `config_scheme` (`plugin.py:50-97`) + `ZettelkastenConfig` (`config.py:9-42`) + `ZettelMeta` key/format fields (`zettel.py:72-81`; `id_format` duplicated) | Adding one option = 3 edits + docs; defaults can diverge | Generate `config_scheme` from the dataclass; inject key names, don't re-default them |
| 5 | **Med** | Arch | Two idioms for reading config: typed `zk_config` vs raw mkdocs dict, mixed within one function | 10 raw-dict reads (`plugin.py:125,152-156,219-227,252,263`); `page_transformer.py:82-84` uses `config["extra"]` while `:85` uses `ctx.config` | Every new feature has to guess which transport to use | Route all plugin reads through `zk_config`/`ctx.config`; reserve `extra` for templates |
| 6 | **Med** | Correctness | `resolve_features` silently drops an unsatisfied `depends_on`; the dependent still runs against empty defaults | `feature.py:63-64` (`by_name.get(name)` → None → skip); consumes empty dicts at `pipeline_context.py:28-31` | Latent today (all depended-on features are hard-enabled) but the first person to gate one gets silently empty graphs/dashboards | Raise, or warn and disable the dependent |
| 7 | **Med** | Tests | No regression test proves `mkdocs serve` rebuilds don't accumulate duplicate backlinks/mentions/moc_parents, nor that generated pages don't pollute source `docs/` | No test in `tests/e2e` or `tests/plugin` runs the plugin twice on one store; `.build/` output verified safe but unguarded | This is exactly the "features feel out of control" fear — untested rebuild idempotency | Add a serve-rebuild idempotency test + a docs-dir non-pollution assertion |
| 8 | **Low** | Correctness | Ambiguous wiki links resolve silently first-wins (lowest id) | `zettel_store.py:44-47` (suffix index keeps lowest id), `link_resolver.py:40-44` | Two notes named `intro.md` produce a confident wrong backlink edge with no warning | Log or collect collided tails as ambiguous |
| 9 | **Low** | Simplify | "Add generated file to build" copied 5× | `pipeline_context.py:34-53` (`export_json`, an I/O helper misfiled in the context module), `outline_service.py:56-69`, `validation_service.py:107-121`, `workflow_service.py:86-100`, `tags_service.py:113+` | Five near-identical blocks drift independently | One shared helper; move `export_json` out of `pipeline_context` |
| 10 | **Low** | Tests | 68 pyright errors in `tests/`, invisible to CI (pyright scoped to package, `pr-check.yml:23`) | mock brittleness: `_make_zettel_mock` str-vs-Path, dict-vs-`MkDocsConfig`, unresolved dev-script imports | Undermines the "typed" story; every new Zettel field must be hand-added to mocks | Type-clean tests or widen `_make_zettel_mock` signature; consider a real-Zettel factory |
| 11 | **Low** | Docs | README points to a path that does not exist | `README.md:36` → `.local/testscripts/`; real path is `dev/local/tests/` (gitignored) | A maintainer following their own README hits a dead end | Fix the path; document on-by-default vs opt-in features |
| 12 | **Low** | Release | 313 unreleased commits (59 feat, 82 fix, 31% fix-ratio) since v0.6.1 | `git log v0.6.1..HEAD` | Unshipped work is a standing confidence tax; the release itself is cheap | Cut an rc → smoke test → tag stable |

---

## Checked and safe (hazards ruled out)

- **No source-dir pollution.** Generated `tags.md`/`outline.md`/`validation.md`/`workflow.md`
  are written to a gitignored `.build/` at repo root, then added to the site via mkdocs
  `File` objects — not into `docs/`. Verified by running the strict build and inspecting
  `.build/`.
- **No stale serve state.** The pipeline context `_ctx` is rebuilt every `on_files`
  (`plugin.py:182-190`), so serve rebuilds don't carry stale caches. (Note: an explicit
  *test* for this is finding #7 — the behavior is correct, the guard is missing.)
- **No dead config.** All 34 config options trace to consumers (24 typed, 10 via dict).
- **No import cycles.** Full edge map is acyclic.
- **`pipeline_context` is not a god-bag.** 7 init + 4 feature-output fields, exactly one
  writer per output field.
- **No old/new dual paths.** The 5 surviving adapters (title, ref, transclusion, links,
  prev/next) are markdown-render transforms, semantically distinct from relationship
  materialization. prev/next nav (id-order adjacency) is *not* a duplicate of sequence
  trees.

---

## The one root cause behind the arch findings (#2–#5)

**The Zettel entity is a half-finished seam.** Someone started decomposing it — the
`ZettelMeta`/`ZettelRelationships` dataclasses are real and the `ZettelkastenConfig`
dataclass exists — but the decomposition was never *adopted*. The entity still:
- hosts the whole parser (findings #2),
- re-flattens its own composed parts behind passthroughs (finding #3),
- carries a third copy of the config keys/format (finding #4),

while the plugin reads config through two different transports (finding #5).

Finishing this one seam is the highest-leverage phase in the roadmap. It is why P2 below
is sequenced as the "leverage" phase: it makes every subsequent feature cheaper and
directly shrinks the file that attracts the most change.

---

## Top-3 user-facing wins

Ranked by (user value × likelihood it lands cleanly). The promise is intact and the heavy
features are already opt-in, so the biggest wins here are *shipping and clarifying*, not
new features — those would compete with the safety work for the same hands.

1. **Cut the release (PRD 00040).** Users have been stuck on v0.6.1 for a month; every
   feature in this assessment is invisible to anyone who `pip install`s today. Highest
   value, essentially certain to land. What it takes: 00010 + 00030, then `release`.
2. **A "what you get out of the box" section + 2-minute quickstart (part of 00040).** New
   users currently cannot tell from the docs what renders by default vs what needs a flag
   (graph, preview, suggestions, workflow, editor are all opt-in). High value, trivial:
   one README table sourced from `config.py` defaults plus a minimal `mkdocs.yml` snippet.
3. **Widen the `pymdown-extensions` cap to reduce install conflicts.** The pin
   `pymdown-extensions>=10,<11` (`pyproject.toml:19`) blocks co-installation with any
   environment that needs pymdownx v11 (this is exactly what open Renovate PR #166
   proposes). A hard pip resolution wall at install time is the worst kind of user-facing
   failure. Medium-high value; what it takes: build + test against v11, and if green widen
   to `>=10,<12`. **Compat status UNVERIFIED** — not tested against v11 in this assessment;
   PR #166 is the vehicle.
   **Done 2026-12-10 (e0cf545, 1c52fd2):** widened to `>=10,<14`; uv locks 13.1.2 for
   Python >=3.11.5 and 12.3 for 3.10. Unit, e2e, pyright and strict docs build pass.
   Superseded Renovate PRs #177 (`>=11,<12`) and #204 (`>=13,<14`, which drops 3.10).

## Health metrics

| Metric | Value | Read |
|--------|-------|------|
| Tests (unit / e2e) | 546 / 202 — all green in ~52s | Healthy |
| `mkdocs build --strict` | exit 0 | Healthy |
| ruff | clean | Healthy |
| pyright (package) | 0 errors | Healthy |
| pyright (tests) | 68 errors, CI-invisible | Finding #10 |
| Source LOC (excl. vendor/fonts) | 12,763 (4,021 Python) | Healthy |
| Files > 400 LOC (Python) | 1 (`zettel.py`, 540) | Finding #2 |
| Commits since v0.6.1 | 313 (59 feat / 82 fix / 42 test / 38 refactor) | Finding #12 |
| Fix-commit ratio | 31% | Thrash signal; concentrated in `theme.css`, `plugin.py`, `content.html`, `workflow_service.py` |
| Churn leaders | `plugin.py` (34), `theme.css` (31), `zettel.py` (25), `workflow_service.py` (21) | #2 (zettel), theme CSS is presentation iteration (benign) |
