# Data Quality Profile — Batch 4 — Specification

Release 1.2 of Batch 4 — 19 November 2026. Applies to the Metadata Automation code, version 1.2. In this document "v1.2" always means your code; the successive issues of this package are called releases 1.0, 1.1 and 1.2 of Batch 4.

Release 1.2 changes one point of the rule: the way the number of decimals is read (section 3). The rules of sections 2 and 4 are unchanged; the percentages in the examples of section 4 and the counts of section 5 follow the new tables. In the expected tables the two decimals columns change everywhere; buckets, matches and years change only in GHI 2025 and EGDI 2024. `CHANGELOG.md` gives the detail.

## 1. What this batch asks

Three changes and one new output column. The rule below and the outputs to reproduce are fixed; how to write the code is yours to decide. If a point of the rule seems wrong or unclear on a real case, say so before coding it: the acceptance files show how we read the rule, and they can be wrong too.

| # | Change | In v1.2 today |
|---|---|---|
| 1 | The input files are the files named in the manifest. | Files named in `utils/index_files.py`, read from "Metadata Automation/Data". |
| 2 | An "exact" match becomes "identical after rounding". | `data_report == historical value`. |
| 3 | A or B depends on the year most countries are on for the KPI. | A or B depends on the country's own last year with a value. |
| 4 | New column `later_value_in_source`. | This information was the B bucket. |

Not changed by this batch: the 1 % tolerance; the search over all the years of the country's series; A1 (cap); C; D and its definition; E, F and G; the layout of the workbooks.

## 2. Change 1 — input files from the manifest

For each index and edition, read the two files that the manifest in force names for it: role `raw_input` (the index values) and role `historical_data` (the series), each by its Drive id.

- Manifest in force: `shared_manifest_2026-11-17a.csv`, https://drive.google.com/file/d/1SaKveuP_zerYRFEaOyde1ZFIbTkPEy1s/view (folder "0000 Cross-index"). A new manifest replaces it when a file changes; the code should take the manifest as a parameter, not a file list written in the code.
- If Batch 3 is integrated, `prepare_checked` already does this. If it is not, reading the two files by their Drive id is enough for this batch.
- Layout of every historical file: row 1 ISO3 codes, row 2 country names; columns KeyID, series name, year; an empty cell for a missing value. The raw files carry identifier columns next to the KPI columns (Country, ISO, ISO_num, Region, Sub-region, Income Type, Group).
- The Run Info sheet gives, for each input file, its Drive id and its SHA-256. A name and a modification date do not tell two versions of a file apart.

Why: the run of 16 November read `index_9 EGDI.xlsx` modified on 3 August 2026. In that copy the values of Côte d'Ivoire, Croatia, Cuba, Cyprus and Czechia are shifted by one column on six rows (KeyIDs 1237, 1238, 1240, 1241, 1940 and 282), and 25 of their 30 country-KPI records on these KeyIDs fall in C. The file of the manifest does not have this error.

## 3. Change 2 — identical after rounding

A publisher and a data source do not always keep the same number of decimals. Strict equality then misses values that are the same figure.

**Number of decimals.** The decimals are read number by number: each value has its own number of decimals, counted after rounding the value to 8 places, and at most 6. They are read on the stored number, not on the cell format: 4.0 is a whole number. Nothing is read over a row, a year or a series.

**Identical.** Take the index value and one historical value. With d the smaller of their two numbers of decimals:
- d is 0 (one of the two is a whole number, zero included): they are identical only when they are equal. No rounding to a whole number: 1 and 0.5 are not the same figure, nor are 0 and 0.3.
- d is 1 or more: they are identical when their absolute difference is at most half a unit of the d-th decimal: `|index − historical| ≤ 0.5 × 10^(−d)`. A difference of exactly half a unit is identical (5.6 and 5.55; 12.55 and 12.6; 1.8 and 1.75). In floating point such a difference can come out slightly above half a unit: compare with a relative tolerance of 1e-9, `|index − historical| ≤ 0.5 × 10^(−d) × (1 + 1e-9)`. Do not use `round()` to compare: it does not treat these cases the same way.

