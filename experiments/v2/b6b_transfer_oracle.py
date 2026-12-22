"""B6b (ROADMAP_V2): oracle ablations on the transfer split, zero model calls. DEVELOPMENT analysis (D-040).
Gold = the hand contracts in scripts/build_transfer.py (source of the human-verified labels, D-028), bridged to v2;
accepted only if the v2 resolver reproduces all 95 strict and practical labels. Same five conditions as B6a; the
verifier here also checks quote existence against the stored transfer snapshots. Pair accuracy (26 route/purpose
pairs, 12 purpose pairs) is reported per condition."""
import json
import re
import sys
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in ("scripts", "experiments/transfer", "experiments/v2"):
    sys.path.insert(0, str(ROOT / d))
sys.argv = [sys.argv[0]]
import build_transfer as BT  # noqa: E402
import run_transfer as RT  # noqa: E402
from b6_oracle_ablations import CONDS, swap  # noqa: E402
from routepit.v2.convert import from_v1  # noqa: E402
from routepit.v2.evidence import DocStore  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402
from routepit.v2.verify import verify  # noqa: E402

STORE = DocStore(ROOT / "data/transfer_documents/manifest.jsonl", ROOT)
items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
base = {i["base_id"]: i for i in items if i["variant_dim"] is None}
pairs = [(base[i["base_id"]]["id"], i["id"], "route" if i["variant_dim"].startswith("route") else "purpose") for i in items
         if (i["variant_dim"] or "").startswith(("route:", "purpose:")) and i["query"]["cutoff"] == base[i["base_id"]]["query"]["cutoff"]]


def gold_contract(i):
    r, fam = i["record"], i["family"]
    if fam == "FEDREG":
        return BT.fedreg(date.fromisoformat(r["publication_date"]), r["record_id"])[1]
    if fam == "USDA":
        return BT.usda(datetime.fromisoformat(r["scheduled_release_et"]), r["record_id"])[1]
    if fam == "UK_DBT":
        return BT.dbt(datetime.fromisoformat(r["scheduled_release_uk"]), r["record_id"])[1]
    return BT.ons(date.fromisoformat(r["publication_date"]), r["market_sensitive"], r["record_id"])[1]


def main():
    # ---- regression gate: v2 bridge of the hand contracts reproduces every verified label
    n_adj = 0
    for i in items:
        q, g = i["query"], from_v1(gold_contract(i))
        t = datetime.fromisoformat(q["cutoff"])
        for reg in ("strict", "practical"):
            a = resolve(g, q["route"], q["recipient"], q["purpose"], t, BT.assumption_for(i) if reg == "practical" else None)
            m = re.search(rf"ADJUDICATED {reg}: (\w+) ->", i.get("label_status", ""))
            assert a.final == (m.group(1) if m else i["labels"][reg]), (i["id"], reg, a.final, i["labels"][reg])
            n_adj += bool(m)
    print("gate: v2 hand contracts reproduce all", len(items), "transfer items x 2 regimes on pre-adjudication labels;",
          n_adj, "cells were changed by human adjudication (D-109) and score as errors for the reference contract")
    out = {"note": "DEVELOPMENT analysis (D-040); zero model calls", "gate": "passed", "runs": {}}
    for r, ver in (("r0", "v0"), ("r1", "v0"), ("v1_r0", "v1"), ("v1_r1", "v1"), ("qwen3-8b_r0", "v0"), ("qwen3-8b_r1", "v0"),
                   ("v1_qwen3-8b_r0", "v1"), ("v1_qwen3-8b_r1", "v1")):
        specs = json.loads((ROOT / f"experiments/transfer/specs_transfer_llm_compiler_{r}.json").read_text(encoding="utf-8"))
        preds = {f"{reg}:{c}": {} for reg in ("strict", "practical") for c in CONDS}
        for i in items:
            q = i["query"]
            t = datetime.fromisoformat(q["cutoff"])
            spec = specs.get(q["route"], {})
            pred, gold = from_v1(RT.llm_contract(i, spec, ver)), from_v1(gold_contract(i))
            cs = {"pred": pred, "pred+rep": verify(pred, "repair", STORE, RT.ROUTES[q["route"]][1]).contract,
                  "goldT+predP": swap(pred, gold, True), "predT+goldP": swap(pred, gold, False), "gold": gold}
            for reg in ("strict", "practical"):
                asm = BT.assumption_for(i) if reg == "practical" else None
                for c, con in cs.items():
                    preds[f"{reg}:{c}"][i["id"]] = resolve(con, q["route"], q["recipient"], q["purpose"], t, asm).final
        lab = {i["id"]: i["labels"] for i in items}
        row = {}
        for k, p in preds.items():
            reg = k.split(":")[0]
            acc = sum(p[x] == lab[x][reg] for x in p) / len(p)
            fs = sum(p[x] == "AVAILABLE" and lab[x][reg] != "AVAILABLE" for x in p) / len(p)
            pr = sum(p[a] == lab[a][reg] and p[b] == lab[b][reg] for a, b, _ in pairs)
            pp = sum(p[a] == lab[a][reg] and p[b] == lab[b][reg] for a, b, kind in pairs if kind == "purpose")
            row[k] = {"acc": round(acc, 3), "false_safe": round(fs, 3), "pairs": f"{pr}/{len(pairs)}",
                      "purpose_pairs": f"{pp}/{sum(k_ == 'purpose' for *_, k_ in pairs)}"}
        out["runs"][r] = row
        for reg in ("strict", "practical"):
            print(f"{r:16s} {reg:9s} " + "  ".join(f"{c} {row[f'{reg}:{c}']['acc']:.2f}/{row[f'{reg}:{c}']['false_safe']:.2f} p{row[f'{reg}:{c}']['pairs']} pp{row[f'{reg}:{c}']['purpose_pairs']}" for c in CONDS))
    ins = ["benchmarks/transfer/cases.jsonl", "data/transfer_documents/manifest.jsonl"]
    write_result(ROOT / "experiments/v2/results_b6b_transfer_oracle.json", out, stamp("B6b", "transfer", ins))


if __name__ == "__main__":
    main()
