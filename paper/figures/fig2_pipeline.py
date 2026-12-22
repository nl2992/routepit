"""Figure 2: the RoutePIT process. Documentation snapshot -> LLM compiler (once per route and document version)
-> typed contract -> deterministic verifier -> strong-Kleene resolver -> three answers at any decision time.
The contract text is the deepseek-flash USDA WASDE contract of Appendix app:contract (field names verbatim, quotes
shortened). Style: figstyle (figures4papers schematic house style: pastel fills, same-hue edges, coloured titles,
block arrows, dashed loops for side signals)."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from figstyle import PALETTE, TINTS, apply_style, block_arrow, box, canvas, line_arrow, save  # noqa: E402

apply_style(font_size=7)
INK, GREY, RED = PALETTE["ink"], PALETTE["grey_dark"], PALETTE["red_strong"]
Y0, BH, GAP, TS = 0.25, 3.25, 0.75, 7      # box bottom, box height, gap between boxes, title size
YM = Y0 + BH / 2

STAGES = [("doc", 3.6, "grey"), ("comp", 3.8, "violet"), ("con", 5.3, "blue"),
          ("ver", 4.1, "teal"), ("res", 4.3, "blue"), ("ans", 2.9, None)]
X, x = {}, 0.1
for k, w, _ in STAGES:
    X[k] = (x, w)
    x += w + GAP
W, H = x - GAP + 0.1, 4.9
fig, ax = canvas(W, H, figsize=(6.3, 6.3 * H / W))


def txt(x, y, s, size=6.2, **kw):
    kw.setdefault("color", INK)
    kw.setdefault("linespacing", 1.2)
    ax.text(x, y, s, fontsize=size, va="top", **kw)


def stage(k, title):
    x0, w = X[k]
    tint = dict((a, c) for a, _, c in STAGES)[k]
    box(ax, x0, Y0, w, BH, tint=tint, title=title, fontsize=TS)
    return x0 + 0.15, Y0 + BH - 0.15


def arrow_into(k, tint):
    x0, _ = X[k]
    block_arrow(ax, x0 - GAP + 0.08, YM, x0 - 0.06, YM, tint=tint)


def mid(k):
    return X[k][0] + X[k][1] / 2


tx, ty = stage("doc", "Documentation")
txt(tx, ty, "hashed snapshot", color=GREY)
txt(tx, ty - 0.6, "\u201c...released\nsimultaneously to\nall end-users, and\nnot prematurely\nto any one\u201d", size=6.2, style="italic")

arrow_into("comp", "violet")
tx, ty = stage("comp", "Compiler")
txt(tx, ty, "LLM", color=TINTS["violet"][2], style="italic")
txt(tx, ty - 0.6, "one prompt per\nroute: modality,\nthen policies,\nthen validation,\neach with a quote")

arrow_into("con", "blue")
tx, ty = stage("con", "Contract")
txt(tx, ty, "possession:\n  modality: date_only\n  at: anchor_day\npolicies:\n - effect: prohibit\n   purposes: [publication]\n   active_until: release",
    size=5.8, family="monospace", linespacing=1.17)

arrow_into("ver", "teal")
tx, ty = stage("ver", "Verifier")
txt(tx, ty, "code, no model", color=TINTS["teal"][2], style="italic")
txt(tx, ty - 0.6, "quote found?\nguarantee wording?\nscope wording?\nexpression valid?\n\u2192 reject or repair")

arrow_into("res", "blue")
tx, ty = stage("res", "Resolver")
txt(tx, ty, "route, recipient,\npurpose, time t", size=6.0)
xr = X["res"][0]
for i, (lab, t) in enumerate([("A  access", "green"), ("P  permission", "yellow"), ("V  validation", "violet")]):
    y = 1.85 - i * 0.55
    box(ax, xr + 0.15, y, 2.2, 0.42, lab, tint=t, fontsize=5.8, round_=0.06, align="left")
    line_arrow(ax, xr + 2.37, y + 0.21, xr + 2.85, 1.36, lw=0.8)
box(ax, xr + 2.85, 1.11, 0.62, 0.5, "U", tint="blue", fontsize=7, round_=0.06)
ax.text(mid("res"), 0.47, r"U = A $\wedge$ P $\wedge$ V", ha="center", va="center", fontsize=6.0, color=INK)

xa, wa = X["ans"]
block_arrow(ax, xa - GAP + 0.08, YM, xa - 0.06, YM, tint="blue")
for i, (lab, t) in enumerate([("AVAILABLE", "green"), ("UNRESOLVED", "yellow"), ("UNAVAILABLE", "red")]):
    box(ax, xa, 2.75 - i * 0.75, wa, 0.55, lab, tint=t, fontsize=5.6, round_=0.08)
ax.text(xa + wa / 2, 0.62, "at any\ndecision time", ha="center", va="center", fontsize=5.8, style="italic", color=GREY, linespacing=1.15)


def loop(a, b, label, color, label_color):
    yl, yt = H - 0.2, Y0 + BH + 0.5
    line_arrow(ax, a, yt, a, yl, color=color, dashed=True, style="-", lw=1.0)
    line_arrow(ax, a, yl, b, yl, color=color, dashed=True, style="-", lw=1.0)
    line_arrow(ax, b, yl, b, yt, color=color, dashed=True, lw=1.0)
    ax.text((a + b) / 2, yl + 0.05, label, ha="center", va="bottom", fontsize=6.2, style="italic", color=label_color)


loop(mid("doc"), mid("comp"), "document changes: recompile", RED, RED)
loop(mid("ver"), mid("res"), "verified contract reused for every question", TINTS["blue"][1], TINTS["blue"][2])

fig.canvas.draw()
r = fig.canvas.get_renderer()
inv = ax.transData.inverted()
for tt in ax.texts:
    (bx0, by0), (bx1, by1) = inv.transform(tt.get_window_extent(r).get_points())
    for k, (x0, w) in X.items():
        if x0 - 0.05 < bx0 < x0 + w and by1 < Y0 + BH + 0.05 and bx1 > x0 + w - 0.05:
            print("OVERFLOW", k, repr(tt.get_text()[:30]), round(bx1 - (x0 + w), 2))
save(fig, HERE / "fig2_pipeline")
print("wrote", HERE / "fig2_pipeline.pdf")
