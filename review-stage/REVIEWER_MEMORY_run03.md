# Reviewer Memory (run 3, run_20261219_a4)

## Round 1 — Score: 5/10

### Raw Reviewer Response (verbatim)
Score: 5/10
Verdict: not ready
Weaknesses (ranked):

1. **Gold validity remains the main blocker, with an additional purpose ambiguity outside the reported sensitivity analysis.** The existing five-item exclusion and fourteen-item relabelling analyses are useful and correctly reported. However, the label check maps DBT’s prohibition on “personal gain” to every `trading_decision`; those are not equivalent without specifying whose trade and whose benefit. This affects three DBT purpose items beyond the five contested items already excluded. Because labels come from reference contracts evaluated by the same resolver, reference accuracy establishes consistency, not semantic validity.

   **Minimum fix — re-analysis:** Explicitly define `trading_decision` in the questions, or treat these three items as additionally contested. Rescore existing predictions after excluding all eight contested items, and report DBT publication pairs separately from trading pairs. Release an evidence-to-rule table distinguishing explicit statements, conventions and practical assumptions. Another model’s agreement would not replace independent human validation; retain the provisional-label qualification.

2. **The weekly-window test knowingly fails to distinguish correct and incorrect compilation.** This is a demonstrated evaluation defect, not a hypothetical edge case. Set-2 v1 scores of 1.00 and 0.964 include a template whose compiled dates can be wrong while every relevant cutoff still receives the expected answer. Qwen’s perfect weekly-template scores have the same limitation. Reporting `Acc₄` and disclosing the defect are correct, but leaving the defective questions in headline accuracy weakens the benchmark contribution.

   **Minimum fix — needs experiment, zero new LLM calls:** Add diagnostic cutoffs to the existing weekly documents and evaluate the cached contracts. Include Thursday noon for the Wednesday-registration example, plus cutoffs before, inside and after the intended Friday batch window. Reuse each document’s cached direct answer only for its original questions; for the added questions, report a separate compiler diagnostic rather than inventing a direct comparison. Label this a post hoc repair and retain the original frozen-test results separately.

3. **The compilation advantage lacks a competitive decomposed direct-answer control.** The reported numerical advantage is real: set-2 v1 reaches 106–110/110 against 56/110, and transfer v1 reaches 72–73/95 against 47/95. But the current comparison bundles document extraction, explicit representation and deterministic temporal reasoning. It does not establish which component helps. Qwen answering every synthetic question unresolved makes its direct baseline particularly uninformative.

   **Minimum fix — needs experiment:** Freeze one additional direct-answer prompt that explicitly asks for accessibility, permission and validation separately, with evidence and bounds, before producing the final three-valued answer. Give it the same documents, conventions and assumptions. Run one gpt-6-luna pass on all 95 transfer questions, capped at 95 calls. Compare accuracy, false-safe rate and pair accuracy against the existing compiler runs. Until then, describe the result as an advantage over the tested direct prompt.

4. **The effective evidence base is much smaller than 592 questions suggests.** The synthetic tests contain five templates each, and transfer contains four providers with repeated date variants. Record-level bootstrapping does not capture uncertainty across documentation policies shared by those records. The paper appropriately avoids significance claims for synthetic templates, but transfer intervals can still appear stronger than their generalisation supports.

   **Minimum fix — re-analysis:** Report provider-macro accuracy, provider-macro gains and the range obtained by omitting each transfer provider. Put the existing provider breakdown beside the aggregate result. Describe record-bootstrap intervals explicitly as conditional on these four providers. No additional providers are necessary for a narrowly framed diagnostic paper.

5. **Several statements need numerical or scope corrections.**
   
   - “Under strict labels no system clearly beats the route-agnostic contract (0.61)” is false across the complete evaluation: Qwen v1 scores 71/95 = 0.747 versus 58/95 = 0.611. Restrict that sentence to gpt-6-luna.
   - The abstract’s “without a single false-safe answer” needs an explicit synthetic-test qualifier; transfer v1 has two practical false-safe answers in one run and fourteen strict false-safe answers in each run.
   - The data card says paired items change one field, whereas the paper explicitly identifies pilot pairs changing route, recipient and purpose together. Correct the data card.
   
   **Minimum fix:** Edit these statements. The main tables otherwise agree with the supplied results; the 592-item total, 35/55 pilot figure, transfer pair counts and reported sensitivity percentages check out. The acknowledged failure of route/purpose conditioning is supported and should remain central.

