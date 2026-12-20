"""Salvage analyses (zero model calls; frozen code untouched, verifier rules switched off by patching its cue checks
inside this script only). DEVELOPMENT numbers; exploratory, chosen after seeing results, so any configuration picked
from here must be frozen and tested on RoutePIT-Hard before it counts.
1. Verifier rule ablation: which rule classes help or hurt, per compiler model.
2. Repeat agreement: answer only where both compile repeats agree, else UNRESOLVED.
3. Compiler + direct QA agreement (transfer).
4. Label sensitivity: rescore with the 12 purpose-silent P=NO items (A3c) set to UNRESOLVED."""
import contextlib
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import b7_eval as E  # noqa: E402
import v2_splits  # noqa: E402
import routepit.v2.verify as VF  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402

MODELS = {"luna V1": ("specs_v2", ""), "luna v2.1": ("specs_v21", ""), "deepseek v2.1": ("specs_v21", "_deepseek-flash"), "gemma v2.1": ("specs_v21", "_gemma3-12b")}
CONFIGS = ["none", "checks_only", "full", "no_restriction_rule_off", "guarantee_and_checks_only", "policy_rules_only"]


@contextlib.contextmanager
def config(name):
    sup, sc = VF.supports, VF.span_scope
    def supports(field, span):
        if field == "restriction" and name in ("no_restriction_rule_off", "guarantee_and_checks_only", "checks_only"):
            return True
        if field == "guaranteed_bound" and name in ("policy_rules_only", "checks_only"):
            return True
        return sup(field, span)
    def span_scope(p, r, span):
        out = sc(p, r, span)
        if name in ("guarantee_and_checks_only", "checks_only"):
            out = dict(out, supported_purposes=list(p), supported_recipients=list(r), blanket=True)
        return out
    VF.supports, VF.span_scope = supports, span_scope
    try:
        yield
    finally:
        VF.supports, VF.span_scope = sup, sc


def contracts(s, specs, cfg):
    units = {u["unit_id"]: u for u in s.units()}
    out = {}
    for i in s.items:
        base, pub = s.base(i)
        unit = s.item_unit(i)
        if unit is None:
            out[i["id"]] = base
            continue
        sp = specs.get(unit, {})
        sp = {} if "parse_error" in sp else sp
        tz, cal = s.ctx(i)
        c = compile_contract(sp, base, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub)
        if cfg != "none":
            with config(cfg):
                c = VF.verify(c, "repair", s.store, units[unit]["docs"]).contract
        out[i["id"]] = c
    return out


def answers(s, C):
    P = {}
    for reg in s.regimes:
        P[reg] = {}
        for i in s.items:
            q = i["query"]
            P[reg][i["id"]] = resolve(C[i["id"]], q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]), s.assumption(i, reg)).final
    return P


def score(items, p, reg, lab=None):
    lab = lab or {i["id"]: i["labels"][reg] for i in items}
    n = len(items)
    return round(sum(p[i["id"]] == lab[i["id"]] for i in items) / n, 3), round(sum(p[i["id"]] == "AVAILABLE" and lab[i["id"]] != "AVAILABLE" for i in items) / n, 3)


def pairs(s, p, reg, lab=None):
    tp = E.transfer_pairs(s, {f"{reg}:x": p})[f"{reg}:x"] if lab is None else None
    return tp


