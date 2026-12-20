# SEKR experiment pack v0.3 — graph proximity fix

Same method as [v0.2](../v0.2/README.md): real commits as tasks, the files each
commit modified as the oracle, snapshots extracted at the parent commit.

v0.2 showed that the relation-proximity term made the compiler lose to the text
baseline: it rewarded every graph neighbour that did *not* match the task, so
import hubs crowded out direct matches. v0.3 changes the term to **seed
expansion**: the three candidates with the most task terms are seeds, and only
`test` artifacts directly related to a seed receive the relation-proximity
component (`ContextCompiler._seed_test_expansion`, `GRAPH_SEED_COUNT = 3`).

To avoid tuning on the evaluation data, the history was split at commit
`421b3bc`:

- **Tune** (`421b3bc`, 15 cases): six proximity variants were compared there
  (no proximity, coherence among matches, hub-degree penalty, tie-break weight,
  seed expansion to any neighbour, seed expansion to tests). Seed expansion to
  tests had the best recall at every budget and was chosen.
- **Hold-out** (`421b3bc..6e5b03d`, 19 cases): run once with the chosen
  variant, without further changes.

Reproduce:

```powershell
sekr benchmark git --range 421b3bcb5f96897e204a0395d19a2430a493f16d..6e5b03d32fbf7aab1bdf5f8d1f9cba1bbc51b9ef `
  --budget 8 --output experiment-pack/v0.3/reports/sekr-history-holdout-k8.json
```

The v0.1 fixture metrics do not change (compiler precision 1.0, critical recall 1.0).
See [reports/EXPERIMENT_REPORT.md](reports/EXPERIMENT_REPORT.md).
