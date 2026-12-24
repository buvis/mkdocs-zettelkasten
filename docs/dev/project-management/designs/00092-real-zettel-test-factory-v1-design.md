# Design: real-Zettel test factory (PRD 00092)

## Architecture fit

Test-only change. The factory sits in the shared plugin test conftest, beside the mock, and builds the domain entity through its public seam `Zettel.from_parts(ZettelMeta, ZettelRelationships)` (`mkdocs_zettelkasten/plugin/entities/zettel.py`). No file under `mkdocs_zettelkasten/` changes. No CHANGELOG entry (test/refactor commits).

## Module placement

Edits only, no new files.

- `tests/plugin/conftest.py`: add `_build_zettel`; delete `_make_zettel_mock` and `_finish_zettel_mock` only under the deletion rule.
- `tests/plugin/entities/test_zettel_composition.py`: add `test_build_zettel_returns_populated_real_zettel`.
- The 15 test files the PRD names: replace `_make_zettel_mock` with `_build_zettel` at each call site and import.

`tests/plugin/test_zettel_mock.py` also calls `_make_zettel_mock` (3 matching lines). It is not one of the 15 files and it tests the mock itself. It stays untouched, so the deletion condition is false and **the mock and `_finish_zettel_mock` stay**. The run report names it as the remaining user.

## Interfaces & contracts

In `tests/plugin/conftest.py`:

```python
def _build_zettel(
    zettel_id: int,
    *,
    title: str = "Untitled",
    rel_path: str = "note.md",
    path: str | Path | PurePosixPath | None = None,
    note_type: str | None = None,
    maturity: str | None = None,
    links: list[str] | None = None,
    role: str | None = None,
    body: str = "",
    sequence_parent_id: int | None = None,
    source: str | None = None,
    backlinks: list[LinkRef] | None = None,
    moc_parents: list[LinkRef] | None = None,
    link_snippets: dict[str, str] | None = None,
    unlinked_mentions: list[LinkRef] | None = None,
    suggested_links: list[SuggestionRef] | None = None,
    sequence_parent: SequenceRef | None = None,
    sequence_children: list[SequenceRef] | None = None,
    sequence_breadcrumb: list[SequenceRef] | None = None,
    sequence_tree: list[SequenceTreeNode] | None = None,
    last_update_date: str = "",
    meta: dict | None = None,
) -> Zettel:
```

- `path`: `Path(path)` if `path is not None`, else `Path(rel_path)`.
- Every `None` collection becomes a new empty `[]` / `{}` per call. A supplied list or dict is stored as the same object (no copy).
- `meta` is the one keyword the mock lacks; it sets `ZettelMeta.meta`.
- `is_moc`, `__eq__`, `__hash__` come from the real classes; the factory sets none of them.
- Returns `Zettel.from_parts(ZettelMeta(...), ZettelRelationships(...))`.
- `Zettel`, `ZettelMeta`, `ZettelRelationships` are runtime imports; the `*Ref` / `SequenceTreeNode` types may be `TYPE_CHECKING` imports.

Test: `def test_build_zettel_returns_populated_real_zettel() -> None:` sets every keyword, asserts `type(zettel) is Zettel`, and reads each value back through `zettel.info.<name>` / `zettel.rels.<name>`; `info.path == Path(<supplied str>)`; a second build without `path` gives `Path(rel_path)`.

Call-site rules for the migration:

1. A call changes only its function name and the import line, except as below.
2. A post-construction write the real entity rejects moves into factory setup:
   - `tests/plugin/services/test_validation_service.py`: `z1.info.sequence_parent_id = 999` and `= 2` (frozen dataclass). The local `TestValidationService._make_zettel` wrapper gains `sequence_parent_id: int | None = None` and passes it through.
   - `tests/plugin/services/test_tags_service.py`: `z.meta = {...}` (read-only property) becomes the `meta=` keyword.
