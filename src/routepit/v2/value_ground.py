"""Value-grounding layer vg1 (ROADMAP_V4 P1.1, RP1 Layer 2; declared D-075). Deterministic; no LLM judge.

Applied after a frozen verifier mode (routepit.v2.verify, unchanged). For the queried route's possession claim it
checks that the evidence span exists and mentions the claim's values:
  missing_evidence     claim with modality other than none and no evidence span
  ungrounded_time      a bound's local clock time is not mentioned in the span (midnight bounds are date-level: skipped)
  ungrounded_duration  an offset's duration is not mentioned in the span
Any finding turns the claim into modality none (access UNKNOWN), never into something more permissive.
Calendar relations (previous business day etc.) and dates are not checked here."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from routepit.v2.contract_v2 import ContractV2

VERSION = "vg1"
WORDS = {w: k for k, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                                    "sixteen seventeen eighteen nineteen twenty".split())}
WORDS.update({"thirty": 30, "forty-five": 45, "forty five": 45, "half an": 0.5, "an": 1, "a": 1})
_T = re.compile(r"\b(\d{1,2})(?:[:.](\d{2}))?\s*(a\.?\s?m\.?|p\.?\s?m\.?)?(?![\d])", re.I)
_D = re.compile(r"\b(\d+(?:\.\d+)?|" + "|".join(sorted(map(re.escape, WORDS), key=len, reverse=True)) +
                r")[\s-]*(business[\s-]+days?|working[\s-]+days?|minutes?|mins?|hours?|hrs?|days?)\b", re.I)


@dataclass
class VGFinding:
    cls: str
    path: str
    detail: str = ""


@dataclass
class VGReport:
    findings: list[VGFinding] = field(default_factory=list)
    contract: Optional[ContractV2] = None


def time_mentions(span: str) -> set[int]:
    """Minutes of day mentioned in the span; a 12-hour time without am/pm yields both halves."""
    out = set()
    s = span.lower()
    if "noon" in s or "midday" in s:
        out.add(720)
    if "midnight" in s:
        out.add(0)
    for m in _T.finditer(span):
        h, mm, ap = int(m.group(1)), int(m.group(2) or 0), (m.group(3) or "").lower().replace(".", "").replace(" ", "")
        if m.group(2) is None and not ap:
            continue  # a bare number is not a time
        if h > 23 or mm > 59:
            continue
        if ap:
            if h > 12:
                continue
            h = h % 12 + (12 if ap.startswith("p") else 0)
            out.add(h * 60 + mm)
        else:
            out.add(h * 60 + mm)
            if h < 12:
                out.add((h + 12) * 60 + mm)
            elif h == 12:
                out.add(mm)
    return out


def duration_mentions(span: str) -> set[float]:
    """Durations mentioned in the span, in minutes (business/working days counted as days)."""
    out = set()
    for m in _D.finditer(span):
        n = m.group(1).lower()
        v = WORDS.get(n)
        v = float(n) if v is None else float(v)
        u = m.group(2).lower()
        out.add(v * (1 if u.startswith("min") else 60 if u.startswith(("hour", "hr")) else 1440))
    return out


def _local_minute(t: datetime, tz: str) -> int:
    lt = t.astimezone(ZoneInfo(tz))
    m = lt.hour * 60 + lt.minute + (1 if lt.second >= 30 else 0)
    return m % 1440


def check_claim(tc: dict, tz: str, path: str, meta_times: Optional[set] = None) -> list[VGFinding]:
    if tc.get("modality") in (None, "none"):
        return []
    evs = tc.get("evidence") or []
    if not evs:
        return [VGFinding("missing_evidence", path)]
    span = " ".join(e["span"] if isinstance(e, dict) else e.span for e in evs)
    times, durs = None, None
    out = []
    for k in ("lower", "upper", "at"):
        v = tc.get(k)
        need_t = []
        if isinstance(v, datetime):
            m = _local_minute(v, tz)
            if m != 0:
                need_t.append(m)
        elif isinstance(v, dict):
            op = v.get("op")
            if op == "clock":
                need_t.append(_hm(v.get("time")))
            elif op in ("daily", "weekly", "monthly"):
                need_t += [_hm(v.get("start")), _hm(v.get("end"))]
            elif op == "offset" and v.get("minutes") not in (None, 0):
                durs = duration_mentions(span) if durs is None else durs
                mins = abs(float(v["minutes"]))
                if not any(abs(mins - d) < 0.5 for d in durs):
                    out.append(VGFinding("ungrounded_duration", f"{path}.{k}", f"{mins:g} min"))
        for m in need_t:
            if m is None:
                continue
            times = time_mentions(span) if times is None else times
            if m not in times and m not in (meta_times or set()):
                out.append(VGFinding("ungrounded_time", f"{path}.{k}", f"{m // 60:02d}:{m % 60:02d}"))
    return out


def _hm(s) -> Optional[int]:
    try:
        h, m = str(s).split(":")
        return (int(h) * 60 + int(m)) % 1440 or None  # midnight = date-level
    except (ValueError, AttributeError):
        return None


def ground(c: ContractV2, route_id: str, tz: str, metadata: Optional[str] = None) -> VGReport:
    """vg1 on the possession claim of route_id. Returns findings and the (possibly downgraded) contract.
    metadata (vg1.1, D-077, post-hoc): text the compiler was shown (route / anchor descriptions); a time equal to the
    anchor's local time or mentioned in that text counts as grounded. None = vg1 unchanged."""
    d = c.model_dump(mode="python")
    rep = VGReport()
    meta = None
    if metadata is not None:
        meta = time_mentions(metadata)
        if c.anchor is not None:
            meta.add(_local_minute(c.anchor, tz))
    for ri, r in enumerate(d["routes"]):
        if r["route_id"] != route_id:
            continue
        path = f"routes[{ri}].possession"
        f = check_claim(r["possession"], tz, path, meta)
        if f:
            rep.findings += f
            r["possession"] = {"modality": "none", "unknown_reason": f"{VERSION if meta is None else VERSION + '.1'}: value not grounded",
                               "evidence": r["possession"].get("evidence", [])}
    rep.contract = ContractV2.model_validate(d)
    return rep
