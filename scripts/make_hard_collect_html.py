"""Write human_tasks/hard_collect.html: the case-writing form, filled by a person. Empty when generated.
Import its export with scripts/import_hard_collect.py. Usage: python scripts/make_hard_collect_html.py"""
import argparse
from pathlib import Path

import hard_forms as hf

TEMPLATE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Form</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>__CSS__
.card{content-visibility:auto;contain-intrinsic-size:auto 320px}</style></head><body>
<header><span>Fill in each section from the top, then press Export JSON.</span>
<span id="saved" class="kv"></span>
<button class="pri" id="exp">Export JSON</button>
<button id="load">Load saved file</button><input type="file" id="imp" accept=".json" hidden></header>
<main id="main"></main>
<datalist id="zones"></datalist>
<script>
const CHOICES = __CHOICES__;
const KEY = 'routepit_hard_collect_v1';
const LISTS = ['providers','documents','scenarios','routes','questions'];
const blank = () => Object.fromEntries(LISTS.map(k => [k, []]));
let S = blank();
try { S = Object.assign(blank(), JSON.parse(localStorage.getItem(KEY) || '{}')); } catch (e) {}
const main = document.getElementById('main');
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const save = () => { localStorage.setItem(KEY, JSON.stringify(S)); document.getElementById('saved').textContent = 'Saved ' + new Date().toLocaleTimeString(); };
const uid = () => Date.now().toString(36) + Math.random().toString(36).slice(2, 7);
const find = (list, id) => S[list].find(x => x.uid === id);
document.getElementById('zones').innerHTML = ['UTC', ...(Intl.supportedValuesOf ? Intl.supportedValuesOf('timeZone') : [])].map(z => `<option value="${z}">`).join('');

const cut = s => (s || '').length > 70 ? s.slice(0, 70) + '...' : (s || '');
const provName = id => (find('providers', id) || {}).name || '(unnamed provider)';
const NAME = {
  providers: x => x.name || '(unnamed provider)',
  documents: x => x.title || '(untitled document)',
  scenarios: x => provName(x.provider) + ': ' + (cut(x.record_id) || '(no description)'),
  routes: x => provName(x.provider) + ': ' + (x.route || '(unnamed route)'),
  questions: x => `${S.questions.indexOf(x) + 1}. ${cut(x.question) || '(no text)'}`,
};
function options(list, it, value, all) {
  let rows = all ? S[list] : [find(list, value)].filter(Boolean); // full list is filled in on first use, to stay fast
  if (list === 'routes') { // only the routes of the record's provider
    const base = it.variant_of ? find('questions', it.variant_of) || {} : it;
    const sc = find('scenarios', base.scenario);
    if (sc && sc.provider) rows = rows.filter(r => r.provider === sc.provider);
  }
  return '<option value=""></option>' + rows.map(x => `<option value="${x.uid}" ${x.uid === value ? 'selected' : ''}>${esc(NAME[list](x))}</option>`).join('');
}

