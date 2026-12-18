# E0 pilot: non-LLM baselines on DRAFT labels (2026-12-17)

**Status: DRAFT-PILOT.** Labels are unverified drafts (D-005); numbers are a plumbing and sanity check, not results. Source: `experiments/baselines/results_pilot.json` (181 items, 30 base cases, 59 route/purpose/view swap pairs).

| System | Regime | Acc | False-safe | FCR | RouteSwapAcc | Same answer when gold differs |
|---|---|---|---|---|---|---|
| scalar (acceptance / release / vintage day) | practical | 0.58 | 0.39 | 1.00 | 0.34 | 1.00 |
| scalar_filingdate | practical | 0.54 | 0.43 | 1.00 | 0.34 | 1.00 |
| route_agnostic (D-002) | practical | 0.67 | 0.30 | 0.81 | 0.41 | 1.00 |
| oracle RoutePIT (hand contracts + resolver) | practical | 1.00 | 0.00 | 0.00 | 1.00 | 0.00 |
| scalar | strict | 0.19 | 0.72 | 1.00 | 0.00 | 1.00 |
| route_agnostic | strict | 0.28 | 0.64 | 0.91 | 0.07 | 1.00 |

Reading:
- Route-blind systems give the same answer on every swap pair where the gold differs (1.00), by construction. That is the gap the paper is about.
- The oracle row is a ceiling and a consistency check (an independently coded resolver over hand contracts reproduces all drafted labels). It is not evidence for RoutePIT. The real test is the compiled-contract system (item 8) against the same items.
- Under the strict regime nearly everything is UNRESOLVED, so all route-blind systems over-certify. This supports reporting strict as the evidence-discipline view and practical as the headline (D-007).

Not yet run: LLM baselines (schema-only, direct, RAG) and the compiler. Both need a declared, capped run (AGENTS.md).

## Rule-based compiler (tracker 8a, 2026-12-18)
`experiments/baselines/results_rule_compiler.json`. Contracts compiled from snapshot text with a fixed regex lexicon, then resolved.

| Regime | Acc | False-safe | FCR | RouteSwapAcc | vs route-agnostic (McNemar b/c) |
|---|---|---|---|---|---|
| practical | 0.97 | 0.00 | 0.08 | 1.00 | 55 / 0 |
| strict | 0.95 | 0.00 | 0.04 | 1.00 | 125 / 5 |

Field agreement with the reference contracts: route present 1.00, state 0.94, lower bound 0.94, upper 1.00, policy count 0.94 (16 record-route pairs). The one systematic miss is BEA website: the "30 minutes ahead" prerelease sentence also matches the website keywords, so the compiler gives the public website a lower bound 30 minutes early. That is a route-confusion error, the kind the paper is about.

**Caveat, and it matters:** the lexicon was written after reading these same seven documents, so this is in-sample. It shows that *route-aware* contracts beat route-blind ones (the main hypothesis). It does not show that an LLM compiler is needed. That needs heterogeneous, unseen documentation (E6 documentation-disjoint split), where fixed rules should break. See decision_log D-009.

## LLM systems (D-011/D-012, 2026-12-18)
gpt-6-luna, low effort, via Codex CLI; 390 live calls in total (`docs/llm_ledger.md`). Files: `experiments/llm/results_llm_compiler.json`, `results_llm_qa_docs.json`, `results_llm_qa_closed.json`.

| System | Regime | Acc | False-safe | FCR | RouteSwapAcc | Same answer when gold differs |
|---|---|---|---|---|---|---|
| LLM compiler + resolver (mean of 3 repeats; range) | practical | 0.88 (0.84–0.90) | 0.00 | 0.08–0.24 | 0.76–0.93 | 0.00 |
| LLM compiler + resolver | strict | 0.84 (0.79–0.90) | 0.00 | 0.04–0.11 | 0.76–0.93 | 0.00 |
| Direct LLM QA, with docs | practical | 0.51 | 0.27 | 0.69 | 0.59 | 0.26 |
| Direct LLM QA, with docs | strict | 0.73 | 0.01 | 0.05 | 0.73 | 0.90 |
| Closed-book LLM QA | practical | 0.51 | 0.38 | 0.73 | 0.46 | 0.80 |
| Closed-book LLM QA | strict | 0.75 | 0.03 | 0.02 | 0.76 | 1.00 |

Per family, practical accuracy (route-agnostic / rules / LLM compiler r0 / QA docs / QA closed): SEC 0.67 / 1.00 / 1.00 / 0.66 / 0.60; BLS 0.60 / 1.00 / 1.00 / 0.20 / 0.28; BEA 0.50 / 0.88 / 0.88 / 0.35 / 0.45; FRED 1.00 / 1.00 / 0.46 / 0.58 / 0.54.

Reading:
- With the same model and documents, compiling a contract and resolving it beats asking the question directly: 0.88 vs 0.51 practical accuracy, and false-safe 0.00 vs 0.27. Direct QA says AVAILABLE on 111/181 items under the practical regime (closed-book: 134), often reading an upper-bound assumption such as A1 as if it were a guarantee that the record is out.
- Under the strict regime the QA baselines look good only because they almost always say UNRESOLVED (166/181 and 169/181), so they cannot tell a route that is ready from one that is not (same answer on 90–100% of gold-differing pairs).
- The LLM compiler's largest error is FRED: it reads the real-time period as "no usable timing" instead of a day interval. Prompts are frozen (D-011), so this stays as a reported error.
- The rules (0.97, in-sample) still beat the LLM compiler here. That comparison is only meaningful on unseen documentation (D-009, after GO).
- Not LLM: anchor choice, per-record instantiation, the local_store route and the route descriptions are hand-coded in the LLM compiler.

## Correction: null-contract control (D-016, 2026-12-18)
`experiments/analysis/results_null_contract.json`. Read the tables above with these two rows next to them:

| Control | Regime | Acc | False-safe | RouteSwapAcc |
|---|---|---|---|---|
| Null contract (anchor clock + route-keyed assumptions, no documentation content) | practical | 0.90 | 0.00 | 0.93 |
| Null contract | strict | 0.84 | 0.00 | 0.93 |
| Always UNRESOLVED | practical | 0.34 | 0.00 | 0.00 |
| Always UNRESOLVED | strict | 0.73 | 0.00 | 0.76 |

The LLM compiler (0.84–0.90) does not beat the null contract, so the "compile-then-resolve" reading above is withdrawn as evidence of documentation reading. On the 19 practical items the null contract gets wrong (14 FRED, 5 BEA), accuracy is: route-agnostic 1.00, rules 1.00 (in-sample), LLM compiler 0.26 (all repeats), direct QA with docs 0.74, closed-book 0.47. Direct QA's 0.73 strict equals the always-UNRESOLVED constant. What survives: route conditioning matters (claim 1), and an LLM applying stated bounds in context makes many false-safe errors that a resolver does not.
