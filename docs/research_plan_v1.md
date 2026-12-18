# RoutePIT — Research and Development Plan (v1.0, source of truth)

> Pasted by the user on 2026-12-17. Lightly condensed (images, favicons and duplicated prose removed); every section, table, metric, threshold and claim is kept. Citations and numbers came from a
> ChatGPT-assisted draft and are **UNVERIFIED** until checked in `NOVELTY_DOSSIER.md`.

**Route-Conditioned Point-in-Time Semantics from Natural-Language Data Documentation**

*When was a particular piece of information actually accessible, through which distribution channel, to which recipient, and under what conditions could it be used?*

**Target:** ACL Main / EMNLP Main, with a usable quantitative-research infrastructure artifact.

RoutePIT is a focused successor to DataTime. DataTime's original contribution was documentation-to-executable temporal contracts. RoutePIT retains that foundation but introduces a more specific research problem: **the availability of a datum is conditional on its access route and recipient, not necessarily a single universal timestamp.**

## 1. Research thesis and problem definition

### 1.1 The problem

Consider a company filing. There are several potentially different times:

1. The financial period the filing describes.
2. The time EDGAR accepts the submission.
3. The time the SEC website makes it accessible.
4. The time a particular API or distribution feed delivers it.
5. The time a research system downloads, validates and stores it.
6. The time a subsequent amendment or correction becomes available.

A conventional temporal data pipeline may represent all of this with `ts_available = acceptance_datetime`. That is convenient, but it makes a substantive assumption: EDGAR acceptance is equivalent to availability through the route being modelled.

The SEC states (Webmaster FAQ) that filings are often available on its website within 1–3 minutes of the EDGAR timestamp, that the delay can increase, and that the precise website availability time is not recorded. A system should not manufacture an exact availability timestamp simply because a related timestamp exists.

Historical qualification: the 2017 *Run EDGAR Run* study documented an earlier dissemination advantage for PDS subscribers. The SEC subsequently changed its process, and its current documentation says website availability precedes PDS subscriber availability. We must not treat the historical advantage as a current fact — this is why policy versions and their effective dates matter.

### 1.2 Formalisation

- x: a data record or particular version of a record.
- r: an access route.
- p: a recipient or access profile.
- q: a permitted research purpose.
- t: a historical decision time.

A(x,r,p,t): whether the record was accessible through that route to that recipient by time t.
P(x,r,p,q,t): whether documented policy and entitlement conditions permit its use for purpose q at t.
U(x,r,p,q,t) = A ∧ P ∧ V(x,r,t), where V is any required validation/processing condition.

BEA documents that certain officials receive prerelease information under controlled conditions while external communication is prohibited until public release: technical access ≠ permission to use. We do not give legal advice; we encode documented access and use restrictions into machine-checkable research contracts.

### 1.3 What makes RoutePIT different

| Conventional PIT | RoutePIT |
|---|---|
| One availability timestamp | Route-conditioned availability |
| Event time vs availability time | Multiple independently evidenced clocks |
| Assumes timestamps are supplied | Infers their meaning from documentation |
| Usually binary availability | Available, unavailable or unresolved |
| Limited treatment of access profiles | Recipient and entitlement conditions |
| Static timestamp assumptions | Versioned distribution policies |
| Pipeline leakage detection | Documentation-to-contract-to-execution |

Hypothesis (to be tested, not assumed): models that infer temporal semantics without explicitly representing access routes, recipient profiles and evidence uncertainty will make systematically incorrect historical availability decisions.

## 2. Contributions

1. (Core) Route-conditioned temporal contract representation.
2. (Core) RoutePIT benchmark — paired examples where changing only route/recipient changes the correct answer; includes not-determinable cases.
3. (Core) Evidence-grounded semantic compiler — documentation → typed executable contract with evidence spans; never invents unsupported precision.
4. (Supporting) Deterministic PIT verification + counterexample generation for SQL/Python pipelines (compliance, violating records, causal assumption, minimal counterexample, repair).
5. (Supporting) Cross-domain generalisation (USGS) and quantitative impact.

Contract dimensions: data identity; observation; source publication (+precision); distribution (route, provider, endpoint); recipient; delivery; processing; revision; policy (embargo, entitlement, use); evidence (document, quote, version, effective date); uncertainty (exact, interval, scheduled, typical, unknown). Do not collapse into one timestamp.

Example route/recipient table (8:30 a.m. question): public before release → Unavailable; authorised prerelease recipient → potentially accessible subject to conditions; public API consumer → evaluate against API dissemination evidence; internal system without receipt → not yet locally usable.

## 3. Data sources and benchmark construction

