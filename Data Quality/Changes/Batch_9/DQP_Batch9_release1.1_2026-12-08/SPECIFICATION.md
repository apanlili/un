# Data Quality Profile — Batch 9 — Specification

Release 1.1, 8 December 2026 (release 1.0: 6 December 2026; what changed: section 9). Applies to the Metadata Automation code after Batches 4 to 8 (release 1.1 of Batch 8). The rules and outputs to reproduce are fixed; how to write the code is yours to decide. If a point seems wrong or unclear on a real case, say so before coding it (section 7).

## 1. What this batch asks

| # | Item | Change existing code or add | In Batch 8 today |
|---|---|---|---|
| 1 | Manifest `shared_manifest_2026-12-08b.csv` (28c in release 1.0) and the new source metadata file of ODPI 2022 (section 2). | change (configuration) | manifest 28b |
| 2 | A country that the index does not cover gets no row (section 3). | change | every country of the raw file gets rows |
| 3 | A publisher imputation at the score stage is a declared estimate (section 4). | change (one condition) | only `group_mean` at the score stage |
| 4 | Carried-forward values: `carried_forward`, `carried_since` (section 5). | add | — |
| 5 | Five columns on the country's series, read by the page (section 6). | add | not in the output |
| 6 | Six more index editions to run: HDI 2024, PHDI 2024, SDG Index 2023, 2024, 2025, EPI 2026; ODPI 2022 out of scope (sections 2, 8). | add (editions) | — |

Nothing else changes: the rules of Batch 8 (matching, recent years, categories, notes, declarations, review report) stay as they are. On the six editions of Batch 8 the expected tables of this batch are equal to those of Batch 8 on every column of Batch 8; only the columns of items 4 and 5 are new.

## 2. Inputs

- **Manifest** `shared_manifest_2026-12-08b.csv` (release 1.1), Drive `1HREf-aEtxMR4EIlOdiUQzETnhzoeHvJ6`, SHA-256 ce4cd1edc112a7af53ce96b166ba6f892dc49c4db8c2b4aa2d3f1bfaeece1697. Against 28c, the editions of this batch use the same raw, metadata and provenance files; the historical files of EGDI 2024, WPS 2025, GII 2026, HDI 2024, HDI 2025, PHDI 2024, SDG Index 2023 and EPI 2026 were rewritten on 8 December 2026 with the exact numbers of their source (section 9). The raw, historical, metadata and provenance files of the twelve editions are listed with Drive id and SHA-256 in `acceptance/expected_inputs.csv`. All are shared with your account.
- **New source metadata file**, ODPI 2022 (Open Data Policies Index): `metadata_KPIs_index_1026_Open Data Policies Index_2022_corrected_2026-12-06.xlsx`, Drive `1uNSgn_VSIbH0l1f25uiwxWi2XzTaJgPf`, SHA-256 376c1c4dad0af25b868dea8fe06cd97a8a7314941528a09cb2519397edaebb75, same format as the twelve files of Batch 7. The row to add to your manifest configuration is in `config/manifest_rows_Batch9.csv`. Its sheet Index says `score_only` = yes, `score_reason` = document_review: the ten indicators are scores given by Economist Impact to the country's policies (Inclusive Internet Index 2022). Its URL column is empty: no stable page of the 2022 edition was found. Your code of Batches 6 and 7 then puts ODPI 2022 OUT_OF_SCOPE (the field decides): no profile, the page shows the notice. Nothing to code.
- **Factors and indicators not reconciled**: as in Batch 8 (`config/` of Batch 8, unchanged).
- **Source types**: HDI 2024, PHDI 2024, SDG Index 2023, 2024 and 2025 and EPI 2026 have no source metadata file in manifest 28c, nor in 2026-12-08b. For an edition without that file, `source_type` stays empty on all rows and note SO1 is not given. For example, SDG KPI 1452 carries SO1 in SDG Index 2026 but not in 2023 to 2025. If source metadata files are added later for these editions, a later batch will update their expected tables.

## 3. Countries not covered by the index (change)

A country for which the publisher declares the index itself not applicable gets **no row**: the index does not cover it. Test, in the UCE provenance file of the edition: a row with `table` = structure, `id` = the index id of the edition (for PHDI 2024: 1031) and `provenance_code` = not_applicable, at any stage. Remove all rows of that country **before any computation** (most frequent year, recent years, KPI years, review report): they are in no output and no count. `not_applicable` rows of other structure nodes (for example PHDI node 184, SDG Index node 198) are ignored.
- PHDI 2024: 38 countries (list in `acceptance/expected_scope_and_coverage.csv`, among them the Syrian Arab Republic and the Comoros); 462 rows remain (154 countries × 3 KPIs). The raw file of PHDI 2025 already holds only the 156 countries covered.
- No other edition of this batch has such a row.
- These 38 countries have values for KPIs 1359 and 1362_PRE2025 in the raw file (for example the Syrian Arab Republic: 1.276 and 0.557) and series in the historical file, but the publisher computes no PHDI for them (decision of the head of unit, 6 Dec 2026).