**Close.** Not identical, the index value is not 0, and `|index − historical| ≤ 0.01 × |index|` (the tolerance of v1.2). A difference of exactly 1 % is close: use the same tolerance, `|index − historical| ≤ 0.01 × |index| × (1 + 1e-9)` (4.0 against 3.96).

**Year used.** The most recent year at which the country's series holds an identical value. If there is none, the most recent year at which it holds a close value. If there is none, the record has no match. This replaces the order of v1.2 (exact at the last year, approximate at the last year, exact earlier, approximate earlier), since the country's last year no longer decides the bucket.

The columns `A_exact`, `B_exact` now mean identical; `A_approx`, `B_approx` mean close.

Examples from the acceptance files:

| Index, KPI, country | Index value | Historical value (year) | Result |
|---|---|---|---|
| EGDI 2024, 272, Angola | 39.29 | 39.3 (2022) | identical: the historical value has one decimal |
| EGDI 2024, 1941, Benin | 12.55 | 12.6 (2022) | identical: the historical value has one decimal |
| GHI 2025, 3234, Afghanistan | 5.6 | 5.55 (2023) | identical: the index value has one decimal |
| EGDI 2024, 1941, Bolivia | 7.36 | 7.359999999999999 (2022) | identical: floating-point representation |
| EGDI 2024, 1942, Afghanistan | 14.96 | 15 (2022) | close: 15 is a whole number, so no rounding; the difference is 0.3 % |
| EGDI 2024, 272, Armenia | 77.03 | 77 (2022) | close, for the same reason |
| EGDI 2024, 1941, Denmark | 1 | 0.5 (2020) | no match: 1 is a whole number and the difference is 50 % |

On the 21 index-editions we tested (110,781 country-KPI records), this rule finds about 2,200 records that strict equality misses.

## 4. Change 3 — A or B

The question B answers is: is the figure used for this country older than the figures used for the other countries? It is no longer: does the source hold a later figure for this country?

For each KPI:
1. Take the year used of every country that has a match (identical or close) and count the countries per year.
2. y1 is the year with the most countries; y2 the year with the next most. In a tie, the more recent year comes first.
3. The A-years start at `min(y1, y2)` when y1 and y2 are consecutive years, and at y1 otherwise.
4. A country is in A when its year used is the start of the A-years or any later year. It is in B when its year used is earlier.

The sub-columns stay: `A_exact`, `A_approx`, `B_exact`, `B_approx`.

