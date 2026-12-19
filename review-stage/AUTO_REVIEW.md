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

# Run 2 (run_20261218_866a0991), 2026-12-18, after the transfer split

Reviewer: gpt-6.1-sol, effort medium, codex exec (read-only, files inlined), fresh call per round with run-2 memory inlined. Cap 3 calls (ledger A3, D-030).

## Round 1

### Assessment (Summary)
- Score: 4/10
- Verdict: not ready
- Key criticisms: transfer labels with readings beyond the text (ONS pre-release delivery, USDA trading ban); strict negatives from usual release times; accuracy vs correct compilation (weekly template); pair accuracy missing and abstract too positive; resolver takes no view mode; small reporting errors (0.49, five splits, 8 and 7 documents, 35/55 breakdown).

### Reviewer Raw Response

<details>
<summary>Click to expand full reviewer response</summary>

Score: 4/10
Verdict: not ready
Weaknesses (ranked):

1. **Some transfer labels assert more than their cited evidence supports.** In `ons()`, removing pre-release access becomes a route that delivers after public release: both routes inherit the website’s timing, and H7 supplies availability. Withdrawal of a route does not establish its later delivery. Likewise, USDA’s blocked communications become a prohibition on `trading_decision`, although the quoted evidence establishes a communication restriction, not the scope of permissible decisions. These choices affect the central route/purpose evaluation. **Minimum fix:** identify the affected items, distinguish documented facts from additional conventions, and report existing predictions with those items excluded or under alternative defensible labels. Without that analysis, call the transfer labels provisional and avoid treating purpose-pair errors as established semantic failures.

2. **“Strict” negative answers also depend on timing assumptions that need explicit justification.** The resolver correctly gives `typical` evidence no upper bound, but it accepts its lower bound as definitive. The builder supplies such bounds from “normally occurs at 9:30am” and ONS release practice. A usual release time alone does not establish guaranteed nonavailability beforehand. The paper discloses anchor conventions, but these route-specific lower bounds require their own justification, particularly where the anchor is only a date. **Minimum fix:** enumerate which negative labels follow from explicit no-earlier-than statements, which follow from anchor conventions, and which impose additional assumptions. Reframe or exclude unsupported negatives using existing predictions. Do not describe all resulting strict labels as documented guarantees.

3. **The strongest numerical result includes known incorrect compilations.** Set-2 v1 accuracy of 0.964–1.000 and zero false-safe answers are correctly reported, but the weekly-window compilation is knowingly wrong and the selected cutoffs cannot reveal it. This limits what answer accuracy establishes about executable-contract correctness. **Minimum fix:** lead with accuracy on the four expressible templates and report the weekly template separately as an evaluation blind spot. Provide its existing compilation example alongside the intended interpretation. Demonstrating correct weekly-window behavior **needs experiment**; remove that implication within this loop.

4. **The empirical contribution needs narrower interpretation.** The transfer results support practical answer accuracy, not reliable route-conditioned compilation: v1 gets both members right on only **0/26 and 5/26** swap pairs, versus **4/26** for direct QA; every compiler gets **0/12 purpose pairs** right. The null control also matches or exceeds the compiler on the earlier real splits. The paper acknowledges these facts, which is correct, but the abstract’s compressed success narrative still obscures them. **Minimum fix:** present the work consistently as a provisional diagnostic benchmark and a synthetic compilation demonstration. Add pair accuracy to the main transfer table. Broader claims of compiler effectiveness across models or naturally occurring documentation **need experiment**.

5. **The implemented interface does not establish the claimed view-mode semantics.** `resolve()` receives no view mode and selects the first access entry matching endpoint and recipient. It therefore cannot itself distinguish current and vintage views sharing those fields, although the benchmark includes view-mode variants and the paper explicitly separates view from route. **Minimum fix:** document any upstream contract selection that handles view mode. If no such mechanism exists, scope the implemented resolver claim accordingly and separate view-mode results from supported route/recipient/purpose resolution.

