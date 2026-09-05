"""Apply the extraction-error mechanisms to three real, published meta-analyses.

The simulation says what errors do on average; this says what they would have
done to actual published syntheses. The data are fixed -- the only randomness
is which extraction cells the error hits -- so each row is the distribution of
conclusions a reviewer could have reached from the same papers with an
imperfect extraction step.

Datasets (via the metadat R package, re-exported to CSV in ../data):
  normand1999  k=9    stroke-unit vs routine care, length of stay (medicine)
  gibson2002   k=13   asthma self-management education (medicine)
  curtis1998   k=102  elevated CO2 and plant biomass (ecology)

Writes: results/real_data_clean.csv, results/real_data_perturbed.csv
"""
from __future__ import annotations

import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_core as sc

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data")
RESULTS = os.path.join(HERE, "..", "results")
os.makedirs(RESULTS, exist_ok=True)

DATASETS = {
    "normand1999": "Stroke unit vs. routine care, length of stay",
    "gibson2002":  "Asthma self-management education",
    "curtis1998":  "Elevated CO2 and plant biomass",
}
RATES = [0.05, 0.10, 0.20, 0.30]
B = 2000
ALPHA = 0.05


def load(name):
    df = pd.read_csv(os.path.join(DATA, name + ".csv"))
    return dict(
        m1=df["m1i"].to_numpy(float), sd1=df["sd1i"].to_numpy(float),
        n1=df["n1i"].to_numpy(float), m2=df["m2i"].to_numpy(float),
        sd2=df["sd2i"].to_numpy(float), n2=df["n2i"].to_numpy(float),
    )


def main():
    clean_rows, pert_rows = [], []

    for name, label in DATASETS.items():
        tab = load(name)
        base = sc.analyse(tab)
        clean_rows.append(dict(dataset=name, label=label, k=base["k"],
                               mu=base["mu"], se=base["se"], ci_lo=base["ci_lo"],
                               ci_hi=base["ci_hi"], p=base["p_pooled"],
                               tau2=base["tau2"], I2=base["I2"],
                               egger_p=base["egger_p"]))
        base_sig = base["p_pooled"] < ALPHA
        base_egger_sig = base["egger_p"] < ALPHA

        for et in sc.ERROR_TYPES[1:]:
            for p in RATES:
                rng = np.random.default_rng(abs(hash((name, et, p))) % (2 ** 32))
                mus, i2s, flips, egflips, big_i2 = [], [], [], [], []
                for _ in range(B):
                    bad_tab = sc.corrupt(tab, et, p, rng)
                    if len(bad_tab["m1"]) < 3:
                        continue
                    bad = sc.analyse(bad_tab)
                    mus.append(bad["mu"]); i2s.append(bad["I2"])
                    flips.append((bad["p_pooled"] < ALPHA) != base_sig)
                    egflips.append((bad["egger_p"] < ALPHA) != base_egger_sig)
                    big_i2.append(abs(bad["I2"] - base["I2"]) > 10.0)
                mus = np.asarray(mus); i2s = np.asarray(i2s)
                pert_rows.append(dict(
                    dataset=name, error_type=et, error_rate=p, B=len(mus),
                    mu_clean=base["mu"], mu_mean=mus.mean(),
                    mu_p2_5=np.percentile(mus, 2.5), mu_p97_5=np.percentile(mus, 97.5),
                    bias_mu=mus.mean() - base["mu"],
                    rel_bias_pct=100.0 * (mus.mean() - base["mu"]) / abs(base["mu"]),
                    I2_clean=base["I2"], I2_mean=i2s.mean(),
                    bias_I2=i2s.mean() - base["I2"],
                    p_I2_shift_gt10=float(np.mean(big_i2)),
                    conclusion_flip=float(np.mean(flips)),
                    egger_flip=float(np.mean(egflips)),
                ))
                print(f"  {name:12s} {et:14s} p={p:.3f}  "
                      f"dmu={mus.mean()-base['mu']:+.3f}  "
                      f"dI2={i2s.mean()-base['I2']:+5.1f}  "
                      f"flip={np.mean(flips):.3f}", flush=True)

    pd.DataFrame(clean_rows).to_csv(
        os.path.join(RESULTS, "real_data_clean.csv"), index=False)
    pd.DataFrame(pert_rows).to_csv(
        os.path.join(RESULTS, "real_data_perturbed.csv"), index=False)
    print("\nCLEAN BASELINES")
    print(pd.DataFrame(clean_rows).to_string(index=False))


if __name__ == "__main__":
    main()
