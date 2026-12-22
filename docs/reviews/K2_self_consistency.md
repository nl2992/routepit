# K2: Thinking template and self-consistency (HKUSTDial tech-paper-template), 2026-12-21

Paper: `paper/main.tex` at 5b699f9 (intro lines 41-69, method `sections_v2/method_v2.tex`, results `sections_v2/results.tex`).

## 1. Positioning
- Type: New Problem/Setting with a technique (semantic compilation of availability documentation).
- Rationale: the intro's first paragraph frames the task ("We frame reading them as semantic compilation") and the
  benchmark is a contribution; the contract format is the feasibility argument. The benchmark half is audited in K1.

## 2. Thinking template (as the paper currently states it)

| Stage | Content in the paper |
|---|---|
| Research background | Documentation says in prose when a record can be obtained, through which route, by whom and for what purpose; backtests and agents depend on reading it (intro P1, Fig. 1). |
| Limitation 1 | PIT pipelines reduce availability to one timestamp, `ts_available <= T` (OpenPM); SEC/BEA/ALFRED show several route-specific times known only as bounds (intro P2-P4). |
| Limitation 2 | Document-level NLI and conditional QA answer one question at a time; nothing is reused (ContractNLI, ConditionalQA; intro P1). |
| Limitation 3 | NL-to-temporal-logic translation assumes requirements of one strength, without scoped policies (nl2spec; intro P1). |
| Our Goal | Compile documentation once into a typed, executable contract that a deterministic resolver evaluates for any later question. |
| Challenge 1 | Hedged timing: a schedule or typical latency is not a guarantee (earlier compilers read schedules as guarantees). |
| Challenge 2 | Possession is not permission, and restrictions are purpose-scoped (lock-up end read as first possession; publication embargo widened to all uses). |
| Challenge 3 | Model output must be checkable against the source (claims need quotes the checks can test). |
| Methodology topic | Contracts with typed timing modality, scoped policies and quoted evidence, verified and resolved deterministically (method_v2). |
| Module A (C1) | Timing modality chosen before any time is written; temporal expressions with business-day calendars; conventions. |
| Module B (C2) | Possession claims separate from restriction policies; scope that may be left unspecified; resolver in strong Kleene logic. |
| Module C (C3) | Quotes located in hashed snapshots; deterministic consistency checks with ablation modes (none/verify/reject/repair). |
| Contribution 1 | Executable temporal contracts and checks (S3 method). |
| Contribution 2 | Reusable compilation, costs, stale-contract risk (S6 Exp. 4). |
| Contribution 3 | RoutePIT, 718 questions, two label regimes, locked-test protocol (S4). |
| Contribution 4 | Evaluation across three model families with oracle and verifier ablations (S5, S6). |

## 3. Self-consistency checks
- Check 1 Limitations -> Goal: **pass.** L1 is answered by route-conditioned interval semantics, L2 by compile-once reuse, L3 by modalities and scoped policies.
- Check 2 Goal -> Challenges: **pass, with a minor gap.** The challenges come from errors observed in earlier compilers (intro P5), which is a legitimate derivation, but the paragraph sends the reader to the appendix (`sec:earlier`) and C3 (checkability) is implied rather than stated.
- Check 3 Challenges -> Methodology: **pass.** One module per challenge; temporal expressions, resolution and conventions support A and B.
- Check 4 Methodology -> Contributions: **pass.** Contribution 1 covers modules A-C; Exp. 2 (mechanism) and Exp. 3 (verification) results sit under contribution 4. The verifier claim matches the narrowed wording in method and Limitations (B4).

## 4. Severity summary
- 0 CRITICAL, 0 MAJOR, 2 MINOR.
- Minor 1: in intro P5, state the three challenges as challenges in one clause each, including that every claim must be checkable against its source (no new claims; wording only).
- Minor 2: the "four experiments" paragraph and the contributions list overlap; acceptable at 8 pages, no change needed.

## 5. Next
Chain holds; K5 applies Minor 1 only if it costs no lines.
