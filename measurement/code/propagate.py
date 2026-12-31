#!/usr/bin/env python3
"""
Faz A / adim 5 — OLCULMUS hata profilinin meta-analitik sonuclara yayilimi.

Girdi: results/error_profile.csv (gercek LLM kosusu, SONUC hucreleri)
Makine: Journal_of_Evidence_Based_Medicine/code/sim_core.py (ayni DGP ve analiz)

Fark: makalenin 882 hucresi hata oranini VARSAYIYORDU. Burada oran ve mekanizma
karisimi olculmus degerlerden geliyor. Iki calisma-duzeyi dusme modeli ile
sinirlandiriliyor:
  MCAR  — cekimserlik calismanin kendisinden bagimsiz
  MNAR  — olcumde gorulen yapi: BUYUK degerli hucreler daha cok atlaniyor
          (medyan altin deger: atlanan 25,4 / okunan 9,0) -> buyuk etkili
          calismalar daha cok dusuyor

Cikti: results/propagation.csv + results/propagation_summary.json
"""
import csv, json, sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "Journal_of_Evidence_Based_Medicine" / "code"))
from sim_core import generate_review, analyse            # noqa: E402

REPS = 5000
KS = (5, 10, 20, 50)
TAU2S = (0.0, 0.02, 0.08)
MUS = (0.0, 0.3)
Z = 1.959963985


def measured_profile():
    """Sonuc hucrelerinden calisma-duzeyi oranlar."""
    rows = [r for r in csv.DictReader(open(ROOT / "results" / "error_profile.csv"))
            if r["table_kind"] == "outcome"]
    st = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    for r in rows:
        s = st[(r["model"], r["arm"])][r["pmcid"]]
        s[0] += 1
        if r["label"] == "missing":
            s[1] += 1
        elif r["label"] not in ("exact", "rounding", "no_gold"):
            s[2] += 1
    out = {}
    for k, d in st.items():
        n = len(d)
        out["/".join(k).replace("claude-", "")] = {
            "n_trials": n,
            "p_drop": sum(1 for v in d.values() if v[1] > 0) / n,
            "p_wrong": sum(1 for v in d.values() if v[2] > 0) / n,
            "field_missing": sum(v[1] for v in d.values()) / sum(v[0] for v in d.values()),
            "field_wrong": sum(v[2] for v in d.values()) / sum(v[0] for v in d.values()),
        }
    return out


def apply_profile(tab, p_drop, p_wrong, mode, rng):
    """Olculmus profili bir cikarim tablosuna uygula."""
    k = len(tab["m1"])
    out = {kk: np.array(v, copy=True) for kk, v in tab.items()}

    if p_wrong > 0:                       # olculen yanlis degerler komsu-sutun tipi
        hit = rng.random(k) < p_wrong
        for i in np.flatnonzero(hit):
            out["m1"][i], out["m2"][i] = out["m2"][i], out["m1"][i]

    if p_drop > 0:
        if mode == "level":
            # OLCULEN iliski: buyuk DEGERLI hucreler daha cok atlaniyor (sonuc
            # hucrelerinde medyan altin deger 25,2 atlanan / 8,3 okunan).
            # Simulasyonda bunun karsiligi kol ORTALAMASININ buyuklugu.
            s_ = np.abs(out["m1"]) + np.abs(out["m2"])
        elif mode == "effect":
            # KARSIT SINIR (olculen mekanizma DEGIL): dusus dogrudan etki
            # buyuklugune gore siralanirsa ne olur.
            s_ = np.abs(out["m1"] - out["m2"]) / np.maximum(
                np.sqrt((out["sd1"] ** 2 + out["sd2"] ** 2) / 2.0), 1e-9)
        else:
            s_ = None
        if s_ is None:
            w = np.full(k, 1.0 / k)
        else:
            w = s_ - s_.min()
            w = w / w.sum() if w.sum() > 0 else np.full(k, 1.0 / k)
        n_drop = min(rng.binomial(k, p_drop), k - 3)
        if n_drop > 0:
            drop = rng.choice(k, size=n_drop, replace=False, p=w)
            keep = np.ones(k, bool)
            keep[drop] = False
            out = {kk: v[keep] for kk, v in out.items()}
    return out


