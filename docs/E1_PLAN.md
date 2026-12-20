# E1 plan: repositioning the manuscript around frozen v2

Status: plan only. Prose goes through the humanizer before it lands in `paper/main.tex`; no em-dashes; no novelty beyond `NOVELTY_DOSSIER.md`. Every number below points to its result file. All v2 numbers are DEVELOPMENT (D-040); the v2.1 rows are in-sample (D-047). RoutePIT-Hard (C3) does not exist yet, so the paper has no locked-test number for v2.

## Honest framing (decide before writing)

The roadmap planned a method paper ("verified route-conditioned semantic compilation") with development targets (transfer practical 0.85, strict 0.80, false-safe < 5%, 19/26 pairs, 9/12 purpose pairs). The frozen v2 meets the false-safe target and none of the accuracy or pair targets:

| Target | Result (v2.1, verify+repair) | Source |
|---|---|---|
| transfer practical 0.85 | 0.69 (v1 0.76-0.77) | results_b7_specs_v21.json, results_d1_d4.json |
| transfer strict 0.80 | 0.72 (v1 0.58-0.59) | same |
| strict false-safe < 5% | 0.00 | same |
| route/purpose pairs >= 19/26 | 6/26 | results_b7_specs_v21.json |
| purpose pairs >= 9/12 | 0/12, all 12 rest on a quote naming no purpose | results_a3c_transfer_factorised.json, D-044e |
| weekly diagnostic >= 90% | 20/20 and 12/20 | results_b7_specs_v21.json |
| synthetic templates >= 95% | modality set 1.00; set 2 0.91-0.94; set 1 0.78 | same |

Recommended framing (realistic, keeps the project alive): a benchmark-and-method paper whose method contribution is the separation of concerns, not a headline accuracy win. Claims it can carry:

1. Typed modality + scope kinds + a deterministic verifier make the compiler's errors safe: zero false-safe answers in every v2 run on every split, against 0.15 strict false-safe for v1 on transfer (D1). The strict transfer gain over v1 (0.72 vs 0.58-0.59) holds under provider resampling (D4), with only 4 clusters.
2. Oracle ablations locate the ceiling: correct timing alone takes transfer to 0.91 under both labels; purpose pairs need timing and scope together (B6b). This turns "what is hard" into a measured statement.
3. The benchmark's purpose pairs partly measure the label's reading of a purpose-silent embargo (A3c): a contract-faithful reading says "scope not stated". This is a finding about the benchmark and about labelling, reported, not tuned away.
4. Cost: compile once, answer many; about 0.10 of the cost of direct QA with documents, break-even after 1-3 questions per route and document version (D3).

Claims it cannot carry: "v2 beats v1" (false on practical transfer and on strict pilot), any locked-test generalisation (no RoutePIT-Hard yet), any claim from the in-sample v2.1 numbers without the label "in-sample".

Title candidate: "When Could This Data Actually Be Used? Route-Conditioned Contracts, Safe Compilation, and a Diagnostic Benchmark". Keep the legacy diagnostic findings as motivation (route-blind systems fail every flipped pair; null-contract control).

## Update after D2 DeepSeek (D-049)

The frozen v2.1 prompt with deepseek-flash and no verifier gives transfer strict 0.85-0.89 / practical 0.77-0.87 at zero false-safe, pairs 16-18/26, purpose pairs 6/12, weekly 20/20. This strengthens the method framing: the representation transfers to a model it was not revised for. It also changes claim 1: the verifier removes gpt-6-luna false-safes but costs accuracy with deepseek-flash (its restriction lexicon misses prohibited-act phrasing). Report both; present the verifier as a compiler-dependent safety layer, not a uniform gain. Direct QA with deepseek-flash is close behind on transfer (0.76 / 0.83, practical FS 0.04).

## Decision 2026-12-19: method framing kept (user), salvage evidence (D-052)

