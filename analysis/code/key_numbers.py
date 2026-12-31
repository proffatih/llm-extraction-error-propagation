#!/usr/bin/env python3
"""Every number quoted in the JCE manuscript, recomputed from the measurement
artefacts. Writes results/key_numbers.json so the text can be audited against it."""
import csv, json, statistics, collections, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
MEAS = ROOT / "measurement" / "results"
OUT  = pathlib.Path(__file__).resolve().parents[1] / "results"
OUT.mkdir(exist_ok=True)

rows = list(csv.DictReader(open(MEAS / "error_profile.csv")))
# "rounding" = value equal to the gold value at the precision the model wrote it;
# counted as agreement, not as a discrepant value (same convention as classify_errors.py).
WRONG = {"arm_swap", "row_swap", "other_value", "sd_as_se", "unit", "sign_flip"}

def pct(n, d): return round(100.0 * n / d, 2) if d else None

K = {}

# ---------------------------------------------------------------- corpus
conds = sorted({(r["model"], r["arm"]) for r in rows})
K["conditions"] = ["%s/%s" % c for c in conds]
per_cond = len(rows) // len(conds)
K["corpus"] = {
    "n_conditions": len(conds),
    "fields_per_condition": per_cond,
    "field_decisions_total": len(rows),
    "trials": len({r["pmcid"] for r in rows}),
    "tables": len({(r["pmcid"], r["table"]) for r in rows}),
    "cells": len({(r["pmcid"], r["table"], r["cell_id"]) for r in rows}),
    "llm_calls": len(conds) * len({r["pmcid"] for r in rows}),
}
kinds = collections.Counter((r["pmcid"], r["table"], r["cell_id"], r["table_kind"])
                            for r in rows if (r["model"], r["arm"]) == conds[0])
K["corpus"]["cells_by_table_kind"] = dict(collections.Counter(k[3] for k in kinds))
K["corpus"]["outcome_trials"] = len({r["pmcid"] for r in rows if r["table_kind"] == "outcome"})

# ------------------------------------------------- profile, all / outcome
def profile(sel, label):
    out = {}
    for m, a in conds:
        sub = [r for r in rows if r["model"] == m and r["arm"] == a and sel(r)]
        n = len(sub)
        c = collections.Counter(r["label"] for r in sub)
        w = sum(v for k2, v in c.items() if k2 in WRONG)
        out["%s/%s" % (m, a)] = {
            "n_fields": n, "exact": pct(c["exact"], n), "missing": pct(c["missing"], n),
            "rounded": pct(c["rounding"], n),
            "wrong": pct(w, n), "wrong_n": w,
            "mechanisms": {k2: v for k2, v in sorted(c.items()) if k2 in WRONG},
        }
    K[label] = out
    return out

profile(lambda r: True, "profile_all_cells")
profile(lambda r: r["table_kind"] == "outcome", "profile_outcome_cells")

# ------------------------------------------------------- MNAR: value level
mn = {}
for m, a in conds:
    sub = [r for r in rows if r["model"] == m and r["arm"] == a]
    for scope, f in (("all", lambda r: True), ("outcome", lambda r: r["table_kind"] == "outcome")):
        s = [r for r in sub if f(r)]
        miss = [abs(float(r["gold"])) for r in s if r["label"] == "missing" and r["gold"] not in ("", None)]
        pres = [abs(float(r["gold"])) for r in s if r["label"] != "missing" and r["gold"] not in ("", None)]
        mn.setdefault("%s/%s" % (m, a), {})[scope] = {
            "median_gold_missing": round(statistics.median(miss), 2) if miss else None,
            "median_gold_read":    round(statistics.median(pres), 2) if pres else None,
            "n_missing": len(miss), "n_read": len(pres),
        }
    bykind = {}
    for kind in sorted({r["table_kind"] for r in sub}):
        s = [r for r in sub if r["table_kind"] == kind]
        bykind[kind] = pct(sum(1 for r in s if r["label"] == "missing"), len(s))
    mn["%s/%s" % (m, a)]["missing_by_table_kind"] = bykind
