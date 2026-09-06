"""Emit the manuscript's LaTeX tables straight from the archived results.

Writing the tables by hand invites transcription error, so they are generated.
Run from the code/ directory; the output is pasted into manuscript.tex between
the markers % <<TAB:MAIN>> ... % <</TAB:MAIN>> (and likewise TAB:REAL).
"""
from __future__ import annotations

import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "..", "results")

LAB = {"transcription": "Transcription slip",
       "sd_as_se": "Dispersion misread (SD vs SE)",
       "arm_swap": "Arm reversal",
       "directional": "One-sided systematic misread",
       "confirmatory": "Prominence (confirmatory) selection",
       "missing_mcar": "Non-extraction, at random",
       "missing_mnar": "Non-extraction, size-related"}
ORDER = ["transcription", "directional", "confirmatory", "arm_swap",
         "sd_as_se", "missing_mcar", "missing_mnar"]
RATES = [0.05, 0.10, 0.20, 0.30]


def num(x, dec=3, signed=True):
    """A LaTeX math number with a real minus sign."""
    s = f"{x:+.{dec}f}" if signed else f"{x:.{dec}f}"
    return "$" + s.replace("-", "-") + "$"


def table_main(d):
    out = [r"""\begin{table}[htbp]\centering
\caption{Consequences of data-extraction error, by mechanism and error rate.
Bias in the pooled effect is in standardised mean difference units; bias in
$I^2$ is in percentage points; both are within-replicate differences against the
clean analysis of the same review. Coverage is of the nominal 95\% interval for
the true $\mu$. ``Flip'' is the proportion of replicates whose significance
verdict at $\alpha=0.05$ differs from the clean analysis. ``Egger'' is the
rejection rate of the small-study-effects test in a data-generating mechanism
that contains \emph{no} publication bias, so 0.05 is correct and anything above
it is a false positive. Averaged over $k \in \{10,25,50\}$,
$\tau^2 \in \{0,0.03,0.10\}$ and $\mu \in \{0,0.3\}$; 5000 replicates per cell.}
\label{tab:main}
\small
\begin{tabular}{lrrrrrr}
\toprule
Error mechanism & Rate & Bias $\hat\mu$ & Coverage & Bias $I^2$ & Flip & Egger \\
\midrule"""]
    for et in ORDER:
        for i, p in enumerate(RATES):
            r = d[(d.error_type == et) & (np.isclose(d.error_rate, p))].mean(numeric_only=True)
            name = LAB[et] if i == 0 else ""
            out.append(f"{name} & {p*100:.0f}\\% & {num(r.bias_mu)} & "
                       f"{num(r.coverage_err, 3, False)} & {num(r.bias_I2, 1)} & "
                       f"{num(r.flip_rate, 3, False)} & {num(r.egger_rate_err, 3, False)} \\\\")
        if et != ORDER[-1]:
            out.append(r"\addlinespace")
    out.append(r"""\bottomrule
\end{tabular}
\end{table}""")
    return "\n".join(out)


def table_real(rc, rp):
    names = {"normand1999": "Stroke unit vs.\\ routine care",
             "gibson2002": "Asthma self-management education",
             "curtis1998": "Elevated CO$_2$ and plant biomass"}
    out = [r"""\begin{table}[htbp]\centering
\caption{The three published meta-analyses, re-analysed here with Hedges' $g$
and a DerSimonian--Laird random-effects model, and their sensitivity to
extraction error. The last column is the largest share of 2000 corruption draws
reversing the review's statistical conclusion at a 10\% error rate; for the two
medical reviews the mechanism responsible is the one-sided systematic misread,
and the elevated-CO$_2$ review is not reversed by any mechanism at that rate.}
\label{tab:real}
\small
\begin{tabular}{lrrrrrr}
\toprule
& & \multicolumn{4}{c}{Clean re-analysis} & Reversals at a \\
\cmidrule(lr){3-6}
Meta-analysis & $k$ & $\hat g$ & $p$ & $I^2$ & Egger $p$ & 10\% error rate \\
\midrule"""]
    for ds in ["normand1999", "gibson2002", "curtis1998"]:
        r = rc[rc.dataset == ds].iloc[0]
        s = rp[(rp.dataset == ds) & (np.isclose(rp.error_rate, 0.10))]
        worst = s.conclusion_flip.max()
        pstr = "$<$0.001" if r.p < 0.001 else f"{r.p:.3f}"
        egg = "$<$0.001" if r.egger_p < 0.001 else f"{r.egger_p:.3f}"
        out.append(f"{names[ds]} & {int(r.k)} & {num(r.mu, 2)} & {pstr} & "
                   f"{r.I2:.1f}\\% & {egg} & {worst*100:.0f}\\% \\\\")
    out.append(r"""\bottomrule
\end{tabular}
\end{table}""")
    return "\n".join(out)


def main():
    d = pd.read_csv(os.path.join(R, "simulation_grid.csv"))
    rc = pd.read_csv(os.path.join(R, "real_data_clean.csv"))
    rp = pd.read_csv(os.path.join(R, "real_data_perturbed.csv"))
    for name, txt in [("table_main.tex", table_main(d)),
                      ("table_real.tex", table_real(rc, rp))]:
        path = os.path.join(R, name)
        with open(path, "w") as f:
            f.write(txt + "\n")
        print("wrote", path)


if __name__ == "__main__":
    main()
