"""Illustrated schematic kit for the RoutePIT process figures, after the KPES overview figures
(kpes-knowledge-collapse/paper/figures/schematic.py) and the LatentStream samples: dashed tinted panels with
hand-lettered titles, gradient block arrows, model heads, database cylinders, hatched tokens, flame (LLM call) and
snowflake (code only) markers, plus RoutePIT glyphs drawn here: documents, padlock, inbox tray, shield check, gear,
magnifier, speech bubbles and three-valued chips. Canvas units are tenths of an inch: width 63 is the ACL text width,
so font sizes print as given."""
from __future__ import annotations

import matplotlib
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, Circle, Ellipse, FancyBboxPatch, Polygon, Rectangle, Wedge

FULL = 6.3
INK = "#222222"
GREY = "#555555"
NAVY, NAVY_L = "#0F4D92", "#E7EFF8"
TEAL, TEAL_L = "#24666D", "#E3F1F2"
VIOLET, VIOLET_L = "#5B2C6F", "#F1EAF5"
GREEN, GREEN_L = "#2F7D4A", "#E9F5E8"
AMBER, AMBER_L = "#A26F00", "#FBF0D2"
RED, RED_L = "#B64342", "#FBEAE8"
MODEL, MODEL_L = "#B86A2E", "#FBE6D3"
HAND = ["Comic Sans MS", "Arial"]
MONO = dict(fontfamily="DejaVu Sans Mono")
SYM = dict(fontfamily="DejaVu Sans")
FLOOR = 7.0


def style():
    plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Arial", "DejaVu Sans"],
                         "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
                         "pdf.fonttype": 42, "hatch.linewidth": 0.6})


def canvas(height, width=63.0):
    fig = plt.figure(figsize=(FULL * width / 63.0, FULL * height / 63.0))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis("off")
    return fig, ax


def text(ax, x, y, s, fs=7.0, c=INK, ha="center", va="center", z=8, **kw):
    kw.setdefault("linespacing", 1.18)
    if "fontfamily" not in kw:
        kw["fontfamily"] = ["Arial", "DejaVu Sans"]
    return ax.text(x, y, s, fontsize=max(fs, FLOOR), color=c, ha=ha, va=va, zorder=z, **kw)


def title(ax, x, y, s, c=INK, fs=7.8, **kw):
    kw.setdefault("fontfamily", HAND)
    return text(ax, x, y, s, fs=fs, c=c, fontweight="bold", **kw)


def card(ax, x, y, w, h, fc="white", ec=INK, lw=0.9, r=0.8, dashed=False, z=2):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0,rounding_size={r}", fc=fc, ec=ec, lw=lw,
                                ls=(0, (4, 2)) if dashed else "-", zorder=z))


def frame(ax, x, y, w, h, c, fill, r=1.2):
    card(ax, x, y, w, h, fc=fill, ec=c, lw=1.1, r=r, dashed=True, z=0.5)


def poly(ax, pts, fc="white", ec=INK, lw=0.9, z=3, **kw):
    ax.add_patch(Polygon(pts, closed=True, fc=fc, ec=ec, lw=lw, zorder=z, joinstyle="round", **kw))


def _gradient(ax, pts, c0, c1, direction, z):
    xs, ys = zip(*pts)
    n = 96
    t = np.linspace(0, 1, n)
    ramp = np.broadcast_to(t[None, :] if direction == "x" else t[:, None], (n, n))
    a, b = np.array(matplotlib.colors.to_rgb(c0)), np.array(matplotlib.colors.to_rgb(c1))
    lim = ax.get_xlim(), ax.get_ylim()
    im = ax.imshow(a + (b - a) * ramp[..., None], extent=(min(xs), max(xs), min(ys), max(ys)), origin="lower",
                   aspect="auto", zorder=z)
    patch = Polygon(pts, closed=True, fc="none", ec=INK, lw=0.6, zorder=z + 0.1)
    ax.add_patch(patch)
    im.set_clip_path(patch)
    ax.set_xlim(*lim[0])
    ax.set_ylim(*lim[1])


