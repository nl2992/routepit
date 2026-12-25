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
W, H = 6.3, 2.78
Y0 = 0.25  # panel b sits higher; crop the empty strip below it
fig, ax = canvas(W, H, figsize=(W, H - Y0))
ax.set_ylim(Y0, H)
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



def check(x, y, ok=True, size=7.5):
    t(x, y, r"$\checkmark$" if ok else r"$\times$", size=size, ha="center", weight="bold",
      color=TINTS["green"][1] if ok else RED)


def brace_label(x, y0, y1, text, color):
    """Left curly brace spanning y0..y1 with a label to its left (ImmunoStruct panel b)."""
    ax.annotate("", xy=(x, y0), xytext=(x, y1), arrowprops=dict(arrowstyle="-[, widthB=0, lengthB=0", lw=0))
    ax.text(x, (y0 + y1) / 2, "{", fontsize=(y1 - y0) * 72 * 1.05, va="center", ha="center", color=color,
            family="DejaVu Sans", fontweight="light", zorder=6)
    t(x - 0.07, (y0 + y1) / 2, text, size=5.9, ha="right", style="italic", color=color, linespacing=1.1)


# ================= panel a: compile once per route and document version =================
letter(0.0, H, "a")
YA = 2.00

# documentation: icon + speech-bubble quote in monospace (VIGIL)
doc_icon(0.20, 2.13, 0.34, 0.40)
t(0.62, 2.46, "Route documentation", size=BODY, weight="bold")
t(0.62, 2.33, "hashed snapshot, USDA WASDE", size=5.9, style="italic", color=GREY)
qx, qy, qw, qh = 0.62, 2.06, 1.20, 0.20
ax.add_patch(FancyBboxPatch((qx, qy), qw, qh, boxstyle="round,pad=0,rounding_size=0.04", fc="#FBEDEB", ec=INK, lw=0.8, zorder=4))
t(qx + 0.05, qy + qh / 2, "\u201c...released simultaneously\n to all end-users\u201d", size=5.4,
  family="monospace", linespacing=1.1)

# typed semantics: what the compiler must decide (green box with bullets, ImmunoStruct)
SX, SY, SW, SH = 0.14, 1.36, 1.68, 0.60
box(ax, SX, SY, SW, SH, tint="green", round_=0.05, lw=1.1)
t(SX + 0.07, SY + SH - 0.085, "Typed semantics", size=BODY, weight="bold", color=TINTS["green"][2])
for i, s_ in enumerate(["8 timing modalities, chosen first", "possession apart from permission",
                        "scopes: listed, all, unspecified", r"4 conventions, A $\wedge$ P $\wedge$ V, Kleene"]):
    t(SX + 0.07, SY + SH - 0.20 - i * 0.092, r"$\blacktriangleright$ " + s_, size=6.0, style="italic")

# compiler (only LLM call on this path)
CX, CW = 2.06, 0.50
grad_arrow(1.85, 2.12, CX - 0.03, YA + 0.11, "violet")
grad_arrow(1.85, SY + SH / 2, CX - 0.03, YA - 0.11, "green")
trapezoid(CX, YA, CW, 0.64, 0.40, "violet", r"$\mathcal{C}$", sub="LLM", title="Compiler")

# contract card: three typed field blocks, each answering one difficulty
KX, KW = 2.76, 1.62
grad_arrow(CX + CW + 0.02, YA, KX - 0.03, YA, "blue")
t(KX + KW / 2, 2.43, "Typed contract", size=TITLE, ha="center", va="bottom", weight="bold", color=TINTS["blue"][2])
rows = [("green", 2.15, 0.26, "possession:\n modality: date_only", "how firm is the time?"),
        ("yellow", 1.87, 0.26, "policies: - prohibit\n purposes: [publication]", "for which use?"),
        ("violet", 1.64, 0.21, "validation:\n required: false", "which checks?")]
for tn, y0, h, txt_, q in rows:
    f, e, tc = TINTS[tn]
    ax.add_patch(FancyBboxPatch((KX, y0), KW, h, boxstyle="round,pad=0,rounding_size=0.03", fc=f, ec=e, lw=1.0, zorder=4))
    t(KX + 0.05, y0 + h / 2, txt_, size=5.3, family="monospace", linespacing=1.12)
    t(KX + KW - 0.04, y0 + h / 2, q, size=5.4, ha="right", style="italic", color=tc)

# checker (code): wording-consistency filter with its checks listed
VX, VW = 4.56, 0.44
grad_arrow(KX + KW + 0.02, YA, VX - 0.03, YA, "teal")
trapezoid(VX, YA, VW, 0.56, 0.38, "teal", r"$\mathcal{V}$", sub="code", title="Checker")

