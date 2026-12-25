# LLM call ledger

| Date | Stage | Model / effort | Declared cap | Live calls | Notes |
|---|---|---|---|---|---|
| 2026-12-18 | L0 smoke | gpt-6-luna / low | 2 | 1 | D-011; JSON OK |
| 2026-12-18 | L1 LLM compiler | gpt-6-luna / low | 30 | 27 | 9 routes x 3 repeats; 0 parse errors; results_llm_compiler.json |
| 2026-12-18 | L2 direct QA + docs | gpt-6-luna / low | 190 | 181 | 2-item check + 179 in full run; 0 invalid, 0 infra errors |
| 2026-12-18 | L3 closed-book QA | gpt-6-luna / low | 190 | 181 | 0 invalid, 0 infra errors |
| **Total (D-011)** | | | **412** | **390** | no cap hit; no usage-limit event |
| 2026-12-18 | L4 held-out LLM compiler | gpt-6-luna / low | 30 | 24 | 8 routes x 3; D-015 |
| 2026-12-18 | L5 held-out direct QA + docs | gpt-6-luna / low | 90 | 86 | 0 invalid; D-015 |
| 2026-12-18 | L6 perturbation LLM compiler | gpt-6-luna / low | 40 | 32 | 16 docs x 2; D-017 |
| 2026-12-18 | L7 perturbation direct QA + docs | gpt-6-luna / low | 125 | 120 | 0 invalid; D-017 |
| **Total to date** | | | **697** | **652** | no cap hit |
| 2026-12-18 | L8 v1 pilot (dev) | gpt-6-luna / low | 20 | 18 | 9 x 2; D-020 |
| 2026-12-18 | L9 v1 held-out | gpt-6-luna / low | 20 | 16 | 8 x 2; D-020 |
| 2026-12-18 | L10 v1 perturb1 (dev) | gpt-6-luna / low | 35 | 32 | 16 x 2; D-020 |
| 2026-12-18 | L11 v0 perturb2 | gpt-6-luna / low | 40 | 34 | 17 x 2; D-020 |
| 2026-12-18 | L12 v1 perturb2 (test) | gpt-6-luna / low | 40 | 34 | 17 x 2; D-020 |
| 2026-12-18 | L13 QA perturb2 | gpt-6-luna / low | 115 | 110 | 0 invalid; D-020 |
| **Total to date** | | | **967** | **896** | no cap hit |
| 2026-12-18 | A1 paper-claim-audit reviewer | gpt-6.1-sol / medium | 2 | 2 | call 1 blocked by sandbox (no file reads); call 2 files inlined |
| 2026-12-18 | A2 ARIS auto-review-loop reviewer (paper) | gpt-6.1-sol / medium | 3 | 3 | 3 rounds: 4, 6, 6; cap reached, no positive verdict |
| 2026-12-18 | T1 transfer compiler v0 | gpt-6-luna / low | 20 | 16 | 8 x 2; D-028 |
| 2026-12-18 | T2 transfer compiler v1 | gpt-6-luna / low | 20 | 16 | 8 x 2; D-028 |
| 2026-12-18 | T3 transfer direct QA + docs | gpt-6-luna / low | 105 | 95 | 0 invalid; D-028 |
| **Model runs total to date** | | | **1112** | **1023** | no cap hit |
| 2026-12-18 | A3 ARIS auto-review-loop reviewer (paper, after transfer split) | gpt-6.1-sol / medium | 3 | 3 | fresh run; files inlined; scores 4, 5, 5 |
| 2026-12-18 | Q0 smoke test (second family) | qwen3:8b via Ollama, think off | 2 | 1 | D-032; 6,825 prompt tokens fit |
| 2026-12-18 | Q1 transfer compiler v0 x2 | qwen3:8b via Ollama | 20 | 16 | D-032; 0 parse errors |
| 2026-12-18 | Q2 transfer compiler v1 x2 | qwen3:8b via Ollama | 20 | 15 | D-032; 1 cache hit from Q0 |
| 2026-12-18 | Q3 transfer direct QA + docs | qwen3:8b via Ollama | 105 | 95 | D-032; 0 invalid; strict all UNRESOLVED |
| 2026-12-18 | Q4 perturb set 2 compiler v1 x2 | qwen3:8b via Ollama | 40 | 34 | D-032; 0 parse errors |
| 2026-12-18 | Q5 perturb set 2 direct QA + docs | qwen3:8b via Ollama | 120 | 110 | D-032; 0 invalid; all UNRESOLVED |
| **Second family total (D-032)** | | | **307** | **271** | no cap hit |
| 2026-12-19 | A4 ARIS auto-review-loop reviewer (paper, run 3) | gpt-6.1-sol / medium | 3 | 3 | D-034; files inlined |
| 2026-12-19 | T4 transfer decomposed direct QA + docs | gpt-6-luna / low | 95 | 95 | D-035; one call per item, 0 invalid, cap reached exactly, not exceeded |
| 2026-12-19 | T5 transfer decomposed direct QA v2 + docs | gpt-6-luna / low | 95 | 95 | D-037; one call per item, 0 invalid, cap reached exactly |
| 2026-12-19 | T6 perturb set 2 (no weekly) decomposed direct QA v2 | gpt-6-luna / low | 92 | 92 | D-037; one call per item, 0 invalid, cap reached exactly |
| 2026-12-19 | V1 v2 compiler (COMPILER_V2), 5 dev splits x 2 repeats | gpt-6-luna / low | 142 | 142 | D-043; 0 parse errors; cap reached exactly, not exceeded |
| 2026-12-19 | V2 v2 compiler v2.1 (COMPILER_V2_1), 5 dev splits x 2 repeats | gpt-6-luna / low | 142 | 142 | D-046; 0 parse errors; cap reached exactly, not exceeded |
| 2026-12-19 | S0 smoke D2 (longest compile prompt) | gemma3:12b via Ollama | 1 | 1 | D-048; OK: 7,408 prompt tokens fit 16k, 60 s, parsed |
| 2026-12-19 | S0 smoke D2 (longest compile prompt) | deepseek-flash API | 1 | 1 | D-048; OK: 7,374 prompt + 9,242 completion tokens, 40 s, parsed |
| 2026-12-19 | G1 v2.1 compiler, 5 dev splits x 2 | gemma3:12b via Ollama | 142 | 141 | D-048; +1 cache hit from S0; 1 parse error (transfer r1); max 7,894 prompt tokens |
| 2026-12-19 | G2 transfer direct QA + docs | gemma3:12b via Ollama | 95 | 95 | D-048; cap reached exactly; max 6,452 prompt tokens |
| 2026-12-19 | K1 v2.1 compiler, 5 dev splits x 2 | deepseek-flash API | 142 | 141 | D-048; +1 cache hit from S0; 0 parse errors; 292,775 prompt + 153,593 completion tokens |
| 2026-12-19 | K2 transfer direct QA + docs | deepseek-flash API | 95 | 95 | D-048; cap reached exactly; 316,220 prompt + 187,629 completion tokens |
| **D2 total (D-048)** | | | **476** | **473** | 2 smoke + 141 + 95 + 141 + 95 live; 2 compile calls served from the smoke cache; no cap hit |
| 2026-12-20 | D-053 declaration of Arm B (v2-core) for C3 | deepseek-flash API | 0 now; at C3 2 x compile units, max 200 (+ direct QA max 300) | 0 | D-053; no calls made; row reserved so the C3 cap is fixed before Hard exists |
| 2026-12-20 | E2 paper-claim-audit reviewer (v2 rewrite) | gpt-6.1-sol / medium | 1 | 1 | D-055; files inlined; zero-context; raw FAIL, fixes in PAPER_CLAIM_AUDIT.md |
| 2026-12-20 | 06b neutral doc headers, v2.1 compiler, perturb+perturb2+modality x 2 | deepseek-flash API | 110 | 108 | D-056; 0 parse errors, 0 cache hits; 163,560 prompt + 68,387 completion tokens |
| 2026-12-20 | 06b neutral doc headers, v2.1 compiler, perturb+perturb2+modality x 1 | gpt-6-luna / low | 56 | 54 | D-056; 0 parse errors, 0 cache hits |
| 2026-12-20 | V3-07 decomposed direct QA v3 (validity polarity), transfer | gpt-6-luna / low | 95 | 95 | D-057; cap reached exactly as planned; 0 parse errors |
| 2026-12-20 | V3-07 decomposed direct QA v3 (validity polarity), transfer | deepseek-flash API | 95 | 95 | D-057; cap reached exactly as planned; 4 errors scored INVALID (2 truncated at 16,000 tokens, 2 connection resets), no reruns; 344,594 prompt + 576,750 completion tokens |
| 2026-12-20 | V3-21 bounded model repair, flagged v2.1 fields (5 dev splits x 2 runs) | gpt-6-luna / low | 6 | 4 | D-059; all 4 replies parsed |
| 2026-12-20 | V3-21 bounded model repair | deepseek-flash API | 0 | 0 | D-059; no flagged fields, not run |
| 2026-12-20 | V3-21 bounded model repair | gemma3:12b (local Ollama) | 30 | 25 | D-059; 1 reply unparseable (field kept, handled by deterministic verifier) |
| 2026-12-20 | V3-24 query-specific extraction, transfer x 1 | deepseek-flash API | 97 | 95 | D-061; 1 parse error; 420,859 prompt + 315,808 completion tokens |
| 2026-12-20 | V3-25 clause-level NLI, transfer x 1 | deepseek-flash API | 97 | 95 | D-063; 1 connection reset scored INVALID; 345,656 prompt + 749,293 completion tokens |
| 2026-12-20 | V3-26 direct QA with equivalent verifier, transfer x 1 | deepseek-flash API | 97 | 95 | D-064; 1 parse error; 338,490 prompt + 365,652 completion tokens |
| 2026-12-20 | V3-T3b dense cutoff grid, direct QA, 14 base questions x 9 times + 28 repeats | deepseek-flash API | 160 | 133 | D-065; + 21 cache hits (154 answers); 0 parse errors; 424,099 prompt + 238,207 completion tokens |
| 2026-12-20 | M4 paper-claim-audit reviewer (after RQ restructure) | gpt-6.1-sol / medium | 1 | 1 | D-069; files inlined; zero-context; verdict FAIL -> fixed (paper/PAPER_CLAIM_AUDIT_M4.md) |
| 2026-12-20 | V4-P1.3b-ii cache-friendly direct QA (docs first), transfer x 1 | deepseek-flash API | 97 | 95 | D-083/D-086; 0 invalid; 318,141 prompt (77% cache hits) + 127,239 completion tokens |
| 2026-12-22 | W3 anti-defensive writing reviewer | gpt-6.1-sol / medium | 1 | 1 (failed) | D-102; usage limit hit, no output; REVIEW_UNAVAILABLE |
| 2026-12-22 | W3b anti-defensive writing reviewer (retry after reset) | gpt-6.1-sol / medium | 1 | 1 | D-103, D-106; 21 accepted, 1 partly, 1 declined |
| 2026-12-22 | ARIS-R1 manuscript-only review (loop) | gpt-6.1-sol / medium | 1 | 1 (failed) | D-113; usage limit until 2026-12-26 17:00, no output, REVIEW_UNAVAILABLE; PDF text inlined; trace .aris/traces/auto-review-loop/2026-12-22_run04 |
| 2026-12-22 | ARIS-W1 frozen v2.1 compiler on held-out split, 8 units x 2 | deepseek-flash API | 18 | 16 | D-116; 0 parse errors; 73,410 prompt + 53,508 completion tokens |
| 2026-12-22 | ARIS-W7a v2.1 compiler, transfer x 2 | deepseek-v4-pro API | 18 | 16 | D-119; 0 parse errors; 68,928 prompt + 103,790 completion tokens |
| 2026-12-22 | ARIS-W7b transfer direct QA + docs | deepseek-v4-pro API | 97 | 95 | D-119; 2 unparseable; 318,271 prompt + 351,698 completion tokens |
| 2026-12-22 | ARIS-R3 transfer direct plain_r1 | deepseek-flash API | 97 | 81 (+14 cache) | D-129; complete |
| 2026-12-22 | ARIS-R3 transfer direct docsfirst_r1 | deepseek-flash API | 97 | 95 | D-129; 19 HTTP 402 (account balance); incomplete, not analysed |
| 2026-12-22 | ARIS-R3 transfer direct plain_conv | deepseek-flash API | 97 | 95 | D-129; 91 HTTP 402 (account balance); incomplete, not analysed |
| ARIS-R6 held-out compile (v2.1, frozen) | gemma3:12b local Ollama | 18 | pending | D-138 |
| ARIS-R6 held-out direct QA_DOCS | gemma3:12b local Ollama | 88 | pending | D-138 |
| R7 registered replication (compile v2.1 + direct, transfer and held-out) | qwen3:8b, qwen3.5:4b, phi4-mini, llama3.2:3b local Ollama | 884 | done: 852 (128 compile, 380 transfer direct incl. 95 from the qwen3:8b rerun that failed at write and is not analysed, 344 held-out direct); no cap hit | D-140, D-146 |
| (result) ARIS-R6 held-out compile + direct | gemma3:12b local | 16/18 + 86/88 used | done | D-141 |
| R8 held-out compile v2.1 (after 2026-12-26 17:00) | gpt-6-luna low | 18 | pending | D-143 |
| 2026-12-23 | K-H1 held-out direct, documentation-first | deepseek-flash API | 90 | 86 | D-161, D-162; 0 errors, 0 cache hits; 336,314 prompt + 58,462 completion tokens |
| 2026-12-23 | K-H2 held-out direct, plain QA_DOCS | deepseek-flash API | 90 | 86 | D-161, D-162; 0 errors, 0 cache hits; 336,400 prompt + 76,490 completion tokens |
| 2026-12-23 | K-T2 transfer direct, documentation-first run 2 | deepseek-flash API | 99 | 95 | D-161, D-162; 1 connection reset scored INVALID; 0 cache hits; 316,586 prompt + 130,771 completion tokens |
| 2026-12-23 | K-M1 modality direct, documentation-first | deepseek-flash API | 130 | 126 | D-161, D-162; 0 errors, 0 cache hits; 52,326 prompt + 48,570 completion tokens |
| 2026-12-23 | K-M2 modality clause-level NLI | deepseek-flash API | 130 | 126 | D-161, D-162; 0 errors, 0 cache hits; 59,100 prompt + 91,252 completion tokens |
| 2026-12-24 | K-M3 modality direct + compiler modality rubric | deepseek-flash API | 130 | 126 | D-165, D-166; 0 errors, 0 cache hits; 120,492 prompt + 51,410 completion tokens |
| 2026-12-24 | K-RC transfer + held-out direct, modality rules + conventions | deepseek-flash API | 189 | 181 | D-169, D-170; 0 errors, 0 cache hits; 776,087 prompt + 313,715 completion tokens |
| 2026-12-24 | K-M4 modality direct, Arm C prompt + time zone | deepseek-flash API | 130 | 126 | D-173, D-174; 0 errors, 0 cache hits; 138,636 prompt + 45,429 completion tokens |
| 2026-12-24 | K-M5 modality direct, documentation-first, neutral headers | deepseek-flash API | 129 | 126 | D-181, D-182; 0 errors, 0 cache hits; 51,858 prompt + 57,942 completion tokens |
| 2026-12-24 | K-M6 modality clause-level NLI, neutral headers | deepseek-flash API | 0 | 0 | D-181; not run: the prompts carry no document header (126/126 byte-identical to the sent prompts) |
| 2026-12-25 | K-M7 modality direct, Arm C prompt + time zone, neutral headers | deepseek-flash API | 130 | 126 | D-183, D-184; 0 errors, 0 cache hits; 138,168 prompt + 46,388 completion tokens |