6. **Several reporting details need correction or qualification.** The released-materials section says four splits, but there are five; their sizes correctly sum to **592**. Set-1 compiler document wins are **8 and 7**, not uniformly 8. Transfer direct practical accuracy is **47/95 = 0.4947**, conventionally **0.49**, rather than 0.50 at two decimal places. The supplied pilot results establish 35 differing pairs among 59 total pairs, but do not independently establish the stated exclusion yielding 35/55. **Minimum fix:** correct these details and supply the existing pair-dimension breakdown. Keep single-annotator validation explicitly provisional; releasing an unchecked annotation sheet does not validate labels.

Memory update: Most headline arithmetic checks out, including transfer v1 accuracy, 14/95 strict false-safes, and synthetic zero false-safes. The null-control analysis and disclosed weekly-template failure are valuable and correctly acknowledged. Prioritize transfer-label validity, the evidential basis of strict lower bounds, and the distinction between answer accuracy and correct compilation. No new LLM runs are required for these framing and existing-prediction analyses.

</details>

### Actions Taken
- Label sensitivity analysis on existing predictions (experiments/analysis/transfer_analysis.py, results_transfer_analysis.json "label_sensitivity"): 5 contested items dropped, 11 practice-based strict negatives rescored as UNRESOLVED; reported in the transfer subsection.
- Third modelling convention stated (usual release time = lower bound); label regimes reference all three.
- View mode: stated that contracts are built per view mode and version upstream; the resolver takes none.
- Transfer table: pair accuracy column replaces Same≠; direct practical 0.49.
- Abstract: leads with v1's four expressible templates, adds pair result, closes with the diagnostic-benchmark framing.
- Pilot swap breakdown (25 route only, 20 route+recipient, 10 route+recipient+purpose; 4 view-mode pairs, none gold-differing); abstract wording follows it.
- Set-1 document wins 8 and 7; released materials five splits.

### Status
- Continuing to round 2. Difficulty: medium.

## Round 2

### Assessment (Summary)
- Score: 5/10
- Verdict: not ready
- Key criticisms: anchor convention wording vs resolver (scheduled anchors give no strict bound); contribution strength limited; weekly-window example and four-template row; "ordering unchanged" overstated; sensitivity item lists.

### Reviewer Raw Response

<details>
<summary>Click to expand full reviewer response</summary>

Score: 5/10
Verdict: not ready
Weaknesses (ranked):

1. **The stated anchor convention and the supplied resolver do not fully agree.** The paper says the designated anchor—including a scheduled release—supplies a lower bound when route documentation supplies none. In `availability()`, however, the fallback reads only `source_publication`; it never reads `scheduled_release`. `anchor()` considers scheduled releases only when applying practical assumptions. Thus a scheduled-release-only contract with unknown route timing does not receive the claimed strict lower bound. This matters particularly for interpreting the null control and the distinction between schedules and guarantees.

   **Minimum fix:** document any upstream normalization that implements the stated convention, with an existing contract example. Otherwise narrow the convention to what the implementation actually does and identify affected reported comparisons. Do not assume the results are wrong without inspecting the existing contracts.

2. **The evidence now supports a narrower contribution, but its main-track strength remains limited.** The revised framing genuinely acknowledges the central negative result: practical transfer accuracy improves, while route/purpose pair correctness remains 0/26 and 5/26 for v1, and every compiler gets 0/6 DBT purpose pairs correct. The original real splits remain largely solvable through scaffolding. The strongest positive result comes from author-written synthetic templates evaluated with one model; the real benchmark still has provisional, single-annotator labels. These are substantive limits on the empirical contribution, even after accurate disclosure.

   **Minimum fix:** consistently present the contribution as a preliminary diagnostic resource and a controlled demonstration of answer accuracy. Claims of reliable semantic compilation or broadly established model failure **need experiment**. Independent annotation and broader model coverage also **need experiment**; an uncompleted annotation sheet supplies neither.

