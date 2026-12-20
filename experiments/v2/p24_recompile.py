"""ROADMAP_V4 P2.4 (declared D-089): cost and benefit of recompiling when documentation changes. Zero calls; DEVELOPMENT.
Versions = variants of each perturbation template. Stale = answer a new version's questions with the old version's contract."""
import json
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import v2_splits  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
from routepit.v2.verify import verify  # noqa: E402

V = ROOT / "experiments/v2"


def tokens_per_char():
    tok = json.loads((V / "results_d3_deepseek_tokens.json").read_text(encoding="utf-8"))
    ch = [json.loads(l) for l in (V / "cost_K1_deepseek-flash.jsonl").read_text(encoding="utf-8").splitlines()]
    tr = [r["prompt_chars"] + r["reply_chars"] for r in ch if r["split"] == "transfer"]
    runs = tok["compile_calls"] / 8
    return tok["compile_tokens"] / (sum(tr) / len(tr) * 8 * runs), ch


def main():
    tpc, ch = tokens_per_char()
    out = {"tokens_per_char": round(tpc, 4)}
    for split in ("perturb", "perturb2"):
        s = v2_splits.get(split)
        units = {u["unit_id"]: u for u in s.units()}
        by_unit = defaultdict(list)
        for i in s.items:
            by_unit[s.item_unit(i)].append(i)
        templ = defaultdict(list)
        for u in units:
            templ[u.split("__")[0]].append(u)
        uchars = defaultdict(list)
        for r in ch:
            if r["split"] == split:
                uchars[r["unit"]].append(r["prompt_chars"] + r["reply_chars"])
        cost = {u: tpc * sum(v) / len(v) for u, v in uchars.items()}
        res = {"versions": len(units), "templates": len(templ), "recompile_tokens_per_version": round(sum(cost.values()) / max(1, len(cost))), "runs": {}}
        for r in (0, 1):
            specs = json.loads((V / f"specs_v21_{split}_deepseek-flash_r{r}.json").read_text(encoding="utf-8"))
            agg = {reg: defaultdict(int) for reg in s.regimes}
            for t, vs in templ.items():
                for old in vs:
                    for new in vs:
                        if old == new:
                            continue
                        for i in by_unit[new]:
                            if i["query"]["route"] not in {x["query"]["route"] for x in by_unit[old]}:
                                continue
                            b, pub = s.base(i); tz, cal = s.ctx(i); q = i["query"]
                            def contract(u):
                                sp = specs.get(u, {}); sp = {} if "parse_error" in sp else sp
                                return verify(compile_contract(sp, b, q["route"], s.store, units[u]["docs"], tz, cal, pub), "repair_core", s.store, units[u]["docs"]).contract
                            cf, cs = contract(new), contract(old)
                            for reg in s.regimes:
                                a = s.assumption(i, reg); t_ = datetime.fromisoformat(q["cutoff"]); g = i["labels"][reg]
                                f = resolve(cf, q["route"], q["recipient"], q["purpose"], t_, a).final
                                st = resolve(cs, q["route"], q["recipient"], q["purpose"], t_, a).final
                                d = agg[reg]
                                d["n"] += 1; d["recompiled_correct"] += f == g; d["stale_correct"] += st == g
                                d["recompiled_false_safe"] += f == "AVAILABLE" and g != "AVAILABLE"; d["stale_false_safe"] += st == "AVAILABLE" and g != "AVAILABLE"
                                d["answer_changed"] += f != st; d["gold_changed"] += g != next((x["labels"][reg] for x in by_unit[old] if x["query"]["route"] == q["route"] and x["query"]["cutoff"] == q["cutoff"] and x["query"]["purpose"] == q["purpose"]), g)
            res["runs"][f"r{r}"] = {reg: dict(d) for reg, d in agg.items()}
        out[split] = res
    write_result(V / "results_p24_recompile.json", {"note": "D-089; zero calls; DEVELOPMENT; deepseek-flash v2.1 repair_core", "results": out},
                 stamp("V4-P2.4-recompile", "perturb2", [], model="deepseek-flash", prompt_id="COMPILER_V2_1"))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
