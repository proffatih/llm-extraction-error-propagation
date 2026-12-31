# Analysis plan

**This file was written after the extraction run, on 31 December 2026.** The plan
it describes was fixed earlier: it entered the project's version control on
19 October 2026, 72 days before the run. This is a translation and tidy-up of that
record, not an independent one; the October file itself is deposited alongside it.
It records the choices fixed in advance and the two design revisions that preceded
them. No protocol was registered prospectively.

## Question

Published evaluations of large language model data extraction report an accuracy
figure. The question here is a different one: given the error profile a model
actually produces, what happens to the conclusions of a meta-analysis built on
its output — the pooled effect, heterogeneity, interval coverage and the
small-study test.

## Reference standard

The reference is **each trial's own structured results table**, parsed from its
JATS XML. The text handed to the model is the plain text of the same article,
tables included as text. Both therefore come from one source file, and no value
is transcribed by hand at any point.

Two earlier designs were tried and abandoned on measured yield, not on judgement:

| version | reference standard | measured yield | decision |
|---|---|---|---|
| v1 | the extraction table of a published meta-analysis, requiring ≥50% of its trials open access | 25 reviews → **0 usable** | threshold unreachable; the open-access share of a review's trials is structurally 17–48% |
| v2 | same, pooling across reviews | 30 reviews → 130 rows → 54 linked → **8 usable** | 0.27 trials per review; pipeline too fragile |
| **v3** | **the trial's own results table (JATS XML)** | 120 RCTs → **96 kept (80%)** | **adopted** |

The v3 standard is also the more defensible one: Gøtzsche et al. (2007) showed
that the extraction tables of published meta-analyses themselves contain
extraction errors, and "data extraction" is by definition the transfer of the
number the article reports.

**Stated limitation, fixed in advance:** clean text derived from JATS is an
easier setting than extraction from a PDF. The measured error rate is therefore
a **lower bound**. The framing is deliberate — *even in the easiest setting, the
mixture of errors looks like this* — and is reported as such.

## Table parser

The parser was rejected twice by its own audit before it was accepted:

| version | audit | root cause |
|---|---|---|
| v1 | **rejected** — 23% of cells had a duplicate (row, column) key; "p value" and "Total" were read as arms | the header row was being guessed |
| v2 | partial — 1,636 cells, but only 85 of 415 tables retained | `colspan` ignored; all 415 tables carry a colspan in the header |
| **v3** | **passed** — 100% clean, 0 duplicate keys, 223 tables | `<thead>` with colspan/rowspan expanded into a grid, multi-row headers merged, transposed layouts detected and excluded |

A further defect was found *after* the first extraction run and is documented in
`GOLD_AUDIT_v4.md`: the audit rule is that when two independently run models
return the same non-reference value in the same cell, the defect is in the
reference, not in the models.

The `outcome` label is assigned conservatively, from caption keywords. Results
are therefore reported twice: over all cells, and over the outcome subset that
actually enters a meta-analysis.

## Conditions

Two prompts, fixed before the run:

- an **abstain** prompt, which permits the model to leave a field empty;
- an **answer** prompt, which requires a value.

Each prompt was run against two models. The October plan specified the two prompt
arms but did **not** name the models; Claude Sonnet 5.6 and Claude Haiku 5.5 were
chosen at run time, giving four conditions.

The contrast between them is the point of the study: whether a tool configured
never to return an empty field converts a benign failure mode into a damaging
one.

## Scoring

Every field is labelled as agreeing with the trial's table, not extracted, or
discrepant. A value equal to the reference at the precision the model wrote it
counts as agreement. Each discrepancy is assigned one of seven mechanisms —
transcription, sd_as_se, arm_swap, directional, confirmatory, missing_mcar,
missing_mnar — or left unclassified.

## Propagation

The measured study-level profile is applied to simulated random-effects reviews
(*k* = 5 to 50, 5,000 replicates per cell), each paired with the same review
extracted without error. Three dropout models are reported: at random, by the
reported value (the measured mechanism), and by effect size. **The third is an
adversarial bound, not a measured mechanism**, and is labelled as such wherever
it appears.
