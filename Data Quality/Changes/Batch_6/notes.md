# Batch 6 — notes (v1.6)

Release: `DQP_Batch6_release1.0_2026-11-25` (email from Nathalie in `email.txt`). Implemented 3 Dec 2026, committed on branch `batch-5`. The package checks out: `sha256sum -c SHA256SUMS.txt` OK for all 14 files.

## What Batch 6 does

- The **source metadata file** of an index edition (new manifest role `source_metadata`, 5 rows: EGDI_2024, WPS_2025,
  GHI_2025, SDI_2026, BTI_2026) is read. First sheet: `source_type` per indicator. Sheet `Index`: `score_only`,
  `score_reason`, `score_scale`.
- **The field decides the scope**: `score_only` yes → OUT_OF_SCOPE; no → IN_SCOPE; not tagged → the test of Batch 5.
- Gate summary: 7 new columns after the 3 of Batch 5 (`score_only`, `score_reason`, `score_scale`, `n_score`,
  `n_indicators`, `scope_in_force`, `scope_check`). Disagreements are listed at the end of the run.
- `source_type` column in the profile rows. Empty when not set: never `hard_data`. No category or count changes.

## What was changed

Code (v1.5 and `batch3/4/5_functions.py` not touched):
- `utils/batch6_package/dqp_source_fields.py`: the package's functions, copied unchanged (same SHA-256 `bf3ba3ee…`).
- `utils/batch6_functions.py`: source metadata row lookup, locator incl. role `source_metadata`, `run_gate` (Batch 5
  test → source fields → `scope_in_force` → Batch 3 gate), gate summary columns, `Source_Types_<date>.xlsx`,
  disagreement list, `add_source_type`, Profile_ESCWA country sheets with `source_type`, Run Info rows, v1.6 batch loop.
- `metadata_v1.6.py`, `Metadata Automation v1.6.ipynb`: copies of v1.5 (VERSION 1.6). The notebook copy includes the
  ISPAR v2 cells (25–27) that were still uncommitted in v1.5.
- ISPAR v2 cell 26 (v1.6 only): the placeholders `source_types_SOM_course.csv` / `index_source_fields_SOM_course.csv`
  are gone. Source types and index fields come from the gate. The defaults `source_type = hard_data` and
  `score_only = no` are removed (spec 2.1: not set stays empty). `n_score` / `n_indicators` are now the Batch 5 counts.
- Counts (v2 cell 26 and `utils/ispar_page_texts._counted`): `published_score_only` indicators are no longer left out
  of the box counts. This follows rule BOX-COUNT-ALL-INDICATORS-2026-11-24 ("counted as today, no special treatment").
  `ispar_page_texts.py` is shared with v1.5, but there no indicator has that type, so v1.5 output doesn't change.
- `README.md` → v1.6. `Changes/Batch_6/compare_outputs.py`: v1.5 vs v1.6 workbooks, ignoring `source_type`.

Where the outputs carry `source_type` (after `KPI ID`): `Metadata_automated`, `Older data table` (ISPAR v1), the
`Country Level - <ISO>` tables of Profile_ESCWA (the General Overview is computed without it, as before), and
`Indicators` of ISPAR v2 (already had the column).

`Source_Types_<date>.xlsx` is written beside the gate summary, not as a sheet in it:
`acceptance/check_source_fields.py` reads the first sheet of the indicator table workbook.

Config in `C:/Users/alfon/Desktop/UN/Data/Reference Data/DQP Manifest` (approved and done 3 Dec, as spec 3.1 asks):
- `current23_manifest.csv`: the 5 rows of `config/manifest_rows_source_metadata.csv` appended (91 → 96 rows, CRLF
  like the file; the earlier bytes are unchanged).
