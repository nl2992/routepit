# RoutePIT: Opus actor-critic review (2 rounds), 2026-12-22

Reviewer stance: ARIS auto-review-loop "Medium" reviewer (senior reviewer, assume broken somewhere, verify against raw files, SCOPE LIMITS: no speculative machinery, no manufactured findings). Read-only review. Inputs read: `paper/main.tex`, `paper/sections_v2/{method_v2,results,stat_checks,theory}.tex`, rendered `paper/main.pdf` (pdftotext), raw `experiments/**/results*.json`, plus the prediction files and `benchmarks/transfer/cases.jsonl` for one zero-call rescoring check. No executor summaries, decision log or review-stage files were read. No model calls, no experiments, no edits other than this file.

Page facts used for the length constraint: in the compiled PDF, Discussion ends on page 8 and Limitations starts on page 9. Limitations does not count toward the 8 pages, so Limitations edits are free. Abstract, Sections 1 to 8 are not.

---

## Round 1: CRITIC

### Scores
- Overall (ACL main, 1-10): **5**
- ACL soundness (1-5): **3** (claims are mostly disclosed honestly, but several headline sentences attribute numbers to the wrong arm or omit counter-evidence that sits in the authors' own result files)
- ACL excitement (1-5): **2.5** (a clear, useful problem statement and a careful negative-result culture; the method is prompt plus JSON schema plus rule checker, the benchmark is small, and the best model's contracts are only level with its direct answers)
- Verdict: **almost** (submittable after text fixes; acceptance odds at main are borderline, Findings is the realistic target unless RoutePIT-Hard exists)

### Spot-check of numbers (abstract, intro, results) against raw files

| # | Claim in paper | Paper value | File and key | Raw value | Status |
|---|---|---|---|---|---|
| 1 | Scalar gate, transfer, strict acc / FS | 0.45 / 0.34 | `transfer/results_transfer_base.json` systems.scalar.strict | 0.4526 / 0.3368 | OK |
| 2 | Scalar gate, practical acc / FS | 0.66 / 0.13 | same, .practical | 0.6632 / 0.1263 | OK |
| 3 | Route-agnostic contract strict acc / FS | 0.60 / 0.13 | same, systems.route_agnostic.strict | 0.600 / 0.1263 | OK |
| 4 | deepseek-flash v2 no verifier, strict / practical | 0.84-0.88 / 0.76-0.86 | `v2/results_b7_specs_v21_deepseek-flash.json` transfer/r0,r1 strict:none, practical:none | 0.842, 0.884 / 0.758, 0.863 | OK |
| 5 | deepseek-flash v2 + repair, strict / practical, pairs | 0.78-0.82 / 0.69-0.80, 12 / 10-12 | same, :repair | 0.779, 0.821 / 0.695, 0.800; 12/26, 10-12/26 | OK |
| 6 | deepseek-flash direct + docs, strict / practical / practical FS | 0.80 / 0.85 / 0.04 | `transfer/results_transfer_llm_qa_docs_deepseek-flash.json` resolution | **0.758 / 0.832 / 0.042** | STALE FILE. Rescoring `preds_transfer_llm_qa_docs_deepseek-flash.json` against current `benchmarks/transfer/cases.jsonl` gives 0.800 / 0.853 / 0.042, matching the paper. The results JSON (dated 2026-12-19) holds pre-adjudication scores. |
| 7 | Direct practical FS for gpt-6-luna / deepseek-flash / gemma3:12b | 11% / 4% / 62% | rescored preds (luna, ds, gemma) | 0.105 / 0.042 / 0.621 | OK (luna and gemma results JSONs are also stale: 0.537/0.495 and 0.537/0.368 vs paper 0.59/0.55 and 0.48/0.37; rescoring preds reproduces the paper) |
| 8 | Paired gains over direct, strict and practical | 0.04 [-0.09, 0.16], 0.08 [-0.02, 0.19]; -0.09, 0.01 | `v2/results_e1_paired_bootstrap.json` "deepseek v2.1 none r0/r1" | 0.042 [-0.086, 0.163], 0.084 [-0.021, 0.186]; -0.095 [-0.278, 0.058], 0.011 | OK |
| 9 | Pairs 18/26 strict, 16-18 practical, purpose 6/12; direct 16 and 17, purpose 7 | as stated | `v2/results_e1_pairs.json` | 18/26, 16/26 and 18/26, 6/12; direct 16/26, 17/26, 7/12 | OK |
| 10 | Compile call 8,057 tokens, direct question 5,360, pass = 0.13, payoff 1.5 | as stated | `v2/results_d3_deepseek_tokens.json` | 128,914/16 = 8,057; 503,849/94 = 5,360; 64,457/(95x5,360) = 0.127; 8,057/5,360 = 1.50 | OK |
| 11 | Docs-first direct: 80 / 86 of 95, 2 strict FS, 77% cached, 2,350-2,750, payoff 3-3.4 | as stated | `v2/results_p13b_docs_first_qa.json` | 80 / 86, FS 2 strict and **0 practical**, 2,594/3,349 = 0.775; 755+259+1,339 = 2,353, 755+649+1,339 = 2,743 | OK |
| 12 | Stale contract 28-40 FS in about 300 pairs; recompile about 2,450 tokens | as stated | `v2/results_p24_recompile.json` | stale_false_safe 28, 40, 38, 38 over n = 300 and 276; 2,511 and 2,431 tokens/version | OK |
| 13 | Monotonicity: direct backward on 3/14 strict, 2/14 practical; contracts none; 0.14-0.19 ms | as stated | `v2/results_t3b_dense_grid.json` | non_monotone 3 and 2; compiler 0; 0.139-0.193 ms | OK |
| 14 | Uncached direct answer 10.9 s (133 answers) | 10.9 s | same, direct_wall_s | 10.7 s, n = 135 | EXPLAINED. `raw_t3b_grid_deepseek-flash.json` has 135 timed entries; dropping the 2 sub-second cache reads gives 133 at 10.86 s. The JSON summary includes the cache reads. |
| 15 | Replay grid: direct agree 118/126 strict, contracts 110-114 | as stated | `v2/results_p14_replay.json` strict | 118; 110, 114 | NUMBERS OK, but the same block reports **early_inclusion = 6** for every deepseek-flash contract arm (AVAILABLE where the reference is not; reference has 0 strict AVAILABLE points) against 0 for direct answers, and practical agreement 123 (direct) vs 100-120 (contracts). Neither is in the paper. |
| 16 | Mutation: inflated modality 24/24 | 24/24 | `v2/results_rp1_mutation.json` M3_modality | 24/24 | OK |
| 17 | Mutation: "flipped policy effect (4 of 4)" | 4/4 | same, M6_polarity | 4/4, but path `routes[0].possession`, finding `inverted_window`; `rp1_mutation.py` lines 64-72 swap possession bounds/modality | **MISMATCH (description)**: this is an inverted possession window, not a flipped policy effect |
| 18 | Mutation: unit error 0/12, "leaving 8 false-safe answers in every verifier mode" | 8 | same, M2_unit answers | none 16; reject, repair, repair_core 8 | PARTIAL: true for the three checking modes, false for the "none" arm the paper itself calls a verifier arm |
| 19 | Mutation: clean reference contracts flagged | not reported | same, clean_false_rejection | reject 20/28, repair 20/28, repair_core 8/28 | OMITTED |
| 20 | Oracle: earlier gpt-6-luna contracts with reference timing 0.85-0.88; reference 0.95; policies fix 6-12/12 purpose pairs | as stated | `v2/results_b6b_transfer_oracle.json` | goldT+predP 0.884, 0.884, 0.853; gold 0.947; predT+goldP purpose 6/12, 12/12 | OK, but for v2 see `v2/results_o1_oracles_v2.json`: deepseek-flash reference timing 0.884/0.884, reference policies 0.905/0.947 strict. For the best v2 compiler, policies are the larger remaining error. |
| 21 | Scope-wording rules cost deepseek-flash 6 of 95 items, purpose pairs 6 to 0 | as stated | b7 deepseek none vs repair; `v2/results_s1_salvage.json` | 0.842 to 0.779, 0.884 to 0.821, 0.758 to 0.695, 0.863 to 0.800; 6/12 to 0/12 | OK |
| 22 | Weekly diagnostic, deepseek-flash 20/20 both runs | 20/20 | b7 deepseek perturb2/r0,r1 weekly_diagnostic | 20/20, FS 0, all arms | OK |
| 23 | Table 2 deepseek-flash: set 1 0.73-0.90, set 2 0.91-0.95, + repair 0.85-0.89, modality 1.00 | as stated | b7 deepseek perturb, perturb2, modality | 0.733, 0.900; 0.945, 0.909; 0.891, 0.855; 1.0 | OK |
| 24 | Zero FS in 95 bounds rate below 3.1% (19% with 14 clusters) | 3.1% / 19% | arithmetic | 1-0.05^(1/95) = 3.1%; 1-0.05^(1/14) = 19.3% | OK |

Summary: no number in the abstract, intro or results tables is wrong against the current labels. One text-evidence mismatch (row 17), one partial (row 18), two omissions of unfavourable evidence from files the paper cites (rows 15, 19), stale direct-answer result JSONs that do not reproduce the tables without rescoring (rows 6, 7), and one oracle claim that holds only for the earlier compilers (row 20).

### Ranked weaknesses with minimum fix

**W1 (critical, text). The headline mixes two arms.** "Verified contracts ... make no false-safe call" is paired with 0.84-0.88, which is the no-verifier arm. Verified (repair) deepseek-flash contracts score 0.78-0.82 strict and 0.69-0.80 practical, with 12/26 strict pairs and 0/12 purpose pairs; their gain over direct answers is -0.02/+0.02 strict and -0.16/-0.05 practical (`results_e1_paired_bootstrap.json`, "deepseek v2.1 full"). The Discussion's "they beat a one-timestamp gate by 0.39-0.43" refers back to "verified contracts"; with repair the margin is 0.33-0.37. deepseek-flash has zero false-safe calls on the transfer split with or without the verifier, so the honest sentence is easy to write. Minimum fix: name the arm wherever 0.84-0.88 appears (main.tex:27, 62, 156; results.tex:7).

**W2 (major, text). "Unseen" does not hold for v2.** Finding 1 ("on unseen real documentation") and the 7.1 title ("Generalisation to unseen documentation") contradict Section 5, which says v2 was designed after seeing errors on all six splits. The transfer split is unseen only for v0/v1 and the provider selection. Minimum fix: reword to "real documentation collected after the earlier compilers were frozen" or "new providers".

**W3 (major, text). The dense-grid replay omits contract early inclusions.** The paper reports only strict agreement (118 vs 110-114). The same file shows deepseek-flash contracts answering AVAILABLE at 6 strict grid points where the author reference never does, against 0 for direct answers, and practical agreement 123 vs 100-120. The reference is the author's interpolation, not gold, but the paper already uses it as the yardstick, so reporting only the favourable column is selective. Minimum fix: one clause in 7.4.

**W4 (major, text). "Timing is most of the gap" and "timing explains most remaining error" are evidenced only for the earlier compilers.** The cited oracle is `b6b` (gpt-6-luna v0/v1). For v2 (`results_o1_oracles_v2.json`): deepseek-flash gains +0.00 to +0.04 from reference timing and +0.06 from reference policies; gemma3:12b gains about +0.2 from timing; gpt-6-luna is split. Minimum fix: retitle and add one v2 clause citing o1.

**W5 (major, reframing). The "open problem" claim rests on contested labels.** 7.2 concedes that all 12 purpose denials rest on quotes naming no purpose, and that relabelling them the format's way leaves no purpose pair with differing gold. The abstract, intro and Discussion state "purpose-scoped embargoes are the open problem" without that caveat. Labels must stay human-made (constraint respected): keep them, but say the problem is partly how purpose-silent embargo wording should be labelled.

**W6 (moderate, text). Label regimes are mixed in the safety headline.** "Up to 62%" and "4-62%" are practical-label rates, set beside strict accuracy. Under strict labels deepseek-flash's direct answers have 0 false-safe calls. Minimum fix: add "under practical labels" once in the abstract and intro.

**W7 (moderate, text). Cost claim picks the favourable baseline.** "At an eighth of the tokens" is against uncached direct answers; the paper's own cached documentation-first prompt makes a compile pass about a quarter, payoff after 3-3.4 questions. That same prompt scores 86/95 practical (0.91, above every contract run) with 0 practical false-safe calls. Minimum fix: "an eighth to a quarter" in the abstract; in 7.4 say the documentation-first prompt has 0 practical false-safe calls.

**W8 (moderate, text). "Match"/"level" wording.** With 14 records the practical interval runs to -0.28. "Level" is fair; "match" and "as accurate as" overstate. Minimum fix: use "level with" or "not distinguishable from" consistently.

**W9 (moderate, text; free page). Verifier description in Limitations.** "flipped policy effect (4 of 4)" is an inverted possession window (row 17). "8 false-safe answers in every verifier mode" is 16 in the no-verifier arm (row 18). The verifier flags 20 of 28 clean reference contracts in reject/repair (8 with scope-wording rules off), which directly supports Finding 3 and is not reported (row 19).

**W10 (moderate, release). Stale raw result files.** `transfer/results_transfer_llm_qa_docs{,_deepseek-flash,_gemma3-12b}.json` hold pre-adjudication scores; Table 1's direct rows are reproducible only by rescoring the prediction files (done here, zero calls; matches). Minimum fix: regenerate those result JSONs with the existing scorer against current labels (zero model calls), and make `t3b_dense_grid.py` exclude cache reads from `direct_wall_s` or report n = 133 in the paper consistently. This is analysis of existing outputs, not a new experiment.

**W11 (minor, text).** 7.3 "No v2 contract set makes a false-safe call except gemma3:12b's first run without the verifier" is true only on the transfer split (the pilot appendix reports 20 strict FS for that run; Table 2 caption reports synthetic FS). Appendix I says "five splits"; there are six. Body says "14 records" for transfer; `cases.jsonl` marks them `origin: synthetic` (record IDs such as FR-SYN-001); Appendix G.4 says so, the body does not.

**Needs new data or experiments (not fixable by text):**
- N1. No locked test: every number is development; v2 was designed on all six splits; RoutePIT-Hard is specified but unbuilt. This caps soundness.
- N2. Scale: transfer split is 14 records, 4 providers, 95 items, 4 strict AVAILABLE golds; intervals describe these providers only.
- N3. Annotation: main split labels have one full annotator, second annotator on 119 items (kappa 0.65 strict), adjudicator saw current labels for 15 extra items.
- N4. Model breadth: three small-to-medium families, two runs each; no frontier model compile.

---

## Round 1: ACTOR (authors' response)

**W1. Accept.** Text:
- main.tex:27 current: "With deepseek-flash, contracts reach 0.84--0.88 strict accuracy against 0.45 for a one-timestamp gate, and match the accuracy of direct answers at an eighth of the tokens."
  proposed: "With deepseek-flash, contracts reach 0.84--0.88 strict accuracy unverified (0.78--0.82 verified) against 0.45 for a one-timestamp gate, level with direct answers at an eighth to a quarter of the tokens." (29 -> 31 words; also covers W7, W8)
- main.tex:62 current: "deepseek-flash contracts score 0.84--0.88 strict against 0.45 for the scalar gate and are level with its direct answers (0.80 strict, 0.85 practical)."
  proposed: "deepseek-flash contracts score 0.84--0.88 strict without the verifier and 0.78--0.82 with it, against 0.45 for the scalar gate, level with its direct answers (0.80 strict, 0.85 practical)." (24 -> 30 words)
- main.tex:156 current: "Verified contracts gave no false-safe call on four new providers with three model families, against up to 62\% for direct answers; with deepseek-flash they beat a one-timestamp gate by 0.39--0.43 strict accuracy and matched the accuracy of direct answers."
  proposed: "Verified contracts gave no false-safe call on four new providers with three model families, against up to 62\% for direct answers under practical labels; deepseek-flash contracts beat a one-timestamp gate by 0.33--0.43 strict accuracy and were level with direct answers." (39 -> 39 words; also covers W6, W8)
- results.tex:7 handled under W2.
Rebuttal component: we keep the verifier in the title and the method. It is what removes gemma3:12b's false-safe calls (transfer 4 strict, pilot 20 strict) and gpt-6-luna's guarantee errors, and both verifier arms are registered for the locked test. The weakness is attribution, not the design.

**W2. Accept.**
- results.tex:7 current: "\textbf{Finding 1:} on unseen real documentation, verified contracts make no false-safe call with any model; with deepseek-flash they beat a one-timestamp gate by about 0.4 and are as accurate as the same model's direct answers."
  proposed: "\textbf{Finding 1:} on new providers' real documentation, verified contracts make no false-safe call with any model; deepseek-flash contracts beat a one-timestamp gate by 0.33--0.43 and are level with the same model's direct answers." (36 -> 34 words)
- 7.1 title current: "Experiment 1: Generalisation to unseen documentation" proposed: "Experiment 1: Generalisation to new providers" (6 -> 6 words)

**W3. Accept.**
- results.tex:97 current: "On that grid, scored against our reference contracts (the author's reading between labelled cutoffs), direct answers agree with the reference at 118 of 126 strict points and the contracts at 110--114 (\path|experiments/v2/results_p14_replay.json|)."
  proposed: "Scored on that grid against our reference contracts (the author's reading between labelled cutoffs), direct answers agree at 118 of 126 strict points and the contracts at 110--114, which answer \textsc{available} at 6 points where the reference does not (direct answers 0; \path|experiments/v2/results_p14_replay.json|)." (33 -> 43 words)
- Offset in the same paragraph, current: "its contracts on none, and a contract resolves in 0.2\,ms against 10.9\,s per uncached direct answer (Appendix~\ref{app:theory})." proposed: "its contracts on none (Appendix~\ref{app:theory})." (-15 words; the timing is already in Appendix E)

**W4. Accept.**
- results.tex:80 current: "\paragraph{Timing is most of the gap.} Replacing a compiled contract's timing by the reference timing while keeping its policies raises gpt-6-luna's earlier contracts to 0.85--0.88 on the transfer split under both label regimes (the reference contracts, written before adjudication, score 0.95); replacing the policies instead changes accuracy little but fixes 6 to 12 of the 12 purpose pairs, depending on the run (output: \path|experiments/v2/results_b6b_transfer_oracle.json|)."
  proposed: "\paragraph{Where the gap is.} Replacing a compiled contract's timing by the reference timing while keeping its policies raises gpt-6-luna's earlier contracts to 0.85--0.88 on the transfer split under both label regimes; replacing the policies instead changes accuracy little but fixes 6 to 12 of the 12 purpose pairs (\path|experiments/v2/results_b6b_transfer_oracle.json|). For v2, reference timing helps gemma3:12b most (to 0.82 strict) and reference policies help deepseek-flash most (to 0.91--0.95; \path|experiments/v2/results_o1_oracles_v2.json|)." (net about +12 words)
- results.tex Finding 2 current: "timing explains most remaining error; purpose-scoped embargoes are unsolved." proposed: "timing and policy scope explain the remaining error; purpose-scoped embargoes are unsolved." (+2 words)

**W5. Partial accept, partial rebuttal.** Rebuttal: the labels follow the written rule that a duty to keep statistics "under embargo" before release denies use, and the independent second annotator also denied permission on all 12. They are human labels and we will not replace them. Accept a caveat in the abstract and Discussion:
- main.tex:28 current: "Our benchmark, RoutePIT, isolates purpose-scoped embargoes as the open problem."
  proposed: "Our benchmark, RoutePIT, isolates purpose-scoped embargoes, including how to read purpose-silent ones, as the open problem." (11 -> 16 words)
- main.tex:156 current: "Purpose-scoped embargoes are the open problem." proposed: "Purpose-scoped embargoes, and how purpose-silent ones should be read, are the open problem." (6 -> 13 words)

**W6. Accept.** Covered by the main.tex:156 edit above, plus main.tex:26 current: "while direct answers from the same models do on up to 62\%." proposed: "while direct answers from the same models do on up to 62\% under practical labels." (+3 words)

**W7. Accept.** Abstract covered under W1. 7.4 current: "(one run after the freeze: 80 strict and 86 practical of 95 correct, 2 strict false-safe)" proposed: "(one run after the freeze: 80 strict and 86 practical of 95 correct, 2 strict and no practical false-safe)" (+3 words).

**W8. Accept.** Covered by the W1/W2 edits ("level with" everywhere; "match" and "as accurate as" removed).

**W9. Accept (Limitations, page 9, free).**
- main.tex:160 current: "it caught every inflated modality (24 of 24) and flipped policy effect (4 of 4), but no shifted time (0 of 28) or hour-for-minute unit error (0 of 12, leaving 8 false-safe answers in every verifier mode), and no deleted possession quote (0 of 28), since quote checks skip an empty evidence list."
  proposed: "it caught every inflated modality (24 of 24) and inverted possession window (4 of 4), but no shifted time (0 of 28) or hour-for-minute unit error (0 of 12, leaving 8 false-safe answers with checks on and 16 without), and no deleted possession quote (0 of 28), since quote checks skip an empty evidence list; it also flagged 20 of the 28 unmutated contracts (8 with the scope-wording rules off)."

**W10. Accept (release fix, zero calls).** Regenerate `experiments/transfer/results_transfer_llm_qa_docs{,_deepseek-flash,_gemma3-12b}.json` with the existing scorer against current `cases.jsonl` (the rescoring here reproduces 0.800/0.853, 0.589/0.547, 0.484/0.368), and make `direct_wall_s` in `t3b_dense_grid.py` exclude cache reads so the JSON reads 10.86 s, n = 133.

**W11. Accept.**
- results.tex 7.3 current: "No v2 contract set makes a false-safe call except gemma3:12b's first run without the verifier" proposed: "On the transfer split, no v2 contract set makes a false-safe call except gemma3:12b's first run without the verifier" (+4 words)
- Appendix I current: "We release the five splits with labels and evidence spans" proposed: "We release the six splits with labels and evidence spans" (0 words)
- main.tex:127 current: "So was a transfer split of 95 items (14 records, 26 route or purpose pairs)" proposed: "So was a transfer split of 95 items (14 synthetic records, 26 route or purpose pairs)" (+1 word)

**N1-N4. Rebut as already disclosed.** N1: Section 5 and Limitations state development status, in-sample gpt-6-luna rows and the unbuilt RoutePIT-Hard, and the registered arms and pass gates are in Appendix F. N2: Table 4, the 3.1%/19% bounds and the provider-conditional intervals are stated in 6 and 7.3. N3: agreement figures, adjudication procedure and the before-adjudication results (Appendix F) are reported, and adjudication moved labels against our system (pre-adjudication strict gains 0.09 and 0.14 shrank to 0.04 and 0.08). N4: stated in Limitations.

**Length budget for the body (pages 1-8).** Additions: abstract about +9, intro +6, Finding 1 -2, Finding 2 +2, 7.2 oracle +12, 7.3 +4, 7.4 +3 and +10 (W3 net of the 15-word cut), 7.1 title 0, Section 5 +1, Discussion +7. Net about +52 words (roughly 4 to 5 two-column lines). Proposed offset cut in 7.1, current: "For gpt-6-luna, v2 with repair beats its direct answers (strict gain 0.12 [0.01, 0.21], practical 0.14 [0.03, 0.26]) but stays below v1 under practical labels (0.68 against 0.75--0.76); for gemma3:12b every v2 run beats its direct answers, which are mostly false-safe under practical labels (gains 0.14--0.24; output: \path|experiments/v2/results_e1_paired_bootstrap.json|)." proposed: "gpt-6-luna and gemma3:12b contracts beat their own direct answers (strict gains 0.12 [0.01, 0.21] and 0.07--0.14; \path|experiments/v2/results_e1_paired_bootstrap.json|), gpt-6-luna staying below v1 under practical labels (0.68 against 0.75--0.76)." (about -20 words). If the page still overflows, drop "(a post-hoc subset)" sentence fragment from Pairs and shorten Related Work's BuySideFlow sentence. Recompile and confirm Discussion ends on page 8.

---

## Round 2: CRITIC rulings

| Item | Actor response | Ruling | Note |
|---|---|---|---|
| W1 arm attribution | Accept text; rebut removing verifier | **SUSTAINED** | Text fixes resolve attribution. Keeping the verifier is defensible: it is what makes gemma3:12b safe. The paper should still say plainly, once, that for the strongest model the verifier costs accuracy and purpose pairs, which Finding 3 already does. |
| W2 unseen | Accept | **SUSTAINED** | Fix is length-neutral. |
| W3 replay early inclusions | Accept | **SUSTAINED** | Must ship; omitting it would be selective reporting on a safety headline. Note: these 6 points are at interpolated decision times, judged by an author-written reference; they do not contradict the zero-FS claim at labelled cutoffs, and the proposed sentence states that correctly. |
| W4 timing oracle | Accept | **SUSTAINED** | The v2 sentence is supported by `results_o1_oracles_v2.json` (deepseek-flash predA+goldP 0.905/0.947 strict; gemma3:12b goldA+predP 0.821). |
| W5 purpose labels | Partial accept, keep labels | **PARTIAL** | Keeping human labels is correct and required. The caveat fixes the headline. A reader will still see that the benchmark's hardest category is defined by a contested reading with 9 of 12 second-annotator denials "by interpretation". That remains a soundness cost until RoutePIT-Hard double-annotates such cases. |
| W6 label regime | Accept | **SUSTAINED** | |
| W7 cost baseline | Accept | **SUSTAINED** | Also noted: the documentation-first prompt beats every contract run under practical labels (0.91 vs 0.76-0.86) at 0 practical FS. The accepted 7.4 edit discloses its FS profile; the abstract's "level with direct answers" stays true for the plain prompt. Acceptable. |
| W8 wording | Accept | **SUSTAINED** | |
| W9 Limitations | Accept | **SUSTAINED** | Free page, no reason not to. |
| W10 stale JSONs | Accept | **SUSTAINED** | Needed before the supplement is frozen; artifact reviewers will open those files first. |
| W11 minor | Accept | **SUSTAINED** | |
| N1 no locked test | Rebut: disclosed | **PARTIAL** | Disclosure is complete and honest; it does not remove the cap on soundness. |
| N2 scale | Rebut: disclosed | **SUSTAINED** (as disclosure) | Bounds are computed correctly; the paper does not overclaim them. Still limits excitement. |
| N3 annotation | Rebut: disclosed, adjudication moved against system | **PARTIAL** | The adjudication direction is good evidence against label gaming (verified: pre-adjudication gains in `stat_checks.tex` are larger). Single-annotator main labels remain a weakness. |
| N4 model breadth | Rebut: disclosed | **SUSTAINED** (as disclosure) | |

### Final assessment (assuming all accepted text fixes are applied)
- Overall (ACL main, 1-10): **5.5**
- ACL soundness: **3.5** (headline claims then match the arm and the evidence; residual cap from development-only numbers and contested purpose labels)
- ACL excitement: **2.5 to 3** (a well-posed problem, careful negative results, a reusable format and benchmark; the accuracy story is "level with direct answers", so the case rests on safety, consistency and amortised cost)
- Verdict: **almost.** Ready to submit after the text fixes and the zero-call JSON regeneration. Main-track acceptance is borderline; Findings is the likely outcome without RoutePIT-Hard.

### Top 5 remaining actions
1. Apply the W1/W2/W6/W8 headline edits (abstract, intro, Finding 1, 7.1 title, Discussion) so every 0.84-0.88 carries its arm and every false-safe rate its label regime.
2. Add the replay early-inclusion clause (W3) and the v2 oracle sentence (W4). Both come from files already in the repo, and both are the kind of omission an artifact reviewer finds first.
3. Fix the Limitations verifier sentence (W9: inverted window, 16 vs 8, 20/28 clean flags) and the minor W11 items. Then recompile and confirm Discussion ends on page 8, with the 7.1 compression as the offset.
4. Regenerate the three stale direct-answer transfer result JSONs and the t3b wall-time summary with existing scripts, zero model calls (W10).
5. Outside text (needs new data): build RoutePIT-Hard as registered, with a person other than the author choosing providers and double-annotating purpose-silent embargo cases. This is the only route to soundness 4 and a clear main-track case.
