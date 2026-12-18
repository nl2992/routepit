# Paper outline and open items (skeleton v0, 2026-12-18)

Draft: `paper/main.tex` (compiles to 4 pages with `latexmk -pdf main.tex`). Prose written plainly; a humanizer pass is still due before any external review.

## Story
1. Concrete failure: one filing, one acceptance stamp, five routes with different availability (SEC FAQ / API docs / PDS page).
2. Availability is a relation (record, route, recipient, purpose, time); its meaning lives in documentation.
3. Contracts with evidence states + three-valued resolution.
4. Benchmark of paired questions; strict vs practical labels.
5. Findings (to fill): route-blind gates fail on swaps by construction; route-aware contracts fix it; whether an LLM compiler is needed is decided on unseen documentation (D-009).

## \pending items in main.tex
- Abstract headline results.
- Related work: semantic parsing to executable specs, documentation-grounded IE, abstention. Only VERIFIED or audited citations.
- Figure 1 (figures4papers style via ../shared/figstyle.py; look at the Misc schematics first).
- Full benchmark size/splits; annotation agreement.
- Results tables from `experiments/baselines/*.json`.

## Citation status
All arXiv/agency entries verified (NOVELTY_DOSSIER.md). `croushore2001realtime` and `snodgrass1999developing` are from memory: run /citation-audit before submission.
