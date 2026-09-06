"""Figures for the extraction-error propagation paper.

Writes figures/*.pdf and *.png at 300 dpi, plus figures/alt_text.md
(Cambridge require an accessibility description for every figure).
"""
from __future__ import annotations

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import figstyle
from make_schematic import ALT_TEXT as SCHEMATIC_ALT
figstyle.apply()
C = figstyle.PALETTE

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "results")
FIG = os.path.join(HERE, "..", "figures")
os.makedirs(FIG, exist_ok=True)

LABELS = {
    "transcription": "Transcription slip",
    "sd_as_se": "Dispersion misread",
    "arm_swap": "Arm reversal",
    "directional": "One-sided misread",
    "confirmatory": "Prominence selection",
    "missing_mcar": "Non-extraction (random)",
    "missing_mnar": "Non-extraction (size-related)",
}
ORDER = ["transcription", "directional", "confirmatory", "arm_swap",
         "sd_as_se", "missing_mcar", "missing_mnar"]
DASH = {"transcription": (None, None), "directional": (5, 1.6),
        "confirmatory": (1.4, 1.4), "arm_swap": (5, 1.4, 1.4, 1.4),
        "sd_as_se": (3, 1.4, 1.4, 1.4), "missing_mcar": (1.2, 1.8),
        "missing_mnar": (6, 1.6, 1.2, 1.6)}
STYLE = {e: dict(color=C[i % len(C)], marker="os^Dvx*"[i],
                 dashes=DASH[e] if DASH[e][0] else (1, 0))
         for i, e in enumerate(ORDER)}

ALT = []


def save(fig, name, alt):
    fig.savefig(os.path.join(FIG, name + ".pdf"))
    fig.savefig(os.path.join(FIG, name + ".png"), dpi=300)
    plt.close(fig)
    ALT.append((name, alt))
    print("wrote", name)


# --------------------------------------------------------------------------- #
def fig_divergence(d):
    """The pooled effect holds while the heterogeneity statistic collapses."""
    fig, axes = plt.subplots(1, 2, figsize=(6.30, 2.85))
    for e in ORDER:
        g = (d[d.error_type == e].groupby("error_rate")
             .mean(numeric_only=True).reset_index())
        s = STYLE[e]
        axes[0].plot(g.error_rate * 100, g.bias_mu.abs(), label=LABELS[e], **s)
        axes[1].plot(g.error_rate * 100, g.bias_I2, label=LABELS[e], **s)
    axes[0].axhline(0.05, color="0.35", lw=1.0, ls=":")
    axes[0].text(0.6, 0.056, "tolerance 0.05 SMD", fontsize=7.0, color="0.35")
    axes[1].axhline(5.0, color="0.35", lw=1.0, ls=":")
    axes[1].text(15.5, 1.6, "tolerance 5 points", fontsize=7.0, color="0.35")
    axes[0].set_ylabel("absolute bias in pooled effect (SMD)")
    axes[1].set_ylabel("bias in $I^2$ (percentage points)")
    for a in axes:
        a.set_xlabel("data-extraction error rate (%)")
    axes[0].set_title("(a) Pooled effect", loc="left")
    axes[1].set_title("(b) Heterogeneity", loc="left")
    axes[1].legend(ncol=1, fontsize=6.3, loc="upper left", handlelength=2.4,
                   labelspacing=0.28, borderpad=0.2)
    fig.tight_layout()
    save(fig, "fig2_divergence",
         "Two line charts against data-extraction error rate from 0 to 30 percent. "
         "Panel a, absolute bias in the pooled standardised mean difference, stays "
         "below or near the 0.05 tolerance line for every error mechanism except the "
         "one-sided systematic misread. Panel b, bias in I-squared, rises steeply and "
         "crosses the 5-percentage-point tolerance almost immediately: transcription "
         "slips inflate I-squared by about 27 points at a 10 percent error rate and "
         "prominence selection by about 19 points, while the same mechanisms leave the "
         "pooled effect almost unchanged.")


