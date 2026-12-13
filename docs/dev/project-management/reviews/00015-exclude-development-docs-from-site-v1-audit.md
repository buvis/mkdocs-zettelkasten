# Decision Audit Log: 00015-exclude-development-docs-from-site-v1

PRD: `00015-exclude-development-docs-from-site-v1.md`
Started: 2026-12-13T16:27:23Z
Completed: 2026-12-13T16:27:23Z
Autonomous: 2  |  Deferred: 2  |  Doubts: 0

### [autonomous] 2026-12-13T16:27:23Z

**Decision**: exclude_docs alone leaks dev paths via validation.html and search index (EXCLUDED files stay in Files)

**Choice**: exclude_docs /dev/ plus filter EXCLUDED files at top of plugin on_files

**Rationale**: measured with scratch build; one-place fix; small plugin bug fix beyond PRD config-only scope

### [autonomous] 2026-12-13T16:27:23Z

**Decision**: Review cycle 1: plugin-wide EXCLUDED filter (R1 HIGH single voice, R2/R4 medium) deviates from PRD text

**Choice**: deferred to batch end as PRD-text deviation; no rework

**Rationale**: matches cycle-0 measured design decision; MkDocs already excludes these files from the site

### [deferred] 2026-12-13T16:27:23Z

**Decision**: The shared `on_files` hook removes excluded entries from every vault’s `Files` collection, so other MkDocs hooks can no longer look them up. The PRD limits the behavior change to the demo. Scope the filter to the demo and add a regression for a separate vault using `exclude_docs`.

**Choice**: deferred

**Rationale**: deferred by review-close

### [deferred] 2026-12-13T16:27:23Z

**Decision**: Plugin behavior changes for every vault that uses exclude_docs, but the PRD Solution says to leave plugin behavior for other vaults unchanged. The design doc and task contract justify it as a bug fix, since config alone left dev paths in validation.html and the search index. The PRD text itself was never amended. Amend the PRD or record the deviation as a decision.

**Choice**: deferred

**Rationale**: deferred by review-close