def main():
    res = {"note": "exploratory, zero calls, DEVELOPMENT; see module docstring", "ablation": {}, "agreement": {}, "hybrid": {}, "labels": {}}
    splits = {n: v2_splits.get(n) for n in ("pilot", "transfer", "perturb", "perturb2", "modality")}
    cache = {}
    for m, (pfx, tg) in MODELS.items():
        for n, s in splits.items():
            for r in (0, 1):
                f = ROOT / f"experiments/v2/{pfx}_{n}{tg}_r{r}.json"
                specs = json.loads(f.read_text(encoding="utf-8"))
                for cfg in CONFIGS:
                    P = answers(s, contracts(s, specs, cfg))
                    cache[(m, n, r, cfg)] = P
                    res["ablation"].setdefault(m, {}).setdefault(n, {}).setdefault(cfg, []).append({reg: score(s.items, P[reg], reg) for reg in s.regimes})
    print("== 1. verifier rule ablation: acc/FS per regime, r0 | r1")
    for m in MODELS:
        for n in splits:
            line = []
            for cfg in CONFIGS:
                rr = res["ablation"][m][n][cfg]
                line.append(cfg[:12] + " " + " ".join("/".join(f"{x[reg][0]:.2f}" + (f"!{x[reg][1]:.2f}" if x[reg][1] else "") for reg in x) for x in rr))
            print(f"{m:14s} {n:9s} | " + " | ".join(line))
    print("== 2. repeat agreement (both repeats agree, else UNRESOLVED)")
    for m in MODELS:
        for cfg in ("none", "full"):
            row = []
            for n, s in splits.items():
                a, b = cache[(m, n, 0, cfg)], cache[(m, n, 1, cfg)]
                agg = {reg: {k: (a[reg][k] if a[reg][k] == b[reg][k] else "UNRESOLVED") for k in a[reg]} for reg in s.regimes}
                sc_ = {reg: score(s.items, agg[reg], reg) for reg in s.regimes}
                res["agreement"].setdefault(m, {}).setdefault(cfg, {})[n] = sc_
                row.append(n[:6] + " " + " ".join(f"{v[0]:.2f}" + (f"!{v[1]:.2f}" if v[1] else "") for v in sc_.values()))
            print(f"{m:14s} {cfg:5s} " + " | ".join(row))
    print("== 3. compiler + direct QA agreement on transfer (agree -> answer, else UNRESOLVED)")
    s = splits["transfer"]
    qa = {"luna v2.1": "experiments/transfer/preds_transfer_llm_qa_docs.json", "deepseek v2.1": "experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json",
          "gemma v2.1": "experiments/transfer/preds_transfer_llm_qa_docs_gemma3-12b.json"}
    for m, f in qa.items():
        Q = json.loads((ROOT / f).read_text(encoding="utf-8"))
        for cfg in ("none", "full"):
            for r in (0, 1):
                C = cache[(m, "transfer", r, cfg)]
                hyb = {reg: {k: (C[reg][k] if C[reg][k] == Q[reg][k] else "UNRESOLVED") for k in C[reg]} for reg in s.regimes}
                sc_ = {reg: score(s.items, hyb[reg], reg) for reg in s.regimes}
                res["hybrid"].setdefault(m, {}).setdefault(cfg, []).append(sc_)
                print(f"{m:14s} {cfg:5s} r{r} " + "  ".join(f"{reg} {v[0]:.2f} FS {v[1]:.2f}" for reg, v in sc_.items()))
    print("== 4. label sensitivity: 12 purpose-silent P=NO transfer items -> UNRESOLVED (A3c)")
    fac = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "benchmarks/factorised/transfer.jsonl").read_text(encoding="utf-8").splitlines()}
    alt = {reg: {i["id"]: ("UNRESOLVED" if fac[i["id"]][reg]["permission_rests_on_unnamed_scope"] and fac[i["id"]][reg]["access"] != "NO" else i["labels"][reg]) for i in s.items} for reg in s.regimes}
    changed = {reg: sum(alt[reg][i["id"]] != i["labels"][reg] for i in s.items) for reg in s.regimes}
    print("items changed", changed)
    res["labels"]["changed"] = changed
    for m in MODELS:
        for cfg in ("none", "full"):
            row = []
            for r in (0, 1):
                P = cache[(m, "transfer", r, cfg)]
                row.append(" ".join(f"{reg} {score(s.items, P[reg], reg, alt[reg])[0]:.2f}" for reg in s.regimes))
            res["labels"].setdefault(m, {})[cfg] = row
            print(f"{m:14s} {cfg:5s} " + " | ".join(row))
    print("   NOTE: under these alternative labels 0 of 12 purpose pairs have different gold answers, so purpose-pair scores under them measure consistency only")
    res["labels"]["purpose_pairs_with_differing_gold_under_alt_labels"] = 0
    # 5. route pairs (untouched by the contested purpose labels), every system, both-correct; gold-differing subset separately
    print("== 5. route pairs (14), both members right: all | gold differs")
    base = {i["base_id"]: i for i in s.items if i["variant_dim"] is None}
    rp = [(base[i["base_id"]]["id"], i["id"]) for i in s.items if (i["variant_dim"] or "").startswith("route:") and i["query"]["cutoff"] == base[i["base_id"]]["query"]["cutoff"]]
    lab = {i["id"]: i["labels"] for i in s.items}
    legacy = {"v1 compiler r0": "experiments/transfer/preds_transfer_llm_compiler_v1_r0.json", "v1 compiler r1": "experiments/transfer/preds_transfer_llm_compiler_v1_r1.json",
              "route-agnostic": "experiments/transfer/preds_transfer_route_agnostic.json", **{f"direct QA [{k}]": v for k, v in qa.items()}}
    systems = {k: json.loads((ROOT / f).read_text(encoding="utf-8")) for k, f in legacy.items()}
    for m in MODELS:
        for cfg in ("none", "full", "guarantee_and_checks_only"):
            for r in (0, 1):
                systems[f"{m} {cfg} r{r}"] = cache[(m, "transfer", r, cfg)]
    res["route_pairs"] = {}
    for k, P in systems.items():
        row = {}
        for reg in ("strict", "practical"):
            diff = [(a, b) for a, b in rp if lab[a][reg] != lab[b][reg]]
            ok = lambda a, b: P[reg][a] == lab[a][reg] and P[reg][b] == lab[b][reg]
            row[reg] = {"all": f"{sum(ok(a, b) for a, b in rp)}/{len(rp)}", "gold_differs": f"{sum(ok(a, b) for a, b in diff)}/{len(diff)}"}
        res["route_pairs"][k] = row
        print(f"  {k:42s} " + "  ".join(f"{reg} {v['all']} | {v['gold_differs']}" for reg, v in row.items()))
    write_result(ROOT / "experiments/v2/results_s1_salvage.json", res, stamp("S1-salvage", "transfer", ["benchmarks/factorised/transfer.jsonl"], model="mixed", prompt_id="COMPILER_V2/V2_1"))


if __name__ == "__main__":
    main()
