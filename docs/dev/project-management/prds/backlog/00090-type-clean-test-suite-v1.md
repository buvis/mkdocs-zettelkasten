# 00090 — Type-clean the test suite

**Phase:** Hygiene · **Depends on:** none (but easier after 00060) · **Size:** S–M

## Problem (finding #10)

`pyright` reports **0 errors on the shipped package** (`mkdocs_zettelkasten/`) but **68
errors across `tests/`**. CI does not catch them: the lint job runs
`pyright mkdocs_zettelkasten/` (`.github/workflows/pr-check.yml:23`), scoped to the package. So the test
suite's type story is quietly broken.

The errors cluster in a few patterns:
- `_make_zettel_mock` accepts a too-narrow `path` type — call sites pass `str` where a
  `Path | PurePosixPath | None` is declared (`tests/plugin/adapters/test_prev_next_page.py`
  and others),
- `on_post_build`/`on_files` test calls pass a plain `dict` where `MkDocsConfig` is
  expected (`tests/plugin/test_plugin.py`),
- dev-script tests can't resolve their imports (`tests/scripts/test_check_contrast.py`,
  `test_import_obsidian.py`).

There is also a deeper signal here: the suite leans on `MagicMock` Zettels via
`_make_zettel_mock`, so **every new Zettel field must be manually added to the mock** —
brittle, and the reason several of these type errors exist.

## Scope (one session)

1. Fix the mechanical type errors: widen/annotate `_make_zettel_mock`'s `path` parameter;
   type the mkdocs-config test doubles correctly (or use a typed helper); make the dev-
   script tests resolvable (add the scripts dir to the path/config so pyright finds them).
2. Reduce mock brittleness at its root: provide a real-`Zettel` factory (or a typed builder)
   for tests that only need a populated entity, so adding a field updates one factory
   instead of N mocks. Migrate the most brittle call sites; leave genuinely
   interaction-focused mocks alone.
3. Extend CI to cover tests: change `.github/workflows/pr-check.yml:23` to `pyright` (whole repo) — but only
   after the errors are cleared, so the gate goes green-to-green.

## Out of scope

- Rewriting passing tests that aren't type-broken.
- Changing production types.

## Acceptance criteria

- `uv run pyright` (whole repo, unscoped) → 0 errors.
- CI lint job runs unscoped pyright and passes.
- Adding a new Zettel field requires touching one test factory, not many mocks —
  demonstrate with the composition surface from 00060 if merged.

## Downstream impact

None. Test/CI only.
