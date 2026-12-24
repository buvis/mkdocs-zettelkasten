# agoge strategy profile: mkdocs-zettelkasten

## Surfaces

All commands below ran on 2026-12-24 in a scratch clone of HEAD `0da277d`, not in the target.

**Setup (every lane).** Work in a clone under your scratch root. Do not run `uv run` in the target.

```bash
export UV_CACHE_DIR="$SCRATCH/uvcache" UV_PYTHON_DOWNLOADS=never TMPDIR="$SCRATCH/tmp"
git clone --no-hardlinks /Users/bob/git/src/github.com/buvis/mkdocs-zettelkasten "$SCRATCH/repo"
mkdir -p "$TMPDIR"
uv sync --frozen --directory "$SCRATCH/repo"
```

`.python-version` pins 3.14.4, which is installed. uv also lists managed 3.10 to 3.13, so the CI matrix is likely reproducible (not run).

| Surface | Command (prefix `uv run --frozen --directory "$SCRATCH/repo"`) | Result |
|---|---|---|
| Unit and script tests | `pytest tests/ --ignore=tests/e2e` | 690 passed, about 5 s, 97% coverage |
| Browser tests | `pytest tests/e2e -p no:cacheprovider --basetemp="$SCRATCH/bt"` | 208 passed, 1 pytest deprecation warning, about 52 s |
| Lint, format, types | `ruff check .`, `ruff format --check .`, `pyright` | all clean |
| Demo site build | `mkdocs build --strict -d "$SCRATCH/site"` | exit 0; plugin logs broken-link and missing-embed warnings for demo notes, and `--strict` does not fail on them |
| Overlay configs | `mkdocs build -f tests/e2e/configs/<name>.yml -d <dir>` | all 10 build |
| Dev server | `mkdocs serve -a 127.0.0.1:8765` | HTTP 200 at `/mkdocs-zettelkasten/` |
| Package | `uv build --directory "$SCRATCH/repo" -o "$SCRATCH/dist"` (no `uv run` prefix) | wheel and sdist built, version `0.6.2.dev599` |
| CLI: MkDocs | `mkdocs --help` | works |
| CLI: Obsidian importer | `python dev/scripts/import_obsidian.py --help` | works (`--input-dir`, `--output-dir`) |
| CLI: contrast checker | `python dev/scripts/check_contrast.py` | runs; exit 1, 233/250 pass |
| CLI: release | `dev/bin/release [--dry-run] [--pre <suffix>] [patch\|minor\|major]` | **not run**: the `warden` hook refused it. Read only. A real run tags and pushes; never run it. |

**Server lifetime.** The `warden` hook refused `kill`. Start `mkdocs serve` with the Bash tool's `run_in_background` and a `timeout`, and do not append `&` or `kill`. The first `curl` may need `--retry-connrefused`.

**Browser.** `playwright` 1.66.0 and `pytest-playwright` 0.10.0 come from the dev group. Chromium, Firefox and WebKit builds are in `~/Library/Caches/ms-playwright`. Only Chromium was exercised.

**Database.** None. State is Markdown files, git history and in-memory stores. Fixtures are `docs/` (30 zettels), `tests/e2e/fixtures/` and the overlay configs.

**External services.**

| Service | Used by | Reach on 2026-12-24 |
|---|---|---|
| GitHub contents API | `themes/zettelkasten/js/editor.js` (read and write with a user token, held in memory) | host answers 200; no test token, and writes are external |
| cdn.jsdelivr.net (KaTeX, with SRI) | `base.html` | 200 |
| Google Tag Manager | `base.html`, only when analytics is configured | not probed |
| PyPI / TestPyPI publish | `.github/workflows/publish.yml` | PyPI JSON reads 200; publishing is out of bounds |
| GitHub releases and PRs | `gh release list`, `gh pr list` | read access works |

**Noticed, not fixed.**

- `check_contrast.py` reports 17 failures: link colour below 4.5:1 in many schemes, and four failures in `solarized` dark (body, links, accent, code). `zenburn` light links are 2.13:1. The script is not a step in `pr-check.yml`.
- `CHANGELOG.md` `[Unreleased]` has only `### Fixed`, while `git log v0.6.1..HEAD` holds many `feat` and `perf` commits (graph, sequences, suggestions, workflow, unlinked mentions). HEAD is 599 commits past `v0.6.1` (latest release, 2026-02-24).
- `publish.yml` builds with Python 3.15; the `pr-check.yml` matrix stops at 3.14.
- Renovate PR #207 (`pymdown-extensions` v14) is open.
- An ignored `MagicMock/` directory is left in the target root.

## Per-specialist strategy

