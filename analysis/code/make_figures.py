#!/usr/bin/env python3
"""Figures 2-5 for the JCE manuscript. Every value is read from
measurement/results/*, never typed in."""
import csv, json, sys, pathlib, collections, statistics
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
# pro_style.py ships next to this file in the public replication package;
# in the working tree it lives in the shared template folder.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
sys.path.insert(0, "/home/home/Papers/_templates")
from pro_style import apply, PALETTE
apply()

HERE = pathlib.Path(__file__).resolve().parents[1]
MEAS = HERE.parent / "measurement" / "results"
FIG  = HERE / "figures"; FIG.mkdir(exist_ok=True)
K = json.load(open(HERE / "results" / "key_numbers.json"))

LBL = {"claude-sonnet-5-6/abstain": "Sonnet\nabstain", "claude-sonnet-5-6/guess": "Sonnet\nanswer",
       "claude-haiku-5-5/abstain":  "Haiku\nabstain",  "claude-haiku-5-5/guess":  "Haiku\nanswer"}
ORDER = ["claude-sonnet-5-6/abstain", "claude-sonnet-5-6/guess",
         "claude-haiku-5-5/abstain",  "claude-haiku-5-5/guess"]
C_EXACT, C_MISS, C_WRONG = "#55A868", "#CC8963", "#C44E52"

def save(fig, name):
    for ext in ("pdf", "png", "eps"):
        fig.savefig(FIG / f"{name}.{ext}")
    plt.close(fig); print("  ->", name)

# ---------------------------------------------------------------- Figure 2
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.3), sharey=True)
for ax, key, ttl in ((axes[0], "profile_all_cells",     "All extracted cells (n = 10,730 fields)"),
                     (axes[1], "profile_outcome_cells", "Outcome-table cells (n = 1,680 fields)")):
    d = K[key]; x = np.arange(len(ORDER))
    ex = [d[c]["exact"] + d[c]["rounded"] for c in ORDER]
    ms = [d[c]["missing"] for c in ORDER]
    wr = [d[c]["wrong"] for c in ORDER]
    ax.bar(x, ex, 0.62, color=C_EXACT, label="agreed with the trial's own table")
    ax.bar(x, ms, 0.62, bottom=ex, color=C_MISS, label="not extracted")
    ax.bar(x, wr, 0.62, bottom=np.array(ex) + np.array(ms), color=C_WRONG, label="discrepant value")
    for xi, (e, m, w) in enumerate(zip(ex, ms, wr)):
        ax.text(xi, e + m + w + 2.5, f"{w:.2f}%", ha="center", fontsize=8,
                color=C_WRONG, fontweight="bold")
    ax.set_xticks(x); ax.set_xticklabels([LBL[c] for c in ORDER], fontsize=8.5)
    ax.set_ylim(0, 116); ax.set_title(ttl, fontsize=9.5, pad=6); ax.grid(axis="x", visible=False)
axes[0].set_ylabel("Fields (%)")
axes[0].legend(loc="lower left", bbox_to_anchor=(0.0, -0.42), ncol=3, fontsize=8)
fig.tight_layout()
save(fig, "fig2_error_profile")

# ---------------------------------------------------------------- Figure 3
fig, axes = plt.subplots(1, 3, figsize=(7.5, 3.2))
ax = axes[0]
kinds = ["baseline", "outcome", "other"]
w = 0.2
for i, c in enumerate(ORDER):
    v = [K["mnar"][c]["missing_by_table_kind"].get(k, 0) for k in kinds]
    ax.bar(np.arange(len(kinds)) + (i - 1.5) * w, v, w,
           color=PALETTE[i], label=LBL[c].replace("\n", " "))
ax.set_xticks(range(len(kinds)))
ax.set_xticklabels(["Baseline", "Outcome", "Other"], fontsize=8.2)
ax.set_ylabel("Fields not extracted (%)", fontsize=8.5)
ax.set_ylim(0, 48); ax.legend(fontsize=6.6, ncol=1, loc="upper right")
ax.set_title("A  Where fields go unextracted", fontsize=9.5, loc="left")
ax.grid(axis="x", visible=False)

