"""R4 W1 analysis (zero calls, DEVELOPMENT): paired per-record bootstrap, deepseek-flash v2 contracts (none / full)
minus the documentation-first direct prompt (one post-freeze run, p13b) on the transfer split. Also pairs and FS."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
import b7_eval as E  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

s = v2_splits.get("transfer")
Q = json.loads((ROOT / "experiments/v2/results_p13b_docs_first_qa.json").read_text(encoding="utf-8"))["preds"]
recs = sorted({i["base_id"] for i in s.items})
pfx, tg = S.MODELS["deepseek v2.1"]
out = {}
for cfg in ("none", "full"):
    for r in (0, 1):
        specs = json.loads((ROOT / f"experiments/v2/{pfx}_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
        P = S.answers(s, S.contracts(s, specs, cfg))
        for reg in s.regimes:
            diff = {b: [0, 0] for b in recs}
            fs_c = fs_q = 0
            for i in s.items:
                g = i["labels"][reg]
                diff[i["base_id"]][0] += (P[reg][i["id"]] == g) - (Q[reg].get(i["id"]) == g)
                diff[i["base_id"]][1] += 1
                fs_c += P[reg][i["id"]] == "AVAILABLE" and g != "AVAILABLE"
                fs_q += Q[reg].get(i["id"]) == "AVAILABLE" and g != "AVAILABLE"
            rng = random.Random(0)
            boots = sorted(sum(diff[b][0] for b in sm) / sum(diff[b][1] for b in sm)
                           for sm in ([rng.choice(recs) for _ in recs] for _ in range(10000)))
            key = f"{cfg} r{r} {reg}"
            out[key] = {"gain_questions": sum(v[0] for v in diff.values()), "gain": round(sum(v[0] for v in diff.values()) / len(s.items), 3),
                        "ci95": [round(boots[250], 3), round(boots[9749], 3)], "fs_contract": fs_c, "fs_docsfirst": fs_q}
            print(key, out[key])
write_result(ROOT / "experiments/v2/results_r4_bootstrap_docsfirst.json",
             {"note": "zero calls, DEVELOPMENT; paired per-record bootstrap 10000x, deepseek-flash contracts minus docs-first direct (one run)", "results": out},
             stamp("R4-W1-bootstrap-docsfirst", "transfer", [], model="deepseek-flash", prompt_id="COMPILER_V2_1"))
