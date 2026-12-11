# Evolution roadmap - 2026-12-11

The [live roadmap](roadmap.md) owns the execution order. This record explains the
changes from the [assessment](evolution-assessment-2026-12-11.md).

| Phase | Session work added or changed | Dependency | Downstream effect |
|---|---|---|---|
| P0 | 00015 excludes development records from demo output and search | None | Public Pages scope reflects the documentation |
| P1 | 00036 uses MkDocs destinations for links and exports | 00035 | Valid minimal builds and consistent links to flat destinations in BIM |
| Enablement | 00040 repairs the quick start and release guide alongside the README feature table | None | An install from the docs gets a valid example |
| Attended release | Verify the candidate pair, release, then pin deployment | 00015, 00030, 00035, 00036, 00040 and corrected sync image | Delivers tested packages and a verified deployment |
| P2 | 00055 validates frontmatter at parser and tag boundaries | 00035, 00050 | A mixed vault can keep building when optional metadata is malformed |

Backlog dependencies point to lower numbers. The attended phases remain outside
the queue. The release waits for 00036 because the flat route introduced by
00035 must work across relationship views as well as ordinary links. 00055 is
sequenced with parser work because the observed BIM blockers already have 00035.

## Inventoried work

- Unify target selection after 00020 and 00036. It needs a documented ambiguity
  and compatibility policy across rendered wiki links and relationship edges.
- Isolate concurrent build artifacts after 00080 if shared source builds are a
  supported use case. Check MkDocs in-memory generated files before changing storage.
- Profile mention detection on a representative vault before optimizing. The
  verified spike results under the deployment cap do not establish this as the next bottleneck.
- Repair release-note tag selection in automation after the attended release.
  00094 has a manual check and repair.
- Update deprecated browser fixture methods before moving to pytest 10. The
  pinned suite currently passes.