## 4. Declared estimates at the score stage (change)

Batch 8, section 6: "`group_mean` at the score stage on an empty received value → declared estimate". Add `publisher_imputed`: **`group_mean` or `publisher_imputed` at the score stage on an empty received value (raw stage) → `declared` = estimate, `page_category` D.** Case: EPI 2026, Palau and Timor-Leste × KPI 3224 (raw cell missing; the publisher imputed the score, rule EPI_R01): D instead of G. No other cell of the twelve editions changes.

## 5. Carried-forward values (add)

Rule of the head of unit (17 Nov 2026): a matched figure that the source has repeated over the preceding years is flagged, with the year since which it is unchanged. No category changes.
- Concerned cells: category A or B with a year used (`year_inferred`), A1 records (`match` = cap) and the KPIs without a usable series (Batch 8, section 5) left out.
- `carried_since`: starting from the year used y, go back year by year while the country's series (after the factor of Batch 8, section 2) has a figure for the previous year **equal to the figure of year y once both are rounded to 15 significant digits** (release 1.1; in Python, `float('%.15G' % a) == float('%.15G' % b)`); `carried_since` = the earliest year reached, when it is earlier than y; empty otherwise. Spreadsheets show 15 digits; beyond, two stored numbers of the same figure can differ in their last binary digit (WPS 2025, KPI 1581: Belarus 56 and 56.00000000000001, Liberia 29 and 28.999999999999996; both carried since 2023, case carried_15_digits). A missing year stops the search (example: EGDI 2024, Albania, KPI 1237, 1.0 in 2022 and 2024 and no figure for 2023: not carried; `edge_cases_Batch9.csv`, case carried_gap).
- `carried_forward` = yes when `carried_since` is filled, empty otherwise.
- Counts: HDI 2024 350, HDI 2025 345, SDG Index 2026 2,113, EGDI 2024 159 (all editions in `acceptance/expected_counts.csv`). Example: HDI 2024, Afghanistan, KPI 1269 (`edge_cases_Batch9.csv`).
- The page note that will go with this flag is written by the page team; its ID comes in a later batch.

## 6. Five columns on the country's series (add)

