"""B3 end-to-end check (ROADMAP_V2): the weekly-batch documents of perturbation set 2 written once in the v2 temporal
language, evaluated per record, resolved by the shared resolver at the 20 diagnostic cutoffs of the weekly-window
diagnostic (D-035). Gold: the hand contract (next Friday 18:00-20:00 ET). Zero model calls. This checks that the
language can EXPRESS the rule; it is not a compiler result (no model writes the expression here)."""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/perturb")); sys.path.insert(0, str(ROOT / "scripts"))
sys.argv = [sys.argv[0]]
import run_perturb as RP  # noqa: E402
from build_perturb import iv  # noqa: E402
from build_perturb2 import next_friday_window  # noqa: E402
from routepit.resolution.resolver import resolve  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.temporal import Window, evaluate  # noqa: E402

RP.B = ROOT / "benchmarks/perturb2"
RP.META = json.loads((RP.B / "templates.json").read_text(encoding="utf-8"))
EXPR = {"op": "weekly", "weekday": "friday", "start": "18:00", "end": "20:00", "tz": "America/New_York"}
items = [json.loads(l) for l in (RP.B / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
base = {}
for i in items:
    if i["template"] == "p4_weekly" and i["variant"] in ("batch", "batchp"):
        base.setdefault((i["base_id"], i["variant"]), i)
ok, n, rows = 0, 0, []
for (b, v), i in sorted(base.items()):
    a = RP.anchor_of(i)
    lo, _ = next_friday_window(a)
    day = datetime(a.year, a.month, a.day, tzinfo=RP.ET)
    cuts = {"reg_day_1900": day + timedelta(hours=19), "next_day_1200": day + timedelta(days=1, hours=12),
            "fri_1700": lo - timedelta(hours=1), "fri_1900": lo + timedelta(hours=1), "fri_2030": lo + timedelta(hours=2, minutes=30)}
    w = evaluate(EXPR, a)
    assert isinstance(w, Window)
    gold_c = RP.contract(i, iv(*next_friday_window(a), i["doc_id"]), [], "hand")
    v2_c = RP.contract(i, iv(w.lower, w.upper, i["doc_id"]), [], "v2-temporal")
    q = i["query"]
    for name, t in cuts.items():
        g = resolve(gold_c, q["route"], q["recipient"], q["purpose"], t)
        p = resolve(v2_c, q["route"], q["recipient"], q["purpose"], t)
        n += 1; ok += g == p
        rows.append({"id": f"{b}__{v}__{name}", "gold": g, "v2_expression": p})
print(f"weekly diagnostic, v2 expression: {ok}/{n}")
write_result(ROOT / "experiments/v2/results_b3_weekly_e2e.json", {"expression": EXPR, "correct": ok, "n": n, "rows": rows},
             stamp("B3", "perturb2", ["benchmarks/perturb2/cases.jsonl"]))
