#!/usr/bin/env python3
"""Figure 1 - study design. Counts are read from results/key_numbers.json."""
import json, pathlib, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
# pro_style.py ships next to this file in the public replication package;
# in the working tree it lives in the shared template folder.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, "/home/home/Papers/_templates")
from pro_style import apply
apply()

HERE = pathlib.Path(__file__).resolve().parents[1]
K = json.load(open(HERE / "results" / "key_numbers.json"))
C = K["corpus"]
INK, BLUE, GREEN, SAND, RED = "#333333", "#2E5A87", "#55A868", "#CC8963", "#C44E52"

W_IN, H_IN = 7.3, 5.6
fig, ax = plt.subplots(figsize=(W_IN, H_IN))
ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
UNIT_PT = H_IN * 72 / 100.0          # points per data unit
FS, TFS, LS = 7.8, 8.6, 1.5
LINE = FS * LS / UNIT_PT             # one body line, in data units

def box(x, y, w, title, body, edge=INK, fs=FS):
    lines = body.count("\n") + 1
    lh = fs * LS / UNIT_PT
    h = (TFS * 1.6 + 4) / UNIT_PT + lines * lh + 6 / UNIT_PT
    ax.add_patch(FancyBboxPatch((x, y - h), w, h, boxstyle="round,pad=0.5,rounding_size=1.2",
                                linewidth=1.1, edgecolor=edge, facecolor="white", zorder=2))
    ax.text(x + w / 2, y - 2.0, title, ha="center", va="top", fontsize=TFS,
            fontweight="bold", color=edge, zorder=3)
    ax.text(x + w / 2, y - (TFS * 1.75 + 4) / UNIT_PT, body, ha="center", va="top",
            fontsize=fs, color=INK, linespacing=LS, zorder=3)
    return y - h                      # bottom edge

def arrow(x1, y1, x2, y2, text=None):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=10,
                                 linewidth=1.0, color="#666", zorder=1))
    if text:
        ax.text((x1 + x2) / 2, (y1 + y2) / 2, text, ha="center", va="center", fontsize=7.2,
                color="#555", style="italic", bbox=dict(fc="white", ec="none", pad=1.0), zorder=3)

TOP = 99
b1 = box(1, TOP, 30, "Trial corpus",
         "Open-access randomized trials\nwith a structured results table\n(Europe PMC, JATS XML)\n"
         f"\n{C['trials']} trials analysed\n(1 excluded after the\nreference-table audit)", BLUE)
b2 = box(35, TOP, 30, "Reference values",
         "The trial's own results tables,\nparsed from the same XML\n"
         f"\n{C['tables']} tables, {C['cells']:,} cells\n{C['cells']*2:,} numeric fields\n(mean and SD)", BLUE)
b3 = box(69, TOP, 30, "Model input",
         "The same article as plain\ntext, tables included\n\nNo table structure and no\nrow or column labels\nbeyond the text itself", BLUE)
mid = TOP - 11
arrow(31.5, mid, 34.5, mid); arrow(65.5, mid, 68.5, mid)

y2 = min(b1, b2, b3) - 5
b4 = box(10, y2, 80, "Extraction",
         "two models (Claude Sonnet 5.6, Claude Haiku 5.5)  $\\times$  two prompts\n"
         "\"leave a field empty unless you are sure\"  and  \"fill in every field\"\n"
         f"= 4 conditions, {C['llm_calls']} extraction calls, "
         f"{C['fields_per_condition']:,} fields scored per condition", GREEN, fs=8.1)
arrow(50, min(b1, b2, b3), 50, y2)

y3 = b4 - 5
b5 = box(1, y3, 46, "Field-level comparison",
         "every value matched against the trial's\nown table and labelled: agreed,\nnot extracted, or discrepant\n"
         "\ndiscrepant values assigned a mechanism\n(adjacent arm, adjacent row, SD read as\nSE, unit scaling, sign, unclassified)", SAND)
b6 = box(53, y3, 46, "Propagation",
         "the measured profile applied to simulated\nrandom-effects reviews, paired against the\nsame review extracted without error\n"
         "\n5000 replicates per cell; "
         f"$k$ = {', '.join(str(x) for x in K['propagation_design']['k'])}\n"
         "three non-extraction models: at random,\nby reported value, adversarial", SAND)
arrow(40, b4, 28, y3); arrow(60, b4, 72, y3)
ax.text(50, y3 - 10, "measured\nprofile  $\\rightarrow$", ha="center", va="center", fontsize=7.2,
        color="#555", style="italic", bbox=dict(fc="white", ec="none", pad=1.0), zorder=3)

y4 = min(b5, b6) - 5
b7 = box(10, y4, 80, "Reported quantities",
         "fields agreed, not extracted and discrepant  ·  whether non-extraction is at random\n"
         "what changes when the model must answer  ·  change in the pooled effect, $I^2$,\n"
         "confidence-interval coverage and the small-study test", RED, fs=8.1)
arrow(28, b5, 36, y4); arrow(72, b6, 64, y4)
ax.set_ylim(min(0, b7 - 2), 100)
fig.tight_layout(pad=0.2)
for ext in ("pdf", "png", "eps"):
    fig.savefig(HERE / "figures" / f"fig1_design.{ext}")
print("fig1_design written; bottom at", round(b7, 1))
