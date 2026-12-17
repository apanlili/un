# DQP Batch 10 — Release 1.0, 14 December 2026

Read `SPECIFICATION.md` first. Then:
- `config/`: the data files that replace anything written in the code (section 2): `manifest_register.csv`, `page_scope.csv`, `decisions_register.csv`, `settings.csv`.
- `acceptance/`: twenty expected tables (`expected_<INDEX>_<YEAR>.csv`: the twelve editions of Batch 9 and eight new ones), `expected_counts.csv`, `expected_scope_and_coverage.csv`, `expected_inputs.csv` (every input file, Drive id and SHA-256), `edge_cases_Batch10.csv`, `category_changes_reference_1.6.4_to_1.6.5.csv`, `check_outputs.py`, and the files of the tests of section 9.2 (`manifest_test_NH1_new_edition.csv`, `expected_TEST_2025_test_NH1.csv`, `expected_WPS_2025_test_NH2.csv`).
- `requirements.txt`: what `check_outputs.py` needs.
- `CHANGELOG.md`.
- `build_batch10_release1.0.py`: writes the expected tables from the outputs of DQP reference code 1.6.5. `check_batch10_vs_batch9.py`: checks them against Batch 9, written apart from the builder. `write_acceptance_table.py`, `write_specification.py`: write the figures of the specification from the acceptance files.

On the twelve editions of Batch 9, the expected tables equal those of Batch 9 on every column of Batch 9, except WPS 2025, KPI 1580 (section 5) and GII 2026, Cambodia, KPI 1245 (section 6). The new column is `source_carried_since` (section 7).

As in every batch, please send with your outputs your critical review (section 8) and the date by which you expect to have the batch in place.

*Dated 14 December 2026.*
