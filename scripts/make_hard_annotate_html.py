"""Write human_tasks/hard_annotate_<INITIALS>.html: one annotator's blank labelling form. Embeds only what the
annotator may see (no labels, annotations, variant information or document text).
Usage: python scripts/make_hard_annotate_html.py --annotator AB"""
import argparse
import os
import re
from datetime import datetime
from pathlib import Path

import hard_forms as hf

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Form</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>__CSS__</style></head><body>
<header><span>__LINE__</span>__WHO__<span id="count" class="kv"></span><button class="pri" id="exp">Export JSON</button></header>
<main>__CONV__<div id="list"></div></main>
<script>
const DATA = __DATA__;
const KEY = DATA.key;
let S = {who: DATA.who, answers: {}};
try { S = Object.assign(S, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) {}
const save = () => localStorage.setItem(KEY, JSON.stringify(S));
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const kv = (name, v) => `<div class="kv">${name}: <b>${esc(v)}</b></div>`;
const done = a => !!(a && a.strict && a.practical && a.evidence_kind && (a.evidence_quote || '').trim());
const stored = r => { const a = S.answers[r.id]; return a && a.check === r.check ? a : {}; };
const radios = (r, n, k, title, a) => `<div class="kv">${title}</div><div>${DATA.labels.map(o => `<label class="opt"><input type="radio" name="${k}${n}" data-k="${k}" value="${o}" ${a[k] === o ? 'checked' : ''}> ${o}</label>`).join('')}</div>`;
function others(r) {
  if (!r.others) return '';
  const rows = [['Strict', 'strict'], ['Practical', 'practical'], ['Rests on', 'evidence_kind'], ['Quoted line', 'evidence_quote']];
  return `<table><tr><th></th>${r.others.map(o => `<th>${esc(o.annotator)}</th>`).join('')}</tr>${rows.map(([n, k]) => `<tr><th>${n}</th>${r.others.map(o => `<td>${esc(o[k])}</td>`).join('')}</tr>`).join('')}</table>`;
}
const list = document.getElementById('list');
list.innerHTML = DATA.items.map((r, i) => {
  const a = stored(r), n = i + 1;
  return `<div class="card ${done(a) ? 'done' : ''}" data-i="${i}"><b>${n}</b><div class="q">${esc(r.question)}</div>
  ${kv('Record', r.record)}${kv(esc(r.anchor_desc), r.anchor)}
  ${kv('Route', r.route + ' - ' + r.route_desc)}${kv('Route serves', r.serves)}
  ${kv('Recipient', r.recipient)}${kv('Purpose', r.purpose)}${kv('Decision time', r.cutoff)}
  ${r.assumption ? kv('Practical assumption', r.assumption) : ''}
  <div class="kv">Documents: ${r.docs.map(d => `<div>${d.url ? (/^https?:/.test(d.url) ? `<a href="${esc(d.url)}" target="_blank" rel="noreferrer">${esc(d.title)}</a>` : `${esc(d.title)} (${esc(d.url)})`) : esc(d.title)}${d.file ? ` | saved copy: <a href="${esc(d.href)}" target="_blank">${esc(d.file)}</a>` : ''}</div>`).join('')}</div>
  ${others(r)}
  ${radios(r, n, 'strict', DATA.prefix + 'Strict', a)}${radios(r, n, 'practical', DATA.prefix + 'Practical', a)}
  <div class="kv">What the answer rests on</div><select data-k="evidence_kind"><option value=""></option>${Object.entries(DATA.kinds).map(([v, t]) => `<option value="${v}" ${a.evidence_kind === v ? 'selected' : ''}>${esc(t)}</option>`).join('')}</select>
  <div class="kv">Quoted line from the documentation</div><textarea data-k="evidence_quote">${esc(a.evidence_quote)}</textarea></div>`;
}).join('') || '<p>Nothing to fill in.</p>';
function count() { document.getElementById('count').textContent = `${DATA.items.filter(r => done(stored(r))).length} of ${DATA.items.length} complete`; }
list.addEventListener('input', e => {
  const card = e.target.closest('.card'); if (!card || !e.target.dataset.k) return;
  const r = DATA.items[card.dataset.i];
  const a = S.answers[r.id] = Object.assign({}, stored(r), {check: r.check});
  a[e.target.dataset.k] = e.target.value;
  card.classList.toggle('done', done(a)); save(); count();
});
const who = document.getElementById('who');
if (who) { who.value = S.who; who.oninput = () => { S.who = who.value; save(); }; }
document.getElementById('exp').onclick = () => {
  if (!String(S.who).trim()) return alert('Enter your initials first.');
  const answers = {};
  DATA.items.forEach(r => { const a = stored(r); if (a.check) answers[r.id] = a; });
  const o = {format: DATA.format, exported_at: new Date().toISOString(), [DATA.role]: S.who, answers};
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(o, null, 1)], {type: 'application/json'}));
  a.download = DATA.format.replace('routepit_', '').replace('_v1', '') + '_' + S.who + '_' + o.exported_at.slice(0, 10) + '.json';
  a.click();
};
count();
</script></body></html>
"""


def when(iso: str, tz: str | None = None) -> str:
    t = datetime.fromisoformat(iso)
    off = t.strftime("%z")
    return f"{t:%Y-%m-%d (%a) %H:%M} UTC{off[:3]}:{off[3:]}" + (f", {tz}" if tz else "")


def item(c, documents: dict, snapshots: dict, out_dir: Path) -> dict:
    shown = {v: hf.RECIPIENTS[k] for k, v in hf.RECIPIENT_VALUE.items()}
    docs = []
    for i in c["doc_ids"]:
        d, snap = documents.get(i, {}), snapshots.get(i)
        x = {"title": d.get("title") or i, "url": d.get("url") or ""}
        if snap:
            x["file"] = snap["path"]
            try:
                x["href"] = os.path.relpath(hf.ROOT / snap["path"], out_dir).replace("\\", "/")
            except ValueError:  # other drive
                x["href"] = (hf.ROOT / snap["path"]).as_uri()
        docs.append(x)
    q = c["query"]
    return {"id": c["id"], "check": hf.shown_hash(c), "question": c["question"], "record": c["record"].get("record_id", ""),
            "anchor_desc": c["anchor_desc"][:1].upper() + c["anchor_desc"][1:], "anchor": when(c["record"]["anchor"], c["tz"]),
            "route": q["route"].replace("_", " "), "route_desc": c["route_desc"],
            "serves": ", ".join(shown.get(x, x) for x in c["route_recipients"]), "recipient": shown.get(q["recipient"], q["recipient"]),
            "purpose": hf.PURPOSES.get(q["purpose"], q["purpose"]), "cutoff": when(q["cutoff"]),
            "assumption": c.get("practical_assumption") or "", "docs": docs}


def page(items, out: Path, *, line, who_html, role, who, fmt, key, prefix=""):
    data = {"items": items, "labels": hf.LABELS, "kinds": hf.KINDS, "role": role, "who": who, "format": fmt, "key": key, "prefix": prefix}
    html = (TEMPLATE.replace("__CSS__", hf.CSS).replace("__LINE__", line).replace("__WHO__", who_html)
            .replace("__CONV__", hf.conventions()).replace("__DATA__", hf.embed(data)))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print("wrote", out, f"({len(items)} items)")


def load(d: Path, dd: Path):
    cases = hf.read_jsonl(d / "cases.jsonl")
    if not cases:
        raise SystemExit(f"no cases in {d / 'cases.jsonl'}")
    return (cases, {r["doc_id"]: r for r in hf.read_jsonl(dd / "documents.jsonl")},
            {r["doc_id"]: r for r in hf.read_jsonl(dd / "manifest.jsonl")})


def initials(s: str) -> str:
    s = s.strip().upper()
    if not re.fullmatch(r"[A-Z]{1,5}", s):
        raise SystemExit("initials must be 1 to 5 letters")
    return s


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--annotator", required=True)
    ap.add_argument("--dir", default=str(hf.HARD))
    ap.add_argument("--docs-dir", default=str(hf.DOCS))
    ap.add_argument("--out-dir", default=str(hf.FORMS))
    a = ap.parse_args(argv)
    who, out_dir = initials(a.annotator), Path(a.out_dir)
    cases, documents, snaps = load(Path(a.dir), Path(a.docs_dir))
    page([item(c, documents, snaps, out_dir) for c in cases], out_dir / f"hard_annotate_{who}.html",
         line="For each item, read the documents, choose both answers, paste the line you relied on, then press Export JSON.",
         who_html=f"<b>{who}</b>", role="annotator", who=who, fmt="routepit_hard_annotate_v1", key=f"routepit_hard_annotate_{who}")


if __name__ == "__main__":
    main()
