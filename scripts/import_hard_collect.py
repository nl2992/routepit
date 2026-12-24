"""Turn a hard_collect.html export into cases.jsonl, pairs.jsonl, data/hard_documents/{urls.txt,documents.jsonl}.
Copies only what the person entered: annotations and labels stay empty, phenomena stays [] and no calendar or
assumption is guessed. Any missing or unusable entry stops the import and nothing is written.
urls.txt holds one set of scripts/hard_snapshot.py arguments per line (it takes one document per run).
Usage: python scripts/import_hard_collect.py export.json [--force] [--dir ...] [--docs-dir ...]"""
import argparse
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import hard_forms as hf
import hard_validate


def slug(s: str, n: int = 40) -> str:
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:n].strip("_")


def digest(*parts, n=8) -> str:
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()[:n]


def local_iso(value: str, zone: str, repeat: str, where: str, errs: list) -> str:
    """'2027-04-14T09:30' + 'Europe/London' -> ISO 8601 with offset; never guesses a skipped or repeated clock time."""
    try:
        naive, z = datetime.fromisoformat(value), ZoneInfo(zone)
    except Exception:  # bad date, unknown zone, or empty
        errs.append(f"{where}: bad date/time or time zone ({value!r}, {zone!r})")
        return ""
    first, second = (naive.replace(tzinfo=z, fold=f) for f in (0, 1))
    if first.astimezone(timezone.utc).astimezone(z).replace(tzinfo=None) != naive:
        errs.append(f"{where}: {value} does not exist in {zone} (clocks go forward)")
    elif first.utcoffset() != second.utcoffset():
        if repeat not in ("first", "second"):
            errs.append(f"{where}: {value} happens twice in {zone}; choose first or second on the form")
        return (second if repeat == "second" else first).isoformat()
    return first.isoformat()


