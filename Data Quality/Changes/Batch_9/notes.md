# Batch 9 — notes (v1.9)

Release: `DQP_Batch9_release1.1_2026-12-08` (it replaces release 1.0 of 6 Dec, whose files are loose in this folder;
emails in `email.txt`). The 25 files of release 1.1 and the 23 of release 1.0 agree with their `SHA256SUMS.txt`. The
48 input files of `acceptance/expected_inputs.csv` (1.1), the shared manifest 2026-12-08b and the ODPI 2022 source
metadata file are readable on G: and agree with their SHA-256 (10 Dec).

## What was made

- `utils/batch9_functions.py`: all the logic of the batch.
- `metadata_v1.9.py`, `Metadata Automation v1.9.ipynb`: copies of v1.8 with the Batch 9 hooks. `VERSION = '1.9'`.
  The notebook is made from the committed v1.8 notebook (no outputs).
- `README.md` → v1.9, with a section "Countries not covered, carried-forward values, the country's series".
- v1.8 and older, and `utils/batch3..8_functions.py`, are not touched.

## How v1.9 reads the batch

| Spec | In v1.9 |
|---|---|
| 2 inputs | Manifest 08b. ODPI 2022: the row of `config/manifest_rows_Batch9.csv` (role `source_metadata`); the code of Batches 6/7 puts it OUT_OF_SCOPE. |
| 3 not covered | `b9.not_covered_countries`: provenance rows `table` = structure, `id` = the index id, `provenance_code` = not_applicable, any stage. `b9.drop_not_covered` on the raw and historical data right after the gate's blocked countries, before the ISO corrections and everything else. A requested country removed this way is `NOT_COVERED` in the coverage table, with the reason. Run Info lists them. |
| 4 score-stage estimate | `b9.read_declarations`: `group_mean` or `publisher_imputed` at the score stage, with the raw stage's `value_received` empty (or no raw row) → estimate. The other declarations as in Batch 8. |
| 5 carried | `b9.add_series_columns`, after `b8.add_page_columns`: cells with `page_category` A or B, a year used and `match` ≠ cap. Walk back from the year used while the previous year has a figure equal to that of the year used at 15 significant digits (`float('%.15G' % a) == float('%.15G' % b)`). |
| 6 series | Same function, on the series after the factor: first year, latest figure, closest figure and year (difference rounded to 10 decimals; ties → the more recent year), `later_at_source` for A/B cells with a year used. `closest_*` on every cell with an index value and a series (A1 and the KPIs not reconciled included). |
| 8 editions | Vintage codes of the new editions: the factory gives `1032_2023` etc., since the Batch 3 gate reference lists only its 23 editions. `b9.index_editions` names an edition after another edition of the same index in that reference (→ `SDI_2023`, `HDI_2024`, `PHDI_2024`), which is also the UCE bounds vintage. |

Decisions taken while coding (to confirm):

1. **KPI ids `_PRE2025` / `_PRE2024`.** The Batch 3 gate stops HDI 2024, PHDI 2024, SDG Index 2023 and 2024 with
   `KPI_ID_NOT_VALID` (an id must be a number, or a number with `_female` / `_male`): `1270_PRE2025` (HDI 2024),
   `1362_PRE2025` (PHDI 2024), `1405_PRE2025` (SDG 2023, 2024), `1424_PRE2024`, `1427_PRE2024`, `1428_PRE2024`,
   `1433_PRE2024` (SDG 2023). The expected tables treat them as ordinary KPIs (1,262 rows). The gate already has the
   way out: `approved_provisional_kpi_ids.csv`. For the scratch test only, the eight ids were added there, marked
   "ASSUMED". Not in the real config: it is the DQP team's approval to give (critical review, point 1).
2. **Index names.** With two editions of an index in the manifest, the factory names them `index_<id>_<edition>`.
   Adding HDI 2024, PHDI 2024 and SDG 2023-2025 renames HDI 2025 (`index_1027` → `index_1027_2025`), PHDI 2025
   (`index_1031` → `index_1031_2025`) and SDG Index 2026 (`index_1032` → `index_1032_2026`) in the output file names,
   including the fixed name `Profile_Input_ISPAR_<index>.xlsx` (a new file is written; the old one stays).
3. **Ties in `closest`** follow the spec (10 decimals). See critical review, point 4.
4. **Index Data Audit cell of the notebook** (ISPAR v2 workbook), decided by the user 10 Dec: it takes the five
   columns of Batch 9 (`first_year_at_source`, `latest_value_at_source`, `closest_value_at_source`,
   `closest_year_at_source`, `later_at_source`) from `metadata_automated` in place of its own v1.5 definitions
   (closest from `match_data` without the 10-decimal rounding, latest value without the factor, later from the Batch 4
   `later_value_in_source`). Its `page_category` is still its own (v1.5), as in v1.8. Checked on GHI 2025: the 68 rows
   of the `Indicators` sheet agree with `expected_GHI_2025.csv` on the five columns.

