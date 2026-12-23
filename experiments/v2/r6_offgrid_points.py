"""ARIS Opus R6 W2 (zero calls): list the strict dense-grid points where deepseek-flash contracts answer AVAILABLE and the
reference contract does not, using p14_replay's own construction. DEVELOPMENT."""
import json, sys
from datetime import datetime, timedelta
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import p14_replay as P
s = P.v2_splits.get("transfer"); units = {u["unit_id"]: u for u in s.units()}
base = [i for i in s.items if i["variant_dim"] is None]
ref = {i["id"]: P.from_v1(P.G.gold_contract(i)) for i in base}
out = {}
for mode in ("none", "repair_core"):
    for r in (0, 1):
        specs = json.loads((P.V / f"specs_v21_transfer_deepseek-flash_r{r}.json").read_text(encoding="utf-8"))
        pts = []
        for i in base:
            b, pub = s.base(i); unit = s.item_unit(i); tz, cal = s.ctx(i)
            sp = specs.get(unit, {}); sp = {} if "parse_error" in sp else sp
            C = P.verify(P.compile_contract(sp, b, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub), mode, s.store, units[unit]["docs"]).contract
            q = i["query"]
            for h in P.OFFSETS:
                t = datetime.fromisoformat(q["cutoff"]) + timedelta(hours=h)
                a = P.resolve(C, q["route"], q["recipient"], q["purpose"], t, s.assumption(i, "strict")).final
                g = P.resolve(ref[i["id"]], q["route"], q["recipient"], q["purpose"], t, s.assumption(i, "strict")).final
                if a == "AVAILABLE" and g != "AVAILABLE":
                    pts.append({"item": i["id"], "route": q["route"], "offset_h": h, "reference": g})
        out[f"{mode} r{r}"] = pts
(ROOT / "experiments/v2/results_r6_offgrid_points.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for k, v in out.items(): print(k, len(v), sorted({(p["item"], p["route"], p["reference"]) for p in v}), [p["offset_h"] for p in v])
