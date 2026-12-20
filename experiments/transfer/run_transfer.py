"""Real-documentation transfer evaluation (D-026, D-027). Frozen systems only: rule lexicon v0, LLM compiler v0 and v1
prompts and converters are imported unchanged. New here is plumbing: which documents belong to which transfer route, the
route descriptions and anchors given to the compilers (written before any call), and per-record instantiation.

  --systems base     scalar, route-agnostic, null contract, always-UNAVAILABLE, rules (no model calls)
  --systems compiler LLM compiler v0 or v1, 2 repeats
  --systems qa       direct LLM QA with docs
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
from build_transfer import assumption_for  # noqa: E402

from routepit.compilation import rule_compiler as R  # noqa: E402  (frozen lexicon v0)
from routepit.compilation.llm_compiler import _quote_check, spec_to_tv, spec_to_tv_v1  # noqa: E402
from routepit.contract import TemporalContract  # noqa: E402
from routepit.evaluation.metrics import cluster_bootstrap, mcnemar_exact, point_metrics  # noqa: E402
from routepit.llm import prompts  # noqa: E402
from routepit.llm.codex_chat import BudgetExceeded, UsageLimit, parse_json  # noqa: E402
from routepit.llm.ollama_chat import make_client, tag  # noqa: E402
from routepit.resolution.resolver import resolve  # noqa: E402
from routepit.legacy_evidence import evidence  # noqa: E402
from routepit.legacy_evidence import register_store as _reg_ev  # noqa: E402
from routepit.v2.evidence import DocStore as _EvStore  # noqa: E402
_reg_ev(_EvStore(Path(__file__).resolve().parents[2] / "data/transfer_documents/manifest.jsonl", Path(__file__).resolve().parents[2]))

OUT = ROOT / "experiments/transfer"
ET, UK = ZoneInfo("America/New_York"), ZoneInfo("Europe/London")
TZ = {"FEDREG": ET, "USDA": ET, "UK_DBT": UK, "UK_ONS": UK}
VALID = {"AVAILABLE", "UNAVAILABLE", "UNRESOLVED"}
FR, USDA_D, DBT_D, ONS_D = (["fr_public_inspection_about", "fr_public_inspection_index"], ["usda_report_faq", "usda_wasde_page"],
                            ["dbt_release_practice"], ["ons_release_practice"])

# route -> (family, docs, channel, recipient, description for the LLM compiler)
ROUTES = {
    "fr_official_edition": ("FEDREG", FR, "website", "public", "the published daily Federal Register (official edition) for a regular-filing document"),
    "fr_public_inspection_desk": ("FEDREG", FR, "website", "public", "the Office of the Federal Register's Electronic Public Inspection Desk, for a regular-filing document"),
    "usda_wasde_website": ("USDA", USDA_D, "website", "public", "the public release of the WASDE report on the USDA website"),
    "usda_wasde_lockup": ("USDA", USDA_D, "other", "authorised_prerelease", "access to the WASDE report by an analyst inside the USDA lockup"),
    "dbt_website": ("UK_DBT", DBT_D, "website", "public", "the public release of a Department for Business and Trade official statistics publication"),
    "dbt_prerelease": ("UK_DBT", DBT_D, "other", "authorised_prerelease", "pre-release access to a DBT official statistics publication by a listed government recipient"),
    "ons_website": ("UK_ONS", ONS_D, "website", "public", "the public release of an ONS statistical publication on the ONS website (the record says whether it is market-sensitive)"),
    "ons_prerelease": ("UK_ONS", ONS_D, "other", "authorised_prerelease", "pre-release access to an ONS statistical publication by a government official, where no exceptional pre-release grant has been published"),
}
ANCHOR = {"FEDREG": "00:00 America/New_York on the Federal Register publication date",
          "USDA": "the scheduled WASDE release time on the official schedule",
          "UK_DBT": "the scheduled release time on the release calendar",
          "UK_ONS": "00:00 Europe/London on the publication date"}


def doc_text(doc_id: str) -> str:
    rows = [json.loads(l) for l in (ROOT / "data/transfer_documents/manifest.jsonl").read_text(encoding="utf-8").splitlines()]
    row = next(r for r in reversed(rows) if r["doc_id"] == doc_id and r.get("path"))
    t = (ROOT / row["path"]).read_text(encoding="utf-8", errors="ignore")
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def anchor_of(item) -> datetime:
    r, fam = item["record"], item["family"]
    if fam == "USDA":
        return datetime.fromisoformat(r["scheduled_release_et"])
    if fam == "UK_DBT":
        return datetime.fromisoformat(r["scheduled_release_uk"])
    d = date.fromisoformat(r["publication_date"])
    return datetime(d.year, d.month, d.day, tzinfo=TZ[fam])


def clocks_of(item):
    a = anchor_of(item)
    if item["family"] in ("FEDREG", "UK_ONS"):  # the publication date is record metadata
        return {"source_publication": {"state": "interval", "lower": a.isoformat(), "upper": (a + timedelta(days=1)).isoformat(), "precision": "day"},
                "scheduled_release": {"state": "scheduled", "value": a.isoformat()}}
    return {"scheduled_release": {"state": "scheduled", "value": a.isoformat()}}


def build_contract(item, tv, policies, by):
    route = item["query"]["route"]
    fam, docs, channel, recip, _ = ROUTES[route]
    return TemporalContract.model_validate({
        "record": {"source": fam, "dataset": "x", "record_id": item["record"]["record_id"], "version": "first_release"},
        "clocks": clocks_of(item),
        "access": [{"route": {"provider": fam, "channel": channel, "endpoint": route}, "recipient_class": recip,
                    "view_mode": "current", "route_availability": tv}],
        "policy": policies, "provenance": {"compiled_by": by, "label_status": "model_output", "documents": []}})


def null_tv(item):
    return {"state": "unknown", "unknown_reason": "null contract"}


# ---------------------------------------------------------------- frozen rule lexicon, generic plumbing ----------------
def rule_tv(item):
    route = item["query"]["route"]
    _, docs, *_ = ROUTES[route]
    a = anchor_of(item)
    tv, pol = None, []
    for d in docs:
        for s in R.sentences(doc_text(d), [""]):  # no route keywords exist for unseen providers
            if (m := R.P_AHEAD.search(s)):
                tv = {"state": "typical", "lower": (a - timedelta(minutes=int(m.group(1)))).isoformat(), "typical_latency": m.group(0), "evidence": R._ev(d, s)}
            elif R.P_NOT_BEFORE.search(s) and tv is None:
                tv = {"state": "typical", "lower": a.isoformat(), "typical_latency": "not before release", "evidence": R._ev(d, s)}
            elif (R.P_RANGE_MIN.search(s) or R.P_DELAY.search(s) or R.P_NIGHTLY.search(s)) and tv is None:
                tv = {"state": "typical", "typical_latency": s[:120], "evidence": R._ev(d, s)}
            elif R.P_NOTS.search(s) and tv is None:
                tv = {"state": "unknown", "unknown_reason": s[:200], "evidence": R._ev(d, s)}
            if R.P_NO_EXT.search(s) and not pol:
                pol.append({"policy_id": "no_external", "effective_from": "2000-01-01T00:00:00+00:00", "effective_to": a.isoformat(),
                            "applies_to": {"recipient_classes": ["authorised_prerelease"]}, "rule": "no_external_use_before_release", "evidence": R._ev(d, s)})
    return tv or {"state": "unknown", "unknown_reason": "no temporal statement matched"}, pol


# ---------------------------------------------------------------- LLM compiler v0 (frozen prompt) ----------------------
def compiler_prompt(route, repeat, version="v0"):
    fam, docs, _ch, recip, desc = ROUTES[route]
    block = "\n\n".join(f"=== {d} ===\n{doc_text(d)}" for d in docs)
    kw = dict(family=fam, route_desc=desc, recipient=recip, anchor_desc=ANCHOR[fam], docs=block)
    p = prompts.COMPILER.format(**kw) if version == "v0" else prompts.COMPILER_V1.format(tz=str(TZ[fam]), **kw)
    return (p + f"\n(run {repeat})\n" if repeat else p), " ".join(doc_text(d) for d in docs)


def compile_specs(cx, repeat, version="v0"):
    specs = {}
    for route in ROUTES:
        p, full = compiler_prompt(route, repeat, version)
        raw = ""
        try:
            raw = cx.ask(p)
            spec = parse_json(raw)
        except (BudgetExceeded, UsageLimit):
            raise
        except Exception as e:
            spec = {"parse_error": f"{type(e).__name__}: {e}"[:300], "raw": raw[:500]}
        spec["quotes_verbatim"] = _quote_check(spec, full)
        specs[route] = spec
    return specs


def llm_contract(item, spec, version="v0"):
    a = anchor_of(item)
    route = item["query"]["route"]
    doc = ROUTES[route][1][0]
    tv = spec_to_tv(spec, a, doc) if version == "v0" else spec_to_tv_v1(spec, a, doc, TZ[ROUTES[route][0]])
    pol = []
    for k, p in enumerate(spec.get("policies") or []):
        if p.get("rule") not in ("embargo_until_public_release", "no_external_use_before_release", "licence_restricted"):
            continue
        pol.append({"policy_id": f"llm_{k}", "effective_from": "2000-01-01T00:00:00+00:00",
                    "effective_to": a.isoformat() if p.get("effective_until") == "anchor" else None,
                    "applies_to": {"recipient_classes": [x for x in p.get("recipient_classes") or [] if isinstance(x, str)],
                                   "purposes": [x for x in p.get("purposes") or [] if isinstance(x, str)]},
                    "rule": p["rule"], "evidence": evidence(doc, p.get("evidence_quote"))})
    return build_contract(item, tv, pol, f"llm_compiler_{version}")


# ---------------------------------------------------------------- scoring -------------------------------------------
def resolve_all(items, contract_fn):
    preds = {"strict": {}, "practical": {}}
    for i in items:
        q, c = i["query"], contract_fn(i)
        t = datetime.fromisoformat(q["cutoff"])
        preds["strict"][i["id"]] = resolve(c, q["route"], q["recipient"], q["purpose"], t)
        preds["practical"][i["id"]] = resolve(c, q["route"], q["recipient"], q["purpose"], t, assumption_for(i))
    return preds


def scalar(i):
    return "AVAILABLE" if datetime.fromisoformat(i["query"]["cutoff"]) >= datetime.fromisoformat(i["scalar_ts"]) else "UNAVAILABLE"


def route_agnostic(i):
    t, s = datetime.fromisoformat(i["query"]["cutoff"]), datetime.fromisoformat(i["scalar_ts"])
    if i["scalar_precision"] == "second":
        return "AVAILABLE" if t >= s else "UNAVAILABLE"
    return "UNAVAILABLE" if t <= s else "AVAILABLE" if t >= s + timedelta(days=1) else "UNRESOLVED"


def metrics(items, preds, ra):
    out = {}
    for reg, p in preds.items():
        m = point_metrics(items, p, reg)
        m["ci95"] = cluster_bootstrap(items, p, reg)
        if ra is not None:
            m["mcnemar_vs_route_agnostic"] = dict(zip(("b", "c", "p"), mcnemar_exact(items, p, ra[reg], reg)))
        out[reg] = m
    return out


def show(name, res):
    print(name, {reg: {k: round(v, 3) for k, v in m.items() if isinstance(v, float)} for reg, m in res.items()})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--systems", choices=["base", "compiler", "qa", "qa_decomposed", "qa_decomposed_v2", "qa_decomposed_v3"], required=True)
    ap.add_argument("--max-calls", type=int, default=0)
    ap.add_argument("--repeats", type=int, default=2)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--version", choices=["v0", "v1"], default="v0")
    ap.add_argument("--model", default=None, help="e.g. ollama:qwen3:8b; default is the frozen Codex model")
    a = ap.parse_args()
    MT = tag(a.model)
    items = [json.loads(l) for l in (ROOT / "benchmarks/transfer/cases.jsonl").read_text(encoding="utf-8").splitlines()]
    ra_path = OUT / "preds_transfer_route_agnostic.json"
    if a.systems == "base":
        systems = {"scalar": {r: {i["id"]: scalar(i) for i in items} for r in ("strict", "practical")},
                   "route_agnostic": {r: {i["id"]: route_agnostic(i) for i in items} for r in ("strict", "practical")},
                   "null_contract": resolve_all(items, lambda i: build_contract(i, null_tv(i), [], "null")),
                   "always_unavailable": {r: {i["id"]: "UNAVAILABLE" for i in items} for r in ("strict", "practical")},
                   "rule_compiler": resolve_all(items, lambda i: build_contract(i, *rule_tv(i), "rule_compiler_v0"))}
        res = {"status": "VERIFIED labels (transfer, D-028)", "systems": {}}
        for n, p in systems.items():
            (OUT / f"preds_transfer_{n}.json").write_text(json.dumps(p, indent=0), encoding="utf-8")
            res["systems"][n] = metrics(items, p, systems["route_agnostic"])
            show(n, res["systems"][n])
        (OUT / "results_transfer_base.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
        return
    ra = json.loads(ra_path.read_text())
    cx = make_client(a.max_calls, a.model)
    if a.systems == "compiler":
        sfx = ("" if a.version == "v0" else "_v1") + MT
        runs = []
        for rep in range(a.repeats):
            specs = compile_specs(cx, rep, a.version)
            preds = resolve_all(items, lambda i: llm_contract(i, specs[i["query"]["route"]], a.version))
            m = metrics(items, preds, ra)
            qs = [x for s in specs.values() for x in s.get("quotes_verbatim", [])]
            runs.append({"repeat": rep, "resolution": m, "evidence_quotes_verbatim": sum(qs) / len(qs) if qs else None,
                         "parse_errors": sum("parse_error" in s for s in specs.values())})
            (OUT / f"specs_transfer_llm_compiler{sfx}_r{rep}.json").write_text(json.dumps(specs, indent=1, ensure_ascii=False), encoding="utf-8")
            (OUT / f"preds_transfer_llm_compiler{sfx}_r{rep}.json").write_text(json.dumps(preds, indent=0), encoding="utf-8")
            show(f"llm_compiler r{rep}", m)
        (OUT / f"results_transfer_llm_compiler{sfx}.json").write_text(json.dumps({"status": "VERIFIED labels (transfer, D-028)", "stage": "T1" if a.version == "v0" else "T2", "budget": cx.summary(), "runs": runs}, indent=2), encoding="utf-8")
    else:
        asm = json.loads((ROOT / "benchmarks/transfer/assumptions.json").read_text(encoding="utf-8"))
        ablock = prompts.ASSUMPTION_BLOCK.format(assumptions="\n".join(f"  {k}: {v}" for k, v in asm.items()))

        def one(i):
            rec = {k: v for k, v in i["record"].items()}
            docs = "\n\n".join(f"=== {d} ===\n{doc_text(d)}" for d in ROUTES[i["query"]["route"]][1])
            p = {"qa": prompts.QA_DOCS, "qa_decomposed": prompts.QA_DECOMPOSED, "qa_decomposed_v2": prompts.QA_DECOMPOSED_V2, "qa_decomposed_v3": prompts.QA_DECOMPOSED_V3}[a.systems].format(question=i["question"], record=json.dumps(rec), query=json.dumps(i["query"]), assumption_block=ablock, docs=docs)
            try:
                return i["id"], parse_json(cx.ask(p))
            except (BudgetExceeded, UsageLimit):
                raise
            except Exception as e:
                return i["id"], {"error": f"{type(e).__name__}: {e}"[:300]}

        with ThreadPoolExecutor(a.workers) as ex:
            raw = dict(ex.map(one, items))
        preds = {reg: {k: (v.get(reg) if v.get(reg) in VALID else "INVALID") for k, v in raw.items()} for reg in ("strict", "practical")}
        m = metrics(items, preds, ra)
        QN = {"qa": "llm_qa_docs", "qa_decomposed": "llm_qa_decomposed", "qa_decomposed_v2": "llm_qa_decomposed_v2", "qa_decomposed_v3": "llm_qa_decomposed_v3"}[a.systems]
        (OUT / f"raw_transfer_{QN}{MT}.json").write_text(json.dumps(raw, indent=0, ensure_ascii=False), encoding="utf-8")
        (OUT / f"preds_transfer_{QN}{MT}.json").write_text(json.dumps(preds, indent=0), encoding="utf-8")
        (OUT / f"results_transfer_{QN}{MT}.json").write_text(json.dumps({"status": "VERIFIED labels (transfer, D-028)", "stage": {"qa": "T3", "qa_decomposed": "T4", "qa_decomposed_v2": "T5", "qa_decomposed_v3": "V3-07"}[a.systems], "budget": cx.summary(),
                                                                           "n_invalid": {r: sum(v == "INVALID" for v in p.values()) for r, p in preds.items()},
                                                                           "resolution": m}, indent=2), encoding="utf-8")
        show(QN, m)
    print(json.dumps(cx.summary()))


if __name__ == "__main__":
    main()
