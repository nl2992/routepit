"""A3c: DRAFT factorised labels (A, P, V, modality) for the 95 transfer items, derived from the hand contracts in
scripts/build_transfer.py (the source of the human-checked labels, D-028), in the same way as A3a. Each row must
recombine to the existing strict and practical labels. Also marks the items whose label depends on a policy scope
the quote does not name (D-044e). DRAFT: needs human verification; never gold."""
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2"))
import a3_factorised_labels as A3  # noqa: E402
import b6b_transfer_oracle as B6B  # noqa: E402
from b6b_transfer_oracle import BT  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402

NAMED = ("research", "backtest", "trading", "trade", "publish", "publication", "internal")



def pre_adjudication(i, reg):
    """Hand contracts encode the labels before human adjudication (D-109); adjudicated cells are noted in label_status."""
    import re
    m = re.search(rf"ADJUDICATED {reg}: (\w+) ->", i.get("label_status", ""))
    return m.group(1) if m else i["labels"][reg]

def main():
    items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    rows = []
    for i in items:
        c, q = B6B.gold_contract(i), i["query"]
        row = {"id": i["id"], "label_status": A3.DRAFT.replace("A3a", "A3c")}
        for reg in ("strict", "practical"):
            f = A3.factorise(c, q, BT.assumption_for(i) if reg == "practical" else None)
            assert f["final"] == pre_adjudication(i, reg), (i["id"], reg, f["final"], i["labels"][reg])  # D-109
            spans = f["evidence"]["policy"] if isinstance(f["evidence"], dict) else []
            f["permission_rests_on_unnamed_scope"] = f["permission"] == "NO" and bool(spans) and not any(
                w in s.lower() for s in spans for w in NAMED)
            row[reg] = f
        rows.append(row)
    out = ROOT / "benchmarks/factorised/transfer.jsonl"
    out.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    summ = {reg: {k: dict(Counter(r[reg][k] for r in rows)) for k in ("access", "permission", "modality")} for reg in ("strict", "practical")}
    unnamed = sum(r["strict"]["permission_rests_on_unnamed_scope"] for r in rows)
    print(len(rows), "items; recombination matches every label;", unnamed, "strict P=NO items rest on a quote naming no purpose")
    print(json.dumps(summ))
    write_result(ROOT / "experiments/v2/results_a3c_transfer_factorised.json",
                 {"n": len(rows), "recombines_to_label": True, "summary": summ, "strict_P_no_on_unnamed_scope": unnamed},
                 stamp("A3c", "transfer", ["benchmarks/transfer/cases.jsonl", "scripts/build_transfer.py"]))


if __name__ == "__main__":
    main()
