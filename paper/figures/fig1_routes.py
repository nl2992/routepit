"""Figure 1: one real SEC filing, five access routes, five availability windows, and what each system answers
at one cutoff (acceptance + 30 s). Labels come from the resolver over the hand-built reference contract
(practical regime), so the figure cannot drift from the code. Style: figstyle (figures4papers house style)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
from figstyle import PALETTE, TINTS, apply_style, banner, box, canvas, panel_letter, save  # noqa: E402

from routepit.adapters.pilot import ASSUMPTIONS, contract_for  # noqa: E402
from routepit.resolution.resolver import resolve  # noqa: E402

apply_style(font_size=9)
item = next(json.loads(l) for l in (ROOT / "benchmarks/pilot/cases.jsonl").read_text(encoding="utf-8").splitlines()
            if l.startswith('{"id": "sec_01_aapl"'))
c = contract_for(item)
acc = datetime.fromisoformat(item["record"]["acceptance_utc"])
cut = acc + timedelta(seconds=30)

ROUTES = [  # (route id, recipient, label, window text, segments as (x0, x1, kind))
    ("sec_website", "public", "sec.gov\nwebsite", "typically 1-3 min; not guaranteed;\nno timestamp kept", [(1.0, 2.6, "typ"), (2.6, 6.2, "assume")]),
    ("sec_submissions_api", "public", "data.sec.gov\nAPI", "typically < 1 s;\nmay be longer at peak", [(1.0, 1.5, "typ"), (1.5, 6.2, "assume")]),
    ("sec_bulk_zip", "public", "nightly\nbulk ZIP", "republished ~03:00 ET\nthe next night", [(7.0, 8.0, "assume"), (7.18, 7.32, "typ")]),
    ("sec_pds", "subscriber", "PDS feed\n(subscribers)", "after the website;\nno timing published", [(1.6, 9.8, "unknown")]),
    ("local_store", "internal_system", "our local\nstore", "exact: when we\nfetched it", [(9.3, 9.3, "exact")]),
]
COL = {"AVAILABLE": "green", "UNAVAILABLE": "red", "UNRESOLVED": "yellow"}

W, H = 16.0, 6.6
fig, ax = canvas(W, H, figsize=(6.0, 6.0 * H / W))  # drawn near print width so type prints near its nominal size
from matplotlib.patches import FancyBboxPatch  # noqa: E402


def strip(x, y, w, h, parts, fc):
    """Borderless header strip (VIGIL teaser): pastel fill, mixed-weight text given as (text, weight, colour) parts."""
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.12", fc=fc, ec="none", zorder=1))
    fig.canvas.draw()
    r, inv = fig.canvas.get_renderer(), ax.transData.inverted()
    widths = []
    for s_, wt, col in parts:
        tt = ax.text(0, 0, s_, fontsize=7.6, weight=wt)
        bb = inv.transform(tt.get_window_extent(r).get_points())
        widths.append(bb[1][0] - bb[0][0])
        tt.remove()
    cx = x + (w - sum(widths)) / 2
    for (s_, wt, col), wd in zip(parts, widths):
        ax.text(cx, y + h / 2, s_, fontsize=7.6, weight=wt, color=col, va="center", ha="left", zorder=2)
        cx += wd


INK_ = PALETTE["ink"]
BLUE_ = PALETTE["blue_main"]
strip(0.2, 5.75, 13.6, 0.62, [("RoutePIT:", "bold", BLUE_), (" one window per route, read from documentation", "normal", BLUE_)], "#DCE9F5")
ax.add_patch(FancyBboxPatch((13.95, 5.75), 1.9, 0.62, boxstyle="round,pad=0,rounding_size=0.12", fc="#EBEBEB", ec="none", zorder=1))
ax.text(14.9, 6.06, "Status quo:\none stamp", ha="center", va="center", fontsize=7.4, weight="bold", color=INK_, linespacing=1.05)

# time axis (symbolic, not to scale)
x0, x1 = 3.0, 11.6
def tx(u):  # u in 0..10 symbolic units -> x
    return x0 + (x1 - x0) * u / 10
ax.plot([tx(0.4), tx(10)], [0.55, 0.55], color=PALETTE["grey_dark"], lw=1.0)
for u, lab in [(1.0, "acceptance\n08:05:15 ET"), (2.6, "+3 min"), (6.2, "+24 h"), (6.95, "02:00"), (8.05, "06:00"), (9.3, "Dec 17\n(fetched)")]:
    ax.plot([tx(u)] * 2, [0.5, 0.6], color=PALETTE["grey_dark"], lw=1.0)
    ax.text(tx(u) + (0.12 if lab == "+24 h" else 0), 0.42, lab, ha="right" if lab == "+24 h" else "center", va="top", fontsize=7.2, color=PALETTE["grey_dark"])
ax.text(tx(10), 0.62, "time (not to scale)", ha="right", va="bottom", fontsize=7.2, style="italic", color=PALETTE["grey_dark"])
ax.plot([tx(1.2)] * 2, [0.55, 5.2], color=PALETTE["red_strong"], lw=1.2, ls=(0, (3, 2)))
ax.text(tx(1.2) + 0.08, 0.66, "cutoff: +30 s", ha="left", va="bottom", fontsize=7.5, color=PALETTE["red_strong"], weight="bold")

ax.text(0.2, 5.35, "Apple 10-K filing", fontsize=7.5, weight="bold", color=PALETTE["ink"])
ax.text(13.9, 5.42, "answer at cutoff", ha="center", fontsize=7.5, weight="bold", color=PALETTE["ink"])
scalar = "AVAILABLE" if cut >= acc else "UNAVAILABLE"
for k, (rid, recip, lab, wtxt, segs) in enumerate(ROUTES):
    y = 4.45 - k * 0.85
    box(ax, 0.2, y - 0.03, 2.5, 0.70, lab, tint="grey", fontsize=7.6)
    ax.plot([tx(0.4), tx(10)], [y + 0.31] * 2, color=PALETTE["neutral"], lw=0.6, zorder=1)
    for a, b, kind in segs:
        if kind == "exact":
            ax.plot(tx(a), y + 0.31, marker="D", ms=5, color=TINTS["blue"][1], zorder=4)
            continue
        f, e, _ = TINTS["blue"]
        style = {"typ": dict(fc=f, ec=e, hatch=None, ls="-"), "assume": dict(fc="white", ec=e, hatch="////", ls=(0, (3, 2))),
                 "unknown": dict(fc="white", ec=TINTS["grey"][1], hatch="..", ls=(0, (3, 2)))}[kind]
        box(ax, tx(a), y + 0.16, max(tx(b) - tx(a), 0.06), 0.3, tint="blue", round_=0.05, lw=1.0, dashed=kind != "typ", fill=kind == "typ")
        if style["hatch"]:
            from matplotlib.patches import Rectangle
            ax.add_patch(Rectangle((tx(a), y + 0.16), tx(b) - tx(a), 0.3, fill=False, hatch=style["hatch"], ec=style["ec"], lw=0, alpha=0.5, zorder=2))
    ax.text(tx(10) + 0.05, y + 0.31, "", fontsize=6)
    lab_rp = resolve(c, rid, recip, "research_backtest", cut, ASSUMPTIONS.get(rid))
    box(ax, 11.95, y + 0.06, 1.9, 0.5, lab_rp, tint=COL[lab_rp], fontsize=6.8, weight="bold")
    box(ax, 13.95, y + 0.06, 1.9, 0.5, "", tint="red")
    ax.text(14.75, y + 0.31, scalar, ha="center", va="center", fontsize=6.8, color=PALETTE["ink"], zorder=6)
    if scalar == "AVAILABLE" and lab_rp != "AVAILABLE":  # the gate certifies what the documentation does not guarantee
        ax.text(15.62, y + 0.27, r"$\times$", ha="center", va="center", fontsize=9, weight="bold", color=TINTS["red"][2], zorder=7)
    ax.text(tx(10.25), y + 0.31, "", fontsize=6)
    ax.text(tx(a if segs[0][2] != "exact" else 9.0) if False else tx(segs[-1][1]) + 0.08, y + 0.62, wtxt, fontsize=5.6, va="bottom", ha="left" if k != 4 else "right",
            color=PALETTE["grey_dark"]) if False else None
    ax.text(tx(1.2) + 0.12, y + 0.49, wtxt.replace("\n", " "), fontsize=7.7, va="bottom", ha="left", color=PALETTE["grey_dark"], style="italic")
ax.text(12.9, 5.12, "RoutePIT", ha="center", fontsize=7, weight="bold", color=TINTS["blue"][2])
ax.text(14.9, 5.12, "scalar gate", ha="center", fontsize=7, weight="bold", color=TINTS["red"][2])
ax.text(14.9, 0.84, r"$\times$ = false-safe call", ha="center", fontsize=7.2, style="italic", color=TINTS["red"][2])

# legend: one entry per bar style used above
from matplotlib.patches import Rectangle  # noqa: E402
lx = 11.95
for k, (yy, lab) in enumerate([(0.58, "documented window"), (0.33, "named assumption"), (0.08, "no timing published")]):
    st = {0: dict(fc=TINTS["blue"][0], ec=TINTS["blue"][1]), 1: dict(fc="white", ec=TINTS["blue"][1], hatch="////", ls=(0, (3, 2))),
          2: dict(fc="white", ec=TINTS["blue"][1], hatch="..", ls=(0, (3, 2)))}[k]
    ax.add_patch(Rectangle((lx, yy - 0.08), 0.35, 0.16, lw=0.8, zorder=4, **st))
    ax.text(lx + 0.45, yy, lab, fontsize=7.0, va="center")
panel_letter(ax, 0.0, 6.6, "")
save(fig, HERE / "fig1_routes")
print("saved", HERE / "fig1_routes.pdf")
