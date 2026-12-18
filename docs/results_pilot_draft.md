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