The user rejected the safety-only framing and asked to salvage the method from existing runs. Headline evidence, all from runs declared before results were seen:
- Route conditioning works with a capable compiler: deepseek-flash + frozen v2.1 gets 10/10 gold-differing transfer route pairs in every run and both regimes (direct QA with the same model 6-7/10, v1 0-5/10).
- Accuracy: deepseek-flash + v2.1 transfer strict 0.85-0.89 (gold-timing ceiling 0.91, B6b), practical 0.77-0.87, zero false-safe; pilot 0.86/0.92; weekly 20/20; beats every baseline including v1 and direct QA with the same model.
- Safety across three families: zero false-safe on transfer for every compiler, direct QA 0.04-0.62 practical false-safe.
- Cost: 0.13 of direct QA in real tokens, break-even 1.5 questions per route.
- Diagnosis: oracle ablations (timing is the ceiling), verifier attribution (guarantee rule removes false-safes; policy cue rules help no model).
Stated limits: the prompt was revised on these splits (in-sample for gpt-6-luna, D-047); purpose pairs remain unsolved and partly a label question (A3c, D-052.3); no locked test until RoutePIT-Hard.

## Section plan

- Abstract: problem; contracts with typed modality and scope; verifier; benchmark; headline = zero false-safe at a strict gain, practical not improved, oracle ceiling, purpose-pair label finding, cost. One sentence on what is not shown (locked test pending).
- 1 Introduction: keep the SEC/BEA/ALFRED motivation; replace the three findings with the v2 findings above; contributions rewritten (contract v2 + verifier, benchmark + modality set, evaluation with oracle ablations and cost).
- 2 Related work: unchanged base; add structured extraction with verification / executable semantic parsing, abstention and selective prediction (cite only what is already verified in the bib or checked by citation-audit).
- 3 Problem formulation: fix the scheduled-time inconsistency (B1b note): "a release time stated in the route's documentation bounds availability from below only; a calendar schedule with no route statement gives no strict bound". Keep false-safe definition.
- 4 Contracts v2: modality (8 values), scope kinds (listed / all_with_evidence / unspecified -> UNKNOWN), permits, validation, temporal language (daily/weekly, business days, calendars, DST -> unresolved). Verifier error classes and modes.
- 5 Compiler: COMPILER_V2 / v2.1, metadata vs documentation fields, safe defaults, one declared revision, freeze rule (D-043, D-045). Be explicit that v2.1 was designed from V1 errors.
- 6 Benchmark: legacy splits as development data (D-040), new modality set (126 items, synthetic, DRAFT gold from hand contracts), factorised labels (DRAFT, A3a/A3c), RoutePIT-Hard protocol (C1a) as future locked test, or drop if not run.
- 7 Experiments and results:
  - Table 1: D1 matched baselines on transfer and pilot (strict / practical / FS), provider intervals from D4.
  - Table 2: oracle ablations (B6a pilot/sets, B6b transfer).
  - Table 3: verifier arms (none / reject / repair) across splits, from results_b7_*.
  - Second family rows: qwen3-8b legacy, gemma3:12b and deepseek-flash v2.1 (D2, when complete).
  - Cost paragraph (D3).
  - Error analysis: day relation, lockup reading, ONS pre-release, run-to-run variance on transfer (0.12 strict between repeats).
- 8 Limitations: development-only numbers, in-sample v2.1, single annotator (A2 pending), 4 providers per split, no model-repair stage (B5b), cue lexicons tuned on development data (D-042), DRAFT factorised labels, char-based cost proxy, QA latency not logged.
- Appendix: decision log excerpts for the declarations and freeze; per-split tables.

## Open decisions for the user

- Whether to submit before RoutePIT-Hard exists (C1b/C2 are human work). Without it, every v2 number is development data and the paper should say so in the abstract.
- Whether the framing above (safety and diagnosis, not accuracy) is acceptable, or the method claim should be dropped back to a pure benchmark paper.

## Corrections before writing (2026-12-20, advisor check against result files)
- deepseek-flash compiler vs its own direct QA: better under strict labels (paired gains 0.10 [0.00, 0.19] and 0.14 [0.05, 0.23]), level under practical labels (-0.06 [-0.21, 0.07], 0.04 [-0.04, 0.12]). The earlier "beats every baseline" bullet was overstated. results_e1_paired_bootstrap.json.
- Zero false-safe holds on transfer (gemma only after repair) and on pilot/modality after repair; not on every split (luna and gemma set 1, gemma weekly). The paper states it that way.
- The 0.91 gold-timing ceiling is for gpt-6-luna's earlier contracts, not deepseek-flash; not compared in the paper.
- Pre-declared pair metrics: deepseek compiler 16-18/26 and 6/12 purpose pairs; its direct QA 15-17/26 and 7/12. results_e1_pairs.json. The 10/10 route-pair subset is labelled post hoc.
