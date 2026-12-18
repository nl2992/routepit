# E0 pilot protocol (draft v0, to freeze before any model run)

## Cases
30 base cases: 10 SEC EDGAR, 10 BLS/BEA, 10 FRED/ALFRED or USGS. Each base case is one record version with its documentation bundle (pinned, hashed snapshots).

## Variants
For each base case, single-dimension variants where applicable: route, recipient, cutoff, data version, policy version, evidence precision. Each variant changes exactly one field. Variants are labelled `synthetic` unless backed by an observed event.

## Labels
- Agents draft labels with evidence spans: status `DRAFT – needs human verification`.
- Two independent human annotators label `AVAILABLE / UNAVAILABLE / UNRESOLVED` plus the evidence span for every definitive call; a third adjudicates disagreements. Only adjudicated labels are `gold`.
- Report inter-annotator agreement (Cohen's kappa) on the three-way label.

## Systems (pilot)
1. Scalar timestamp heuristic (`ts_available = source_publication`).
2. Route-agnostic contract (D-002).
3. Documentation RAG, LLM (needs declaration).
4. RoutePIT contract + resolver.
5. Oracle contract (gold contract → resolver), for the ceiling.

## Metrics
RouteSwapAccuracy over pairs; same-answer-when-gold-differs rate; false-safe rate; FCR; per-source breakdown. Cluster bootstrap by base case (95% CI); McNemar for paired system comparisons.

## Pre-registered GO criteria (plan §11)
- ≥ 20% of route/recipient swaps change the gold answer.
- RoutePIT beats the route-agnostic baseline with a CI on the paired difference excluding 0.
- ≥ 30% relative reduction in false-safe decisions vs the scalar heuristic.
- ≥ 90% of gold labels backed by a defensible evidence span.
Any miss on the first three → NO-GO report with the evidence; the decision is the user's.
