"""R20 (zero model calls, DEVELOPMENT): review R19 Set B from stored outputs only.
8  answers on the questions the null contract gets wrong (what reading documentation buys), and on the complement;
9  exact McNemar on false-safe calls (repair contracts vs direct) without the questions where the contract answer equals
   the null contract's answer;
10 per-record false-safe upper bounds (one-sided 95% Clopper-Pearson);
11 amortised deepseek-flash latency including compile time, from stored wall-time logs;
plus the share of compiled evidence quotes that are located in the documentation snapshot.
Reads labels, writes none."""
import json
import re
import sys
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import r19_tables as R19  # noqa: E402  (main is guarded)
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

V = ROOT / "experiments/v2"
FILES = set()


def load(rel):
    FILES.add(rel)
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def contract_answers(s, pfx, tg, split, run, cfg):
    f = f"experiments/v2/{pfx}_{split}{tg}_r{run}.json"
    return S.answers(s, S.contracts(s, load(f), cfg)) if (ROOT / f).exists() else None


# ---- 8 ----
def subset_table(data):
    out = {}
    for split, (s, P) in data.items():
        null = P["null contract"][0]
        for reg in s.regimes:
            gold = {i["id"]: i["labels"][reg] for i in s.items}
            wrong = [k for k in gold if null[reg][k] != gold[k]]
            right = [k for k in gold if null[reg][k] == gold[k]]
            adjudicated = {i["id"] for i in s.items if re.search(rf"ADJUDICATED {reg}:", i.get("label_status", ""))}
            rows = {}
            for name, runs in P.items():
                rows[name] = []
                for p in runs:
                    a = p[reg]
                    cell = {"right_on_null_wrong": sum(a.get(k) == gold[k] for k in wrong),
                            "false_safe_on_null_wrong": sum(a.get(k) == "AVAILABLE" != gold[k] for k in wrong),
                            "lost_on_null_right": sum(a.get(k) != gold[k] for k in right),
                            "right_total": sum(a.get(k) == gold[k] for k in gold),
                            "right_on_null_wrong_without_adjudicated": sum(a.get(k) == gold[k] for k in wrong if k not in adjudicated)}
                    assert cell["right_total"] == cell["right_on_null_wrong"] + len(right) - cell["lost_on_null_right"]
                    rows[name].append(cell)
            out[f"{split} {reg}"] = {"n": len(gold), "n_null_wrong": len(wrong), "n_null_right": len(right),
                                     "adjudicated_cells": len(adjudicated), "adjudicated_in_null_wrong": len(adjudicated & set(wrong)),
                                     "systems": rows}
    return out


# ---- 9 ----
def p_exact(b, c):
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2**n)


