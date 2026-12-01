# Specification — Batch 5: no profile for an index edition made of the publisher's scores

Release 1.0, 24 November 2026. Decisions of 20 and 22 November 2026.

## 1. Terms

Each term has one meaning in the three documents and in the code.

- **Index edition**: one index in one edition, identified by `index_id` and `edition` (for example 1053 / 2026). `vintage_code` (BTI_2026) is the label your reference file gives it.
- **Metadata file**: the calculation metadata workbook of an index edition in the Clean layer, manifest role `metadata`. The test reads its sheet `indicators`; the header is the first row; the four columns read are found by their exact names.
- **Empty cell**: a missing cell, or a cell that holds only spaces.
- **Indicator**: one distinct `KPI_ID` of that sheet. Rows with an empty `KPI_ID` are ignored. An indicator that enters two parents is written on two rows with the same `KPI_ID`; it is one indicator.
- **Score row**: a row whose `normalization` is `none` or empty and whose `goalpost_min` and `goalpost_max` are both empty.
- **Score taken as it is**: an indicator of which every row is a score row. The value in the file enters the index without any transformation. The test establishes this and nothing more: it does not establish who produced the value.
- **Share**: number of scores taken as they are, divided by the number of indicators.
- **min_share**: the threshold, 0.90, in `config/scope_parameters.csv`.
- **Gate status**: the column `gate` of your gate summary (`gate_v1_5` in your reference file). **Scope**: the new column `scope`.

## 2. The rule

The scope of an index edition takes one of three values.

| Scope | When | Gate status | Runs? |
|---|---|---|---|
| `OUT_OF_SCOPE` | It has at least one indicator and the number of scores taken as they are is greater than or equal to `min_share` × the number of indicators | `OUT_OF_SCOPE` | no |
| `IN_SCOPE` | It has a metadata file and is not out of scope | as today | as today |
| `NOT_ESTABLISHED` | The manifest has no usable metadata row for it (section 3, point 2) | as today | as today |

The threshold is 90 %, not 100 %: an index edition with one normalised indicator among 53 (BTI_2026) is out of scope.

Order of the steps for one index edition:

1. Find the metadata row. None: scope `NOT_ESTABLISHED`, go to step 4.
2. Read the sheet and count. No indicator: scope `IN_SCOPE`, go to step 4. The comparison of step 3 is not made in that case.
3. Compare the two counts. Out of scope: gate status `OUT_OF_SCOPE`; the raw and historical files are not read, `prepare_checked` is not called, no profile, metadata or ISPAR workbook is written; stop.
4. The gate runs as today.

The column `scope` is filled for all index editions, including those the gate stops.

### Worked examples (real files)

| Index edition | Indicators | Scores taken as they are | Share | Scope | Why |
|---|---|---|---|---|---|
| BTI_2026 (1053 / 2026) | 53 | 52 | 52 / 53 = 0.9811 | OUT_OF_SCOPE | 52 indicators have `none` and no goalposts; one is normalised (`minmax`) |
| PHDI_2025 (1031 / 2025) | 3 | 1 | 1 / 3 = 0.3333 | IN_SCOPE | two indicators are normalised by `minmax` |
| EGDI_2024 (9 / 2024) | 15 | 0 | 0 / 15 = 0.0000 | IN_SCOPE | `zscore` is a normalization, with or without goalposts |
| WPS_2025 (1022 / 2025) | 13 | 0 | 0 / 13 = 0.0000 | IN_SCOPE | 12 `minmax`, 1 `distance_to_target` |
| GCI_2024 (3 / 2024) | 20 | 20 | 20 / 20 = 1.0000 | OUT_OF_SCOPE | every indicator has `none` and no goalposts |
| WJP_2025 (1052 / 2025) | 42 | 42 | 42 / 42 = 1.0000 | OUT_OF_SCOPE | the sheet has 44 rows: KPI_ID 3639 and 3640 are each on two rows |

The first four and WJP_2025 are the five real rows of `acceptance/edge_cases.csv`.

