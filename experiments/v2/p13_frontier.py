"""ROADMAP_V4 P1.3a (RP4): offline accuracy-cost frontier across query counts. Zero model calls; DEVELOPMENT; transfer.

Cost model per route (one compile unit): C_compiler(n) = C0 * versions(n) + n * Cr, C_QA(n) = n * Cq, in deepseek-flash
API tokens. C0 = mean compile tokens per run (results_d3_deepseek_tokens.json) split across the 8 routes in proportion
to each route's logged prompt+reply characters (cost_K1); Cr = 0 tokens (deterministic resolution, ~0.15 ms);
Cq = mean direct-QA tokens per question (same file). versions(n) = 1 (fixed documentation) or ceil(n / k) when the
documentation changes every k queries (k = 10, 5), each change forcing a recompile.
Accuracy per query is each system's per-route accuracy on the stored transfer answers, assumed independent of n
(queries are drawn from the route's question mix); this is the stated assumption of the extrapolation.
Matched budget: direct QA gets the compiler's token budget for the same n queries, answers floor(B / Cq) of them and
leaves the rest UNRESOLVED (credited where gold is UNRESOLVED), as in ROADMAP_V3 28."""
import json
import math
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import v2_splits  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
from routepit.v2.verify import verify  # noqa: E402

V = ROOT / "experiments/v2"
NS = (1, 2, 5, 10, 25, 50, 100)
VERSIONS = {"fixed docs": None, "docs change every 10 queries": 10, "docs change every 5 queries": 5}


def main():
    s = v2_splits.get("transfer")
    units = {u["unit_id"]: u for u in s.units()}
    tok = json.loads((V / "results_d3_deepseek_tokens.json").read_text(encoding="utf-8"))
    c0_total = tok["compile_tokens"] / (tok["compile_calls"] / len(units))  # tokens per full compile run
    cq = tok["qa_tokens"] / tok["qa_calls"]
    chars = defaultdict(list)
    for l in (V / "cost_K1_deepseek-flash.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(l)
        if r["split"] == "transfer":
            chars[r["unit"]].append(r["prompt_chars"] + r["reply_chars"])
    mc = {u: sum(v) / len(v) for u, v in chars.items()}
    c0 = {u: c0_total * mc[u] / sum(mc.values()) for u in units}

    # per-item correctness of each system
    items = s.items
    route = {i["id"]: i["query"]["route"] for i in items}
    sysc = {}
    for r in (0, 1):
        specs = json.loads((V / f"specs_v21_transfer_deepseek-flash_r{r}.json").read_text(encoding="utf-8"))
        for mode in ("none", "repair_core"):
            P = {reg: {} for reg in s.regimes}
            for i in items:
                base, pub = s.base(i); unit = s.item_unit(i); tz, cal = s.ctx(i)
                sp = specs.get(unit, {}); sp = {} if "parse_error" in sp else sp
                c = verify(compile_contract(sp, base, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub), mode, s.store, units[unit]["docs"]).contract
                q = i["query"]
                for reg in s.regimes:
                    P[reg][i["id"]] = resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]), s.assumption(i, reg)).final
            sysc[f"compiler deepseek-flash {mode} r{r}"] = P
    for name, f in (("direct QA deepseek-flash", "preds_transfer_llm_qa_docs_deepseek-flash.json"),
                    ("decomposed direct QA deepseek-flash", "preds_transfer_llm_qa_decomposed_v3_deepseek-flash.json")):
        sysc[name] = json.loads((ROOT / "experiments/transfer" / f).read_text(encoding="utf-8"))

    out = {"cost_model": {"C0_tokens_per_route": {u: round(v) for u, v in c0.items()}, "C0_tokens_full_run": round(c0_total),
                          "Cq_tokens_per_question": round(cq), "Cr_tokens": 0,
                          "break_even_queries_per_route": {u: round(v / cq, 2) for u, v in c0.items()}},
           "frontier": {}}
    for reg in s.regimes:
        lab = {i["id"]: i["labels"][reg] for i in items}
        unres = defaultdict(list)
        for i in items:
            unres[route[i["id"]]].append(lab[i["id"]] == "UNRESOLVED")
        acc = {name: {u: sum(P[reg][k] == lab[k] for k in P[reg] if route[k] == u) / sum(route[k] == u for k in P[reg]) for u in units}
               for name, P in sysc.items()}
        rows = {}
        for vname, k in VERSIONS.items():
            for n in NS:
                ver = 1 if k is None else math.ceil(n / k)
                row = {}
                for name, a in acc.items():
                    if name.startswith("compiler"):
                        cost = sum(c0[u] * ver for u in units) / len(units) / n
                        row[name] = {"tokens_per_query": round(cost), "accuracy": round(sum(a.values()) / len(a), 3)}
                    else:
                        row[name] = {"tokens_per_query": round(cq), "accuracy": round(sum(a.values()) / len(a), 3)}
                        mb = []
                        for u in units:
                            answered = min(n, int(c0[u] * ver // cq))
                            ur = sum(unres[u]) / len(unres[u])
                            mb.append(answered / n * a[u] + (1 - answered / n) * ur)
                        row[name]["matched_budget_accuracy"] = round(sum(mb) / len(mb), 3)
                rows[f"{vname} | n={n}"] = row
        out["frontier"][reg] = rows
    out["note"] = ("zero calls; DEVELOPMENT; route-averaged accuracy (each of the 8 routes weighted equally); "
                   "extrapolation assumes per-query accuracy independent of n; prompt caching for direct QA is not modelled (P1.3b)")
    write_result(V / "results_p13_frontier.json", out,
                 stamp("V4-P1.3a-frontier", "transfer", ["benchmarks/transfer/cases.jsonl", "experiments/v2/results_d3_deepseek_tokens.json",
                                                         "experiments/v2/cost_K1_deepseek-flash.jsonl"], model="deepseek-flash", prompt_id="COMPILER_V2_1"))
    print(json.dumps(out["cost_model"], indent=1))
    for k, row in out["frontier"]["strict"].items():
        print(k, " | ".join(f"{n.split(' deepseek')[0]}: {v['tokens_per_query']}t {v['accuracy']}" + (f" mb{v['matched_budget_accuracy']}" if "matched_budget_accuracy" in v else "")
                            for n, v in row.items() if not n.endswith("r1")))


if __name__ == "__main__":
    main()
