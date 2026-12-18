"""L2/L3 (D-011): direct LLM QA baselines on the E0 pilot. One call per item; the model answers both regimes.
--mode docs: the route's registered documentation is in the prompt (L2). --mode closed: no documentation (L3).
Unparseable answers are scored as INVALID (wrong, never false-safe) and counted."""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from routepit.compilation.llm_compiler import docs_block
from routepit.compilation.rule_compiler import ROUTES
from routepit.evaluation.metrics import cluster_bootstrap, mcnemar_exact, point_metrics
from routepit.llm import prompts
from routepit.llm.codex_chat import BudgetExceeded, Codex, UsageLimit, parse_json

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments/llm"
BASE = ROOT / "experiments/baselines"
VALID = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}


def prompt(item, mode, assumption_block):
    rec = {k: v for k, v in item["record"].items() if k != "observation_sha256"}
    kw = dict(question=item["question"], record=json.dumps(rec), query=json.dumps(item["query"]), assumption_block=assumption_block)
    if mode == "closed":
        return prompts.QA_CLOSED.format(**kw)
    fam, route = item["family"], item["query"]["route"]
    docs = (docs_block(fam, route)[0] if (fam, route) in ROUTES else
            "(No external documentation: this route is the user's own internal store; the record's local_receipt_utc is when the system logged receipt.)")
    return prompts.QA_DOCS.format(docs=docs, **kw)


INFRA = ("TimeoutExpired", "timed out after", "codex exec failed", "empty model output")


def score(items, raw, mode, budget):
    """Metrics from raw replies. Codex/infra errors are counted apart from unparseable model replies;
    both score as INVALID (wrong, never false-safe). FCR is also given with INVALID excluded."""
    preds = {reg: {k: (v.get(reg) if v.get(reg) in VALID else "INVALID") for k, v in raw.items()} for reg in ("strict", "practical")}
    errs = [v.get("error", "") for v in raw.values() if "error" in v]
    ra = json.loads((BASE / "preds_pilot_route_agnostic.json").read_text())
    res = {"status": "DRAFT-PILOT (labels unverified)", "stage": "L2" if mode == "docs" else "L3", "mode": mode, "budget": budget,
           "n_infra_errors": sum(any(t in e for t in INFRA) for e in errs),
           "n_invalid": {reg: sum(v == "INVALID" for v in p.values()) for reg, p in preds.items()}, "resolution": {}}
    for reg, p in preds.items():
        m = point_metrics(items, p, reg)
        m["ci95"] = cluster_bootstrap(items, p, reg)
        m["mcnemar_vs_route_agnostic"] = dict(zip(("b", "c", "p"), mcnemar_exact(items, p, ra[reg], reg)))
        unres = [i["id"] for i in items if i["labels"][reg] == "UNRESOLVED" and p[i["id"]] != "INVALID"]
        m["fcr_excluding_invalid"] = sum(p[k] != "UNRESOLVED" for k in unres) / len(unres) if unres else None
        res["resolution"][reg] = m
    return res, preds


def report(res):
    for reg, m in res["resolution"].items():
        print(reg, {k: round(v, 3) for k, v in m.items() if isinstance(v, float)}, m["mcnemar_vs_route_agnostic"])
    print("invalid", res["n_invalid"], "infra", res["n_infra_errors"], json.dumps(res["budget"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["docs", "closed"], required=True)
    ap.add_argument("--max-calls", type=int, required=True)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--rescore", action="store_true", help="recompute metrics from raw_*.json; no calls")
    a = ap.parse_args()
    items = [json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    assumptions = json.loads((ROOT / "benchmarks/pilot/assumptions.json").read_text(encoding="utf-8"))
    ablock = prompts.ASSUMPTION_BLOCK.format(assumptions="\n".join(f"  {k}: {v}" for k, v in assumptions.items()))
    tag = f"llm_qa_{a.mode}"
    if a.rescore:
        raw = json.loads((OUT / f"raw_{tag}.json").read_text(encoding="utf-8"))
        old = json.loads((OUT / f"results_{tag}.json").read_text(encoding="utf-8"))
        res, preds = score(items, raw, a.mode, old["budget"])
        (OUT / f"preds_pilot_{tag}.json").write_text(json.dumps(preds, indent=0), encoding="utf-8")
        (OUT / f"results_{tag}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        report(res)
        return
    run_items = items[: a.limit] if a.limit else items
    cx = Codex(max_calls=a.max_calls)

    def one(i):
        try:
            return i["id"], parse_json(cx.ask(prompt(i, a.mode, ablock)))
        except (BudgetExceeded, UsageLimit):
            raise
        except Exception as e:
            return i["id"], {"error": f"{type(e).__name__}: {e}"[:300]}

    with ThreadPoolExecutor(a.workers) as ex:
        raw = dict(ex.map(one, run_items))
    if a.limit:
        print(json.dumps(raw, indent=1)[:3000], json.dumps(cx.summary()))
        return
    res, preds = score(items, raw, a.mode, cx.summary())
    (OUT / f"raw_{tag}.json").write_text(json.dumps(raw, indent=0, ensure_ascii=False), encoding="utf-8")
    (OUT / f"preds_pilot_{tag}.json").write_text(json.dumps(preds, indent=0), encoding="utf-8")
    (OUT / f"results_{tag}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    report(res)


if __name__ == "__main__":
    main()
