"""Core machinery for the LLM extraction-error propagation study.

Everything a meta-analyst actually does is reproduced here at the level of the
*extracted numbers*, so that an extraction error is a concrete mistake on a
concrete cell of the extraction table -- not an abstract perturbation of an
effect size.

Pipeline per simulated review:
    generate arm-level summaries -> corrupt some cells -> compute Hedges' g
    -> random-effects meta-analysis (DerSimonian-Laird) -> I^2, tau^2, Egger

Author: Fatih Gul
"""
from __future__ import annotations

import numpy as np
from scipy import stats

# --------------------------------------------------------------------------- #
#  1. Data-generating model: a two-arm continuous-outcome meta-analysis
# --------------------------------------------------------------------------- #

def draw_sample_sizes(k, rng, median=50, sigma=0.7, lo=12, hi=1000):
    """Per-arm sample sizes, log-normal around a realistic clinical median."""
    n = rng.lognormal(mean=np.log(median), sigma=sigma, size=k)
    return np.clip(np.round(n), lo, hi).astype(int)


def generate_review(k, mu, tau2, rng):
    """One clean (error-free) extraction table.

    Returns a dict of arm-level summaries as they would appear in the papers:
    m1/sd1/n1 (treatment) and m2/sd2/n2 (control). Outcome scale is fixed at
    sd=1 in the population so that the raw mean difference *is* the SMD.
    """
    n1 = draw_sample_sizes(k, rng)
    n2 = draw_sample_sizes(k, rng)
    theta = rng.normal(mu, np.sqrt(tau2), size=k)          # true study effects

    # population SD of the outcome, varying across studies (scale nuisance)
    sd_pop = np.exp(rng.normal(np.log(10.0), 0.25, size=k))

    # observed arm means: sampling error around the true arm means
    m2 = rng.normal(50.0, 5.0, size=k)                      # control arm level
    m1 = m2 + theta * sd_pop                                # treatment arm level
    m1 = m1 + rng.normal(0, sd_pop / np.sqrt(n1))
    m2 = m2 + rng.normal(0, sd_pop / np.sqrt(n2))

    # observed within-arm SDs (chi distribution around sd_pop)
    sd1 = sd_pop * np.sqrt(rng.chisquare(n1 - 1) / (n1 - 1))
    sd2 = sd_pop * np.sqrt(rng.chisquare(n2 - 1) / (n2 - 1))

    return dict(m1=m1, sd1=sd1, n1=n1, m2=m2, sd2=sd2, n2=n2, theta=theta)


# --------------------------------------------------------------------------- #
#  2. Effect sizes: Hedges' g from arm-level summaries
# --------------------------------------------------------------------------- #

def hedges_g(tab):
    """Hedges' g and its sampling variance from an extraction table."""
    n1, n2 = tab["n1"].astype(float), tab["n2"].astype(float)
    sd1, sd2 = tab["sd1"], tab["sd2"]
    df = n1 + n2 - 2.0
    s_pooled = np.sqrt(((n1 - 1) * sd1 ** 2 + (n2 - 1) * sd2 ** 2) / df)
    s_pooled = np.maximum(s_pooled, 1e-9)
    d = (tab["m1"] - tab["m2"]) / s_pooled
    J = 1.0 - 3.0 / (4.0 * df - 1.0)                        # small-sample correction
    g = J * d
    v = (n1 + n2) / (n1 * n2) + g ** 2 / (2.0 * (n1 + n2))
    return g, np.maximum(v, 1e-12)


# --------------------------------------------------------------------------- #
#  3. Random-effects meta-analysis (DerSimonian-Laird) + diagnostics
# --------------------------------------------------------------------------- #

def meta_dl(y, v):
    """DerSimonian-Laird random-effects meta-analysis.

    Returns pooled estimate, its SE, Q, tau^2, I^2 (percent).
    """
    k = len(y)
    w = 1.0 / v
    mu_fe = np.sum(w * y) / np.sum(w)
    Q = float(np.sum(w * (y - mu_fe) ** 2))
    if k > 1:
        C = np.sum(w) - np.sum(w ** 2) / np.sum(w)
        tau2 = max(0.0, (Q - (k - 1)) / C)
        I2 = 100.0 * max(0.0, (Q - (k - 1)) / Q) if Q > 0 else 0.0
    else:
        tau2, I2 = 0.0, 0.0
    ws = 1.0 / (v + tau2)
    mu = float(np.sum(ws * y) / np.sum(ws))
    se = float(np.sqrt(1.0 / np.sum(ws)))
    return dict(mu=mu, se=se, Q=Q, tau2=tau2, I2=I2, k=k)


def egger_test(y, v):
    """Egger's regression test for funnel-plot asymmetry.

    Standard form: regress the standard normal deviate y/se on precision 1/se
    and test whether the intercept differs from zero.
    """
    k = len(y)
    if k < 3:
        return np.nan, np.nan
    se = np.sqrt(v)
    snd = y / se
    prec = 1.0 / se
    X = np.column_stack([np.ones(k), prec])
    beta, *_ = np.linalg.lstsq(X, snd, rcond=None)
    resid = snd - X @ beta
    dof = k - 2
    sigma2 = float(resid @ resid) / dof
    cov = sigma2 * np.linalg.inv(X.T @ X)
    t = beta[0] / np.sqrt(cov[0, 0])
    p = 2.0 * stats.t.sf(abs(t), dof)
    return float(beta[0]), float(p)


