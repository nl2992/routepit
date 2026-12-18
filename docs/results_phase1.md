# Phase 1 results: held-out providers and documentation perturbations (2026-12-18)

All labels here are **DRAFT** (agent-drafted from hand contracts; human check pending). Read with the null-contract control (D-016) in mind.

## 1. Held-out providers (tracker 11–12; D-015)
86 items, 14 base cases: Treasury TIC, Census, Eurostat (synthetic dates), Alpha Vantage (synthetic prints). Frozen rule lexicon v0 and frozen LLM compiler v0; route descriptions written before any call. Files: `experiments/heldout/`.

| System | Acc (practical) | False-safe | RouteSwapAcc | Acc (strict) | False-safe |
|---|---|---|---|---|---|
| Scalar | 0.60 | 0.37 | 0.00 | 0.16 | 0.71 |
| Route-agnostic | 0.56 | 0.21 | 0.00 | 0.42 | 0.43 |
| Always UNRESOLVED (control) | 0.23 | 0.00 | 0.00 | 0.77 | 0.00 |
| Null contract (control) | 0.88 | 0.02 | 0.50 | 0.81 | 0.00 |
| Frozen rules v0 | 0.88 | 0.02 | 0.50 | 0.81 | 0.00 |
| LLM compiler v0 (3 runs) | 0.79–0.88 | 0.00–0.05 | 0.33 | 0.60–0.84 | 0.02–0.17 |
| Direct LLM QA with docs | 0.60 | 0.21 | 0.25 | 0.77 | 0.02 |

On the documentation-dependent subset (items the null contract gets wrong; practical n = 10: 6 Eurostat, 4 Alpha Vantage; strict n = 16):

| System | practical | strict |
|---|---|---|
| Route-agnostic | 0.60 | 0.62 |
| Frozen rules v0 | **0.00** | **0.00** |
| LLM compiler v0 (3 runs) | 0.20 / 0.60 / 0.60 | 0.75 / 0.38 / 0.75 |
| Direct QA with docs | 0.30 | 0.38 |

Reading: overall accuracy cannot show transfer here, because the null contract already reaches 0.88. On the few items that need the documents, the frozen rules extract nothing from unseen providers (the frozen rules are exactly the null contract on this split), while the LLM compiler gets some of them, with large run-to-run variance. n is small; indicative only. The TIC 2014/2026 release-time pair is solved by the release time in the record, so it does not test reading the policy change.

## 2. Documentation perturbations (tracker 16; D-017)
120 items, 16 short documents for 4 fictional providers, 5 templates; one regime (`doc`: only what the text states). 24 perturbation pairs where one changed fact flips the gold answer; 30 paraphrase pairs where it must not. Files: `experiments/perturb/`.

| System | Acc | False-safe | Flip pairs right (n = 24) | Changes answer when gold flips | Same answer on paraphrase (n = 30) |
|---|---|---|---|---|---|
| Null contract (control) | 0.25 | 0.00 | 0.00 | 0.00 | 1.00 |
| Frozen rules v0 | 0.25 | 0.00 | 0.00 | 0.00 | 1.00 |
| LLM compiler v0 (r0 / r1) | 0.68 / 0.68 | 0.017 | 0.50 / 0.58 | 0.50 / 0.58 | 0.53 / 0.67 |
| Direct LLM QA with the document | 0.57 | 0.058 | 0.50 | 0.71 | 0.77 |

Exact McNemar, LLM compiler vs direct QA (per-item correctness): 32 / 18 (p = 0.065) and 33 / 19 (p = 0.070). Directional, not significant at n = 120.

Reading:
- **Both LLM systems read documentation**; the non-reading systems get no flip pair right. This is the first test in the project where the anchor and assumptions cannot supply the answer.
- The LLM compiler is more accurate overall (0.68 vs 0.57) and makes fewer false-safe calls (2 vs 7 of 120), but it is **not** better on flip pairs and it is **less stable under paraphrase** (anchor confusion, error mode 1).
- Direct QA does better on the bulk-API template (0.72 vs 0.22), the one the v0 spec cannot express (error mode 3).

Per template accuracy (LLM compiler r0 / r1): release time 0.89 / 0.89; guaranteed vs typical lag 0.88 / 0.75; lock-up window and embargo scope 0.60 / 0.70; bulk-API refresh cadence 0.22 / 0.22; stated time vs date only 0.83 / 0.83.

LLM compiler error modes (from its specs):
1. **Anchor confusion under paraphrase**: "half past eight in the morning (ET)" becomes offset 0–5 min from the anchor instead of 510–515 from midnight, so the paraphrase pair breaks.
2. **Embargo scope over-generalised**: "may not publish or communicate externally" becomes a no-external-use rule over *all* purposes, blocking internal review and trading that the text allows.
3. **Clock-time windows are not expressible**: "refreshed nightly between 02:00 and 04:00 ET" has no fixed offset from the acceptance time, so the spec format itself cannot hold it (it falls back to unknown). This is a limit of the v0 spec, not only of the model.
4. **Date-only publication read as "no usable timing"** instead of a whole-day interval (the same failure as FRED on the pilot).
