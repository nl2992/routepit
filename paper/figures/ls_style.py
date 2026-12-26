"""Panel helpers in the style of the LatentStream schematics the authors chose as the target for the process figures:
pastel panels with a dashed same-hue border and a bold "(a) Title" header inside the top-left corner, rows of small
square tokens for structured content, chevron ribbons for an ordered scale, stacked cards for a stored artifact,
dashed sub-boxes inside a panel, a snowflake for frozen (code-only) parts and a sparkle for the LLM call, and an
italic one-line takeaway strip along the bottom."""
from __future__ import annotations

import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle

from figstyle import PALETTE, TINTS

INK = PALETTE["ink"]
SNOW, SPARK = "\u2744", "\u2726"


def lighten(c, k=0.55):
    """Blend a colour toward white (k = share of white)."""
    return tuple((1 - k) * np.array(to_rgb(c)) + k)


def panel(ax, x, y, w, h, title, tint, size=8.4):
    """Dashed rounded panel with a pale fill and a bold header inside its top-left corner."""
    f, e, tc = TINTS[tint]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.07", fc=lighten(f, 0.45),
                                ec=e, lw=1.0, ls=(0, (4, 2.5)), zorder=1))
    ax.text(x + 0.08, y + h - 0.07, title, ha="left", va="top", fontsize=size, weight="bold", color=tc, zorder=6)


def subbox(ax, x, y, w, h, tint="grey", dashed=True, fill="white", lw=0.8, r=0.04, z=2):
    e = TINTS[tint][1]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fill, ec=e, lw=lw,
                                ls=(0, (3, 2)) if dashed else "-", zorder=z))


def tokens(ax, x, y, n, tint, s=0.085, gap=0.025, hatch=None, z=5):
    """A row of n small square tokens (left edge x, vertical centre y)."""
    f, e, _ = TINTS[tint]
    for i in range(n):
        ax.add_patch(Rectangle((x + i * (s + gap), y - s / 2), s, s, fc=f, ec=e, lw=0.7, hatch=hatch, zorder=z))
    return x + n * (s + gap)


def chevrons(ax, x, y, w, h, labels, tints, size=7.2, point=0.09):
    """A ribbon of chevrons, left to right, one label each."""
    n = len(labels)
    cw = w / n
    for i, (lab, tn) in enumerate(zip(labels, tints)):
        f, e, tc = TINTS[tn]
        x0 = x + i * cw
        notch = point if i > 0 else 0.0
        pts = [(x0, y), (x0 + cw, y), (x0 + cw + point, y + h / 2), (x0 + cw, y + h), (x0, y + h), (x0 + notch, y + h / 2)]
        ax.add_patch(Polygon(pts, closed=True, fc=f, ec=e, lw=0.8, zorder=4))
        ax.text(x0 + cw / 2 + notch / 2, y + h / 2, lab, ha="center", va="center", fontsize=size, color=tc,
                weight="bold", zorder=6)


def cards(ax, x, y, w, h, tint, n=3, dx=0.05, dy=0.05):
    """n offset cards (a stack); returns the front card's lower-left corner."""
    f, e, _ = TINTS[tint]
    for i in reversed(range(n)):
        ax.add_patch(FancyBboxPatch((x + i * dx, y + i * dy), w, h, boxstyle="round,pad=0,rounding_size=0.04",
                                    fc="white" if i == 0 else lighten(f, 0.3), ec=e, lw=0.9, zorder=3 + (n - i)))
    return x, y


def trapezoid(ax, x, y, w, hl, hr, tint, z=4):
    """Transform stage: tall side on the left, short side on the right, vertically centred on y."""
    f, e, _ = TINTS[tint]
    ax.add_patch(Polygon([(x, y - hl / 2), (x + w, y - hr / 2), (x + w, y + hr / 2), (x, y + hl / 2)], closed=True,
                         fc=f, ec=e, lw=1.1, zorder=z))


def takeaway(ax, x, y, w, h, text, tint="green", size=8.0):
    f, e, tc = TINTS[tint]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.06", fc=lighten(f, 0.25), ec=e,
                                lw=1.0, ls=(0, (4, 2.5)), zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=size, style="italic", color=tc, zorder=6)
