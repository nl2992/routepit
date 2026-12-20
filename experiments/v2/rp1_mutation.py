"""RP1 semantic contract mutation benchmark (ROADMAP_V4 P0.5a/b; declared D-073 before the first run). Zero model calls;
DEVELOPMENT (D-040). Clean contracts = the author-written transfer reference contracts (not independently validated).
Mutation types, verifier modes and metrics are exactly those of D-073; verify.py is not changed."""
import copy
import json
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import b6b_transfer_oracle as G  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.contract_v2 import ContractV2  # noqa: E402
from routepit.v2.convert import from_v1  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
from routepit.v2.verify import verify  # noqa: E402

MODES = ("none", "reject", "repair", "repair_core")
TYPES = ("M1_timing", "M2_unit", "M3_modality", "M4_scope_expansion", "M5_scope_narrowing", "M6_polarity",
         "M7_calendar", "M8_version", "M9_missing_evidence", "M10_precedence")
GRID_H = (-48, -24, -6, -1, 0, 1, 6, 24, 48)
H = timedelta(minutes=60)


def _bound_key(tc):
    m = tc["modality"]
    if m in ("guaranteed_window", "guaranteed_by"):
        return "upper"
    if m in ("no_earlier_than", "typical") and tc.get("lower") is not None:
        return "lower"
    if m in ("scheduled", "observed"):
        return "at"
    return None


def mutants(c: ContractV2, ri: int):
    """-> list of (type, mutated path, ContractV2). Inapplicable types yield nothing."""
    d0 = c.model_dump(mode="python")
    out = []
    path = f"routes[{ri}].possession"

    def emit(t, p, d):
        try:
            out.append((t, p, ContractV2.model_validate(d)))
        except Exception:  # an invalid mutant is not a mutant (D-073: valid JSON only)
            pass
    tc0 = d0["routes"][ri]["possession"]
    k = _bound_key(tc0)
    if k and isinstance(tc0.get(k), datetime):
        d = copy.deepcopy(d0); d["routes"][ri]["possession"][k] = tc0[k] - H
        emit("M1_timing", path, d)
        if c.anchor is not None and tc0[k] - c.anchor >= H:
            d = copy.deepcopy(d0); d["routes"][ri]["possession"][k] = c.anchor + (tc0[k] - c.anchor) / 60
            emit("M2_unit", path, d)
    m = tc0["modality"]
    v = tc0.get("lower") if m in ("typical", "no_earlier_than") else tc0.get("at") if m == "scheduled" else None
    if v is not None:
        d = copy.deepcopy(d0); d["routes"][ri]["possession"].update(modality="guaranteed_by", upper=v, lower=None, at=None)
        emit("M3_modality", path, d)
    if m == "no_earlier_than":
        d = copy.deepcopy(d0); d["routes"][ri]["possession"].update(modality="guaranteed_by", upper=tc0["lower"], lower=None)
        emit("M6_polarity", path, d)
    elif m == "guaranteed_by":
        d = copy.deepcopy(d0); d["routes"][ri]["possession"].update(modality="no_earlier_than", lower=tc0["upper"], upper=None)
        emit("M6_polarity", path, d)
    elif m == "guaranteed_window":
        d = copy.deepcopy(d0); d["routes"][ri]["possession"].update(lower=tc0["upper"], upper=tc0["lower"])
        emit("M6_polarity", path, d)
    if tc0.get("evidence") and m != "none":
        d = copy.deepcopy(d0); d["routes"][ri]["possession"]["evidence"] = []
        emit("M9_missing_evidence", path, d)
    for j, p in enumerate(d0["policies"]):
        if p["effect"] != "prohibit":
            continue
        pp = f"policies[{j}]"
        if p["purposes"]["kind"] == "listed":
            d = copy.deepcopy(d0); d["policies"][j]["purposes"] = {"kind": "all_with_evidence", "values": []}
            emit("M4_scope_expansion", pp, d)
        if p["recipients"]["kind"] == "all_with_evidence":
            d = copy.deepcopy(d0); d["policies"][j]["recipients"] = {"kind": "listed", "values": ["subscriber"]}
            emit("M5_scope_narrowing", pp, d)
        elif p["purposes"]["kind"] == "all_with_evidence":
            d = copy.deepcopy(d0); d["policies"][j]["purposes"] = {"kind": "listed", "values": ["publication"]}
            emit("M5_scope_narrowing", pp, d)
        d = copy.deepcopy(d0); d["policies"].append(dict(copy.deepcopy(p), policy_id=p["policy_id"] + "_permit_copy", effect="permit"))
        emit("M10_precedence", f"policies[{len(d0['policies'])}]", d)
    return out  # M7 calendar and M8 version are not representable on these contracts (D-073)