def convert(data: dict):
    """Return (cases, pairs, documents, errors)."""
    errs: list[str] = []
    if data.get("format") != "routepit_hard_collect_v1":
        return [], [], [], ["not an export of the case form"]
    lists = {k: data.get(k) or [] for k in ("providers", "documents", "scenarios", "routes", "questions")}
    by = {k: {x["uid"]: x for x in v} for k, v in lists.items()}

    def need(entry, where, *keys):
        miss = [k for k in keys if not (str(entry.get(k) or "").strip() if not isinstance(entry.get(k), list) else entry[k])]
        errs.extend(f"{where}: {k} is missing" for k in miss)
        return not miss

    def ref(kind, key, where):
        x = by[kind].get(key)
        if x is None:
            errs.append(f"{where}: {kind[:-1]} is not chosen or was removed")
        return x or {}

    names = {}
    for n, p in enumerate(lists["providers"], 1):
        if need(p, f"provider {n}", "name", "domain"):
            key = slug(p["name"])
            if not key:
                errs.append(f"provider {n}: name needs Latin letters or digits")
            if key in names:
                errs.append(f"provider {n}: same name as provider {names[key]}")
            names[key] = n
            if p["domain"] not in hf.DOMAINS:
                errs.append(f"provider {n}: unknown domain")

    docs, doc_id = [], {}
    for n, d in enumerate(lists["documents"], 1):
        where = f"document {n}"
        if not need(d, where, "provider", "title", "url"):
            continue
        prov, url = ref("providers", d["provider"], where).get("name", ""), d["url"].strip()
        if any(ch.isspace() for ch in url) or '"' in url:
            errs.append(f"{where}: URL or file name must not contain spaces or quotes")
        i = slug(f"{prov} {d['title']}", 60) or "doc"
        if i in doc_id.values():
            i = f"{i}_{digest(url)}"
        if i in doc_id.values():
            errs.append(f"{where}: entered twice")
        doc_id[d["uid"]] = i
        docs.append({"doc_id": i, "provider": prov, "title": d["title"].strip(), "url": url, "retrieved": d.get("retrieved") or ""})

    def doc_ids(uids, provider_uid, where):
        out = []
        for u in uids or []:
            d = by["documents"].get(u)
            if d is None or u not in doc_id:
                continue  # removed or incomplete document; the emptiness check below reports it
            if d["provider"] != provider_uid:
                errs.append(f"{where}: document '{d['title']}' belongs to another provider")
            out.append(doc_id[u])
        if not out:
            errs.append(f"{where}: no document chosen")
        return sorted(set(out))

    routes, route_keys = {}, set()
    for n, r in enumerate(lists["routes"], 1):
        where = f"route {n}"
        if not need(r, where, "provider", "route", "route_desc", "route_recipients"):
            continue
        ref("providers", r["provider"], where)
        key = (r["provider"], slug(r["route"]))
        if not key[1] or key in route_keys:
            errs.append(f"{where}: short name is unusable or already used for this provider")
        route_keys.add(key)
        routes[r["uid"]] = {"provider": r["provider"], "route": key[1], "route_desc": r["route_desc"].strip(),
                            "route_recipients": [hf.RECIPIENT_VALUE[x] for x in hf.RECIPIENTS if x in r["route_recipients"]],
                            "doc_ids": doc_ids(r.get("doc_ids"), r["provider"], where)}

    scen = {}
    for n, s in enumerate(lists["scenarios"], 1):
        where = f"record {n}"
        if not need(s, where, "provider", "record_id", "anchor", "tz", "anchor_desc", "origin"):
            continue
        if s["origin"] == "constructed" and not need(s, where, "template_id"):
            continue
        p = ref("providers", s["provider"], where)
        cal = s.get("calendar") or ""
        head = {"provider": p.get("name", "").strip(), "domain": p.get("domain", ""), "origin": s["origin"]}
        if s["origin"] == "constructed":
            head["template_id"] = s["template_id"].strip()
        anchor = local_iso(s["anchor"], s["tz"].strip(), s.get("anchor_repeat"), where, errs)
        scen[s["uid"]] = {"provider_uid": s["provider"], "head": head, "record": {"record_id": s["record_id"].strip(), "anchor": anchor},
                          "anchor_desc": s["anchor_desc"].strip(), "tz": s["tz"].strip(),
                          "calendar": cal if cal in ("us_federal", "uk_england") else None,
                          "practical_assumption": (s.get("practical_assumption") or "").strip()}

    def route_of(uid, sc, where):
        r = routes.get(uid)
        if r is None:
            errs.append(f"{where}: route is not chosen, removed or incomplete")
        elif r["provider"] != sc["provider_uid"]:
            errs.append(f"{where}: route and record belong to different providers")
        return r

    def assemble(cid, base_id, dim, text, sc, r, q, docs_):
        return {"id": cid, "base_id": base_id, **sc["head"], "variant_dim": dim, "phenomena": [], "question": text,
                "record": sc["record"], "query": {"route": r["route"], **q}, "route_desc": r["route_desc"],
                "route_recipients": r["route_recipients"], "anchor_desc": sc["anchor_desc"], "tz": sc["tz"], "calendar": sc["calendar"],
                "doc_ids": docs_, "labels": {}, "practical_assumption": sc["practical_assumption"], "factorised": None,
                "practical_assumption_spec": None, "annotations": [], "adjudication": {}}

    cases, pairs, base_of = [], [], {}
    qs = lists["questions"]
    for n, q in enumerate(qs, 1):
        where = f"question {n}"
        if q.get("variant_of") or not need(q, where, "scenario", "route", "recipient", "purpose", "cutoff", "cutoff_tz", "question"):
            continue
        sc = scen.get(q["scenario"])
        if sc is None:
            errs.append(f"{where}: record is not chosen, removed or incomplete")
            continue
        r = route_of(q["route"], sc, where)
        cut = local_iso(q["cutoff"], q["cutoff_tz"].strip(), q.get("cutoff_repeat"), where, errs)
        if r is None:
            continue
        query = {"recipient": hf.RECIPIENT_VALUE[q["recipient"]], "purpose": q["purpose"], "cutoff": cut}
        bid = f"{slug(sc['head']['provider'], 24)}_" + digest(sc["record"], r["route"], query, q["question"].strip(), r["doc_ids"])
        c = assemble(bid, bid, None, q["question"].strip(), sc, r, query, r["doc_ids"])
        cases.append(c)
        base_of[q["uid"]] = (c, sc, r)
    for n, q in enumerate(qs, 1):
        where = f"question {n}"
        if not q.get("variant_of") or not need(q, where, "variant_dim", "question"):
            continue
        if q["variant_of"] not in base_of:
            errs.append(f"{where}: the question it is a variant of is removed or incomplete")
            continue
        base, sc, r = base_of[q["variant_of"]]
        dim, docs_ = q["variant_dim"], base["doc_ids"]
        query = {k: v for k, v in base["query"].items() if k != "route"}
        if dim == "route":
            if not need(q, where, "route") or (r := route_of(q["route"], sc, where)) is None:
                continue
            docs_, label = r["doc_ids"], r["route"]
        elif dim in ("purpose", "recipient"):
            if not need(q, where, dim):
                continue
            query[dim] = label = hf.RECIPIENT_VALUE[q[dim]] if dim == "recipient" else q[dim]
        elif dim == "cutoff":
            if not need(q, where, "cutoff", "cutoff_tz"):
                continue
            query["cutoff"] = local_iso(q["cutoff"], q["cutoff_tz"].strip(), q.get("cutoff_repeat"), where, errs)
            label = re.sub(r"[^0-9t+]", "", query["cutoff"].lower())
        elif dim == "doc":
            docs_ = doc_ids(q.get("doc_ids"), sc["provider_uid"], where)
            label = "+".join(d for d in docs_ if d not in base["doc_ids"]) or "+".join(docs_)
        else:
            errs.append(f"{where}: unknown change")
            continue
        c = assemble(f"{base['id']}__{dim}:{label}", base["id"], f"{dim}:{label}", q["question"].strip(), sc, r, query, docs_)
        errs.extend(f"{where}: {e.split(': ', 1)[1]}" for e in hard_validate.pair_errors(base, c, dim))
        cases.append(c)
        pairs.append({"a": base["id"], "b": c["id"], "kind": dim, "gold_differs": None})
    ids = [c["id"] for c in cases]
    errs += [f"two questions are identical: {i}" for i in sorted({i for i in ids if ids.count(i) > 1})]
    if not cases and not errs:
        errs.append("the export has no questions")
    order = {c["id"]: k for k, c in enumerate(cases)}
    pairs.sort(key=lambda p: (order[p["a"]], order[p["b"]]))
    return cases, pairs, docs, errs


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("export")
    ap.add_argument("--dir", default=str(hf.HARD))
    ap.add_argument("--docs-dir", default=str(hf.DOCS))
    ap.add_argument("--force", action="store_true", help="replace an existing cases.jsonl (drops its annotations)")
    a = ap.parse_args(argv)
    d, dd = Path(a.dir), Path(a.docs_dir)
    if (d / "LOCK.json").exists():
        sys.exit("the split is locked; nothing written")
    if (d / "cases.jsonl").exists() and not a.force:
        sys.exit(f"{d / 'cases.jsonl'} exists; use --force to replace it")
    cases, pairs, docs, errs = convert(json.loads(Path(a.export).read_text(encoding="utf-8-sig")))
    if errs:
        sys.exit("nothing written:\n  " + "\n  ".join(errs))
    hf.write_jsonl(d / "cases.jsonl", cases)
    hf.write_jsonl(d / "pairs.jsonl", pairs)
    hf.write_jsonl(dd / "documents.jsonl", docs)
    web = [x for x in docs if re.match(r"https?://", x["url"])]
    (dd / "urls.txt").write_text("".join(f'--doc-id {x["doc_id"]} --url "{x["url"]}"\n' for x in web), encoding="utf-8", newline="\n")
    print(f"wrote {len(cases)} cases, {len(pairs)} pairs, {len(docs)} documents")
    for x in docs:
        if x not in web:
            print(f"not in urls.txt, snapshot by hand: python scripts/hard_snapshot.py --doc-id {x['doc_id']} --file <path to {x['url']}>")
    rep, _ = hard_validate.validate(d, dd / "manifest.jsonl")
    pending = [e for e in rep["errors"] if "unknown doc_id" in e]
    print(f"hard_validate: {len(pending)} 'unknown doc_id' (expected until documents are snapshotted)")
    for e in rep["errors"]:
        if e not in pending:
            print("  error:", e)
    for e in rep["ineligible"]:
        print("  below target:", e)
    print("  coverage:", json.dumps(rep["coverage"]))


if __name__ == "__main__":
    main()
