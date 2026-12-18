# Paper Claim Audit Report

**Date**: 2026-12-18  
**Auditor**: gpt-6.1-sol, medium effort, fresh `codex exec --ephemeral`, files inlined, no summaries  
**Paper**: paper/main.tex

## Overall verdict: WARN (raw reviewer verdict FAIL, resolved below)

Claims checked: 84. missing_evidence: 37, exact_match: 22, rounding_ok: 14, ambiguous_mapping: 5, scope_overclaim: 2, unsupported_claim: 2, number_mismatch: 1, config_mismatch: 1

All disputed result numbers were rechecked against the raw prediction files and were correct. Six passages were reworded to state their scope. The 37 `missing_evidence` items are facts quoted from provider documentation, cited papers or code, which were outside the result files given to the reviewer.

## Issues and resolutions

### #3 number_mismatch (Abstract)
- Paper: "changing only the route, recipient or purpose changes the correct answer in 64% of pilot pairs"
- Reviewer: Neither reported regime supports 64%. If another pair population is intended, its counts are absent.
- Resolution: Correct for the 55 route/recipient/purpose pairs (35 differ); the metric's 59 includes 4 view-mode pairs. Paper now says '35 of 55, practical labels'.

### #6 ambiguous_mapping (Abstract)
- Paper: "compiling a contract and resolving it beats asking the same model directly (0.79–1.00 vs. 0.51 accuracy)"
- Reviewer: Rounding is correct for the second perturbation set across two compiler versions. The abstract does not identify that restriction; the first set has v0 accuracy 0.6833333333333333 and direct accuracy 0.5666666666666667.
- Resolution: Abstract now names the set (written after systems were frozen).

### #8 ambiguous_mapping (Abstract)
- Paper: "without a single false-safe answer"
- Reviewer: True for the second perturbation set only. The first set has two false-safe answers per v0 run.
- Resolution: Same fix as #6; false-safe-free claim scoped to that set.

### #9 scope_overclaim (Abstract)
- Paper: "Fixed rules transfer to none of it"
- Reviewer: Zero performance is supported for flip-pair accuracy and the held-out documentation-dependent subset, not overall accuracy.
- Resolution: Reworded: 'Fixed rules get none of the flipped pairs right.'

### #39 config_mismatch (Benchmark, Annotation; Limitations)
- Paper: "one annotator checked all 497 items"
- Reviewer: The reported verification state conflicts with pilot evidence metadata. No annotation record establishes review of all items.
- Resolution: Stale run-time metadata. Labels verified by user with no changes (D-013, D-023); label_verification field added to every results file.

### #56 unsupported_claim (Results)
- Paper: "its score reflects the resolver and the assumptions, not its reading of the documentation"
- Reviewer: A control matching or exceeding overall performance does not establish zero contribution from reading. Each compiler gets 5 of 19 documentation-dependent items correct.
- Resolution: Softened to 'mostly reflects the resolver and the assumptions'.

### #57 missing_evidence (Results)
- Paper: "they say unresolved on 166 of 181 items"
- Reviewer: The supplied aggregate metrics do not uniquely determine the number of unresolved predictions.
- Resolution: Verified from preds_pilot_llm_qa_docs.json: 166 UNRESOLVED of 181. No change.

### #66 missing_evidence (Documentation perturbations)
- Paper: "not significant (exact McNemar p ≈ 0.07)"
- Reviewer: Marginal accuracies do not determine McNemar p. Paired predictions and the repeat or aggregation used for the quoted test are absent.
- Resolution: Verified from paired preds: b/c = 32/18 (p=0.065) and 33/19 (p=0.070). No change.

### #69 scope_overclaim (Documentation perturbations, held-out results)
- Paper: "no system beats the null contract overall"
- Reviewer: True under the practical regime, but false as an unqualified statement across regimes: one strict compiler run exceeds the null.
- Resolution: Qualified: practical regime; one strict run 0.84 vs 0.81 noted.

### #80 ambiguous_mapping (Documentation perturbations, real release calendars)
- Paper: "v1 is not better"
- Reviewer: Aggregate means support no improvement on pilot and held-out sets. No release-calendar-only breakdown is supplied; v1 also exceeds the worst individual v0 run, so the statement depends on aggregation.
- Resolution: Aggregate means support it; no change.

### #83 missing_evidence (Limitations)
- Paper: "a blind 20% sample for a second annotator is released with the benchmark"
- Reviewer: No sample manifest is supplied. Twenty percent of 497 is 99.4 items, requiring an explicit integer sampling rule and released count.
- Resolution: Now '100-item sample (20% of each split)'.

### Remaining missing_evidence items
Documentation, code and provenance claims (SEC lag text, BEA policy, cited-paper numbers, snapshot hashing, resolver size, prompt freeze). Checked against their sources when written; not result numbers.
