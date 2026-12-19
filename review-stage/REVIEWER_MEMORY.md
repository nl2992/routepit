# Reviewer Memory

## Round 1 — Score: 4/10

### Raw Reviewer Response (verbatim)
Score: 4/10
Verdict: not ready
Weaknesses (ranked):

1. **The strongest result supports a narrow synthetic demonstration, not validated real-document compilation.** Set 2 was authored by people who knew v1’s representation; its weekly-window success is explicitly semantically wrong. On real data, v1 achieves only 0.605 strict held-out accuracy with 0.163 false-safe rate in both runs, versus the null contract’s 0.814 accuracy and zero false-safe rate. **Minimum fix:** frame the contribution as a diagnostic benchmark and controlled proof of concept. Put these real-data results beside the synthetic headline. Separately report the four expressible set-2 templates, where the supplied results show v1 is correct throughout both runs; exclude weekly-window successes from claims of correct compilation. Independent generalisation evidence **needs experiment**.

2. **The significance claims treat dependent questions as independent observations.** `mcnemar_exact` counts individual items, while questions share records, documents, templates and, for compilers, a single generated contract. “Exact” does not fix that dependence. The pasted files also omit the compiler-versus-direct discordant counts needed to verify the reported perturbation p-values. **Minimum fix:** remove the headline significance claims and retain descriptive differences, or recompute uncertainty from existing predictions using explicitly justified independent clusters. Report the number of clusters and acknowledge the small number of templates.

3. **The real-document analysis hides important counterevidence to the reading claim.** On the pilot’s 19 practical items where the null contract is wrong, every compiler run gets only 5/19 correct, whereas direct QA gets 14/19. The route-agnostic system gets 19/19 on this selected subset, demonstrating that “doc-dependent” means “null-contract error,” not necessarily “requires reading.” **Minimum fix:** rename this subset accordingly and report these counts. Limit the real-document conclusion to aggregate performance being dominated by scaffolding; it does not establish compiler reading superiority.

4. **The label regime is insufficiently validated for a benchmark centred on subtle interpretation.** One annotator checked all labels; releasing an unused second-annotation sheet supplies no agreement evidence. Reference-contract accuracy of 1.00 is also not independent validation when labels originate from those contracts or matching rules. **Minimum fix:** explicitly describe the ceiling as internal consistency, disclose label construction and checking procedures, and scope the dataset as provisionally validated. Independent annotation **needs experiment**.

5. **Several numerical and terminology claims need reconciliation.**
   
   - The abstract’s **35/55 = 64%** conflicts with the supplied evaluator’s **35/59 = 59.3%** swap-pair result. A narrower 55-pair subset may exist, but it is not established here.
   - The benchmark contains **497 items**, not 497 pairs.
   - “False-safe rate rises from zero to 0.16” on strict held-out data misrepresents v0: its three rates are **0.023, 0.047 and 0.174**. V1 is **0.163** in both runs.
   
   **Minimum fix:** use the supported denominator or document the subset; consistently distinguish items from pairs; report complete version-specific ranges. The main pilot table and perturbation accuracy ranges otherwise agree with the pasted results.

6. **The claimed evidence semantics need a narrower specification.** `permission()` returns true when no applicable policy is found. That implements a permissive default, not proof that documented policy permits use. Likewise, the publication-clock lower bound is a modelling premise and requires a correctly identified publication clock; the SEC example instead uses acceptance as its anchor. **Minimum fix:** explicitly state the default permission convention and distinguish source-specific temporal premises from documented guarantees. Scope correctness to contracts satisfying those premises; the supplied code alone does not establish general evidential soundness.

Memory update: Round 1: promising task formulation and candid null control; most headline descriptive numbers check out. Main blockers are synthetic-test dependence on representation-aware authors, invalid item-level significance, weak real-document compilation evidence, and unvalidated labels. Correct 35/55 versus 35/59, items versus pairs, and the held-out false-safe comparison. Preserve the acknowledged weekly-window semantic failure; do not count it as validated compilation.
---

