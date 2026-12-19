"""B0 (ROADMAP_V2, D-040): why do compilers get 0/12 transfer purpose pairs? Zero model calls; reads cached specs and
predictions. DEVELOPMENT analysis on the transfer split.
For each purpose pair (base item vs purpose variant at the same cutoff) and each compiler run: which member is wrong,
and does the cached spec contain a policy for the route (and which purposes it lists)."""
import json
from collections import Counter
from pathlib import Path

from routepit.v2.provenance import stamp, write_result

ROOT = Path(__file__).resolve().parents[2]
D = ROOT / "experiments/transfer"
it = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
base = {i["base_id"]: i for i in it if i["variant_dim"] is None}
pairs = [(base[i["base_id"]], i) for i in it if (i["variant_dim"] or "").startswith("purpose:")
         and i["query"]["cutoff"] == base[i["base_id"]]["query"]["cutoff"]]
RUNS = ["llm_compiler_r0", "llm_compiler_r1", "llm_compiler_v1_r0", "llm_compiler_v1_r1",
        "llm_compiler_qwen3-8b_r0", "llm_compiler_qwen3-8b_r1", "llm_compiler_v1_qwen3-8b_r0", "llm_compiler_v1_qwen3-8b_r1"]
out = {"note": "DEVELOPMENT analysis (D-040); zero model calls", "n_pairs": len(pairs), "runs": {}}
for r in RUNS:
    P = json.loads((D / f"preds_transfer_{r}.json").read_text(encoding="utf-8"))
    S = json.loads((D / f"specs_transfer_{r}.json").read_text(encoding="utf-8"))
    who, cause = Counter(), Counter()
    for b, v in pairs:
        bw = P["strict"][b["id"]] != b["labels"]["strict"]
        vw = P["strict"][v["id"]] != v["labels"]["strict"]
        who["both_right" if not (bw or vw) else "base_wrong" if bw and not vw else "variant_wrong" if vw and not bw else "both_wrong"] += 1
        if bw:
            spec = next((s for k, s in S.items() if k.split("|")[-1] == b["query"]["route"]), {})
            pols = spec.get("policies") or []
            hit = [p for p in pols if not p.get("purposes") or b["query"]["purpose"] in p.get("purposes")]
            cause["policy_covers_base_purpose" if hit else "no_matching_policy_(access/timing)"] += 1
    out["runs"][r] = {"pairs": dict(who), "base_wrong_cause": dict(cause)}
    print(f"{r:30s} {dict(who)} {dict(cause)}")
ins = ["benchmarks/transfer/cases.jsonl"] + [f"experiments/transfer/{k}_transfer_{r}.json" for r in RUNS for k in ("preds", "specs")]
write_result(ROOT / "experiments/v2/results_b0_purpose_pairs.json", out, stamp("B0", "transfer", ins))
