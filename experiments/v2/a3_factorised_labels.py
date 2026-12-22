"""A3a (ROADMAP_V2, D-040): DRAFT factorised labels derived from the hand (oracle) contracts. Zero model calls.

For each item: access (A), permission (P) and validity (V) as YES / NO / UNKNOWN, the temporal modality of the route's
availability evidence, the evidence spans, and the final answer recombined by strong-Kleene conjunction. The
recombined answer must equal the item's existing label (checked; the script fails otherwise).
Splits: pilot (strict + practical regimes; adapters/pilot.py contracts), perturbation sets 1 and 2 ('doc' regime;
scripts/build_perturb*.py contracts). Transfer and held-out have no hand contracts and are not covered here.
Every label is DRAFT - needs human verification (A3b). Output: benchmarks/factorised/<split>.jsonl."""
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import build_perturb as BP  # noqa: E402
import build_perturb2 as BP2  # noqa: E402
from routepit.adapters.pilot import ASSUMPTIONS, contract_for  # noqa: E402
from routepit.resolution.resolver import availability, permission  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

YN = {"T": "YES", "F": "NO", "U": "UNKNOWN"}
DRAFT = "DRAFT - needs human verification (derived from hand contract, A3a)"



def pre_adjudication(i, reg):
    """Hand contracts encode the labels before human adjudication (D-109); adjudicated cells are noted in label_status."""
    import re
    m = re.search(rf"ADJUDICATED {reg}: (\w+) ->", i.get("label_status", ""))
    return m.group(1) if m else i["labels"][reg]

def modality(tv) -> str:
    if tv is None:
        return "none"
    if tv.state == "exact":
        return "observed_exact"
    if tv.state == "interval":
        return "date_only_interval" if tv.precision == "day" else "guaranteed_window"
    if tv.state == "scheduled":
        return "scheduled"
    if tv.state == "typical":
        return "lower_bound_only" if tv.lower is not None else "typical_no_guarantee"
    return "none"


def kleene(parts):
    return "UNAVAILABLE" if "NO" in parts else "AVAILABLE" if all(p == "YES" for p in parts) else "UNRESOLVED"


def factorise(c, q, assumption):
    t = datetime.fromisoformat(q["cutoff"])
    a = next((x for x in c.access if x.route.endpoint == q["route"] and x.recipient_class == q["recipient"]), None)
    if a is None:
        return {"access": "UNKNOWN", "permission": "UNKNOWN", "validity": "NOT_REQUIRED", "modality": "route_not_described",
                "evidence": [], "final": "UNRESOLVED"}
    A = YN[availability(c, a, t, assumption)]
    P = YN[permission(c, a, q["purpose"], t)]
    pol_ev = [e.span for p in c.policy if p.in_force(t) for e in p.evidence]
    return {"access": A, "permission": P, "validity": "NOT_REQUIRED", "modality": modality(a.route_availability),
            "evidence": {"access": [e.span for e in a.route_availability.evidence], "policy": pol_ev}, "final": kleene([A, P])}


def pilot_rows():
    items = [json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    for i in items:
        c, q = contract_for(i), i["query"]
        row = {"id": i["id"], "label_status": DRAFT}
        for reg in ("strict", "practical"):
            f = factorise(c, q, ASSUMPTIONS.get(q["route"]) if reg == "practical" else None)
            assert f["final"] == pre_adjudication(i, reg), (i["id"], reg, f["final"], i["labels"][reg])  # D-109
            row[reg] = f
        yield row


def perturb_rows(split, templates):
    items = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / f"benchmarks/{split}/cases.jsonl").read_text(encoding="utf-8").splitlines()}
    for t in templates:
        for ri, a in enumerate(t["records"]):
            rec = {"source": t["provider"], "record_id": f"{t['tid']}_rec{ri + 1}", "synthetic": True, **t["record_fields"](a)}
            for vid in t["variants"]:
                c = BP.contract(t, rec, a, vid)
                for qid, *_ in t["queries"]:
                    i = items[f"{t['tid']}__rec{ri + 1}__{vid}__{qid}"]
                    f = factorise(c, i["query"], None)
                    assert f["final"] == i["labels"]["doc"], (i["id"], f["final"], i["labels"]["doc"])
                    yield {"id": i["id"], "label_status": DRAFT, "doc": f}


def main():
    out = ROOT / "benchmarks/factorised"
    out.mkdir(exist_ok=True)
    summary = {}
    for split, rows in (("pilot", pilot_rows()), ("perturb", perturb_rows("perturb", BP.T)), ("perturb2", perturb_rows("perturb2", BP2.T2))):
        rows = list(rows)
        (out / f"{split}.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
        regs = [k for k in ("strict", "practical", "doc") if k in rows[0]]
        summary[split] = {"n": len(rows), "recombines_to_label": True, **{
            reg: {f: dict(sorted(__import__("collections").Counter(r[reg][f] for r in rows).items())) for f in ("access", "permission", "modality")}
            for reg in regs}}
        print(split, len(rows), "items; recombination matches every label")
    ins = ["benchmarks/pilot/cases.jsonl", "benchmarks/perturb/cases.jsonl", "benchmarks/perturb2/cases.jsonl"]
    write_result(ROOT / "experiments/v2/results_a3_factorised.json", {"summary": summary}, stamp("A3a", "pilot", ins))


if __name__ == "__main__":
    main()
