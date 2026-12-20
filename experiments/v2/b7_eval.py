"""B7b: evaluate a v2 compiler stage (zero model calls). DEVELOPMENT numbers (D-040). Metrics fixed in D-043.
Usage: b7_eval.py --tag "" --repeats 2 [--specs-prefix specs_v2]  (tag e.g. _qwen3-8b)."""
import argparse
import json
import sys
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import v2_splits  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
from routepit.v2.verify import verify  # noqa: E402

ARMS = ("none", "reject", "repair")
A3A = {"observed": "observed_exact", "date_only": "date_only_interval", "no_earlier_than": "lower_bound_only", "scheduled": "lower_bound_only",
       "none": "none", "guaranteed_by": "guaranteed_by"}


def a3a_modality(tc):
    m = tc.modality
    if m == "guaranteed_window":
        return "guaranteed_window"
    if m == "typical":
        return "lower_bound_only" if tc.lower is not None else "typical_no_guarantee"
    return A3A.get(m, m)


COARSE_DRAFT = {"guaranteed_window": "upper_bounded", "observed_exact": "upper_bounded", "guaranteed_by": "upper_bounded", "date_only_interval": "date_only",
                "lower_bound_only": "lower_only", "scheduled": "lower_only", "typical_no_guarantee": "no_bound", "none": "no_bound", "route_not_described": "no_bound"}


def coarse_v2(tc):
    m = tc.modality
    if m in ("guaranteed_window", "guaranteed_by", "observed"):
        return "upper_bounded"
    if m == "date_only":
        return "date_only"
    if m in ("no_earlier_than", "scheduled") or (m == "typical" and tc.lower is not None):
        return "lower_only"
    return "no_bound"


def contracts(s, specs):
    units = {u["unit_id"]: u for u in s.units()}
    out, findings, model_repair = {}, Counter(), 0
    cache = {}
    for i in s.items:
        base, pub = s.base(i)
        unit = s.item_unit(i)
        if unit is None:
            c = base
        else:
            spec = specs.get(unit, {})
            spec = {} if "parse_error" in spec else spec
            tz, cal = s.ctx(i)
            c = compile_contract(spec, base, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub)
        arms = {"none": c}
        for arm in ("reject", "repair"):
            rep = verify(c, arm, s.store, units[unit]["docs"] if unit else [])
            arms[arm] = rep.contract
            if arm == "repair" and unit is not None and (unit, i["record"].get("record_id")) not in cache:
                cache[(unit, i["record"].get("record_id"))] = 1
                findings.update(f.cls for f in rep.findings)
                model_repair += len(rep.model_repair)
        out[i["id"]] = arms
    return out, dict(findings), model_repair


def answers(s, C):
    P = {f"{reg}:{arm}": {} for reg in s.regimes for arm in ARMS}
    for i in s.items:
        q = i["query"]
        t = datetime.fromisoformat(q["cutoff"])
        for reg in s.regimes:
            asm = s.assumption(i, reg)
            for arm in ARMS:
                P[f"{reg}:{arm}"][i["id"]] = resolve(C[i["id"]][arm], q["route"], q["recipient"], q["purpose"], t, asm).final
    return P


def score(s, P):
    lab = {i["id"]: i["labels"] for i in s.items}
    row = {}
    for k, p in P.items():
        reg = k.split(":")[0]
        n = len(p)
        row[k] = {"acc": round(sum(p[x] == lab[x][reg] for x in p) / n, 3),
                  "false_safe": round(sum(p[x] == "AVAILABLE" and lab[x][reg] != "AVAILABLE" for x in p) / n, 3),
                  "unresolved_rate": round(sum(p[x] == "UNRESOLVED" for x in p) / n, 3)}
    return row


