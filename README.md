# Large language model extraction of outcome data: measurement and propagation

Replication package for a study that measures what two large language models
actually get wrong when they extract numeric outcome data from randomized
controlled trial reports, and then traces that measured error profile through a
random-effects meta-analysis.

The headline result is that extraction failed by **omission rather than by a
wrong number**. For the numeric fields that enter a meta-analysis, three of four
model–prompt conditions produced no discrepant value at all; what the models did
instead was leave fields empty, and they left larger reported values empty more
often than smaller ones. Instructing a model never to leave a field empty
recovered most of the larger model's abstentions, but converted 9.3% of the
smaller model's abstained outcome fields into wrong numbers — the one
configuration that damaged a review, and it did so in the heterogeneity estimate
rather than in the pooled effect.

## What is here

```
measurement/     the real extraction run: corpus, prompts, model output, scoring
simulation/      a parametric sweep over seven error mechanisms (0%–30% rates)
analysis/        recomputes every number, table and figure reported in the paper
```

### measurement/

The reference standard is each trial's **own** results table, parsed from the same
JATS XML file that produced the plain text handed to the models, so no value was
transcribed by hand at any point.

| path | contents |
|---|---|
| `code/fetch_corpus.py` | builds the trial corpus from Europe PMC; writes the reference cells and the plain text given to the models |
| `code/parse_tables.py`, `code/rebuild_gold.py`, `code/validate_gold.py` | table parsing and the audit of the reference standard |
| `code/run_extraction.py` | the extraction run (two models × two prompts) |
| `code/classify_errors.py` | labels every field as agreeing, not extracted, or discrepant, and assigns a mechanism to each discrepancy |
| `code/analyse_profile.py` | the error profile |
| `code/propagate.py` | applies the measured study-level profile to simulated reviews |
| `data/trial_ids.csv` | the trial identifiers (PMCID), and which of them entered the scored corpus |
| `data/gold_cells.json` | the parsed reference cells |
| `results/error_profile.csv` | **the complete field-level output: 42,920 rows**, one per field decision |
| `results/raw/` | the raw model responses, with token counts |
| `results/propagation.csv` | the propagation grid |
| `ANALYSIS_PLAN.md` | the choices fixed before the extraction run |
| `GOLD_AUDIT_v4.md` | the audit that found and fixed a defect in the reference standard after the first run (in Turkish) |

Scope: 141 open-access randomized trials, 261 tables, 5,365 cells,
10,730 scored fields per condition, 564 model calls, 42,920 field decisions.

The article XML and plain text are **not** redistributed here; they belong to
their publishers. `data/trial_ids.csv` plus `code/fetch_corpus.py` reconstruct
them from Europe PMC.

### simulation/

The parametric sweep reported in the supplement: 882 cells (7 mechanisms × 7
imposed rates × *k* ∈ {10, 25, 50} × τ² ∈ {0, 0.03, 0.1} × μ ∈ {0, 0.3}; 5,000
replicates per cell). This part imposes an error rate rather than measuring one,
and applies one mechanism at a time. It exists to show where the measured profile
sits in the space of possible extraction behaviour.

### analysis/

`code/key_numbers.py` recomputes every number quoted in the paper from
`measurement/results/` and writes `results/key_numbers.json`; the figure and
table scripts read only that file. Running it reproduces the published
`key_numbers.json` exactly.

## Reproducing

```bash
pip install -r requirements.txt

# 1. corpus (writes measurement/data/{xml,text}/ and gold_cells.json)
cd measurement && python3 code/fetch_corpus.py 150

# 2. extraction — needs Anthropic API credentials; costs money
python3 code/run_extraction.py

# 3. scoring and propagation
python3 code/classify_errors.py
python3 code/analyse_profile.py
python3 code/propagate.py

# 4. every number, figure and table in the paper
cd ../analysis && python3 code/key_numbers.py
python3 code/make_fig1.py && python3 code/make_figures.py
python3 code/make_tables.py && python3 code/make_supp_tables.py
```

Steps 3 and 4 run from the committed artefacts alone — no API access and no
network needed. Only step 2 calls a model.

Credentials are never stored in this repository. `measurement/code/_auth.py`
reads an OAuth token from the local Anthropic CLI configuration at run time.

## Models

`claude-sonnet-5-6` and `claude-haiku-5-5`, each under two prompts: one that
permits an empty field, and one that requires a value. The verbatim prompts are
in the paper's supplement and in `code/run_extraction.py`.

## Data reuse

Code: MIT (see `LICENSE`). The derived data files in `measurement/results/` and
`measurement/data/gold_cells.json` may be reused freely with attribution. The
underlying trial reports remain subject to the terms of their original
publications.

## Contact

Fatih Gül — Department of Electrical and Electronics Engineering, and
Artificial Intelligence and Internet of Things Research Laboratory,
Recep Tayyip Erdoğan University, Rize, Türkiye ·
ORCID [0000-0001-5072-2122](https://orcid.org/0000-0001-5072-2122)