Read by the Index Data Audit page. Definitions (the country's series of the KPI in the historical file, after the factor):
- `first_year_at_source`: the earliest year with a figure; empty when the series is empty.
- `latest_value_at_source`: the figure of the latest year (the year you already write as `latest_year_at_source`); empty when the series is empty.
- `closest_value_at_source`, `closest_year_at_source`: for a cell with an index value (the compared value of Batch 8, section 6) and a non-empty series, the figure of the series closest to it in absolute difference, and its year; on a tie, the more recent year. Compute the difference rounded to 10 decimal places, so that two equal differences tie exactly (in floating point, 2.9 − 2.89 and 2.91 − 2.9 differ in the 16th digit). Example: GHI 2025, Fiji, KPI 3234, index value 2.9: 2.89 (2022) and 2.91 (2023) tie; the answer is 2.91, 2023 (case closest_tie). Empty otherwise. Filled on every KPI that has a series, including the KPIs not reconciled.
- `later_at_source` = yes when the cell is matched (A or B, with a year used) and the latest year of the series is after the year used; empty otherwise.

## 7. Your critical review

As in every batch: please add to your delivery a short section "Critical review" — anything in this specification, the rules or the expected tables that you find wrong, unclear or questionable, with the case.

## 8. Acceptance

Run, from `acceptance/`, once per index edition:
```
python check_outputs.py Metadata_Automation_index_<n>_<date>.xlsx expected_<INDEX>_<YEAR>.csv
```
It compares, on every cell, the columns that `check_outputs.py` of Batch 8 compares and those of sections 5 and 6 (`carried_forward`, `later_at_source` as text; `carried_since`, `first_year_at_source`, `closest_year_at_source`, `latest_value_at_source`, `closest_value_at_source` as numbers, to 10^-9), and lists rows expected only or written only (a country not covered must have no row). The expected tables are written with every decimal of the input files, so the values can also be compared exactly.

| Test | File | Records | A | B (behind / common_old) | C | F | D | G | carried_forward | later_at_source |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 HDI 2025 | expected_HDI_2025.csv | 772 | 772 | 0 (0 / 0) | 0 | 0 | 0 | 0 | 345 | 0 |
| 2 GHI 2025 | expected_GHI_2025.csv | 492 | 381 | 35 (35 / 0) | 14 | 0 | 62 | 0 | 59 | 13 |
| 3 SDG Index 2026 | expected_SDI_2026.csv | 17,069 | 12,528 | 2,614 (1,434 / 1,180) | 7 | 0 | 719 | 1,201 | 2,113 | 0 |
| 4 EGDI 2024 | expected_EGDI_2024.csv | 2,895 | 2,012 | 365 (306 / 59) | 302 | 0 | 216 | 0 | 159 | 626 |
| 5 WPS 2025 | expected_WPS_2025.csv | 2,353 | 1,658 | 142 (44 / 98) | 252 | 0 | 301 | 0 | 431 | 33 |
| 6 GII 2026 | expected_GII_2026.csv | 10,981 | 8,914 | 629 (629 / 0) | 203 | 360 | 35 | 840 | 331 | 193 |
| 7 HDI 2024 | expected_HDI_2024.csv | 772 | 772 | 0 (0 / 0) | 0 | 0 | 0 | 0 | 350 | 0 |
| 8 PHDI 2024 | expected_PHDI_2024.csv | 462 | 462 | 0 (0 / 0) | 0 | 0 | 0 | 0 | 161 | 0 |
| 9 SDG Index 2023 | expected_SDI_2023.csv | 16,268 | 10,641 | 3,912 (1,394 / 2,518) | 0 | 0 | 476 | 1,239 | 1,646 | 0 |
| 10 SDG Index 2024 | expected_SDI_2024.csv | 16,533 | 11,645 | 3,143 (1,508 / 1,635) | 0 | 0 | 459 | 1,286 | 1,722 | 0 |
| 11 SDG Index 2025 | expected_SDI_2025.csv | 17,034 | 12,183 | 2,912 (1,198 / 1,714) | 6 | 0 | 707 | 1,226 | 1,784 | 0 |
| 12 EPI 2026 | expected_EPI_2026.csv | 8,319 | 6,851 | 846 (111 / 735) | 0 | 0 | 25 | 597 | 774 | 0 |
| 13 ODPI 2022 | expected_scope_and_coverage.csv | out of scope | | | | | | | | |

TEST 2026 (test 9 of Batch 8) is unchanged: its expected table of Batch 8 stays the reference for the rules of Batch 8. The script of this batch checks it on the columns of Batch 8 only, since that table has none of the new columns; its provenance has no row concerned by sections 3 and 4.

The batch is accepted when the twelve comparisons print `RESULT: PASS`, ODPI 2022 is OUT_OF_SCOPE, and PHDI 2024 has no row for the 38 countries, or when every remaining difference is explained and agreed. Please tell us by when you expect to have it in place.


## 9. What changed in release 1.1 (8 December 2026)

1. **Inputs.** The writer of the Clean historical files stored numbers with 16 significant digits; a number that needs 17 came back changed in its last binary digit. The files were rewritten with the exact numbers of their source (48,791 numbers in 15 files, each changed by less than 10^-15 in relative terms) and are named by manifest 2026-12-08b; their new Drive ids and SHA-256 are in `acceptance/expected_inputs.csv`. Please read the historical files by these ids. Effect on the expected tables: `latest_value_at_source` and `closest_value_at_source` change in their last digit on EGDI 2024, GII 2026, HDI 2025, SDG Index 2023 and WPS 2025 (well within the tolerance of 10^-9 of `check_outputs.py`). No category, match or year changes.
2. **Section 5.** The comparison of `carried_since` is made at 15 significant digits instead of exactly. Effect: one flag added, WPS 2025, Belarus, KPI 1581 (since 2023); WPS 2025 carried_forward 431 instead of 430. Liberia, KPI 1581, keeps its flag with the rewritten file.
3. **Announced for Batch 10** (decision of the head of unit, 8 Dec 2026): a column `source_carried_since`, on rows of category C only, with the same walk back from `latest_year_at_source`: the earliest year from which the source holds the same figure as its latest one, without a gap; empty when the figure of the year before the latest differs or is missing. It fills the note N1 of the page. On the 20 editions of reference code 1.6.4 it is filled on 423 of 2,183 C rows. It is not part of this release; Batch 10 will give its expected values.

The expected tables of release 1.1 are built by DQP reference code 1.6.4 with the same builder as release 1.0.
