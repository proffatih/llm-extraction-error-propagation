#!/usr/bin/env python3
"""LaTeX tables, written from results/key_numbers.json so no value is typed by hand."""
import json, pathlib
HERE = pathlib.Path(__file__).resolve().parents[1]
K = json.load(open(HERE / "results" / "key_numbers.json"))
OUT = HERE / "manuscript"; OUT.mkdir(exist_ok=True)

ORDER = ["claude-sonnet-5-6/abstain", "claude-sonnet-5-6/guess",
         "claude-haiku-5-5/abstain",  "claude-haiku-5-5/guess"]
NAME  = {"claude-sonnet-5-6/abstain": ("Sonnet 5.6", "abstain"),
         "claude-sonnet-5-6/guess":   ("Sonnet 5.6", "answer"),
         "claude-haiku-5-5/abstain":  ("Haiku 5.5",  "abstain"),
         "claude-haiku-5-5/guess":    ("Haiku 5.5",  "answer")}

def f2(x): return "%.2f" % x

# ---------------------------------------------------------------- Table 1
L = []
L.append(r"\begin{tabular}{llrrr@{\hspace{10pt}}rrr}")
L.append(r"\toprule")
L.append(r" & & \multicolumn{3}{c}{All extracted cells} & \multicolumn{3}{c}{Outcome-table cells} \\")
L.append(r"\cmidrule(lr){3-5}\cmidrule(lr){6-8}")
L.append(r"Model & Prompt & Agreed & Not & Discrepant & Agreed & Not & Discrepant \\")
L.append(r" & & (\%) & extracted (\%) & (\%) & (\%) & extracted (\%) & (\%) \\")
L.append(r"\midrule")
for c in ORDER:
    a, o = K["profile_all_cells"][c], K["profile_outcome_cells"][c]
    m, p = NAME[c]
    L.append(f"{m} & {p} & {f2(a['exact']+a['rounded'])} & {f2(a['missing'])} & {f2(a['wrong'])} "
             f"& {f2(o['exact']+o['rounded'])} & {f2(o['missing'])} & {f2(o['wrong'])} \\\\")
L.append(r"\bottomrule")
L.append(r"\end{tabular}")
(OUT / "table1.tex").write_text("\n".join(L) + "\n")

# ---------------------------------------------------------------- Table 2
SHORT = {"sonnet-5-6/abstain": ("Sonnet 5.6", "abstain"), "sonnet-5-6/guess": ("Sonnet 5.6", "answer"),
         "haiku-5-5/abstain":  ("Haiku 5.5",  "abstain"), "haiku-5-5/guess":  ("Haiku 5.5",  "answer")}
DROP = [("MCAR", "At random"), ("level", "By reported value"), ("effect", "By effect size")]
L = [r"\begin{tabular}{llrrrr}", r"\toprule",
     r"Model & Prompt & Pooled effect & $I^2$ & Coverage & Small-study test \\",
     r" & & (SMD) & (points) & (points) & (points) \\", r"\midrule"]
for dm, dlabel in DROP:
    L.append(r"\multicolumn{6}{l}{\emph{Fields not extracted: " + dlabel.lower() + r"}} \\")
    for c in ["sonnet-5-6/abstain", "sonnet-5-6/guess", "haiku-5-5/abstain", "haiku-5-5/guess"]:
        w = K["propagation_worst"][f"{c}|{dm}"]
        m, p = SHORT[c]
        L.append(f"\\quad {m} & {p} & {w['abs_d_bias_max']:.3f} & ${w['d_I2_max']:+.1f}$ "
                 f"& ${w['d_cov_min']:+.1f}$ & ${w['d_egger_max']:+.1f}$ \\\\")
    if dm != DROP[-1][0]: L.append(r"\addlinespace")
L += [r"\bottomrule", r"\end{tabular}"]
(OUT / "table2.tex").write_text("\n".join(L) + "\n")
print("table1.tex, table2.tex written")
