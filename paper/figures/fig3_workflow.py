"""Figure (appendix): the full RoutePIT process, illustrated after the KPES overview figures and the LatentStream
samples (dashed tinted panels, hand-lettered titles and takeaways, glyphs from sketch.py). Counts are from the paper
(Section 4 and Table splits): 718 items in six splits; 592 real and perturbation items checked by the first annotator;
119 items and 52 pair items relabelled blind (kappa 0.65 strict, 0.85 practical); 15 extra items adjudicated."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sketch import (GREEN, GREEN_L, GREY, INK, MODEL, NAVY, NAVY_L, RED, TEAL, TEAL_L, VIOLET, VIOLET_L,  # noqa: E402
                    arrow, canvas, card, check_canvas, chip3, cylinder, doc, doc_stack, flame, flow, frame, head,
                    padlock, person, poly, snowflake, style, text, title)
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle  # noqa: E402

style()
W, H = 63.0, 30.0
fig, ax = canvas(H, W)


def scale_icon(cx, cy, s=1.0, c=NAVY):
    """Balance scale: adjudication."""
    ax.plot([cx, cx], [cy - 0.9 * s, cy + 0.8 * s], color=c, lw=1.2, zorder=7)
    ax.plot([cx - 1.0 * s, cx + 1.0 * s], [cy + 0.6 * s] * 2, color=c, lw=1.2, zorder=7)
    ax.plot([cx - 0.5 * s, cx + 0.5 * s], [cy - 0.9 * s] * 2, color=c, lw=1.2, zorder=7)
    for sx in (-1, 1):
        x0 = cx + sx * 1.0 * s
        ax.plot([x0 - 0.35 * s, x0, x0 + 0.35 * s], [cy - 0.1 * s, cy + 0.6 * s, cy - 0.1 * s], color=c, lw=0.7, zorder=7)
        poly(ax, [(x0 - 0.45 * s, cy - 0.1 * s), (x0 + 0.45 * s, cy - 0.1 * s), (x0 + 0.25 * s, cy - 0.35 * s),
                  (x0 - 0.25 * s, cy - 0.35 * s)], fc=NAVY_L, ec=c, lw=0.8, z=7)


# ================================ (a) build ================================
frame(ax, 0.3, 0.3, 20.3, 29.4, TEAL, "#F2F8F8")
title(ax, 10.45, 28.4, "(a) Build the benchmark", fs=8.6)
cylinder(ax, 1.4, 20.6, 5.0, 5.8, TEAL, TEAL_L, lid=1.3)
text(ax, 3.9, 22.9, "docs,\nhashed", fs=7.0)
doc_stack(ax, 7.4, 21.9, 2.0, 2.6, c=INK)
text(ax, 9.7, 21.0, "public records", fs=7.0, va="top")
arrow(ax, 11.6, 23.5, 2.4, c=TEAL)
card(ax, 14.3, 20.4, 5.7, 6.0, fc="white", ec=TEAL, lw=1.0, r=0.6)
title(ax, 17.15, 25.6, "base case", c=TEAL, fs=7.4)
for i, f in enumerate(["route", "recipient", "purpose", "cutoff"]):
    y = 24.4 - 1.05 * i
    ax.add_patch(FancyBboxPatch((14.8, y - 0.42), 4.7, 0.84, boxstyle="round,pad=0,rounding_size=0.2", fc=TEAL_L,
                                ec="none", zorder=4))
    text(ax, 17.15, y, f, fs=7.0)
flow(ax, 17.15, 20.2, 17.15, 19.4, lw=0.9)
title(ax, 8.6, 17.9, "minimal pairs: change one field", c=INK, fs=7.4)
for x, rt, hl in [(1.6, "route A", False), (11.6, "route B", True)]:
    card(ax, x, 13.2, 7.4, 3.9, fc="white", ec=INK, lw=0.9, r=0.5)
    ax.add_patch(Rectangle((x + 0.5, 15.35), 6.4, 1.0, fc="#FFE58A" if hl else "#EEEEEE", ec="none", zorder=4))
    text(ax, x + 3.7, 15.85, rt, fs=7.0, fontweight="bold" if hl else "normal")
    text(ax, x + 3.7, 14.2, "same record", fs=7.0, c=GREY)
flow(ax, 9.3, 15.15, 11.3, 15.15, lw=0.9)
flow(ax, 11.3, 15.15, 9.3, 15.15, lw=0.9)
text(ax, 10.3, 12.5, "or view mode, or stamp precision", fs=7.0, c=GREY, style="italic")
splits = [("pilot", 181, GREEN, GREEN_L), ("held-out", 86, TEAL, TEAL_L), ("transfer", 95, NAVY, NAVY_L),
          ("pert. 1", 120, GREY, "#EEEEEE"), ("pert. 2", 110, GREY, "#EEEEEE"), ("modality", 126, VIOLET, VIOLET_L)]
x0, bw, tot = 1.4, 18.4, 718
cur = x0
for i, (lab, n, c, fc) in enumerate(splits):
    ww = bw * n / tot
    ax.add_patch(Rectangle((cur, 8.7), ww, 2.0, fc=fc, ec=c, lw=0.9, zorder=4))
    text(ax, cur + ww / 2, 9.7, str(n), fs=7.0, c=c, fontweight="bold")
    low = i % 2 == 1
    if low:
        ax.plot([cur + ww / 2] * 2, [8.7, 7.0], color=GREY, lw=0.5, zorder=3)
    text(ax, cur + ww / 2, 6.5 if low else 7.9, lab, fs=7.0, c=GREY)
    cur += ww
xr = x0 + bw * 362 / tot
ax.plot([x0, xr - 0.2], [5.2] * 2, color=GREEN, lw=1.1)
ax.plot([xr + 0.2, x0 + bw], [5.2] * 2, color=VIOLET, lw=1.1, ls=(0, (3, 1.5)))
text(ax, (x0 + xr) / 2, 4.3, "real documentation", fs=7.0, c=GREEN, style="italic")
text(ax, (xr + x0 + bw) / 2, 4.3, "synthetic providers", fs=7.0, c=VIOLET, style="italic")
title(ax, 10.45, 1.6, "718 items in six splits", c=TEAL, fs=7.8)

# ================================ (b) label ================================
frame(ax, 21.35, 0.3, 20.3, 29.4, VIOLET, "#F7F2F9")
title(ax, 31.5, 28.4, "(b) Label by people", fs=8.6)
doc(ax, 22.5, 23.7, 2.2, 2.8, c=GREY)
ax.plot([24.3, 25.3], [24.2, 25.6], color=MODEL, lw=2.4, zorder=8, solid_capstyle="round")  # pencil
title(ax, 26.0, 25.4, "Draft labels", c=GREY, fs=7.4, ha="left", va="baseline")
for j, line in enumerate(["from explicit rules or hand", "contracts, with cited spans"]):
    text(ax, 26.0, 24.2 - 1.15 * j, line, fs=7.0, ha="left", va="baseline", style="italic")
rows = [(19.2, GREEN, GREEN_L, "1", "First annotator (author)", "checks all 592 real and\nperturbation items", False),
        (13.4, TEAL, TEAL_L, "2", "Blind second annotator", "119 items + 52 pair items\n\u03ba 0.65 strict, 0.85 practical", True),
        (7.6, NAVY, NAVY_L, "3", "Third annotator adjudicates", "disagreements + 15 items\nunder the same rules", False)]
prev = 23.3
for y, c, fc, k, ttl, sub, blind in rows:
    flow(ax, 23.6, prev, 23.6, y + 2.05, lw=0.9)
    person(ax, 23.6, y + 0.3, 1.0, c=c, fc=fc)
    if blind:
        ax.add_patch(Rectangle((22.8, y + 0.62), 1.6, 0.36, fc=c, ec=c, zorder=6))  # blindfold
    ax.add_patch(Circle((25.05, y + 1.55), 0.42, fc=c, ec="white", lw=0.6, zorder=7))
    text(ax, 25.05, y + 1.55, k, fs=7.0, c="white", fontweight="bold", z=9)
    title(ax, 26.0, y + 1.0, ttl, c=c, fs=7.4, ha="left", va="baseline")
    for j, line in enumerate(sub.split("\n")):  # fixed baselines: same title-to-subtitle offset in all blocks
        text(ax, 26.0, y - 0.2 - 1.15 * j, line, fs=7.0, ha="left", va="baseline", style="italic")
    prev = y - 1.0
scale_icon(39.4, 7.0, 0.8)
for x, lab in [(22.5, "strict label"), (31.9, "practical label")]:
    card(ax, x, 3.6, 8.6, 1.9, fc=NAVY_L, ec=NAVY, lw=1.0, r=0.5)
    text(ax, x + 4.3, 4.55, lab, fs=7.2, c=NAVY, fontweight="bold")
text(ax, 31.5, 2.75, "assumptions frozen before any run", fs=7.0, c=GREY, style="italic")
title(ax, 31.5, 1.4, "Every label is written by people", c=VIOLET, fs=7.8)

# ================================ (c) evaluate ================================
frame(ax, 42.4, 0.3, 20.3, 29.4, NAVY, "#F1F6FC")
title(ax, 52.55, 28.4, "(c) Score against the labels", fs=8.6)
systems = [("Route-blind", "scalar or route-agnostic", GREY), ("Null contract", "reads no documentation", GREY),
           ("Direct prompts", "plain, docs-first, typed", MODEL), ("Compiled contracts", "unchecked, reject, repair", VIOLET)]
for i, (a_, b_, c) in enumerate(systems):
    y = 25.6 - 2.55 * i
    card(ax, 43.0, y - 1.1, 15.2, 2.2, fc="white", ec=c, lw=0.9, r=0.45)
    if i == 2:
        head(ax, 44.28, y - 0.05, 0.38)
        flame(ax, 45.2, y + 0.55, 0.42)
    elif i == 3:
        doc(ax, 43.75, y - 0.75, 1.15, 1.45, c=VIOLET, lines=2)
    elif i == 1:
        doc(ax, 43.75, y - 0.75, 1.15, 1.45, c=GREY, lines=0)
    else:
        ax.add_patch(Rectangle((43.7, y - 0.25), 1.6, 0.5, fc="#DDDDDD", ec=GREY, lw=0.8, zorder=5))
    text(ax, 45.8, y + 0.42, a_, fs=7.0, ha="left", fontweight="bold", c=c if c != GREY else INK)
    text(ax, 45.8, y - 0.5, b_, fs=7.0, ha="left", style="italic")
    flow(ax, 58.2, y, 58.5, y, lw=0.8, head=False)
ax.plot([58.5, 58.5], [25.6 - 2.55 * 3, 25.6], color=INK, lw=0.8, zorder=4)  # one bracket over all systems
flow(ax, 58.5, 21.8, 59.4, 21.8, lw=0.8)
text(ax, 60.45, 26.25, "answer", fs=7.0, fontweight="bold", c=NAVY)
for j, v in enumerate("TUF"):
    chip3(ax, 60.45, 24.2 - 2.4 * j, v)
arrow(ax, 52.55, 16.8, 1.6, c=GREEN, direction="down")
card(ax, 43.1, 8.6, 18.9, 6.4, fc=GREEN_L, ec=GREEN, lw=1.1, r=0.6)
title(ax, 43.55, 14.0, "Scores: code only, no LLM judge", c=GREEN, fs=7.3, ha="left")
snowflake(ax, 60.95, 14.0, 0.42)
for k, v in enumerate([0.55, 0.9, 0.35, 0.75]):
    ax.add_patch(Rectangle((44.0 + 0.75 * k, 9.4), 0.55, 3.2 * v, fc=GREEN if k % 2 else "#9CC9A7", ec="none", zorder=5))
ax.plot([43.8, 47.1], [9.4, 9.4], color=INK, lw=0.6, zorder=6)
text(ax, 47.7, 11.3, "accuracy, strict + practical\nfalse-safe, false certification\npair accuracy, bootstrap CIs",
     fs=7.0, ha="left", linespacing=1.3)
card(ax, 43.1, 3.0, 18.9, 4.7, fc="#FBF3F3", ec=RED, lw=1.0, r=0.6, dashed=True)
padlock(ax, 45.0, 5.6, 0.85, c=RED, fc="#F8D9D5")
title(ax, 46.8, 6.7, "Locked test: RoutePIT-Hard", c=RED, fs=7.4, ha="left")
text(ax, 46.8, 4.75, "non-author providers,\narms fixed before any case", fs=7.0, ha="left", style="italic")
title(ax, 52.55, 1.4, "Scored by code, never by an LLM", c=NAVY, fs=7.8)

# hand-offs between panels
arrow(ax, 19.9, 17.0, 2.0, c=TEAL)
arrow(ax, 40.9, 11.8, 2.6, c=VIOLET)

check_canvas(fig, ax, W, H)
for ext in ("pdf", "png"):
    fig.savefig(HERE / f"fig3_workflow.{ext}", bbox_inches="tight", pad_inches=0, dpi=300, facecolor="white")
print("wrote", HERE / "fig3_workflow.pdf")
