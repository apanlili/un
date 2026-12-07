# Batch 7 — notes (v1.7)

Release: `DQP_Batch7_release1.0_2026-11-26` (email from Nathalie in `email.txt`). The package checks out:
`sha256sum -c SHA256SUMS.txt` OK for all 10 files. `acceptance/check_source_fields.py` and
`config/source_field_values.csv` are byte-identical to Batch 6.

## What Batch 7 is

Data only: no function, no change of code. Twelve manifest rows of role `source_metadata` in place of the five of
Batch 6:

- unchanged: EGDI_2024, WPS_2025, GHI_2025
- new file for the same index edition: BTI_2026, SDI_2026
- new: GCI_2024, GTMI_2022, HDI_2025, PHDI_2025, GDI_2025, WBL_2026, LNOB_2026

Expected: GTMI_2022 OUT_OF_SCOPE by its field (`scope_check` = `disagree`, it was REVIEW); `scope_in_force` 12 / 9 / 2;
486 of 487 indicators with a source type (`GTMI_I_31_3` not set); the same ten index editions run; in the profiles only
`source_type` moves (SDI_2026 1406 and 1436; filled for HDI_2025, PHDI_2025, GDI_2025).

## What was changed

- `metadata_v1.7.py`, `Metadata Automation v1.7.ipynb`: copies of v1.6 (decided 7 Dec: Batch 7 gets its own version).
  Only the header text, `VERSION = '1.7'` and the script names change. The code is `utils/batch6_functions.py`,
  unchanged. There is no `utils/batch7_functions.py`: the batch has no logic of its own.
- `README.md` → v1.7.
- v1.6 and older are not touched.

Config in `C:/Users/alfon/Desktop/UN/Data/Reference Data/DQP Manifest` (approved and done 7 Dec):
- `current23_manifest.csv`: the 5 `source_metadata` rows of Batch 6 replaced by the 12 of
  `config/manifest_rows_source_metadata.csv` (96 → 103 rows, CRLF like the file; the first 91 data rows are unchanged).
  It is byte-identical to the scratch copy the tests ran on. `source_field_values.csv` stays (same file as Batch 6).
- Check: `--list` exits 0 for v1.3 to v1.7. v1.7: 78 of 79 manifest files readable on G:, the 12 source metadata files
  included (missing: WBL2 source questions, as before).
- Not done: the shared Drive copy (`ISPAR Team Shared/.../DQP Manifest`).

## Access to the 12 files

- 4 Dec: the 12 files were shared with our account one by one. Folder 05 (`1WNq95hoepESKhdqq4UBp1mSzgbfFXO85`) is
  still not shared.
- A file that is only in "Shared with me" is not on G:. 7 Dec: a shortcut to each of the 12 files was added to
  My Drive. The locator finds them at `G:/.shortcut-targets-by-id/<file id>/<title>` (file shortcuts work, not only
  folder shortcuts). If Nathalie replaces a file again, the new file needs its own shortcut.
- The shared manifest `shared_manifest_2026-11-26c.csv` is readable (SHA-256 as in the release note). Against
  `2026-11-25a` it differs by the twelve rows and the two SDG Index historical rows (2024 replaced, 2025 added), as
  the release note says. Newer manifests are in the same folder (`26d`, `28a`–`28c`): not used, Batch 7 names `26c`.

## Tests (scratchpad, 5 and 7 Dec)

The 12 files were downloaded with the Drive connector: SHA-256 and size as in `acceptance/expected_inputs.csv`,
12 of 12. The runs use a scratch copy of the config (manifest 96 → 103 rows) and a wrapper that reads these 12 Drive
IDs from the local copies; every other file is read on G: as usual.

- `metadata_v1.7.py --gate-only` → `check_source_fields.py`:
  **`23 index editions compared, 7 columns each; 487 indicators compared, 1 column each: no difference`**
  (the same with v1.6 on 5 Dec).
- Source types: 331 `assessed_by_publisher`, 123 `hard_data`, 20 `research_model`, 9 `survey_national_respondents`,
  3 `published_score_only`, 1 not set (`GTMI_I_31_3`). PHDI_2025: "only in the source metadata file: 1361 1363".
- Scope check: 11 agree, 11 not_tagged, 1 disagree (GTMI_2022). Batch summary: 10 run, 9 OUT OF SCOPE, 3 BLOCKED,
  1 NOT FOUND (IIAG_2024, historical file not on G:, as before).
- Reference check vs `current23_gate_status_batch5.csv`: 21 of 23. GTMI_2022 (REVIEW → OUT_OF_SCOPE) is expected with
  this batch; IIAG_2024 as before.

- 7 Dec, files read on G: (no wrapper): `metadata_v1.7.py --gate-only` → the same acceptance sentence. IIAG_2024's
  historical file is now readable: gate REVIEW, reference check 22 of 23 (only GTMI_2022, expected).
- Profiles: `--all-outputs` with the Batch 7 config (v1.6 code, the same as v1.7) against v1.5 on the same inputs,
  `Changes/Batch_6/compare_outputs.py`: **30 of 30 workbooks (10 index editions) identical apart from
  `source_type`, Run Info and Gate Provenance.** SDI_2026: 1406 and 1436 are `research_model`. HDI_2025, PHDI_2025,
  GDI_2025: filled (`hard_data`). EPI, FII, ODPI, IDI: empty (not tagged).
- Not done: the notebook v1.7 executed end to end (its code cells parse; it is the v1.6 notebook with the version changed).

## Still to do

- [x] The 12 files on G: (file shortcuts in My Drive, 7 Dec).
- [x] Real `current23_manifest.csv`: the 5 rows replaced by the 12 (7 Dec).
- [x] Real run of v1.7 (7 Dec, `--all-outputs`, real folders): 10 ok, 9 OUT OF SCOPE, 4 BLOCKED. `check_source_fields.py` on the real
      `Gate_Summary_20261207.xlsx` and `Source_Types_20261207.xlsx`: the acceptance sentence, no difference.
- [ ] Commit; reply to Nathalie with the date; code on Drive; shared `DQP Manifest` copy.
