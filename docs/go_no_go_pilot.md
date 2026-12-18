# E0 pilot GO/NO-GO (2026-12-18)

**Recommendation: GO**, with the scope and caveats below. The decision is the user's (AGENTS.md: E0 GO/NO-GO is a hard stop). Criteria are those of D-005 (pilot_protocol.md); labels verified by the user (D-013). Labels are unchanged from the drafts, so all numbers in `docs/results_pilot_draft.md` stand.

## Criteria

| Criterion (D-005) | Threshold | Result | Met |
|---|---|---|---|
| Route/recipient/purpose swaps that change the gold answer | ≥ 15% (kill < 5%) | practical 35/55 = **64%**; strict 10/55 = **18%** | yes (both regimes) |
| RoutePIT ≥ route-agnostic overall | direction | LLM compiler 0.84–0.90 vs 0.67 (practical); 0.79–0.90 vs 0.28 (strict) | yes |
| RoutePIT has fewer false-safe decisions | direction | 0.00 vs 0.30 (practical); 0.00 vs 0.64 (strict) | yes |

"RoutePIT" here is the compiled system (LLM compiler + resolver), not the hand-built reference contracts. Cluster-bootstrap 95% CI for its practical accuracy (repeat 0): 0.83–0.94; route-agnostic 0.63–0.72 (non-overlapping, though D-005 does not require it). Exact McNemar vs route-agnostic, practical: 55/14, 45/14 and 55/14 across the three repeats (p < 1e-4 each). The four view-mode swaps never change the answer and are reported separately.

## What the pilot supports
1. **Route matters.** Changing only the route, recipient or purpose changes the correct answer in 64% of pairs (practical). Route-blind systems answer every such pair the same way.
2. ~~Compile-then-resolve beats direct LLM answers~~ **(reworded after D-016).** A contract that reads no documentation at all (anchor clock + the route-keyed assumptions) scores 0.90 practical, as high as the LLM compiler. What the pilot does support: a deterministic resolver applying stated bounds beats an LLM applying the same bounds in context (direct QA 0.51, false-safe 0.27; it reads an upper bound as proof the record is out). Whether a system *reads documentation* is tested by the documentation-perturbation set (D-017), not by the pilot. GO still stands: claim 1 and the D-005 criteria are unaffected.

## What it does not support yet
- **An LLM compiler beating fixed rules.** The rules score 0.97, but they were written from these same documents (D-009). This is tested only on the held-out documentation (D-010).
- **Agreement statistics.** No second annotator yet (D-013).
- **Generality beyond four providers.** Pilot is SEC, BLS, BEA, FRED/ALFRED only.

## Known weaknesses to fix in the full benchmark (not by tuning the frozen pilot prompts)
- The LLM compiler reads the FRED real-time period as giving no usable timing (FRED 0.46). For the full benchmark a revised prompt (v1) may be written, but it must be frozen before the documentation-disjoint split is opened and reported as a separate version.
- Repeat variance is real (route-swap accuracy 0.76–0.93): report the mean and range over 3 runs.
- 30 base cases are thin; the full benchmark target is 200–300 tasks (D-005).

## Next steps (Phase 1)
1. Build the documentation-disjoint split from `data/heldout_documents/` (Census, Treasury, Eurostat, Alpha Vantage): define routes, draft labels, human check. Run the frozen rules and the LLM compiler on it. This decides the paper's framing (D-009).
2. Grow the in-domain benchmark to 200–300 tasks with a second annotator on ≥ 20%.
3. Paper: fill the related-work and benchmark-size placeholders; run /citation-audit on the two unchecked references.
