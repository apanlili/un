# Changelog — Batch 9

## Release 1.1 — 8 December 2026
- Manifest 2026-12-08b: historical files rewritten with the exact numbers of their source (new Drive ids in acceptance/expected_inputs.csv).
- Section 5: carried_since compares figures at 15 significant digits (WPS 2025: 431 carried instead of 430; edge case carried_15_digits).
- Announced for Batch 10: source_carried_since on C rows (section 9).
- Expected tables built by DQP reference code 1.6.4; value columns change in the last digit only.

## Release 1.0 — 6 December 2026
- Manifest 28c; source metadata of ODPI 2022 (score_only yes): ODPI 2022 out of scope.
- Countries that the index does not cover get no row (PHDI 2024: 38 countries).
- Score-stage publisher imputation on an empty raw cell = declared estimate (EPI 2026: 2 cells, G → D).
- New columns: carried_forward, carried_since (rule of 17 Nov 2026); first_year_at_source, latest_value_at_source, closest_value_at_source, closest_year_at_source, later_at_source (read by the page).
- Six more editions: HDI 2024, PHDI 2024, SDG Index 2023, 2024, 2025, EPI 2026.
- Expected tables built by DQP reference code 1.6.2; on the six editions of Batch 8 they equal the Batch 8 tables on every Batch 8 column.
