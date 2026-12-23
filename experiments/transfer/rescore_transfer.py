"""Rescore stored transfer LLM predictions against the current labels (zero model calls).
Updates only the 'resolution' metrics and n_invalid in results_transfer_llm_*.json; budgets and quotes are kept."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_transfer as T  # noqa: E402

OUT = T.OUT
items = [json.loads(l) for l in (T.ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
ra = json.loads((OUT / "preds_transfer_route_agnostic.json").read_text())
for f in sorted(OUT.glob("results_transfer_llm_*.json")):
    res = json.loads(f.read_text(encoding="utf-8"))
    stem = f.stem.replace("results_transfer_", "")
    if "runs" in res:
        for run in res["runs"]:
            p = json.loads((OUT / f"preds_transfer_{stem}_r{run['repeat']}.json").read_text())
            run["resolution"] = T.metrics(items, p, ra)
    else:
        p = json.loads((OUT / f"preds_transfer_{stem}.json").read_text())
        res["resolution"] = T.metrics(items, p, ra)
        res["n_invalid"] = {r: sum(v == "INVALID" for v in q.values()) for r, q in p.items()}
    res["status"] = "rescored on adjudicated labels (D-109), zero calls"
    f.write_text(json.dumps(res, indent=2), encoding="utf-8")
    r = res["runs"][0]["resolution"] if "runs" in res else res["resolution"]
    print(f.name, {k: round(v["accuracy"], 3) for k, v in r.items() if isinstance(v, dict) and "accuracy" in v})
