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
