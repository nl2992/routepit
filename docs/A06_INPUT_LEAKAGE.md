# ROADMAP_V3 06: model-input leakage audit (zero calls)

Script: experiments/audit/a06_input_leakage.py -> experiments/audit/results_a06_input_leakage.json. Scope: all 2,334 cached prompts and the items of all six splits.

## Finding (real): document headers name the variant on the synthetic splits
Prompts list documentation as `=== <doc_id> ===`. On the perturbation sets and the modality set the doc id is the template plus a variant code, and several codes are readable:
- modality set: `__typical`, `__sched`, `__dateonly`, `__nlt`, `__by`, `__window`, `__window_para`. The header names the timing modality, which is what the item tests.
- perturbation set 1: `t2_lag__g10` vs `__t10` (guaranteed vs typical lag), `t3_lockup__n60_pub` vs `__n60_trade` (purpose; also stated in the question), `t4_bulk_api__nightly` vs `__same`, `t5_time_given__dateonly`.
- perturbation set 2: `p2_delay__t20` vs `__x20`, `p3_journalists__wd17_pub` vs `__wd17_trade`, `p4_weekly__batch` vs `__g2h`, `p5_noon__day`.
- a trailing `p` marks the paraphrased copy of a document.
54 distinct variant-coded headers appeared in 1,030 calls: gpt-6-luna compile 348 and direct QA 322, gemma3:12b compile 108, deepseek-flash compile 108, qwen3:8b QA 110 and compile 34.

Scope of the damage. The transfer split uses neutral provider document ids (e.g. `fr_public_inspection_about`), so the headline transfer results are unaffected. The pilot and held-out splits use the hand contracts and record fields, not variant-coded documents. Within each synthetic split every system saw the same headers, so between-system comparisons are on equal inputs, but absolute accuracy on the modality set and the perturbation sets may be inflated for every system. The header never adds information that the document body lacks (e.g. `__typical` body: "usually appear ... within a few hours"), but it offers a shortcut.

## Checked and clean
- No label, gold, label_status, variant_dim, base_id or template field appears in any system prompt. The one hit was the gpt-6.1-sol claim-audit reviewer prompt (results JSON), which is not a system under test.
- Record metadata keys hold source, dates, ids and versions only; no label words in any split's record fields.
- Question text: no label words, except `embargoed` in 32 perturbation set 2 questions, which is the route name ("embargoed copies for accredited journalists") on every item of that template, labels mixed (18 AVAILABLE, 14 UNAVAILABLE).
- Practical assumptions are rebuilt from the record and route (build_transfer.assumption_for; pilot/heldout assumptions.json), never from the label or cutoff.
- Document bodies use modality words (guaranteed, scheduled, no later than) as content, which is the phenomenon under test, not leakage.

## Follow-up
06b: rerun the synthetic splits with neutral doc ids (`doc_1`, `doc_2`, ...) as a robustness check, declared and capped; 06c: report the effect in the paper.