## Acceptance (scratchpad, 10 Dec 2026)

Scratch data root: a copy of the real `Reference Data`; its manifest = the real one (109 rows, 08b) + 21 rows of 08b
(raw, historical, metadata and the `provenance_*` row of role `uce_output` of HDI 2024, PHDI 2024, SDG 2023-2025; the
provenance row of EPI 2026) + the ODPI 2022 `source_metadata` row + the four TEST 2026 rows of Batch 8 = 135 rows; and
the eight ids of decision 1.

`check_outputs.py` of release 1.1, one run per index edition (v1.9 script, `--flat`, outputs in the scratchpad):

| Test | Edition | Result | Batch 9 counts |
|---|---|---|---|
| 1 | HDI 2025 | **RESULT: PASS** (772 of 772 on every column) | carried 345 |
| 2 | GHI 2025 | **RESULT: PASS** (492) | carried 59, later 13 |
| 3 | SDG Index 2026 | **RESULT: PASS** (17,069) | carried 2,113 |
| 4 | EGDI 2024 | **RESULT: PASS** (2,895) | carried 159, later 626 |
| 5 | WPS 2025 | **RESULT: DIFFERENCES**: Palestine only (critical review, point 2) | carried 431 (Belarus included), later 34 (33) |
| 6 | GII 2026 | **RESULT: PASS** (10,981) | carried 331, later 193 |
| 7 | HDI 2024 | **RESULT: PASS** (772) | carried 350 |
| 8 | PHDI 2024 | **RESULT: PASS** (462; no row for the 38 countries) | carried 161 |
| 9 | SDG Index 2023 | **RESULT: PASS** (16,268) | carried 1,646 |
| 10 | SDG Index 2024 | **RESULT: PASS** (16,533) | carried 1,722 |
| 11 | SDG Index 2025 | **RESULT: PASS** (17,034) | carried 1,784 |
| 12 | EPI 2026 | **RESULT: PASS** (8,319; Palau and Timor-Leste x 3224 declared estimate, D) | carried 774 |
| 13 | ODPI 2022 | OUT_OF_SCOPE (score_only yes, document_review) | |
| - | TEST 2026 | **RESULT: PASS** on the Batch 8 columns (expected table of Batch 8) | |

- Counts of `expected_counts.csv`: as expected for the eleven editions; WPS 2025 A 1,659 (1,658), B 143 (142), D 299
  (301), later_at_source 34 (33), all through Palestine.
- Edge cases (`edge_cases_Batch9.csv`): 13 of 13 agree, including the two not-covered rows (no row written),
  carried_15_digits, carried_gap and closest_tie.
- WPS 2025 in detail: on the Batch 8 columns the same two cells as in Batch 8 (KPIs 1115 and 1581); on the new
  columns the five Palestine cells with a series (1115, 1117, 1581, 1582, 1583) get the figures of the series,
  empty in the expected table.
- Gate of the new editions: PASS once the eight ids of decision 1 are approved (scratch config); without them,
  REVIEW `KPI_ID_NOT_VALID` for HDI 2024, PHDI 2024, SDG 2023 and 2024. SDG Index 2025 and EPI 2026: PASS.
- Notebook v1.9 executed end to end on PHDI 2024 and GHI 2025 (scratch copy, data folder redirected): all cells ran,
  the workbooks pass `check_outputs.py`. The Index Data Audit cell (ISPAR v2) uses the Batch 9 columns (decision 4).
- `--all-outputs` on PHDI 2024 and HDI 2024: the three workbooks of each are written.
- SDG Index editions take about 10 minutes each, as in Batch 8.

## Critical review (section 7)

1. **KPI ids with `_PRE2025` / `_PRE2024`.** Our gate (the Batch 3 package) stops HDI 2024, PHDI 2024 and SDG
   Index 2023 and 2024 with `KPI_ID_NOT_VALID`: `1270_PRE2025`, `1362_PRE2025`, `1405_PRE2025`, `1424_PRE2024`,
   `1427_PRE2024`, `1428_PRE2024`, `1433_PRE2024`. The expected tables treat them as ordinary indicators. We ran the
   acceptance with the eight ids added to `approved_provisional_kpi_ids.csv`. May we add them to the configuration as
   approved provisional identifiers, or will they receive KeyIDs?
2. **WPS 2025, Palestine (Batch 8, point 1, still open).** The historical file codes Palestine `PES`; we read it as
   PSE. Besides the two cells of Batch 8, the five Palestine cells with a series now differ on the new columns (the
   expected table has no series for PSE).
3. **Section 5, "Concerned cells".** The sentence can be read as "A1 records are concerned" or "A1 records are left
   out". The expected tables say left out (no carried flag on a cap match), and we coded that. Could the sentence be
   reworded?
