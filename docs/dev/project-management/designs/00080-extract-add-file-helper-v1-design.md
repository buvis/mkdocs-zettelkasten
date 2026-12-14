# Design: Extract the add-file-to-build helper

## Architecture fit

This is a plugin-layer-only change inside `mkdocs_zettelkasten/plugin/`. It touches
`pipeline_context.py` (which currently does both pipeline-state holding and file I/O —
scope violation per the component map) and the four `services/*_service.py` modules
that each build and append an MkDocs `File` for their generated page. The new module
lives in `plugin/utils/`, alongside the other shared, framework-adjacent helpers
(`jinja_utils.py`, `tree_utils.py`), which already follow the "deferred import of
`mkdocs.structure.files.File` to avoid import-time mkdocs coupling" convention this
helper must keep. No feature-resolution order, no `on_files`/`on_page_markdown` timing,
and no `RelationshipMaterializer` invariant are touched — this PRD is pure internal
deduplication of file-registration code, not a data-flow change.

## Module placement

- **New file**: `mkdocs_zettelkasten/plugin/utils/build_output.py` — holds the single
  `File`-construction helper and the moved `export_json`.
- **New file**: `tests/plugin/utils/test_build_output.py` — tests for both.
- **Edited**: `mkdocs_zettelkasten/plugin/pipeline_context.py` — delete `export_json`
  and its `import json`; also delete the `TYPE_CHECKING` imports that only
  `export_json` used — `from mkdocs.config.defaults import MkDocsConfig` and
  `from mkdocs.structure.files import Files` — since they become unused once
  `export_json` is gone (an unused import fails `make check`'s ruff lint, and the
  PRD's own acceptance grep `rg -n "import json|write_text|File"
  mkdocs_zettelkasten/plugin/pipeline_context.py` would otherwise still match the
  `Files` import line). `PipelineContext` dataclass and `url_for` stay unchanged,
  including their own imports (`Path`, `ZettelkastenConfig`, `Zettel`, `LinkMap`,
  `ZettelStore`).
- **Edited**: `mkdocs_zettelkasten/plugin/services/outline_service.py` — `add_to_build`
  body replaced by a call to the helper.
- **Edited**: `mkdocs_zettelkasten/plugin/services/validation_service.py` —
  `add_to_build` body replaced by a call to the helper.
- **Edited**: `mkdocs_zettelkasten/plugin/services/workflow_service.py` —
  `add_to_build` body replaced by a call to the helper.
- **Edited**: `mkdocs_zettelkasten/plugin/services/tags_service.py` —
  `add_tags_file_to_build` body replaced by a call to the helper.
- **Edited**: `mkdocs_zettelkasten/plugin/features/graph_feature.py`,
  `preview_feature.py`, `suggestion_feature.py` — import `export_json` from
  `plugin.utils.build_output` instead of `plugin.pipeline_context`; no other change
  (same call signature, same positional/keyword usage).
- **Edited**: `tests/plugin/test_pipeline_context.py` — drop any test that exercises
  `export_json` via `pipeline_context` (moves to `tests/plugin/utils/test_build_output.py`
  if such a test exists there today); keep `url_for` tests.
- **Edited**: `tests/plugin/services/test_outline_service.py` — `TestAddToBuild` keeps
  asserting through `OutlineService.add_to_build`, which now delegates to the helper —
  no test-visible behavior change, so this file needs no assertion changes, only is
  listed because PRD step tasks touch it to confirm this.
- **Edited**: `docs/dev/project-management/audit-results/deletion-ledger.md` — record the
  net lines removed for the 00080 row.

## Interfaces & contracts

New module `mkdocs_zettelkasten/plugin/utils/build_output.py`:

```python
from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

    from mkdocs.config.defaults import MkDocsConfig
    from mkdocs.structure.files import File, Files

    from mkdocs_zettelkasten.plugin.pipeline_context import PipelineContext


def add_generated_file_to_build(
    files: Files,
    filename: str,
    src_dir: Path | str,
    site_dir: str,
) -> File:
    """Register a generated file with the MkDocs build and return the appended File.

    Builds `File(path=filename, src_dir=str(src_dir), dest_dir=site_dir,
    use_directory_urls=False)` and appends it to `files` — the exact construction
    every one of the five pre-00080 copies used. Callers that logged the
    registration (`validation_service.py`, `tags_service.py`) keep their own
    `logger.info` call using the returned File's `src_path`; this function does
    no logging itself, so behavior at every call site is unchanged byte-for-byte.
    """
    from mkdocs.structure.files import File

    new_file = File(
        path=filename,
        src_dir=str(src_dir),
        dest_dir=site_dir,
        use_directory_urls=False,
    )
    files.append(new_file)
    return new_file


def export_json(
    ctx: PipelineContext,
    filename: str,
    data: Any,
    files: Files,
    config: MkDocsConfig,
) -> None:
    """Write JSON data to ctx.tags_folder and add to MkDocs build.

    Unchanged from today's `pipeline_context.export_json`: writes
    `json.dumps(data)` as UTF-8 to `ctx.tags_folder / filename`, then calls
    `add_generated_file_to_build(files, filename, ctx.tags_folder,
    config["site_dir"])`. Moved verbatim; same signature, same call sites
    (`graph_feature.py`, `preview_feature.py`, `suggestion_feature.py`), only the
    import path changes.
    """
    path = ctx.tags_folder / filename
    path.write_text(json.dumps(data), encoding="utf-8")
    add_generated_file_to_build(files, filename, ctx.tags_folder, config["site_dir"])
```

`PipelineContext` and `MkDocsConfig` are now cross-module `TYPE_CHECKING`-only imports
(unlike today, where `PipelineContext` needs no import because `export_json` lives in
the same file that defines it) — both used only in type positions in `export_json`'s
signature. This introduces no runtime import cycle: `pipeline_context.py` never imports
`build_output.py`, so the dependency is one-directional (`build_output.py` →
`pipeline_context.py`), and being `TYPE_CHECKING`-only it has no effect at runtime
either way.

Call-site edits — same parameters each call already passes today, now routed through
the helper instead of inlining `File(...)`:

- `OutlineService.add_to_build(self, files: Files) -> None`:
  ```python
  add_generated_file_to_build(files, "outline.md", self.output_folder, self._site_dir)
  ```
  (the `if self.output_folder is None or self._site_dir is None: raise RuntimeError(...)`
  guard stays, unchanged, directly above this call.)
- `ValidationService.add_to_build(self, files: Files) -> None`:
  ```python
  new_file = add_generated_file_to_build(
      files, str(self.output_filename), self.output_folder, self._site_dir
  )
  logger.info("Validation report added as %s", new_file.src_path)
  ```
  (its `if self._site_dir is None: raise RuntimeError(...)` guard stays, unchanged.)
- `WorkflowService.add_to_build(self, files: Files) -> None`:
  ```python
  add_generated_file_to_build(files, "workflow.md", self.output_folder, self._site_dir)
  ```
  (its `if self.output_folder is None or self._site_dir is None: raise RuntimeError(...)`
  guard stays, unchanged.)
- `TagsService.add_tags_file_to_build(self, files: Files) -> None`:
  ```python
  new_file = add_generated_file_to_build(
      files, str(self.tags_filename), self.tags_folder, self._site_dir
  )
  logger.info("List of pages per tag added as %s", new_file.src_path)
  ```
  (no pre-existing guard here today; none is added — out of scope.)

Each of these four methods adds one import line,
`from mkdocs_zettelkasten.plugin.utils.build_output import add_generated_file_to_build`,
at module level (not deferred — the helper itself still defers the `mkdocs.structure.files`
import, so importing the helper module at top level adds no import-time mkdocs coupling).

`pipeline_context.py` after this change: delete the `import json` line, delete the
`export_json` function in full, keep `PipelineContext` and `url_for` exactly as today.

## Data flow

No change to when or how data is computed — `on_files` still populates
`PipelineContext`, runs the backlink/suggestion/sequence/mention services, and
`RelationshipMaterializer` still does all zettel mutation. The only data-flow change is
*where* the "build a `File` for a generated output and append it to the MkDocs `Files`
collection" step is implemented: today it is five inlined copies, one per
generate-then-register call; after this change, each of those five call sites calls
`add_generated_file_to_build` (four directly, one — `export_json` — indirectly). The
inputs to that step (`files`, a filename string, a source directory, the site dir) and
its effect (append one `File` with `use_directory_urls=False`) are unchanged.

## Reuse inventory

- `mkdocs_zettelkasten/plugin/pipeline_context.py:55-74` (`export_json`) — the PRD
  names this as one of the five copies to consolidate; it is moved into the new module
  rather than reused as the consolidation target, because it also does disk I/O
  (`path.write_text`) which the other four don't, and PRD scope says `export_json`
  "moves into the same module unchanged in behavior" rather than becoming the shared
  primitive itself.
- `mkdocs_zettelkasten/plugin/services/outline_service.py:56-69`,
  `validation_service.py:107-121`, `workflow_service.py:86-100`,
  `tags_service.py:114-128` — the four `File`-construction copies the PRD names;
  each becomes a one-line call into the new helper.
- `mkdocs_zettelkasten/plugin/utils/jinja_utils.py`, `tree_utils.py` — existing
  precedent for where shared, framework-light helpers live in this package; the new
  `build_output.py` follows the same placement and the same deferred-import convention
  for `mkdocs.structure.files`.
- Greps tried (nothing else found): `rg -n "File\(" mkdocs_zettelkasten/plugin` (only
  the five known construction sites plus their now-updated callers matched);
  `rg -n "use_directory_urls" mkdocs_zettelkasten/plugin` (same five); `rg -n
  "files.append" mkdocs_zettelkasten/plugin` (same five) — no sixth copy or
  near-duplicate exists.

## Alternatives considered

1. **Smallest-diff option — helper takes only the four `File`-building call sites,
   leave `export_json` where it is.** Rejected: the PRD explicitly scopes
   `export_json` into the same module ("`export_json` moves into the same module
   unchanged in behavior... `pipeline_context.py` does no file I/O and no longer
   imports `json` or `File`"), and leaving it behind would violate the stated
   `pipeline_context.py` invariant and leave a sixth, still-separate `File`
   construction (inside `export_json`) that the helper doesn't cover. Smaller diff,
   but it fails a Must-have.
2. **A class-based `BuildOutputRegistrar` with instance state (`site_dir` bound at
   construction).** Rejected: none of the five call sites need instance state beyond
   what's already passed per-call; a class here would be a new object for every
   feature to construct and thread through, for no behavioral gain over two free
   functions. Over-engineering relative to the PRD's own framing ("one helper
   module").
3. **Chosen: two free functions in one new module** (`add_generated_file_to_build`
   for the four `File`-only call sites, `export_json` moved verbatim on top of it).
   This is the PRD's literal shape ("one helper module... four service `add_to_build`
   methods call it, and `export_json` moves into the same module unchanged in behavior")
   and keeps every call site's existing guard clauses and logging in place, so the
   diff at each call site is one `File(...)`-construction block replaced by one
   function call — nothing else moves.

## Risks & edge cases

- **Keyword vs. positional argument drift**: `add_generated_file_to_build`'s
  parameter order (`files, filename, src_dir, site_dir`) must match every call site's
  existing argument order exactly, or a transposed `src_dir`/`site_dir` would still
  type-check (both are path-like/str) but silently register the file at the wrong
  location — the site diff task (byte-identical before/after) is the designed
  safety net for this exact mistake; a transposition would make that diff non-empty
  for every one of the five outputs, not just one.
- **`export_json`'s `config["site_dir"]` vs. the four services' `self._site_dir`**:
  these are two different ways of getting to the same string value (one reads the raw
  `MkDocsConfig` mapping, the others read a value the feature's `configure()` stored).
  The helper takes a plain `site_dir: str` parameter so both call shapes keep working
  unchanged — the helper is agnostic to where its caller got the site dir from.
- **Likely next changes after this PRD**: (1) PRD 00090 (type-clean test suite) will
  likely want `add_generated_file_to_build`'s `src_dir: Path | str` narrowed to just
  `Path` once callers are confirmed to always pass one — this design's `str(src_dir)`
  coercion inside the helper keeps that narrowing non-breaking if it happens later; (2)
  a future PRD might want to assert *which* files got registered (a build manifest) —
  because every registration now funnels through one function, that becomes a single
  interception point instead of five; this design doesn't add such tracking now (out
  of scope) but doesn't preclude it either, since the helper already returns the
  appended `File`.
- **Edge case — empty/placeholder `tags_metadata` or similarly empty generated
  content**: out of scope for this PRD; `add_generated_file_to_build` does not
  inspect `data`/content, only registers whatever file already exists on disk at the
  given `src_dir`/`filename`, identically to today's five copies.
- **The PRD's own acceptance grep for this task has two always-on false-positive
  hits, independent of this change.** The Phase 1 task's acceptance command is `rg -n
  "import json|write_text|File" mkdocs_zettelkasten/plugin/pipeline_context.py` must
  return nothing. `url_for`'s docstring (`"""Site-relative URL (File.url) for a
  zettel's rel_path.`) and its warning log message (`"No File.url for rel_path %s;
  falling back to directory-URL guess"`) both contain the substring `File` and are
  untouched by this design (`url_for` stays exactly as today) — confirmed by running
  the grep against the current file: it already matches those two lines today, so it
  will still return non-empty output after `export_json` and its imports are deleted,
  for a reason unrelated to file I/O. The task's acceptance check as literally written
  cannot pass; whoever plans the task from this PRD should narrow the check (e.g. `rg
  -n "^import json|write_text\(|File\(" mkdocs_zettelkasten/plugin/pipeline_context.py`,
  which does not match either `File.url` occurrence) or verify by eyeballing that the
  only remaining hits are the two `url_for` lines, not by requiring zero matches.

## Test strategy outline

- `tests/plugin/utils/test_build_output.py`:
  - `test_generated_file_is_registered_from_build_folder` — call
    `add_generated_file_to_build` with a fake `Files` collection (or the real MkDocs
    `Files([])`), a filename, a `tmp_path` as `src_dir`, and a site-dir string; assert
    the returned `File` (and the one appended to `files`) has `src_path == filename`,
    the right `src_dir`/`dest_dir`, and `File.url` reflects `use_directory_urls=False`
    (no trailing-slash directory URL).
  - `test_export_json_writes_utf8_json_and_registers_it` — call `export_json` with a
    `PipelineContext`-like fixture (or the real dataclass with minimal fields) pointing
    `tags_folder` at `tmp_path`, a `data` dict, a `Files` collection, and a minimal
    `MkDocsConfig`-like mapping with `site_dir`; assert the written file's bytes equal
    `json.dumps(data).encode("utf-8")` and that the file was appended to `files`
    (reusing the same assertion style as the first test for the append).
- Existing suites that already cover the four service methods and the three
  `export_json` callers (`tests/plugin/services/test_outline_service.py`'s
  `TestAddToBuild`, equivalent classes in the validation/workflow/tags service tests,
  and the graph/preview/suggestion feature tests) need no new assertions — they
  exercise observable behavior (a `File` lands in `files` with the right path), which
  is unchanged; they double as regression coverage that the delegation didn't change
  behavior.
- The PRD's own acceptance gate is the real end-to-end proof: `uv run mkdocs build
  --strict --site-dir site/before` (pre-change baseline) and
  `uv run mkdocs build --strict --site-dir site/after` (post-change), diffed with the
  documented exclusions — this is a byte-identical-output check across all five
  generated-file paths at once, stronger than any unit assertion this design could add.

## Review log

- question (dispatch 1): confirmed cycle-free — `build_output.py` → `pipeline_context.py` is one-directional and `TYPE_CHECKING`-only; noted in Architecture fit / Interfaces & contracts above.
dispatch 1 (claude): cardinal-sin 0, blocker 2, non-blocker 0, question 1
dispatch 2: codex unavailable, Claude fallback
dispatch 2 (claude-fallback): cardinal-sin 0, blocker 1, non-blocker 0, question 0
dispatch 3: codex unavailable, Claude fallback
dispatch 3 (claude-fallback): cardinal-sin 0, blocker 1, non-blocker 0, question 0