Memory update: Preserve the null-contract control, second-model results and candid negative findings; they strengthen the paper. Next round should check the additional DBT purpose sensitivity, cached-contract weekly-window repair, decomposed direct baseline and provider-level robustness. Do not request another model family or repeat already completed sensitivity analyses.
---

## Round 2 — Score: 6/10

### Raw Reviewer Response (verbatim)
Score: 6/10
Verdict: almost
Weaknesses (ranked):

1. **The stronger direct baseline still does not implement the same task semantics as the compiler.** `QA_DECOMPOSED` introduces a validity test asking whether the record is “not yet published or not yet issued.” This can incorrectly disqualify precisely the pre-release access the benchmark intends to recognise. The resolver checks validation only when explicitly requested; publication is not an unconditional validity requirement. Moreover, neither direct prompt nor `ASSUMPTION_BLOCK` states all three modelling conventions, particularly permissive default permission and usual release times as lower bounds. Thus “same inputs” does not establish an equivalent decision procedure. The new baseline’s numerical results are correctly reported—63/95 strict, 46/95 practical, two false-safes each—but its design leaves the compilation comparison confounded.

   **Minimum fix — needs experiment:** Freeze a corrected decomposed prompt explicitly stating the three conventions and defining validity as completion of an explicitly required validation step; absent such a requirement, validity is YES. State explicitly that lack of public publication does not invalidate authorised pre-release use. Run one gpt-6-luna pass on the 95 transfer items, capped at 95 calls. Report accuracy, false-safe rate and pair accuracy beside T4. Until then, qualify the advantage as being over the tested prompts.

2. **The additional label sensitivity is genuine, but the released label audit still presents contested interpretations as established rules.** The eight-item exclusion is correctly implemented and supports the paper’s claim: practical v1 scores are 66/87 and 70/87, versus 56/87 for route-agnostic and 43/87 for original direct QA. Separating DBT publication from trading also confirms the compiler failure: zero of three for each; direct QA gets two and one, respectively. These concerns were addressed analytically.

   However, `LABEL_CHECK.md` still equates blocked communications with prohibited trading and personal gain with every trading decision, without marking those mappings as interpretations. Its strict definition omits the usual-time convention. The data card still says **two** transfer readings exceed the text, while the paper identifies **three**, and points readers to the older analysis script. The requested evidence-to-rule distinction has therefore not reached the annotation artifacts.

   **Minimum fix — documentation and re-analysis:** Update the label check and data card to distinguish explicit evidence, modelling conventions and contested interpretations for each affected rule. Identify all eight items consistently and link the new robustness analysis. Present the 87-item result as the interpretation-reduced comparison alongside the provisional 95-item result. No additional model or human annotation is required for this fix.

3. **The synthetic compilation advantage has not been checked against the stronger direct control.** The requested transfer experiment was completed, and its strict result materially changes the story. Yet the abstract and introduction still use the synthetic result to support a broader compilation advantage, although set 2 retains only the original direct prompt. The transfer outcome demonstrates that decomposition can substantially change accuracy; it cannot establish what happens on the four synthetic templates.

   **Minimum fix — needs experiment, or narrow the claim:** Run the corrected prompt from weakness 1 on the 92 set-2 items outside the weekly template, capped at 92 calls, with accuracy and flip-pair accuracy. Alternatively, explicitly restrict synthetic comparisons throughout to the original direct prompt and avoid attributing the margin specifically to compilation.

4. **Several remaining statements overstate what the verified numbers establish.** The weekly diagnostic is a real repair: the code uses cached contracts, introduces the requested distinguishing cutoffs and makes no invented direct-answer comparison. Its 4/20 accuracy and false-safe counts are correct. However, 12 and 10 false-safes are not all certifications *before* the batch: four in each run occur inside the Friday window, where gold is unresolved. Certifications strictly before the window number eight and six. Also, the abstract’s statement that decomposed direct QA “does best” under strict labels needs a gpt-6-luna qualifier: Qwen v1 scores 71/95, exceeding its 63/95.

   **Minimum fix — editing only:** Describe the diagnostic as premature or unsupported certification, separating before-window errors from within-window errors. Qualify the strict direct-baseline ranking by model. The provider-macro and leave-one-provider-out claims check out; no further provider experiment is needed.

