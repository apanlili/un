# Data Quality Profile — Batch 6 (release 1.0, 25 November 2026)

Release in force for Batch 6: this one, 1.0. A release is never changed after it is sent; a correction comes in a later batch.

```mermaid
flowchart LR
    M[Manifest row, role source_metadata] --> W[Source metadata workbook]
    W --> S1[First sheet: source_type of each indicator]
    W --> S2[Sheet Index: score_only, score_reason, score_scale]
    C[Batch 5: indicators, scores taken as they are, test of scope] --> G
    S2 --> G[Gate summary: seven new columns; the field decides the scope in force]
    S1 --> P[Profile rows: new column source_type]
    X[No source_metadata row] --> N[Fields empty; the test of Batch 5 applies]
```

| File | What it is |
|---|---|
| `RELEASE_NOTE.md` | What is asked, the effect, how acceptance is decided. Start here. |
| `SPECIFICATION.md` | The rules, worked examples, the data contract, what to change in the code, what does not change. |
| `code/dqp_source_fields.py` | The functions, ready to import: `read_allowed_values`, `read_source_metadata`, `indicator_fields`, `index_fields`, `norm_id`. |
| `code/test_dqp_source_fields.py` | Tests of the functions on the constructed cases and on the five real files. |
| `code/requirements.txt` | Versions the code and the scripts were run with. |
| `config/source_field_values.csv` | The allowed values of `source_type` (5), `score_only` (2) and `score_reason` (6), each with its meaning. To place in `Reference Data/DQP Manifest`. A new value is added here, never in the code. |
| `config/manifest_rows_source_metadata.csv` | The five rows of role `source_metadata` of the shared manifest in force, in the manifest's own columns. To append to `current23_manifest.csv`. |
| `acceptance/expected_index_fields.csv` | One row per index edition (23): the seven new columns of the gate summary, the result of the test of Batch 5, and three counts for reading. |
| `acceptance/expected_indicator_fields.csv` | One row per indicator (distinct KPI_ID) of the five index editions that have a source metadata file (186): `source_type`, `source_type_evidence`. |
| `acceptance/expected_inputs.csv` | The five source metadata files read: Drive id, SHA-256, size, number of rows with an identifier. |
| `acceptance/edge_cases.csv` | 21 cases to look at first: 6 real and 15 constructed, each with its reason. `code/test_dqp_source_fields.py` builds the constructed ones. |
| `acceptance/check_source_fields.py` | Compares your gate summary and your indicator table with the two expected tables. |
| `CHANGELOG.md` | What this release changes, with counts. |
| `SHA256SUMS.txt` | SHA-256 of every file of this release. Check with `sha256sum -c SHA256SUMS.txt`. |

To run the tests, from the folder `code`: `python test_dqp_source_fields.py` runs the constructed cases; `python test_dqp_source_fields.py <folder> [<folder 2>]` also reads the real files, where `<folder>` holds the five source metadata workbooks named `<vintage_code>.xlsx` (for example `BTI_2026.xlsx`) and `<folder 2>`, when given, the calculation metadata workbooks named `metadata_<vintage_code>.xlsx`. The file is a script to run with `python`, not with pytest. To compare your results with the expected tables: `python acceptance/check_source_fields.py Gate_Summary_<date>.xlsx <indicator table>` (release note, section on acceptance).

Columns of `expected_index_fields.csv`: `vintage_code`, `index_id`, `edition`; `source_metadata_drive_id` (empty when the index edition has no source metadata file); the seven columns `score_only`, `score_reason`, `score_scale`, `n_score`, `n_indicators`, `scope_in_force`, `scope_check` (section 2.2 of the specification); `scope_batch5` (the result of the test of Batch 5, unchanged); then three counts for reading: `source_type_set`, `source_type_not_set` (indicators, distinct KPI_ID, of the calculation metadata with and without a source type; both 0 when the index edition has no calculation metadata), `only_in_source_metadata` (identifiers that only the source metadata file holds).

Index editions are identified by `index_id` and `edition`, indicators by `KPI_ID`. No name is used by the code.
