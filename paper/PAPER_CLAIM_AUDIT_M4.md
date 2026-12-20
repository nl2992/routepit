# Paper Claim Audit Report (M4, after the RQ restructure)

**Date**: 2026-12-20
**Auditor**: gpt-6.1-sol, medium effort, fresh `codex exec --ephemeral`, files inlined, zero context (D-069, 1/1 call)
**Scope**: main text, Systems and budget, Formal properties, Statistical checks; legacy appendix out of scope (A1)
**Raw response**: `.aris/traces/paper-claim-audit/2026-12-20_run03/response.md`

## Overall verdict: WARN (raw reviewer verdict FAIL; every number and scope issue fixed below)

Status counts: exact_match 45, rounding_ok 60, missing_evidence 54, ambiguous_mapping 7, scope_overclaim 7, number_mismatch 2, unsupported_claim 2, config_mismatch 1, aggregation_mismatch 1.
The primary accuracy tables match the count-recovered evidence across both compiler runs. No inflated table value was found.

## Fixed

- **C166** (aggregation): direct strict definitive coverage is 31/95 = 0.33 (the stored 0.337 counted the one invalid output); now "0.33 (31 of 95; one output is invalid)".
- **C167** (number): strict gain is positive on two providers in both runs and also on UK ONS in run 2; now stated that way.
- **C148** (number): "cutoff costliest everywhere" now excludes the modality set, where ignoring documentation costs more (0.57 vs 0.71).
- **C153**: 154 grid answers, 21 cache hits, 133 live; the stored timing n=135 included two sub-second cached answers. Recomputed over the 133 live answers: 10.86 s, reported as 10.9 s (theory and results).
- **C020**: proof now states the resolver tests the lower bound first, so at l = u the answer at t = l is false (matches resolver_v2.py lines 82-84).
- **C147**: blind-ceiling caption now "no equivalence class contains conflicting gold answers".
- **C027**: set 2 written "after the v1 compiler was frozen and before v2 existed".
- **C034**: neutral headers now reported as moving scores by -20 to +10 items per cell, no more than the gap between deepseek-flash's two original set-1 runs.
- **C054**: Table caption now excludes the weekly column (gemma weekly FS 12).
- **C101/C102**: conclusion names deepseek-flash without the verifier, and limits consistency to the tested grids.
- **C159**: stat-check opening no longer calls plain direct the strongest baseline; decomposed v3 is compared, and per-question extraction is labelled a compiler variant.
- **C162**: "UK ONS alone" -> "mainly UK ONS" (USDA also slightly negative).
- **C168**: >= 0.78 template floor restricted to no-verifier; repair floor 0.67 stated.
- **C176**: neutral-header false-safe cells specified as no-verifier, with the repair cells noted.
- **C179**: "every per-route compiler runs twice"; T3 scope "no-verifier and repair arms".

## Not changed (missing_evidence: provenance outside the supplied result files)

Budget and call-cap claims (C108-C114), revision chronology (C008-C009, C141, C171), annotation and release manifests (C028-C031, C103, C107), code-level claims (C019, C021-C023, C149-C152), error-log breakdowns (C069, C117, C123-C124), and legacy analysis files cited from the Systems appendix (C128-C140). These are recorded in docs/decision_log.md, docs/llm_ledger.md, the logs and the code, which the zero-context auditor was deliberately not given.
