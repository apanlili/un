# Data Quality Profile — Batch 7 (release 1.0, 26 November 2026)

Release in force for Batch 7: this one, 1.0. A release is never changed after it is sent; a correction comes in a later batch.

Start with `RELEASE_NOTE.md`. This batch has no code of its own: it uses the functions of Batch 6, unchanged.

| File | What it is |
|---|---|
| `RELEASE_NOTE.md` | What to do, what moves in the outputs, what you will see |
| `CHANGELOG.md` | The change from Batch 6, in one page |
| `config/manifest_rows_source_metadata.csv` | The twelve manifest rows of role `source_metadata` in force (they replace the five of Batch 6) |
| `config/source_field_values.csv` | The allowed values. Identical to the file of Batch 6 (same SHA-256) |
| `acceptance/expected_inputs.csv` | The twelve files: Drive id, SHA-256, size, rows with an identifier, and whether each is unchanged, replaced or new |
| `acceptance/expected_index_fields.csv` | The fields of the gate summary for the 23 index editions |
| `acceptance/expected_indicator_fields.csv` | The source type of the 487 indicators of the twelve index editions |
| `acceptance/edge_cases.csv` | Nine real cases to look at first |
| `acceptance/check_source_fields.py` | The comparison script of Batch 6, byte for byte; here it reads the expected tables of this folder |
| `SHA256SUMS.txt` | Fingerprint of every file of the release. Check with `sha256sum -c SHA256SUMS.txt` |

Rules of the register behind this batch: `SOURCE-TYPE-2026-11-24`, `SCORE-ONLY-REASON-2026-11-24`, `COUNT-DISTINCT-KPI-ID-2026-11-24`, `SDI-1406-1436-RESEARCH-MODEL-2026-11-25` (SDI_2026, indicators 1406 and 1436), `WHO-SDG391-HARD-DATA-2026-11-25` (LNOB_2026, indicator 3269 is `hard_data`), `PROVISIONAL-ID-NEVER-BLOCKS-2026-11-25` (BTI_2026, identifier `BTI_Q13F`).

GTMI_2022: rule `GTMI-PROFILE-TRIAL-2026-11-24`. A trial profile of this index edition is run in our unit, beside the gate. It is not an output of the gate and not part of this batch: for your code GTMI_2022 is OUT_OF_SCOPE and has no profile.
