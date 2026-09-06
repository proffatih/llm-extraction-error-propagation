# Propagation of data-extraction errors into meta-analytic conclusions

Replication package for:

> Gül F. *Propagation of data-extraction errors into meta-analytic conclusions: a
> simulation study of LLM-assisted evidence synthesis.* Submitted to **Research
> Synthesis Methods**, 2026.

Large language models are increasingly used to extract study-level data for
systematic reviews, and every published evaluation reports the same thing:
accuracy is high but not perfect, and it is worst exactly where meta-analysis
needs it most — numeric outcome fields. This repository contains everything
needed to reproduce the study's answer to the question the accuracy literature
leaves open: **what does a given extraction error rate actually do to the
conclusions a review reports?**

## Headline results

| | |
|---|---|
| At a **10% extraction error rate**, the pooled standardised mean difference moves by | **≤ 0.05** |
| …while *I²* is inflated by up to | **+27 percentage points** |
| …CI coverage falls to | **81%** |
| …and the Egger test rejects, in a literature with **no publication bias at all** | **up to 29%** (nominal 5%) |

Three consequences:

1. **The pooled effect is the last thing to break**, so verifying it is the least
   informative check a review team can run.
2. **Prominence (confirmatory) selection is invisible** in the pooled effect
   (bias +0.0003 at the null) while adding **+21 points** of spurious *I²*.
3. **Systematic errors get worse as reviews grow**: coverage falls from 91% at
   *k*=10 to 81% at *k*=50, because the bias does not shrink but the standard
   error does.

Silent non-extraction — the model declining to report a value — is the one
benign failure mode.

## Reproducing

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

python code/run_simulation.py    # 882 cells x 5000 replicates  (~5 min, 12 cores)
python code/validate_real.py     # 3 published meta-analyses x 2000 draws (~2 min)
python code/make_tables.py       # tolerance table + summary tables (CSV)
python code/make_tables_tex.py   # the article's LaTeX tables, generated from those results
python code/make_schematic.py    # Figure 1 (conceptual)
python code/make_figures.py      # Figures 2-6 (PDF + PNG, 600 dpi) + alt-text
python code/audit_numbers.py     # asserts every number in the article against the results
```

`audit_numbers.py` is the guard rail: it re-derives all 110 numeric claims made in
the manuscript from the result files and fails loudly if any of them drifts.

Every cell uses an explicitly seeded `numpy.random.default_rng` stream (base
seed `20260905`, offset by cell index); real-data draws are seeded from a hash
of dataset, mechanism and rate. Reruns reproduce the published numbers exactly.

## Layout

| Path | Contents |
|---|---|
| `code/sim_core.py` | Data-generating model, the seven error mechanisms, Hedges' *g*, DerSimonian–Laird meta-analysis, Egger's test |
| `code/run_simulation.py` | The 882-cell grid (paired design: same review analysed clean and corrupted) |
| `code/validate_real.py` | The same mechanisms applied to three published meta-analyses |
| `code/make_tables.py` | Tolerance table and summary tables (CSV) |
| `code/make_tables_tex.py` | The article's LaTeX tables, generated from the results |
| `code/make_schematic.py` / `make_figures.py` | Figures 1-6 as they appear in the article |
| `code/figstyle.py` | Figure style: Times-metric fonts, Okabe-Ito colour-vision-safe palette, redundant markers and dash patterns |
| `code/audit_numbers.py` | Re-derives every numeric claim in the article and asserts it |
| `data/` | The three meta-analytic datasets, exported to CSV |
| `results/` | Full result grid, real-data perturbations, tolerance table, and `key_numbers.txt` (every number quoted in the article) |
| `figures/` | Figures 1-6 as PDF and 600 dpi PNG, plus accessibility alt-text for each |

## The seven error mechanisms

Each is a concrete mistake on a cell of the extraction table, not an abstract
perturbation of an effect size:

1. **Transcription slip** — a decimal place off, or two digits transposed
2. **Dispersion misread** — a standard error taken as a standard deviation (the
   error Gøtzsche et al. documented in Cochrane reviews)
3. **Arm reversal** — intervention and comparator columns swapped
4. **One-sided systematic misread** — all affected studies shifted the same way
5. **Prominence (confirmatory) selection** — the most emphasised outcome is
   extracted, amplifying each study's own finding
6. **Non-extraction, at random**
7. **Non-extraction, size-related** — smaller, less well-formatted reports dropped

Error rates span 0–30%, bracketing the accuracy reported in the LLM-extraction
literature (72.6–75.3% overall accuracy ⇒ *p* ≈ 0.25–0.28; 87–90% for tuned
prompts ⇒ *p* ≈ 0.10–0.13).

## Validation

* The pooled estimate, its standard error, *Q*, *τ²* and *I²* agree with
  `statsmodels.stats.meta_analysis` to **eight decimal places**.
* All cells at a 0% error rate return bias, *I²* shift and conclusion-flip rate
  **identically zero**.
* The clean pipeline is unbiased for *μ*; coverage under no error ranges from
  91.2% to 96.6%, the low end at *k*=10 with *τ²*=0.10, matching the known
  under-coverage of DerSimonian–Laird intervals when heterogeneity is high and
  studies are few.
* `audit_numbers.py` checks all 110 numeric claims in the article: **110 pass, 0 fail**.

## No language model was run in this study

Extraction error is modelled parametrically, with the rate range calibrated to
published accuracy evaluations. This isolates the propagation question from any
particular model, prompt or version. The cost — stated in the article's
Limitations — is that the mechanisms are stylised representations of documented
failure modes rather than measurements of any one system's behaviour.

## Data provenance

The three meta-analytic datasets are redistributions of data published in:

* Normand SLT. *Meta-analysis: formulating, evaluating, combining, and
  reporting.* Stat Med. 1999;18(3):321-359. doi:10.1002/(SICI)1097-0258(19990215)18:3<321::AID-SIM28>3.0.CO;2-P
* Gibson PG, Powell H, Wilson A, et al. *Self-management education and regular
  practitioner review for adults with asthma.* Cochrane Database Syst Rev.
  2002:CD001117. doi:10.1002/14651858.CD001117
* Curtis PS, Wang X. *A meta-analysis of elevated CO₂ effects on woody plant
  mass, form, and physiology.* Oecologia. 1998;113(3):299-313. doi:10.1007/s004420050381

obtained via the [`metadat`](https://wviechtb.github.io/metadat/) R package
(Viechtbauer W. *Conducting meta-analyses in R with the metafor package.*
J Stat Softw. 2010;36(3):1-48. doi:10.18637/jss.v036.i03).

## Licence

Code and results: MIT (see `LICENSE`). The redistributed datasets remain
subject to the terms of their original publications.

## Contact

Fatih Gül — Department of Electrical and Electronics Engineering, and
Artificial Intelligence and Internet of Things Research Laboratory,
Recep Tayyip Erdoğan University, Rize, Türkiye
· fatih.gul@erdogan.edu.tr · ORCID [0000-0001-5072-2122](https://orcid.org/0000-0001-5072-2122)
