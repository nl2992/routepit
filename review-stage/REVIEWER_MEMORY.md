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
