# Data Quality Profile — Batch 4 (release 1.2, 19 November 2026)

For the Metadata Automation code, version 1.2. In these documents "v1.2" always means that code; the issues of this package are called releases.

| File | What it is |
|---|---|
| `SPECIFICATION.md` | The three changes and the new column, with the rule, examples and what does not change. Start here. |
| `acceptance/expected_inputs.csv` | The files to read for the four test index-editions (Drive id, SHA-256, counts). |
| `acceptance/expected_HDI_2025.csv`, `expected_GHI_2025.csv`, `expected_SDI_2026.csv`, `expected_EGDI_2024.csv` | One row per country and KPI: the result your output must reproduce. |
| `acceptance/edge_cases.csv` | 44 rows (42 records) to look at first, each with its reason in the column `case`; the other columns are those of the expected tables. |
| `acceptance/check_outputs.py` | Compares one of your output workbooks with an expected table. Needs Python 3 with pandas and openpyxl (tested with Python 3.13, pandas 3.0, openpyxl 3.1). The four commands are in section 5 of the specification. |
| `CHANGELOG.md` | What changed between versions of this batch. |

Columns of the expected tables: `index_id`, `edition`, `KPI`, `ISO`, `index_value`; `match` (identical, close, cap, none), `year_used`, `value_matched`; `decimals_index`, `decimals_historical` (the decimals of the index value and of the historical value matched); `most_frequent_year`, `share_most_frequent`, `second_year`, `share_second`, `a_years_from`; `country_last_year`, `later_value_in_source`; `years_with_value`, `kpi_years`, `share_years_filled` (the quantities of bucket D); `a1_cap_adjusted`, `most_recent_value` (A1 as in v1.2); `bucket` (A, B, C, D, E; A counts A and A1).

Notes on the expected tables. The two decimals columns, `year_used` and `value_matched` are empty when there is no match. `later_value_in_source` is written 1 (true), 0 (false) or empty; years are written as numbers (2022.0). The tables use our own column names for the year statistics: `most_frequent_year` is your `most_common_year`, `share_most_frequent` your `most_common_year_pct`, `share_second` the new `second_year_pct`.

Questions and disagreements with the rule are welcome before coding: write to Nathalie.
