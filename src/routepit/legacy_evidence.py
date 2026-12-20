"""Evidence references for the legacy (v0/v1) compilers, runners and hand-contract builders (ROADMAP_V3 09b).

Replaces the former placeholder hash of 64 zeros with the SHA-256 of the stored snapshot of the cited document and,
when the quoted span is found in it, its character offsets (routepit.v2.evidence.DocStore.locate). Default snapshots:
data/raw_documents and the plain-text documents of the synthetic splits. Runners for evaluation-only documentation
register their own store with register_store(), so system code here never names it (the evaluation-split guard test). A document id with no stored snapshot keeps the
zero hash, which therefore now means "no snapshot" rather than "not computed". Evidence never enters legacy
resolution, so no answer depends on these fields."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from routepit.v2.evidence import DocStore

ROOT = Path(__file__).resolve().parents[2]
ZERO = "0" * 64


_EXTRA: list = []


def register_store(store: DocStore) -> None:
    """Add a document store (e.g. an evaluation split's snapshots) for evidence lookup."""
    _EXTRA.append(store)


def _stores() -> tuple:
    return _defaults() + tuple(_EXTRA)


@lru_cache(maxsize=1)
def _defaults() -> tuple:
    out = []
    p = ROOT / "data" / "raw_documents" / "manifest.jsonl"
    if p.exists():
        out.append(DocStore(p, ROOT))
    texts = {}
    for split in ("perturb", "perturb2", "modality"):
        for f in sorted((ROOT / "benchmarks" / split / "docs").glob("*.txt")):
            texts[f.stem] = f.read_text(encoding="utf-8")
    out.append(DocStore.from_texts(texts))
    return tuple(out)


def _find(doc_id: str):
    for st in _stores():
        d = st.get(doc_id)
        if d is not None:
            return st, d
    return None, None


def evidence(doc_id: str, span: str | None, limit: int = 300) -> list[dict]:
    """EvidenceRef list for a cited span of a document."""
    span = (span or "llm").strip() or "llm"
    st, d = _find(doc_id)
    if d is None:
        return [{"doc_id": doc_id, "doc_sha256": ZERO, "span": span[:limit]}]
    loc = st.locate(span, [doc_id])
    if loc is not None:
        return [{**loc, "span": loc["span"][:limit] or span[:limit]}]
    return [{"doc_id": doc_id, "doc_sha256": d.sha256, "span": span[:limit]}]
