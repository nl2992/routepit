"""ROADMAP_V3 M1 (zero calls, DEVELOPMENT): per-class precision/recall, precision among AVAILABLE answers and
unresolved coverage for every transfer system (v2.1 compilers x arms x runs, direct QA, baselines)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

CL = ("AVAILABLE", "UNAVAILABLE", "UNRESOLVED")
s = v2_splits.get("transfer")
lab = {i["id"]: i["labels"] for i in s.items}
systems = {}
for m in ("luna v2.1", "deepseek v2.1", "gemma v2.1"):
    pfx, tg = S.MODELS[m]
    for cfg, arm in (("none", "no verifier"), ("full", "repair")):
        for r in (0, 1):
            specs = json.loads((ROOT / f"experiments/v2/{pfx}_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
            systems[f"{m} {arm} r{r}"] = S.answers(s, S.contracts(s, specs, cfg))
T = ROOT / "experiments/transfer"
for name, f in (("direct QA luna", "llm_qa_docs"), ("direct QA deepseek-flash", "llm_qa_docs_deepseek-flash"),
                ("direct QA gemma3:12b", "llm_qa_docs_gemma3-12b"), ("decomposed QA luna v2", "llm_qa_decomposed_v2"),
                ("null contract", "null_contract"), ("route-agnostic", "route_agnostic"), ("always UNAVAILABLE", "always_unavailable")):
    d = json.loads((T / f"preds_transfer_{f}.json").read_text(encoding="utf-8"))
    systems[name] = {reg: d[reg] for reg in ("strict", "practical")}


def metrics(p, reg):
    g = {k: lab[k][reg] for k in p}
    row = {"n": len(p), "correct": sum(p[k] == g[k] for k in p)}
    row["acc"] = round(row["correct"] / len(p), 2)
    for c in CL:
        pc = [k for k in p if p[k] == c]
        gc = [k for k in p if g[k] == c]
        tp = sum(g[k] == c for k in pc)
        row[c] = {"pred": len(pc), "gold": len(gc), "precision": round(tp / len(pc), 3) if pc else None,
                  "recall": round(tp / len(gc), 3) if gc else None}
    row["available_precision"] = row["AVAILABLE"]["precision"]
    row["unresolved_rate"] = round(sum(p[k] == "UNRESOLVED" for k in p) / len(p), 3)
    row["coverage"] = round(1 - row["unresolved_rate"], 3)
    dec = [k for k in p if p[k] in ("AVAILABLE", "UNAVAILABLE")]
    row["selective_acc"] = round(sum(p[k] == g[k] for k in dec) / len(dec), 3) if dec else None
    row["invalid"] = sum(p[k] not in CL for k in p)
    return row


out = {name: {reg: metrics(P[reg], reg) for reg in ("strict", "practical")} for name, P in systems.items()}
write_result(ROOT / "experiments/v2/results_m1_class_metrics.json", {"note": "zero calls, DEVELOPMENT; transfer split, 95 items", "systems": out},
             stamp("M1-class-metrics", "transfer", ["benchmarks/transfer/cases.jsonl"], model="mixed", prompt_id="COMPILER_V2_1"))
for reg in ("strict", "practical"):
    print(f"\n{reg}: system | acc | AV prec (pred/gold) | AV rec | UNAV P/R | UNRES P/R | coverage | selective acc")
    for name, R in out.items():
        r = R[reg]
        f = lambda x: "-" if x is None else f"{x:.2f}"
        print(f"{name:32s} {r["correct"]}/95 | {f(r['AVAILABLE']['precision'])} ({r['AVAILABLE']['pred']}/{r['AVAILABLE']['gold']}) | {f(r['AVAILABLE']['recall'])} | "
              f"{f(r['UNAVAILABLE']['precision'])}/{f(r['UNAVAILABLE']['recall'])} | {f(r['UNRESOLVED']['precision'])}/{f(r['UNRESOLVED']['recall'])} | {r['coverage']:.2f} | {f(r['selective_acc'])}")
