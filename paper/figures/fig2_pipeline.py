"""Figure 2: RoutePIT at a glance, illustrated after the KPES overview figure (fig1_schematic) and the LatentStream
samples. Top: the typed semantics in three illustrated panels, each with a hand-lettered takeaway. (a) a stated
time's wording sets its timing type and the bounds it gives (the paper's own examples); (b) possession, permission and
validation are separate three-valued parts joined by AND; (c) unknown stays unknown under strong Kleene AND.
(d) compile once per route (one LLM call), answer every later question in code; a direct prompt is the option without
compiling. Banner numbers: Section 7 (126 of 126 with no false-safe call; no contract false-safe call on the 58 real
records). Glyphs from sketch.py."""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sketch import (GREY, HAND, INK, MODEL, NAVY, NAVY_L, SYM, TEAL, TEAL_L, VIOLET,  # noqa: E402
                    VIOLET_L, answer, arrow, bubble, canvas, card, check_canvas, chip3, cylinder, doc_stack, flame,
                    flow, frame, gear, head, magnifier, padlock, shield, snowflake, style, text, title, tray)
from matplotlib.patches import Circle, FancyBboxPatch, Polygon, Rectangle  # noqa: E402

style()
W, H = 63.0, 36.0
fig, ax = canvas(H, W)
TOP = 20.6

# ============================== (a) timing type ==============================
frame(ax, 0.3, TOP, 20.3, 15.1, TEAL, "#F2F8F8")
title(ax, 10.45, 34.4, "(a) How firm is a stated time?", fs=8.6)
rows = [("always by 10:05", "guaranteed", TEAL), ("goes live at 10:00", "scheduled", NAVY),
        ("typically 1\u20133 min", "typical", VIOLET)]
for i, (q, typ, c) in enumerate(rows):
    y = 31.0 - 3.2 * i
    bubble(ax, 1.0, y - 1.0, 9.0, 2.1, f"\u201c{q}\u201d")
    flow(ax, 10.3, y, 11.4, y, lw=0.9)
    title(ax, 15.6, y + 0.7, typ, c=c, fs=7.4)
    ax.plot([11.8, 19.6], [y - 0.55] * 2, color="#9A9A9A", lw=0.7, zorder=3)
    ax.plot([13.4, 13.4], [y - 0.95, y - 0.15], color=INK, lw=1.0, zorder=5)  # lower bound tick
    if typ == "guaranteed":
        ax.add_patch(Rectangle((13.4, y - 0.8), 3.8, 0.5, fc=TEAL_L, ec=TEAL, lw=0.9, zorder=4))
        ax.plot([17.2, 17.2], [y - 0.95, y - 0.15], color=INK, lw=1.0, zorder=5)
        text(ax, 12.7, y - 1.05, "\u2113", fs=7.4, style="italic")
        text(ax, 18.05, y - 1.25, "u", fs=7.4, style="italic")
    else:
        fc = NAVY_L if typ == "scheduled" else VIOLET_L
        ax.add_patch(Polygon([(13.4, y - 0.8), (18.6, y - 0.8), (19.2, y - 0.55), (18.6, y - 0.3), (13.4, y - 0.3)],
                             closed=True, fc=fc, ec=c, lw=0.9, ls=(0, (3, 1.5)), zorder=4))
        text(ax, 12.7, y - 1.05, "\u2113", fs=7.4, style="italic")
        text(ax, 19.7, y - 0.55, "?", fs=7.4, c=c, fontweight="bold")
title(ax, 10.45, 21.6, "A schedule is not a guarantee", c=TEAL, fs=7.8)

# ============================== (b) three parts ==============================
frame(ax, 21.35, TOP, 20.3, 15.1, VIOLET, "#F7F2F9")
title(ax, 31.5, 34.4, "(b) Three separate questions", fs=8.6)
parts = [(25.0, tray, NAVY, NAVY_L, "A", "have the\nrecord by t?"),
         (31.5, padlock, TEAL, TEAL_L, "P", "may this\nrecipient use it?"),
         (38.0, shield, VIOLET, VIOLET_L, "V", "checks\ndone?")]
