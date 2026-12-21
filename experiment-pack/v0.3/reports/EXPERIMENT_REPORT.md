# SEKR Experiment Report v0.3 — graph proximity fix

## Inputs

- Repository: SEKR, history up to `6e5b03d32fbf7aab1bdf5f8d1f9cba1bbc51b9ef`.
- Split at `421b3bcb5f96897e204a0395d19a2430a493f16d`: tune 15 cases, hold-out 19 cases, all 34.
- Budgets K = 5, 8, 12. Per-case JSON: `sekr-history-{all,tune,holdout}-k{5,8,12}.json`.

## Hold-out results (19 cases, never used for tuning)

| Method | Recall@5 | Recall@8 | Recall@12 | Precision@8 | Hit@8 |
| --- | --- | --- | --- | --- | --- |
| Compiler v0.3 (seed expansion) | **0.528** | **0.595** | **0.694** | **0.211** | 0.737 |
| Compiler, no graph proximity | 0.507 | 0.582 | 0.673 | 0.204 | 0.737 |
| Compiler, no priors | 0.449 | 0.532 | 0.558 | 0.184 | 0.789 |
| Text baseline | 0.419 | 0.485 | 0.555 | 0.164 | 0.789 |

Per case at K = 8: compiler better in 6, baseline better in 1, tie in 12.

## All 34 cases

| Method | Recall@5 | Recall@8 | Recall@12 |
| --- | --- | --- | --- |
| Compiler v0.2 (as shipped before this change) | 0.155 | 0.242 | 0.424 |
| Compiler v0.3 | 0.495 | 0.593 | 0.711 |
| Text baseline | 0.373 | 0.520 | 0.624 |

Per case at K = 8: compiler better in 9, baseline better in 3, tie in 22.

## Findings

1. **The fix reverses the v0.2 result.** Recall@8 goes from 0.24 to 0.59 and
   now beats the baseline (0.52); on the hold-out half the margin is
   0.11 (0.60 vs 0.49).
2. **Most of the gain comes from the compiler's text scoring, not from the
   graph.** Seed expansion adds 0.01 to 0.03 recall over no proximity. The
   type prior and verb rules add 0.06 to 0.14 on the hold-out half.
3. **Hit@8 on the hold-out half is lower than the baseline's** (0.74 vs 0.79):
   in one more case the compiler returns none of the touched files.
4. **Limits:** one repository (SEKR, Python); the oracle is a proxy (files
   changed, not files read); tasks are short commit subjects.

## Decision

**GO, conditional, for the Context Compiler's retrieval** (DRP §18: "the
compiler provides measurable precision"): it beats the text baseline on
held-out real commits. This is not yet a GO for the PoC as a whole. Two DRP
conditions are still open:

- Repeat this benchmark on a second repository (the Tenant service), with no
  further tuning.
- Show actionable Knowledge Delta / Knowledge-as-Tests signals (H3, H4), which
  this benchmark does not measure.

If the Tenant run does not beat the baseline, the decision returns to PIVOT.