# stored contract: stacked A/P/V bar
BX, BW, BH = 5.20, 0.10, 0.50
grad_arrow(VX + VW + 0.02, YA, BX - 0.03, YA, "blue")
stacked_bar(BX, YA - BH / 2, BW, BH, ["violet", "yellow", "green"], ["V", "P", "A"])
t(BX + BW / 2, YA + BH / 2 + 0.05, "stored", size=6.0, ha="center", va="bottom", style="italic", color=TINTS["blue"][2])

# checklist callout beside the stored bar (what the checker tests)
LX, LY, LW, LH = 5.46, 1.40, 0.84, 0.62
ax.add_patch(FancyBboxPatch((LX, LY), LW, LH, boxstyle="round,pad=0,rounding_size=0.04", fc="#F4F4F4", ec=TINTS["teal"][1],
                            lw=0.9, ls=(0, (3, 2)), zorder=2))
t(LX + 0.05, LY + LH - 0.08, "checker tests", size=6.0, weight="bold", color=TINTS["teal"][2])
for i, (ok, s_) in enumerate([(True, "quote located"), (True, "guarantee wording"), (True, "scope wording"), (False, "\u2192 reject or repair")]):
    yy = LY + LH - 0.20 - i * 0.12
    check(LX + 0.09, yy, ok, size=6.5)
    t(LX + 0.16, yy, s_, size=5.5)
line_arrow(ax, VX + VW / 2, YA - 0.21, LX - 0.01, LY + 0.32, color=TINTS["teal"][1], dashed=True, style="-", lw=0.7, rad=0.25)

# dashed group around compiler .. checker, label underneath
GX0, GX1, GY0, GY1 = 1.97, 5.08, 1.56, 2.62
ax.add_patch(FancyBboxPatch((GX0, GY0), GX1 - GX0, GY1 - GY0, boxstyle="round,pad=0,rounding_size=0.06", fc="none",
                            ec=TINTS["green"][1], lw=1.1, ls=(0, (4, 2.5)), zorder=2))
t((GX0 + GX1) / 2, GY0 - 0.075, "compiled once per route and document version", size=BODY, ha="center",
  weight="bold", color=TINTS["green"][2])

# recompile loop
yl = 2.70
for (x0, y0, x1, y1, st) in [(0.37, 2.54, 0.37, yl, "-"), (0.37, yl, CX + CW / 2, yl, "-"),
                             (CX + CW / 2, yl, CX + CW / 2, GY1 + 0.01, "-|>")]:
    line_arrow(ax, x0, y0, x1, y1, color=RED, dashed=True, style=st, lw=0.9)
t(CX + CW / 2 + 0.10, yl, "documentation changes: recompile", size=6.6, style="italic", color=RED)

# legend (dashed, RNAGenScape)
LGX, LGY, LGW, LGH = 5.50, 2.24, 0.78, 0.36
ax.add_patch(FancyBboxPatch((LGX, LGY), LGW, LGH, boxstyle="round,pad=0,rounding_size=0.04", fc="none", ec=INK, lw=0.9,
                            ls=(0, (3, 2)), zorder=2))
for i, (tn, lab) in enumerate([("violet", "LLM call"), ("teal", "code only")]):
    yy = LGY + LGH - 0.11 - i * 0.14
    f, e, _ = TINTS[tn]
    ax.add_patch(Polygon([(LGX + 0.07, yy - 0.05), (LGX + 0.19, yy - 0.03), (LGX + 0.19, yy + 0.03), (LGX + 0.07, yy + 0.05)],
                         closed=True, fc=f, ec=e, lw=0.9, zorder=5))
    t(LGX + 0.25, yy, lab, size=6.0)

# ================= panel b: every question, code only =================
letter(0.0, 1.33, "b")
YB = 0.73

QX, QW = 0.20, 1.34
t(QX + QW / 2, YB + 0.42, "Question", size=TITLE, ha="center", va="bottom", weight="bold")
for i, s_ in enumerate(["route: WASDE lock-up", "recipient: analyst inside", "purpose: trading decision", "t: 2026-10-09 10:00 ET"]):
    chip(QX, YB + 0.25 - i * 0.16, QW, 0.13, s_, tint="grey", size=5.8)

RX, RW, RH = 1.80, 2.74, 0.88
grad_arrow(QX + QW + 0.03, YB, RX - 0.03, YB, "blue")
box(ax, RX, YB - RH / 2, RW, RH, tint="blue", round_=0.06, lw=1.2)
t(RX + RW / 2, YB + RH / 2 + 0.05, "Resolver (code)", size=TITLE, ha="center", va="bottom", weight="bold", color=TINTS["blue"][2])
preds = [("A", "green", "is t inside the possession bound?"), ("P", "yellow", "does a policy scope cover the use?"),
         ("V", "violet", "are required checks done?")]