## Round 2 — Score: 6/10

### Raw Reviewer Response (verbatim)
Score: 6/10
Verdict: not ready
Previous concerns addressed?:
1. Synthetic versus real-document evidence: substantially addressed in framing and reporting. The four expressible templates are correctly separated from the spurious weekly-window success. Independent generalisation remains untested.
2. Dependent observations: partially addressed. The document-level script correctly computes the reported differences and sign-test values, but document IDs do not establish independence across paired documents and shared templates.
3. Hidden real-document counterevidence: addressed. The 5/19 compiler, 14/19 direct-QA and 19/19 route-agnostic results are correctly reported, and the subset is appropriately renamed.
4. Label validation: disclosure addressed; validation remains unresolved. Calling reference accuracy internal consistency is correct. An unused annotation sheet supplies no independent evidence.
5. Numerical inconsistencies: addressed. The raw pair breakdown supports 35/55; 497 questions is correct; the version-specific held-out accuracy and false-safe ranges match the evidence.
6. Evidence semantics: partially addressed. The permissive policy default and anchor substitutions are now explicit, but the formulation still describes strict answers more strongly than those conventions justify.

Remaining weaknesses (ranked) with minimum fixes:

1. **The evidence remains insufficiently validated for a main-conference benchmark contribution.** Labels originate from the representation or matching rules and receive only one annotator’s check. The revision candidly discloses this; it does not repair it. **Minimum fix:** explicitly call the labels provisionally validated throughout the benchmark framing. Independent annotation and adjudication **needs experiment**.

2. **The strongest result remains a representation-aware synthetic demonstration.** Freezing v1 before writing set 2 is useful, but its authors knew the representation. The real-document results establish neither compiler superiority over the null control nor successful transfer of the revised format. These concerns are now acknowledged rather than sidestepped, which materially improves the paper. **Minimum fix:** foreground RoutePIT as a diagnostic benchmark and the compiler as a controlled proof of concept, including in the title/contribution framing. Independent documentation or independently authored evaluation **needs experiment**.

3. **The revised significance claims still need a defensible independence argument.** The arithmetic is correct: the pasted counts produce the stated sign-test values. However, the design explicitly includes related document pairs, paraphrases and only five set-2 templates. Resampling individual document IDs does not automatically preserve that dependence. **Minimum fix:** retain the descriptive document wins and gains, but remove inferential significance language unless independence can be justified from the construction. Alternatively, reanalyse existing predictions using clusters that preserve those relationships and disclose the small number of template families. This requires analysis, not new model runs. Item-level McNemar adds no useful inferential support here and can be omitted.

4. **“Documented guarantees only” remains inconsistent with the stated resolver conventions.** The resolver correctly implements its disclosed permissive default, and scheduled evidence itself supplies no bounds. But an assumed publication anchor and default permission are still premises beyond documented guarantees. **Minimum fix:** define strict labels as conditional on these explicit modelling conventions; qualify the public-route lower-bound statement accordingly. No resolver redesign or new experiment is needed for that clarification.

The weekly-window caveat is handled correctly, and the corrected numerical claims are supported. These are meaningful improvements. The remaining main-track blockers concern evidential strength, rather than concealed results or arithmetic.

Memory update:
Round 2: 6/10, not ready for ACL/EMNLP main. Revision substantially improves honesty and numerical consistency: 35/55 verified, real null-error subset disclosed, weekly success disqualified as compilation evidence, v1 real-data failures reported, reference ceiling correctly labelled internal consistency. Document-level statistics are arithmetically correct but independence across paired documents/templates remains unjustified. Main unresolved blockers: independent label validation and independent generalisation evidence, both **needs experiment**. Strict semantics still require qualification by permission and anchor conventions.
---

## Round 3 — Score: 6/10