3. **The weekly-window issue is disclosed correctly, but the requested compilation evidence is still missing.** The abstract now leads with perfect accuracy on the four expressible templates, and the paper explicitly calls the fifth template’s score spurious. That genuinely addresses the earlier misleading interpretation. However, the paper still provides no concrete intended weekly window alongside the actual compiled window, so readers cannot inspect the failure or understand which cutoffs failed to distinguish them. The main table continues to pool this template into the headline accuracy.

   **Minimum fix:** show one existing document, its intended window, its compiled window and the evaluated cutoffs. Give the four supported templates their own aggregate row and report weekly-window answer accuracy separately. Correct weekly-window compilation **needs experiment**; no such correctness claim is currently justified.

4. **The sensitivity paragraph has a small but real reporting error, and its verification limits should be explicit.** Its quoted values match `label_sensitivity`: excluding five items gives v1 0.767–0.811, route-agnostic 0.656 and direct QA 0.500; relabelling eleven strict negatives gives v0 0.684–0.716, route-agnostic 0.663 and v1 0.568–0.600. However, “the practical ordering unchanged” is false for the complete system ordering: null/rule rise to 0.511 and overtake direct QA at 0.500, whereas originally they scored below it. Moreover, the pasted sensitivity block supplies counts and aggregates, not affected item IDs or predictions, so its computations cannot be independently reconstructed here.

   **Minimum fix:** say that *v1 remains the most accurate system* rather than claiming unchanged ordering. List the five excluded and eleven relabelled item IDs and provide correctness counts for each sensitivity condition from existing predictions. This requires no new model runs.

Memory update: Most round-1 concerns were genuinely addressed. Transfer sensitivity values agree with the new JSON; pair accuracy is now in the main table; 14/95 strict false-safes, direct practical accuracy rounded to 0.49, five splits totalling 592 items, and set-1 document wins of 8 and 7 are correct. The view-mode explanation appropriately scopes the resolver through upstream contract selection. The paper now explicitly distinguishes modelling conventions from documented facts and acknowledges the weekly evaluation blind spot. Remaining priorities are reconciling the scheduled-anchor convention with the supplied implementation, making sensitivity analysis reconstructable, and keeping the empirical contribution proportionate to provisional labels and weak real route/purpose performance.

</details>

### Actions Taken
- Problem formulation and conventions now match the resolver: only a publication clock bounds public routes in strict labels; a schedule enters only via practical assumptions.
- Table 2: set-2 four-template accuracy column (v1 1.00 both runs, v0 0.88-0.92, direct 0.55); weekly example with intended vs compiled windows and cutoffs; weekly accuracy 1.00/0.78 (v1), 0.33 (v0).
- Sensitivity paragraph: v1 remains most accurate (null matches direct answers); appendix lists the 5 + 11 item IDs and correct-answer counts per condition.
- Practical label wording: named assumptions per split.

### Status
- Continuing to round 3 (last). Difficulty: medium.

## Round 3

### Assessment (Summary)
- Score: 5/10
- Verdict: not ready
- Key criticisms: usual-time sensitivity missed 3 DBT prev-day website negatives; contribution remains preliminary (single annotator, one model, synthetic positive result); abstract "no compiler >5/26" ignores rule compiler 6/26; "cannot be solved by scaffolding" too broad; "matched" 46 vs 45.

### Reviewer Raw Response

<details>
<summary>Click to expand full reviewer response</summary>

Score: 5/10
Verdict: not ready
Weaknesses (ranked):