const fid = (it, k) => `${it.uid}.${k}`;
const attrs = (it, k) => `id="${fid(it, k)}" data-u="${it.uid}" data-k="${k}"`;
const box = (title, inner, wide) => `<div class="${wide ? 'wide' : ''}"><label>${title}</label>${inner}</div>`;
const text = (it, k, title, extra = '', type = 'text') => box(title, `<input type="${type}" ${attrs(it, k)} value="${esc(it[k])}" ${extra}>`);
const area = (it, k, title) => box(title, `<textarea ${attrs(it, k)}>${esc(it[k])}</textarea>`, true);
const choose = (it, k, title, map) => box(title, `<select ${attrs(it, k)}><option value=""></option>${Object.entries(map).map(([v, n]) => `<option value="${v}" ${it[k] === v ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select>`);
const ref = (it, k, title, list) => box(title, `<select ${attrs(it, k)} data-list="${list}">${options(list, it, it[k])}</select>`);
function checks(it, k, title, pairs) {
  const on = it[k] || [];
  return box(title, pairs.map(([v, n]) => `<label class="opt"><input type="checkbox" data-u="${it.uid}" data-k="${k}" id="${fid(it, k)}.${v}" value="${v}" ${on.includes(v) ? 'checked' : ''}> <span data-doc="${v}">${esc(n)}</span></label>`).join('') || '<span class="kv">Add a document for this provider first.</span>', true);
}
const docsFor = (it, k, title, provider) => checks(it, k, title, S.documents.filter(d => provider && d.provider === provider).map(d => [d.uid, NAME.documents(d)]));

function offsetAt(date, zone) {
  try { return new Intl.DateTimeFormat('en-US', {timeZone: zone, timeZoneName: 'longOffset'}).formatToParts(date).find(p => p.type === 'timeZoneName').value; }
  catch (e) { return ''; }
}
const clockChanges = (value, zone) => { const d = Date.parse((value || '') + 'Z'); return !!(d && zone) && offsetAt(new Date(d - 864e5), zone) !== offsetAt(new Date(d + 864e5), zone); };
function time(it, k, tzKey, title) {
  let h = text(it, k, title, '', 'datetime-local') + text(it, tzKey, 'Time zone (for example Europe/London)', 'list="zones"');
  if (clockChanges(it[k], it[tzKey])) h += choose(it, k + '_repeat', 'Clocks change around then. If this clock time happens twice, which one?', {first: 'The first', second: 'The second'});
  return h;
}

const FIELDS = {
  providers: it => text(it, 'name', 'Name') + choose(it, 'domain', 'Domain', CHOICES.domains),
  documents: it => ref(it, 'provider', 'Provider', 'providers') + text(it, 'title', 'Title') + text(it, 'url', 'URL (or file name of a saved copy)') + text(it, 'retrieved', 'Retrieved on', '', 'date'),
  scenarios: it => ref(it, 'provider', 'Provider', 'providers') + text(it, 'record_id', 'Record (short description)')
    + time(it, 'anchor', 'tz', 'Anchor time') + text(it, 'anchor_desc', 'What the anchor time is (for example: scheduled release)')
    + choose(it, 'origin', 'Real or made-up', {natural: 'Real record and real documentation', constructed: 'Made-up scenario from a template'})
    + (it.origin === 'constructed' ? text(it, 'template_id', 'Template name') : '')
    + choose(it, 'calendar', 'Public holidays that apply', {us_federal: 'US federal', uk_england: 'England and Wales', other: 'Other or none'})
    + area(it, 'practical_assumption', 'Working assumption, if any (one sentence; otherwise leave empty)'),
  routes: it => ref(it, 'provider', 'Provider', 'providers') + text(it, 'route', 'Short name') + area(it, 'route_desc', 'Description')
    + checks(it, 'route_recipients', 'Who it serves', Object.entries(CHOICES.recipients))
    + docsFor(it, 'doc_ids', 'Documents that describe this route', it.provider),
  questions: it => {
    if (!it.variant_of) return ref(it, 'scenario', 'Record', 'scenarios') + ref(it, 'route', 'Route', 'routes')
      + choose(it, 'recipient', 'Recipient', CHOICES.recipients) + choose(it, 'purpose', 'Purpose', CHOICES.purposes)
      + time(it, 'cutoff', 'cutoff_tz', 'Decision time') + area(it, 'question', 'Question');
    const base = find('questions', it.variant_of), sc = base && find('scenarios', base.scenario);
    const changed = {route: () => ref(it, 'route', 'New route', 'routes'), purpose: () => choose(it, 'purpose', 'New purpose', CHOICES.purposes),
      recipient: () => choose(it, 'recipient', 'New recipient', CHOICES.recipients), cutoff: () => time(it, 'cutoff', 'cutoff_tz', 'New decision time'),
      doc: () => docsFor(it, 'doc_ids', 'Documents for this version (all that apply)', sc && sc.provider)}[it.variant_dim];
    return `<div class="wide kv">Variant of: <b data-name="${it.variant_of}">${base ? esc(NAME.questions(base)) : '(removed)'}</b>. Everything not shown here stays the same.</div>`
      + choose(it, 'variant_dim', 'The one thing that changes', {route: 'Route', purpose: 'Purpose', recipient: 'Recipient', cutoff: 'Decision time', doc: 'A phrase in the documentation'})
      + (changed ? changed() : '') + area(it, 'question', 'Question');
  },
};
const TITLES = {providers: ['Providers', 'Add provider'], documents: ['Documents', 'Add document'], scenarios: ['Record scenarios', 'Add record'], routes: ['Routes', 'Add route'], questions: ['Questions', 'Add question']};

const card = (list, it, i) => `<div class="card" data-card="${it.uid}">
    <button class="del" data-del="${list}" data-u="${it.uid}">Remove</button><b>${i + 1}</b><div class="grid">${FIELDS[list](it)}</div>
    ${list === 'questions' && !it.variant_of ? `<p><button data-variant="${it.uid}">Add a variant of this question</button></p>` : ''}</div>`;
function keepingFocus(draw) {
  const focus = document.activeElement && document.activeElement.id;
  draw();
  const el = focus && document.getElementById(focus);
  if (el && el !== document.activeElement) el.focus({preventScroll: true});
}
const render = () => keepingFocus(() => {
  main.innerHTML = LISTS.map(list => `<h2>${TITLES[list][0]}</h2>` + S[list].map((it, i) => card(list, it, i)).join('')
    + `<button data-add="${list}">${TITLES[list][1]}</button>`).join('');
});
const redraw = id => keepingFocus(() => { // one entry and its variants; everything else stays as it is
  for (const list of LISTS) S[list].forEach((it, i) => {
    if (it.uid !== id && it.variant_of !== id) return;
    const old = main.querySelector(`[data-card="${it.uid}"]`);
    if (old) old.outerHTML = card(list, it, i);
  });
});
function relabel(id) { // rename one entry (and what is named after it) in place
  const ids = [id];
  if (find('providers', id)) ids.push(...[...S.scenarios, ...S.routes].filter(x => x.provider === id).map(x => x.uid));
  for (const u of ids) {
    const list = LISTS.find(l => find(l, u)), name = NAME[list](find(list, u));
    main.querySelectorAll(`option[value="${u}"], [data-doc="${u}"], [data-name="${u}"]`).forEach(el => el.textContent = name);
  }
}
function store(el) {
  if (!el.dataset.k) return false;
  const it = LISTS.map(l => find(l, el.dataset.u)).find(Boolean);
  if (el.type === 'checkbox') { const set = new Set(it[el.dataset.k] || []); el.checked ? set.add(el.value) : set.delete(el.value); it[el.dataset.k] = [...set]; }
  else it[el.dataset.k] = el.value;
  save(); return true;
}
main.addEventListener('input', e => { store(e.target); });
function fillList(e) {
  const el = e.target;
  if (!el.dataset.list || el.dataset.full) return;
  el.dataset.full = 1;
  el.innerHTML = options(el.dataset.list, LISTS.map(l => find(l, el.dataset.u)).find(Boolean), el.value, true);
}
main.addEventListener('pointerdown', fillList);
main.addEventListener('focusin', fillList);
main.addEventListener('change', e => {
  if (!store(e.target)) return;
  const {k, u} = e.target.dataset;
  if (['provider','scenario','origin','variant_dim'].includes(k)) return redraw(u); // these change which fields show
  if (['name','title','record_id','route','question'].includes(k) && !(k === 'route' && e.target.tagName === 'SELECT')) relabel(u);
});
main.addEventListener('focusout', e => { // time fields: redraw only when the repeated-clock-time choice has to appear or go
  const k = e.target.dataset && e.target.dataset.k;
  const pair = {anchor: 'anchor', tz: 'anchor', cutoff: 'cutoff', cutoff_tz: 'cutoff'}[k];
  if (!pair) return;
  const u = e.target.dataset.u, it = LISTS.map(l => find(l, u)).find(Boolean);
  const needed = clockChanges(it[pair], it[pair === 'anchor' ? 'tz' : 'cutoff_tz']);
  if (needed !== !!document.getElementById(`${u}.${pair}_repeat`)) setTimeout(() => redraw(u), 0);
});
main.addEventListener('click', e => {
  const b = e.target.closest('button'); if (!b) return;
  if (b.dataset.add) S[b.dataset.add].push({uid: uid()});
  else if (b.dataset.variant) { // placed right after its base and the base's other variants
    const base = b.dataset.variant, at = S.questions.reduce((n, q, i) => q.uid === base || q.variant_of === base ? i + 1 : n, 0);
    S.questions.splice(at, 0, {uid: uid(), variant_of: base, question: find('questions', base).question || ''});
  }
  else if (b.dataset.del && confirm('Remove this entry?')) S[b.dataset.del] = S[b.dataset.del].filter(x => x.uid !== b.dataset.u);
  else return;
  save(); render();
});
document.getElementById('exp').onclick = () => {
  const o = Object.assign({format: 'routepit_hard_collect_v1', exported_at: new Date().toISOString()}, S);
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([JSON.stringify(o, null, 1)], {type: 'application/json'}));
  a.download = 'hard_collect_' + o.exported_at.slice(0, 10) + '.json';
  a.click();
};
document.getElementById('load').onclick = () => document.getElementById('imp').click();
document.getElementById('imp').onchange = e => e.target.files[0] && e.target.files[0].text().then(t => {
  const o = JSON.parse(t);
  if (o.format !== 'routepit_hard_collect_v1') return alert('Not a saved file of this form');
  if (!confirm('Replace what is on this page with the file?')) return;
  S = blank(); LISTS.forEach(k => S[k] = o[k] || []); save(); render();
});
render();
</script></body></html>
"""


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(hf.FORMS / "hard_collect.html"))
    a = ap.parse_args(argv)
    choices = {"domains": hf.DOMAINS, "recipients": hf.RECIPIENTS, "purposes": hf.PURPOSES}
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(TEMPLATE.replace("__CSS__", hf.CSS).replace("__CHOICES__", hf.embed(choices)), encoding="utf-8")
    print("wrote", out)


if __name__ == "__main__":
    main()