**A1 comes first.** A1 is evaluated as in v1.2 (index value on the UCE cap or floor, the country's most recent value beyond it, KPIs of the reviewed list) and keeps its precedence. An A1 record is not matched, has no year used and is not counted in step 1. Without this, a capped value such as 120 would be matched to an old year at which the country stood at exactly 120, or fall in C. Example: EGDI 2024, KeyID 271, United Arab Emirates: index value 120, most recent value in the series 199.424: A1.

Examples (EGDI 2024):

| KPI | Years most countries are on | A-years start | Country | Year used | Bucket |
|---|---|---|---|---|---|
| 1941 | 2022 (90.6 %), then 2020 (3.1 %) | 2022 | Angola | 2022 (series goes to 2024) | A (B in v1.2) |
| 1941 | same | 2022 | Nauru | 2021 | B |
| 1942 | 2022 (87.6 %), then 2021 (3.6 %) | 2021 | Botswana | 2021 | A |
| 272 | 2022 (85.6 %), then 2023 (8.0 %) | 2022 | Afghanistan | 2019, its last year | B (A in v1.2) |

**New column `later_value_in_source`.** True when the country's series holds a value for a year later than the year used; false otherwise; empty when there is no match. It keeps what B said in v1.2, as a note beside the bucket.

The percentages are shares of the countries that have a match for the KPI; A1 records and records without a match are not counted. When all matched countries are on one year, there is no second year and the A-years start at that year.

**Year statistics.** Keep the columns you already compute per KPI (`most_common_year`, `most_common_year_pct`, `year_distribution`, `year_max`) and add `second_year`, `second_year_pct` and `a_years_from`. The whole distribution of years will be shown on the page.

**Conclusion text.** The sentence written today for B rows ("The source has no figure for {country} after {year}…") is true only when `later_value_in_source` is false. Please write it only in that case for now; the texts for each bucket come in a later batch.

## 5. Acceptance

Folder `acceptance/`. The expected tables were computed with our own code from the files of the manifest; they do not come from your code.

| Test | File | What must hold |
|---|---|---|
| 0. Inputs | `expected_inputs.csv` | For each of the four index-editions: the Drive id and SHA-256 of the two files read, and the counts of countries, KPIs and values. |
| 1. HDI 2025 | `expected_HDI_2025.csv` | 772 records, all identical, all A. The simplest case. |
| 2. GHI 2025 | `expected_GHI_2025.csv` | 492 records: A 381, B 35, C 34, D 29, E 13. Rounding in both directions; whole numbers; short series. |
| 3. SDI 2026 | `expected_SDI_2026.csv` | 15,154 records: A 13,708, B 1,434, C 12. The A / B rule on 101 KPIs. |
| 4. EGDI 2024 | `expected_EGDI_2024.csv` | 2,895 records: A 2,461 (of which A1 106), B 137, C 211, D 32, E 54. The five countries of section 2; close matches; A1; all the cases of section 4. |
| 5. Edge cases | `edge_cases.csv` | 44 rows (42 records, two of them under two cases), each with the reason it is there. They are rows of tests 2 and 4, set apart because each one is a case that went wrong at some point. |

In the expected tables, bucket A counts A and A1 together (A1 records: column `a1_cap_adjusted` true, `match` = cap), and the records for which the index has no value (F, G) are absent.

`check_outputs.py` compares a `Metadata_Automation_index_<n>_<date>.xlsx` (sheet `Metadata_automated`) with an expected table, on the bucket (A and A1 together) and on the year used. It lists the first 25 differences of bucket and counts the differences of year. It does not check identical against close, `later_value_in_source`, the year statistics or the Run Info sheet: please check these against the columns `match`, `later_value_in_source` and `a_years_from` of the expected tables and against `expected_inputs.csv`. Run it from the folder `acceptance/`, once per index (use `python3` if `python` is not Python 3):

```
python check_outputs.py Metadata_Automation_index_1027_<date>.xlsx expected_HDI_2025.csv
python check_outputs.py Metadata_Automation_index_1050_<date>.xlsx expected_GHI_2025.csv
python check_outputs.py Metadata_Automation_index_1032_<date>.xlsx expected_SDI_2026.csv
python check_outputs.py Metadata_Automation_index_9_<date>.xlsx expected_EGDI_2024.csv
```

On the run of 16 November it reports 2,419 of 2,895 buckets in agreement, as expected before the three changes. The batch is accepted when the four comparisons print `RESULT: PASS`, or when every remaining difference is explained and agreed.

Definitions the expected tables use for what this batch does not change, as we read them in v1.2 (tell me if your code differs):
- D: no match, the country has at most 5 years with a value, and these are fewer than 50 % of the KPI's years. Otherwise no match is C. `kpi_years` is the number of years at which the KPI has a value for at least one country.
- E: the index has a value and the country has no value in the series, or is absent from the historical file.
- A1 in EGDI 2024: KeyIDs 271 and 274, cap 120 (KeyID 280, cap 100, is on the reviewed list and has no A1 record). The index value equals the cap and the country's most recent value is strictly above it. The test data hold no floor case.

One reservation on EGDI 2024: for KeyIDs 280, 281 and 282 the row 2022 of the historical file holds the index's own values, not source values, and will be removed from the file. The expected table is right for the file of the manifest in force; it will be issued again with the next batch, when the manifest names the new file.

## 6. Not in this batch

Announced so that the design leaves room for them; no work is asked now.
- A scale factor between the historical file and the index (for example FII 2025, KeyID 1332: historical = index × 100), found by the code, not written in it.
- The cap sub-bucket under B as well as under A.
- A bucket for imputations declared by the publisher, read from a file of the manifest.
- One conclusion text per bucket and sub-bucket.
