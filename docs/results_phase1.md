# Phase 1 results: held-out providers and documentation perturbations (2026-12-18)

All labels here were drafted from hand contracts and **verified by the user on 2026-12-18 with no changes (D-023)**; second-annotator subset pending. Read with the null-contract control (D-016) in mind.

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

## 3. LLM compiler v1 and the fresh perturbation set (tracker 14, 18; D-019, D-020)
v1 adds wall-clock times (incl. previous working day), whole-day intervals for date-only publication, and purpose-scoped embargoes. It was frozen before perturb2 was written. v1 numbers on the pilot and perturbation set 1 are development numbers (v1 was designed from their errors).

**perturb2 (test; 110 items, 5 new templates, 24 flip pairs, 32 paraphrase pairs):**

| System | Acc | False-safe | Flip pairs right | Paraphrase invariance |
|---|---|---|---|---|
| Null contract / frozen rules | 0.11 | 0.00 | 0.00 | 1.00 |
| Direct LLM QA with the document | 0.51 | 0.055 | 0.33 | 0.69 |
| LLM compiler v0 (r0 / r1) | 0.83 / 0.79 | 0.00 | 0.71 / 0.71 | 1.00 / 0.88 |
| LLM compiler v1 (r0 / r1) | 1.00 / 0.96 | 0.00 | 1.00 / 0.83 | 1.00 / 0.88 |

Exact McNemar vs direct QA: v0 37/2 and 34/3; v1 54/0 and 50/0 (all p < 0.001).

**Caveat (right for the wrong reason):** on the weekly-batch template v1 writes the Friday 18:00–20:00 window on the *registration* day, not the next Friday (the v1 format has no "next Friday"). The template's cutoffs (mid-day, following Saturday) cannot tell these apart, so v1's 1.00 there is not evidence; a cutoff on the registration evening would have made it a false-safe error. v0 instead gave a wide interval or "unknown", which is safe. Excluding that template, v1 is still 1.00 / 0.98.

**v1 on real documentation (development / held-out):**

| Split | v0 | v1 |
|---|---|---|
| Pilot, practical acc / false-safe | 0.84–0.90 / 0.00 | 0.87 / 0.028 |
| Pilot, strict acc / false-safe | 0.79–0.90 / 0.00 | 0.84 / 0.055 |
| Held-out, practical acc / false-safe | 0.79–0.88 / 0.00–0.05 | 0.83 / 0.05–0.07 |
| Held-out, strict acc / false-safe | 0.60–0.84 / 0.02–0.17 | 0.60 / 0.16 |

v1's new error on real documents is **over-certification**: it turns a scheduled time ("8:30 AM" on a release calendar, "released at 4 pm") into a guaranteed exact instant, and once put an embargo on the public website route. The perturbation documents state guarantees explicitly ("never earlier", "exactly"), which suits v1; real calendars state schedules, which the task treats as no guarantee. FRED remains at 0.46 in v1 (the real-time-period text is not a date-only publication statement). We do not patch v1 on these data; any v2 needs its own fresh test documents.

**Summary.** On documentation it must read, compiling then resolving clearly beats asking the model directly (perturb2: 0.79–1.00 vs 0.51, McNemar p < 0.001), and both compiler versions make no false-safe calls there. On real release calendars the remaining hard problem is telling a schedule from a guarantee: v1 is better at reading times and worse at that distinction.
