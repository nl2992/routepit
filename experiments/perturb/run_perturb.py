"""Documentation-perturbation evaluation (tracker 16, D-017). Frozen systems; one regime ('doc').
  --systems base      null contract, frozen rule lexicon v0
  --systems compiler  LLM compiler v0, 2 repeats (L6, cap 40)
  --systems qa        direct LLM QA with the document (L7, cap 125)
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from routepit.compilation import rule_compiler as R
from routepit.compilation.llm_compiler import _quote_check, spec_to_tv, spec_to_tv_v1
from routepit.contract import TemporalContract
from routepit.llm import prompts
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json
from routepit.llm.ollama_chat import make_client, tag
from routepit.resolution.resolver import resolve
from routepit.legacy_evidence import evidence  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "benchmarks/perturb"
OUT = ROOT / "experiments/perturb"
SFX = ""
ET = ZoneInfo("America/New_York")
VALID = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}
EVENT_KEYS = ("acceptance_time", "execution_time", "registration_time")  # the record cannot exist before these
META = {}


def doc(doc_id):
    return (B / "docs" / f"{doc_id}.txt").read_text(encoding="utf-8").strip()


def anchor_of(i):
    r = i["record"]
    for k in ("acceptance_time", "official_release_time", "execution_time", "registration_time", "official_publication_time"):
        if k in r:
            return datetime.fromisoformat(r[k])
    d = date.fromisoformat(r.get("release_date") or r["publication_date"])
    return datetime(d.year, d.month, d.day, tzinfo=ET)


def contract(i, tv, pols, by):
    m = META[i["template"]]
    clocks = {"source_publication": {"state": "exact", "value": anchor_of(i).isoformat(), "precision": "second"}} if any(k in i["record"] for k in EVENT_KEYS) else {}
    return TemporalContract.model_validate({
        "record": {"source": m["provider"], "dataset": i["template"], "record_id": i["record"]["record_id"], "version": "first_release"},
        "clocks": clocks, "access": [{"route": {"provider": m["provider"], "channel": m["channel"], "endpoint": m["route"]},
                                      "recipient_class": m["recipient"], "view_mode": "current", "route_availability": tv}],
        "policy": pols, "provenance": {"compiled_by": by, "label_status": "model_output", "documents": []}})


def predict(items, fn):
    out = {}
    for i in items:
        q = i["query"]
        out[i["id"]] = resolve(fn(i), q["route"], q["recipient"], q["purpose"], datetime.fromisoformat(q["cutoff"]))
    return out


def null_tv(i):
    return {"state": "unknown", "unknown_reason": "null contract"}


def rule_contract(i):
    a, tv, pol = anchor_of(i), None, []
    for s in R.sentences(doc(i["doc_id"]), [""]):
        if (m := R.P_AHEAD.search(s)):
            tv = {"state": "typical", "lower": (a - timedelta(minutes=int(m.group(1)))).isoformat(), "typical_latency": m.group(0), "evidence": R._ev(i["doc_id"], s)}
        elif R.P_NOT_BEFORE.search(s) and tv is None:
            tv = {"state": "typical", "lower": a.isoformat(), "typical_latency": "not before release", "evidence": R._ev(i["doc_id"], s)}
        elif (R.P_RANGE_MIN.search(s) or R.P_DELAY.search(s) or R.P_NIGHTLY.search(s)) and tv is None:
            tv = {"state": "typical", "typical_latency": s[:120], "evidence": R._ev(i["doc_id"], s)}
        elif R.P_NOTS.search(s) and tv is None:
            tv = {"state": "unknown", "unknown_reason": s[:200], "evidence": R._ev(i["doc_id"], s)}
        if R.P_NO_EXT.search(s) and not pol:
            pol.append({"policy_id": "no_external", "effective_from": "2000-01-01T00:00:00+00:00", "effective_to": a.isoformat(),
                        "applies_to": {"recipient_classes": ["authorised_prerelease"]}, "rule": "no_external_use_before_release", "evidence": R._ev(i["doc_id"], s)})
    return contract(i, tv or null_tv(i), pol, "rule_compiler_v0")


def compiler_prompt(doc_id, template, repeat, version="v0"):
    m = META[template]
    kw = dict(family=m["provider"], route_desc=m["route_desc"], recipient=m["recipient"], anchor_desc=m["anchor_desc"], docs=f"=== {doc_id} ===\n{doc(doc_id)}")
    p = prompts.COMPILER.format(**kw) if version == "v0" else prompts.COMPILER_V1.format(tz="America/New_York", **kw)
    return p + f"\n(run {repeat})\n" if repeat else p


def llm_contract(i, spec, version="v0"):
    a = anchor_of(i)
    tv = spec_to_tv(spec, a, i["doc_id"]) if version == "v0" else spec_to_tv_v1(spec, a, i["doc_id"], ET)
    pols = []
    for k, p in enumerate(spec.get("policies") or []):
        if p.get("rule") not in ("embargo_until_public_release", "no_external_use_before_release", "licence_restricted"):
            continue
        pols.append({"policy_id": f"llm_{k}", "effective_from": "2000-01-01T00:00:00+00:00",
                     "effective_to": a.isoformat() if p.get("effective_until") == "anchor" else None,
                     "applies_to": {"recipient_classes": [x for x in p.get("recipient_classes") or [] if isinstance(x, str)],
                                    "purposes": [x for x in p.get("purposes") or [] if isinstance(x, str)]},
                     "rule": p["rule"], "evidence": evidence(i["doc_id"], p.get("evidence_quote"))})
    return contract(i, tv, pols, f"llm_compiler_{version}")


def score(items, pairs, pred):
    gold = {i["id"]: i["labels"]["doc"] for i in items}
    n = len(items)
    res = {"accuracy": sum(pred[k] == g for k, g in gold.items()) / n,
           "false_safe_rate": sum(pred[k] == "AVAILABLE" and g != "AVAILABLE" for k, g in gold.items()) / n,
           "n_invalid": sum(v == "INVALID" for v in pred.values())}
    flip = [p for p in pairs if p["kind"] == "perturb" and p["gold_differs"]]
    para = [p for p in pairs if p["kind"] == "paraphrase"]
    res["flip_pair_accuracy"] = sum(pred[p["a"]] == gold[p["a"]] and pred[p["b"]] == gold[p["b"]] for p in flip) / len(flip)
    res["flip_sensitivity"] = sum(pred[p["a"]] != pred[p["b"]] for p in flip) / len(flip)
    res["paraphrase_invariance"] = sum(pred[p["a"]] == pred[p["b"]] for p in para) / len(para)
    res["paraphrase_pair_accuracy"] = sum(pred[p["a"]] == gold[p["a"]] and pred[p["b"]] == gold[p["b"]] for p in para) / len(para)
    by = {}
    for i in items:
        by.setdefault(i["template"], []).append(pred[i["id"]] == gold[i["id"]])
    res["by_template"] = {k: sum(v) / len(v) for k, v in by.items()}
    res["n_flip_pairs"], res["n_paraphrase_pairs"] = len(flip), len(para)
    return res


def show(name, r):
    print(name, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k != "by_template"},
          {k: round(v, 2) for k, v in r["by_template"].items()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", choices=["base", "compiler", "qa", "qa_decomposed_v2"], required=True)
    ap.add_argument("--max-calls", type=int, default=0)
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--version", choices=["v0", "v1"], default="v0")
    ap.add_argument("--set", choices=["perturb", "perturb2"], default="perturb")
    ap.add_argument("--exclude-template", default=None, help="drop one template (T6: p4_weekly)")
    ap.add_argument("--model", default=None, help="e.g. ollama:qwen3:8b; default is the frozen Codex model")
    a = ap.parse_args()
    global B, META, SFX
    B = ROOT / "benchmarks" / a.set
    META = json.loads((B / "templates.json").read_text(encoding="utf-8"))
    SFX = ("" if a.set == "perturb" else "_p2") + ("" if a.version == "v0" else "_v1") + tag(a.model)
    items = [json.loads(l) for l in (B / "cases.jsonl").read_text(encoding="utf-8").splitlines()]
    pairs = [json.loads(l) for l in (B / "pairs.jsonl").read_text(encoding="utf-8").splitlines()]
    if a.exclude_template:
        items = [i for i in items if i["template"] != a.exclude_template]
        keep = {i["id"] for i in items}
        pairs = [p for p in pairs if p["a"] in keep and p["b"] in keep]
    if a.systems == "base":
        res = {}
        for name, fn in (("null_contract", lambda i: contract(i, null_tv(i), [], "null")), ("rule_compiler", rule_contract)):
            p = predict(items, fn)
            res[name] = score(items, pairs, p)
            (OUT / f"preds_perturb{SFX}_{name}.json").write_text(json.dumps(p, indent=0), encoding="utf-8")
            show(name, res[name])
        (OUT / f"results_perturb{SFX}_base.json").write_text(json.dumps({"status": "DRAFT labels", **res}, indent=2), encoding="utf-8")
        return
    cx = make_client(a.max_calls, a.model)
    if a.systems == "compiler":
        docs = sorted({(i["doc_id"], i["template"]) for i in items})
        runs = []
        for rep in range(a.repeats):
            specs = {}
            for d, t in docs:
                raw = ""
                try:
                    raw = cx.ask(compiler_prompt(d, t, rep, a.version))
                    spec = parse_json(raw)
                except (BudgetExceeded, UsageLimit):
                    raise
                except Exception as e:
                    spec = {"parse_error": f"{type(e).__name__}: {e}"[:300], "raw": raw[:500]}
                spec["quotes_verbatim"] = _quote_check(spec, doc(d))
                specs[d] = spec
            p = predict(items, lambda i: llm_contract(i, specs[i["doc_id"]], a.version))
            r = score(items, pairs, p)
            qs = [x for s in specs.values() for x in s.get("quotes_verbatim", [])]
            r["evidence_quotes_verbatim"] = sum(qs) / len(qs) if qs else None
            r["parse_errors"] = sum("parse_error" in s for s in specs.values())
            runs.append({"repeat": rep, **r})
            (OUT / f"specs_perturb{SFX}_llm_compiler_r{rep}.json").write_text(json.dumps(specs, indent=1, ensure_ascii=False), encoding="utf-8")
            (OUT / f"preds_perturb{SFX}_llm_compiler_r{rep}.json").write_text(json.dumps(p, indent=0), encoding="utf-8")
            show(f"llm_compiler r{rep}", r)
        (OUT / f"results_perturb{SFX}_llm_compiler.json").write_text(json.dumps({"status": "DRAFT labels", "stage": "compiler", "budget": cx.summary(), "runs": runs}, indent=2), encoding="utf-8")
    else:
        ablock = prompts.ASSUMPTION_BLOCK.format(assumptions="  (none for this question set)")

        def one(i):
            p = (prompts.QA_DECOMPOSED_V2 if a.systems == "qa_decomposed_v2" else prompts.QA_DOCS).format(question=i["question"], record=json.dumps(i["record"]), query=json.dumps(i["query"]),
                                       assumption_block=ablock, docs=f"=== {i['doc_id']} ===\n{doc(i['doc_id'])}")
            try:
                return i["id"], parse_json(cx.ask(p))
            except (BudgetExceeded, UsageLimit):
                raise
            except Exception as e:
                return i["id"], {"error": f"{type(e).__name__}: {e}"[:300]}

        with ThreadPoolExecutor(a.workers) as ex:
            raw = dict(ex.map(one, items))
        p = {k: (v.get("strict") if v.get("strict") in VALID else "INVALID") for k, v in raw.items()}
        r = score(items, pairs, p)
        QN = "llm_qa_docs" if a.systems == "qa" else "llm_qa_decomposed_v2" + (f"_no_{a.exclude_template}" if a.exclude_template else "")
        (OUT / f"raw_perturb{SFX}_{QN}.json").write_text(json.dumps(raw, indent=0, ensure_ascii=False), encoding="utf-8")
        (OUT / f"preds_perturb{SFX}_{QN}.json").write_text(json.dumps(p, indent=0), encoding="utf-8")
        (OUT / f"results_perturb{SFX}_{QN}.json").write_text(json.dumps({"status": "DRAFT labels", "stage": "qa", "budget": cx.summary(), **r}, indent=2), encoding="utf-8")
        show(QN, r)
    print(json.dumps(cx.summary()))


if __name__ == "__main__":
    main()
