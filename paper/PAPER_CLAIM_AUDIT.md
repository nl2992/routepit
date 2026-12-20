# Paper Claim Audit Report (E2, v2 rewrite)

**Date**: 2026-12-20  
**Auditor**: gpt-6.1-sol, medium effort, fresh `codex exec --ephemeral`, files inlined, zero context (D-055, 1/1 call)  
**Paper**: paper/main.tex with sections_v2/method_v2.tex and results.tex; legacy appendix out of scope (audited in A1)

## Overall verdict: WARN (raw reviewer verdict FAIL, all issues addressed below)

Claims extracted: 107. Status counts: ambiguous_mapping 3, config_mismatch 1, exact_match 28, missing_evidence 28, number_mismatch 2, rounding_ok 38, scope_overclaim 6, unsupported_claim 1

The reviewer found no number mismatch in the v2 tables and no best-run cherry-picking; count recovery confirmed 0.895 -> 0.89 and 0.785 -> 0.78. Issues were scope and wording, plus one rounding error (0.70 -> 0.71). missing_evidence items are documentation, protocol or code facts outside the supplied result files.

## Issues and resolutions

- **C004, C056, C107** (deepseek headline names its arm): abstract and intro now say 'without the verifier'; Table already separates arms.
- **C028** (reference contracts reproduce every development label): true per results_b6_oracle (gold 1.00 on pilot and sets) and b6b; that file was not supplied; no change.
- **C050** (modality type makes stated times lower bounds): now 'mostly ... and repair downgrades the remaining guarantees'.
- **C071** ('Every other cell has none' caption): restricted to v2 cells; pilot direct and v1 false-safes pointed to appendix.
- **C075** ('no verifier rule can see' gemma weekly error): now 'none of our verifier rules catches this'.
- **C078** (pilot 'no harm' reading): removed; now says gemma falls well below the null contract under practical labels.
- **C080** ('purpose pairs need both'): now: replacing policies fixes 6 to 12 of 12 purpose pairs depending on run.
- **C081-C084** ('one rule at a time'): now 'selected groups of rules'.
- **C088** (token cost coverage): states 16 compile calls and 94 of 95 logged direct questions.
- **C089-C090** (luna break-even and timing scope): 0.10 on both splits; 1.1-2.6 over pilot and transfer routes, about 1.2 on transfer; timing includes two verifier arms.
- **C100-C101** (first-prompt false-safe scope): 'no false-safe call on these two splits'; ranges over runs and arms.
- **C103** (0.70-0.77): corrected to 0.71-0.77 (67/95), across verifier arms.
- **C104-C106** (combination zero-FS scope): restricted to deepseek-flash transfer runs.
- **C027** (modality labels and human check): modality labels now stated as coming from hand contracts without a separate human check (benchmark, ethics, limitations).

Raw reviewer response: `.aris/traces/paper-claim-audit/2026-12-20_run02/response.md`.
