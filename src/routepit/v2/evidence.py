"""Evidence provenance and deterministic span checks for RoutePIT v2 (ROADMAP_V2 B4).

A DocStore is built from a snapshot manifest (path given by the caller; this module names no split). For a quoted
span it returns a real EvidenceRef: the document's SHA-256 (of the stored bytes), character offsets into the
normalised document text, and the exact text at those offsets. Three checks, all rule-based (no LLM judge):
  exists   - the quoted text is found in the stored document;
  supports - the span carries the kind of statement the compiled field claims (a time for a timing field, a guarantee
             word for a guaranteed bound, restriction wording for a policy);
  scope    - every purpose / recipient class a policy lists is mentioned or implied by its span; unsupported ones are
             reported so the verifier can narrow the policy instead of applying it to everything."""
from __future__ import annotations

import hashlib
import html
import json
import re
from dataclasses import dataclass
from pathlib import Path


def normalise(raw: str) -> str:
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S | re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def _fold(s: str) -> tuple[str, list[int]]:
    """Lower-case alphanumerics with single spaces, plus a map from folded index to original index."""
    out, idx, prev_space = [], [], True
    for k, ch in enumerate(s):
        if ch.isalnum():
            out.append(ch.lower()); idx.append(k); prev_space = False
        elif not prev_space:
            out.append(" "); idx.append(k); prev_space = True
    while out and out[-1] == " ":
        out.pop(); idx.pop()
    return "".join(out), idx


@dataclass
class Doc:
    doc_id: str
    sha256: str
    text: str


class DocStore:
    def __init__(self, manifest: str | Path, root: str | Path):
        self.root = Path(root)
        rows = [json.loads(l) for l in Path(manifest).read_text(encoding="utf-8").splitlines() if l.strip()]
        self.rows = {}
        for r in rows:  # latest successful snapshot per doc_id
            if r.get("path") and r.get("sha256"):
                self.rows[r["doc_id"]] = r
        self._cache: dict[str, Doc] = {}

    @classmethod
    def from_texts(cls, texts: dict[str, str]) -> "DocStore":
        """In-memory store for plain-text documents (synthetic sets); hash = SHA-256 of the UTF-8 text."""
        st = cls.__new__(cls)
        st.root, st.rows = Path("."), {}
        st._cache = {k: Doc(k, hashlib.sha256(v.encode("utf-8")).hexdigest(), normalise(v)) for k, v in texts.items()}
        return st

    def get(self, doc_id: str) -> Doc | None:
        if doc_id in self._cache:
            return self._cache[doc_id]
        r = self.rows.get(doc_id)
        if r is None or not (self.root / r["path"]).exists():
            return None
        b = (self.root / r["path"]).read_bytes()
        if hashlib.sha256(b).hexdigest() != r["sha256"]:
            raise ValueError(f"stored bytes of {doc_id} do not match the manifest hash")
        d = Doc(doc_id, r["sha256"], normalise(b.decode("utf-8", errors="ignore")))
        self._cache[doc_id] = d
        return d

    def locate(self, quote: str, doc_ids: list[str]) -> dict | None:
        """EvidenceRef dict for the first document containing the quote (exact, then case/punctuation-folded)."""
        q = (quote or "").strip()
        if len(q) < 4:
            return None
        fq, _ = _fold(q)
        for did in doc_ids:
            d = self.get(did)
            if d is None:
                continue
            k = d.text.find(q)
            if k >= 0:
                return {"doc_id": did, "doc_sha256": d.sha256, "span": q, "char_start": k, "char_end": k + len(q)}
            ft, idx = _fold(d.text)
            k = ft.find(fq) if fq else -1
            if k >= 0:
                s, e = idx[k], idx[k + len(fq) - 1] + 1
                return {"doc_id": did, "doc_sha256": d.sha256, "span": d.text[s:e], "char_start": s, "char_end": e}
        return None

    def exists(self, ev: dict) -> bool:
        d = self.get(ev.get("doc_id", ""))
        return (d is not None and ev.get("doc_sha256") == d.sha256 and ev.get("char_start") is not None
                and d.text[ev["char_start"]:ev["char_end"]] == ev.get("span"))


# ----------------------------------------------------------------------------------------- rule-based checks -------
TIME_RE = re.compile(r"\b(\d{1,2}[:.]\d{2}|\d{1,2}\s*(a\.?m\.?|p\.?m\.?)|noon|midnight|\d+\s*(minutes?|hours?|days?)|"
                     r"monday|tuesday|wednesday|thursday|friday|saturday|sunday|next (business |working )?day|nightly|daily|weekly)\b", re.I)
