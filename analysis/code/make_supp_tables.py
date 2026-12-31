#!/usr/bin/env python3
"""Supplement tables, written from artefacts."""
import csv, json, pathlib, collections
HERE = pathlib.Path(__file__).resolve().parents[1]
ROOT = HERE.parent
K = json.load(open(HERE / "results" / "key_numbers.json"))
OUT = HERE / "manuscript"
ORDER = ["claude-sonnet-5-6/abstain", "claude-sonnet-5-6/guess",
         "claude-haiku-5-5/abstain",  "claude-haiku-5-5/guess"]
NAME = {"claude-sonnet-5-6/abstain": ("Sonnet 5.6", "abstain"),
        "claude-sonnet-5-6/guess":   ("Sonnet 5.6", "answer"),
        "claude-haiku-5-5/abstain":  ("Haiku 5.5",  "abstain"),
        "claude-haiku-5-5/guess":    ("Haiku 5.5",  "answer")}
MECH = [("arm_swap", "Adjacent arm"), ("row_swap", "Adjacent row"),
        ("sd_as_se", "SD read as SE"), ("unit", "Unit or scale"),
        ("sign_flip", "Sign reversal"), ("other_value", "Unclassified")]

# ---- S1: mechanism counts
L = [r"\begin{tabular}{llrrrrrrr}", r"\toprule",
     r"Model & Prompt & " + " & ".join(n for _, n in MECH) + r" & Total \\", r"\midrule"]
for c in ORDER:
    d = K["profile_all_cells"][c]["mechanisms"]; m, p = NAME[c]
    cells = [str(d.get(k2, 0)) for k2, _ in MECH]
    L.append(f"{m} & {p} & " + " & ".join(cells) + f" & {K['profile_all_cells'][c]['wrong_n']} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]
(OUT / "tableS1.tex").write_text("\n".join(L) + "\n")

# ---- S2: non-extraction diagnostics
L = [r"\begin{tabular}{llrrrrrrr}", r"\toprule",
     r" & & \multicolumn{3}{c}{Not extracted, by table (\%)} & \multicolumn{2}{c}{All cells} & \multicolumn{2}{c}{Outcome cells} \\",
     r"\cmidrule(lr){3-5}\cmidrule(lr){6-7}\cmidrule(lr){8-9}",
     r"Model & Prompt & Baseline & Outcome & Other & Skipped & Read & Skipped & Read \\",
     r"\midrule"]
for c in ORDER:
    d = K["mnar"][c]; m, p = NAME[c]; bk = d["missing_by_table_kind"]
    L.append(f"{m} & {p} & {bk.get('baseline',0):.2f} & {bk.get('outcome',0):.2f} & {bk.get('other',0):.2f} "
             f"& {d['all']['median_gold_missing']:.2f} & {d['all']['median_gold_read']:.2f} "
             f"& {d['outcome']['median_gold_missing']:.2f} & {d['outcome']['median_gold_read']:.2f} \\\\")
L += [r"\bottomrule", r"\end{tabular}"]
(OUT / "tableS2.tex").write_text("\n".join(L) + "\n")

# ---- S3: abstain -> answer transition
labels = ["exact", "rounding", "missing", "arm_swap", "row_swap", "sd_as_se", "other_value"]
pretty = ["Agreed", "Rounded", "Still empty", "Adjacent arm", "Adjacent row", "SD as SE", "Unclassified"]
L = [r"\begin{tabular}{lr" + "r" * len(labels) + "}", r"\toprule",
     r"Model & Abstained & " + " & ".join(pretty) + r" \\", r"\midrule"]
for m in ["claude-sonnet-5-6", "claude-haiku-5-5"]:
    f = K["forcing"][m]; t = f["transition"]
    L.append(f"{NAME[m+'/abstain'][0]} & {f['n_abstained']} & " +
             " & ".join(str(t.get(l, 0)) for l in labels) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
(OUT / "tableS3.tex").write_text("\n".join(L) + "\n")

# ---- S4: parametric sweep (legacy 882-cell grid), worst over k at each rate
rows = list(csv.DictReader(open(ROOT / "simulation" / "results" / "simulation_grid.csv")))
PRETTY = {"transcription": "Transcription slip", "sd_as_se": "SD read as SE",
          "arm_swap": "Arm reversal", "directional": "One-sided systematic misread",
          "confirmatory": "Prominence (which result is extracted)",
          "missing_mcar": "Non-extraction, at random",
          "missing_mnar": "Non-extraction, size-related"}
RATES = [0.05, 0.10, 0.20]
L = [r"\begin{tabular}{l" + "rrr" * len(RATES) + "}", r"\toprule",
     r"Mechanism & " + " & ".join(r"\multicolumn{3}{c}{%d\%%}" % int(100 * r) for r in RATES) + r" \\"]
L.append("".join(r"\cmidrule(lr){%d-%d}" % (2 + 3 * i, 4 + 3 * i) for i in range(len(RATES))))
L.append(r" & " + " & ".join([r"$\mu$ & $I^2$ & cov."] * len(RATES)) + r" \\")
L.append(r"\midrule")
for et, lab in PRETTY.items():
    cells = []
    for rate in RATES:
        s = [r for r in rows if r["error_type"] == et and abs(float(r["error_rate"]) - rate) < 1e-9]
        if not s:
            cells += ["--", "--", "--"]; continue
        b = max((float(r["bias_mu"]) for r in s), key=abs)
        i2 = max((float(r["bias_I2"]) for r in s), key=abs)
        cv = min(float(r["coverage_err"]) for r in s)
        cells += ["$%+.3f$" % b, "$%+.1f$" % i2, "%.1f" % (100 * cv)]
    L.append(lab + " & " + " & ".join(cells) + r" \\")
L += [r"\bottomrule", r"\end{tabular}"]
(OUT / "tableS4.tex").write_text("\n".join(L) + "\n")
print("tableS1-S4 written")
