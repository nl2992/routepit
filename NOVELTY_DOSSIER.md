# RoutePIT novelty dossier

Defended claim (plan §4.3): *evidence-grounded compilation of route-, recipient- and purpose-conditioned availability semantics from heterogeneous documentation, including explicit uncertainty, into executable historical data-access contracts.*

## Claims requiring verification (status as of 2026-12-17)

The plan was drafted with ChatGPT assistance (`utm_source=chatgpt.com` links). Nothing below may enter paper prose until marked VERIFIED with a primary-source check.

| ID | Claim | Source given | Status |
|---|---|---|---|
| N1 | Look-Ahead-Freedom as Temporal Non-Interference: formal model + sound linear-time checker for a value-independent fragment (PIT reads, joins, vintage reads, agentic retrieval) | arXiv 2607.04958 | VERIFIED 2026-12-17 (abstract). Full title adds ': A Verifiable Correctness Property for Backtesting and Agentic Trading Pipelines'; sole author X. Fonseca; v1 6 Jul 2026. It is a type-and-effect system, sound and linear-time on the value-independent fragment; value-dependent availability is undecidable |
| N2 | OpenPM: auditable PIT evaluation for LLM PM agents; `ts_available <= T` gate; cites EDGAR acceptance and FRED/ALFRED vintages | arXiv 2608.09988 | VERIFIED 2026-12-17 (full HTML). Cai et al., v1 6 Aug 2026. §3.2: every record has an availability timestamp, gate ts_available ≤ T; filings stamped by EDGAR acceptanceDateTime; macro by FRED/ALFRED vintage (App. A Table 4). Code/data at github.com/aslcai/OpenPM-Bench, HF aslcai/OpenPM-Bench; no licence stated for them (paper CC BY 4.0) |
| N3 | BuySideFlow: 408 practitioner tasks; 16.2–36.8% result accuracy; PIT violations in 193/380 result-passing runs | arXiv 2611.12966 | VERIFIED 2026-12-17 (abstract). Bo et al., v1 7 Nov 2026. 408 tasks are **Chinese-language**; 16.2–36.8% result accuracy; 193/380 result-passing runs had PIT violations (50.8%), audit over 900 runs on 100 shared tasks |
| N4 | FinFIRST (2026): financial source selection, evidence, traceability | arXiv 2609.25192 | VERIFIED 2026-12-17 (search listing): 'FinFIRST: Benchmarking Search Agents for Financial Information Retrieval, Sourcing and Traceability', 123 tasks, 21 Sep 2026 |
| N5 | BIRD-History (2026): business logic from historical SQL | arXiv 2608.29345 | VERIFIED 2026-12-17 (search listing): 'BIRD-History: A Benchmark for History-Driven Text-to-SQL with Fine-Grained Knowledge Annotations', 1,393 tasks / 11 DBs, Findings of EMNLP 2026 |
| N6 | *Run EDGAR Run* (2017): PDS subscriber dissemination advantage | Wiley | UNVERIFIED: not yet located; authors/venue not to be cited from memory |
| S1 | SEC Webmaster FAQ: website availability typically 1–3 min after EDGAR timestamp; can be longer; exact time not recorded | sec.gov/os/webmaster-faq | VERIFIED 2026-12-17: 'often available on sec.gov within 1-3 minutes'; 'We don't guarantee and cannot predict this lag'; 'There is no timestamp to indicate when filing content is first available on sec.gov' |
| S2 | SEC: website availability now precedes PDS subscriber availability | sec.gov PDS system page | VERIFIED 2026-12-17: PDS docs updated (Tech Spec 05/19/2025, New Subscriber Doc 08/01/2025) to ensure filings are on the SEC website before PDS; no timing figure |
| S3 | SEC PDS operator transition scheduled 2027-01-01 | sec.gov/search-filings/public-dissemination-service-system-contact | VERIFIED 2026-12-17: effective 2027-01-01 Inadev replaces Maximus as PDS operator; new subscription agreements |
| S4 | BLS releases on homepage within seconds of official time; limited prerelease access policy | bls.gov | NOT FOUND YET (2026-12-17): pss.htm is a privacy page; release-policy.htm and lockup.htm return 404. 'Within seconds' not located; calendar + API FAQ snapshotted. API FAQ does give registered (v2) vs unregistered (v1) access tiers → recipient classes. Do not cite S4 until found |
| S5 | BEA controlled prerelease access + embargo | bea.gov/about/policies-and-information/data-dissemination | VERIFIED 2026-12-17: prerelease to Under Secretary / Commerce officials and CEA via the Chair, no earlier than 30 min before release; 'No external communication of information from the secure environment is allowed'. Full procedures PDF snapshotted (bea_security_release_procedures) |
| S6 | FRED/ALFRED real-time periods and vintages | fred.stlouisfed.org/docs/api/fred/realtime_period.html | VERIFIED 2026-12-17: real-time period marks when facts were true / when information was known until it changed |
| S7 | USGS provisional vs approved; delivery time varies with telemetry | waterdata.usgs.gov/provisional-data-statement | PARTIAL 2026-12-17: provisional 'subject to revision' and not yet approved — VERIFIED (page returns 403 to our snapshot client; read via browser fetch). Telemetry-dependent delivery time — NOT FOUND in api.waterdata.usgs.gov docs; API exposes an `approval_status` field |

## Closest-work differentiation (to fill after verification)
- **LAF (2607.04958)** checks pipelines given availability semantics; it does not derive them from documentation. RoutePIT supplies the semantics upstream; LAF is a downstream consumer/baseline.
- **OpenPM (2608.09988)** stamps filings with EDGAR `acceptanceDateTime`. The SEC FAQ (S1) says sec.gov availability has no timestamp and the lag is not guaranteed. This is the concrete motivating gap: a scalar stamp taken from a related clock. Frame as an integration baseline, not a failure claim.
- **BuySideFlow (2611.12966)** shows result checks miss PIT violations (50.8% of passing runs), in Chinese-language tasks. RoutePIT targets the upstream assumption layer, not end-to-end agent accuracy.
- **FinFIRST / BIRD-History**: sourcing/traceability and SQL-history knowledge respectively; neither compiles access policies into contracts (to confirm on full read before the related-work draft).
- Natural policy event: PDS operator change 2027-01-01 (S3) — record pre/post policy versions.
