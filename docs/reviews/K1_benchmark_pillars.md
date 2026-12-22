# K1: Five-pillar audit (HKUSTDial benchmark-paper-template), 2026-12-21

Paper: `paper/main.tex` at 5b699f9. RoutePIT is a method paper with a benchmark contribution (contribution 3), so the
template applies to the benchmark half; the compiler plays the companion-method role.

## Step 1: completeness table

| Pillar | Covered? | Current content | Improvement |
|---|---|---|---|
| Research gap | Y | Scalar gate `ts_available <= T` (OpenPM) vs route-, recipient- and purpose-conditioned availability; Figure 1 running example (Apple 10-K, five routes); positioned against nl2spec, ContractNLI, ConditionalQA, SituatedQA, TimeQA, LAF | **Major:** no benchmark comparison table. Reviewers expect a compact table of prior benchmarks against the dimensions RoutePIT adds (route-conditioned, purpose-scoped policy, three-valued answer, minimal pairs, real documentation, executable output). Add a small table in Related Work and cut the prose it replaces. |
| Construction pipeline | Partial | Sources with hashed snapshots; single-dimension variants; six splits; strict/practical regimes with frozen named assumptions; provider criteria recorded before fetching | **Major:** no statistical profile in the body: per split, items, base cases, providers, real or synthetic, and gold label distribution. The strict skew (e.g. pilot 6 / 43 / 132 AVAILABLE / UNAVAILABLE / UNRESOLVED; transfer 4 / 50 / 41) matters for reading accuracy and the B3 bounds. Add one compact table (appendix if the body is full) and one sentence in the body. **Human-blocked (not agent-fixable):** single annotator, no agreement, RoutePIT-Hard not built (P0.1, P0.3). No pipeline figure; with 8 pages, a figure is not worth the space (K3 decides). |
| Evaluation framework | Y | Accuracy, false-safe, false certification, pair accuracy, flip pairs; strict vs practical; modality set as a fine-grained taxonomy; route-blind cap (Proposition 1); A/P/V decomposition for purpose errors | Minor: name the error taxonomy once (timing modality / scope / policy effect / unit) where "Other errors" reports it, so the framework reads as diagnostic rather than as a list of metrics. |
| Empirical findings | Y, not condensed | Four experiments with clear results; abstract and conclusion summarise | **Major (cheap):** no bolded *Finding N:* sentences. Add one per experiment as the lead sentence of its subsection, reusing existing claims and numbers (no new ones). |
| Companion method | Y | The v2 compiler + verifier + resolver | None. |

## Step 4 (checklist items flagged)

- Critical: none agent-fixable. The independence of labels (one annotator) is the main reviewer risk and is human-blocked (P0.1).
- Major: comparison table; split statistics; Finding sentences.
- Minor: error-taxonomy naming.

## Actions (K5)

1. Finding sentences in `sections_v2/results.tex` (one per experiment).
2. Split-statistics table in the appendix (counts computed from `benchmarks/<split>/cases.jsonl`), one body sentence pointing to it.
3. Comparison table in Related Work if it fits in 8 pages; otherwise appendix with a pointer.
