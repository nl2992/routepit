"""Agreement between the second annotator (benchmarks/second_annotator/sheet.csv) and gold (key.csv): raw and Cohen's kappa."""
import csv
from collections import Counter
from pathlib import Path

D = Path(__file__).resolve().parents[1] / "benchmarks/second_annotator"


def kappa(pairs):
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n ** 2
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def main():
    sheet = {r["id"]: r for r in csv.DictReader(open(D / "sheet.csv", encoding="utf-8"))}
    key = {r["id"]: r for r in csv.DictReader(open(D / "key.csv", encoding="utf-8"))}
    for reg in ("strict", "practical", "doc"):
        pairs = [(sheet[k][f"label_{reg}"].strip().upper(), key[k][f"gold_{reg}"]) for k in key if key[k][f"gold_{reg}"] and sheet[k][f"label_{reg}"].strip()]
        if pairs:
            po, kp = kappa(pairs)
            print(f"{reg}: n={len(pairs)} agreement={po:.3f} kappa={kp:.3f}")
        else:
            print(f"{reg}: no second-annotator labels yet")


if __name__ == "__main__":
    main()