for x, glyph, c, fc, k, q in parts:
    glyph(ax, x, 30.2, 1.2, c=c, fc=fc)
    title(ax, x - 2.2, 32.0, k, c=c, fs=8.6)
    text(ax, x, 26.6, q, fs=7.0)
    flow(ax, x, 25.2, 31.5 + (x - 31.5) * 0.16, 24.15, lw=0.8)
ax.add_patch(Circle((31.5, 23.45), 0.7, fc="white", ec=NAVY, lw=1.2, zorder=6))
text(ax, 31.5, 23.45, "$\\wedge$", fs=9, c=NAVY, fontweight="bold")
text(ax, 34.6, 23.45, "strong Kleene", fs=7.0, c=NAVY, ha="left", style="italic")
title(ax, 31.5, 21.4, "Usable only if all three hold", c=VIOLET, fs=7.8)

# ============================== (c) unknown stays unknown ==============================
frame(ax, 42.4, TOP, 20.3, 15.1, NAVY, "#F1F6FC")
title(ax, 52.55, 34.4, "(c) Unknown stays unknown", fs=8.6)
cases = [("TTT", "available"), ("TUT", "unresolved"), ("TFU", "unavailable")]
for i, (vals, lab) in enumerate(cases):
    y = 31.0 - 3.2 * i
    for j, v in enumerate(vals):
        chip3(ax, 44.0 + 2.9 * j, y, v)
        if j < 2:
            text(ax, 45.45 + 2.9 * j, y, "$\\wedge$", fs=8.0, c=INK)
    flow(ax, 50.9, y, 52.0, y, lw=0.9)
    answer(ax, 52.2, y - 1.05, 9.7, 2.1, lab, fs=7.0)
title(ax, 52.55, 21.6, "UNRESOLVED is a correct answer", c=NAVY, fs=7.8)

# ============================== (d) compile once, answer in code ==============================
frame(ax, 0.3, 0.3, 62.4, 19.9, NAVY, "#F1F7FD")
title(ax, 1.6, 18.85, "(d) Compile once per route, then answer every question in code", fs=8.6, ha="left")
# inputs
doc_stack(ax, 2.8, 12.2, 2.4, 3.0)
text(ax, 5.2, 11.2, "route docs, hashed", fs=7.0)
card(ax, 1.3, 7.4, 8.6, 2.9, fc=TEAL_L, ec=TEAL, r=0.6)
title(ax, 5.6, 9.25, "typed semantics", c=TEAL, fs=7.2)
text(ax, 5.6, 8.15, "rules of (a)\u2013(c)", fs=7.0)
# compiler
flow(ax, 7.6, 13.4, 11.8, 12.2)
flow(ax, 10.0, 8.9, 11.8, 10.6)
head(ax, 13.7, 11.4, 1.05)
flame(ax, 15.7, 13.6, 0.5)
text(ax, 13.7, 8.4, "compiler:\none call\nper route", fs=7.0)
arrow(ax, 16.3, 11.4, 2.2, c=VIOLET)
# contract card
card(ax, 18.7, 6.6, 12.6, 9.6, fc="white", ec=VIOLET, lw=1.2, r=0.8)
title(ax, 25.0, 15.1, "contract", c=VIOLET, fs=8.0)
fields = [("A", NAVY, "modality + bounds"), ("P", TEAL, "scoped policies"), ("V", VIOLET, "validation step")]
for i, (k, c, lab) in enumerate(fields):
    y = 13.2 - 2.0 * i
    ax.add_patch(FancyBboxPatch((19.4, y - 0.65), 1.3, 1.3, boxstyle="round,pad=0,rounding_size=0.25", fc=c, ec=c,
                                zorder=5))
    text(ax, 20.05, y, k, fs=7.4, c="white", fontweight="bold")
    text(ax, 21.2, y + 0.15, lab, fs=7.0, ha="left")
    ax.add_patch(Rectangle((21.2, y - 0.62), 4.9, 0.32, fc="#FFE58A", ec="none", alpha=0.85, zorder=4))  # quote
