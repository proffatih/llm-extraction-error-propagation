"""Turn the simulation grid into the paper's tables.

The headline deliverable is a tolerance table: for each error mechanism and
each review size, the largest extraction error rate at which every
pre-specified accuracy criterion still holds.

Writes: results/tolerance_table.csv, results/table_main.csv,
        results/table_egger.csv
"""
from __future__ import annotations

import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "results")

# Pre-specified acceptability criteria (fixed before looking at the results).
CRITERIA = {
    "pooled effect":  lambda r: abs(r["bias_mu"]) <= 0.05,      # SMD units
    "CI coverage":    lambda r: r["coverage_err"] >= 0.93,      # nominal 0.95
    "heterogeneity":  lambda r: abs(r["bias_I2"]) <= 5.0,       # percentage points
    "conclusion":     lambda r: r["flip_rate"] <= 0.05,         # decision stability
    "small-study test": lambda r: r["egger_rate_err"] <= 0.10,  # nominal 0.05
}

LABELS = {
    "transcription": "Transcription slip",
    "sd_as_se": "Dispersion misread (SD vs SE)",
    "arm_swap": "Arm reversal",
    "directional": "One-sided systematic misread",
    "confirmatory": "Prominence (confirmatory) selection",
    "missing_mcar": "Non-extraction, at random",
    "missing_mnar": "Non-extraction, size-related",
}
ORDER = ["transcription", "sd_as_se", "arm_swap", "directional",
         "confirmatory", "missing_mcar", "missing_mnar"]


def tolerance(df):
    """Largest error rate passing each criterion, per mechanism x k."""
    rows = []
    for (et, k), g in df.groupby(["error_type", "k"]):
        g = g.groupby("error_rate").mean(numeric_only=True).reset_index()
        g = g.sort_values("error_rate")
        rec = {"error_type": et, "mechanism": LABELS[et], "k": k}
        worst = 1.0
        for cname, test in CRITERIA.items():
            passing = 0.0
            for _, r in g.iterrows():
                if test(r):
                    passing = r["error_rate"]
                else:
                    break
            rec[cname] = passing
            worst = min(worst, passing)
        rec["all criteria"] = worst
        rows.append(rec)
    out = pd.DataFrame(rows)
    out["_o"] = out.error_type.map({e: i for i, e in enumerate(ORDER)})
    return out.sort_values(["_o", "k"]).drop(columns="_o").reset_index(drop=True)


def main():
    d = pd.read_csv(os.path.join(RESULTS, "simulation_grid.csv"))

    tol = tolerance(d)
    tol.to_csv(os.path.join(RESULTS, "tolerance_table.csv"), index=False)

    # Main results table: everything at the empirically anchored error rates.
    main = (d[d.error_rate.isin([0.05, 0.10, 0.20, 0.30])]
            .groupby(["error_type", "error_rate"])
            .agg(bias_mu=("bias_mu", "mean"),
                 rmse_mu=("rmse_mu", "mean"),
                 coverage=("coverage_err", "mean"),
                 bias_I2=("bias_I2", "mean"),
                 flip=("flip_rate", "mean"),
                 egger=("egger_rate_err", "mean"))
            .reset_index())
    main["mechanism"] = main.error_type.map(LABELS)
    main["_o"] = main.error_type.map({e: i for i, e in enumerate(ORDER)})
    main = main.sort_values(["_o", "error_rate"]).drop(columns="_o")
    main.to_csv(os.path.join(RESULTS, "table_main.csv"), index=False)

    # Does more evidence protect you? Coverage as k grows, at a 10% error rate.
    kk = (d[d.error_rate == 0.10]
          .groupby(["error_type", "k"])
          .agg(coverage=("coverage_err", "mean"), bias_mu=("bias_mu", "mean"),
               flip=("flip_rate", "mean"))
          .reset_index())
    kk["mechanism"] = kk.error_type.map(LABELS)
    kk.to_csv(os.path.join(RESULTS, "table_by_k.csv"), index=False)

    print("=== TOLERANCE (largest safe extraction error rate) ===")
    show = tol[["mechanism", "k", "pooled effect", "CI coverage",
                "heterogeneity", "conclusion", "small-study test", "all criteria"]]
    print(show.to_string(index=False))
    print("\n=== MAIN ===")
    print(main[["mechanism", "error_rate", "bias_mu", "coverage", "bias_I2",
                "flip", "egger"]].round(4).to_string(index=False))
    print("\n=== COVERAGE vs k at 10% error ===")
    print(kk.pivot_table(index="mechanism", columns="k",
                         values="coverage").round(3).to_string())


if __name__ == "__main__":
    main()
