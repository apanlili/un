# DQP Batch 9 — Release 1.1, 8 December 2026

Release 1.1 replaces release 1.0 (6 December 2026): new historical input files (exact numbers) and one change in section 5; see section 9 of the specification.

Read `SPECIFICATION.md` first. Then:
- `config/manifest_rows_Batch9.csv`: the row of the new source metadata file of ODPI 2022 (section 2).
- `acceptance/`: twelve expected tables (`expected_<INDEX>_<YEAR>.csv`: the six editions of Batch 8 and six new ones), `expected_counts.csv`, `expected_scope_and_coverage.csv` (ODPI 2022 out of scope; the 38 countries of PHDI 2024 not covered), `expected_inputs.csv` (every input file, Drive id and SHA-256), `edge_cases_Batch9.csv`, and `check_outputs.py`.
- `requirements.txt`: what `check_outputs.py` needs.
- `CHANGELOG.md`.
- `build_batch9_release1.1.py`: the script that writes the expected tables from the outputs of DQP reference code 1.6.4.

The expected tables are equal to those of Batch 8 on every column of Batch 8 for the six editions of Batch 8; the new columns are `carried_forward`, `carried_since`, `first_year_at_source`, `latest_value_at_source`, `closest_value_at_source`, `closest_year_at_source`, `later_at_source`.

As in every batch, please send with your outputs your critical review (section 7) and the date by which you expect to have the batch in place.
