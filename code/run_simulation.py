"""Grid simulation: how far do LLM data-extraction errors propagate?

Paired design. For every replicate the *same* synthetic review is analysed
twice -- once from the clean extraction table and once after a given error
mechanism has corrupted a fraction p of the studies. All reported quantities
are therefore within-replicate differences, which removes any baseline quirk
of the DerSimonian-Laird estimator from the comparison.

Writes: results/simulation_grid.csv
"""
from __future__ import annotations

import os, sys, time, itertools
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim_core as sc

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, "..", "results")
os.makedirs(RESULTS, exist_ok=True)

# --------------------------------------------------------------------------- #
#  Design
# --------------------------------------------------------------------------- #
ERROR_TYPES = ["transcription", "sd_as_se", "arm_swap", "directional",
               "confirmatory", "missing_mcar", "missing_mnar"]
ERROR_RATES = [0.0, 0.025, 0.05, 0.10, 0.15, 0.20, 0.30]
K_STUDIES   = [10, 25, 50]
TAU2        = [0.0, 0.03, 0.10]            # realised I^2 is recorded, not assumed
MU          = [0.0, 0.3]                   # null and moderate true effect
N_REP       = 5000

ALPHA = 0.05


def run_cell(args):
    err_type, p, k, tau2, mu, seed = args
    rng = np.random.default_rng(seed)

    d_mu, d_I2, d_tau2 = [], [], []
    cov_clean, cov_err = [], []
    sig_clean, sig_err, flip = [], [], []
    eg_clean, eg_err = [], []
    k_used = []

    for _ in range(N_REP):
        tab = sc.generate_review(k, mu, tau2, rng)
        clean = sc.analyse(tab)
        bad_tab = sc.corrupt(tab, err_type, p, rng)
        if len(bad_tab["m1"]) < 3:
            continue
        bad = sc.analyse(bad_tab)

        d_mu.append(bad["mu"] - clean["mu"])
        d_I2.append(bad["I2"] - clean["I2"])
        d_tau2.append(bad["tau2"] - clean["tau2"])
        cov_clean.append(clean["ci_lo"] <= mu <= clean["ci_hi"])
        cov_err.append(bad["ci_lo"] <= mu <= bad["ci_hi"])
        sc_ = clean["p_pooled"] < ALPHA
        se_ = bad["p_pooled"] < ALPHA
        sig_clean.append(sc_); sig_err.append(se_); flip.append(sc_ != se_)
        eg_clean.append(clean["egger_p"] < ALPHA)
        eg_err.append(bad["egger_p"] < ALPHA)
        k_used.append(bad["k"])

    d_mu = np.asarray(d_mu); d_I2 = np.asarray(d_I2)
    return dict(
        error_type=err_type, error_rate=p, k=k, tau2=tau2, mu=mu,
        n_rep=len(d_mu),
        bias_mu=float(d_mu.mean()),
        abs_bias_mu=float(np.abs(d_mu).mean()),
        rmse_mu=float(np.sqrt((d_mu ** 2).mean())),
        sd_mu=float(d_mu.std(ddof=1)) if len(d_mu) > 1 else np.nan,
        bias_I2=float(d_I2.mean()),
        abs_bias_I2=float(np.abs(d_I2).mean()),
        bias_tau2=float(np.mean(d_tau2)),
        coverage_clean=float(np.mean(cov_clean)),
        coverage_err=float(np.mean(cov_err)),
        sig_rate_clean=float(np.mean(sig_clean)),
        sig_rate_err=float(np.mean(sig_err)),
        flip_rate=float(np.mean(flip)),
        egger_rate_clean=float(np.mean(eg_clean)),
        egger_rate_err=float(np.mean(eg_err)),
        mean_k_used=float(np.mean(k_used)),
    )


def main():
    cells = list(itertools.product(ERROR_TYPES, ERROR_RATES, K_STUDIES, TAU2, MU))
    jobs = [(*c, 20260905 + i) for i, c in enumerate(cells)]
    print(f"{len(jobs)} cells x {N_REP} replicates", flush=True)

    t0 = time.time()
    rows = []
    with ProcessPoolExecutor(max_workers=min(12, os.cpu_count())) as ex:
        for i, r in enumerate(ex.map(run_cell, jobs, chunksize=2), 1):
            rows.append(r)
            if i % 50 == 0:
                el = time.time() - t0
                print(f"  {i}/{len(jobs)} cells  {el:.0f}s  (eta {el/i*(len(jobs)-i):.0f}s)",
                      flush=True)

    df = pd.DataFrame(rows).sort_values(
        ["error_type", "k", "tau2", "mu", "error_rate"]).reset_index(drop=True)
    out = os.path.join(RESULTS, "simulation_grid.csv")
    df.to_csv(out, index=False)
    print(f"wrote {out}  ({len(df)} rows, {time.time()-t0:.0f}s)")


if __name__ == "__main__":
    main()
