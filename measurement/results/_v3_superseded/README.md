# Superseded run 1 — scored against the 19 October reference standard

Executed 30 December 2026, 20:40–20:51. This is the run whose output triggered the
audit of the reference standard described in the manuscript's supplement.

| file | what it is |
|---|---|
| `raw_goldv3/` | the raw model responses (488 files) |
| `gold_cells_v3.json` | the reference standard this run was scored against |
| `error_profile.csv` | the field-level scoring |
| `error_mix.json` | the summary |

Applying the rule *two independently run models returning the same non-reference value
in the same cell is evidence about the reference* to this run showed 92% of one model's
apparent column-swap errors shared cell-for-cell with the other's, which located a
parser defect rather than a model failure.