def transfer_pairs(s, P):
    items = s.items
    base = {i["base_id"]: i for i in items if i["variant_dim"] is None}
    contested = {b["id"] for b in base.values() if b["query"]["route"] in ("usda_wasde_lockup", "dbt_prerelease")}
    pairs = [(base[i["base_id"]]["id"], i["id"], "route" if i["variant_dim"].startswith("route") else "purpose") for i in items
             if (i["variant_dim"] or "").startswith(("route:", "purpose:")) and i["query"]["cutoff"] == base[i["base_id"]]["query"]["cutoff"]]
    lab = {i["id"]: i["labels"] for i in items}
    out = {}
    for k, p in P.items():
        reg = k.split(":")[0]
        ok = lambda a, b: p[a] == lab[a][reg] and p[b] == lab[b][reg]
        nc = [(a, b, kk) for a, b, kk in pairs if a not in contested]
        out[k] = {"pairs": f"{sum(ok(a, b) for a, b, _ in pairs)}/{len(pairs)}",
                  "purpose_pairs": f"{sum(ok(a, b) for a, b, kk in pairs if kk == 'purpose')}/{sum(kk == 'purpose' for *_, kk in pairs)}",
                  "pairs_without_contested_bases": f"{sum(ok(a, b) for a, b, _ in nc)}/{len(nc)}",
                  "purpose_variants_correct": f"{sum(p[b] == lab[b][reg] for a, b, kk in pairs if kk == 'purpose')}/{sum(kk == 'purpose' for *_, kk in pairs)}"}
    return out


def flip_pairs(s, P):
    pairs = [json.loads(l) for l in (ROOT / f"benchmarks/{s.name}/pairs.jsonl").read_text(encoding="utf-8").splitlines()]
    lab = {i["id"]: i["labels"]["doc"] for i in s.items}
    out = {}
    for arm in ARMS:
        p = P[f"doc:{arm}"]
        by = Counter(); tot = Counter()
        for x in pairs:
            k = x["kind"]
            tot[k] += 1
            by[k] += p[x["a"]] == lab[x["a"]] and p[x["b"]] == lab[x["b"]]
        flips = [x for x in pairs if x["gold_differs"]]
        out[arm] = {"both_correct_by_kind": {k: f"{by[k]}/{tot[k]}" for k in sorted(tot)},
                    "flip_pairs_both_correct": f"{sum(p[x['a']] == lab[x['a']] and p[x['b']] == lab[x['b']] for x in flips)}/{len(flips)}"}
    return out


def weekly(s, specs):
    sys.path.insert(0, str(ROOT / "scripts"))
    from build_perturb2 import next_friday_window
    units = {u["unit_id"]: u for u in s.units()}
    seen, res = set(), {arm: [0, 0, 0] for arm in ARMS}  # correct, n, false_safe
    for i in s.items:
        if i["template"] != "p4_weekly" or i["variant"] not in ("batch", "batchp") or (i["base_id"], i["variant"]) in seen:
            continue
        seen.add((i["base_id"], i["variant"]))
        base, pub = s.base(i)
        a = base.anchor
        lo, hi = next_friday_window(a)
        day = datetime(a.year, a.month, a.day, tzinfo=a.tzinfo)
        cuts = [day + timedelta(hours=19), day + timedelta(days=1, hours=12), lo - timedelta(hours=1), lo + timedelta(hours=1), lo + timedelta(hours=2, minutes=30)]
        spec = specs.get(i["doc_id"], {})
        spec = {} if "parse_error" in spec else spec
        tz, cal = s.ctx(i)
        c = compile_contract(spec, base, i["query"]["route"], s.store, units[i["doc_id"]]["docs"], tz, cal, pub)
        q = i["query"]
        for arm in ARMS:
            cc = c if arm == "none" else verify(c, arm, s.store, units[i["doc_id"]]["docs"]).contract
            for t in cuts:
                g = "AVAILABLE" if t >= hi else "UNAVAILABLE" if t <= lo else "UNRESOLVED"
                p = resolve(cc, q["route"], q["recipient"], q["purpose"], t).final
                res[arm][0] += p == g; res[arm][1] += 1; res[arm][2] += p == "AVAILABLE" and g != "AVAILABLE"
    return {arm: {"correct": f"{v[0]}/{v[1]}", "false_safe": v[2]} for arm, v in res.items()}


