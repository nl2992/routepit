"""Opus advisor action 2 (zero calls, DEVELOPMENT): exact paired McNemar tests on false-safe calls, verified contracts
(reject/repair arm, first run) against the same model's direct answers on the same questions of each real split."""
import json, sys
from math import comb
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import s1_salvage as S, v2_splits  # noqa: E402
DIRECT = {("luna v2.1", "pilot"): "experiments/llm/preds_pilot_llm_qa_docs.json",
          ("luna v2.1", "heldout"): "experiments/heldout/preds_heldout_llm_qa_docs.json",
          ("luna v2.1", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs.json",
          ("deepseek v2.1", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs_deepseek-flash.json",
          ("gemma v2.1", "transfer"): "experiments/transfer/preds_transfer_llm_qa_docs_gemma3-12b.json"}  # as in r4_pooled_fs.py
from routepit.v2.provenance import stamp, write_result  # noqa: E402


def p_exact(b, c):  # two-sided exact McNemar
    n = b + c
    return 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(b, c) + 1)) / 2**n)


res, pooled = {}, {}
for m in ("deepseek v2.1", "luna v2.1", "gemma v2.1"):
    pfx, tg = S.MODELS[m]
    for split in ("pilot", "heldout", "transfer"):
        if (m, split) not in DIRECT:
            continue
        s = v2_splits.get(split)
        f = ROOT / f"experiments/v2/{pfx}_{split}{tg}_r0.json"
        if not f.exists():
            continue
        P = S.answers(s, S.contracts(s, json.loads(f.read_text(encoding="utf-8")), "full"))
        Q = json.loads((ROOT / DIRECT[(m, split)]).read_text(encoding="utf-8"))
        for reg in s.regimes:
            fsc = lambda A, i: A[reg].get(i["id"]) == "AVAILABLE" and i["labels"][reg] != "AVAILABLE"
            b = sum(fsc(Q, i) and not fsc(P, i) for i in s.items)  # direct only
            c = sum(fsc(P, i) and not fsc(Q, i) for i in s.items)  # contract only
            res[f"{m} {split} {reg}"] = {"n": len(s.items), "direct_only": b, "contract_only": c, "p": round(p_exact(b, c), 6)}
            k = f"{m} {reg}"; pp = pooled.setdefault(k, {"n": 0, "direct_only": 0, "contract_only": 0})
            pp["n"] += len(s.items); pp["direct_only"] += b; pp["contract_only"] += c
for k, v in pooled.items():
    v["p"] = p_exact(v["direct_only"], v["contract_only"])
for k, v in {**res, **{"POOLED " + a: b for a, b in pooled.items()}}.items():
    print(k, v)
write_result(ROOT / "experiments/v2/results_r7_mcnemar_fs.json", {"note": "zero calls, DEVELOPMENT; exact McNemar on false-safe, verified contracts (full arm, run 0) vs direct", "per_split": res, "pooled": pooled},
             stamp("R7-mcnemar-fs", "transfer", [], model="mixed", prompt_id="COMPILER_V2_1"))