def arrow(ax, x, y, length, thick=1.5, c=NAVY, direction="right", z=3):
    """Block arrow from its tail at (x, y), shaded from the stream colour to white."""
    s, hw, hl = thick * 0.27, thick / 2, min(0.45 * length, 1.1)
    u = [(0, -s), (length - hl, -s), (length - hl, -hw), (length, 0), (length - hl, hw), (length - hl, s), (0, s)]
    light = "#F4F6F8"
    if direction == "right":
        _gradient(ax, [(x + a, y + b) for a, b in u], c, light, "x", z)
    elif direction == "down":
        _gradient(ax, [(x + b, y - a) for a, b in u], light, c, "y", z)
    else:
        _gradient(ax, [(x + b, y + a) for a, b in u], c, light, "y", z)


def flow(ax, x0, y0, x1, y1, c=INK, lw=0.8, dashed=False, head=True, rad=0.0, z=4):
    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), zorder=z,
                arrowprops=dict(arrowstyle="-|>" if head else "-", color=c, lw=lw, mutation_scale=7, shrinkA=0,
                                shrinkB=0, ls=(0, (3, 2)) if dashed else "-", connectionstyle=f"arc3,rad={rad}"))


def head(ax, cx, cy, s=1.0, c=MODEL, fc=MODEL_L, z=4):
    """Model head: antenna, ears, rounded face, two eyes (KPES)."""
    w, h = 2.4 * s, 2.0 * s
    ax.plot([cx, cx], [cy + h / 2, cy + h / 2 + 0.5 * s], color=c, lw=0.9, zorder=z)
    ax.add_patch(Circle((cx, cy + h / 2 + 0.62 * s), 0.23 * s, fc=c, ec=c, zorder=z))
    for sx in (-1, 1):
        ax.add_patch(Rectangle((cx + sx * w / 2 - 0.19 * s, cy - 0.35 * s), 0.38 * s, 0.7 * s, fc=c, ec=c, zorder=z - 0.1))
    ax.add_patch(FancyBboxPatch((cx - w / 2, cy - h / 2), w, h, boxstyle=f"round,pad=0,rounding_size={0.55 * s}",
                                fc=fc, ec=c, lw=1.0, zorder=z))
    for sx in (-1, 1):
        ax.add_patch(Circle((cx + sx * 0.5 * s, cy + 0.16 * s), 0.25 * s, fc="white", ec=c, lw=0.7, zorder=z + 0.1))
        ax.add_patch(Circle((cx + sx * 0.5 * s, cy + 0.16 * s), 0.1 * s, fc=c, ec=c, zorder=z + 0.2))
    ax.plot([cx - 0.4 * s, cx + 0.4 * s], [cy - 0.48 * s] * 2, color=c, lw=0.8, zorder=z + 0.1)


def person(ax, cx, cy, s=1.0, c=TEAL, fc=TEAL_L, z=4):
    """Annotator: head and shoulders."""
    ax.add_patch(Wedge((cx, cy - 0.9 * s), 1.15 * s, 0, 180, fc=fc, ec=c, lw=1.0, zorder=z))
    ax.add_patch(Circle((cx, cy + 0.45 * s), 0.62 * s, fc=fc, ec=c, lw=1.0, zorder=z + 0.1))


def snowflake(ax, x, y, r=0.75, c="#2C8FD6", z=8):
    for a in np.arange(0, np.pi, np.pi / 3):
        dx, dy = r * np.cos(a), r * np.sin(a)
        ax.plot([x - dx, x + dx], [y - dy, y + dy], color=c, lw=1.0, zorder=z, solid_capstyle="round")
        for s in (-1, 1):
            bx, by = x + s * 0.6 * dx, y + s * 0.6 * dy
            for turn in (-0.8, 0.8):
                ax.plot([bx, bx + s * 0.32 * r * np.cos(a + turn)], [by, by + s * 0.32 * r * np.sin(a + turn)],
                        color=c, lw=0.7, zorder=z)


def flame(ax, x, y, r=0.8, z=8):
    outer = [(0, 1.15), (.28, .55), (.62, .75), (.55, .2), (.75, -.2), (.55, -.7), (0, -.95), (-.55, -.7),
             (-.72, -.15), (-.45, .3), (-.3, .05), (-.25, .6)]
    inner = [(0.02, .25), (.3, -.25), (.28, -.62), (0, -.8), (-.28, -.62), (-.3, -.28)]
    for pts, c in ((outer, "#E8622C"), (inner, "#FFC233")):
        ax.add_patch(Polygon([(x + r * a, y + r * b) for a, b in pts], closed=True, fc=c, ec="none", zorder=z))


