"""Blind relabelling form: human_tasks/blind_relabel.html plus benchmarks/blind_relabel/key.csv.

The form shows no id, group or existing answer. Do not give its reader the key or the repository.
Groups (cells are item + regime):
  a  held-out strict TIC cells the adjudicator changed
  b  held-out strict Census cells not yet adjudicated
  c  the other cells adjudicated with the current value on screen (source "consistency")
  d  calibration: random cells (seed 0) of items that are on no adjudication or pair sheet
Score an export with scripts/score_blind_relabel.py. Writes no label.
"""
import csv
import hashlib
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from make_human_tasks_html import DocStore, doc_text, normalise  # noqa: E402

OUT = ROOT / "human_tasks" / "blind_relabel.html"
KEY = ROOT / "benchmarks" / "blind_relabel" / "key.csv"
SPLITS = ("heldout", "pilot", "transfer")
QUERY = (("route", "route"), ("recipient", "recipient"), ("purpose", "purpose"), ("decision time", "cutoff"))
# calibration cells per (split, regime): 8 strict / 2 practical, split shares close to the 24 cells under test
CALIBRATION = {("heldout", "strict"): 5, ("pilot", "strict"): 3, ("pilot", "practical"): 1, ("transfer", "practical"): 1}

TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Form</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
*{box-sizing:border-box}
body{margin:0;display:flex;flex-direction:column;height:100vh;font:14px/1.5 system-ui,"Segoe UI",sans-serif;background:#f7f7f5;color:#1d1d1f}
header{background:#fff;border-bottom:1px solid #e3e3e0;padding:10px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
main{display:grid;grid-template-columns:minmax(0,1fr) 45%;flex:1;min-height:0}
.info{flex-basis:100%;background:#eef3fd;border:1px solid #cfdcf7;border-radius:8px;padding:10px 12px}
#left{overflow:auto;padding:20px}
#right{border-left:1px solid #e3e3e0;background:#fff;overflow:auto;padding:14px 18px;white-space:pre-wrap;font:13px/1.55 ui-monospace,Consolas,monospace}
.card{background:#fff;border:1px solid #e3e3e0;border-radius:10px;padding:14px 16px;margin-bottom:12px}
.q{font-size:15px;margin:4px 0 8px}
.kv{font-size:12px;color:#6b6b70;margin:4px 0}
code{background:#f1f1ee;padding:1px 5px;border-radius:4px;color:#1d1d1f}
.chip{display:inline-block;border:1px solid #e3e3e0;border-radius:999px;padding:1px 9px;margin:2px 4px 2px 0;cursor:pointer;background:#fafaf8}
.chip.on{border-color:#2f5fd0;color:#2f5fd0}
.opt{margin-right:16px;cursor:pointer}
.box{width:100%;padding:5px 7px;border:1px solid #e3e3e0;border-radius:6px;font:inherit;margin-top:6px}
button{border:1px solid #2f5fd0;background:#2f5fd0;color:#fff;padding:6px 12px;border-radius:6px;cursor:pointer;font:inherit;margin-left:auto}
</style></head><body>
<header><span>Annotator initials <input id="who" size="6"></span>
<span>For each item, read the documents, choose one answer, paste the line you relied on into the quote box, and press Export JSON when done.</span>
<button id="exp">Export JSON</button>
__CONV__</header>
<main><section id="left"></section><aside id="right"></aside></main>
<script>
const DATA = __DATA__;
const KEY = 'routepit_blind_' + DATA.build;
const OPTS = ['AVAILABLE','UNAVAILABLE','UNRESOLVED'];
let S = {who:'', answers:{}};
try { S = Object.assign(S, JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) {}
const save = () => localStorage.setItem(KEY, JSON.stringify(S));
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const kv = o => Object.entries(o).map(([k, v]) => `${esc(k)} <code>${esc(typeof v === 'object' ? JSON.stringify(v) : v)}</code>`).join(' ');
const left = document.getElementById('left');
left.innerHTML = DATA.items.map(r => {
  const a = S.answers[r.n] || {};
  return `<div class="card" data-n="${r.n}"><b>${r.n}</b>
  <div class="q">${esc(r.question)}</div>
  <div class="kv">Record: ${kv(r.record)}</div>
  <div class="kv">Query: ${kv(r.query)}</div>
  <div>${r.regime === 'strict' ? 'Strict: documented guarantees only.' : 'Practical: may use the listed named assumptions.'}</div>
  ${r.assumptions ? Object.entries(r.assumptions).map(([k, v]) => `<div class="kv"><b>${esc(k)}</b> ${esc(v)}</div>`).join('') : ''}
  <div class="kv">${r.docs.map(d => `<span class="chip" data-doc="${esc(d)}">${esc(d)}</span>`).join('')}</div>
  <div>${OPTS.map(o => `<span class="opt"><input type="radio" name="r${r.n}" value="${o}" ${a.answer === o ? 'checked' : ''}> ${o}</span>`).join('')}</div>
  <input type="text" class="box" placeholder="Quote" value="${esc(a.quote)}"></div>`;
}).join('');
left.addEventListener('input', e => {
  const card = e.target.closest('.card'); if (!card) return;
  const a = S.answers[card.dataset.n] = S.answers[card.dataset.n] || {};
  if (e.target.type === 'radio') a.answer = e.target.value; else a.quote = e.target.value;
  save();
});
left.addEventListener('click', e => {
  if (e.target.classList.contains('opt')) e.target.querySelector('input').click();
  const d = e.target.dataset.doc; if (!d) return;
  const right = document.getElementById('right'); right.textContent = DATA.docs[d]; right.scrollTop = 0;
  document.querySelectorAll('.chip').forEach(c => c.classList.toggle('on', c.dataset.doc === d));
});
const who = document.getElementById('who'); who.value = S.who; who.oninput = () => { S.who = who.value; save(); };
document.getElementById('exp').onclick = () => {
  const o = {format:'routepit_blind_v1', build:DATA.build, exported_at:new Date().toISOString(), annotator:S.who, answers:S.answers};
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(o, null, 1)], {type:'application/json'}));
  a.download = 'blind_' + (S.who || 'anon') + '_' + o.exported_at.slice(0, 10) + '.json';
  a.click();
};
</script></body></html>
"""


def jsonl(p):
    return [json.loads(l) for l in (ROOT / p).read_text(encoding="utf-8").splitlines()]


def select():
    """Return [(group, split, id, regime)] in form order, and the cases by (split, id)."""
    cases = {(s, i["id"]): i for s in SPLITS for i in jsonl(f"benchmarks/{s}/cases.jsonl")}
    sheet = list(csv.DictReader(open(ROOT / "benchmarks/adjudication/sheet.csv", encoding="utf-8")))
    tic = [("heldout", f"tic_0{n}__cutoff:{r}:rel-10m", "strict") for n in range(1, 5) for r in ("tic_press_release", "tic_data_files")]
    census = [("heldout", f"census_0{n}__cutoff:census_website:rel-10m", "strict") for n in range(1, 5)]
    rows = {(r["split"], r["id"], r["regime"]): r for r in sheet}
    assert all(rows[c]["adjudicated_label"] for c in tic), "a: a TIC cell is not adjudicated"
    assert all(rows[c]["source"] == "consistency2" and not rows[c]["adjudicated_label"] for c in census), "b: census rows changed"
    other = [c for c in ((r["split"], r["id"], r["regime"]) for r in sheet if r["source"] == "consistency") if c not in tic]
    cells = [("a", *c) for c in tic] + [("b", *c) for c in census] + [("c", *c) for c in other]

    # anything on an adjudication or pair sheet is not a calibration candidate (pair rows keep the item id in item_id)
    seen = {r["id"] for r in sheet}
    seen |= {r["item_id"] for r in csv.DictReader(open(ROOT / "benchmarks/pair_adjudication/sheet.csv", encoding="utf-8"))}
    rng = random.Random(0)
    for (split, regime), k in CALIBRATION.items():
        pool = sorted(i for (s, i), c in cases.items() if s == split and i not in seen and c.get("evidence_docs") and regime in c["labels"])
        cells += [("d", split, i, regime) for i in rng.sample(pool, k)]
    rng.shuffle(cells)
    return cells, cases


def main():
    stores = [DocStore(ROOT / f"data/{n}/manifest.jsonl", ROOT) for n in ("raw_documents", "transfer_documents", "heldout_documents")]
    assumptions = {s: json.loads((ROOT / f"benchmarks/{s}/assumptions.json").read_text(encoding="utf-8")) for s in SPLITS}
    cells, cases = select()
    items, docs = [], {}
    # the conventions and answer definitions, verbatim from the earlier forms
    conv = re.search(r"const CONV = `(.*?)`;", (ROOT / "scripts/human_tasks_template.html").read_text(encoding="utf-8"), re.S).group(1)
    for n, (_, split, cid, regime) in enumerate(cells, 1):
        c = cases[split, cid]
        ids = [d["doc_id"] for d in c["evidence_docs"]]
        for d in ids:
            text = doc_text(split, d, stores)
            assert text is not None, f"missing document {d}"
            docs[d] = normalise(text)
        item = {"n": n, "question": c["question"], "record": c["record"], "query": {k: c["query"][f] for k, f in QUERY},
                "regime": regime, "docs": ids}
        if regime == "practical":
            item["assumptions"] = assumptions[split]
        items.append(item)
    build = hashlib.sha256(json.dumps([conv, items, docs], sort_keys=True).encode()).hexdigest()[:12]
    data = json.dumps({"build": build, "items": items, "docs": docs}, ensure_ascii=False).replace("</", "<\\/")
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(TEMPLATE.replace("__CONV__", conv).replace("__DATA__", data), encoding="utf-8")
    KEY.parent.mkdir(exist_ok=True)
    with KEY.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["index", "id", "regime", "group", "split", "build"])
        w.writerows([n, cid, regime, group, split, build] for n, (group, split, cid, regime) in enumerate(cells, 1))
    groups = [g for g, *_ in cells]
    print(f"wrote {OUT} and {KEY}: {len(cells)} cells, build {build}, " + ", ".join(f"{g}={groups.count(g)}" for g in "abcd"))


if __name__ == "__main__":
    main()
