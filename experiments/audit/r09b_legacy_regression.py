"""ROADMAP_V3 09b regression (zero calls): after replacing placeholder evidence hashes in the legacy code, recompute
every legacy prediction file that can be rebuilt offline (null, rule compiler, and LLM compiler from stored specs)
and compare with the committed predictions. Also counts how many evidence refs now carry a real hash and offsets."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.argv = [sys.argv[0]]
res, ev = {}, {"refs": 0, "real_hash": 0, "located": 0}


def tally(c):
    d = c.model_dump(mode="json") if hasattr(c, "model_dump") else c
    stack = [d]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            if "doc_sha256" in x:
                ev["refs"] += 1
                ev["real_hash"] += x["doc_sha256"] != "0" * 64
                ev["located"] += x.get("char_start") is not None
            stack.extend(x.values())
        elif isinstance(x, list):
            stack.extend(x)
    return c


def cmp(name, new, path):
    if not path.exists():
        return
    old = json.loads(path.read_text(encoding="utf-8"))
    wrap = lambda d: d if isinstance(next(iter(d.values())), dict) else {"doc": d}
    new, old = wrap(new), wrap(old)
    diff = sum(new[r][k] != old[r][k] for r in new for k in new[r] if r in old and k in old[r])
    res[name] = {"compared": sum(len(v) for v in new.values()), "differ": diff}


def run_family(split, mod):
    sys.path.insert(0, str(ROOT / f"experiments/{split}"))
    M = __import__(mod)
    items = [json.loads(l) for l in (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    O = ROOT / f"experiments/{split}"
    if hasattr(M, "null_tv"):
        cmp(f"{split} null", M.resolve_all(items, lambda i: tally(M.build_contract(i, M.null_tv(i), [], "null"))), O / f"preds_{split}_null_contract.json")
    cmp(f"{split} rule", M.resolve_all(items, lambda i: tally(M.build_contract(i, *M.rule_tv(i), "rule_compiler_v0"))), O / f"preds_{split}_rule_compiler.json")
    for f in sorted(O.glob(f"specs_{split}_llm_compiler*_r*.json")):
        ver = "v1" if "_v1" in f.name else "v0"
        specs = json.loads(f.read_text(encoding="utf-8"))
        p = M.resolve_all(items, lambda i: tally(M.llm_contract(i, specs[i["query"]["route"]], ver)))
        cmp(f"{split} {f.stem[6:]}", p, O / f.name.replace("specs_", "preds_"))


run_family("transfer", "run_transfer")
run_family("heldout", "run_heldout")
sys.path.insert(0, str(ROOT / "experiments/perturb"))
import run_perturb as P  # noqa: E402
for st, sfx in (("perturb", ""), ("perturb2", "_p2")):
    P.B = ROOT / "benchmarks" / st
    P.META = json.loads((P.B / "templates.json").read_text(encoding="utf-8"))
    items = [json.loads(l) for l in (P.B / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
    O = ROOT / "experiments/perturb"
    cmp(f"{st} null", P.predict(items, lambda i: tally(P.contract(i, P.null_tv(i), [], "null"))), O / f"preds_perturb{sfx}_null_contract.json")
    cmp(f"{st} rule", P.predict(items, lambda i: tally(P.rule_contract(i))), O / f"preds_perturb{sfx}_rule_compiler.json")
    for f in sorted(O.glob(f"specs_perturb{sfx}_*llm_compiler_r*.json")):
        if sfx == "" and f.name.startswith("specs_perturb_p2"):
            continue
        ver = "v1" if "_v1" in f.name else "v0"
        specs = json.loads(f.read_text(encoding="utf-8"))
        cmp(f"{st} {f.stem[6:]}", P.predict(items, lambda i: tally(P.llm_contract(i, specs[i["doc_id"]], ver))), O / f.name.replace("specs_", "preds_"))
out = {"note": "zero calls; differ = answers that changed after the evidence-hash change", "files": res, "evidence_refs": ev,
       "total_differ": sum(v["differ"] for v in res.values())}
(ROOT / "experiments/audit/results_r09b_legacy_regression.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps(out, indent=1))