text(ax, 19.4, 7.4, "each claim quoted", fs=7.0, ha="left", style="italic", c=GREY)
magnifier(ax, 29.2, 12.0, 0.6)  # checker unit: centred on rows P and V
text(ax, 29.2, 10.3, "checker", fs=7.0, c=TEAL)
snowflake(ax, 29.2, 9.1, 0.42)
# store
arrow(ax, 31.7, 11.4, 2.4, c=VIOLET)
cylinder(ax, 34.4, 7.2, 6.2, 8.4, VIOLET, VIOLET_L, lid=1.6)
text(ax, 37.5, 11.9, "one per\nroute and\ndoc version", fs=7.0)
text(ax, 37.5, 9.0, "new docs:\nrecompile", fs=7.0, c=VIOLET, style="italic")
# questions
for i in range(3):
    card(ax, 42.6 + 0.45 * i, 13.2 + 0.4 * i, 8.4, 2.4, fc="white", ec=INK, lw=0.8, r=0.4, z=5 + i)
text(ax, 47.7, 15.2, "route, recipient,\npurpose, time t", fs=7.0, z=9)
title(ax, 47.2, 17.35, "every later question", c=INK, fs=7.4)
# resolver
flow(ax, 40.9, 10.0, 49.4, 10.0, c=VIOLET, lw=1.0)
flow(ax, 47.2, 13.0, 50.2, 11.5, lw=0.9)
gear(ax, 51.3, 10.0, 1.5)
snowflake(ax, 51.3, 10.0, 0.42, z=9)
text(ax, 51.3, 7.25, "resolver\n(code)", fs=7.0)
for i, lab in enumerate(["available", "unresolved", "unavailable"]):
    y = 12.8 - 2.55 * i
    flow(ax, 53.0, 10.0, 54.0, y, lw=0.7)
    answer(ax, 54.2, y - 0.9, 8.2, 1.8, lab, fs=7.0)
# direct-prompt option
card(ax, 1.3, 3.55, 60.4, 2.4, fc="white", ec=MODEL, lw=0.9, r=0.6, dashed=True, z=2)
title(ax, 2.0, 4.75, "Without compiling:", c=MODEL, fs=7.4, ha="left")
text(ax, 13.4, 4.75, "semantics + docs + question in one prompt", fs=7.0, ha="left")
flow(ax, 34.0, 4.75, 35.4, 4.75, lw=0.8)
head(ax, 36.7, 4.6, 0.5)
flame(ax, 38.0, 5.35, 0.4)
flow(ax, 38.6, 4.75, 40.0, 4.75, lw=0.8)
text(ax, 40.3, 4.75, "one LLM call per question, same answers", fs=7.0, ha="left")
# banner
card(ax, 1.3, 0.8, 60.4, 2.3, fc="#DCEBFA", ec=NAVY, r=0.8, dashed=True, z=3)
text(ax, 31.5, 1.95, "126 of 126 with no false-safe call  \u00b7  deepseek-flash contracts: none at a labelled time on any of 58 real records", fs=7.4, c=NAVY, fontweight="bold", fontfamily=HAND)
# legend
flame(ax, 49.4, 18.85, 0.5)
text(ax, 50.2, 18.85, "LLM call", fs=7.0, ha="left")
snowflake(ax, 55.2, 18.85, 0.42)
text(ax, 56.0, 18.85, "code only", fs=7.0, ha="left")

check_canvas(fig, ax, W, H)
for ext in ("pdf", "png"):
    fig.savefig(HERE / f"fig2_pipeline.{ext}", bbox_inches="tight", pad_inches=0, dpi=300, facecolor="white")
print("wrote", HERE / "fig2_pipeline.pdf")
