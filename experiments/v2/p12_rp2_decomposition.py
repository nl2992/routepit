"""ROADMAP_V4 P1.2a development diagnostic: the RP2 error decomposition (scripts/score_rp2.py) applied to the transfer
split, factorised reference labels (DRAFT, derived from the author-written contracts, A3c) vs the stored v2.1 contracts
of three models x 2 runs, strict and practical, verifier modes none and repair_core. Zero model calls; DEVELOPMENT."""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2")); sys.path.insert(0, str(ROOT / "scripts"))
import score_rp2 as S  # noqa: E402
import v2_splits  # noqa: E402
from routepit.v2.compiler_v2 import compile_contract  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
from routepit.v2.verify import verify  # noqa: E402

MODELS = {"gpt-6-luna": "", "deepseek-flash": "_deepseek-flash", "gemma3-12b": "_gemma3-12b"}
s = v2_splits.get("transfer")
units = {u["unit_id"]: u for u in s.units()}
fact = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "benchmarks/factorised/transfer.jsonl").read_text(encoding="utf-8").splitlines()}
kind = {i["id"]: ("purpose_variant" if (i["variant_dim"] or "").startswith("purpose") else "other") for i in s.items}
out = {}
for model, tg in MODELS.items():
    for r in (0, 1):
        specs = json.loads((ROOT / f"experiments/v2/specs_v21_transfer{tg}_r{r}.json").read_text(encoding="utf-8"))
        for mode in ("none", "repair_core"):
            for reg in s.regimes:
                gold, preds = [], {}
                for i in s.items:
                    base, pub = s.base(i); unit = s.item_unit(i); tz, cal = s.ctx(i)
                    sp = specs.get(unit, {}); sp = {} if "parse_error" in sp else sp
                    c = compile_contract(sp, base, i["query"]["route"], s.store, units[unit]["docs"], tz, cal, pub)
                    c = verify(c, mode, s.store, units[unit]["docs"]).contract
                    q = i["query"]
                    a = resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]), s.assumption(i, reg))
                    f = fact[i["id"]][reg]
                    gold.append({"id": i["id"], "category": kind[i["id"]], "access": f["access"], "permission": f["permission"],
                                 "validity": f["validity"], "final": i["labels"][reg]})
                    preds[i["id"]] = {"access": a.access, "permission": a.permission, "validity": a.validity, "final": a.final}
                out[f"{model} r{r} {mode} {reg}"] = S.score(gold, preds)
write_result(ROOT / "experiments/v2/results_p12_rp2_decomposition.json",
             {"note": "RP2 decomposition on transfer; factorised reference labels are DRAFT (A3c); zero calls; DEVELOPMENT", "results": out},
             stamp("V4-P1.2a-decomposition", "transfer", ["benchmarks/transfer/cases.jsonl", "benchmarks/factorised/transfer.jsonl"], model="mixed", prompt_id="COMPILER_V2_1"))
for k, v in out.items():
    o = v["overall"]
    print(k, {x: o.get(x, 0) for x in ("final_correct", "access_only", "permission_only", "validity_only", "multiple", "final_only")},
          "purpose:", {x: v["by_category"].get("purpose_variant", {}).get(x, 0) for x in ("n", "final_correct", "permission_only", "access_only", "multiple")})
