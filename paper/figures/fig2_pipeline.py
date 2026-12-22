"""Figure 2: the RoutePIT method as a two-level solution overview (figure-maker, roles/solution-overview.md,
paradigm C: offline above, online below), drawn in the figures4papers schematic style (ImmunoStruct / RNAGenScape:
pastel fills with same-hue edges, coloured stage titles, light block arrows, a dashed loop for the side signal,
tinted background lanes instead of divider lines).

Top lane, once per route and document version: documentation snapshot -> compiler (the only LLM call) -> contract
-> deterministic verifier. Bottom lane, every question: question -> resolver (A, P, V combined into U) -> answer.
The contract text is the deepseek-flash USDA WASDE contract of Appendix app:contract (field names verbatim).
Stage titles match the Method paragraph headings (Compiler, Contracts, Verifier, Resolver).
Drawn at the final width (textwidth = 6.3 in); body text 7-7.5 pt, titles 8.5 pt."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from figstyle import PALETTE, TINTS, apply_style, block_arrow, box, canvas, line_arrow, save  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

apply_style(font_size=7.5)
W, H = 6.3, 2.44                      # data units are inches
fig, ax = canvas(W, H, figsize=(W, H))
INK, GREY, RED = PALETTE["ink"], PALETTE["grey_dark"], PALETTE["red_strong"]
BODY, MONO_SZ, TITLE = 7.5, 6.8, 8.0  # box() draws titles at fontsize + 0.5
BLUE_T = TINTS["blue"][2]


def txt(x, y, s, size=BODY, **kw):
    kw.setdefault("color", INK)
    kw.setdefault("linespacing", 1.18)
    ax.text(x, y, s, fontsize=size, va="top", **kw)


def lane(y0, h, label):
    ax.add_patch(FancyBboxPatch((0.02, y0), W - 0.04, h, boxstyle="round,pad=0,rounding_size=0.06",
                                fc="#f4f4f4", ec="none", zorder=0))
    ax.text(0.13, y0 + h / 2, label, rotation=90, ha="center", va="center", fontsize=7, style="italic",
            color=GREY, linespacing=1.1)


L2, L2H = 0.02, 0.94                  # online lane
L1, L1H = L2 + L2H + 0.10, 1.16       # offline lane
YC = L1 - 0.05                        # connector height between lanes
lane(L1, L1H, "once per route\nand document version")
lane(L2, L2H, "every question,\ncode only")

# ---- offline lane: documentation -> compiler -> contract -> verifier
BY, BH = L1 + 0.08, 0.86
YM = BY + BH / 2
X = {"doc": (0.32, 1.13), "comp": (1.67, 1.08), "con": (2.97, 1.62), "ver": (4.81, 1.44)}


def stage(k, title, tint):
    x0, w = X[k]
    box(ax, x0, BY, w, BH, tint=tint, title=title, fontsize=TITLE)
    return x0 + 0.06, BY + BH - 0.05


def gap_arrow(a, b, tint):
    block_arrow(ax, X[a][0] + X[a][1] + 0.03, YM, X[b][0] - 0.03, YM, tint=tint, width=0.07, head=0.15, head_len=0.08)


tx, ty = stage("doc", "Documentation", "grey")
txt(tx, ty, "hashed snapshot", color=GREY, size=7)
txt(tx, ty - 0.15, "\u201c...released\nsimultaneously to\nall end-users, and\nnot prematurely\nto any one\u201d", size=7, style="italic")

gap_arrow("doc", "comp", "violet")
tx, ty = stage("comp", "Compiler", "violet")
txt(tx, ty, "LLM", color=TINTS["violet"][2], style="italic", size=7)
txt(tx, ty - 0.15, "one prompt per\nroute: modality,\npolicies, then\nvalidation, each\nwith a quote")

gap_arrow("comp", "con", "blue")
tx, ty = stage("con", "Contract", "blue")
txt(tx, ty + 0.01, "possession:\n  modality: date_only\n  at: anchor_day\npolicies:\n - effect: prohibit\n   purposes: [publication]\n   active_until: release",
    size=MONO_SZ, family="monospace", linespacing=1.13)

gap_arrow("con", "ver", "teal")
tx, ty = stage("ver", "Verifier", "teal")
txt(tx, ty, "code, no model", color=TINTS["teal"][2], style="italic", size=7)
txt(tx, ty - 0.15, "quote found?\nguarantee wording?\nscope wording?\nexpression valid?\n\u2192 reject or repair")

# recompile loop above the offline lane
ytop = L1 + L1H + 0.17
xa, xb = X["doc"][0] + X["doc"][1] / 2, X["comp"][0] + X["comp"][1] / 2
yl = L1 + L1H + 0.01
for (x0, y0, x1, y1, st) in [(xa, yl, xa, ytop, "-"), (xa, ytop, xb, ytop, "-"), (xb, ytop, xb, yl, "-|>")]:
    line_arrow(ax, x0, y0, x1, y1, color=RED, dashed=True, style=st, lw=0.9)
ax.text((xa + xb) / 2, ytop + 0.03, "document changes: recompile", ha="center", va="bottom", fontsize=7, style="italic", color=RED)

# ---- online lane: question -> resolver -> answer
QY, QH = L2 + 0.06, 0.70
QM = QY + QH / 2
box(ax, 0.32, QY, 1.30, QH, "route, recipient,\npurpose,\ndecision time t", tint="grey", title="Question", fontsize=TITLE)
block_arrow(ax, 1.65, QM, 1.98, QM, tint="blue", width=0.07, head=0.15, head_len=0.08)
RX, RW = 2.01, 2.55
box(ax, RX, QY, RW, QH, tint="blue", title="Resolver", fontsize=TITLE)
for i, (lab, t) in enumerate([("A  access", "green"), ("P  permission", "yellow"), ("V  validation", "violet")]):
    y = QY + QH - 0.24 - i * 0.22
    box(ax, RX + 0.08, y, 1.05, 0.2, lab, tint=t, fontsize=7, round_=0.03, align="left", lw=1.0)
    line_arrow(ax, RX + 1.14, y + 0.1, RX + 1.36, QM, lw=0.8)
box(ax, RX + 1.37, QM - 0.13, 0.26, 0.26, "U", tint="blue", fontsize=8, round_=0.03, lw=1.0)
ax.text(RX + 1.72, QM, "U = A $\\wedge$ P $\\wedge$ V\nstrong Kleene", ha="left", va="center", fontsize=7, color=INK, linespacing=1.25)

block_arrow(ax, RX + RW + 0.03, QM, 4.85, QM, tint="blue", width=0.07, head=0.15, head_len=0.08)
AX, AW = 4.88, 1.37
for i, (lab, t) in enumerate([("available", "green"), ("unresolved", "yellow"), ("unavailable", "red")]):
    box(ax, AX, QY + QH - 0.22 - i * 0.25, AW, 0.20, lab, tint=t, fontsize=7, round_=0.04, lw=1.0)

# verified contract feeds every question
vx = X["ver"][0] + X["ver"][1] / 2
line_arrow(ax, vx, BY - 0.02, vx, YC, color=TINTS["blue"][1], style="-", lw=1.1)
line_arrow(ax, vx, YC, RX + RW - 0.35, YC, color=TINTS["blue"][1], style="-", lw=1.1)
line_arrow(ax, RX + RW - 0.35, YC, RX + RW - 0.35, QY + QH + 0.02, color=TINTS["blue"][1], lw=1.1)
ax.text(RX + RW - 0.30, YC - 0.02, "verified contract, reused", ha="left", va="top", fontsize=7, style="italic", color=BLUE_T)

# fit check: no text may cross the right or bottom edge of its box
fig.canvas.draw()
r = fig.canvas.get_renderer()
inv = ax.transData.inverted()
for tt in ax.texts:
    (bx0, by0), (bx1, by1) = inv.transform(tt.get_window_extent(r).get_points())
    for k, (x0, w) in X.items():
        inside = x0 - 0.02 < bx0 < x0 + w and BY < by1 <= BY + BH + 0.01
        if inside and bx1 > x0 + w - 0.03:
            print("OVERFLOW-RIGHT", k, repr(tt.get_text()[:30]), round(bx1 - (x0 + w), 3))
        if inside and by0 < BY + 0.02:
            print("OVERFLOW-BOTTOM", k, repr(tt.get_text()[:30]), round(BY - by0, 3))
save(fig, HERE / "fig2_pipeline")
print("wrote", HERE / "fig2_pipeline.pdf")
