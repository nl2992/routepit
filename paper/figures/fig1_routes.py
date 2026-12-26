"""Figure 1: one real SEC filing, five access routes, five availability windows, and what each system answers
at one cutoff (acceptance + 30 s). Labels come from the resolver over the hand-built reference contract
(practical regime), so the figure cannot drift from the code. Style: sketch.py, the shared process-figure kit."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from matplotlib.patches import Arc, Circle, Rectangle  # noqa: E402
from sketch import (GREY, HAND, INK, NAVY, RED, TEAL, answer, canvas, card, check_canvas,  # noqa: E402
                    cylinder, doc, frame, style, text, title)

from routepit.adapters.pilot import ASSUMPTIONS, contract_for  # noqa: E402
from routepit.resolution.resolver import resolve  # noqa: E402

style()
item = next(json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()
            if l.startswith('{"id": "sec_01_aapl"'))
c = contract_for(item)
acc = datetime.fromisoformat(item["record"]["acceptance_utc"])
cut = acc + timedelta(seconds=30)

ROUTES = [  # (route id, recipient, label, window text, segments as (x0, x1, kind))
    ("sec_website", "public", "sec.gov website", "typically 1\u20133 min; not guaranteed;\nno timestamp kept", [(1.0, 2.6, "typ"), (2.6, 6.2, "assume")]),
    ("sec_submissions_api", "public", "data.sec.gov API", "typically < 1 s;\nmay be longer at peak", [(1.0, 1.5, "typ"), (1.5, 6.2, "assume")]),
    ("sec_bulk_zip", "public", "nightly bulk ZIP", "republished ~03:00 ET\nthe next night", [(7.0, 8.0, "assume"), (7.18, 7.32, "typ")]),
    ("sec_pds", "subscriber", "PDS feed\n(subscribers)", "after the website;\nno published timing", [(1.6, 9.8, "unknown")]),
    ("local_store", "internal_system", "our local store", "exact: when we\nfetched it", [(9.3, 9.3, "exact")]),
]
W, H = 63.0, 23.0
fig, ax = canvas(H, W)
frame(ax, 0.2, 3.9, 45.0, 18.9, NAVY, "#F1F6FC")
frame(ax, 45.5, 3.9, 17.3, 18.9, RED, "#FDF4F3")
title(ax, 22.7, 21.7, "(a) One filing, five routes", fs=8.6)
title(ax, 54.15, 21.7, "(b) Answer at cutoff", fs=8.6)
title(ax, 1.2, 20.2, "Apple 10-K filing", c=GREY, fs=7.4, ha="left")
title(ax, 49.9, 20.2, "RoutePIT", c=NAVY, fs=7.4)
title(ax, 57.5, 20.2, "scalar gate", c=RED, fs=7.4)

# time axis (symbolic, not to scale)
x0, x1, AX = 13.0, 44.6, 7.1


def tx(u):  # u in 0..10 symbolic units -> x
    return x0 + (x1 - x0) * u / 10


ax.plot([tx(0.4), tx(10)], [AX, AX], color=GREY, lw=1.0, zorder=3)
for u, lab in [(1.0, "acceptance\n08:05:15 ET"), (2.6, "+3 min"), (6.2, "+24 h"), (6.95, "02:00"), (8.05, "06:00"),
               (9.3, "Dec 17\n(fetched)")]:
    ax.plot([tx(u)] * 2, [AX - 0.2, AX + 0.2], color=GREY, lw=1.0, zorder=3)
    text(ax, tx(u) + (0.45 if lab == "+24 h" else 0), AX - 0.4, lab, c=GREY, va="top",
         ha="right" if lab == "+24 h" else "center")
bx = tx(4.4)  # axis break between +3 min and +24 h
ax.add_patch(Rectangle((bx - 0.3, AX - 0.2), 0.6, 0.4, fc="#F1F6FC", ec="none", zorder=3.5))
for dx in (-0.3, 0.3):
    ax.plot([bx + dx - 0.22, bx + dx + 0.22], [AX - 0.38, AX + 0.38], color=GREY, lw=1.0, zorder=3.6)
text(ax, tx(0.4) - 0.4, AX, "time (not to scale)", c=GREY, style="italic", ha="right")
ax.plot([tx(1.2)] * 2, [AX, 19.6], color=RED, lw=1.2, ls=(0, (3, 2)), zorder=3)
text(ax, tx(1.2) + 0.35, AX + 0.65, "cutoff: +30 s", c=RED, ha="left", fontweight="bold")

SEG = {"typ": dict(fc="#B9D3EE", ec=NAVY), "assume": dict(fc="white", ec=NAVY, hatch="////", ls=(0, (3, 2))),
       "unknown": dict(fc="white", ec=NAVY, hatch="....", ls=(0, (3, 2)))}


def glyph(rid, gx, gy):
    """Small route glyph centred at (gx, gy)."""
    if rid == "local_store":
        cylinder(ax, gx - 0.8, gy - 0.9, 1.6, 1.8, TEAL, "#E3F1F2", lid=0.5, z=4)
    elif rid == "sec_pds":  # feed: mast with radio arcs
        ax.plot([gx - 0.45, gx, gx + 0.45], [gy - 0.9, gy + 0.3, gy - 0.9], color=TEAL, lw=1.0, zorder=5)
        ax.add_patch(Circle((gx, gy + 0.35), 0.2, fc=TEAL, ec=TEAL, zorder=5))
        for r in (1.1, 1.8):
            for a0 in (-40, 140):
                ax.add_patch(Arc((gx, gy + 0.35), r, r, theta1=a0, theta2=a0 + 80, ec=TEAL, lw=0.9, zorder=5))
    else:
        zipped = rid == "sec_bulk_zip"
        doc(ax, gx - 0.7, gy - 0.9, 1.4, 1.8, c=TEAL, lines=0 if zipped else 3, z=5)
        if zipped:  # zipper teeth
            for i in range(4):
                ax.add_patch(Rectangle((gx - 0.3 + 0.25 * (i % 2), gy - 0.65 + 0.3 * i), 0.25, 0.22, fc=TEAL,
                                       ec="none", zorder=6))


scalar = "AVAILABLE" if cut >= acc else "UNAVAILABLE"
for k, (rid, recip, lab, wtxt, segs) in enumerate(ROUTES):
    y = 18.4 - 2.3 * k
    card(ax, 0.9, y - 1.05, 11.4, 2.1, fc="white", ec=INK, lw=0.8, r=0.5)
    glyph(rid, 2.6, y)
    text(ax, 8.2 if "\n" in lab else 8.0, y, lab, linespacing=1.15)
    yb = y - 0.45
    ax.plot([tx(0.4), tx(10)], [yb] * 2, color="#BBBBBB", lw=0.6, zorder=1)
    for a, b, kind in segs:
        if kind == "exact":
            ax.plot(tx(a), yb, marker="D", ms=5, color=NAVY, zorder=5)
            continue
        ax.add_patch(Rectangle((tx(a), yb - 0.4), max(tx(b) - tx(a), 0.25), 0.8, lw=0.8, zorder=4, **SEG[kind]))
    text(ax, tx(1.2) + 0.5, y + 0.55, wtxt.replace("\n", " "), c=GREY, ha="left", style="italic")
    lab_rp = resolve(c, rid, recip, "research_backtest", cut, ASSUMPTIONS.get(rid))
    answer(ax, 45.9, y - 0.95, 8.0, 1.9, lab_rp.lower(), fs=7.0)
    answer(ax, 54.2, y - 0.95, 6.6, 1.9, scalar.lower(), fs=7.0)
    if scalar == "AVAILABLE" and lab_rp != "AVAILABLE":  # the gate certifies what the documentation does not guarantee
        text(ax, 61.8, y, "\u00d7", fs=9.0, c=RED, fontweight="bold", z=9)

title(ax, 54.15, 6.0, "the gate says AVAILABLE\non all five", c=RED, fs=7.8, linespacing=1.35)

# takeaway banner with the legend at its right end
card(ax, 0.2, 0.2, 62.6, 3.3, fc="#DCEBFA", ec=NAVY, r=0.8, dashed=True, z=1)
title(ax, 17.0, 2.5, "One stamp admits all five routes at +30 s", c=NAVY, fs=8.6)
text(ax, 17.0, 1.05, "RoutePIT: one window per route, read from documentation", c=NAVY, fontfamily=HAND)
for lx, ly, kind, lab in [(35.0, 2.5, "typ", "documented window"), (35.0, 1.05, "assume", "named assumption"),
                          (49.0, 2.5, "unknown", "no published timing")]:
    ax.add_patch(Rectangle((lx, ly - 0.35), 1.7, 0.7, lw=0.8, zorder=4, **SEG[kind]))
    text(ax, lx + 2.3, ly, lab, ha="left")
text(ax, 49.85, 1.05, "\u00d7", fs=9.0, c=RED, fontweight="bold")
text(ax, 51.3, 1.05, "false-safe call", ha="left")

check_canvas(fig, ax, W, H)
for ext in ("pdf", "png"):
    fig.savefig(HERE / f"fig1_routes.{ext}", bbox_inches="tight", pad_inches=0, dpi=300, facecolor="white")
print("saved", HERE / "fig1_routes.pdf")