K["mnar"] = mn

# --------------------------------------------- forcing: abstain -> guess
force = {}
for m in sorted({c[0] for c in conds}):
    ab = {(r["pmcid"], r["table"], r["cell_id"], r["field"]): r
          for r in rows if r["model"] == m and r["arm"] == "abstain"}
    gu = {(r["pmcid"], r["table"], r["cell_id"], r["field"]): r
          for r in rows if r["model"] == m and r["arm"] == "guess"}
    keys = [k2 for k2, r in ab.items() if r["label"] == "missing" and k2 in gu]
    t = collections.Counter(gu[k2]["label"] for k2 in keys)
    n = len(keys)
    force[m] = {"n_abstained": n,
                "rescued_exact_pct": pct(t["exact"], n),
                "corrupted_pct": pct(sum(v for k2, v in t.items() if k2 in WRONG), n),
                "still_missing_pct": pct(t["missing"], n),
                "transition": dict(sorted(t.items()))}
    # outcome-only
    ko = [k2 for k2 in keys if ab[k2]["table_kind"] == "outcome"]
    to = collections.Counter(gu[k2]["label"] for k2 in ko)
    force[m]["outcome_only"] = {"n_abstained": len(ko),
        "rescued_exact_pct": pct(to["exact"], len(ko)),
        "corrupted_pct": pct(sum(v for k2, v in to.items() if k2 in WRONG), len(ko))}
K["forcing"] = force

# ------------------------------------------------------- study-level load
study = {}
for m, a in conds:
    sub = [r for r in rows if r["model"] == m and r["arm"] == a and r["table_kind"] == "outcome"]
    by = collections.defaultdict(list)
    for r in sub: by[r["pmcid"]].append(r)
    n = len(by)
    any_missing = sum(1 for v in by.values() if any(r["label"] == "missing" for r in v))
    any_wrong   = sum(1 for v in by.values() if any(r["label"] in WRONG for r in v))
    all_missing = sum(1 for v in by.values() if all(r["label"] == "missing" for r in v))
    study["%s/%s" % (m, a)] = {"n_trials_with_outcome_cells": n,
        "pct_trials_any_missing_field": pct(any_missing, n),
        "pct_trials_any_wrong_field": pct(any_wrong, n),
        "pct_trials_all_fields_missing": pct(all_missing, n)}
K["study_level"] = study

# ----------------------------------------------------------- propagation
prop = list(csv.DictReader(open(MEAS / "propagation.csv")))
K["propagation_design"] = {
    "reps": json.load(open(MEAS / "propagation_summary.json"))["reps"],
    "cells": len(prop),
    "k": sorted({int(r["k"]) for r in prop}),
    "tau2": sorted({float(r["tau2"]) for r in prop}),
    "mu": sorted({float(r["mu"]) for r in prop}),
    "dropout_models": sorted({r["dropout"] for r in prop}),
}
pw = {}
for cond in sorted({r["condition"] for r in prop}):
    for dm in sorted({r["dropout"] for r in prop}):
        s = [r for r in prop if r["condition"] == cond and r["dropout"] == dm]
        if not s: continue
        pw["%s|%s" % (cond, dm)] = {
            "abs_d_bias_max": round(max(abs(float(r["d_bias"])) for r in s), 4),
            "d_I2_max": round(max(float(r["d_I2"]) for r in s), 2),
            "d_cov_min": round(min(float(r["d_cov"]) for r in s), 2),
            "d_egger_max": round(max(float(r["d_egger"]) for r in s), 2),
            "cov_clean_min": round(min(float(r["cov_clean"]) for r in s), 2),
            "cov_err_min": round(min(float(r["cov_err"]) for r in s), 2),
        }
K["propagation_worst"] = pw
K["propagation_profile"] = json.load(open(MEAS / "propagation_summary.json"))["profile"]

json.dump(K, open(OUT / "key_numbers.json", "w"), indent=1)
print(json.dumps(K, indent=1))