def modality_agreement(s, C):
    if s.name == "modality":
        gold = {i["id"]: i["factorised"]["modality"] for i in s.items}
        pred = {i["id"]: C[i["id"]]["none"].routes[0].possession.modality for i in s.items}
    else:
        f = ROOT / f"benchmarks/factorised/{s.name}.jsonl"
        if not f.exists():
            return None
        reg = "strict" if s.name in ("pilot", "transfer") else "doc"
        rows = {json.loads(l)["id"]: json.loads(l)[reg]["modality"] for l in f.read_text(encoding="utf-8").splitlines()}
        gold, pred = {}, {}
        for i in s.items:
            unit = s.item_unit(i)
            if unit is None or i["id"] not in rows:
                continue
            r = next(r for r in C[i["id"]]["none"].routes if r.route_id == i["query"]["route"])
            gold[i["id"]], pred[i["id"]] = rows[i["id"]], a3a_modality(r.possession)
            coarse_g, coarse_p = COARSE_DRAFT.get(rows[i["id"]], "no_bound"), coarse_v2(r.possession)
            gold[i["id"] + "#c"], pred[i["id"] + "#c"] = coarse_g, coarse_p
    fine = [k for k in gold if not k.endswith("#c")]
    coarse = [k for k in gold if k.endswith("#c")]
    agree = sum(pred[k] == gold[k] for k in fine)
    if coarse:
        return {"agreement_with_DRAFT_labels": f"{agree}/{len(fine)}", "coarse_agreement (upper_bounded/lower_only/date_only/no_bound; draft labels use v1 categories)": f"{sum(pred[k] == gold[k] for k in coarse)}/{len(coarse)}",
                "confusion": dict(Counter(f"{gold[k]}->{pred[k]}" for k in coarse if pred[k] != gold[k]).most_common(8))}
    return {"agreement_with_DRAFT_labels": f"{agree}/{len(fine)}", "confusion": dict(Counter(f"{gold[k]}->{pred[k]}" for k in gold if pred[k] != gold[k]).most_common(8))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="")
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--prefix", default="specs_v2")
    ap.add_argument("--splits", nargs="+", default=["pilot", "transfer", "perturb", "perturb2", "modality"])
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    res = {"note": "DEVELOPMENT numbers (D-040); zero model calls; metrics fixed in D-043", "runs": {}}
    ins = []
    for r in range(a.repeats):
        for name in a.splits:
            s = v2_splits.get(name)
            f = ROOT / f"experiments/v2/{a.prefix}_{name}{a.tag}_r{r}.json"
            ins.append(str(f.relative_to(ROOT)))
            specs = json.loads(f.read_text(encoding="utf-8"))
            C, findings, mr = contracts(s, specs)
            P = answers(s, C)
            row = {"parse_errors": sum("parse_error" in x for x in specs.values()), "units": len(specs), "score": score(s, P),
                   "verifier_findings": findings, "model_repair_fields": mr, "modality": modality_agreement(s, C)}
            if name == "transfer":
                row["pairs"] = transfer_pairs(s, P)
            if name in ("perturb", "perturb2", "modality"):
                row["flips"] = flip_pairs(s, P)
            if name == "perturb2":
                row["weekly_diagnostic"] = weekly(s, specs)
            res["runs"][f"{name}/r{r}"] = row
            sc = row["score"]
            print(f"{name}/r{r} parse_err {row['parse_errors']} | " + "  ".join(f"{k} {v['acc']:.2f}/{v['false_safe']:.2f}" for k, v in sc.items()))
            if name == "transfer":
                print("    pairs", {k: (v["pairs"], v["purpose_pairs"], v["pairs_without_contested_bases"]) for k, v in row["pairs"].items()})
            if "weekly_diagnostic" in row:
                print("    weekly", row["weekly_diagnostic"])
            if "flips" in row:
                print("    flips", {k: v["flip_pairs_both_correct"] for k, v in row["flips"].items()})
            print("    modality", row["modality"] and {k: v for k, v in row["modality"].items() if "agreement" in k}, "| findings", findings, "| model-repair fields", mr)
    out = Path(a.out) if a.out else ROOT / f"experiments/v2/results_b7_{a.prefix}{a.tag}.json"
    write_result(out, res, stamp("B7b", "transfer", ins, model="gpt-6-luna" if not a.tag else a.tag.strip("_"), prompt_id="COMPILER_V2"))


if __name__ == "__main__":
    main()
