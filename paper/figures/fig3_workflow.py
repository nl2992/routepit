"""Figure (appendix): the full RoutePIT process, panels restyled after the LatentStream schematics (dashed pastel panels
with "(a) Title" headers inside), contents after the figures4papers Miscellaneous style (
ImmunoStruct pastel boxes, gradient block arrows, monospace chips, dashed group boxes).
a Build: hashed documentation and public records -> base cases -> minimal-pair variants -> six splits (Table splits).
b Label: drafted from rules or hand contracts -> author check -> blind second annotator -> adjudication -> strict and
  practical labels; no model output becomes a label.
c Evaluate: every system ends in the shared resolver and is scored against the labels; RoutePIT-Hard is registered.
All counts are from the paper (Section 4, Table splits). Drawn at textwidth (6.3 in)."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from figstyle import PALETTE, TINTS, apply_style, box, canvas, line_arrow, save  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap, to_rgb  # noqa: E402
from matplotlib.patches import FancyArrow, FancyBboxPatch, Polygon  # noqa: E402
from ls_style import panel  # noqa: E402

PANEL_TINT = {"a": "teal", "b": "violet", "c": "blue"}

apply_style(font_size=7)
W, H = 6.3, 2.70
fig, ax = canvas(W, H, figsize=(W, H))
INK, GREY, RED = PALETTE["ink"], "#3A3A3A", PALETTE["red_strong"]
BODY, SMALL, MONO, TITLE, LETTER = 7.0, 6.4, 5.8, 8.0, 11


def t(x, y, s, size=BODY, va="center", ha="left", **kw):
    size = max(size, 7.0)  # print-size floor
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


_LETTER = {"v": "a"}


def letter(x, y, s):
    """Panel letters now sit inside each panel header (LatentStream style); remember the letter for strip()."""
    _LETTER["v"] = s




def strip(x, y, w, h, text, tint="grey"):
    """Dashed pastel panel with an in-panel "(a) Title" header (LatentStream schematics)."""
    panel(ax, x - 0.05, 0.03, w + 0.10, H - 0.06, f"({_LETTER['v']}) {text}", PANEL_TINT[_LETTER["v"]], size=TITLE + 0.4)


def node(x, y, w, h, title, lines, tint, tsize=6.6, lsize=5.7):
    box(ax, x, y, w, h, tint=tint, round_=0.04, lw=1.0)
    tc = TINTS[tint][2]
    t(x + 0.06, y + h - 0.075, title, size=tsize, weight="bold", color=tc)
    for i, s_ in enumerate(lines):
        t(x + 0.06, y + h - 0.185 - i * 0.098, s_, size=lsize, style="italic")


def down(x, y0, y1, tint="grey"):
    grad_arrow(x, y0, x, y1, tint, width=0.05, head=0.11, head_len=0.06)


COLS = [(0.10, 1.95), (2.17, 1.95), (4.24, 1.98)]
TOP = 2.42

# ---------------- a: build ----------------
x, w = COLS[0]
letter(0.0, H, "a")
strip(x, TOP, w, 0.22, "Build the benchmark")
doc_icon(x + 0.05, 1.92, 0.26, 0.32)
t(x + 0.38, 2.17, "Documentation", size=6.6, weight="bold")
t(x + 0.38, 2.05, "hashed snapshots", size=5.4, style="italic", color=GREY)
t(x + 0.38, 1.95, "+ public records", size=5.4, style="italic", color=GREY)
down(x + w / 2, 1.86, 1.74)
t(x + w / 2, 1.66, "Base case: a record plus", size=6.6, ha="center", weight="bold")
cx_ = x + 0.04
for s_, cw in [("route", 0.36), ("recipient", 0.54), ("purpose", 0.48), ("cutoff", 0.43)]:
    chip(cx_, 1.43, cw, 0.13, s_, tint="blue", size=5.0)
    cx_ += cw + 0.02
down(x + w / 2, 1.38, 1.26)
t(x + w / 2, 1.18, "Minimal pairs: change one field", size=6.4, ha="center", weight="bold")
t(x + w / 2, 1.07, "or view mode, or stamp precision", size=5.4, ha="center", style="italic", color=GREY)
down(x + w / 2, 1.00, 0.92)
# six splits as a proportional stacked bar
splits = [("pilot", 181, "green"), ("held-out", 86, "teal"), ("transfer", 95, "blue"),
          ("pert. 1", 120, "yellow"), ("pert. 2", 110, "yellow"), ("modality", 126, "violet")]
tot = sum(n for _, n, _ in splits)
bx, by, bh = x + 0.02, 0.52, 0.20
cur = bx
for lab, n, tn in splits:
    ww = (w - 0.04) * n / tot
    f, e, tc = TINTS[tn]
    ax.add_patch(FancyBboxPatch((cur, by), ww, bh, boxstyle="square,pad=0", fc=f, ec=e, lw=0.8, zorder=4))
    t(cur + ww / 2, by + bh / 2, str(n), size=5.4, ha="center", weight="bold", color=tc)
    low = lab in ("held-out", "pert. 1", "modality")
    if low:  # leader line so a lowered label stays attached to its bar
        ax.plot([cur + ww / 2] * 2, [by - 0.01, by - 0.10], color=GREY, lw=0.5)
    t(cur + ww / 2, by - (0.15 if low else 0.07), lab, size=5.0, ha="center", color=GREY)
    cur += ww
t(x + w + 0.0, by + bh + 0.10, "six splits, 718 items", size=6.4, ha="right", va="bottom", weight="bold")
ax.plot([bx, bx + (w - 0.04) * 362 / tot], [0.27, 0.27], color=TINTS["green"][1], lw=1.0)
t(bx + (w - 0.04) * 181 / tot, 0.19, "real documentation", size=5.2, ha="center", style="italic", color=TINTS["green"][2])
ax.plot([bx + (w - 0.04) * 362 / tot, bx + w - 0.04], [0.27, 0.27], color=TINTS["violet"][1], lw=1.0, ls=(0, (2, 1.5)))

t(bx + (w - 0.04) * 540 / tot, 0.19, "synthetic providers", size=5.2, ha="center", style="italic", color=TINTS["violet"][2])

grad_arrow(x + w + 0.01, 1.30, COLS[1][0] - 0.02, 1.30, "grey", width=0.06, head=0.13, head_len=0.07)

# ---------------- b: label ----------------
x, w = COLS[1]
letter(COLS[1][0] - 0.12, H, "b")
strip(x, TOP, w, 0.22, "Label by people")
node(x, 1.94, w, 0.40, "Draft", ["from explicit rules or hand contracts", "with cited evidence spans"], "grey")
down(x + w / 2, 1.92, 1.82)
node(x, 1.42, w, 0.38, "First annotator (author)", ["checks all 592 real and", "perturbation items"], "green")
down(x + w / 2, 1.40, 1.30)
node(x, 0.90, w, 0.38, "Blind second annotator", [r"119 items, $\kappa$ 0.65 strict,", "0.85 practical; + 52 pair items"], "teal")
down(x + w / 2, 0.88, 0.78)
node(x, 0.38, w, 0.38, "Third annotator adjudicates", ["disagreements + 15 items", "under the same rules"], "blue")
# output labels chips
t(x + w / 2, 0.26, "strict label  |  practical label", size=6.2, ha="center", weight="bold", color=TINTS["blue"][2])
t(x + w / 2, 0.13, "assumptions frozen before any run", size=5.2, ha="center", style="italic", color=GREY)

grad_arrow(x + w + 0.01, 1.30, COLS[2][0] - 0.02, 1.30, "grey", width=0.06, head=0.13, head_len=0.07)

# ---------------- c: evaluate ----------------
x, w = COLS[2]
letter(COLS[2][0] - 0.12, H, "c")
strip(x, TOP, w, 0.22, "Evaluate against the labels", tint="blue")
systems = [("Route-blind", "scalar or route-agnostic", "grey"),
           ("Null contract", "reads no documentation", "grey"),
           ("Direct prompts", "plain, docs-first, typed", "yellow"),
           ("Compiled contracts", "unchecked, reject, repair", "violet")]
for i, (a_, b_, tn) in enumerate(systems):
    y = 2.12 - i * 0.215
    f, e, tc = TINTS[tn]
    ax.add_patch(FancyBboxPatch((x, y), 1.22, 0.20, boxstyle="round,pad=0,rounding_size=0.03", fc=f, ec=e, lw=0.9, zorder=4))
    t(x + 0.05, y + 0.135, a_, size=5.9, weight="bold", color=tc)
    t(x + 0.05, y + 0.055, b_, size=5.0, style="italic")
    line_arrow(ax, x + 1.23, y + 0.10, x + 1.39, 1.66, lw=0.7, style="-")
# every system returns one of three answers; contracts reach it through the shared resolver
box(ax, x + 1.40, 1.36, 0.58, 0.60, tint="blue", round_=0.05, lw=1.1)
t(x + 1.69, 1.86, "answer", size=6.2, ha="center", weight="bold", color=TINTS["blue"][2])
for j, (lab, tn) in enumerate([("avail.", "green"), ("unres.", "yellow"), ("unavail.", "red")]):
    f, e, _ = TINTS[tn]
    ax.add_patch(FancyBboxPatch((x + 1.46, 1.66 - j * 0.12), 0.46, 0.10, boxstyle="round,pad=0,rounding_size=0.02",
                                fc=f, ec=e, lw=0.6, zorder=5))
    t(x + 1.69, 1.71 - j * 0.12, lab, size=5.0, ha="center", weight="bold")
t(x + w, 1.27, "contracts: via the shared resolver", size=4.9, ha="right", style="italic", color=GREY)
down(x + 1.69, 1.22, 1.10, "blue")
# metrics
node(x, 0.62, w, 0.46, "Scores (code only, no LLM judge)",
     ["accuracy, strict and practical", "false-safe, false certification", "pair accuracy, bootstrap CIs"], "green", lsize=5.5)
# locked test
ax.add_patch(FancyBboxPatch((x, 0.10), w, 0.40, boxstyle="round,pad=0,rounding_size=0.04", fc="#F4F4F4", ec=RED,
                            lw=1.0, ls=(0, (3, 2)), zorder=2))
t(x + 0.06, 0.40, "Locked test: RoutePIT-Hard", size=6.2, weight="bold", color=RED)
t(x + 0.06, 0.27, "non-author providers,", size=5.3, style="italic")
t(x + 0.06, 0.16, "arms fixed before any case", size=5.3, style="italic")

fig.canvas.draw()
r = fig.canvas.get_renderer()
inv = ax.transData.inverted()
for tt in ax.texts:
    (bx0, by0), (bx1, by1) = inv.transform(tt.get_window_extent(r).get_points())
    if bx0 < -0.01 or bx1 > W + 0.01 or by0 < -0.01 or by1 > H + 0.01:
        print("OFF-CANVAS", repr(tt.get_text()[:30]))
save(fig, HERE / "fig3_workflow")
print("wrote", HERE / "fig3_workflow.pdf")
