# SEKR experiment pack v0.2 — history-based evaluation

v0.1 evaluated the compiler on a curated 9-artifact fixture with a hand-written
oracle. v0.2 removes the human choice of the expected answer:

- **Knowledge snapshot:** `sekr dataset from-git --rev REV` extracts every tracked
  text file of a real repository at a pinned commit (Python modules → `symbol`,
  tests → `test`, Markdown → `document`, other text → `component`), with
  import-based relations (`uses`, `verified_by`) and `path@sha` evidence. It has
  no task profiles, so no expected IDs can leak into retrieval.
- **Tasks:** real commits. The task is the commit subject without its
  conventional-commit prefix (`fix(cli): ...` → `...`).
- **Oracle:** the files the commit modified or deleted, looked up in the
  snapshot of the commit's parent. Added files are excluded because they cannot
  be retrieved. Commits with fewer than two oracle files are skipped.
- **Methods (same budget K):** the compiler as shipped, three ablations
  (`no_type_prior`, `no_priors` = no type prior and no verb rules, `no_graph` =
  relation-proximity weight set to 0), and the v0.1 normalized-token-overlap
  text baseline.

Reproduce the committed reports (needs full history):

```powershell
sekr benchmark git --range 6e5b03d32fbf7aab1bdf5f8d1f9cba1bbc51b9ef --budget 8 `
  --output experiment-pack/v0.2/reports/sekr-history-k8.json
```

The run is deterministic: the same repository, range and budget produce the
same JSON. See [reports/EXPERIMENT_REPORT.md](reports/EXPERIMENT_REPORT.md).

## Limits of this oracle

Files a commit changed are a proxy for "context the developer needed": a
developer also reads files they do not change, so precision is a lower bound.
Commit subjects are short and sometimes vague ("address final MCP review").
The first run uses one repository (SEKR itself, Python). The same commands
apply unchanged to any Git repository, such as the Tenant service, for a
second run.