- A. SEC EDGAR: acceptance timestamps, website availability, data.sec.gov API, PDS policies, amendments.
- B. BLS/BEA: CPI, employment, PPI, GDP; calendars; website vs API; prerelease classes; embargo policy versions.
- C. FRED/ALFRED: initial vs revised, real-time periods, vintages; date-only vs intraday precision. FRED vs ALFRED are different temporal *views*, not different routes — route and view mode are separate fields.
- D. USGS Water Data: provisional vs approved, telemetry delay, continuous vs daily APIs, legacy vs modern docs.

Targets (construction targets, not existing counts): ~30 source datasets/configurations; 400–600 tasks; 1,500–2,000 executable fixtures; 4 source families. Pilot: 30 cases (10 SEC, 10 BLS/BEA, 10 FRED/ALFRED or USGS).

Ground truth: (1) official documentation; (2) observed dissemination, interval-censored: t_last_absent < t_available ≤ t_first_seen; (3) historical versions (ALFRED etc.). Distinguish guaranteed boundary, observed first-seen, typical latency, scheduled release, unknown. Restricted/paid routes: public policies only; never access restricted information or manufacture subscriber logs.

Task taxonomy: T1 temporal extraction; T2 route-conditioned reasoning; T3 recipient-conditioned reasoning; T4 version reconstruction; T5 pipeline verification; T6 executable repair.

## 4. Existing research (all UNVERIFIED — see NOVELTY_DOSSIER.md)

| Work | Already does | RoutePIT must add |
|---|---|---|
| Look-Ahead-Freedom (2026, arXiv 2607.04958) | Temporal non-interference, sound linear-time static checker | Infer route-specific availability evidence from documentation |
| OpenPM (2026, arXiv 2608.09988) | Row-level availability gating (ts_available ≤ T), PIT auditing | Go beyond a single timestamp; test its evidence |
| BuySideFlow (2026, arXiv 2611.12966) | PIT correctness in investment-research workflows; 408 tasks; reported 16.2–36.8% accuracy; PIT violations in 193/380 result-passing runs | Documentation-derived access semantics |
| FinFIRST (2026) | Source selection, evidence, traceability | Policies → executable access contracts |
| BIRD-History (2026) | Business logic from historical SQL | Availability/entitlement semantics from documentation |

Do not reinvent the LAF checker: use it downstream. Use OpenPM's scalar gate as an integration baseline; do not claim OpenPM fails generally. Do not claim to beat BuySideFlow/OpenPM numbers.

Claims we must not make: nobody studied PIT; nobody distinguishes event vs availability time; nobody studied dissemination delays; nobody formalised provenance; nobody built executable temporal contracts; no financial benchmark examines accessibility.

**Defended novelty:** evidence-grounded compilation of route-, recipient- and purpose-conditioned availability semantics from heterogeneous documentation, including explicit uncertainty, into executable historical data-access contracts.

## 5. System

A. Source documentation ingestion → B. Evidence extraction → C. Route-conditioned contract compiler → D. Access resolver → E. PIT verification engine.

Mandatory design decisions: timezone-aware timestamps; preserve source timezone; preserve precision; distinguish publication / provider receipt / local processing; interval-valued availability; policy effective dates; preserve source document + exact evidence span; never silently replace `unknown` with a guess.

Three-valued resolution: AVAILABLE (proven usable), UNAVAILABLE (proven not usable), UNRESOLVED (insufficient evidence; may be the only correct answer).

## 6. Experimental programme

- **E0 Novelty/feasibility kill test** — 30 manually verified examples with single-dimension variants (route, recipient, cutoff, data version, policy version, evidence precision). Establish: scalar timestamp fails some; route-agnostic contract misses route distinctions; doc retrieval alone unreliable; uncertainty representation prevents unsupported claims. If differences don't appear, do not force the paper.
- **E1 Contract extraction** — baselines: schema-only LLM, direct LLM, doc RAG, rule-based, DataTime-style, RoutePIT, oracle. Metrics: exact match, field P/R/F1, route ID acc, temporal operator acc, evidence attribution P/R.
- **E2 Route/recipient counterfactuals (centrepiece)** — RouteSwapAccuracy = correct paired outcomes / all pairs; rate of identical answers where gold differs.
- **E3 Uncertainty discipline** — FCR = unsupported definitive claims / cases requiring uncertainty; false-available, false-unavailable, unresolved precision, citation accuracy, precision overclaim.
- **E4 Executable PIT verification** — injected defects (observation-date join; latest revision instead of vintage; route substitution; ignored ingestion delay; obsolete policy; unresolved-as-exact). Systems: scalar gate, DataTime-style, LAF checker, RoutePIT, oracle. ExecutionAccuracy; counterexample row precision.
- **E5 Ablations** — route conditioning, recipient profiles, use-policy, uncertainty, evidence grounding, policy versioning, executable validation.
- **E6 Generalisation** — provider-, route-, domain-, policy-version-, documentation-, temporal-, semantic-disjoint splits; finance → USGS transfer.
- **E7 Downstream impact** — (A) ALFRED macro reconstruction: latest vs initial vs revised vs RoutePIT; compare features, forecasts, coefficients. (B) Filing availability: acceptance vs observed website intervals vs local receipt vs RoutePIT; share of records wrongly included by scalar assumption.
- **E8 Robustness/efficiency/reproducibility** — cost, tokens, runtime, missing/contradictory docs, run variance, doc-update sensitivity; pin all versions and hashes.