1. **The strict-label sensitivity analysis still misses negatives that depend on the usual-release-time convention.** The paper identifies eleven such items, but the supplied builder establishes at least three more: `dbt_01__route:dbt_website:prev1500`, `dbt_02__route:dbt_website:prev1500`, and `dbt_03__route:dbt_website:prev1500`. In `dbt()`, the website’s only lower bound comes from “Release normally occurs at 9:30am.” These contracts contain no `source_publication` clock, and the resolver supplies no strict fallback from `scheduled_release`. Removing the usual-time lower bound therefore leaves these previous-day website questions unresolved too. Their earlier date does not independently establish unavailability in the supplied implementation.

   **Minimum fix:** inspect all strict negatives affected by removing this convention, include these three items unless independent evidence supports their labels, and recompute sensitivity counts from existing predictions. Alternatively, explicitly describe the current eleven-item condition as a partial sensitivity analysis and withdraw the claim that it exhausts negatives resting only on usual release times. This needs no new model runs.

2. **The empirical contribution remains preliminary for ACL/EMNLP main track, although the framing is substantially more honest.** The strongest positive evidence is answer accuracy on four author-written synthetic templates, using one model. On the earlier real splits, the null control matches or exceeds compiler accuracy. On transfer, v1 obtains 72/95 and 73/95 practical answers correct, but only 0/26 and 5/26 complete pairs; every LLM compiler gets 0/6 DBT purpose pairs correct. The real labels remain checked by one annotator. These are useful diagnostic findings, but they establish neither a broadly validated benchmark nor reliable semantic compilation.

   **Minimum fix:** retain the preliminary diagnostic-resource framing throughout. In particular, change the limitations’ categorical “none of route or purpose conditioning” to “no reliable route or purpose conditioning”: some route pairs are answered correctly. Stronger benchmark validation, broader model conclusions, and reliable compilation claims **need experiment**, including independent annotation and additional model coverage. Text changes can make the paper defensible but cannot supply that missing evidence.

3. **A few remaining statements overstate or blur what the controls establish.** The abstract says no compiler gets more than 5/26 transfer pairs correct, but the rule compiler gets 6/26, matching the null control. Those six pairs do not establish documentation reading, but they still contradict the unrestricted wording. Likewise, the null control’s poor transfer score establishes that this particular scaffolding is insufficient; it does not establish the broader claim that the split “cannot be solved by scaffolding.” The sensitivity paragraph also says direct answers at 0.50 are “matched” by the null contract at 0.51; the supplied counts are 45/90 versus 46/90.

   **Minimum fix:** say “no LLM compiler run exceeds 5/26,” restrict the scaffolding conclusion to the tested control, and report the sensitivity comparison accurately. These are small textual corrections, not reasons to discount the verified accuracy gains.

Memory update: The scheduled-anchor mismatch was genuinely addressed: the paper now distinguishes publication-clock lower bounds from scheduled anchors, consistent with the resolver. The weekly-window concern was also genuinely addressed through a concrete intended-versus-compiled example, evaluated cutoffs, separate weekly scores, and Acc₄. The four-template figures are arithmetically consistent with the supplied aggregates: 92 supported-template items and 18 weekly items. Appendix B now supplies identifiable item patterns and correctness counts matching the reported sensitivity aggregates; v1 remains the most accurate practical system after the five exclusions. Transfer pair accuracy, 14/95 strict false-safes, and the main accuracy figures are correctly reported. The remaining implementation-linked concern is that the eleven-item usual-time sensitivity condition omits at least three DBT website negatives. The larger main-track limitation remains the strength and independent validation of the empirical contribution.

</details>

### Actions Taken (after final round; not re-reviewed)
- Sensitivity predicate extended to 14 items (dbt_0[1-3]__route:dbt_website:prev1500); recomputed: strict acc with the 14 as UNRESOLVED v1 0.60-0.63, v0 0.72-0.75, direct 0.64, route-agnostic 0.63; paper and appendix counts updated; remaining negatives named as stated-time or stated-window.
- Abstract: "no LLM compiler run" exceeds 5/26. Scaffolding sentence restricted to our control. Null vs direct stated as 46 vs 45 of 90. Limitations: "no reliable route or purpose conditioning".

### Status
- Stopped: MAX_ROUNDS (3, the declared cap) reached. Final score 5/10, not ready. Remaining blockers need new evidence: independent second annotator (D-024, user action), broader model coverage.
- Difficulty: medium.