def cylinder(ax, x, y, w, h, c, fill, lid=1.5, z=2):
    cx = x + w / 2
    ax.add_patch(Ellipse((cx, y + lid / 2), w, lid, fc=fill, ec=c, lw=1.0, zorder=z))
    ax.add_patch(Rectangle((x, y + lid / 2), w, h - lid, fc=fill, ec="none", zorder=z + 0.1))
    for px in (x, x + w):
        ax.plot([px, px], [y + lid / 2, y + h - lid / 2], color=c, lw=1.0, zorder=z + 0.2)
    ax.add_patch(Ellipse((cx, y + h - lid / 2), w, lid, fc="white", ec=c, lw=1.0, zorder=z + 0.3))


def doc(ax, x, y, w=2.2, h=2.8, c=INK, fc="white", lines=3, z=5):
    """Document with a folded corner (lower-left corner at x, y)."""
    k = 0.28 * w
    poly(ax, [(x, y), (x + w, y), (x + w, y + h - k), (x + w - k, y + h), (x, y + h)], fc=fc, ec=c, lw=1.0, z=z)
    poly(ax, [(x + w - k, y + h), (x + w - k, y + h - k), (x + w, y + h - k)], fc="#DDDDDD", ec=c, lw=0.8, z=z + 0.1)
    for i in range(lines):
        yy = y + h - k - 0.45 - i * (h - k - 0.6) / max(lines, 1)
        ax.plot([x + 0.3, x + w - 0.3 - (0.4 if i == lines - 1 else 0)], [yy, yy], color=c, lw=0.8, zorder=z + 0.2,
                solid_capstyle="round")


def doc_stack(ax, x, y, w=2.2, h=2.8, n=3, c=INK, fc="white", z=5):
    for i in reversed(range(n)):
        doc(ax, x + 0.45 * i, y + 0.35 * i, w, h, c=c, fc=fc, lines=3 if i == 0 else 0, z=z + (n - i))


def padlock(ax, cx, cy, s=1.0, c=AMBER, fc=AMBER_L, z=5):
    ax.add_patch(Arc((cx, cy + 0.45 * s), 1.3 * s, 1.7 * s, theta1=0, theta2=180, ec=c, lw=1.6, zorder=z))
    for sx in (-1, 1):
        ax.plot([cx + sx * 0.65 * s] * 2, [cy + 0.1 * s, cy + 0.45 * s], color=c, lw=1.6, zorder=z)
    ax.add_patch(FancyBboxPatch((cx - 1.0 * s, cy - 1.1 * s), 2.0 * s, 1.4 * s, boxstyle=f"round,pad=0,rounding_size={0.2 * s}",
                                fc=fc, ec=c, lw=1.1, zorder=z + 0.1))
    ax.add_patch(Circle((cx, cy - 0.35 * s), 0.2 * s, fc=c, ec=c, zorder=z + 0.2))
    ax.plot([cx, cx], [cy - 0.75 * s, cy - 0.4 * s], color=c, lw=1.2, zorder=z + 0.2)


def tray(ax, cx, cy, s=1.0, c=GREEN, fc=GREEN_L, z=5):
    """Inbox tray receiving a record: possession."""
    doc(ax, cx - 0.6 * s, cy - 0.05 * s, 1.2 * s, 1.5 * s, c=c, lines=2, z=z)
    poly(ax, [(cx - 1.25 * s, cy + 0.15 * s), (cx - 1.25 * s, cy - 0.95 * s), (cx + 1.25 * s, cy - 0.95 * s),
              (cx + 1.25 * s, cy + 0.15 * s), (cx + 0.55 * s, cy + 0.15 * s), (cx + 0.4 * s, cy - 0.3 * s),
              (cx - 0.4 * s, cy - 0.3 * s), (cx - 0.55 * s, cy + 0.15 * s)], fc=fc, ec=c, lw=1.1, z=z + 1)