## 7. Baseline ladder

Timestamp heuristic; schema-only LLM; documentation RAG; general DataTime; OpenPM-style scalar gate; LAF checker; RoutePIT w/o verifier; full RoutePIT; oracle RoutePIT. Same underlying models, pinned versions, controlled context budgets. Optional OpenPM adapter if data/licence permit.

## 8. Statistical protocol

Two independent annotators + third-party adjudication; every definitive assertion linked to evidence; unknown/unresolved are legitimate gold; synthetic counterfactuals labelled separately from observed events. Paired comparisons; cluster bootstrap by source/event; CIs for false-safe rates and execution accuracy; McNemar; multiple-comparison correction. No LLM-as-judge for primary score.

## 9. Repository plan

Python, Pydantic contracts, DuckDB temporal queries, pytest. Principles: raw docs separate from contracts; never overwrite historical doc versions; store hashes + collection timestamps; gold separate from model outputs; tasks reproducible from config; deterministic references; evaluator independent of the evaluated model. No complex agent framework first.

## 10. Roadmap (8–10 weeks)

W1 definition + novelty audit (ontology, schema, source inventory) — exit: explain contribution beyond DataTime. W2 30-case pilot — exit: route semantics produces measurable differences. W3–4 adapters, doc version store, compiler, interval-censored observations (note SEC PDS operator transition reportedly scheduled 2027-01-01 — UNVERIFIED; record current policy, add replacement docs only when officially published). W5–6 full benchmark + baselines. W7 verifier, ablations, LAF integration. W8 USGS, macro reconstruction, filing experiment, significance, efficiency. W9–10 manuscript + release.

## 11. Go/no-go criteria (pre-registered targets, not claims)

| Criterion | Target |
|---|---|
| Gold examples with defensible evidence | ≥ 90% |
| Route-swap cases with meaningful semantic differences | ≥ 20% |
| Improvement over route-agnostic baseline | Statistically supported |
| Reduction in false-safe decisions | 30% relative |
| Executable reference coverage | ≥ 90% |
| Cross-provider generalisation | Material improvement over non-route baseline |
| Pipeline execution correctness | Improvement over scalar timestamp gate |

Most important: 2nd, 3rd, 4th. Do not disguise negative outcomes.

## 12. Reviewer objections (prepared responses)

"Just more timestamps?" → relational semantics + paired counterfactuals. "Already handled by PIT systems?" → supplying vs inferring timestamps. "Why LLMs?" → heterogeneous, conflicting, compositional docs. "How know historical availability?" → policies, interval-censored logs, archives; preserve unknowns. "Why NLP?" → semantic compilation of NL operational specs. "Just finance data engineering?" → USGS transfer. "Why care about route?" → false-safe decisions, dataset changes. "Subjective?" → executable references, evidence spans, adjudication.

## 13. Manuscript

Working title: **RoutePIT: Compiling Route-Conditioned Temporal Access Semantics from Natural-Language Documentation**. Alt: *When Could This Data Actually Be Used? Evidence-Grounded Point-in-Time Semantics Across Data Access Routes*. Sections: Intro (concrete failure first), Related Work, Problem, Contracts, Compiler, Benchmark, Setup, Results, Quantitative Impact, Limitations.

## 14. Positioning (preliminary)

Novelty 8/10; ACL relevance 8/10; quant relevance 9.5/10; data availability 8.5/10; feasibility 8/10; prior-art risk medium–high. Target findings: (1) models struggle with route-conditioned semantics; (2) explicit modelling materially improves decisions; (3) improved contracts make executable pipelines more reliable.

## 15. Immediate checklist

1. Create repo. 2. Formal problem definition. 3. Freeze contract schema. 4. Source registry. 5. First 30 cases. 6. Paired counterfactuals. 7. Baselines. 8. Contract compiler. 9. Deterministic evaluator. 10. Pilot + GO/NO-GO.

Next deliverable: `README.md`, `problem_definition.md`, `temporal_ontology.md`, `contract_schema.json`, `pilot_protocol.md`.
