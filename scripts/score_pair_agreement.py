"""Agreement between the pair-adjudication sheet and the current pair labels (key.csv).
Joins on (pair, item_id); items recur across pairs. Reads only; writes nothing."""
import csv, collections, pathlib
D = pathlib.Path(__file__).resolve().parents[1] / "benchmarks" / "pair_adjudication"

def kappa(a, b):
    n = len(a); po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = collections.Counter(a), collections.Counter(b)
    pe = sum(ca[k] * cb[k] for k in set(a) | set(b)) / n / n
    return n, round(po, 3), (round((po - pe) / (1 - pe), 3) if pe < 1 else 1.0)

S = {(r["pair"], r["item_id"]): r for r in csv.DictReader(open(D / "sheet.csv", encoding="utf-8"))}
K = {(r["pair"], r["item_id"]): r for r in csv.DictReader(open(D / "key.csv", encoding="utf-8"))}
ids = [i for i in K if i in S and S[i]["annotator_strict"]]
F = [("strict", "annotator_strict"), ("practical", "annotator_practical"), ("f_access", "access"), ("f_permission", "permission")]
for kind in ("all", "route", "purpose"):
    sub = [i for i in ids if kind == "all" or S[i]["pair_kind"] == kind]
    for a, b in F:
        n, po, k = kappa([K[i][a] for i in sub], [S[i][b] for i in sub])
        print(f"{kind:8s}{a:13s}n={n} agreement={po} kappa={k}")
for a, b in F:
    d = collections.Counter((S[i]["pair_kind"], K[i][a], S[i][b]) for i in ids if K[i][a] != S[i][b])
    print("disagree", a, dict(d))
