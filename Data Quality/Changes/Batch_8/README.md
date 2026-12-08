# DQP Batch 8 — Release 1.1, 30 November 2026
Read `SPECIFICATION.md` first. Then:
- `inputs/`: the manifest 28b rows of the six real editions, the texts file 28b, the source types (section 2), and `TEST_2026/`, the four files of the constructed edition of test 9 (section 10). The raw, historical and provenance files of the real editions are listed with Drive id and SHA-256 in `acceptance/expected_inputs.csv`.
- `config/`: `factors.csv` (FII 2025 1332 only: the factor of LNOB 2025 3286 is withdrawn, section 2), `kpi_not_reconciled.csv`.
- `acceptance/`: `expected_inputs.csv`, `expected_counts.csv`, seven expected tables (the five editions, GII 2026 for test 8, TEST 2026 for test 9), `edge_cases.csv` (92 rows), `expected_kpi_review.csv` (220 rows), `check_outputs.py` and its test `test_check_outputs_NA.py` (run it first: TEST PASSED).
- `requirements.txt`: what `check_outputs.py` needs (Python 3.13).
- `CHANGELOG.md`.

**Tests 8 and 9 exercise rules that the five editions do not contain. Please run them and send the outputs; the batch is accepted only when they pass.**

`check_outputs.py` compares, on every cell: `match`, `page_category`, `b_reason`, `kpi_not_reconciled`, `kpi_no_series`, `note_ids`, `declared`, `floor_year`, `recent_from` (not for the KPIs of section 5), `published_value`, the year used (`year_inferred`) and `year_ref`. Both files are read as text: the category NA is compared as text, and an empty cell must be left empty (not "nan" or "None"). The other columns of the expected tables are for information and are not tested (list in section 10). `expected_counts.csv` and `expected_kpi_review.csv` are compared by you with your own counts and review report.

As in every batch, please send with your outputs your critical review (section 9): anything you find wrong, unclear or questionable in the specification, the rules or our expected tables.

Batches 4 to 7 must be in place before this one.
