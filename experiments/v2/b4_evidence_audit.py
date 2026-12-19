"""B4 (ROADMAP_V2): audit the evidence quotes in cached v0/v1 compiler specs with the v2 evidence checks. Zero model
calls. DEVELOPMENT analysis (D-040) on pilot and transfer specs.
Per quote: exists (found in the stored snapshot, real SHA-256 + offsets), supports (rule-based: timing quote carries a
time; a guaranteed interval quote carries a guarantee and no hedge; a policy quote carries restriction wording), and
for policies the scope check (listed purposes / recipients the quote does not mention)."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/transfer"))
from routepit.compilation.llm_compiler import route_docs  # noqa: E402
from routepit.v2.evidence import DocStore, scope, supports  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
import run_transfer as RT  # noqa: E402

STORES = {"pilot": DocStore(ROOT / "data/raw_documents/manifest.jsonl", ROOT),
          "transfer": DocStore(ROOT / "data/transfer_documents/manifest.jsonl", ROOT)}
RUNS = {"pilot": [f"experiments/llm/specs_llm_compiler_{r}.json" for r in ("r0", "r1", "r2", "v1_r0", "v1_r1")],
        "transfer": [f"experiments/transfer/specs_transfer_llm_compiler_{r}.json" for r in ("r0", "r1", "v1_r0", "v1_r1")]}


def docs_for(split, key):
    if split == "pilot":
        fam, route = key.split("|")
        return route_docs(fam, route)
    return RT.ROUTES[key.split("|")[-1]][1]


def audit(split, path):
    st, S = STORES[split], json.loads((ROOT / path).read_text(encoding="utf-8"))
    c, flags = Counter(), []
    for key, spec in S.items():
        if "parse_error" in spec:
            c["parse_error"] += 1
            continue
        docs = docs_for(split, key)
        ra = spec.get("route_availability") or {}
        q = ra.get("evidence_quote")
        if q:
            ev = st.locate(q, docs)
            c["timing_quotes"] += 1
            c["timing_exists"] += ev is not None
            if ev is not None:
                c["timing_supports_time"] += supports("timing_value", ev["span"])
                if ra.get("state") == "interval":
                    c["interval_claims"] += 1
                    g = supports("guaranteed_bound", ev["span"])
                    c["interval_with_guarantee_wording"] += g
                    if not g:
                        flags.append({"route": key, "kind": "interval_without_guarantee", "span": ev["span"][:200]})
        for p in spec.get("policies") or []:
            c["policies"] += 1
            ev = st.locate(p.get("evidence_quote") or "", docs)
            c["policy_exists"] += ev is not None
            if ev is None:
                continue
            c["policy_supports_restriction"] += supports("restriction", ev["span"])
            sc = scope(p.get("purposes") or [], p.get("recipient_classes") or [], ev["span"])
            if not (p.get("purposes") or []):
                c["policy_empty_purpose_list"] += 1
                if not sc["blanket"]:
                    flags.append({"route": key, "kind": "empty_purposes_without_blanket_wording", "span": ev["span"][:200]})
            if sc["unsupported_purposes"]:
                c["policy_overextended_purposes"] += 1
                flags.append({"route": key, "kind": "unsupported_purposes", "purposes": sc["unsupported_purposes"], "span": ev["span"][:200]})
    return dict(c), flags


out = {"note": "DEVELOPMENT analysis (D-040); zero model calls; rule-based checks, no LLM judge", "runs": {}}
for split, paths in RUNS.items():
    for p in paths:
        c, flags = audit(split, p)
        out["runs"][p] = {"counts": c, "flags": flags}
        print(p.split("/")[-1], c)
        for f in flags:
            print("    ", f["route"], f["kind"], f.get("purposes", ""), "|", f["span"][:110])
ins = [p for ps in RUNS.values() for p in ps] + ["data/raw_documents/manifest.jsonl", "data/transfer_documents/manifest.jsonl"]
write_result(ROOT / "experiments/v2/results_b4_evidence_audit.json", out, stamp("B4", "transfer", ins))