DIRECT = {("luna", "pilot"): "experiments/llm/preds_pilot_llm_qa_docs.json",
          ("luna", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs.json",
          ("deepseek", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json",
          ("deepseek", "heldout"): "experiments/v2/results_r6_heldout_direct_deepseek-flash.json",
          ("gemma", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs_gemma3-12b.json",
          ("gemma", "heldout"): "experiments/v2/results_r6_heldout_direct_gemma3-12b.json"}
TAG = {"luna": "", "deepseek": "_deepseek-flash", "gemma": "_gemma3-12b"}
for m, t in (("qwen3:8b", "qwen3-8b"), ("qwen3.5:4b", "qwen35-4b"), ("phi4-mini", "phi4-mini"), ("llama3.2:3b", "llama32-3b")):
    TAG[m] = "_" + t
    DIRECT[(m, "transfer")] = f"experiments/transfer/preds_transfer_llm_qa_docs_{t}.json"


def mcnemar(splits):
    out = {}
    for (m, split), f in DIRECT.items():
        s = splits[split]
        null = S.answers(s, S.contracts(s, {}, "none"))
        q = load(f)
        q = q.get("preds", q)
        for run in (0, 1):
            p = contract_answers(s, "specs_v21", TAG[m], split, run, "full")
            if p is None:
                continue
            for reg in s.regimes:
                fs = lambda a, i: a[reg].get(i["id"]) == "AVAILABLE" != i["labels"][reg]
                row = {}
                for key, items in (("all", s.items), ("contract_differs_from_null", [i for i in s.items if p[reg][i["id"]] != null[reg][i["id"]]])):
                    b = sum(fs(q, i) and not fs(p, i) for i in items)
                    c = sum(fs(p, i) and not fs(q, i) for i in items)
                    row[key] = {"n": len(items), "direct_only": b, "contract_only": c, "p": p_exact(b, c)}
                out[f"{m} {split} r{run} {reg}"] = row
    r7 = load("experiments/v2/results_r7_mcnemar_fs.json")["per_split"]
    names = {"luna": "luna v2.1", "deepseek": "deepseek v2.1", "gemma": "gemma v2.1"}
    for m, n in names.items():  # regression against R7
        for k, v in out.items():
            old = r7.get(k.replace(m, n, 1)) if k.startswith(m) else None
            if old:
                assert (old["direct_only"], old["contract_only"]) == (v["all"]["direct_only"], v["all"]["contract_only"]), k
    pooled = {}
    for k, v in out.items():
        m, split, run, reg = k.split()
        if m not in names or (m, split) == ("deepseek", "heldout"):  # R7's pool
            continue
        for key, x in v.items():
            y = pooled.setdefault(f"{run} {reg} {key}", {"n": 0, "direct_only": 0, "contract_only": 0})
            for z in y:
                y[z] += x[z]
    for v in pooled.values():
        v["p"] = p_exact(v["direct_only"], v["contract_only"])
    return {"per_split": out, "pooled_r7_models": pooled}


# ---- 10 ----
def cp_upper(k, n, alpha=0.05):
    lo, hi = k / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        cdf = sum(comb(n, i) * mid**i * (1 - mid)**(n - i) for i in range(k + 1))
        lo, hi = (mid, hi) if cdf > alpha else (lo, mid)
    return round(hi, 4)


def record_bounds(splits):
    out = {}
    for m, names in (("deepseek", ("pilot", "heldout", "transfer")), ("luna", ("pilot", "transfer")), ("gemma", ("pilot", "heldout", "transfer"))):
        for cfg in ("none", "full"):
            for run in (0, 1):
                recs, bad = set(), {"strict": set(), "practical": set()}
                q = 0
                per_split = {}
                for split in names:
                    s = splits[split]
                    p = contract_answers(s, "specs_v21", TAG[m], split, run, cfg)
                    q += len(s.items)
                    for i in s.items:
                        key = (split, i["base_id"])
                        recs.add(key)
                        for reg in s.regimes:
                            if p[reg][i["id"]] == "AVAILABLE" != i["labels"][reg]:
                                bad[reg].add(key)
                    n = len({i["base_id"] for i in s.items})
                    per_split[split] = {reg: {"records": n, "records_with_false_safe": sum(k[0] == split for k in bad[reg])} for reg in bad}
                for reg in bad:
                    out[f"{m} {cfg} r{run} {reg}"] = {"questions": q, "records": len(recs), "records_with_false_safe": len(bad[reg]),
                                                      "upper95_per_record": cp_upper(len(bad[reg]), len(recs)),
                                                      "by_split": {sp: dict(v[reg], upper95=cp_upper(v[reg]["records_with_false_safe"], v[reg]["records"]))
                                                                   for sp, v in per_split.items()}}
    return out


# ---- 11 ----
def latency(splits):
    s = splits["transfer"]
    routes = len(s.units())
    rows = [json.loads(line) for line in (V / "cost_K1_deepseek-flash.jsonl").read_text(encoding="utf-8").splitlines()]
    FILES.add("experiments/v2/cost_K1_deepseek-flash.jsonl")
    comp = [x["wall_s"] for x in rows if x["split"] == "transfer"]
    raw = load("experiments/v2/raw_t3b_grid_deepseek-flash.json")
    qa = [v["_wall_s"] for v in raw.values() if v["_wall_s"] > 0.5]  # uncached calls; cache hits are <= 0.04 s
    res = load("experiments/v2/results_t3b_dense_grid.json")["results"]
    ms = [v["ms_per_answer"] for k, v in res.items() if k.startswith("compiler")]
    pq = [json.loads(line)["wall_s"] for line in (V / "cost_b24_deepseek-flash.jsonl").read_text(encoding="utf-8").splitlines()]
    FILES.add("experiments/v2/cost_b24_deepseek-flash.jsonl")
    c, d, n = sum(comp) / len(comp), sum(qa) / len(qa), len(s.items)
    return {"compile_calls_logged": len(comp), "compile_calls_expected": 2 * routes, "compile_mean_s": round(c, 2), "routes": routes,
            "questions": n, "compile_pass_s": round(c * routes, 1), "direct_uncached_mean_s": round(d, 2), "direct_uncached_calls": len(qa),
            "resolve_ms_max": max(ms), "amortised_s_per_question": round(c * routes / n + max(ms) / 1000, 2),
            "break_even_questions_per_route": round(c / d, 2), "per_question_extraction_mean_s": round(sum(pq) / len(pq), 2),
            "per_question_extraction_calls": len(pq), "note": "compile and direct timings come from separate runs on different days"}


# ---- quotes ----
def quotes(splits):
    def walk(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "evidence_quote":
                    yield v
                else:
                    yield from walk(v)
        elif isinstance(o, list):
            for v in o:
                yield from walk(v)

    out = {}
    for split in ("pilot", "heldout", "transfer"):
        s = splits[split]
        units = {u["unit_id"]: u for u in s.units()}
        for run in (0, 1):
            specs = load(f"experiments/v2/specs_v21_{split}_deepseek-flash_r{run}.json")
            total = found = empty = 0
            for unit, sp in specs.items():
                for q in walk(sp):
                    if not q:
                        empty += 1
                        continue
                    total += 1
                    found += s.store.locate(q, units[unit]["docs"]) is not None
            out[f"{split} r{run}"] = {"quotes": total, "located": found, "empty": empty}
    return out


def main():
    data = {n: R19.systems(n) for n in ("transfer", "heldout")}
    splits = {n: v2_splits.get(n) for n in ("pilot", "heldout", "transfer")}
    for n, (s, P) in data.items():
        splits[n] = s
    res = {"note": "zero calls; DEVELOPMENT; see module docstring", "null_wrong_subset": subset_table(data), "mcnemar_excluding_null": mcnemar(splits),
           "record_bounds": record_bounds(splits), "latency_deepseek_transfer": latency(splits), "quotes_deepseek_contracts": quotes(splits)}
    write_result(V / "results_r20_setb.json", res, stamp("R20-setb", "transfer", sorted(FILES | R19.USED) + ["benchmarks/pilot/cases.jsonl",
                 "benchmarks/heldout/cases.jsonl", "benchmarks/transfer/cases.jsonl"], model="mixed", prompt_id="COMPILER_V2_1", calls=0))

    def rng(rows, k):
        v = [x[k] for x in rows]
        return str(v[0]) if min(v) == max(v) else f"{min(v)}-{max(v)}"
    for slot, x in res["null_wrong_subset"].items():
        print(slot, "null wrong", x["n_null_wrong"], "right", x["n_null_right"], "adj", x["adjudicated_cells"], x["adjudicated_in_null_wrong"])
        for name, rows in x["systems"].items():
            print(f"   {name:24s} right {rng(rows,'right_on_null_wrong')} fs {rng(rows,'false_safe_on_null_wrong')} lost {rng(rows,'lost_on_null_right')} noadj {rng(rows,'right_on_null_wrong_without_adjudicated')}")
    for k, v in res["mcnemar_excluding_null"]["per_split"].items():
        a, b = v["all"], v["contract_differs_from_null"]
        print(k, f"all {a['direct_only']}/{a['contract_only']} p={a['p']:.2g} | excl n={b['n']} {b['direct_only']}/{b['contract_only']} p={b['p']:.2g}")
    for k, v in res["mcnemar_excluding_null"]["pooled_r7_models"].items():
        print("pooled", k, v)
    for k, v in res["record_bounds"].items():
        print(k, v["records"], v["records_with_false_safe"], v["upper95_per_record"], {sp: (y["records"], y["records_with_false_safe"], y["upper95"]) for sp, y in v["by_split"].items()})
    print(res["latency_deepseek_transfer"])
    print(res["quotes_deepseek_contracts"])


if __name__ == "__main__":
    main()
