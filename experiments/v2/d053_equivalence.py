"""D-053 check (zero calls): verify mode 'repair_core' reproduces the S1 'guarantee_and_checks_only' answers on every
cached spec, so the declared arm is exactly the configuration analysed in D-052."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
import routepit.v2.verify as VF  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402

bad = n = 0
for m, (pfx, tg) in S.MODELS.items():
    for name in ("pilot", "transfer", "perturb", "perturb2", "modality"):
        s = v2_splits.get(name)
        units = {u["unit_id"]: u for u in s.units()}
        for r in (0, 1):
            specs = json.loads((ROOT / f"experiments/v2/{pfx}_{name}{tg}_r{r}.json").read_text(encoding="utf-8"))
            ref = S.answers(s, S.contracts(s, specs, "guarantee_and_checks_only"))
            C = {}
            for i in s.items:
                base, pub = s.base(i); unit = s.item_unit(i)
                if unit is None:
                    C[i["id"]] = base; continue
                sp = specs.get(unit, {}); sp = {} if "parse_error" in sp else sp
                tz, cal = s.ctx(i)
                c = compile_contract(sp, base, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub)
                C[i["id"]] = VF.verify(c, "repair_core", s.store, units[unit]["docs"]).contract
            got = S.answers(s, C)
            for reg in s.regimes:
                for k in got[reg]:
                    n += 1; bad += got[reg][k] != ref[reg][k]
print(f"answers compared {n}, differing {bad}")
sys.exit(1 if bad else 0)