def analyse(tab):
    """Full analysis of one extraction table."""
    g, v = hedges_g(tab)
    res = meta_dl(g, v)
    b0, p_egger = egger_test(g, v)
    z = res["mu"] / res["se"]
    res["p_pooled"] = float(2.0 * stats.norm.sf(abs(z)))
    res["ci_lo"] = res["mu"] - 1.959963985 * res["se"]
    res["ci_hi"] = res["mu"] + 1.959963985 * res["se"]
    res["egger_p"] = p_egger
    res["egger_b0"] = b0
    return res


# --------------------------------------------------------------------------- #
#  4. Extraction-error models
# --------------------------------------------------------------------------- #
#  Each corrupts a *fraction p of studies* in an already-generated table.
#  Every mechanism below is documented in the LLM-extraction literature:
#  transcription/digit slips, SD-vs-SE confusion, arm reversal, preferential
#  reporting of the most prominent (often significant) outcome, and silent
#  non-extraction.

ERROR_TYPES = ("none", "transcription", "sd_as_se", "arm_swap",
               "directional", "confirmatory", "missing_mcar", "missing_mnar")


def _pick(k, p, rng):
    """Indices of the studies hit by the error (each study hit independently)."""
    n_hit = rng.binomial(k, p)
    return rng.choice(k, size=n_hit, replace=False)


def corrupt(tab, err_type, p, rng):
    """Return a corrupted copy of the extraction table."""
    out = {key: np.array(val, copy=True) for key, val in tab.items()}
    k = len(out["m1"])
    if err_type == "none" or p <= 0:
        return out
    idx = _pick(k, p, rng)
    if idx.size == 0:
        return out

    if err_type == "transcription":
        # A digit slip on a randomly chosen numeric cell of the row: the value
        # is read one decimal place off, or two digits are transposed.
        for i in idx:
            field = rng.choice(["m1", "m2", "sd1", "sd2"])
            if rng.random() < 0.5:
                factor = 10.0 if rng.random() < 0.5 else 0.1
                out[field][i] = out[field][i] * factor
            else:
                s = f"{abs(out[field][i]):.4f}".replace(".", "")
                lst = list(s)
                if len(lst) > 3:
                    j = int(rng.integers(0, len(lst) - 1))
                    lst[j], lst[j + 1] = lst[j + 1], lst[j]
                out[field][i] = np.sign(out[field][i]) * float("".join(lst)) / 1e4
            if field.startswith("sd"):
                out[field][i] = max(abs(out[field][i]), 1e-6)

    elif err_type == "sd_as_se":
        # The reported quantity was a standard error, extracted as a standard
        # deviation (or vice versa): the SD is off by a factor sqrt(n).
        for i in idx:
            arm = 1 if rng.random() < 0.5 else 2
            n = out[f"n{arm}"][i]
            out[f"sd{arm}"][i] = out[f"sd{arm}"][i] / np.sqrt(n)

    elif err_type == "arm_swap":
        # Intervention and comparator columns reversed -> the effect flips sign.
        for i in idx:
            for a, b in (("m1", "m2"), ("sd1", "sd2"), ("n1", "n2")):
                out[a][i], out[b][i] = out[b][i], out[a][i]

    elif err_type == "directional":
        # Non-differential but one-sided: the mis-read is systematically in one
        # direction (e.g. a change score consistently taken as an endpoint
        # value). Every affected study is shifted the same way, regardless of
        # what that study actually found.
        for i in idx:
            sd_pooled = np.sqrt((out["sd1"][i] ** 2 + out["sd2"][i] ** 2) / 2.0)
            out["m1"][i] = out["m1"][i] + 0.5 * sd_pooled

    elif err_type == "confirmatory":
        # Differential: where a paper reports several outcomes or timepoints,
        # the model extracts the most prominently reported one, which is the
        # one the authors emphasised -- typically their largest effect. The
        # error therefore amplifies whatever each study already found.
        for i in idx:
            sd_pooled = np.sqrt((out["sd1"][i] ** 2 + out["sd2"][i] ** 2) / 2.0)
            direction = np.sign(out["m1"][i] - out["m2"][i])
            if direction == 0:
                direction = 1.0
            out["m1"][i] = out["m1"][i] + 0.5 * sd_pooled * direction

    elif err_type == "missing_mcar":
        # Silent non-extraction, completely at random: a study is dropped for
        # reasons unrelated to its size or its result.
        keep = np.ones(k, dtype=bool)
        n_drop = min(len(idx), k - 3)
        if n_drop > 0:
            keep[rng.choice(k, size=n_drop, replace=False)] = False
        out = {key: val[keep] for key, val in out.items()}

    elif err_type == "missing_mnar":
        # Silent non-extraction. Not at random: studies that are harder to
        # parse are smaller, so drop probability is weighted toward small n.
        keep = np.ones(k, dtype=bool)
        weight = 1.0 / (out["n1"] + out["n2"])
        weight = weight / weight.sum()
        n_drop = min(len(idx), k - 3)          # never fall below 3 studies
        if n_drop > 0:
            drop = rng.choice(k, size=n_drop, replace=False, p=weight)
            keep[drop] = False
        out = {key: val[keep] for key, val in out.items()}

    else:
        raise ValueError(f"unknown error type: {err_type}")

    return out
