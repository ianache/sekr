# SEKR Experiment Report v0.2 — SEKR history

## Inputs

- Repository: SEKR, history up to `6e5b03d32fbf7aab1bdf5f8d1f9cba1bbc51b9ef` (2026-09-11).
- Cases: 34 non-merge commits whose parent snapshot contains at least two of the files they modified.
- Snapshot size: 7 to 57 artifacts per case (all tracked text files at the parent commit).
- Budgets: K = 5, 8, 12. Full per-case output: `sekr-history-k5.json`, `sekr-history-k8.json`, `sekr-history-k12.json`.

## Results (mean over 34 cases)

| Method | Recall@5 | Recall@8 | Recall@12 | Hit@8 | Precision@8 |
| --- | --- | --- | --- | --- | --- |
| Compiler (as shipped) | 0.155 | 0.242 | 0.424 | 0.500 | 0.086 |
| Compiler, no type prior | 0.136 | 0.232 | 0.360 | 0.500 | 0.082 |
| Compiler, no priors | 0.136 | 0.232 | 0.360 | 0.500 | 0.082 |
| Compiler, no graph proximity | **0.469** | **0.571** | **0.685** | **0.853** | **0.196** |
| Text baseline (token overlap) | 0.373 | 0.520 | 0.624 | 0.853 | 0.174 |

Per-case recall at K = 8, compiler vs text baseline: baseline better in 20
cases, compiler better in 2, tie in 12.

## Findings

1. **The shipped compiler loses to the text baseline on real history.** At
   K = 8 its recall is 0.24 against 0.52.
2. **The cause is the relation-proximity term.** `search_candidates` marks
   relation hops only for artifacts that did not match the task text, and
   `ContextCompiler.score` turns that mark into a 0.20 bonus, so direct matches
   get none. In a real import graph, hub modules are neighbours of almost everything, so they outrank the direct
   matches: `ingest.py`, `compiler.py`, `db.py`, `errors.py` and `cli.py` each
   appear in 17 to 23 of the 34 compiler selections at K = 8. With that weight at 0, the compiler beats the baseline
   (0.57 vs 0.52 recall at K = 8, 0.47 vs 0.37 at K = 5).
3. **The v0.1 priors do not explain the gap.** Removing the type prior and the
   verb rules lowers recall by 0.01 to 0.06; they help slightly but stay far
   below the baseline either way.
4. **The task-profile ID leak in v0.1 did not drive the v0.1 result.** Emptying
   `expected_artifacts` in the fixture leaves v0.1 metrics unchanged; the
   precision gain there came from the type prior and verb rules, and the
   critical-recall gain from graph proximity on a hand-picked graph.

## Decision

**PIVOT** (DRP §18: "the graph adds value but the compiler does not beat simple
strategies; revisit ontology/ranking/providers"). The compiler's own scoring
without graph proximity is slightly better than the baseline, but the graph
term as designed is harmful on a real graph. Next steps: give proximity only
as a tie-breaker among text matches or weight it by hub degree, re-run this
benchmark, then run it on a second repository (Tenant) before any GO.
