"""ROADMAP_V4 P1.1 evaluation of the vg1 value-grounding layer (declared D-075). Zero model calls; DEVELOPMENT (D-040).
(1) D-073 mutants and clean reference contracts: detection per mutation type and clean false rejection, for
    repair_core+vg1 and repair+vg1 (new findings on the mutated path, from the frozen mode or vg1).
(2) Stored v2.1 transfer contracts of three models x 2 runs: accuracy / false-safe with and without vg1 on top of
    none, repair, repair_core."""
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
V11 = "--v11" in sys.argv  # read before imports: some imported runners reset sys.argv
sys.path.insert(0, str(ROOT / "experiments/v2"))
import b6b_transfer_oracle as G  # noqa: E402
import rp1_mutation as RM  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.convert import from_v1  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
from routepit.v2.value_ground import ground  # noqa: E402
from routepit.v2.verify import verify  # noqa: E402

BASE_MODES = ("none", "repair", "repair_core")
MODELS = {"gpt-6-luna": "", "deepseek-flash": "_deepseek-flash", "gemma3-12b": "_gemma3-12b"}


META = None  # vg1.1 (D-077): {unit_id: metadata text}; None = vg1


def _meta(units, route):
    return None if META is None else META[route]


def layered(c, mode, route, store, docs, tz, meta=None):
    rep = verify(c, mode, store, docs)
    finds = {(f.cls, f.path) for f in rep.findings}
    g = ground(rep.contract, route, tz, meta)
    return g.contract, finds | {(f.cls, f.path) for f in g.findings}, {(f.cls, f.path) for f in g.findings}


def part1(s, units):
    groups = defaultdict(list)
    for i in s.items:
        groups[(i["query"]["route"], i["record"]["record_id"])].append(i)
    det = defaultdict(lambda: defaultdict(lambda: [0, 0])); fr = Counter(); n_clean = 0; vg_only = defaultdict(Counter)
    unsafe = defaultdict(Counter)
    for (route, _), items in groups.items():
        docs = units[route]["docs"]; tz = s.ctx(items[0])[0]
        clean = from_v1(G.gold_contract(items[0]))
        ri = next(k for k, r in enumerate(clean.routes) if r.route_id == route)
        n_clean += 1
        cl = {m: layered(clean, m, route, s.store, docs, tz, _meta(units, route)) for m in ("repair", "repair_core")}
        for m in cl:
            fr[f"{m}+vg1"] += bool(cl[m][1]); fr[f"{m}+vg1 (vg1 findings only)"] += bool(cl[m][2])
        lab = {i["id"]: i["labels"] for i in items}
        for t, path, mut in RM.mutants(clean, ri):
            for m in ("repair", "repair_core"):
                mc, mf, mvg = layered(mut, m, route, s.store, docs, tz, _meta(units, route))
                new = {f for f in mf - cl[m][1] if f[1].startswith(path)}
                det[t][f"{m}+vg1"][0] += bool(new); det[t][f"{m}+vg1"][1] += 1
                vg_only[t][f"{m}+vg1"] += bool({f for f in mvg - cl[m][2] if f[1].startswith(path)})
                for i in items:
                    q = i["query"]
                    for reg in s.regimes:
                        p = resolve(mc, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]), s.assumption(i, reg)).final
                        unsafe[t][f"{m}+vg1"] += p == "AVAILABLE" and lab[i["id"]][reg] != "AVAILABLE"
    return {"clean_contracts": n_clean, "clean_false_rejection": {k: f"{v}/{n_clean}" for k, v in fr.items()},
            "detection": {t: {m: f"{a}/{b}" for m, (a, b) in v.items()} for t, v in det.items()},
            "detected_by_vg1_itself": {t: dict(v) for t, v in vg_only.items()},
            "gold_false_safe_answers": {t: dict(v) for t, v in unsafe.items()}}


def part2(s, units):
    lab = {i["id"]: i["labels"] for i in s.items}
    out = {}
    for model, tg in MODELS.items():
        for r in (0, 1):
            specs = json.loads((ROOT / f"experiments/v2/specs_v21_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
            row, flagged = {}, Counter()
            for i in s.items:
                base, pub = s.base(i); unit = s.item_unit(i); tz, cal = s.ctx(i)
                sp = specs.get(unit, {}); sp = {} if "parse_error" in sp else sp
                c = compile_contract(sp, base, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub)
                q = i["query"]; t = datetime.fromisoformat(q["cutoff"])
                for m in BASE_MODES:
                    v = verify(c, m, s.store, units[unit]["docs"]).contract
                    g = ground(v, q["route"], tz, _meta(units, unit))
                    if g.findings:
                        flagged[m] += 1
                    for tag, cc in ((m, v), (f"{m}+vg1", g.contract)):
                        for reg in s.regimes:
                            p = resolve(cc, q["route"], q["recipient"], q["purpose"], t, s.assumption(i, reg)).final
                            e = row.setdefault(f"{reg}:{tag}", [0, 0])
                            e[0] += p == lab[i["id"]][reg]; e[1] += p == "AVAILABLE" and lab[i["id"]][reg] != "AVAILABLE"
            out[f"{model} r{r}"] = {"correct_of_95 / false_safe": {k: f"{a} / {b}" for k, (a, b) in row.items()},
                                    "items_with_vg1_findings": dict(flagged)}
    return out


def main():
    global META
    v11 = V11
    s = v2_splits.get("transfer")
    units = {u["unit_id"]: u for u in s.units()}
    if v11:
        META = {k: u["prompt_kw"]["route_desc"] + " " + u["prompt_kw"]["anchor_desc"] for k, u in units.items()}
    res = {"note": ("D-077 vg1.1 (post-hoc)" if v11 else "D-075 vg1") + " evaluation; zero calls; DEVELOPMENT", "mutation": part1(s, units), "stored_contracts": part2(s, units)}
    write_result(ROOT / f"experiments/v2/results_p1_vg1{'1' if v11 else ''}.json", res,
                 stamp("V4-P1.1b-vg1.1" if v11 else "V4-P1.1-vg1", "transfer", ["benchmarks/transfer/cases.jsonl", "src/routepit/v2/value_ground.py"], model="mixed", prompt_id="COMPILER_V2_1"))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