3. A read of a flat attribute `Zettel` lacks, outside an `assert` line, goes through `info` / `rels`: `tests/plugin/adapters/test_transclusion.py` `z.rel_path` becomes `z.info.rel_path`.
4. No `assert` line is removed or changed. A test that cannot pass without that, or that needs `MagicMock` behavior from its zettel, stays on `_make_zettel_mock` and is reported by test name. Mocks of stores, files, pages and lookups are not zettels and are unaffected.
5. A pyright error from a relationship argument is fixed by correcting the test data's type (annotation with the `*Ref` type, or adding the missing TypedDict key), never by `# type: ignore` or by loosening the factory signature. An added key must not change what any assertion checks.

## Data flow

test call -> `_build_zettel` -> `ZettelMeta` + `ZettelRelationships` -> `Zettel.from_parts` -> service or adapter under test, which reads `zettel.info.*`, `zettel.rels.*` or the 16 template properties.

## Reuse inventory

- `Zettel.from_parts` (`plugin/entities/zettel.py`): the construction seam; use it.
- `_make_zettel_mock` (`tests/plugin/conftest.py`): source of the keyword set and defaults.
- `_make_zettel` in `tests/plugin/services/test_relationship_materializer.py`: a local real-zettel builder with a different, narrower signature. Left as is (out of scope).
- `sample_meta` fixture (`tests/plugin/entities/test_zettel_composition.py`): fixed values, not a factory.

## Alternatives considered

1. **Smallest diff: make `_make_zettel_mock` use `MagicMock(spec=Zettel)`.** Catches unknown flat attributes only; `info`/`rels` stay hand-built, so a new field is still added by hand. Rejected: does not meet the PRD.
2. **Chosen: keyword-compatible factory over `from_parts`.** Call sites change by name; new fields are type-checked.
3. **Factory taking `**overrides` applied with `dataclasses.replace`.** Shorter, but loses per-keyword typing. Rejected.

## Risks & edge cases

- Real `Zettel` shares one `links` list between `links` and `info.links`; the mock kept default lists separate. A test relying on that would fail and is handled by rule 4.
- Mock `path` was `PurePosixPath`; the factory gives `Path`. Identical on the POSIX hosts CI and dev use.
- Mock equality matched any object with the same `id`; real equality requires a `Zettel`. Mixed mock/real lists in one test would compare unequal, so migrate all zettels of a test together.
- Call counts on 2026-12-24 differ from the PRD premise: `test_zettel_store.py` 15 (was 12), `test_unlinked_mention_service.py` 47 (was 43). Migrate what exists and report.
- Likely next changes: a new `ZettelMeta` field (add one factory keyword); removing the mock once `test_zettel_mock.py` is retired (needs its own decision).

## Test strategy outline

- New factory test (above).
- Each migration slice: run its files with `uv run pytest`; `git diff -U0` shows no removed line starting with `assert` after indentation; `rg -n "_make_zettel_mock"` shows only reported tests.
- Final: `make test` and `uv run pyright` exit 0.

## Review log

- non-blocker (d1): `ruff format --check` goes red after the rename (6 files reflow). Run `uv run ruff format` on each slice's files; reflow of a renamed call is allowed; final gate is `make check`.
- non-blocker (d1): the assert check must diff against the recorded pre-task commit, and multi-line assert continuation lines count as assert lines.
- non-blocker (d1): the factory test should use a distinct value per keyword and check that default collections are empty and unshared.
- non-blocker (d1): rule 5 applies only to the new factory test; no call in the 15 files passes a relationship keyword.
- question (d1): expected tests left on the mock in the 15 files is zero (reviewer's scratch run: 634 passed after rules 2 and 3).
- dispatch 1 (claude): cardinal-sin 0, blocker 0, non-blocker 4, question 1
- non-blocker (d2): the factory test should pass named empty collections (and `meta`) and assert identity with `is`.
- non-blocker (d2): mock kept explicit `str` paths as `str`; test `str`, `PurePosixPath` and omitted path with `isinstance(info.path, Path)` plus value.
- non-blocker (d2): the assertion check must also cover `.assert_*(` mock assertion lines.
- question (d2): only `_make_zettel_mock` callers migrate; `_make_page`'s own `MagicMock` zettel in `test_prev_next_page.py` is out of scope.
- dispatch 2 (codex): cardinal-sin 0, blocker 0, non-blocker 3, question 1