Memory update: Round 1’s eight-item sensitivity, DBT purpose breakdown, cached weekly diagnostic, transfer decomposed baseline and provider robustness were substantively completed. Preserve those analyses and the candid negative findings. Remaining priorities are equivalent semantics for the decomposed baseline, consistent annotation artifacts, and appropriately scoped synthetic comparisons. Do not request another model family, repeat completed sensitivity analyses or treat provisional single-annotator labels as independently validated.
---

## Round 3 — Score: 7/10

### Raw Reviewer Response (verbatim)
Score: 7/10
Verdict: almost
Weaknesses (ranked):

1. **The corrected direct baseline changes the strict diagnostic story more than the paper acknowledges.** T5 gets **14/26 strict route/purpose pairs correct**, versus T4’s 7/26, original direct QA’s 11/26, and at most 3/26 for any compiler run under strict labels. Its same-answer rate on gold-differing strict pairs is also much lower: 7/22, versus 14–19/22 for gpt-6-luna v1. These results matter for a benchmark whose central contribution is diagnosing conditioning. Reporting only practical pair accuracy in the main table obscures the corrected baseline’s strongest result. The conclusion that compilers condition poorly is supported; the broader narrative about direct reasoning needs this counterpoint.

   **Minimum fix — re-analysis, no new calls:** Add strict pair accuracy beside practical pair accuracy for all transfer systems. Break T5’s strict pairs down into route, trading and publication using its existing predictions. State that corrected decomposed QA substantially improves strict pair correctness despite poor overall accuracy and practical performance. Do not infer its purpose-specific counts from the aggregate.

2. **QA_DECOMPOSED_V2 still contains an internally inconsistent validity instruction.** It asks whether a required validation step “remain[ed] incomplete,” for which YES ordinarily indicates invalidity, but then combines YES as successful validity and instructs YES when no step exists. The intended semantics are clear elsewhere, but this sentence reverses the predicate’s polarity. This is a real prompt defect, although the supplied artifacts do not establish that it caused any reported error.

   **Minimum fix — inspect existing responses first; no immediate experiment required:** Change the question to “Was every explicitly required validation or approval step complete by the cutoff?” Audit the cached T5/T6 validity fields and quoted reasons for this polarity confusion. If these items require no validation and the responses consistently use YES, document that finding and retain the runs with their actual frozen prompt. **Needs experiment only if the audit finds consequential confusion:** rerun the affected items with the corrected sentence, capped at the number affected; retain the original results separately.

3. **Several headline comparisons still identify the wrong system or comparison scope.**

   - The abstract attributes **0.79–1.00** to the “revised compiler (v1).” That range combines v0 and v1; v1 itself scores **106–110/110 = 0.964–1.00**.
   - The introduction says the practical transfer advantage survives against “two direct-answer prompts”; three are now evaluated.
   - Saying that the synthetic margin persists “even with a prompt that decomposes the question” needs the explicit **92-item, four-template** scope. T6 does not evaluate the weekly template or set 1.
   - The best strict gpt-6-luna result remains T4, whose validity semantics were previously identified as mismatched. Its numerical ranking is correct, but it should be described as the first, semantically imperfect decomposed prompt.

   **Minimum fix — editing only:** Correct these descriptions and give the corrected synthetic comparison prominently: **65/92 direct v2, 81–85/92 v0, 92/92 v1**. These numbers are internally consistent with Acc₄ and the full-set results.

The previous substantive requests were genuinely addressed. T5 reports **50/95 strict, 45/95 practical, two and twenty false-safes**, respectively, matching the paper. T6’s template counts sum to **65/92**, and its **15/20 flip pairs** match the reported 0.75. The annotation artifacts now explicitly classify the eight interpreted items and fourteen convention-based negatives; the data card is corrected. The weekly diagnostic correctly separates **6–8 before-window** false-safes from **four within-window** false-safes. The eight-item sensitivity and provider robustness remain supported. Per-document T6 win counts cannot be independently reconstructed from the pasted aggregate files, but nothing supplied contradicts them.

Memory update: Equivalent-semantics transfer and synthetic controls were run within their caps; do not request another wholesale baseline run, model family, provider experiment or repeated sensitivity analysis. Remaining work is to report T5’s strong strict pair result, audit the validity-predicate polarity using cached responses, and correct headline comparison scopes. Preserve the provisional-label qualification and the candid compiler failures. No additional critical experimental blocker is established by the supplied artifacts.
---