def fig_egger(d):
    """Random extraction noise is read as funnel-plot asymmetry."""
    fig, ax = plt.subplots(figsize=(4.40, 3.25))
    for e in ORDER:
        g = (d[d.error_type == e].groupby("error_rate")
             .mean(numeric_only=True).reset_index())
        ax.plot(g.error_rate * 100, g.egger_rate_err * 100,
                label=LABELS[e], **STYLE[e])
    ax.axhline(5, color="0.35", lw=1.0, ls=":")
    ax.text(14.5, 9.2, "nominal 5% false-positive rate", fontsize=7.0, color="0.35")
    ax.annotate("", xy=(12.0, 5.3), xytext=(14.2, 8.9),
                arrowprops=dict(arrowstyle="-", linewidth=0.6, color="0.45"))
    ax.set_xlabel("data-extraction error rate (%)")
    ax.set_ylabel("Egger test rejection rate (%)")
    ax.set_title("Publication-bias signal manufactured by extraction error", loc="left")
    ax.legend(fontsize=7.0, loc="center right", handlelength=2.4)
    fig.tight_layout()
    save(fig, "fig3_egger_false_positive",
         "Line chart of the Egger small-study-effects test rejection rate against "
         "data-extraction error rate, where the simulated literature contains no "
         "publication bias at all, so the correct rate is 5 percent. Six of the seven "
         "mechanisms stay flat at about 6 percent. Transcription slips are the "
         "exception: the rejection rate climbs to about 20 percent at a 5 percent error "
         "rate and to about 38 percent at a 30 percent error rate, so random extraction "
         "noise is mistaken for funnel-plot asymmetry.")


def fig_coverage_k(d):
    """More studies do not buy protection from systematic error."""
    sub = d[d.error_rate == 0.10]
    fig, ax = plt.subplots(figsize=(4.40, 3.25))
    for e in ORDER:
        g = sub[sub.error_type == e].groupby("k").mean(numeric_only=True).reset_index()
        ax.plot(g.k, g.coverage_err * 100, label=LABELS[e], **STYLE[e])
    ax.axhline(95, color="0.35", lw=1.0, ls=":")
    ax.text(10.4, 95.4, "nominal 95%", fontsize=7.0, color="0.35")
    ax.set_xlabel("number of studies in the review, $k$")
    ax.set_ylabel("coverage of the 95% CI (%)")
    ax.set_xticks([10, 25, 50])
    ax.set_title("Coverage at a 10% extraction error rate", loc="left")
    ax.legend(fontsize=7.0, loc="lower left", handlelength=2.4)
    fig.tight_layout()
    save(fig, "fig4_coverage_vs_k",
         "Line chart of 95 percent confidence interval coverage against the number of "
         "studies in the review (10, 25 and 50), all at a fixed 10 percent extraction "
         "error rate. Coverage for the random and size-related non-extraction "
         "mechanisms and for the dispersion misread stays near the nominal 95 percent "
         "and improves slightly with more studies. For the one-sided systematic misread "
         "coverage falls from about 91 percent at 10 studies to about 81 percent at 50 "
         "studies, and for arm reversal from about 92 to about 84 percent: adding "
         "studies narrows the interval around a biased estimate and makes coverage "
         "worse, not better.")


