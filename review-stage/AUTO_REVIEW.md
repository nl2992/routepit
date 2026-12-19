# Auto Review Loop — RoutePIT paper

Run: run_20261218_f132ca08. Backend: codex (codex exec CLI, gpt-6.1-sol, medium effort; fresh call per round with REVIEWER_MEMORY.md and artifacts inlined, because the Windows read-only sandbox blocks file reads). Difficulty: medium. Cap: 3 rounds / 3 calls (ledger A2). No new LLM runs or experiments.

## Round 1 (2026-12-18)

### Assessment
- Score: 4/10
- Verdict: not ready
- Key criticisms: synthetic headline vs real-document results; item-level significance ignores document clustering; "documentation-dependent" subset mislabelled and hides counterevidence; single annotator / reference ceiling circular; 35/55 vs 35/59, items vs pairs, held-out false-safe comparison; permissive default policy and anchor clock not stated as conventions.

### Reviewer raw response
See review-stage/REVIEWER_MEMORY.md (round 1, verbatim) and .aris/traces/auto-review-loop/2026-12-18_run01/r1_out.txt.

### Actions taken
- New document-level analysis from saved predictions (experiments/analysis/cluster_tests.py → results_cluster_tests.json): set 2 v0 better on 13/17 and 12/17 documents (sign p = 0.002, 0.013), v1 16/17 both runs (p < 0.001); set 1 8 vs 5 (p = 0.58). Paper now uses documents as the unit; McNemar kept for reference.
- Abstract, intro, conclusion and limitations scope the perturbation result as a controlled synthetic demonstration and say the compiler does not beat the control on real documents.
- Subset renamed "items the null contract gets wrong"; pilot counts added (compiler 5/19, direct 14/19, route-agnostic 19/19).
- v1 real-document numbers put next to the headline (held-out strict 0.60, false-safe 0.16 vs null 0.81/0.00; v0 0.60–0.84, 0.02–0.17); v1 correct on every item of the four expressible set-2 templates; weekly-window score explicitly not counted as correct compilation.
- Reference-contract ceiling described as internal consistency; permissive no-policy default and per-source anchor clock stated as modelling conventions.
- 55-pair denominator explained (four view-mode pairs excluded); "497 questions, mostly in minimal pairs".
- Not fixable here: independent annotation (needs a second annotator; deferred by user, D-024) and independent generalisation evidence (needs experiment).

### Status
Continuing to round 2.

## Round 2 (2026-12-18)

### Assessment
- Score: 6/10
- Verdict: not ready
- Key criticisms: labels provisionally validated only (needs experiment); synthetic demonstration by representation-aware authors (needs experiment for independent evidence; framing fixable); document-level p-values assume independence that paired documents and five shared templates violate; strict labels not stated as conditional on the permissive-default and anchor-clock conventions.
- Reviewer confirmed: 35/55, 497 questions, held-out ranges, 5/19 vs 14/19 vs 19/19, weekly-window caveat, reference ceiling as internal consistency.

### Actions taken
- All inferential claims (sign tests, McNemar, p-values) removed from abstract and text; comparisons now descriptive: template wins (set 2: v0 and v1 better on 5/5; set 1: v0 on 4/5) and document wins; appendix intervals labelled descriptive.
- Both label regimes defined as conditional on the stated conventions; public-route lower bound tied to the designated anchor clock as a premise.
- Contribution (1) now reads "a diagnostic benchmark and a controlled proof of concept"; labels described as provisionally validated in the contributions. Title left unchanged (author's decision).

### Status
Continuing to round 3 (final call under cap).

## Round 3 (2026-12-18)

### Assessment
- Score: 6/10
- Verdict: not ready
- Reviewer: statistical-dependence and strict-semantics concerns addressed; template and document counts match evidence; four expressible set-2 templates correctly solved by both v1 runs. Remaining blockers: independent label validation and independent generalisation evidence (both needs experiment). Feasible edits: abstract qualification of aggregate synthetic scores, conditional strict-label wording, diagnostic title.

### Actions taken (after the final call; not re-reviewed, cap reached)
- Abstract: v1 correct on every item of the four expressible templates; the fifth hides a known compilation error.
- Strict label worded as "documented guarantees, under stated conventions" in §5 and the contributions.
- Title left to the author.

## Final summary
Score progression: 4 → 6 → 6 (gpt-6.1-sol, medium). Stopped at the 3-call cap without a positive verdict. Numbers, statistics and semantics are now judged correct and honestly scoped. The two blockers need new work, not wording:
1. Independent annotation with adjudication on a representative sample (about 100 items; sheet and scorer ready; roughly a day of a second annotator's time). Deferred by the user (D-024).
2. Evidence of transfer from documentation the authors did not write, e.g. perturbation-style pairs written by someone who has not seen the contract format, or more real providers whose documents need reading (a few days plus a capped LLM stage).
Recommendation: submit as a diagnostic-benchmark paper if neither is possible in time; with (1) done, the main evidential objection to the benchmark goes away.

## Method Description
RoutePIT treats data availability as a relation over record version, access route, recipient, purpose and decision time. A compiler (rule-based or LLM) reads each route's documentation into a typed contract: availability bounds with an evidence state, purpose-scoped policies and verbatim evidence quotes. A deterministic resolver evaluates usability U = A ∧ P ∧ V in strong-Kleene logic and answers available, unavailable or unresolved. The benchmark has four splits (pilot, held-out real providers, two synthetic perturbation sets) and is scored on accuracy, false-safe rate, false certification and route-swap behaviour, against a null-contract control that reads no documentation.
