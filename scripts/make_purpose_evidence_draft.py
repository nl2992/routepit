"""ROADMAP_V4 P0.2a: DRAFT evidence kind for the permission label of every transfer purpose-pair question (not gold;
P0.2b human adjudication decides). Rule, fixed before looking at any model output:
  explicit           the author-cited policy passage names the queried purpose (purpose lexicon below)
  purpose_silent     permission NO, and the cited passage restricts without naming any purpose
  inferred_permit    permission YES, and the cited passage restricts without naming any purpose (the YES rests on
                     reading the restriction as not covering this purpose)
  no_policy          no policy passage cited (permission by the permissive default)
A pair enters the AMBIGUITY SUBSET when neither member's permission label is explicit: it is reported separately and is
not relabelled (review B2: do not tune labels to the model). Adds column evidence_kind_draft to key.csv (the blind
sheet.csv is untouched) and writes purpose_ambiguity_subset.json."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "benchmarks/pair_adjudication"
LEX = {"publication": r"\bpublish|\bpublication|\bdisclos|\bbroadcast|\bmedia\b|\bjournalis",
       "trading_decision": r"\btrad(e|ing)\b|\bmarket|\binvest",
       "research_backtest": r"\bresearch|\bbacktest|\banaly[sz]",
       "internal_review": r"\binternal|\bbriefing|\bpolicy (advice|preparation)"}
ANY = "|".join(LEX.values())


def kind(purpose, permission, passage):
    if not passage.strip():
        return "no_policy"
    if re.search(LEX[purpose], passage, re.I):
        return "explicit"
    if re.search(ANY, passage, re.I):
        return "names_other_purpose"
    return "purpose_silent" if permission == "NO" else "inferred_permit"


def main():
    items = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()}
    rows = list(csv.DictReader((D / "key.csv").open(encoding="utf-8")))
    purpose_pairs = {r["pair"] for r in rows if (items[r["item_id"]]["variant_dim"] or "").startswith("purpose")}
    for r in rows:
        r["evidence_kind_draft"] = (kind(items[r["item_id"]]["query"]["purpose"], r["f_permission"], r["author_cited_policy"])
                                    if r["pair"] in purpose_pairs else "")
    cols = list(rows[0].keys())
    with (D / "key.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, cols); w.writeheader(); w.writerows(rows)
    amb = sorted({r["pair"] for r in rows if r["pair"] in purpose_pairs}
                 - {r["pair"] for r in rows if r["evidence_kind_draft"] == "explicit"}, key=int)
    counts = {}
    for r in rows:
        if r["evidence_kind_draft"]:
            counts[r["evidence_kind_draft"]] = counts.get(r["evidence_kind_draft"], 0) + 1
    (D / "purpose_ambiguity_subset.json").write_text(json.dumps({
        "status": "DRAFT (rule in scripts/make_purpose_evidence_draft.py); P0.2b human adjudication decides",
        "purpose_pairs": len(purpose_pairs), "ambiguity_subset_pairs": amb, "draft_kind_counts": counts}, indent=1), encoding="utf-8")
    print(len(purpose_pairs), "purpose pairs;", len(amb), "in ambiguity subset;", counts)


if __name__ == "__main__":
    main()
