"""Figure 2: the RoutePIT method, drawn after the LatentStream schematics (three dashed pastel panels with in-panel
"(a) Title" headers, token rows, a chevron scale, stacked cards, snowflake = code only, sparkle = the LLM call,
italic takeaway strip).

a: the typed semantics. Each stated time gets a timing type (the paper's own examples: "always online by 10:05" is
   guaranteed, "goes live at 10:00" is scheduled, SEC's "typically 1-3 minutes" is typical); the type sets which
   bounds the time gives. Possession (A), permission (P) and validation (V) are separate three-valued parts.
b: compile once per route and document version: documentation and the semantics go to the compiler (the only LLM
   call); its contract passes the checker (code) and is stored; a documentation change triggers recompilation.
c: every question (route, recipient, purpose, t) is answered in code: A, P and V are evaluated on the stored
   contract and combined by strong Kleene AND into one of three answers.
Drawn at the final width."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from figstyle import PALETTE, TINTS, apply_style, canvas, save  # noqa: E402
from ls_style import SNOW, SPARK, cards, chevrons, lighten, panel, subbox, takeaway, tokens, trapezoid  # noqa: E402
from matplotlib.patches import Circle, FancyArrowPatch, FancyBboxPatch, Polygon  # noqa: E402

apply_style(font_size=7)
W, H = 6.3, 2.92
fig, ax = canvas(W, H)
INK, GREY, RED = PALETTE["ink"], PALETTE["grey_dark"], PALETTE["red_strong"]
FLOOR = 7.0


def t(x, y, s, size=7.4, va="center", ha="left", **kw):
    kw.setdefault("color", INK)
    kw.setdefault("linespacing", 1.15)
    if kw.get("family") is None:
        kw["family"] = ["Arial", "DejaVu Sans"]  # DejaVu supplies the snowflake and sparkle glyphs
    return ax.text(x, y, s, fontsize=max(size, FLOOR), va=va, ha=ha, zorder=7, **kw)


def arrow(x0, y0, x1, y1, color=GREY, lw=1.0, rad=0.0, ls="-", z=5):
    ax.add_patch(FancyArrowPatch((x0, y0), (x1, y1), arrowstyle="-|>", mutation_scale=7, lw=lw, color=color,
                                 connectionstyle=f"arc3,rad={rad}", ls=ls, zorder=z, shrinkA=0, shrinkB=0))


def fat(x0, y, x1, tint):
    f, e, _ = TINTS[tint]
    h = 0.07
    ax.add_patch(Polygon([(x0, y - h / 2), (x1 - 0.07, y - h / 2), (x1 - 0.07, y - h), (x1, y), (x1 - 0.07, y + h),
                          (x1 - 0.07, y + h / 2), (x0, y + h / 2)], closed=True, fc=f, ec=e, lw=0.8, zorder=5))


def doc_icon(x, y, s=0.26):
    w, h, c = s * 0.78, s, s * 0.25
    ax.add_patch(Polygon([(x, y), (x + w, y), (x + w, y + h - c), (x + w - c, y + h), (x, y + h)], closed=True,
                         fc="white", ec=INK, lw=0.9, zorder=6))
    ax.add_patch(Polygon([(x + w - c, y + h), (x + w - c, y + h - c), (x + w, y + h - c)], closed=True, fc="#DDDDDD",
                         ec=INK, lw=0.7, zorder=6))
    for k in range(3):
        ax.plot([x + 0.04, x + w - 0.05], [y + 0.06 + k * 0.05] * 2, color=GREY, lw=0.6, zorder=7)


def pill(x, y, w, h, text, tint, size=7.2, bold=True):
    f, e, tc = TINTS[tint]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.05", fc=f, ec=e, lw=0.9, zorder=5))
    t(x + w / 2, y + h / 2, text, size=size, ha="center", weight="bold" if bold else "normal", color=tc if bold else INK)


PY, PH = 0.42, 2.46
parts = [("A", "green", "possession: when"), ("P", "yellow", "permission: which use"), ("V", "violet", "validation: which checks")]
# ---------------------------------------------------------------- (a) typed semantics
AX0, AW = 0.03, 2.02
panel(ax, AX0, PY, AW, PH, "(a) Typed semantics (\u00a74)", "green")
t(AX0 + 0.10, 2.56, "how firm is a stated time?", size=7.2, style="italic", color=GREY)
rows = [("\u201calways online by 10:05\u201d", "guaranteed", "teal"),
        ("\u201cgoes live at 10:00\u201d", "scheduled", "yellow"),
        ("\u201ctypically 1\u20133 min\u201d", "typical", "red")]
for i, (q, typ, tn) in enumerate(rows):
    y = 2.30 - i * 0.25
    subbox(ax, AX0 + 0.08, y - 0.10, 1.18, 0.20, "grey", dashed=False, fill="white", lw=0.7)
    t(AX0 + 0.13, y, q, size=7.0, style="italic")
    arrow(AX0 + 1.28, y, AX0 + 1.38, y, lw=0.8)
    pill(AX0 + 1.40, y - 0.10, 0.56, 0.20, typ, tn, size=7.0)
chevrons(ax, AX0 + 0.08, 1.38, 1.72, 0.22, ["\u2113 and u", "\u2113 only", "\u2113 only"], ["teal", "yellow", "red"], size=7.0)
t(AX0 + 0.10, 1.27, "bounds each type gives", size=7.0, va="top", style="italic", color=GREY)
for i, (k, tn, lab) in enumerate(parts):
    y = 0.94 - i * 0.17
    t(AX0 + 0.10, y, k, size=8.0, weight="bold", color=TINTS[tn][2])
    tokens(ax, AX0 + 0.27, y, 4, tn, s=0.085)
    t(AX0 + 0.74, y, lab, size=7.0)
# ---------------------------------------------------------------- (b) compile once
BX0, BW = 2.11, 2.10
panel(ax, BX0, PY, BW, PH, "(b) Compile once per route", "violet")
doc_icon(BX0 + 0.10, 2.20)
t(BX0 + 0.36, 2.40, "route docs", size=7.0)
t(BX0 + 0.36, 2.27, "(hashed)", size=7.0, style="italic", color=GREY)
pill(BX0 + 0.10, 1.86, 0.80, 0.22, "semantics (a)", "green", size=7.0)
CX = BX0 + 1.00
trapezoid(ax, CX, 2.08, 0.34, 0.56, 0.32, "violet")
t(CX + 0.15, 2.13, SPARK, size=9, ha="center", color=TINTS["violet"][2])
t(CX + 0.15, 1.98, "LLM", size=7.0, ha="center", weight="bold", color=TINTS["violet"][2])
t(CX + 0.17, 2.42, "compiler", size=7.2, ha="center", weight="bold", color=TINTS["violet"][2])
arrow(BX0 + 0.62, 2.30, CX - 0.01, 2.17)
arrow(BX0 + 0.91, 1.97, CX - 0.01, 2.00)
KX, KY, KW, KH = CX + 0.46, 1.70, 0.56, 0.58
fat(CX + 0.35, 2.08, KX - 0.01, "violet")
cards(ax, KX, KY, KW, KH, "violet", n=3, dx=0.04, dy=0.04)
for i, (k, tn, _) in enumerate(parts):
    y = KY + KH - 0.14 - i * 0.15
    t(KX + 0.05, y, k, size=7.0, weight="bold", color=TINTS[tn][2])
    tokens(ax, KX + 0.17, y, 3, tn, s=0.075, gap=0.02, z=9)
t(KX + KW / 2 + 0.04, KY + KH + 0.16, "contract", size=7.2, ha="center", weight="bold", color=TINTS["violet"][2])
VY = 1.24
trapezoid(ax, KX + 0.05, VY, 0.42, 0.40, 0.24, "teal")
t(KX + 0.24, VY, SNOW + " code", size=7.0, ha="center", color=TINTS["teal"][2], weight="bold")
arrow(KX + 0.28, KY - 0.01, KX + 0.28, VY + 0.21)
t(KX - 0.03, VY, "checker:\nquotes located", size=7.0, ha="right", color=TINTS["teal"][2])
SY = 0.70
subbox(ax, BX0 + 0.62, SY - 0.15, 1.40, 0.30, "violet", dashed=True, fill="white")
for j in range(3):
    ax.add_patch(FancyBboxPatch((BX0 + 0.70 + j * 0.13, SY - 0.09), 0.10, 0.18, boxstyle="round,pad=0,rounding_size=0.02",
                                fc=lighten(TINTS["violet"][0], 0.1), ec=TINTS["violet"][1], lw=0.6, zorder=5))
t(BX0 + 1.12, SY, "stored per route\nand doc version", size=7.0)
arrow(KX + 0.28, VY - 0.13, KX + 0.28, SY + 0.16)
ax.add_patch(FancyArrowPatch((BX0 + 0.62, SY), (BX0 + 0.19, 2.18), arrowstyle="-|>", mutation_scale=7, lw=0.9,
                             color=RED, ls=(0, (3, 2)), connectionstyle="arc3,rad=-0.22", zorder=4))
t(BX0 + 0.34, 1.58, "docs change:\nrecompile", size=7.0, style="italic", color=RED)
# ---------------------------------------------------------------- (c) answer in code
CX0, CW = 4.27, 2.00
panel(ax, CX0, PY, CW, PH, "(c) Answer every question", "blue")
for i, q in enumerate(["route: WASDE lock-up", "recipient: analyst", "purpose: trading", "t: 10:00 ET"]):
    y = 2.40 - i * 0.18
    ax.add_patch(FancyBboxPatch((CX0 + 0.10, y - 0.075), 1.18, 0.15, boxstyle="round,pad=0,rounding_size=0.03",
                                fc="#EFEFEF", ec="none", zorder=5))
    t(CX0 + 0.14, y, q, size=7.0, family="DejaVu Sans Mono")
t(CX0 + 1.36, 2.31, "question", size=7.2, weight="bold", color=TINTS["blue"][2])
RY0, RH = 0.98, 0.70
subbox(ax, CX0 + 0.10, RY0, 1.80, RH, "blue", dashed=False, fill=lighten(TINTS["blue"][0], 0.2), lw=1.0)
t(CX0 + 0.16, RY0 + RH - 0.03, SNOW + " resolver (code)", size=7.2, va="top", weight="bold", color=TINTS["blue"][2])
NX, NY = CX0 + 1.68, RY0 + 0.27
for i, (k, tn, _) in enumerate(parts):
    y = RY0 + 0.43 - i * 0.16
    f, e, tc = TINTS[tn]
    ax.add_patch(FancyBboxPatch((CX0 + 0.16, y - 0.06), 1.20, 0.12, boxstyle="round,pad=0,rounding_size=0.03", fc=f,
                                ec=e, lw=0.7, zorder=5))
    t(CX0 + 0.20, y, k + "  " + ["t in bound?", "use covered?", "checks done?"][i], size=7.0, color=tc)
    ax.plot([CX0 + 1.37, NX - 0.09], [y, NY], color=GREY, lw=0.7, zorder=4)
ax.add_patch(Circle((NX, NY), 0.09, fc="white", ec=TINTS["blue"][1], lw=1.1, zorder=6))
t(NX, NY, "$\\wedge$", size=9, ha="center", weight="bold", color=TINTS["blue"][2])
arrow(CX0 + 0.70, 1.71, CX0 + 0.70, RY0 + RH + 0.01)
for i, (lab, tn) in enumerate([("available", "green"), ("unresolved", "yellow"), ("unavailable", "red")]):
    pill(CX0 + 0.08 + i * 0.62, 0.52, 0.60, 0.20, lab, tn, size=7.0, bold=False)
arrow(NX, NY - 0.10, NX - 0.30, 0.73)
arrow(BX0 + 1.86, SY, CX0 + 0.10, RY0 + 0.12, color=TINTS["blue"][1], lw=1.2, rad=0.3)
t(CX0 + 0.14, 0.86, "reused for every question", size=7.0, style="italic", color=TINTS["blue"][2])
# ---------------------------------------------------------------- takeaway + legend
takeaway(ax, 0.03, 0.04, 4.80, 0.30, "Without compiling, the same semantics goes in a direct prompt: one LLM call per question.",
         tint="violet", size=7.4)
subbox(ax, 4.90, 0.04, 1.37, 0.30, "grey", dashed=True, fill="white")
t(4.97, 0.19, SPARK + " LLM call   " + SNOW + " code only", size=7.2)
save(fig, HERE / "fig2_pipeline")
print("wrote", HERE / "fig2_pipeline.pdf")