def main():
    s = v2_splits.get("transfer")
    units = {u["unit_id"]: u for u in s.units()}
    groups = defaultdict(list)
    for i in s.items:
        groups[(i["query"]["route"], i["record"]["record_id"])].append(i)
    rows, clean_fr, vtime = [], {m: [0, 0] for m in MODES}, []

    def run_modes(c, docs):
        res, finds = {}, {}
        for m in MODES:
            t0 = time.perf_counter()
            rep = verify(c, m, s.store, docs)
            vtime.append(time.perf_counter() - t0)
            res[m] = rep.contract
            finds[m] = {(f.cls, f.path) for f in rep.findings}
        return res, finds

    def answers(cs, items):
        out = {}
        for i in items:
            q = i["query"]
            ts = [("item", datetime.fromisoformat(q["cutoff"]))]
            anc = cs.anchor
            if anc is not None:
                ts += [(f"grid{h:+d}", anc + timedelta(hours=h)) for h in GRID_H]
            for tag, t in ts:
                for reg in s.regimes:
                    out[(i["id"], tag, reg)] = resolve(cs, q["route"], q["recipient"], q["purpose"], t, s.assumption(i, reg)).final
        return out

    for (route, rid), items in groups.items():
        docs = units[route]["docs"]
        clean = from_v1(G.gold_contract(items[0]))
        ri = next(k for k, r in enumerate(clean.routes) if r.route_id == route)
        cres, cfind = run_modes(clean, docs)
        for m in MODES:
            clean_fr[m][0] += bool(cfind[m]); clean_fr[m][1] += 1
        cans = {m: answers(cres[m], items) for m in MODES}
        ref = cans["none"]
        for t, path, mut in mutants(clean, ri):
            mres, mfind = run_modes(mut, docs)
            mans = {m: answers(mres[m], items) for m in MODES}
            conseq = any(mans["none"][k] != ref[k] for k in ref)
            row = {"type": t, "route": route, "record": rid, "path": path, "consequential": conseq, "modes": {}}
            for m in MODES:
                new = {f for f in mfind[m] - cfind[m] if f[1].startswith(path)}
                lab_keys = [k for k in mans[m] if k[1] == "item"]
                lab = {i["id"]: i["labels"] for i in items}
                row["modes"][m] = {
                    "detected": bool(new), "findings": sorted(f[0] for f in new),
                    "ref_unsafe": sum(mans[m][k] == "AVAILABLE" and ref[k] != "AVAILABLE" for k in ref),
                    "gold_false_safe": sum(mans[m][k] == "AVAILABLE" and lab[k[0]][k[2]] != "AVAILABLE" for k in lab_keys),
                    "gold_correct": sum(mans[m][k] == lab[k[0]][k[2]] for k in lab_keys), "gold_n": len(lab_keys),
                    "clean_gold_correct": sum(cans[m][k] == lab[k[0]][k[2]] for k in lab_keys)}
            rows.append(row)

    summ = {}
    for t in TYPES:
        R = [r for r in rows if r["type"] == t]
        e = {"n": len(R), "consequential": sum(r["consequential"] for r in R)}
        if R:
            for m in MODES[1:]:
                con = [r for r in R if r["consequential"]]; sil = [r for r in R if not r["consequential"]]
                e[m] = {"detected": f"{sum(r['modes'][m]['detected'] for r in R)}/{len(R)}",
                        "detected_consequential": f"{sum(r['modes'][m]['detected'] for r in con)}/{len(con)}",
                        "detected_silent": f"{sum(r['modes'][m]['detected'] for r in sil)}/{len(sil)}",
                        "finding_classes": dict(Counter(f for r in R for f in r["modes"][m]["findings"]))}
            for m in MODES:
                e.setdefault("answers", {})[m] = {
                    "ref_unsafe_answers": sum(r["modes"][m]["ref_unsafe"] for r in R),
                    "gold_false_safe": sum(r["modes"][m]["gold_false_safe"] for r in R),
                    "gold_correct": f"{sum(r['modes'][m]['gold_correct'] for r in R)}/{sum(r['modes'][m]['gold_n'] for r in R)}",
                    "clean_gold_correct": f"{sum(r['modes'][m]['clean_gold_correct'] for r in R)}/{sum(r['modes'][m]['gold_n'] for r in R)}"}
        else:
            e["note"] = "not representable on the clean contracts (D-073)" if t in ("M7_calendar", "M8_version") else "no applicable contract"
        summ[t] = e
    res = {"note": "RP1 mutation benchmark, D-073; zero calls; DEVELOPMENT; clean = author-written transfer reference contracts (not independently validated)",
           "clean_contracts": len(groups),
           "clean_false_rejection": {m: f"{v[0]}/{v[1]}" for m, v in clean_fr.items()},
           "verify_ms_mean": round(1000 * sum(vtime) / len(vtime), 3), "by_type": summ, "mutants": rows}
    write_result(ROOT / "experiments/v2/results_rp1_mutation.json", res,
                 stamp("V4-P0.5-RP1", "transfer", ["benchmarks/transfer/cases.jsonl", "src/routepit/v2/verify.py"]))
    print(json.dumps({k: v for k, v in res.items() if k != "mutants"}, indent=1))


if __name__ == "__main__":
    main()