ax = axes[1]
x = np.arange(len(ORDER))
mi = [K["mnar"][c]["outcome"]["median_gold_missing"] for c in ORDER]
pr = [K["mnar"][c]["outcome"]["median_gold_read"] for c in ORDER]
ax.bar(x - 0.19, mi, 0.38, color=C_MISS, label="not extracted")
ax.bar(x + 0.19, pr, 0.38, color=C_EXACT, label="extracted")
ax.set_xticks(x); ax.set_xticklabels([LBL[c] for c in ORDER], fontsize=7.4)
ax.set_ylabel("Median reported value,\noutcome cells", fontsize=8.5)
ax.set_ylim(0, 31)
ax.set_title("B  Larger values are skipped", fontsize=9.5, loc="left")
ax.legend(fontsize=7.0); ax.grid(axis="x", visible=False)
PANEL_C = axes[2]
save_later = True

# ---------------------------------------------------------------- Figure 4
ax = PANEL_C
models = ["claude-sonnet-5-6", "claude-haiku-5-5"]
names  = ["Sonnet 5.6", "Haiku 5.5"]
scopes = [("all cells", lambda f: f), ("outcome cells", lambda f: f["outcome_only"])]
x = np.arange(4); bars = []
for j, m in enumerate(models):
    for s, (sname, pick) in enumerate(scopes):
        f = K["forcing"][m]; d = pick(f)
        i = j * 2 + s
        r, c = d["rescued_exact_pct"], d["corrupted_pct"]
        rest = 100 - r - c
        ax.bar(i, r, 0.6, color=C_EXACT)
        ax.bar(i, c, 0.6, bottom=r, color=C_WRONG)
        ax.bar(i, rest, 0.6, bottom=r + c, color="#D9D9D9")
        ax.text(i, r / 2, f"{r:.0f}%", ha="center", va="center", fontsize=7.6, color="white")
        ax.text(i, r + c + 1.5, f"{c:.1f}%", ha="center", fontsize=7.2, color=C_WRONG, va="bottom")
        bars.append(f"{names[j].split()[0]}\n{sname.split()[0]}")
ax.set_xticks(x); ax.set_xticklabels(bars, fontsize=7.4)
ax.set_ylabel("Abstained fields (%)", fontsize=8.5); ax.set_ylim(0, 104)
ax.set_title("C  When the same fields must be answered", fontsize=9.5, loc="left")
from matplotlib.patches import Patch
ax.legend(handles=[Patch(color=C_EXACT, label="recovered exactly"),
                   Patch(color=C_WRONG, label="became discrepant"),
                   Patch(color="#D9D9D9", label="still not extracted")],
          fontsize=6.9, ncol=1, loc="upper right", framealpha=0.95, frameon=True)
ax.grid(axis="x", visible=False)
fig.tight_layout()
save(fig, "fig3_nonextraction")

# ---------------------------------------------------------------- Figure 5
rows = list(csv.DictReader(open(MEAS / "propagation.csv")))
conds = ["sonnet-5-6/guess", "sonnet-5-6/abstain", "haiku-5-5/abstain", "haiku-5-5/guess"]
nice  = {"sonnet-5-6/guess": "Sonnet, answer", "sonnet-5-6/abstain": "Sonnet, abstain",
         "haiku-5-5/abstain": "Haiku, abstain", "haiku-5-5/guess": "Haiku, answer"}
ks = sorted({int(r["k"]) for r in rows})
fig, axes = plt.subplots(1, 3, figsize=(7.6, 3.0))
for ax, fld, ylab, ttl in (
        (axes[0], "d_I2",  "Largest change in $I^2$ (points)", "A  Heterogeneity"),
        (axes[1], "d_cov", "Largest coverage loss (points)",      "B  Interval coverage"),
        (axes[2], "d_bias","Largest change in pooled effect (SMD)",       "C  Pooled effect")):
    for i, c in enumerate(conds):
        ys = []
        for k in ks:
            s = [float(r[fld]) for r in rows
                 if r["condition"] == c and r["dropout"] == "level" and int(r["k"]) == k]
            ys.append(max(s, key=abs) if fld != "d_cov" else min(s))
        ax.plot(ks, ys, "o-", color=PALETTE[i], label=nice[c])
    ax.axhline(0, color="#777", lw=0.8, ls=":")
    ax.set_xscale("log"); ax.set_xticks(ks); ax.set_xticklabels(ks)
    ax.set_xlabel("Studies in the review ($k$)"); ax.set_ylabel(ylab, fontsize=8.5)
    ax.set_title(ttl, fontsize=9.5, loc="left")
axes[0].legend(fontsize=7.4, loc="upper left")
fig.tight_layout()
save(fig, "fig4_propagation")
print("done")
