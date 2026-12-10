---
default_model: opus
model_tier_rationale: Equivalence obligation; the generated files and their mkdocs File records must stay byte-identical across five call sites.
---

# Extract the add-file-to-build helper

## Problem

The "materialize a generated markdown/JSON file and register it with mkdocs" logic is
copied five times, each near-identical and free to drift (finding #9):

- `mkdocs_zettelkasten/plugin/pipeline_context.py:34-53`: `export_json` (an I/O helper
  that does not belong in the context module at all),
- `mkdocs_zettelkasten/plugin/services/outline_service.py:56-69`,
- `mkdocs_zettelkasten/plugin/services/validation_service.py:107-121`,
- `mkdocs_zettelkasten/plugin/services/workflow_service.py:86-100`,
- `mkdocs_zettelkasten/plugin/services/tags_service.py:113-126`.

Five copies means a fix to one (path handling, encoding, `File` construction) silently
skips the other four.

## Solution

Write one helper module, `mkdocs_zettelkasten/plugin/utils/build_output.py`, that builds and appends the mkdocs `File` for a generated file in the `.build/` folder, with the arguments the five copies pass today (`path` set to the file name, `src_dir` set to the output folder, `dest_dir` set to the site dir, `use_directory_urls=False`). The four service `add_to_build` methods (`add_tags_file_to_build` in `TagsService`) call it, and `export_json` moves into the same module unchanged in behavior. `pipeline_context.py` then holds pipeline state only. Out of scope: changing the output location (`.build/` stays), the set of generated files, or any output byte.

## Requirements

### Must have
- One module, `mkdocs_zettelkasten/plugin/utils/build_output.py`, holds the only `File(...)` construction in the plugin and the moved `export_json`.
- The four service methods keep their names and their "configure() must be called first" guards; only the `File` construction moves.
- `mkdocs_zettelkasten/plugin/pipeline_context.py` does no file I/O and no longer imports `json` or `File`.
- `export_json` writes `json.dumps(data)` as UTF-8, as today; the three features that call it import it from the new module.
- The deletion ledger records the net lines removed.

### Nice to have
- None.

## Implementation

### Module: Build output helper
- **Location**: `mkdocs_zettelkasten/plugin/utils/build_output.py`, `tests/plugin/utils/test_build_output.py`
- **Responsibility**: Register a generated file with the mkdocs build, and write plus register a JSON payload.
- **Exports**: `export_json()` (moved), one `File`-registering function (name set by the design step)
- New symbols: `test_generated_file_is_registered_from_build_folder`, `test_export_json_writes_utf8_json_and_registers_it`

### Module: Call sites
- **Location**: `mkdocs_zettelkasten/plugin/pipeline_context.py`, `mkdocs_zettelkasten/plugin/services/outline_service.py`, `mkdocs_zettelkasten/plugin/services/validation_service.py`, `mkdocs_zettelkasten/plugin/services/workflow_service.py`, `mkdocs_zettelkasten/plugin/services/tags_service.py`, `mkdocs_zettelkasten/plugin/features/graph_feature.py`, `mkdocs_zettelkasten/plugin/features/preview_feature.py`, `mkdocs_zettelkasten/plugin/features/suggestion_feature.py`, `tests/plugin/test_pipeline_context.py`, `tests/plugin/services/test_outline_service.py`, `docs/dev/project-management/audit-results/deletion-ledger.md`
- **Responsibility**: Call the helper instead of building `File` objects.
- **Exports**: unchanged

### Dependencies
- Build output helper: No dependencies (foundation)
- Call sites: Depends on [Build output helper]

## Tasks

### Phase 0: Foundation
- [ ] Record the baseline build on unmodified code (no deps) - Acceptance: `uv run mkdocs build --strict --site-dir site/before` exits 0 before any production file changes.
- [ ] Add the helper module and its tests (no deps) - Acceptance: `uv run pytest tests/plugin/utils/test_build_output.py` passes. One test asserts the appended `File` has the source path, destination dir and `use_directory_urls=False` that the five copies use today; the other asserts that `export_json` writes the bytes of `json.dumps(data)` in UTF-8 and appends the file.

### Phase 1: Core
- [ ] Replace the five copies with the helper and move `export_json` (depends on: Phase 0) - Acceptance: `rg -n "File\(" mkdocs_zettelkasten/plugin` returns one line, in `mkdocs_zettelkasten/plugin/utils/build_output.py` (five today). `rg -n "import json|write_text|File" mkdocs_zettelkasten/plugin/pipeline_context.py` returns nothing. `uv run pytest tests/plugin/services tests/plugin/test_pipeline_context.py tests/plugin/utils` passes.
- [ ] Prove the output is unchanged and record the deletion (depends on: Phase 1 replace) - Acceptance: `uv run mkdocs build --strict --site-dir site/after` exits 0, and `diff -r -I 'Build Date UTC' -x dev -x search -x sitemap.xml -x sitemap.xml.gz -x validation.html site/before site/after` exits 0 (the excluded paths render this repo's own `docs/dev/` tree). The 00080 row of `docs/dev/project-management/audit-results/deletion-ledger.md` has an Actual value equal to the net lines removed.

## Success Criteria

- One `File(...)` construction in the plugin; `pipeline_context.py` does no file I/O.
- `make test` and `make test-e2e` pass; the e2e suite builds the graph, preview, suggestions and workflow sites that use `export_json` and the workflow page.
- The site diff exits 0.
