"""Weekly-window diagnostic (ARIS run 3, D-035). Post hoc repair of a known blind spot: the frozen set-2 cutoffs for
the p4_weekly batch documents cannot tell the intended Friday window from some wrong compiled windows. This adds
diagnostic cutoffs and resolves the CACHED compiler contracts (no model calls). The frozen test results are unchanged
and reported separately. Gold comes from the same hand contract (next Friday 18:00-20:00 ET) and resolver used to
build set 2. No direct-answer comparison is made: direct answers exist only for the original questions.
"""
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/perturb")); sys.path.insert(0, str(ROOT / "scripts"))
sys.argv = [sys.argv[0]]
import run_perturb as RP  # noqa: E402
from build_perturb2 import next_friday_window  # noqa: E402
from build_perturb import iv  # noqa: E402
from routepit.resolution.resolver import resolve  # noqa: E402

RP.B = ROOT / "benchmarks/perturb2"
RP.META = json.loads((RP.B / "templates.json").read_text(encoding="utf-8"))
D = ROOT / "experiments/perturb"
items = [json.loads(l) for l in (RP.B / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
base = {}
for i in items:  # one prototype item per (record, batch document)
    if i["template"] == "p4_weekly" and i["variant"] in ("batch", "batchp"):
        base.setdefault((i["base_id"], i["variant"]), i)


def cutoffs(a):
    lo, _ = next_friday_window(a)
    day = datetime(a.year, a.month, a.day, tzinfo=RP.ET)
    return {"reg_day_1900": day + timedelta(hours=19),          # inside a same-day 18-20 window
            "next_day_1200": day + timedelta(days=1, hours=12),  # the Thursday the reviewer asked for
            "fri_1700": lo - timedelta(hours=1),                 # before the intended window
            "fri_1900": lo + timedelta(hours=1),                 # inside it
            "fri_2030": lo + timedelta(hours=2, minutes=30)}     # after it


systems = {"v0_r0": ("specs_perturb_p2_llm_compiler_r0.json", "v0"), "v0_r1": ("specs_perturb_p2_llm_compiler_r1.json", "v0"),
           "v1_r0": ("specs_perturb_p2_v1_llm_compiler_r0.json", "v1"), "v1_r1": ("specs_perturb_p2_v1_llm_compiler_r1.json", "v1"),
           "qwen_v1_r0": ("specs_perturb_p2_v1_qwen3-8b_llm_compiler_r0.json", "v1"),
           "qwen_v1_r1": ("specs_perturb_p2_v1_qwen3-8b_llm_compiler_r1.json", "v1")}
qs = []
for (b, v), i in sorted(base.items()):
    a = RP.anchor_of(i)
    gold_c = RP.contract(i, iv(*next_friday_window(a), i["doc_id"]), [], "hand")
    for name, t in cutoffs(a).items():
        q = i["query"]
        qs.append({"id": f"{i['base_id']}__{v}__{name}", "item": i, "cutoff": t,
                   "gold": resolve(gold_c, q["route"], q["recipient"], q["purpose"], t)})

out = {"n_questions": len(qs), "gold": {q["id"]: q["gold"] for q in qs}, "systems": {}}
for s, (f, ver) in systems.items():
    specs = json.loads((D / f).read_text(encoding="utf-8"))
    pred, fs = {}, 0
    for q in qs:
        i = q["item"]
        c = RP.llm_contract(i, specs[i["doc_id"]], ver)
        r = resolve(c, i["query"]["route"], i["query"]["recipient"], i["query"]["purpose"], q["cutoff"])
        pred[q["id"]] = r
        fs += r == "AVAILABLE" and q["gold"] != "AVAILABLE"
    acc = sum(pred[q["id"]] == q["gold"] for q in qs) / len(qs)
    out["systems"][s] = {"accuracy": round(acc, 3), "correct": sum(pred[q["id"]] == q["gold"] for q in qs),
                         "false_safe": fs, "pred": pred}
(ROOT / "experiments/analysis/results_weekly_diagnostic.json").write_text(json.dumps(out, indent=1, default=str), encoding="utf-8")
print(out["n_questions"], out["gold"])
for s, r in out["systems"].items():
    print(s, r["correct"], "/", len(qs), "false-safe", r["false_safe"])