In the 21 metadata files of this batch, `normalization` takes the values `minmax`, `minmax_observed`, `zscore`, `distance_to_target` and `none`, and no cell is empty. Any value other than `none` (or an empty cell) is a normalization for this test, including a value the test does not know.

## 3. What to change in the code

Suggested places are those of `batch3_functions.py` of 22 November 2026 (Metadata Automation version 1.3); the result matters, not the place. The reference for "before" is everywhere the same: the configuration of the Batch 3 package of 16 November 2026 that version 1.3 reads (`current23_manifest.csv`, `current23_gate_status_v1.5.csv`).

1. **Manifest.** Append the 21 rows of `config/manifest_rows_metadata.csv` to `current23_manifest.csv`. They are rows of the shared manifest in force (`shared_manifest_2026-11-22b.csv`, Drive id `1ttR7yh7zyX2BQzm44HtEf0r_rNMnlFLQ`, SHA-256 `4ef0cb56020b97a2525ce079cf7b38761eac21ee0a029f0dd9f4e5ae55de2258`), unchanged. Add `metadata` to the roles your code locates on Drive (`FILE_ROLES`).
2. **Metadata row of an index edition.** Take the rows of role `metadata` whose `authority_status` is in your set `AUTHORITATIVE` (it includes `CHECKED_WITH_OPEN_QUESTIONS`: three of the 21 rows have it). Do not use `manifest.authoritative()`, which refuses that status.
   - No such row (no row at all, or only rows with another status): scope `NOT_ESTABLISHED`.
   - Exactly one: use it.
   - More than one, or the file cannot be found or read on Drive, or the sheet or one of the four columns is missing: this is an error of the inputs, not a scope. Gate status `GATE_ERROR` as for any other reading failure today, `scope` empty, `dqp_runs` = `no`, the reason in the column `note`. None of the 23 index editions is in this case.
3. **Threshold.** Read `min_share` from `scope_parameters.csv`, placed in `Reference Data/DQP Manifest`. Do not write 0.90 in the code.
4. **Test.** In `run_gate`, before `prepare_checked`: `r = index_scope(read_indicators(path), min_share)`. `r` is a dict with four keys: `indicators`, `without_normalization_and_goalposts` (two counts), `share` (not rounded) and `scope` (`IN_SCOPE` or `OUT_OF_SCOPE`). When `r['scope']` is `OUT_OF_SCOPE`, return a `GateResult` with `status='OUT_OF_SCOPE'`. `OUT_OF_SCOPE` is not in `RUNNABLE`.
5. **Gate summary.** Three new columns in the sheet `Gate by index-edition`, filled for every index edition:
   - `scope`: `IN_SCOPE`, `OUT_OF_SCOPE` or `NOT_ESTABLISHED`;
   - `scope_indicators`: number of indicators (distinct KPI_ID); empty when not established;
   - `scope_without_normalization_and_goalposts`: number of scores taken as they are; empty when not established.

   `scope_indicators` is a count of the metadata file. It need not equal `kpis_in_engine`, which is a count of the raw file. For an out-of-scope index edition: `gate` = `OUT_OF_SCOPE`, `dqp_runs` = `no`, `kpis_in_engine` = 0.
6. **Batch summary.** Label `OUT OF SCOPE`, with the two counts in the detail, for example `52 of 53 indicators are scores taken as they are`.
7. **Reference check.** Use `config/current23_gate_status_batch5.csv` in place of `current23_gate_status_v1.5.csv`. It has the same 15 columns in the same order, then the three new columns, filled for the 23 rows. In the 15 existing columns only the 8 out-of-scope rows differ: `gate_v1_5` = `OUT_OF_SCOPE`, `dqp_runs` = `no`, `kpis_in_engine` = 0, and seven columns emptied: `open_findings`, `inputs_with_open_questions`, `open_questions`, `kpis_missing_from_historical_file`, `comparison_through_source_questions`, `raw_input_id`, `historical_id`.

## 4. Tolerances and boundaries

