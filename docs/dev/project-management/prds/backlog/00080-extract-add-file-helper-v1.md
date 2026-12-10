# 00080 — Extract the add-file-to-build helper

**Phase:** P3 (simplify) · **Depends on:** none · **Size:** S

## Problem (finding #9)

The "materialize a generated markdown/JSON file and register it with mkdocs" logic is
copied five times, each near-identical and free to drift:

- `mkdocs_zettelkasten/plugin/pipeline_context.py:34-53` — `export_json` (an I/O helper
  that does not belong in the context module at all),
- `mkdocs_zettelkasten/plugin/services/outline_service.py:56-69`,
- `mkdocs_zettelkasten/plugin/services/validation_service.py:107-121`,
- `mkdocs_zettelkasten/plugin/services/workflow_service.py:86-100`,
- `mkdocs_zettelkasten/plugin/services/tags_service.py:113-126`.

Five copies means a fix to one (path handling, encoding, `File` construction) silently
skips the other four.

## Scope (one session)

1. Write one shared helper (e.g. `utils/build_output.py`) that takes content + a target
   name and returns/registers the mkdocs `File`, encapsulating the `.build/` path handling
   and encoding used today.
2. Replace all five call sites with the helper.
3. Move `export_json` out of `pipeline_context.py` into the same util (or alongside it);
   `pipeline_context` should hold pipeline *state*, not do file I/O.

## Out of scope

- Changing the output location (`.build/` stays) or the set of generated files.
- Any behavior change — output bytes must be identical.

## Acceptance criteria

- One helper; five call sites reduced to calls. `pipeline_context.py` no longer performs
  file I/O.
- Generated `.build/` artifacts are byte-identical before/after (diff them).
- Full suite green. Deletion ledger updated with net LOC removed.

## Downstream impact

None. Internal refactor; generated site output unchanged.
