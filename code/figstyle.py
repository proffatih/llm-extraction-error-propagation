"""Figure style for the extraction-error paper.

Cambridge University Press artwork requirements:
  * fonts limited to Arial / Courier / Symbol / Times / Times New Roman
    -> Liberation Serif and Nimbus Roman are metric-compatible with Times
  * line weights not below 0.3 pt at final size
  * sufficient contrast between colours; red/green combinations avoided
  * 300 dpi halftone / 600 dpi combination / 1000 dpi line art

Colours are the Okabe-Ito colour-vision-deficiency-safe palette, and every
series additionally carries its own marker and dash pattern, so the figures
survive greyscale printing as well.
"""
import matplotlib as mpl
from cycler import cycler

# Okabe-Ito
BLUE   = "#0072B2"
ORANGE = "#E69F00"
GREEN  = "#009E73"
VERM   = "#D55E00"
PURPLE = "#CC79A7"
SKY    = "#56B4E9"
YELLOW = "#F0E442"
GREY   = "#666666"
BLACK  = "#000000"

PALETTE = [BLUE, VERM, GREEN, ORANGE, PURPLE, SKY, GREY]

SERIF = ["Liberation Serif", "Nimbus Roman", "Times New Roman", "DejaVu Serif"]


def apply():
    mpl.rcParams.update({
        "figure.dpi": 150, "savefig.dpi": 600, "savefig.bbox": "tight",
        "pdf.fonttype": 42, "ps.fonttype": 42,          # embed real fonts, not Type 3
        "font.family": "serif", "font.serif": SERIF,
        "mathtext.fontset": "stix",
        "font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9,
        "xtick.labelsize": 8.5, "ytick.labelsize": 8.5, "legend.fontsize": 8,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.alpha": 0.22, "grid.linewidth": 0.4,
        "axes.axisbelow": True,
        "axes.edgecolor": "#333333", "axes.linewidth": 0.7,
        "xtick.color": "#222222", "ytick.color": "#222222",
        "xtick.major.width": 0.7, "ytick.major.width": 0.7,
        "legend.frameon": False,
        "figure.facecolor": "white", "savefig.facecolor": "white",
        "axes.prop_cycle": cycler(color=PALETTE),
        "lines.linewidth": 1.5, "lines.markersize": 4.2,
        "lines.markeredgewidth": 0.8,
        "patch.linewidth": 0.6,
    })


# Sequential, colour-vision-deficiency safe (no red/green axis).
SEQ_CMAP = "cividis"
