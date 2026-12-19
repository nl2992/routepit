"""Second model family (D-032): gpt-6-luna vs qwen3:8b on the transfer split and perturbation set 2, from existing
prediction files only. Writes experiments/analysis/results_second_family.json."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from routepit.evaluation.metrics import swap_pairs  # noqa: E402

TD, PD = ROOT / "experiments/transfer", ROOT / "experiments/perturb"
items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
pairs = swap_pairs(items)
load = lambda p: json.loads(p.read_text())  # noqa: E731


def tr(pred, reg):
    n = len(items)
    acc = sum(pred[reg][i["id"]] == i["labels"][reg] for i in items) / n
    fs = sum(pred[reg][i["id"]] == "AVAILABLE" and i["labels"][reg] != "AVAILABLE" for i in items) / n
    both = sum(pred[reg][b["id"]] == b["labels"][reg] and pred[reg][v["id"]] == v["labels"][reg] for b, v in pairs)
    purp = [(b, v) for b, v in pairs if v["variant_dim"].startswith("purpose")]
    pboth = sum(pred[reg][b["id"]] == b["labels"][reg] and pred[reg][v["id"]] == v["labels"][reg] for b, v in purp)
    return {"acc": round(acc, 3), "false_safe": round(fs, 3), "pairs_both_right": both, "n_pairs": len(pairs),
            "purpose_pairs_both_right": pboth, "n_purpose_pairs": len(purp)}


def record_gain(p1, p0, reg, B=2000, seed=0):
    recs = sorted({i["base_id"] for i in items})
    g = {}
    for r in recs:
        s = [i for i in items if i["base_id"] == r]
        g[r] = (sum(p1[reg][i["id"]] == i["labels"][reg] for i in s) - sum(p0[reg][i["id"]] == i["labels"][reg] for i in s)) / len(s)
    rng = random.Random(seed)
    boots = sorted(sum(g[rng.choice(recs)] for _ in recs) / len(recs) for _ in range(B))
    return {"better": sum(v > 0 for v in g.values()), "worse": sum(v < 0 for v in g.values()), "n_records": len(recs),
            "mean_gain": round(sum(g.values()) / len(recs), 3), "ci95_descriptive": [round(boots[int(.025 * B)], 3), round(boots[int(.975 * B)], 3)]}


out = {"transfer": {}, "transfer_gain_vs_same_family_qa": {}, "perturb2": {}, "budget": {}}
for fam, mt in (("gpt-6-luna", ""), ("qwen3-8b", "_qwen3-8b")):
    qa = load(TD / f"preds_transfer_llm_qa_docs{mt}.json")
    out["transfer"][f"{fam}:direct_qa"] = {reg: tr(qa, reg) for reg in ("strict", "practical")}
    for v, sfx in (("v0", ""), ("v1", "_v1")):
        for r in (0, 1):
            p = load(TD / f"preds_transfer_llm_compiler{sfx}{mt}_r{r}.json")
            out["transfer"][f"{fam}:{v}_r{r}"] = {reg: tr(p, reg) for reg in ("strict", "practical")}
            out["transfer_gain_vs_same_family_qa"][f"{fam}:{v}_r{r}"] = {reg: record_gain(p, qa, reg) for reg in ("strict", "practical")}
    # perturbation set 2: accuracy, accuracy without the weekly template, flip-pair accuracy
    p2 = [json.loads(l) for l in (ROOT / "benchmarks/perturb2/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    four = [i for i in p2 if i["template"] != "p4_weekly"]
    res_c = load(PD / f"results_perturb_p2_v1{mt}_llm_compiler.json")
    for r in (0, 1):
        p = load(PD / f"preds_perturb_p2_v1{mt}_llm_compiler_r{r}.json")
        p = p.get("doc", p)
        run = res_c["runs"][r]
        out["perturb2"][f"{fam}:v1_r{r}"] = {"acc": round(run["accuracy"], 3), "acc4": round(sum(p[i["id"]] == i["labels"]["doc"] for i in four) / len(four), 3),
                                             "false_safe": round(run["false_safe_rate"], 3), "flip_pair_acc": round(run["flip_pair_accuracy"], 3),
                                             "parse_errors": run["parse_errors"]}
    res_q = load(PD / f"results_perturb_p2{mt}_llm_qa_docs.json")
    p = load(PD / f"preds_perturb_p2{mt}_llm_qa_docs.json")
    p = p.get("doc", p)
    out["perturb2"][f"{fam}:direct_qa"] = {"acc": round(res_q["accuracy"], 3), "acc4": round(sum(p[i["id"]] == i["labels"]["doc"] for i in four) / len(four), 3),
                                           "false_safe": round(res_q["false_safe_rate"], 3), "flip_pair_acc": round(res_q["flip_pair_accuracy"], 3),
                                           "n_invalid": res_q["n_invalid"]}
    if mt:
        out["budget"] = {k: load(f)["budget"] for k, f in (("Q1", TD / "results_transfer_llm_compiler_qwen3-8b.json"), ("Q2", TD / "results_transfer_llm_compiler_v1_qwen3-8b.json"),
                                                           ("Q3", TD / "results_transfer_llm_qa_docs_qwen3-8b.json"), ("Q4", PD / "results_perturb_p2_v1_qwen3-8b_llm_compiler.json"),
                                                           ("Q5", PD / "results_perturb_p2_qwen3-8b_llm_qa_docs.json"))}
        out["transfer_invalid_qa"] = load(TD / "results_transfer_llm_qa_docs_qwen3-8b.json").get("n_invalid")
        out["transfer_parse_errors"] = {f"{v}_r{r['repeat']}": r["parse_errors"] for v, f in (("v0", "results_transfer_llm_compiler_qwen3-8b.json"), ("v1", "results_transfer_llm_compiler_v1_qwen3-8b.json"))
                                        for r in load(TD / f)["runs"]}
(ROOT / "experiments/analysis/results_second_family.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
