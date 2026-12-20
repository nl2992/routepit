"""E1 analysis (zero calls, DEVELOPMENT): paired per-record bootstrap, compiler (v2.1, no verifier, pre-declared arm)
minus direct QA + docs with the same model, transfer split. Records (14 base cases) are resampled."""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

s = v2_splits.get("transfer")
QA = {"deepseek v2.1": "experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json",
      "luna v2.1": "experiments/transfer/preds_transfer_llm_qa_docs.json",
      "gemma v2.1": "experiments/transfer/preds_transfer_llm_qa_docs_gemma3-12b.json"}
recs = sorted({i["base_id"] for i in s.items})
out = {}
for m, f in QA.items():
    pfx, tg = S.MODELS[m]
    Q = json.loads((ROOT / f).read_text(encoding="utf-8"))
    for cfg in ("none", "full"):
        for r in (0, 1):
            specs = json.loads((ROOT / f"experiments/v2/{pfx}_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
            P = S.answers(s, S.contracts(s, specs, cfg))
            for reg in s.regimes:
                diff = {b: [0, 0] for b in recs}
                for i in s.items:
                    g = i["labels"][reg]
                    diff[i["base_id"]][0] += (P[reg][i["id"]] == g) - (Q[reg][i["id"]] == g)
                    diff[i["base_id"]][1] += 1
                rng = random.Random(0)
                boots = []
                for _ in range(10000):
                    smp = [rng.choice(recs) for _ in recs]
                    boots.append(sum(diff[b][0] for b in smp) / sum(diff[b][1] for b in smp))
                boots.sort()
                est = sum(v[0] for v in diff.values()) / len(s.items)
                better = sum(v[0] > 0 for v in diff.values()); worse = sum(v[0] < 0 for v in diff.values())
                key = f"{m} {cfg} r{r} {reg}"
                out[key] = {"gain": round(est, 3), "ci95": [round(boots[250], 3), round(boots[9749], 3)], "records_better": better, "records_worse": worse}
                print(key, out[key])
write_result(ROOT / "experiments/v2/results_e1_paired_bootstrap.json", {"note": "zero calls, DEVELOPMENT; paired per-record bootstrap 10000x, compiler minus same-model direct QA", "results": out},
             stamp("E1-paired-bootstrap", "transfer", [], model="mixed", prompt_id="COMPILER_V2_1"))
