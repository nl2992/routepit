"""E1 analysis (zero calls, DEVELOPMENT): the pre-declared D-043 pair metrics (26 route/purpose pairs, 12 purpose pairs,
original labels) for every transfer system, so baselines and compilers are scored the same way."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import b7_eval as E  # noqa: E402
import s1_salvage as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

s = v2_splits.get("transfer")
files = {"route-agnostic": "preds_transfer_route_agnostic.json", "v1 compiler r0": "preds_transfer_llm_compiler_v1_r0.json",
         "v1 compiler r1": "preds_transfer_llm_compiler_v1_r1.json", "direct QA [luna]": "preds_transfer_llm_qa_docs.json",
         "direct QA [deepseek]": "preds_transfer_llm_qa_docs_deepseek-flash.json", "direct QA [gemma]": "preds_transfer_llm_qa_docs_gemma3-12b.json"}
systems = {k: json.loads((ROOT / "experiments/transfer" / f).read_text(encoding="utf-8")) for k, f in files.items()}
for m in ("luna v2.1", "deepseek v2.1", "gemma v2.1"):
    pfx, tg = S.MODELS[m]
    for cfg in ("none", "full"):
        for r in (0, 1):
            specs = json.loads((ROOT / f"experiments/v2/{pfx}_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
            systems[f"{m} {cfg} r{r}"] = S.answers(s, S.contracts(s, specs, cfg))
out = {}
for k, P in systems.items():
    out[k] = {}
    for reg in s.regimes:
        tp = E.transfer_pairs(s, {f"{reg}:x": P[reg]})[f"{reg}:x"]
        out[k][reg] = {"pairs": tp["pairs"], "purpose_pairs": tp["purpose_pairs"]}
    print(f"{k:28s}", out[k])
write_result(ROOT / "experiments/v2/results_e1_pairs.json", {"note": "zero calls, DEVELOPMENT; D-043 pair metrics, original labels", "results": out},
             stamp("E1-pairs", "transfer", [], model="mixed", prompt_id="COMPILER_V2_1"))
