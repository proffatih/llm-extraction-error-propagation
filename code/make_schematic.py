"""Figure 1: where an extraction error enters, and what it reaches.

A conceptual figure, drawn rather than plotted: the extraction table on the
left, the seven mechanisms grouped by the part of the table they corrupt in the
middle, and the quantities a meta-analysis reports on the right, shaded by how
much extraction error they tolerate.
"""
from __future__ import annotations

import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle

import figstyle
figstyle.apply()
C = figstyle

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "..", "figures")
os.makedirs(FIG, exist_ok=True)


def box(ax, x, y, w, h, text, fc, ec, fs=8.2, weight="normal", tc="black"):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.010,rounding_size=0.014",
                                linewidth=0.7, facecolor=fc, edgecolor=ec, zorder=2))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, weight=weight, color=tc, zorder=3, linespacing=1.35)


def arrow(ax, x1, y1, x2, y2, color="#555555", lw=0.9, style="-|>"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 mutation_scale=9, linewidth=lw, color=color,
                                 shrinkA=1, shrinkB=1, zorder=1))


ALT_TEXT = (
    "A three-column diagram. On the left, a grid representing the arm-level data-"
    "extraction table: four study rows and six columns headed m1, s1, n1, m2, s2 "
    "and n2, with four cells shaded to show where errors strike. Arrows lead from "
    "the table to four boxes in the centre, one per error family: wrong value in "
    "the wrong place (transcription slip, arm reversal); wrong dispersion (a "
    "standard deviation read as a standard error, off by a factor of the square "
    "root of n); wrong value systematically (one-sided misread, prominence "
    "selection); and no value at all (non-extraction, at random or size-related). "
    "Arrows continue to four boxes on the right listing what the review reports "
    "and what a 10 percent extraction error rate does to each: the pooled effect "
    "shifts by at most 0.05 standardised mean difference units; confidence-"
    "interval coverage falls to between 81 and 94 percent; heterogeneity is "
    "inflated by up to 27 percentage points; and the small-study test yields up "
    "to 29 percent false positives. A vertical arrow beside the right-hand column "
    "is labelled 'breaks sooner', pointing from the pooled effect at the top down "
    "to the small-study test at the bottom."
)


def main():
    fig, ax = plt.subplots(figsize=(6.30, 3.05))
    ax.set_xlim(0, 1.05); ax.set_ylim(0, 1); ax.axis("off"); ax.grid(False)

    # ---------------------------------------------------------------- column titles
    for x, t in [(0.105, "The extraction table"),
                 (0.470, "How the error enters"),
                 (0.855, "What the review reports")]:
        ax.text(x, 1.005, t, ha="center", va="top", fontsize=9.2, weight="bold")
    ax.text(0.855, 0.925, "at a 10% extraction error rate", ha="center", va="top",
            fontsize=7.6, style="italic", color="#444444")

    # ---------------------------------------------------------------- 1. the table
    cols = ["$m_1$", "$s_1$", "$n_1$", "$m_2$", "$s_2$", "$n_2$"]
    x0, y0, cw, rh = 0.008, 0.335, 0.0325, 0.088
    for j, c in enumerate(cols):
        ax.text(x0 + cw * (j + .5), y0 + rh * 4 + 0.018, c,
                ha="center", va="bottom", fontsize=8.0)
    # highlight which cells each mechanism family touches
    hl = {(0, 0): C.BLUE, (2, 3): C.BLUE,          # location cells
          (1, 1): C.ORANGE, (3, 4): C.ORANGE}      # dispersion cells
    for i in range(4):
        ax.text(x0 - 0.008, y0 + rh * (3 - i) + rh / 2, f"study {i+1}",
                ha="right", va="center", fontsize=7.4, color="#444444")
        for j in range(6):
            fc = hl.get((i, j), "white")
            ax.add_patch(Rectangle((x0 + cw * j, y0 + rh * (3 - i)), cw, rh,
                                   facecolor=fc if fc == "white" else fc,
                                   alpha=1.0 if fc == "white" else 0.30,
                                   edgecolor="#999999", linewidth=0.5, zorder=2))
    ax.add_patch(Rectangle((x0, y0), cw * 6, rh * 4, facecolor="none",
                           edgecolor="#333333", linewidth=0.9, zorder=3))
    ax.text(x0 + cw * 3, y0 - 0.030,
            "arm-level summaries read off each paper",
            ha="center", va="top", fontsize=7.6, color="#444444", style="italic")

    # ---------------------------------------------------------------- 2. mechanisms
    mx, mw, bh = 0.286, 0.360, 0.170
    fams = [
        (0.700, C.BLUE,   "Wrong value, wrong place",
         "transcription slip  ·  arm reversal"),
        (0.480, C.ORANGE, "Wrong dispersion",
         "SD read as SE (off by $\\sqrt{n}$)"),
        (0.260, C.VERM,   "Wrong value, systematically",
         "one-sided misread  ·  prominence selection"),
        (0.040, C.GREY,   "No value at all",
         "at random  ·  size-related"),
    ]
    for y, col, head, sub in fams:
        box(ax, mx, y, mw, bh, "", "white", col)
        ax.text(mx + 0.016, y + 0.110, head, ha="left", va="center",
                fontsize=8.0, weight="bold", color=col)
        ax.text(mx + 0.016, y + 0.052, sub, ha="left", va="center",
                fontsize=6.9, color="#333333")
        arrow(ax, x0 + cw * 6 + 0.008, y0 + rh * 2, mx - 0.005, y + bh / 2,
              color=col, lw=0.8)

    # ---------------------------------------------------------------- 3. outputs
    ox, ow = 0.700, 0.280
    outs = [
        (0.700, "Pooled effect", "shifts by $\\leq$0.05 SMD", 0.92),
        (0.480, "Confidence interval", "coverage 81–94%", 0.34),
        (0.260, "Heterogeneity  $I^2$, $\\tau^2$", "inflated by up to +27 points", 0.10),
        (0.040, "Small-study test", "up to 29% false positives", 0.16),
    ]
    cmap = plt.get_cmap(C.SEQ_CMAP)
    for y, head, sub, robust in outs:
        fc = cmap(0.12 + 0.80 * robust)
        tc = "white" if robust < 0.55 else "black"
        box(ax, ox, y, ow, bh, "", fc, "#333333")
        ax.text(ox + ow / 2, y + 0.110, head, ha="center", va="center",
                fontsize=8.0, weight="bold", color=tc)
        ax.text(ox + ow / 2, y + 0.052, sub, ha="center", va="center",
                fontsize=7.2, color=tc)
        arrow(ax, mx + mw + 0.006, y + bh / 2, ox - 0.005, y + bh / 2, lw=0.8)

    # the message, stated on the figure
    ax.annotate("", xy=(1.010, 0.055), xytext=(1.010, 0.855),
                arrowprops=dict(arrowstyle="-|>", linewidth=1.0, color="#333333",
                                mutation_scale=9))
    ax.text(1.032, 0.455, "breaks sooner", rotation=90, ha="center", va="center",
            fontsize=7.8, color="#333333", style="italic")

    fig.savefig(os.path.join(FIG, "fig1_schematic.pdf"))
    fig.savefig(os.path.join(FIG, "fig1_schematic.png"), dpi=600)
    plt.close(fig)

    with open(os.path.join(FIG, "alt_text_fig1.md"), "w") as f:
        f.write("## fig1_schematic\n\n" + ALT_TEXT + "\n")
    print("wrote fig1_schematic")


if __name__ == "__main__":
    main()