4. **Two tolerances for "the same figure".** Section 5 compares at 15 significant digits (relative); section 6 rounds
   the differences to 10 decimal places (absolute). The figures go from 1e-16 (EPI 2026) to 2.55e10 (GII 2026). At
   2.55e10 two equal differences can differ by about 1e-6, so a tie would not be found; below 1e-10 every difference
   rounds to 0. No case in the twelve tables, but one rule (15 significant digits) would be safer.
5. **EPI 2026, KPI 1589: -1.11e-16.** For COM, KNA, LBR, PNG and RWA the index value and the source figure are both
   -1.11022302462516e-16, a zero with floating-point noise. `latest_value_at_source` and `closest_value_at_source`
   carry it to the page. Should the page show 0?
6. **`later_at_source` is empty everywhere in HDI 2024, HDI 2025, PHDI 2024, SDG Index 2023 to 2026 and EPI 2026.**
   Their historical files end at the year used, so `later_at_source` and much of `carried_forward` depend on files
   that your second email announces will be replaced. That includes SDG Index 2026, an edition of Batch 8, although
   the email says the other editions are not affected. We take these six tables as provisional.
7. **Countries not covered and the coverage table.** Syria is an ESCWA member, so it is requested by default. It has
   no row anywhere; the `Country Profile Coverage` table lists it as NOT_COVERED with the reason "not covered by the
   index edition". Is that mention wanted, or should it be absent there too? (Corrected 11 Dec: the first wording
   also named the Comoros, which is not an ESCWA member. Since 11 Dec v1.9 takes the 21 ESCWA member States from the
   country groups reference 2026-12-08b, so the Comoros is no longer requested.)
8. **Section 4 answers our Batch 8 point 3.** We now read the received value on the raw stage for `group_mean` as
   well. No cell of the twelve editions changes.

## Still to do

- [x] Real config (approved and done 10 Dec): 22 rows added to the real `current23_manifest.csv` (109 → 131): the 21
      rows of 08b of the scratch manifest and the ODPI 2022 `source_metadata` row; no TEST 2026 row. The manifest before
      is kept as `manifest_08b.csv` (the first 109 rows are byte-identical). `--list` exits 0 for v1.3 to v1.9 (v1.9:
      107 of 108 files readable on G:, missing: WBL2 source questions, as before).
- [x] The KPI ids of decision 1 (11 Dec, the user's decision): 7 rows added to the real
      `approved_provisional_kpi_ids.csv` (`1405_PRE2025` is one row for SDG 2023 and 2024), dated 2026-12-11, noted as
      approved by us pending the DQP team's answer (critical review point 1). The file before is kept as
      `approved_provisional_kpi_ids_batch8.csv`. `--gate-only` (outputs in the scratchpad): HDI 2024, PHDI 2024,
      SDI 2023 and SDI 2024 -> PASS.
- [x] Real run of the four (11 Dec, `--all-outputs --index index_1027_2024 index_1031_2024 index_1032_2023
      index_1032_2024`, exit 0, 4 ok): outputs `*_20261211.xlsx`; PHDI 2024: 38 countries not covered. Carried 350,
      161, 1,646, 1,722, as in scratch. Real `check_outputs.py` on all twelve editions (`check_outputs.txt` in this
      folder; workbooks of the 10 Dec v1.9 run for the other eight): RESULT: PASS on 11; WPS 2025 DIFFERENCES, PSE
      cells only, as before.
- [x] Real run of v1.9 (10 Dec, `python metadata_v1.9.py --all-outputs`, exit 0): 13 ok, 10 OUT OF SCOPE (ODPI 2022
      among them, as expected), 5 BLOCKED: HDI 2024, PHDI 2024, SDI 2023, SDI 2024 (`KPI_ID_NOT_VALID` on the `_PRE`
      ids, decision 1) and IIAG 2024 (as in Batch 8). Outputs `*_20261210*.xlsx` (16:48 to 18:28; the 10:3x files of
      the same date are an earlier run, not v1.9). New names: `index_1027_2025`, `index_1031_2025`, `index_1032_2025`,
      `index_1032_2026`; the old `Profile_Input_ISPAR_index_1027/1031/1032.xlsx` are left in place.
      Real `check_outputs.py`: RESULT: PASS for EGDI 2024, EPI 2026, GHI 2025, GII 2026, HDI 2025, SDI 2025, SDI 2026;
      WPS 2025 DIFFERENCES, the same Palestine cells as in scratch (output identical to the scratch check).
- [x] Commit (10 Dec).
- [x] Real run of HDI 2024, PHDI 2024, SDI 2023 and SDI 2024 (11 Dec, in the full run `--ispar`): ok; real
      `check_outputs.py` PASS on the four.
- [ ] Reply with the critical review and the date: draft in `reply.txt` (11 Dec), date to fill, attach `check_outputs.txt`.