# Schedule wording ("is released at 12:00") is NOT a guarantee (LABEL_CHECK convention; temporal_ontology.md).
GUARANTEE_RE = re.compile(r"\b(guarantee[sd]?|will be (available|published|released|online)|no later than|by \d|at the latest|always|exactly|"
                          r"within (\d+|one|two|three|five|ten|fifteen|thirty|sixty)\b|no earlier and no later|no more than|"
                          r"between \d{1,2}([:.]\d{2})?\s*(a\.?m\.?|p\.?m\.?)? and \d|every\b.{0,80}\b(appears?|is (available|posted|online)) within|sharp\b|to the second\b)", re.I)
HEDGE_RE = re.compile(r"\b(typically|usually|routinely|approximately|about|around|generally|normally|aim to|expect(ed)?|may|in most cases|not always|"
                      r"cannot predict|cannot guarantee|can't guarantee|don't guarantee|do not guarantee|not guaranteed)\b", re.I)
LOWER_RE = re.compile(r"\b(no earlier than|not (be )?(released|disseminated|published|available) (before|until|prior to)|embargoed until|after)\b", re.I)
RESTRICT_RE = re.compile(r"\b(embargo|must not|may not|shall not|no \w+ (may|can) (appear|be)|not (be )?(permitted|allowed)|prohibit|no external|lockup|lock-up|strictly|confidential|until (the )?(official |public )?release)\b", re.I)

PURPOSE_CUES = {
    "publication": r"publi(sh|c(ation|ly)?)|communicat|disclos|media|press|broadcast|share|outside|external|tweet|post",
    "trading_decision": r"trad(e|ing)|market|transact|buy|sell|invest|financial advantage|deal",
    "internal_review": r"internal(ly)?|brief(ing)?|within (the|your) (organisation|organization|department)|prepare|advise ministers",
    "research_backtest": r"research|analy[sz]|any (use|purpose)|all (uses|purposes)",
}
RECIPIENT_CUES = {
    "authorised_prerelease": r"pre-?release|lock-?up|authori[sz]ed|accredited|privileged|in advance|ahead of|journalist|media|press|embargoed cop",
    "subscriber": r"subscri|feed|vendor|licen[cs]e",
    "public": r"public|website|anyone|everyone|general",
    "registered_api_user": r"api|key|register",
    "internal_system": r"internal|local",
}
DATE_RE = re.compile(r"\b(on|for) (the|each|its) .{0,40}\b(date|day)\b|\bdates? only\b", re.I)
BLANKET = re.compile(r"\b(any (use|purpose)|all (uses|purposes)|for any reason|in any way|whatsoever)\b", re.I)


def supports(field: str, span: str) -> bool:
    s = span or ""
    if field == "timing_value":
        return bool(TIME_RE.search(s))
    if field == "guaranteed_bound":
        return bool(GUARANTEE_RE.search(s)) and not HEDGE_RE.search(s)
    if field == "typical":
        return bool(HEDGE_RE.search(s)) or bool(TIME_RE.search(s))
    if field == "lower_bound":
        return bool(LOWER_RE.search(s))
    if field == "date_only":
        return bool(DATE_RE.search(s))
    if field == "restriction":
        return bool(RESTRICT_RE.search(s))
    raise KeyError(field)


def scope(purposes: list[str], recipients: list[str], span: str) -> dict:
    """Which listed purposes / recipients the span supports. A blanket phrase supports every purpose."""
    s = span or ""
    blanket = bool(BLANKET.search(s))
    ok_p = [p for p in purposes if blanket or re.search(PURPOSE_CUES.get(p, r"$^"), s, re.I)]
    any_r = any(re.search(c, s, re.I) for c in RECIPIENT_CUES.values())
    # a span that names no recipient class at all ('recipients may not ...') inherits the route's recipients
    ok_r = list(recipients) if not any_r else [r for r in recipients if re.search(RECIPIENT_CUES.get(r, r"$^"), s, re.I)]
    return {"blanket": blanket, "supported_purposes": ok_p, "unsupported_purposes": [p for p in purposes if p not in ok_p],
            "supported_recipients": ok_r, "unsupported_recipients": [r for r in recipients if r not in ok_r]}