def run_cell(k, tau2, mu, p_drop, p_wrong, mode, seed):
    rng = np.random.default_rng(seed)
    acc = defaultdict(list)
    for _ in range(REPS):
        clean = generate_review(k, mu, tau2, rng)
        rc = analyse(clean)
        rd = analyse(apply_profile(clean, p_drop, p_wrong, mode, rng))
        acc["mu_clean"].append(rc["mu"]); acc["mu_err"].append(rd["mu"])
        acc["I2_clean"].append(rc["I2"]); acc["I2_err"].append(rd["I2"])
        acc["cov_clean"].append(rc["ci_lo"] <= mu <= rc["ci_hi"])
        acc["cov_err"].append(rd["ci_lo"] <= mu <= rd["ci_hi"])
        acc["egg_clean"].append(rc["egger_p"] < 0.10 if rc["egger_p"] == rc["egger_p"] else False)
        acc["egg_err"].append(rd["egger_p"] < 0.10 if rd["egger_p"] == rd["egger_p"] else False)
        acc["k_err"].append(rd["k"])
    m = {kk: float(np.mean(v)) for kk, v in acc.items()}
    return dict(k=k, tau2=tau2, mu=mu, p_drop=round(p_drop, 4), p_wrong=round(p_wrong, 4),
                dropout=mode,
                bias=round(m["mu_err"] - mu, 4), bias_clean=round(m["mu_clean"] - mu, 4),
                d_bias=round(m["mu_err"] - m["mu_clean"], 4),
                I2_clean=round(m["I2_clean"], 2), I2_err=round(m["I2_err"], 2),
                d_I2=round(m["I2_err"] - m["I2_clean"], 2),
                cov_clean=round(100 * m["cov_clean"], 2), cov_err=round(100 * m["cov_err"], 2),
                d_cov=round(100 * (m["cov_err"] - m["cov_clean"]), 2),
                d_egger=round(100 * (m["egg_err"] - m["egg_clean"]), 2),
                egger_clean=round(100 * m["egg_clean"], 2), egger_err=round(100 * m["egg_err"], 2),
                k_retained=round(m["k_err"], 2))


def main():
    prof = measured_profile()
    print("== olculmus calisma-duzeyi profil (sonuc hucreleri) ==")
    for k, v in sorted(prof.items()):
        print(f"  {k:22s} dusen calisma={100*v['p_drop']:5.1f}%  yanlis tasiyan={100*v['p_wrong']:4.1f}%"
              f"   (alan: eksik {100*v['field_missing']:.1f}% / yanlis {100*v['field_wrong']:.2f}%)")

    rows, seed = [], 20261230
    for cond, v in sorted(prof.items()):
        for mode in ("MCAR", "level", "effect"):
            for k in KS:
                for tau2 in TAU2S:
                    for mu in MUS:
                        seed += 1
                        r = run_cell(k, tau2, mu, v["p_drop"], v["p_wrong"], mode, seed)
                        r["condition"] = cond
                        rows.append(r)
            print(f"  bitti: {cond} / {mode}", flush=True)

    with open(ROOT / "results" / "propagation.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)

    summ = {"profile": prof, "reps": REPS, "worst": {}}
    print(f"\n{'kosul':24s} {'dusus':7s} {'|D sapma|max':>13s} {'D I2 max':>9s} "
          f"{'D kapsama min':>14s} {'D Egger max':>12s}")
    for cond in sorted(prof):
        for dm in ("MCAR", "level", "effect"):
            sel = [r for r in rows if r["condition"] == cond and r["dropout"] == dm]
            w = {"abs_d_bias_max": max(abs(r["d_bias"]) for r in sel),
                 "d_I2_max": max(r["d_I2"] for r in sel),
                 "d_I2_min": min(r["d_I2"] for r in sel),
                 "coverage_min": min(r["cov_err"] for r in sel),
                 "coverage_clean_min": min(r["cov_clean"] for r in sel),
                 "d_coverage_min": min(r["d_cov"] for r in sel),
                 "egger_fp_max": max(r["egger_err"] for r in sel),
                 "egger_fp_clean_max": max(r["egger_clean"] for r in sel),
                 "d_egger_max": max(r["d_egger"] for r in sel)}
            summ["worst"][f"{cond}|{dm}"] = w
            print(f"{cond:24s} {dm:7s} {w['abs_d_bias_max']:13.4f} {w['d_I2_max']:9.2f} "
                  f"{w['d_coverage_min']:14.2f} {w['d_egger_max']:12.2f}")
    (ROOT / "results" / "propagation_summary.json").write_text(json.dumps(summ, indent=1))
    print("\n-> results/propagation.csv + propagation_summary.json")


if __name__ == "__main__":
    main()