def fig_tolerance(tol):
    """The tolerance table as a heatmap."""
    crit = ["pooled effect", "CI coverage", "heterogeneity",
            "conclusion", "small-study test"]
    piv = (tol.groupby("mechanism")[crit].min())
    piv = piv.reindex([m for m in
                       ["Transcription slip", "One-sided systematic misread",
                        "Prominence (confirmatory) selection", "Arm reversal",
                        "Dispersion misread (SD vs SE)",
                        "Non-extraction, at random", "Non-extraction, size-related"]
                       if m in piv.index])
    M = piv.to_numpy() * 100
    fig, ax = plt.subplots(figsize=(6.30, 2.75))
    im = ax.imshow(M, cmap=figstyle.SEQ_CMAP, vmin=0, vmax=30, aspect="auto")
    ax.set_xticks(range(len(crit)))
    ax.set_xticklabels([c.replace(" ", "\n") for c in crit], fontsize=7.6)
    ax.set_yticks(range(len(piv.index)))
    ax.set_yticklabels(piv.index, fontsize=7.6)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            txt = "<2.5" if M[i, j] == 0 else f"{M[i, j]:.1f}"
            # cividis is dark at low values, light at high -> flip the label
            ax.text(j, i, txt, ha="center", va="center", fontsize=7.6,
                    color="white" if M[i, j] < 14 else "black")
    # thin separators so adjacent equal-valued cells stay distinguishable
    ax.set_xticks([x - 0.5 for x in range(1, M.shape[1])], minor=True)
    ax.set_yticks([y - 0.5 for y in range(1, M.shape[0])], minor=True)
    ax.grid(which="minor", color="white", linewidth=0.9)
    ax.grid(which="major", visible=False)
    ax.tick_params(which="minor", length=0)
    for sp in ax.spines.values():
        sp.set_visible(True); sp.set_linewidth(0.7); sp.set_color("#333333")
    cb = fig.colorbar(im, ax=ax, fraction=0.03, pad=0.02)
    cb.set_label("largest safe error rate (%)", fontsize=7.6)
    ax.set_title("Extraction-error tolerance, by quantity being reported", loc="left")
    fig.tight_layout()
    save(fig, "fig5_tolerance_heatmap",
         "Heatmap with seven error mechanisms as rows and five reported quantities as "
         "columns, each cell giving the largest data-extraction error rate at which "
         "that quantity still meets its pre-specified accuracy criterion, worst case "
         "over review sizes. The pooled-effect column is the most tolerant, at 10 to 30 "
         "percent. The heterogeneity, coverage and small-study-test columns are far "
         "less tolerant, mostly under 2.5 to 5 percent. The two non-extraction rows are "
         "light across the board, tolerating error rates of 10 percent or more on every "
         "criterion.")


def fig_real(rp, rc):
    """What the mechanisms would have done to three published meta-analyses."""
    order = ["normand1999", "gibson2002", "curtis1998"]
    titles = {
        "normand1999": "Stroke unit vs. routine care\n$k$=9, $p$=0.041",
        "gibson2002": "Asthma self-management\n$k$=13, $p$=0.012",
        "curtis1998": "Elevated CO$_2$ and plant biomass\n$k$=102, $p$<0.001",
    }
    fig, axes = plt.subplots(1, 3, figsize=(6.30, 2.95), sharey=True)
    for ax, ds in zip(axes, order):
        s = rp[rp.dataset == ds]
        for e in ORDER:
            g = s[s.error_type == e].sort_values("error_rate")
            ax.plot(g.error_rate * 100, g.conclusion_flip * 100,
                    label=LABELS[e], **STYLE[e])
        ax.set_title(titles[ds], loc="left", fontsize=9.5)
        ax.set_xlabel("extraction error rate (%)")
    axes[0].set_ylabel("draws reversing the\nreview's conclusion (%)")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=4, fontsize=7.2,
               bbox_to_anchor=(0.5, -0.045), handlelength=2.6, columnspacing=1.4)
    fig.tight_layout()
    save(fig, "fig6_real_data_flips",
         "Three panels, one per published meta-analysis, showing the percentage of "
         "corrupted extraction draws in which the review's statistical conclusion "
         "reverses, against extraction error rate. For the stroke-unit review, whose "
         "clean result is borderline at p equals 0.041 with 9 studies, a one-sided "
         "misread reverses the conclusion in about 35 percent of draws at only a 5 "
         "percent error rate. The asthma review with 13 studies is intermediate. The "
         "elevated-carbon-dioxide review with 102 studies and p below 0.001 almost "
         "never reverses. Fragility tracks how close the clean result sits to the "
         "significance threshold, not the error rate alone.")


def main():
    d = pd.read_csv(os.path.join(RESULTS, "simulation_grid.csv"))
    tol = pd.read_csv(os.path.join(RESULTS, "tolerance_table.csv"))
    rp = pd.read_csv(os.path.join(RESULTS, "real_data_perturbed.csv"))
    rc = pd.read_csv(os.path.join(RESULTS, "real_data_clean.csv"))

    fig_divergence(d)
    fig_egger(d)
    fig_coverage_k(d)
    fig_tolerance(tol)
    fig_real(rp, rc)

    with open(os.path.join(FIG, "alt_text.md"), "w") as f:
        f.write("# Figure alt-text (Cambridge accessibility requirement)\n\n")
        f.write(f"## fig1_schematic\n\n{SCHEMATIC_ALT}\n\n")
        for name, alt in ALT:
            f.write(f"## {name}\n\n{alt}\n\n")
    print("wrote alt_text.md")


if __name__ == "__main__":
    main()