- **Exact boundary.** A share equal to `min_share` is out of scope: 9 of 10 and 18 of 20 are out of scope.
- **No rounding.** The comparison is made on the two counts, never on a rounded share: 89 of 99 (0.8990) is in scope.
- **Floating point.** The function tests `scores >= min_share × indicators − 1e-12`. The 1e-12 is subtracted from the product, so that a product computed a hair above its true value cannot turn an exact boundary case into `IN_SCOPE`. With whole counts this gives the same result as exact arithmetic.
- **No indicator.** A sheet with no indicator is `IN_SCOPE`, by step 2 of section 2, before any comparison. (The comparison alone would say 0 ≥ 0 and give the opposite.) The gate then stops the index edition for its own reasons.
- **Empty cells.** A row with an empty `KPI_ID` is ignored. An empty `normalization` cell is treated as `none`. An empty goalpost is empty, not zero: a goalpost of 0 is a goalpost. A goalpost cell that holds text is not empty.
- **One goalpost is enough.** A row with `normalization` = `none` and one goalpost filled is not a score row.
- **Two rows, one indicator.** A `KPI_ID` on several rows counts once. It is a score taken as it is only when all its rows are score rows.
- **Text.** `KPI_ID` and `normalization` are compared after removing spaces at both ends; `normalization` also ignoring upper and lower case. `KPI_ID` is compared as text (3639 and "3639" are the same).
- **Columns not read.** `unit`, `indicator_label`, `transform`, `weight` and all other columns are not read.

The real files exercise the boundary, the two-rows case and the zero goalpost only partly; the constructed cases of `acceptance/edge_cases.csv` cover each line above.

## 5. What does not change

| Part | Index editions | How it is shown |
|---|---|---|
| Gate status and `dqp_runs` of the index editions in scope | 13 | `expected_scope.csv`: `gate_before` = `gate_expected`, `dqp_runs_before` = `dqp_runs_expected` |
| Gate status and `dqp_runs` of the index editions whose scope is not established | 2 | same |
| Matching, buckets, year statistics, every output workbook of an index edition that runs (9 in scope and IDI_2024, not established) | 10 | not touched by this batch: the workbooks must be the same as before it |
| Files read for raw and historical data | 23 | the rows of roles `raw_input` and `historical_data` of your manifest are not changed |

`gate_before` and `dqp_runs_before` are the columns `gate_v1_5` and `dqp_runs` of your `current23_gate_status_v1.5.csv` (SHA-256 `a287262dfcf2a7f6195a0d01897bbfffac51de2260fa170d7cbf111996c8086a`).

## 6. Inputs

The 21 metadata files are listed in `acceptance/expected_inputs.csv` with Drive id, SHA-256, size in bytes, number of rows with a KPI_ID (`indicator_rows`) and number of indicators (`indicators`; they differ for WJP_2025 only: 44 and 42). All are in the Clean layer (`02 Indices/<id> <INDEX>/1 Clean (source of truth)/<YEAR>/metadata`). Two index editions of your manifest have no metadata file there yet: IIAG_2024 (1049 / 2024) and IDI_2024 (5 / 2024).

Layout of the sheet `indicators` (columns read): `KPI_ID` (identifier; number or text), `normalization` (text), `goalpost_min`, `goalpost_max` (numbers or empty).

## 7. Acceptance

```
python code/test_dqp_scope.py <folder with the 21 metadata workbooks>     # the function: 11 constructed cases, 21 real files
python acceptance/check_scope.py Gate_Summary_<date>.xlsx                 # your gate summary against expected_scope.csv
```

The second command finds each index edition by its `vintage_code` (not by row order) and compares five columns of the sheet `Gate by index-edition` with `expected_scope.csv`: `scope`, `scope_indicators`, `scope_without_normalization_and_goalposts`, `gate`, `dqp_runs`.

Counts to find: 23 index editions; scope IN_SCOPE 13, OUT_OF_SCOPE 8, NOT_ESTABLISHED 2; `dqp_runs` = yes for 10 (18 before). Pass criterion: the second command prints `23 index editions compared, 5 columns each: no difference`.

## 8. Later

The other index editions of the shared manifest (it holds 76 metadata files) come with the batch that brings your manifest and reference files to the manifest in force. The function and the threshold do not change for them.