for i, (k, tn, q) in enumerate(preds):
    y = YB + 0.25 - i * 0.25
    f, e, tc = TINTS[tn]
    ax.add_patch(FancyBboxPatch((RX + 0.08, y - 0.095), 1.50, 0.19, boxstyle="round,pad=0,rounding_size=0.03", fc=f, ec=e, lw=0.9, zorder=4))
    t(RX + 0.13, y, k, size=7.0, weight="bold", color=tc)
    t(RX + 0.26, y, q, size=5.7, style="italic")
    line_arrow(ax, RX + 1.59, y, RX + 1.84, YB - 0.04, lw=0.7, style="-")

# strong Kleene AND as a 3x3 truth table (T, U, F)
TX, TY, c = RX + 1.86, YB - 0.24, 0.13
vals = ["T", "U", "F"]
out = {("T", "T"): "T", ("T", "U"): "U", ("U", "T"): "U", ("U", "U"): "U"}
col = {"T": TINTS["green"][0], "U": TINTS["yellow"][0], "F": TINTS["red"][0]}
edge = {"T": TINTS["green"][1], "U": TINTS["yellow"][1], "F": TINTS["red"][1]}
t(TX + 1.5 * c + c / 2, TY + 4 * c + 0.06, r"$\wedge$ (strong Kleene)", size=5.8, ha="center", style="italic")
for j, v in enumerate(vals):
    t(TX + (j + 1.5) * c, TY + 3.5 * c, v, size=5.8, ha="center", weight="bold", color=GREY)
    t(TX + 0.5 * c, TY + (2 - j + 0.5) * c, v, size=5.8, ha="center", weight="bold", color=GREY)
    for k, w_ in enumerate(vals):
        o = out.get((v, w_), "F")
        ax.add_patch(FancyBboxPatch((TX + (k + 1) * c, TY + (2 - j) * c), c, c, boxstyle="square,pad=0", fc=col[o],
                                    ec=edge[o], lw=0.6, zorder=4))
        t(TX + (k + 1.5) * c, TY + (2 - j + 0.5) * c, o, size=5.5, ha="center")

# answers
AX, AW = 4.82, 0.92
grad_arrow(RX + RW + 0.03, YB, AX - 0.03, YB, "blue")
for i, (lab, tn, sym) in enumerate([("available", "green", "T"), ("unresolved", "yellow", "U"), ("unavailable", "red", "F")]):
    yy = YB + 0.21 - i * 0.23
    box(ax, AX, yy - 0.085, AW, 0.17, f"{lab}  ({sym})", tint=tn, fontsize=6.2, round_=0.04, lw=0.9, weight="bold")

# stored contract feeds every question
cx = BX + BW / 2
line_arrow(ax, cx, YA - BH / 2 - 0.02, cx, 1.28, color=TINTS["blue"][1], style="-", lw=1.1)
line_arrow(ax, cx, 1.28, RX + RW - 0.40, 1.28, color=TINTS["blue"][1], style="-", lw=1.1)
line_arrow(ax, RX + RW - 0.40, 1.28, RX + RW - 0.40, YB + RH / 2 + 0.01, color=TINTS["blue"][1], lw=1.1)
t(RX + RW - 0.34, 1.345, "reused for every question", size=6.0, style="italic", color=TINTS["blue"][2])

# alternative path: the same semantics in a direct prompt
PX, PW, PH = 5.84, 0.44, 0.88
ax.add_patch(FancyBboxPatch((PX, YB - PH / 2), PW, PH, boxstyle="round,pad=0,rounding_size=0.05", fc="#F4F4F4",
                            ec=GREY, lw=0.9, ls=(0, (3, 2)), zorder=2))
t(PX + PW / 2, YB, "or: typed\nsemantics\nin a direct\nprompt,\none LLM\ncall per\nquestion", size=5.5, ha="center",
  style="italic", color=GREY, linespacing=1.12)

fig.canvas.draw()
r = fig.canvas.get_renderer()
inv = ax.transData.inverted()
for tt in ax.texts:
    (bx0, by0), (bx1, by1) = inv.transform(tt.get_window_extent(r).get_points())
    if bx0 < -0.01 or bx1 > W + 0.01 or by0 < -0.01 or by1 > H + 0.01:
        print("OFF-CANVAS", repr(tt.get_text()[:30]), round(bx0, 2), round(bx1, 2), round(by0, 2), round(by1, 2))
save(fig, HERE / "fig2_pipeline")
print("wrote", HERE / "fig2_pipeline.pdf")
