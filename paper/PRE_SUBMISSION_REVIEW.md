# Pre-submission review: RoutePIT (ACL/EMNLP long paper)

Date: 2026-12-18. Reviewer: Claude (in-session; no external reviewer call used). Paradigm: STEM / benchmark + method. Venue fit: ACL/EMNLP (semantic compilation of documentation, QA comparison) fits the main-track scope.

Retrieval checks: related work was verified online this session (tracker 15); no further novelty search run in this review.

## Summary
- CRITICAL: 0
- MAJOR: 8
- MINOR: 7
- Top three fixes: (1) put the perturbation results in a table and give held-out and v1 their own subsections; (2) state the main findings in the Introduction and align the contributions with them; (3) fix the publication-clock lower bound in §3, which contradicts the BEA pre-release example.

## Dimension 1: Macro logic
| # | Finding | Severity | Suggested fix | Status |
|---|---|---|---|---|
| 1 | Introduction ends at "We frame this as a semantic compilation problem" and goes straight to Contributions; the null-contract result and the perturbation result, the paper's two main findings, are never previewed. | MAJOR | Add a findings paragraph before Contributions. | fixed |
| 2 | Contribution (2) says "a benchmark of paired questions built from real filings, releases and vintages", but 230 of 497 items are fictional-provider perturbation pairs, which carry the main result. Contribution (3) omits the null-contract control and the perturbation test. | MAJOR | Rewrite (2) and (3) to name the four splits, the control and the perturbation test. | fixed |
| 3 | §3: "no route serves a record before its source publishes it" contradicts §1's BEA pre-release access "no earlier than 30 minutes before publication". | MAJOR | Restrict the bound to public routes; pre-release routes take their documented window. | fixed |
| 4 | All perturbation, held-out and v1 numbers are inline in two dense paragraphs; the held-out paragraph sits under "Documentation perturbations" although held-out documents are not perturbations. | MAJOR | Add Table 2 (perturbation sets) and split into subsections. | fixed |
| 5 | "All LLM systems use one small model at low reasoning effort": model unnamed, so not reproducible. | MAJOR | Name the model, effort, repeats and caching. | fixed |
| 6 | v1 was designed after reading set-1 errors, and set 2 was written by the same authors who knew what v1 can express. Partly disclosed ("written after the last change to any system"), but the knowledge risk is not stated. | MAJOR | One sentence in §6 and Limitations. | fixed |
| 7 | Scale: pilot 30 base cases, documentation-dependent subsets of 19 (pilot) and 10 (held-out) items. Reviewers will call the real-document evidence thin. | MAJOR | Already stated ("for direction only"); D-022 chose not to grow. Accept, keep stated in Limitations. | stated, not fixed |
| 8 | Single annotator; AGENTS.md asks for two annotators plus adjudication on the test split. User deferred this (D-024). | MAJOR | Keep the explicit Limitations statement; restore agreement if a second annotator is found. | deferred by user |
| 9 | No Conclusion section. | MINOR | Add three sentences. | fixed |

## Dimension 2: Writing details
| # | Finding | Severity | Suggested fix | Status |
|---|---|---|---|---|
| 1 | Abstract repeats itself: "In each pair, changing only the route, recipient or purpose can change the correct answer." followed by "Changing only the route, recipient or purpose changes the correct answer in 64%...". | MINOR | Drop the first sentence. | fixed |
| 2 | "its false-safe rate rises above zero" is vague. | MINOR | Give the numbers (pilot practical 0.03, held-out strict 0.16). | fixed |

## Dimension 3: English grammar
| # | Finding | Severity | Suggested fix | Status |
|---|---|---|---|---|
| 1 | "many open-domain questions change answer with when or where they are asked" (article/determiner rule). | MINOR | "change their answer depending on when or where". | fixed |
| 2 | "The set has 120 items, 24 pairs where the changed fact flips the answer and 30 paraphrase pairs" (list apposition reads as 120 = 24 + 30). | MINOR | "120 items, with 24 flip pairs and 30 paraphrase pairs". | fixed |

## Dimension 4: LaTeX format
| # | Finding | Severity | Suggested fix | Status |
|---|---|---|---|---|
| 1 | "0.68 vs 0.57" vs "0.79--1.00 vs.\ 0.51": inconsistent abbreviation. | MINOR | Use `vs.\ ` throughout. | fixed |
| 2 | `\pending` macro and skeleton comment still defined though unused. | MINOR | Remove before submission. | fixed |
| 3 | Length 6 pages of an 8-page limit. After fixes: Table 2 scaled to column width, xurl added for two overflowing bibliography URLs; 0 overfull boxes. Citations use `\citep`/`\citet` consistently. | none | — | ok |

## Dimension 5: Figure quality
| # | Finding | Severity | Suggested fix | Status |
|---|---|---|---|---|
| 1 | Figure 1 is vector PDF with embedded fonts (Arial, pdffonts checked); caption self-contained and states the finding. | none | — | ok |

## Banned-vocabulary and em-dash scan
Full scan of main.tex (not sampled). Em-dashes: 0. Banned words: "yet" once (line 141, "We have not yet measured agreement"): removed.

## Final score
7/10 before fixes (0 CRITICAL, 8 MAJOR). After fixes: 0 CRITICAL, 2 MAJOR left (scale, single annotator), both stated as limitations.

## Submission recommendation
Needs 1–2 days more work: mainly a second annotator if one can be found, and a read-through of the restructured Results.
