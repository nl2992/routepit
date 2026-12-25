"""Figure 2: the RoutePIT workflow, drawn after the figures4papers Miscellaneous schematics
(assets/ImmunoStruct_schematic.png, RNAGenScape_schematic.png, VIGIL_teaser.png): bold lowercase panel letters,
trapezoids for transform stages, pastel rounded boxes with same-hue edges for data, gradient block arrows, inputs
converging on one block, a thin stacked bar for the stored artifact, a dashed group box labelled underneath, a red
dashed italic side loop, a dashed legend box, and monospace chips for literal text.

a: compile once per route and document version. Route documentation and the typed semantics (modalities, scopes,
   validation, the four conventions) both feed the compiler (the only LLM call); its contract passes the checker
   (code) and is stored. A documentation change triggers recompilation.
b: every question is code only. The stored contract's A, P and V parts are evaluated at (route, recipient, purpose,
   t) and combined in strong Kleene logic. The same typed semantics can instead be given to a direct prompt
   (one LLM call per question; Section 7.2).
The contract text is the deepseek-flash USDA WASDE contract of Appendix app:contract (field names verbatim).
Drawn at the final width (textwidth = 6.3 in)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from figstyle import PALETTE, TINTS, apply_style, box, canvas, line_arrow, save  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, to_rgb  # noqa: E402
from matplotlib.patches import FancyArrow, FancyBboxPatch, Polygon  # noqa: E402

apply_style(font_size=7)
W, H = 6.3, 2.62
fig, ax = canvas(W, H, figsize=(W, H))
INK, GREY, RED = PALETTE["ink"], PALETTE["grey_dark"], PALETTE["red_strong"]
BODY, SMALL, MONO, TITLE, LETTER = 7.2, 6.8, 6.2, 8.2, 11


def t(x, y, s, size=BODY, va="center", ha="left", **kw):
    kw.setdefault("color", INK)
    kw.setdefault("linespacing", 1.2)
    return ax.text(x, y, s, fontsize=size, va=va, ha=ha, zorder=6, **kw)


def grad_arrow(x0, y0, x1, y1, tint, width=0.075, head=0.16, head_len=0.09):
    """Block arrow filled with a left-to-right gradient (light grey -> tint), dark same-hue edge (ImmunoStruct)."""
    f, e, _ = TINTS[tint]
    a = FancyArrow(x0, y0, x1 - x0, y1 - y0, width=width, head_width=head, head_length=head_len,
                   length_includes_head=True, fc="none", ec=e, lw=0.8, zorder=4)
    ax.add_patch(a)
    cmap = LinearSegmentedColormap.from_list("g", ["#F2F2F2", f, tuple(0.5 * np.array(to_rgb(f)) + 0.5 * np.array(to_rgb(e)))])
    xs, ys = sorted((x0, x1)), sorted((y0, y1))
    pad = head / 2
    horiz = abs(x1 - x0) >= abs(y1 - y0)
    g = np.linspace(0, 1, 256)
    img = g[None, :] if horiz else g[:, None]
    if (horiz and x1 < x0) or (not horiz and y1 > y0):
        img = img[:, ::-1] if horiz else img[::-1, :]
    im = ax.imshow(img, cmap=cmap, extent=(xs[0] - pad, xs[1] + pad, ys[0] - pad, ys[1] + pad), aspect="auto",
                   origin="lower", zorder=3, interpolation="bicubic")
    im.set_clip_path(a)


def trapezoid(x, y, w, h_left, h_right, tint, label, sub=None, title=None):
    """Transform stage: wide input side on the left, narrow output side on the right (RNAGenScape encoder)."""
    f, e, tc = TINTS[tint]
    yc = y
    pts = [(x, yc - h_left / 2), (x + w, yc - h_right / 2), (x + w, yc + h_right / 2), (x, yc + h_left / 2)]
    ax.add_patch(Polygon(pts, closed=True, fc=f, ec=e, lw=1.2, zorder=4))
    t(x + w * 0.45, yc + (0.05 if sub else 0), label, size=9.5, ha="center", style="italic", family="serif", color=tc)
    if sub:
        t(x + w * 0.45, yc - 0.12, sub, size=SMALL, ha="center", color=tc, style="italic")
    if title:
        t(x + w / 2, yc + h_left / 2 + 0.06, title, size=TITLE, ha="center", va="bottom", weight="bold", color=tc)


def doc_icon(x, y, w, h):
    """Document glyph (VIGIL teaser): thick dark outline, folded corner, text lines."""
    c = 0.09
    ax.add_patch(Polygon([(x, y), (x + w, y), (x + w, y + h - c), (x + w - c, y + h), (x, y + h)], closed=True,
                         fc="white", ec=INK, lw=1.3, zorder=4, joinstyle="round"))
    ax.add_patch(Polygon([(x + w - c, y + h), (x + w - c, y + h - c), (x + w, y + h - c)], closed=True, fc="#DDDDDD",
                         ec=INK, lw=1.0, zorder=5))
    for i in range(4):
        yy = y + h - 0.13 - i * 0.075
        ax.plot([x + 0.06, x + w - (0.16 if i == 0 else 0.07)], [yy, yy], color=INK, lw=1.0, zorder=5, solid_capstyle="round")


def stacked_bar(x, y, w, h, tints, labels):
    seg = h / len(tints)
    for i, (tn, lab) in enumerate(zip(tints, labels)):
        f, e, tc = TINTS[tn]
        ax.add_patch(FancyBboxPatch((x, y + i * seg), w, seg, boxstyle="square,pad=0", fc=f, ec=e, lw=1.0, zorder=5))
        t(x + w + 0.04, y + (i + 0.5) * seg, lab, size=SMALL, color=tc, weight="bold")


def chip(x, y, w, h, s, tint="green", size=MONO, mono=True):
    f, e, _ = TINTS[tint]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.02", fc=f, ec="none", zorder=4))
    if mono:
        t(x + 0.05, y + h / 2, s, size=size, family="monospace", weight="bold")
    else:
        t(x + 0.05, y + h / 2, s, size=size, style="italic")


def letter(x, y, s):
    ax.text(x, y, s, fontsize=LETTER, weight="bold", va="top", ha="left", zorder=7)


# ================= panel a: compile once per route and document version =================
letter(0.0, H - 0.0, "a")
YA = 1.86                                   # centre line of the compile row

# inputs (left column): documentation on top, typed semantics below; both converge on the compiler
doc_icon(0.26, 2.00, 0.36, 0.42)
t(0.70, 2.32, "Route documentation", size=BODY, weight="bold")
t(0.70, 2.17, "hashed snapshot", size=SMALL, style="italic", color=GREY)
chip(0.70, 1.99, 1.04, 0.12, "\u201cnot prematurely to any one\u201d", tint="grey", size=5.8, mono=False)

SX, SY, SW, SH = 0.16, 1.30, 1.52, 0.58
box(ax, SX, SY, SW, SH, tint="green", round_=0.05, lw=1.1)
t(SX + 0.07, SY + SH - 0.09, "Typed semantics", size=BODY, weight="bold", color=TINTS["green"][2])
for i, s in enumerate(["8 timing modalities", "scopes: listed, all, unspecified", "validation steps",
                       "4 conventions"]):
    t(SX + 0.07, SY + SH - 0.21 - i * 0.095, r"$\blacktriangleright$ " + s, size=6.3, style="italic")

# compiler (only LLM call)
CX, CW = 2.08, 0.56
grad_arrow(1.80, 2.05, CX - 0.03, YA + 0.12, "violet")
grad_arrow(1.72, SY + SH / 2, CX - 0.03, YA - 0.13, "green")
trapezoid(CX, YA, CW, 0.66, 0.40, "violet", r"$\mathcal{C}$", sub="LLM", title="Compiler")

# contract card
KX, KW, KH = 2.86, 1.42, 0.62
grad_arrow(CX + CW + 0.02, YA, KX - 0.03, YA, "blue")
box(ax, KX, YA - KH / 2, KW, KH, tint="blue", round_=0.05, lw=1.1)
t(KX + KW / 2, YA + KH / 2 + 0.06, "Contract", size=TITLE, ha="center", va="bottom", weight="bold", color=TINTS["blue"][2])
t(KX + 0.06, YA, "possession:\n  modality: date_only\n  at: anchor_day\npolicies:\n - effect: prohibit\n   purposes: [publication]",
  size=MONO, family="monospace", linespacing=1.12)

# checker (code, no model)
VX, VW = 4.50, 0.50
grad_arrow(KX + KW + 0.02, YA, VX - 0.03, YA, "teal")
trapezoid(VX, YA, VW, 0.58, 0.40, "teal", r"$\mathcal{V}$", sub="code", title="Checker")

# stored contract: thin stacked bar (A, P, V parts)
BX, BW, BH = 5.24, 0.10, 0.54
grad_arrow(VX + VW + 0.02, YA, BX - 0.03, YA, "blue")
stacked_bar(BX, YA - BH / 2, BW, BH, ["violet", "yellow", "green"], ["V", "P", "A"])
t(BX + BW / 2, YA + BH / 2 + 0.06, "stored", size=SMALL, ha="center", va="bottom", style="italic", color=TINTS["blue"][2])

# dashed group around compiler .. checker, label underneath (ImmunoStruct / RNAGenScape)
GX0, GX1, GY0, GY1 = 1.97, 5.08, 1.40, 2.42
ax.add_patch(FancyBboxPatch((GX0, GY0), GX1 - GX0, GY1 - GY0, boxstyle="round,pad=0,rounding_size=0.06", fc="none",
                            ec=TINTS["green"][1], lw=1.1, ls=(0, (4, 2.5)), zorder=2))
t((GX0 + GX1) / 2, GY0 - 0.08, "compiled once per route and document version", size=BODY, ha="center",
  weight="bold", color=TINTS["green"][2])

# recompile loop: red dashed, italic label
yl = 2.53
for (x0, y0, x1, y1, st) in [(0.44, 2.44, 0.44, yl, "-"), (0.44, yl, CX + CW / 2, yl, "-"),
                             (CX + CW / 2, yl, CX + CW / 2, GY1 + 0.01, "-|>")]:
    line_arrow(ax, x0, y0, x1, y1, color=RED, dashed=True, style=st, lw=0.9)
t(2.75, yl, "documentation changes: recompile", size=BODY, style="italic", color=RED)

# legend (dashed box, RNAGenScape)
LX, LY, LW, LH = 5.46, 2.08, 0.82, 0.40
ax.add_patch(FancyBboxPatch((LX, LY), LW, LH, boxstyle="round,pad=0,rounding_size=0.04", fc="none", ec=INK, lw=0.9,
                            ls=(0, (3, 2)), zorder=2))
for i, (tn, lab) in enumerate([("violet", "LLM call"), ("teal", "code only")]):
    yy = LY + LH - 0.13 - i * 0.15
    f, e, _ = TINTS[tn]
    ax.add_patch(Polygon([(LX + 0.07, yy - 0.05), (LX + 0.19, yy - 0.03), (LX + 0.19, yy + 0.03), (LX + 0.07, yy + 0.05)],
                         closed=True, fc=f, ec=e, lw=0.9, zorder=5))
    t(LX + 0.25, yy, lab, size=SMALL)

# ================= panel b: every question, code only =================
letter(0.0, 1.14, "b")
YB = 0.56

# question chip stack
QX, QW = 0.26, 1.30
t(QX + QW / 2, YB + 0.38, "Question", size=TITLE, ha="center", va="bottom", weight="bold")
for i, s in enumerate(["route: WASDE lock-up", "recipient: analyst inside", "purpose: trading decision", "t: 2026-10-09 10:00 ET"]):
    chip(QX, YB + 0.22 - i * 0.15, QW, 0.12, s, tint="grey", size=6.0)

# resolver
RX, RW, RH = 1.86, 2.52, 0.80
grad_arrow(QX + QW + 0.03, YB, RX - 0.03, YB, "blue")
box(ax, RX, YB - RH / 2, RW, RH, tint="blue", round_=0.06, lw=1.2)
t(RX + RW / 2, YB + RH / 2 + 0.06, "Resolver", size=TITLE, ha="center", va="bottom", weight="bold", color=TINTS["blue"][2])
for i, (lab, tn) in enumerate([("A  access", "green"), ("P  permission", "yellow"), ("V  validation", "violet")]):
    y = YB + 0.20 - i * 0.22
    box(ax, RX + 0.10, y - 0.085, 1.00, 0.17, lab, tint=tn, fontsize=SMALL, round_=0.03, align="left", lw=0.9)
    line_arrow(ax, RX + 1.11, y, RX + 1.36, YB, lw=0.8)
box(ax, RX + 1.37, YB - 0.13, 0.26, 0.26, "U", tint="blue", fontsize=8, round_=0.03, lw=1.0, weight="bold")
t(RX + 1.70, YB, "U = A $\\wedge$ P $\\wedge$ V\nstrong Kleene", size=SMALL)

# stored contract feeds every question (from panel a's bar), with timing
cx = BX + BW / 2
line_arrow(ax, cx, YA - BH / 2 - 0.02, cx, 1.12, color=TINTS["blue"][1], style="-", lw=1.1)
line_arrow(ax, cx, 1.12, RX + RW - 0.40, 1.12, color=TINTS["blue"][1], style="-", lw=1.1)
line_arrow(ax, RX + RW - 0.40, 1.12, RX + RW - 0.40, YB + RH / 2 + 0.01, color=TINTS["blue"][1], lw=1.1)
t(RX + RW - 0.34, 1.04, "reused for every question", size=SMALL, style="italic", color=TINTS["blue"][2])

# answers
AX, AW = 4.66, 0.92
grad_arrow(RX + RW + 0.03, YB, AX - 0.03, YB, "blue")
for i, (lab, tn) in enumerate([("available", "green"), ("unresolved", "yellow"), ("unavailable", "red")]):
    box(ax, AX, YB + 0.18 - i * 0.22 - 0.08, AW, 0.16, lab, tint=tn, fontsize=SMALL, round_=0.04, lw=0.9, weight="bold")

# alternative: the same semantics in a direct prompt (grey dashed, Section 7.2)
PX, PW, PH = 5.70, 0.58, 0.80
ax.add_patch(FancyBboxPatch((PX, YB - PH / 2), PW, PH, boxstyle="round,pad=0,rounding_size=0.05", fc="#F4F4F4",
                            ec=GREY, lw=0.9, ls=(0, (3, 2)), zorder=2))
t(PX + PW / 2, YB, "or: typed\nsemantics in\na direct\nprompt, one\nLLM call per\nquestion", size=6.0, ha="center",
  style="italic", color=GREY, linespacing=1.15)

# fit check: report any text that leaves the canvas
fig.canvas.draw()
r = fig.canvas.get_renderer()
inv = ax.transData.inverted()
for tt in ax.texts:
    (bx0, by0), (bx1, by1) = inv.transform(tt.get_window_extent(r).get_points())
    if bx0 < -0.01 or bx1 > W + 0.01 or by0 < -0.01 or by1 > H + 0.01:
        print("OFF-CANVAS", repr(tt.get_text()[:30]), round(bx0, 2), round(bx1, 2), round(by0, 2), round(by1, 2))
save(fig, HERE / "fig2_pipeline")
print("wrote", HERE / "fig2_pipeline.pdf")
