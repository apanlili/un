# Data Quality Profile — Batch 5 (release 1.0, 24 November 2026)

Release in force for Batch 5: this one, 1.0. A release is never changed after it is sent; a correction comes in a later batch.

```mermaid
flowchart LR
    M[Manifest row, role metadata] --> F[Metadata workbook, sheet indicators]
    F --> T{Scores taken as they are >= min_share x indicators?}
    T -- yes --> O[Gate status OUT_OF_SCOPE: no profile]
    T -- no --> G[Gate as today: PASS, PASS_APPROVED_RULE, REVIEW, HOLD]
    X[No metadata row] --> N[Scope NOT_ESTABLISHED] --> G
```

| File | What it is |
|---|---|
| `RELEASE_NOTE.md` | What is asked, the effect, how acceptance is decided. Start here. |
| `SPECIFICATION.md` | The rule, worked examples, tolerances, what to change in the code, what does not change. |
| `code/dqp_scope.py` | The test, ready to import: `read_indicators(path)` and `index_scope(indicators, min_share)`. |
| `code/test_dqp_scope.py` | Tests of the function on the edge cases and on the real metadata files. |
| `code/requirements.txt` | Versions the code and the scripts were run with. |
| `config/scope_parameters.csv` | The threshold `min_share` (0.90). To place in `Reference Data/DQP Manifest`. |
| `config/manifest_rows_metadata.csv` | The 21 rows of role `metadata` of the shared manifest in force for your index editions, in the manifest's own columns. To append to `current23_manifest.csv`. |
| `config/current23_gate_status_batch5.csv` | Your reference gate file (`current23_gate_status_v1.5.csv`, from the Batch 3 package of 16 November) with the 8 out-of-scope rows changed and three columns added to all rows. Replaces it as the reference of the check your code prints. |
| `acceptance/expected_scope.csv` | One row per index edition (23): the result your gate summary must reproduce. |
| `acceptance/expected_inputs.csv` | The 21 metadata files read: Drive id, SHA-256, size, number of rows with a KPI_ID, number of indicators. |
| `acceptance/edge_cases.csv` | 16 cases to look at first: 5 real (BTI_2026, PHDI_2025, WPS_2025, EGDI_2024, WJP_2025) and 11 constructed, each with its reason. For a constructed case the columns `n_...` give the rows of the sheet to build; `code/test_dqp_scope.py` builds them. |
| `acceptance/check_scope.py` | Compares five columns of your gate summary workbook with `expected_scope.csv`, index edition by index edition. |
| `CHANGELOG.md` | What this release changes, with counts. |
| `SHA256SUMS.txt` | SHA-256 of every file of this release. Check with `sha256sum -c SHA256SUMS.txt`. |

Columns of `expected_scope.csv`: `vintage_code`, `index_id`, `edition`; `metadata_title`, `metadata_drive_id` (empty when the index edition has no metadata file); `indicators` (distinct KPI_ID of the sheet), `without_normalization_and_goalposts` (scores taken as they are), `share` (written with four decimals, for reading only: the test uses the two counts; empty when not established); `scope` (IN_SCOPE, OUT_OF_SCOPE, NOT_ESTABLISHED); `gate_before`, `dqp_runs_before` (columns `gate_v1_5` and `dqp_runs` of your reference file `current23_gate_status_v1.5.csv`); `gate_expected`, `dqp_runs_expected`; `changed` (yes for the 8 out-of-scope index editions).

Index editions are identified by `index_id` and `edition`, indicators by `KPI_ID`. No name is used by the test.