- `source_field_values.csv` added (identical to the package's). v1.6 stops at startup without it.
- Check: `--list` exits 0 for v1.3, v1.4, v1.5 and v1.6. Only v1.6 lists the 5 `source_metadata` files: 65 of 72
  manifest files readable (the 5 + IIAG historical + WBL2 source questions missing).
- Spec 7: Nathalie's manifest in force (`shared_manifest_2026-11-25a.csv`) also has a note on three
  `historical_data` rows (1027/2025, 1051/2025, 1051/2026). Their text is not in the package, so our copy differs
  there. The code doesn't read `notes`.
- Not done: the shared Drive copy (`ISPAR Team Shared/.../DQP Manifest`), still pre-Batch 5 (see Batch 5 notes).

## Blocker: the 5 source metadata files are not shared with us

None of the five Drive IDs is known to Drive for Desktop ("not shared with this Google account"). The Drive
connector can't see them either, nor the folder "05 Our corrected versions" (`1WNq95hoepESKhdqq4UBp1mSzgbfFXO85`).
Until access is given, v1.6 gives those 5 editions `GATE_ERROR` (spec: an input failure stops the index edition).
**EGDI_2024, GHI_2025 and SDI_2026 would not run in v1.6**, and they do run in v1.5. → Ask Nathalie for access to the folder.

## Tests (scratchpad, 3 Dec)

- Package tests: constructed cases pass (`python test_dqp_source_fields.py`). Real-file tests not run (no access).
- `metadata_v1.6.py --gate-only` with a scratch copy of the config: `check_source_fields.py` gives **18 of 23 index
  editions the same on all 7 columns** (IIAG_2024, IDI_2024 included). The rest are the 5 unreadable files.
  Reference check vs `current23_gate_status_batch5.csv`: 17 of 23, i.e. those 5 plus IIAG_2024 (historical file
  not shared, as in Batch 5).
- The integration was tested with constructed source metadata files (scratchpad, made from the real calculation
  metadata IDs) on GHI, EGDI, BTI, WPS, SDI and HDI:
  - agree (GHI no / IN_SCOPE; BTI yes / OUT_OF_SCOPE)
  - disagree (EGDI yes + `government_questionnaire` while the test says IN_SCOPE → OUT_OF_SCOPE, listed at the end)
  - value not allowed (`Hard_Data` → GATE_ERROR naming KPI 1114)
  - not tagged (SDI with no row in `Index`)
  - no row (HDI)
  - `unverified` and empty → not set
- v1.5 vs v1.6 workbooks (GHI, SDI, HDI; metadata, ISPAR, ESCWA profile): `compare_outputs.py` → 9 of 9 identical
  apart from `source_type`, Run Info and Gate Provenance.
- Notebook v1.6 executed end to end on SDI_2026 (scratch copy: data and outputs in the scratchpad). ISPAR v2 Index
  sheet: fields empty when not tagged, `n_score` 0 / `n_indicators` 101. The counts include `published_score_only` rows.

## Points to raise with Nathalie

1. Access to the five source metadata files (folder 05). Without it, three editions that run today stop.
2. Delivery date of the Batch 6 code on Drive.
3. ISPAR v2 / page texts: the provisional line SO1 (`score_only_line`, "the index publishes only a score … this audit
   cannot check them") and `n_score_only` are still written next to counts that now include those indicators. The
   release note says the note "comes with the batch of the page texts". Should SO1 be kept or dropped until then?
4. `n_score` in the v2 Index sheet is now the Batch 5 count (scores taken as they are), as the spec defines it. Before,
   it was the number of `published_score_only` indicators.

## Still to do

- [x] Add the 5 manifest rows + `source_field_values.csv` to the real `DQP Manifest` folder (3 Dec).
- [ ] Access to the 5 source metadata files; then `--gate-only` + `check_source_fields.py` (expect "no difference",
      apart from IIAG_2024's gate if its file is still not shared) and the package's real-file tests.
- [ ] Real run of v1.6, when approved; `compare_outputs.py` v1.5 vs v1.6 on the editions that run.
- [x] Commit (3 Dec, `batch-5`).
- [ ] Reply to Nathalie with the date; code on Drive (v1.6 script and notebook, batch6_functions, batch6_package,
      ispar_page_texts); update the shared `DQP Manifest` copy.