| Specialist | Verdict | Tactics |
|---|---|---|
| walter (journeys) | **armed** | (1) Build the wheel, install it in a fresh venv under scratch, `mkdocs new`, set `theme: zettelkasten` and the plugin, then follow `README.md` and `docs/20211122194827.md` / `20211122195311.md` literally. Then `build --strict` and `serve`. (2) Make a small fake Obsidian vault, run `import_obsidian.py`, build the output. (3) Author journey: add notes with wiki links, embeds, `sequence`, MOC role and bad frontmatter; rebuild under `serve` and check backlinks, tags, outline and validation pages. (4) Repeat with `use_directory_urls: false` and no `site_url`. |
| heidi (integration and db) | **armed** | No database; cover integration seams. (1) MkDocs hooks: serve-rebuild idempotency, `exclude_docs`, output collisions, generated pages under `.build/`, feature `depends_on` combinations. (2) Git metadata: scratch repos that are shallow, have no commits, or are not git at all. (3) Cross-output agreement of `graph.json`, `previews.json`, `suggestions.json` and HTML links under each URL mode. (4) Malformed `tags` in raw-metadata consumers (`suggestion_service.py`, `graph_exporter.py`); the capsule records a known crash there, deferred, so confirm it and report it as known. (5) Run the plugin tests on 3.10 and 3.14, and check the `pymdown-extensions` v14 bump in a scratch copy. |
| judy (UX in a browser) | **armed** | Serve a built site and drive it with Playwright from the synced venv. Cover the demo config and overlays `editor`, `graph`, `preview`, `math`, `topnav`, `suggestions`, `workflow`. Check mobile widths, keyboard-only use, dark mode (`emulate_media` before `goto`), modals, graph page and settings. Judge the contrast failures above on rendered pages. Mock the GitHub API for the editor flow. |
| wendy (release and changelog truth) | **armed** | (1) Compare `CHANGELOG.md` with `git log v0.6.1..HEAD`. (2) Check `README.md`, `docs/20260224072143.md` (configuration) and feature notes against `plugin/config.py` and real builds. (3) Build the wheel and list its contents (theme assets, templates, schemes, locales). (4) Read `dev/bin/release` and `publish.yml` for tag, pre-release and changelog-generation behaviour; `release` may be refused by the hook, so do not work around it. (5) `gh release list`, `gh pr list` read-only. |
| peggy (performance) | **armed** | Generate synthetic vaults in scratch (for example 100, 1000, 5000 notes with links, tags, sequences, shared title words). Time `mkdocs build -q` and profile with `python -m cProfile`; watch unlinked mentions, suggestions, transclusion and git-date lookup per file (run one vault under git). Measure output size of `graph.json` and `previews.json`, then graph page load and frame behaviour in Playwright. Baseline: demo build reported 1.8 s. |
| trudy (runtime security) | **armed** | Static output plus a browser editor. (1) Put `<script>`, `<img onerror>` and attribute breakouts in titles, tags, IDs, link labels, filenames and body text; build and open in Playwright. Targets: `\|safe` snippets (`content.html` backlinks and mentions), `preview.js` tooltip, `graph.js`, generated tags/outline/validation/workflow pages. (2) Transclusion and link paths that escape `docs_dir`, including symlinks. (3) `import_obsidian.py` with hostile names, symlinks and traversal. (4) Editor: `SAFE_SLUG` bypass (`..` is allowed by the pattern as read), `srcPath`/`docsPrefix` injection, token exposure; mock all GitHub calls. (5) Inline script in `base.html`: `localStorage` values flowing into a stylesheet URL. Local loopback only. |

## Mocking strategy

| External | Mock | Reporting |
|---|---|---|
| GitHub contents API (editor) | Playwright `page.route("https://api.github.com/**", ...)` returning fixture file and SHA JSON, plus 401, 404 and 409 cases; use a fake token | `mocked`, never `verified` |
| Google Tag Manager | `page.route` abort, with a fake `gtag` value | `mocked` |
| KaTeX CDN | none needed (reachable). If a lane blocks it to test offline behaviour, say so | real, or `mocked` when routed |
| PyPI / TestPyPI publish, git push, tag | do not mock or call; read workflow files only | unverified |

## Authoring assignments

- Plugin logic and integration defects: `tests/plugin/` under `pytest`, using the real-`Zettel` factory.
- Browser-visible defects, including XSS and editor behaviour (GitHub API routed): `tests/e2e/` under `pytest-playwright`.
- Importer defects: `tests/scripts/test_import_obsidian.py` under `pytest`.
- No durable timing tests for performance findings.

## Pins and vetoes

Authorization: not asserted

## Freshness stamp

- Last recon: 2026-12-24
- Target HEAD: `0da277dd0bdf181741f2b0ab12a9fccb51c7e5c0`
