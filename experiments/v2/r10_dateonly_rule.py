"""Reviewer-requested variant (zero model calls; frozen src/, labels and arms untouched): a compiled date_only
possession claim keeps its upper bound only if its evidence quote has guarantee wording (the verifier's own cue,
evidence.supports("guaranteed_bound"), hedge veto included; no quote = no wording). Otherwise the claim becomes
no_earlier_than with lower = the old `at`: same day-start lower bound, no upper bound. It is a resolver-semantics rule,
so it is applied as a contract transform after verification in all arms, to model-compiled possession only (never to
reference contracts). DEVELOPMENT; chosen after seeing results.
Sensitivities: 'literal_downgrade' uses the verifier's existing downgrade (scheduled if the quote has a time cue, else
typical with no time); 'record_publication_exempt' also keeps the upper bound where the record's publication clock is
read from possession (FRED only, by flag);
'record_metadata_exempt' (post hoc) keeps it for FRED or where the metadata base contract's own publication claim has an
upper bound (Federal Register publication_date)."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import p14_replay as P  # noqa: E402
import routepit.v2.verify as VF  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.contract_v2 import ContractV2  # noqa: E402
from routepit.v2.evidence import supports  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import bounds, resolve  # noqa: E402

ARMS = {"none": None, "reject": "reject", "full": "repair"}
VARIANTS = ("before", "rule", "literal_downgrade", "record_publication_exempt", "record_metadata_exempt")
SPLITS = {n: S.v2_splits.get(n) for n in ("pilot", "heldout", "transfer")}
USED = set()


def read_specs(f):
    USED.add(str(f.relative_to(ROOT)).replace("\\", "/"))
    return json.loads(f.read_text(encoding="utf-8"))


def apply_rule(c, route_id, variant, pub, meta=False):
    if variant == "before" or (variant == "record_publication_exempt" and pub) or (variant == "record_metadata_exempt" and meta):
        return c, False
    d = c.model_dump(mode="python")
    hit = False
    for r in d["routes"]:
        tc = r["possession"]
        if r["route_id"] != route_id or tc["modality"] != "date_only":
            continue
        span = VF._spans(tc.get("evidence", []))
        if supports("guaranteed_bound", span):
            continue
        hit = True
        if variant == "literal_downgrade":
            if supports("timing_value", span) and tc["at"] is not None:
                tc.update(modality="scheduled", lower=None, upper=None)
            else:
                tc.update(modality="typical", lower=None, upper=None, at=None)
        else:
            tc.update(modality="no_earlier_than", lower=tc["at"], upper=None, at=None)
    return (ContractV2.model_validate(d) if hit else c), hit


def metadata_publication(s, i):
    base, pub = s.base(i)
    return pub or bounds(base.publication, base.anchor)[1] is not None


def build(s, specs, arm):
    """{item id: (contract, is_compiled, publication_from_possession)}; same loop as S.contracts, with a true reject arm."""
    units = {u["unit_id"]: u for u in s.units()}
    out = {}
    for i in s.items:
        base, pub = s.base(i)
        unit = s.item_unit(i)
        if unit is None:
            out[i["id"]] = (base, False, pub)
            continue
        sp = specs.get(unit, {})
        sp = {} if "parse_error" in sp else sp
        tz, cal = s.ctx(i)
        c = compile_contract(sp, base, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub)
        if ARMS[arm]:
            c = VF.verify(c, ARMS[arm], s.store, units[unit]["docs"]).contract
        out[i["id"]] = (c, True, pub)
    return out


def count_loophole(s, C):
    """Whole-day guaranteed_window kept by the verifier on date wording alone (no guarantee wording); not covered by the rule."""
    hits = []
    for i in s.items:
        c = C[i["id"]][0]
        r = c.route(i["query"]["route"], i["query"]["recipient"])
        if not r or r.possession.modality != "guaranteed_window" or c.anchor is None:
            continue
        lo, hi = (P_evaluate(b, c.anchor) for b in (r.possession.lower, r.possession.upper))
        lt, ht = getattr(lo, "at", None), getattr(hi, "at", None)
        span = VF._spans([e.model_dump() for e in r.possession.evidence])
        if lt and ht and ht - lt == timedelta(days=1) and lt.hour == lt.minute == 0 and not supports("guaranteed_bound", span):
            hits.append(i["id"])
    return hits


def P_evaluate(b, anchor):
    return VF.evaluate(b, anchor) if isinstance(b, dict) else None


def score(s, p, reg):
    lab = {i["id"]: i["labels"][reg] for i in s.items}
    n = len(lab)
    ok = sum(p[k] == lab[k] for k in lab)
    fs = sum(p[k] == "AVAILABLE" and lab[k] != "AVAILABLE" for k in lab)
    fc = sum(p[k] != "UNRESOLVED" and lab[k] == "UNRESOLVED" for k in lab)
    return {"n": n, "correct": ok, "acc": round(ok / n, 3), "fs": fs, "fs_rate": round(fs / n, 3), "fc": fc, "fc_rate": round(fc / n, 3)}


def grid():
    tables, changes, loophole, missing, reject_vs_full, fired = [], [], {}, [], {}, {}
    for m, (pfx, tg) in S.MODELS.items():
        for n, s in SPLITS.items():
            for r in (0, 1):
                f = ROOT / f"experiments/v2/{pfx}_{n}{tg}_r{r}.json"
                if not f.exists():
                    missing.append(f.name)
                    continue
                specs = read_specs(f)
                ans = {}
                for arm in ARMS:
                    C = build(s, specs, arm)
                    key = f"{m}|{n}|r{r}|{arm}"
                    if hits := count_loophole(s, C):
                        loophole[key] = hits
                    for v in VARIANTS:
                        T = {}
                        for i in s.items:
                            c, compiled, pub = C[i["id"]]
                            T[i["id"]], hit = apply_rule(c, i["query"]["route"], v, pub, metadata_publication(s, i)) if compiled else (c, False)
                            if hit and v == "rule":
                                fired.setdefault(key, []).append(i["id"])
                        ans[(arm, v)] = S.answers(s, T)
                    if arm in ("none", "full"):
                        assert ans[(arm, "before")] == S.answers(s, S.contracts(s, specs, arm)), key
                    for reg in s.regimes:
                        before = ans[(arm, "before")][reg]
                        row = {"model": m, "split": n, "run": r, "arm": arm, "regime": reg, "before": score(s, before, reg)}
                        for v in VARIANTS[1:]:
                            after = ans[(arm, v)][reg]
                            row[v] = score(s, after, reg)
                            for i in s.items:
                                k = i["id"]
                                if before[k] != after[k]:
                                    gold = i["labels"][reg]
                                    changes.append({"variant": v, "model": m, "split": n, "run": r, "arm": arm, "regime": reg, "id": k,
                                                    "route": i["query"]["route"], "before": before[k], "after": after[k], "gold": gold,
                                                    "effect": "fixed" if after[k] == gold else "broken" if before[k] == gold else "neutral"})
                        row["change"] = {x: row["rule"][x] - row["before"][x] for x in ("correct", "fs", "fc")}
                        tables.append(row)
                for reg in s.regimes:
                    d = [k for k in ans[("full", "before")][reg] if ans[("full", "before")][reg][k] != ans[("reject", "before")][reg][k]]
                    if d:
                        reject_vs_full[f"{m}|{n}|r{r}|{reg}"] = d
    return {"tables": tables, "changed_items": changes, "rule_fired_on": fired, "date_wording_whole_day_window_not_covered": loophole,
            "missing_spec_files": missing, "true_reject_vs_full_differences": reject_vs_full}


def offgrid():
    """Copy of the r6_offgrid_points.py loop (strict, transfer, deepseek-flash), with the rule applied to compiled contracts."""
    s = SPLITS["transfer"]
    units = {u["unit_id"]: u for u in s.units()}
    base = [i for i in s.items if i["variant_dim"] is None]
    ref = {i["id"]: P.from_v1(P.G.gold_contract(i)) for i in base}
    old = json.loads((ROOT / "experiments/v2/results_r6_offgrid_points.json").read_text(encoding="utf-8"))
    out = {}
    for mode in ("none", "repair_core"):
        for r in (0, 1):
            specs = read_specs(ROOT / f"experiments/v2/specs_v21_transfer_deepseek-flash_r{r}.json")
            pts = {v: [] for v in VARIANTS}
            kept = {v: 0 for v in VARIANTS}  # reference AVAILABLE and answer AVAILABLE
            for i in base:
                b, pub = s.base(i); unit = s.item_unit(i); tz, cal = s.ctx(i)
                sp = specs.get(unit, {}); sp = {} if "parse_error" in sp else sp
                C = P.verify(compile_contract(sp, b, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub), mode, s.store, units[unit]["docs"]).contract
                q = i["query"]
                for v in VARIANTS:
                    Cv = apply_rule(C, q["route"], v, pub, metadata_publication(s, i))[0]
                    for h in P.OFFSETS:
                        t = datetime.fromisoformat(q["cutoff"]) + timedelta(hours=h)
                        a = resolve(Cv, q["route"], q["recipient"], q["purpose"], t, s.assumption(i, "strict")).final
                        g = resolve(ref[i["id"]], q["route"], q["recipient"], q["purpose"], t, s.assumption(i, "strict")).final
                        if a == "AVAILABLE" and g != "AVAILABLE":
                            pts[v].append({"item": i["id"], "route": q["route"], "offset_h": h, "reference": g})
                        kept[v] += a == g == "AVAILABLE"
            key = f"{mode} r{r}"
            assert pts["before"] == old[key], key
            out[key] = {v: {"count": len(pts[v]), "points": pts[v], "reference_available_answered_available": kept[v]} for v in VARIANTS}
    return out


def main():
    res = {"note": "zero calls, DEVELOPMENT; see module docstring", "offgrid": offgrid(), **grid()}
    write_result(ROOT / "experiments/v2/results_r10_dateonly_rule.json", res,
                 stamp("R10-dateonly-rule", "transfer", sorted(USED), model="mixed", prompt_id="COMPILER_V2/V2_1"))
    for k, v in res["offgrid"].items():
        print("offgrid", k, {x: (y["count"], y["reference_available_answered_available"]) for x, y in v.items()})
    print("missing", res["missing_spec_files"])
    for row in res["tables"]:
        f = lambda v: f"{row[v]['correct']}/{row[v]['n']}={row[v]['acc']:.3f} fs{row[v]['fs']} fc{row[v]['fc']}"
        print(f"{row['model']}|{row['split']}|r{row['run']}|{row['arm']}|{row['regime']} B {f('before')} A {f('rule')} d{list(row['change'].values())} lit {f('literal_downgrade')} pubx {f('record_publication_exempt')} meta {f('record_metadata_exempt')}")
    from collections import Counter
    for k, v in sorted(Counter((c["variant"], c["model"], c["split"], c["regime"], c["route"], c["before"], c["after"], c["gold"], c["effect"]) for c in res["changed_items"]).items()):
        print("chg", k, v)
    print("ids", sorted({c["id"] for c in res["changed_items"] if c["variant"] == "rule"}))
    print("fired", {k: len(v) for k, v in res["rule_fired_on"].items()})
    print("loophole", {k: v for k, v in res["date_wording_whole_day_window_not_covered"].items()})
    print("reject!=full", {k: len(v) for k, v in res["true_reject_vs_full_differences"].items()})


if __name__ == "__main__":
    main()
