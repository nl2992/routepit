"""ROADMAP_V3 28 and 28b (zero calls, DEVELOPMENT), transfer split.
28  matched budget: direct QA given only the compiler's token budget answers k of 95 questions (random subset) and
    must leave the rest UNRESOLVED; expected correct = k/95 * QA correct + (1 - k/95) * gold-UNRESOLVED count.
28b amortisation: model calls per route and per question, tokens (deepseek-flash, from API usage) or characters
    (gpt-6-luna proxy, from D3), compile wall time, deterministic resolve time, reuse per contract.
Inputs: results_d3_deepseek_tokens.json, results_d3_cost.json, results_m1_class_metrics.json."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
V = ROOT / "experiments/v2"
from routepit.v2.provenance import stamp, write_result  # noqa: E402

tok = json.loads((V / "results_d3_deepseek_tokens.json").read_text(encoding="utf-8"))
d3 = json.loads((V / "results_d3_cost.json").read_text(encoding="utf-8"))["splits"]["transfer"]
m1 = json.loads((V / "results_m1_class_metrics.json").read_text(encoding="utf-8"))["systems"]
items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
N, routes = len(items), len(d3["questions_per_route"])
unres = {reg: sum(i["labels"][reg] == "UNRESOLVED" for i in items) for reg in ("strict", "practical")}

out = {"budget": {}, "amortisation": {}}
# deepseek-flash: tokens
comp_per_run = tok["compile_tokens"] / 2  # two compile runs of 8 routes
qa_per_q = tok["qa_tokens"] / tok["qa_calls"]
k = int(comp_per_run // qa_per_q)
for reg in ("strict", "practical"):
    qa = m1["direct QA deepseek-flash"][reg]["correct"]
    exp = k / N * qa + (1 - k / N) * unres[reg]
    out["budget"][f"deepseek-flash {reg}"] = {
        "compiler_tokens_per_run": round(comp_per_run), "qa_tokens_per_question": round(qa_per_q), "qa_questions_affordable": k,
        "budget_matched_qa_expected_correct": round(exp, 1), "full_budget_qa_correct": qa,
        "compiler_correct_no_verifier": [m1[f"deepseek v2.1 no verifier r{r}"][reg]["correct"] for r in (0, 1)],
        "compiler_correct_repair": [m1[f"deepseek v2.1 repair r{r}"][reg]["correct"] for r in (0, 1)]}
# gpt-6-luna: characters
cc, qc = d3["total_compile_chars"], d3["total_qa_chars_for_benchmark"]
kl = int(cc // (qc / N))
for reg in ("strict", "practical"):
    qa = m1["direct QA luna"][reg]["correct"]
    out["budget"][f"gpt-6-luna {reg} (characters)"] = {
        "compiler_chars": cc, "qa_chars_per_question": round(qc / N), "qa_questions_affordable": kl,
        "budget_matched_qa_expected_correct": round(kl / N * qa + (1 - kl / N) * unres[reg], 1), "full_budget_qa_correct": qa,
        "compiler_correct_repair": [m1[f"luna v2.1 repair r{r}"][reg]["correct"] for r in (0, 1)]}
out["amortisation"] = {
    "routes": routes, "questions": N, "questions_per_contract": d3["questions_per_route"],
    "mean_questions_per_contract": round(N / routes, 2),
    "model_calls_per_run": {"compiler": routes, "direct_qa": N, "compiler_calls_per_question": round(routes / N, 3)},
    "deepseek_tokens": {"compile_per_run": round(comp_per_run), "qa_total_95": round(qa_per_q * N), "ratio": round(comp_per_run / (qa_per_q * N), 3)},
    "luna_chars": {"compile": cc, "qa_total": qc, "ratio": round(cc / qc, 3), "median_break_even_questions": d3["median_break_even"]},
    "luna_compile_wall_s_per_route": {r: v["compile_wall_s"] for r, v in d3["routes"].items()},
    "deterministic_ms_per_question": d3["deterministic_ms_per_question (convert+verify x2 arms+resolve)"],
    "not_measured": ["direct QA latency (cache does not log it)", "consistency over dense cutoff grids (T3, needs calls)"]}
write_result(V / "results_b28_budget_amortisation.json", {"note": "zero calls, DEVELOPMENT; transfer", **out},
             stamp("B28-budget-amortisation", "transfer", ["benchmarks/transfer/cases.jsonl", "experiments/v2/results_d3_cost.json", "experiments/v2/results_d3_deepseek_tokens.json"], model="mixed"))
print(json.dumps(out, indent=1))
