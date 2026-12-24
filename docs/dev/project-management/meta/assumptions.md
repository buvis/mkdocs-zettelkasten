# Assumptions ledger (PRD 00092)

## 1: Add _build_zettel real-Zettel factory and its test
- Ivan: tests import the factory with `from tests.plugin.conftest import _build_zettel`.
- Ivan: the `*Ref` and `SequenceTreeNode` types are importable from `entities/zettel.py`.
- Ivan: named empty collections passed to a build count as the identity check for empty inputs.

## 2: Migrate adapter and preview exporter tests
- Ivan: the three test modules have no importers (not checked repo-wide).

## 3: Migrate the seven small service test files
- Ivan: the changed premise count in `test_zettel_store.py` (15, not 12) does not stop the task.

## 4: Migrate the five large service test files
- Ivan: "same rule on a changed count" means migrate all callers (`test_unlinked_mention_service.py` had 47, not 43).
