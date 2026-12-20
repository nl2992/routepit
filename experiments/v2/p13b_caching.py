"""ROADMAP_V4 P1.3b offline part (declared D-081): document-caching baseline for deepseek-flash direct QA on transfer.
Zero model calls; reads the API usage stored with each cached T3 reply. DEVELOPMENT."""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in ("experiments/transfer", "experiments/v2"):
    sys.path.insert(0, str(ROOT / d))
_argv, sys.argv = sys.argv, [sys.argv[0]]
import run_transfer as RT  # noqa: E402
sys.argv = _argv
from routepit.llm import prompts  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

CACHE = ROOT / "experiments/llm_cache"
RATIOS = (0.1, 0.25)


def main():
    items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    asm = json.loads((ROOT / "benchmarks/transfer/assumptions.json").read_text(encoding="utf-8"))
    ablock = prompts.ASSUMPTION_BLOCK.format(assumptions="\n".join(f"  {k}: {v}" for k, v in asm.items()))
    want = {}
    for i in items:
        docs = "\n\n".join(f"=== {d} ===\n{RT.doc_text(d)}" for d in RT.ROUTES[i["query"]["route"]][1])
        p = prompts.QA_DOCS.format(question=i["question"], record=json.dumps(dict(i["record"])), query=json.dumps(i["query"]),
                                   assumption_block=ablock, docs=docs)
        want[p] = (i["id"], i["query"]["route"], len(docs))
    found = {}
    for f in CACHE.glob("*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("model", "").startswith("deepseek") and d.get("prompt") in want and d.get("usage"):
            iid, route, dchars = want[d["prompt"]]
            found[iid] = {"route": route, "usage": d["usage"], "prompt_chars": len(d["prompt"]), "doc_chars": dchars}
    if len(found) < 90:
        sys.exit(f"only {len(found)} of {len(items)} T3 prompts found in the cache")
    obs = {"prompt": 0, "hit": 0, "miss": 0, "completion": 0}
    bound = {"hit": 0, "miss": 0}
    by_route = defaultdict(list)
    for iid, r in found.items():
        u = r["usage"]
        obs["prompt"] += u["prompt_tokens"]; obs["completion"] += u["completion_tokens"]
        obs["hit"] += u.get("prompt_cache_hit_tokens", 0); obs["miss"] += u.get("prompt_cache_miss_tokens", u["prompt_tokens"])
        by_route[r["route"]].append(r)
    for route, rs in by_route.items():
        for k, r in enumerate(rs):
            u = r["usage"]
            doc_tok = u["prompt_tokens"] * r["doc_chars"] / r["prompt_chars"]
            if k == 0:
                bound["miss"] += u["prompt_tokens"]
            else:
                bound["hit"] += doc_tok; bound["miss"] += u["prompt_tokens"] - doc_tok
    n = len(found)
    eff = lambda hit, miss, ratio: (hit * ratio + miss) / n
    res = {"note": "D-081; zero calls; DEVELOPMENT; cache-friendly bound assumes the reordered prompt keeps T3's accuracy (not measured)",
           "questions_found": n,
           "observed": {"prompt_tokens_per_q": round(obs["prompt"] / n), "cache_hit_tokens_per_q": round(obs["hit"] / n),
                        "cache_miss_tokens_per_q": round(obs["miss"] / n), "completion_tokens_per_q": round(obs["completion"] / n),
                        "hit_share": round(obs["hit"] / obs["prompt"], 3)},
           "cache_friendly_bound": {"cache_hit_tokens_per_q": round(bound["hit"] / n), "cache_miss_tokens_per_q": round(bound["miss"] / n),
                                    "hit_share": round(bound["hit"] / obs["prompt"], 3)},
           "miss_equivalent_prompt_tokens_per_q": {f"hit/miss={r}": {"observed": round(eff(obs["hit"], obs["miss"], r)),
                                                                      "cache_friendly": round(eff(bound["hit"], bound["miss"], r))} for r in RATIOS}}
    write_result(ROOT / "experiments/v2/results_p13b_caching.json", res,
                 stamp("V4-P1.3b-caching", "transfer", ["benchmarks/transfer/cases.jsonl"], model="deepseek-flash", prompt_id="QA_DOCS"))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
