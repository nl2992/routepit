"""R20 W2 (zero model calls, DEVELOPMENT): second-annotator agreement on the real-document sample split by convention
dependence, from stored blind labels (benchmarks/second_annotator, before adjudication). An item-regime depends on a
convention when its hand-built reference contract's answer changes once all four conventions of §4 are removed
(1-3 as p23_conventions.py; 4: a date-only claim gives no bound). Reads labels, writes none."""
import csv
import sys
from collections import Counter
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for d in ("experiments/v2", "scripts"):
    sys.path.insert(0, str(ROOT / d))
import b6b_transfer_oracle as G  # noqa: E402
import build_heldout as BH  # noqa: E402
import p23_conventions as C  # noqa: E402
import v2_splits  # noqa: E402
from routepit.adapters.pilot import contract_for  # noqa: E402
from routepit.v2.convert import from_v1  # noqa: E402
from routepit.v2.provenance import stamp, write_result  # noqa: E402
from routepit.v2.resolver_v2 import resolve  # noqa: E402

sys.path.insert(0, str(ROOT / "scripts"))
from score_agreement import kappa  # noqa: E402


def no_c4(d):
    for tc in [r["possession"] for r in d["routes"]] + [d.get("publication")]:
        if tc and tc["modality"] == "date_only":
            tc.update(modality="none", at=None, lower=None, upper=None)


def heldout_contract(i):
    r, fam = i["record"], i["family"]
    if fam == "TREASURY_TIC":
        return BH.tic(datetime.fromisoformat(r["scheduled_release_et"]), r["record_id"])[1]
    if fam == "CENSUS":
        return BH.census(datetime.fromisoformat(r["scheduled_release_et"]), r["record_id"])[1]
    if fam == "EUROSTAT":
        return BH.eurostat(date.fromisoformat(r["publication_date"]), r["record_id"])[1]
    return BH.av(datetime.fromisoformat(r["event_time_utc"]), r["record_id"])[1]


def main():
    D = ROOT / "benchmarks/second_annotator"
    sheet = {r["id"]: r for r in csv.DictReader(open(D / "sheet.csv", encoding="utf-8"))}
    key = [r for r in csv.DictReader(open(D / "key.csv", encoding="utf-8")) if r["split"] in ("pilot", "heldout", "transfer")]
    build = {"pilot": lambda i: from_v1(contract_for(i)), "heldout": lambda i: from_v1(heldout_contract(i)),
             "transfer": lambda i: from_v1(G.gold_contract(i))}
    splits = {n: v2_splits.get(n) for n in build}
    items = {n: {i["id"]: i for i in s.items} for n, s in splits.items()}
    rows, mismatch = [], []
    for k in key:
        s, i = splits[k["split"]], items[k["split"]][k["id"]]
        con = build[k["split"]](i)
        bare = C.apply(con, [C.no_c1, C.no_c2, C.no_c3, no_c4])
        q = i["query"]
        for reg in ("strict", "practical"):
            gold, second = k[f"gold_{reg}"], sheet[k["id"]][f"label_{reg}"].strip().upper()
            if not gold or not second:
                continue
            ans = lambda c: resolve(c, q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]), s.assumption(i, reg)).final
            a, b = ans(con), ans(bare)
            if a != gold:
                mismatch.append({"id": k["id"], "regime": reg, "reference": a, "gold_pre_adjudication": gold})
            rows.append({"id": k["id"], "split": k["split"], "regime": reg, "depends": a != b, "gold": gold, "second": second})

    def cell(x):
        if not x:
            return {"n": 0}
        po, kp = kappa([(r["second"], r["gold"]) for r in x])
        return {"n": len(x), "agree": sum(r["second"] == r["gold"] for r in x), "agreement": round(po, 3), "kappa": round(kp, 3),
                "gold_labels": dict(Counter(r["gold"] for r in x))}

    res = {reg: {name: cell([r for r in rows if r["regime"] == reg and keep(r)]) for name, keep in
                 (("all", lambda r: True), ("convention_dependent", lambda r: r["depends"]), ("convention_independent", lambda r: not r["depends"]))}
           for reg in ("strict", "practical")}
    out = {"note": "zero calls; DEVELOPMENT; real-document part of the 119-item blind sample, pre-adjudication", "results": res,
           "reference_mismatches": mismatch, "rows": rows}
    write_result(ROOT / "experiments/v2/results_r21_kappa_split.json", out,
                 stamp("R21-kappa", "transfer", ["benchmarks/second_annotator/key.csv", "benchmarks/second_annotator/sheet.csv"] +
                       [f"benchmarks/{n}/cases.jsonl" for n in build], model="none", prompt_id="none", calls=0))
    print(res, "\nmismatches", len(mismatch), mismatch[:8])


if __name__ == "__main__":
    main()