def shield(ax, cx, cy, s=1.0, c=VIOLET, fc=VIOLET_L, z=5):
    """Shield with a check mark: validation."""
    poly(ax, [(cx, cy + 1.15 * s), (cx + 1.0 * s, cy + 0.8 * s), (cx + 0.9 * s, cy - 0.2 * s), (cx, cy - 1.1 * s),
              (cx - 0.9 * s, cy - 0.2 * s), (cx - 1.0 * s, cy + 0.8 * s)], fc=fc, ec=c, lw=1.1, z=z)
    ax.plot([cx - 0.45 * s, cx - 0.1 * s, cx + 0.5 * s], [cy + 0.05 * s, cy - 0.35 * s, cy + 0.45 * s], color=c,
            lw=1.5, zorder=z + 0.1, solid_capstyle="round", solid_joinstyle="round")


def gear(ax, cx, cy, r=1.4, c=NAVY, fc=NAVY_L, teeth=8, z=5):
    pts = []
    for i in range(teeth * 4):
        a = 2 * np.pi * i / (teeth * 4)
        rr = r if (i % 4) in (0, 1) else r * 0.78
        pts.append((cx + rr * np.cos(a), cy + rr * np.sin(a)))
    poly(ax, pts, fc=fc, ec=c, lw=1.0, z=z)
    ax.add_patch(Circle((cx, cy), r * 0.32, fc="white", ec=c, lw=1.0, zorder=z + 0.1))


def magnifier(ax, cx, cy, r=0.9, c=TEAL, z=9):
    ax.add_patch(Circle((cx, cy), r, fc=(1, 1, 1, 0.75), ec=c, lw=1.4, zorder=z))
    ax.plot([cx + 0.7 * r, cx + 1.55 * r], [cy - 0.7 * r, cy - 1.55 * r], color=c, lw=2.4, zorder=z,
            solid_capstyle="round")


def bubble(ax, x, y, w, h, s, c=INK, fc="white", fs=7.0, z=4):
    """Speech bubble holding a quoted phrase (tail at lower left)."""
    card(ax, x, y, w, h, fc=fc, ec=c, lw=0.9, r=0.6, z=z)
    poly(ax, [(x + 0.7, y + 0.02), (x + 0.3, y - 0.6), (x + 1.5, y + 0.02)], fc=fc, ec="none", z=z + 0.1)
    ax.plot([x + 0.7, x + 0.3, x + 1.5], [y, y - 0.6, y], color=c, lw=0.9, zorder=z + 0.2)
    text(ax, x + w / 2, y + h / 2, s, fs=fs, style="italic", z=z + 1)


VALUE = {"T": ("\u2713", GREEN, "#CBE8C9"), "U": ("?", AMBER, "#F8E7B8"), "F": ("\u2717", RED, "#F8D9D5")}


def chip3(ax, x, y, v, size=1.7, fs=8.0, z=5):
    """Three-valued chip: T (true), U (unknown), F (false)."""
    g, c, fc = VALUE[v]
    ax.add_patch(FancyBboxPatch((x - size / 2, y - size / 2), size, size, boxstyle="round,pad=0,rounding_size=0.32",
                                fc=fc, ec=c, lw=0.9, hatch="////" if v != "U" else "....", zorder=z))
    ax.add_patch(Circle((x, y), size * 0.32, fc="white", ec="none", zorder=z + 0.5))
    text(ax, x, y, g, fs=fs, c=c, z=z + 1, fontweight="bold", **SYM)


ANSWER = {"available": (GREEN, "#CBE8C9"), "unresolved": (AMBER, "#F8E7B8"), "unavailable": (RED, "#F8D9D5")}


def answer(ax, x, y, w, h, lab, fs=7.4, z=5):
    c, fc = ANSWER[lab]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.4", fc=fc, ec=c, lw=1.0,
                                hatch="////", zorder=z))
    card(ax, x + 0.2, y + 0.22, w - 0.4, h - 0.44, fc="white", ec="none", r=0.3, z=z + 0.2)
    text(ax, x + w / 2, y + h / 2, lab.upper(), fs=fs, c=c, fontweight="bold", z=z + 1)


def check_canvas(fig, ax, W, H):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    inv = ax.transData.inverted()
    for tt in ax.texts:
        (x0, y0), (x1, y1) = inv.transform(tt.get_window_extent(r).get_points())
        if x0 < -0.05 or x1 > W + 0.05 or y0 < -0.05 or y1 > H + 0.05:
            print("OFF-CANVAS", repr(tt.get_text()[:30]))