### Raw Reviewer Response (verbatim)
Score: 6/10
Verdict: not ready
Previous concerns addressed?:
1. Label validation: disclosure addressed explicitly through “provisionally validated”; independent validation remains unresolved. This is acknowledged, not repaired.
2. Synthetic evidence and contribution framing: substantially addressed through diagnostic/proof-of-concept framing and explicit real-document failures. Independent generalisation remains untested; the title still foregrounds compilation.
3. Statistical dependence: addressed. Significance claims are removed, shared templates are acknowledged, and document bootstrap intervals are explicitly descriptive. The reported template wins and document counts agree with the supplied evidence.
4. Strict semantics: addressed substantively. Both label regimes are now explicitly conditional on permission and anchor conventions, and the public-route lower bound is stated as a premise. “Documented guarantees only” should consistently retain that qualification.

Remaining weaknesses (ranked) with minimum fixes:

1. **Independent label validation remains the main benchmark blocker.** Labels come from rules or reference contracts and receive one annotator’s check. The new wording correctly describes their status, but agreement and adjudication evidence are still absent. The reference-contract ceiling correctly establishes internal consistency only. **Minimum fix:** independent annotation and adjudication of a representative sample, with disagreements and resulting corrections reported—**needs experiment**. Within the current constraint, the paper has made the necessary disclosure; further wording cannot supply the missing evidence.

2. **The strongest positive result establishes a controlled demonstration, with limited external validity.** Freezing v1 before constructing set 2 is useful, but representation-aware authors wrote both. Four expressible templates being completely correct across both v1 runs is a valid positive result. The weekly-window scores remain correctly excluded as evidence of faithful compilation. On real documentation, compilation still fails to beat the null control, and v1 produces materially more false-safe answers on strict held-out items. **Minimum fix:** independent documentation or independently authored evaluation demonstrating transfer—**needs experiment**. With existing evidence, carry the diagnostic framing into the title, abstract and conclusion, and foreground the four expressible templates when describing successful compilation.

3. **Some headline wording remains broader than the paper’s now-careful interpretation.** The abstract’s aggregate 0.79–1.00 range includes the weekly-window items, while their semantic failure is explained only later. These scores are numerically correct, but aggregate answer accuracy is weaker evidence than faithful compilation. **Minimum fix:** add a brief abstract qualification that v1 is fully correct on four expressible templates and that the fifth contains a known compilation error masked by the cutoffs. Likewise, describe strict labels as “documented guarantees conditional on the stated conventions.” These are presentation fixes, not requests for new machinery.

The revisions resolve the statistical and semantic objections rather than sidestepping them. They also make the empirical limitations substantially clearer. The unchanged score reflects the two remaining main-track evidence gaps, not a failure to improve the paper.

Memory update:
Round 3: 6/10, not ready for ACL/EMNLP main. Statistical-dependence concern addressed by removing significance claims and explicitly treating document bootstrap intervals as descriptive. Strict semantics now adequately conditional on disclosed permission and anchor conventions. Template wins and document counts match supplied evidence; four expressible set-2 templates are correctly solved by both v1 runs, while weekly-window success remains semantically invalid and candidly disclosed. Diagnostic framing and provisional-label disclosure improve positioning. Main blockers remain independent label validation and independent generalisation evidence, both **needs experiment**. Remaining feasible edits: diagnostic title/framing, abstract qualification of aggregate synthetic scores, and consistent conditional wording for strict labels.
---


# Run 2 (run_20261218_866a0991, after transfer split; fresh reviewer, no run-1 memory)

## Round 1 — Score: 4/10

### Raw Reviewer Response (verbatim)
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

---

## Round 2 — Score: 5/10

### Raw Reviewer Response (verbatim)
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

---

## Round 3 — Score: 5/10

### Raw Reviewer Response (verbatim)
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

---

## Run 3 (2026-12-19)
Full verbatim memory for this run: review-stage/REVIEWER_MEMORY_run03.md. Scores 5, 6, 7; final verdict almost.
