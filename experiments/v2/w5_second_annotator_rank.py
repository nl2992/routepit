"""ARIS Opus R1 W5 (D-118): score transfer systems against the blind second annotator's own labels (zero calls).
Items: the 19 transfer items of benchmarks/second_annotator and the 52 pair items of benchmarks/pair_adjudication
(union). The second annotator's labels are human labels used only for this sensitivity check; gold is unchanged."""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/v2")); sys.path.insert(0, str(ROOT / "src"))
import b7_eval as E  # noqa: E402
import v2_splits  # noqa: E402

V, T = ROOT / "experiments/v2", ROOT / "experiments/transfer"
REGS = ("strict", "practical")


def ann_labels():
    lab = {r: {} for r in REGS}
    for x in csv.DictReader(open(ROOT / "benchmarks/second_annotator/sheet.csv", encoding="utf-8")):
        if x["split"] == "transfer":
            for r in REGS:
                if x[f"label_{r}"]:
                    lab[r][x["id"]] = x[f"label_{r}"].strip().upper()
    for x in csv.DictReader(open(ROOT / "benchmarks/pair_adjudication/sheet.csv", encoding="utf-8")):
        for r in REGS:
            v = x[f"annotator_{r}"].strip().upper()
            if v:
                lab[r].setdefault(x["item_id"], v)
    return lab


def main():
    s = v2_splits.get("transfer")
    gold = {i["id"]: i["labels"] for i in s.items}
    systems = {"scalar gate": json.loads((T / "preds_transfer_scalar.json").read_text()),
               "route-agnostic": json.loads((T / "preds_transfer_route_agnostic.json").read_text()),
               "null contract": json.loads((T / "preds_transfer_null_contract.json").read_text()),
               "direct deepseek-flash": json.loads((T / "preds_transfer_llm_qa_docs_deepseek-flash.json").read_text()),
               "direct docs-first deepseek-flash": json.loads((V / "results_p13b_docs_first_qa.json").read_text(encoding="utf-8"))["preds"]}
    for tg, nm in (("_deepseek-flash", "deepseek-flash"), ("", "gpt-6-luna"), ("_gemma3-12b", "gemma3:12b")):
        for r in (0, 1):
            C, _, _ = E.contracts(s, json.loads((V / f"specs_v21_transfer{tg}_r{r}.json").read_text(encoding="utf-8")))
            P = E.answers(s, C)
            for arm in ("none", "repair"):
                systems[f"v2 {nm} {arm} r{r}"] = {reg: P[f"{reg}:{arm}"] for reg in REGS}
    ann = ann_labels()
    res = {"note": "D-118; zero calls; DEVELOPMENT; second-annotator labels as a sensitivity check only", "n": {r: len(ann[r]) for r in REGS},
           "gold_agreement": {r: round(sum(gold[k][r] == v for k, v in ann[r].items()) / len(ann[r]), 3) for r in REGS}, "systems": {}}
    for name, p in systems.items():
        res["systems"][name] = {r: {"vs_annotator2": round(sum(p[r][k] == v for k, v in ann[r].items()) / len(ann[r]), 3),
                                    "vs_gold_same_items": round(sum(p[r][k] == gold[k][r] for k in ann[r]) / len(ann[r]), 3),
                                    "false_safe_vs_annotator2": sum(p[r][k] == "AVAILABLE" and v != "AVAILABLE" for k, v in ann[r].items())} for r in REGS}
    (V / "results_w5_second_annotator_rank.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
    print(res["n"], res["gold_agreement"])
    for k, v in res["systems"].items():
        print(f"{k:34s}", "  ".join(f"{r}: a2 {v[r]['vs_annotator2']:.2f} gold {v[r]['vs_gold_same_items']:.2f} fs {v[r]['false_safe_vs_annotator2']}" for r in REGS))


if __name__ == "__main__":
    main()
