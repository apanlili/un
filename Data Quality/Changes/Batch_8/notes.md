# Batch 8 — notes (v1.8)

Release: `DQP_Batch8_release1.1_2026-11-30` (email from Nathalie in `email.txt`). The files of the package agree with
`SHA256SUMS.txt`. The zip itself is not in this folder, so its SHA-256 from the email was not checked.

## What was made

- `utils/batch8_functions.py`: all the logic of the batch.
- `metadata_v1.8.py`, `Metadata Automation v1.8.ipynb`: copies of v1.7 with the Batch 8 hooks. `VERSION = '1.8'`.
- `README.md` → v1.8, with a section "Matching and categories (Batch 8, v1.8)".
- v1.7 and older, and `utils/batch3..6_functions.py`, are not touched.

Nothing real was changed: no real config, no real output folder, no commit. Everything below ran in the scratchpad on a
copy of `Reference Data` (see "Still to do").

## How v1.8 reads the batch

| Spec | In v1.8 |
|---|---|
| 3b matching | `b8.pair_match` in exact decimals on `Decimal(repr(round(x, 8)))`: identical, truncated, close; precision floor; no truncation test when the decimals are equal or for whole numbers. Column `match`. |
| 3b year used | The most recent year found, whatever the match (`year_inferred`). Empty for A1 records (it was the latest year at the source up to v1.7). |
| 3 recent years | `year_ref`, y1 / y2 / `a_years_from` counted on it, `floor_year` = edition year − 4, `b_reason`. |
| 4 categories | `page_category` on every cell of the raw file; `recent_from`; `bucket_batch4` for information. |
| 5 no usable series | `kpi_no_series`, `kpi_not_reconciled` (`Reference Data/DQP Manifest/kpi_not_reconciled.csv`): not compared. |
| 6 declarations | Manifest role `uce_output`, title `provenance_*.xlsx`, sheet `provenance`: `declared`, `published_value`; the calculation value replaces `data_report` where it applies. |
| 7 notes | `note_ids` (Y11, X6a, X6b, X6c, X1, X2, SO1). |
| 8 review report | Sheet `KPI_review` in the metadata workbook. |
| 2 factors | `Reference Data/DQP Manifest/factors.csv` is in force; a warning if the gate's approved rules give something else. Our config never held the LNOB 2025 3286 factor, so there was nothing to withdraw. |

Decisions taken while coding (to confirm):

1. **Gate.** On the files of manifest 28b our gate (Batch 3 package, architecture v1.5) gives REVIEW for EGDI 2024
   (`KPI_NOT_RECONCILED:282`) and for WPS 2025 (`KPI_NOT_RECONCILED:1118`). The spec expects both to run. v1.8 lets an
   index edition run when its only open index-level findings are `KPI_NOT_RECONCILED` (status
   `PASS_KPI_NOT_RECONCILED`): a KPI of `kpi_not_reconciled.csv` is not compared (1118), another one is compared and
   listed in `KPI_review` (282, situation 1).
2. **Buckets of the profiles.** `A_total` / `B_total` follow the new rule (spec section 4: "bucket A / B, after
   section 3"). C, D, E, F, G are the Batch 4 buckets on the new matching, as the spec says they stay. So the profile
   workbooks do not show `page_category` C, D, F, G; the page texts come in a later batch.
3. **Manifest.** The loader of the Batch 3 package refuses several authoritative rows of one role for an index edition,
   and manifest 28b has seven to fourteen `uce_output` rows per edition. The scratch manifest keeps only the `provenance_*`
   row of role `uce_output`.
4. **TEST 2026.** Four manifest rows written for it, with a `local_path` (v1.8 reads a row with a `local_path` there
   instead of G:). They are for the acceptance only and do not go in the real manifest.
5. **Index Data Audit cell of the notebook** (ISPAR v2 workbook): not changed. It still uses its own category rule of
   v1.5, not `page_category`.

## Acceptance (scratchpad, 8 Dec 2026)

Inputs: the 29 files of the six real editions are readable on G: (raw, historical, metadata, source metadata,
provenance). Scratch manifest = the real one with the 28b rows of the six editions and the four TEST 2026 rows.

1. `python test_check_outputs_NA.py` → `as expected: PASS`, `NA left empty: DIFFERENCES`, **`TEST PASSED`**.
2. `check_outputs.py`, one run per index edition:

| Test | Edition | Result | Counts |
|---|---|---|---|
| 9 | TEST 2026 | **RESULT: PASS** (50 of 50 on every column) | as expected |
| 8 | GII 2026 | **RESULT: PASS** (10,981 of 10,981) | as expected |
| 1 | HDI 2025 | **RESULT: PASS** (772) | as expected |
| 2 | GHI 2025 | **RESULT: PASS** (492) | as expected |
| 3 | SDG Index 2026 | **RESULT: PASS** (17,069) | as expected |
| 4 | EGDI 2024 | **RESULT: PASS** (2,895) | as expected, 8 A1 records |
| 5 | WPS 2025 | **RESULT: DIFFERENCES**: 2 of 2,353 records, both Palestine (critical review, point 1) | A 1,659 (1,658), B 143 (142), D 299 (301) |

3. Edge cases: 92 of 92 rows agree with the outputs on the tested columns.
4. Review report: 220 rows. 207 agree with `expected_kpi_review.csv` on every column but `coherence_examples` (not
   tested). The 13 rows of WPS 2025 differ on 21 cells, all through Palestine (KPIs 1115, 1581 and the countries
   compared of 1117, 1582, 1583). Flags and situations are as section 8 states them, WPS 2025 included.
5. The 19 pairs given as examples in section 3b return the stated match in `b8.pair_match`.

Other checks of v1.8, same scratch config:

- `--all-outputs` on EGDI_2024 and WPS_2025: the three workbooks of each are written (metadata, ISPAR input, ESCWA
  profile).
- Notebook v1.8 executed end to end on EGDI_2024 (a scratch copy with the data folder redirected): all cells ran, the
  same counts as the script, and `check_outputs.py` on its workbook prints RESULT: PASS.
- `--gate-only` on the whole manifest: 12 index editions run (the ten of Batch 7, plus WPS_2025 and GII_2026), 9
  OUT OF SCOPE, 2 blocked: LNOB_2026 (HOLD, as before) and IIAG_2024 (REVIEW: next to `KPI_NOT_RECONCILED:3051` it
  has `KPI_VALUES_MATCH_ANOTHER_KPI:3051`, so it does not pass on the new rule). No factor warning: the gate's
  factors are those of `factors.csv` (FII 2025 1332).
- SDG Index 2026 takes about 11 minutes (outlier detection 3 minutes; most of the rest is the writing of the workbook). Not compared with v1.7.

## Critical review (section 9)

1. **WPS 2025, Palestine: the expected table has no source figure for PSE.** In `historical_WPS_2025.xlsx` the column
   of "Palestine, State of" is coded `PES`. The expected table gives `years_at_source` = 0 for the 13 PSE cells, so the
   series was not read. Read by the country name (the reconciliation of the Batch 3 package does it), the series is
   there: KPI 1115 has 25.93 in 2021 against the index value 25.927657 (identical, A; expected none, D), and KPI 1581
   has 56 in 2017 against 56 (identical, B behind; expected none, D). These are the only two differences of test 5.
   Should the code of the file be corrected to PSE, or the expected table recomputed?
2. **Gate and section 8 give two different answers on the same question.** On the 28b files our gate stops EGDI 2024
   for KPI 282 (the index value is found for 40 % of the 184 countries), probably since the 2022 row was taken out
   of the historical file (section 2). Section 8 lists 282 as situation 1, which "changes nothing", and also 271, 274, 280, 281, which
   the gate does not flag. The spec names a gate v1.5b that lets GII 2026 through; we have architecture v1.5. Which
   gate is in force, and is the rule we coded (decision 1 above) the intended one?
3. **Section 6, "on an empty received value" at the score stage.** In the real files the `value_received` of a
   score-stage row is the score, not the raw value (SDG Index 2026: the 714 `publisher_estimate` cells have a score
   received). We read the rule on the row of each stage: `group_mean` at the score stage with an empty
   `value_received` of that row. A cell with a raw value and a score filled by `group_mean` would then be a declared
   estimate, category D, with an index value and possibly a match. No case in the data; is it the intended reading?
4. **Role `uce_output`.** The provenance file can only be told from the other `uce_output` files of the edition (six to thirteen) by its title.
   A role of its own (`provenance`) would be safer, and our manifest loader would then accept the rows as they are.
5. **`recent_from` when no country of the KPI has any figure at the source** is not defined (no matched country and
   no latest year to count). We use `floor_year`. No case in the seven editions.
6. **`best_two_year_span` can name a year after the last one counted.** EGDI 2024 KPI 1237: every country is on 2024
   and the span reads "2024-2025". The loop starts at the first `year_ref`, so a single year always gives y-(y+1).
   For information only.
7. **Category D of a cell that has an index value, no match and no recent figure at the source** is "Replace the estimates",
   although nothing declares an estimate there (WPS 2025: 301 D, none declared in the provenance file). The
   label says more than the data shows.

## Still to do

Decided 8 Dec: the Palestine difference of WPS 2025 is sent as it is, with the explanation (critical review, point 1).

- [x] Real config `C:/Users/alfon/Desktop/UN/Data/Reference Data/DQP Manifest` (approved and done 8 Dec):
      `factors.csv` and `kpi_not_reconciled.csv` added; in `current23_manifest.csv` the rows of the six editions are
      those of manifest 28b, with one `provenance_*` row of role `uce_output` each (103 → 109 rows, the rows of the
      other editions unchanged, identical to the scratch manifest without the TEST 2026 rows). The manifest of Batch 7
      is kept beside it as `manifest_batch7.csv`. `--list` exits 0 for v1.3 to v1.8 (v1.8: 84 of 85 files readable on
      G:, missing: WBL2 source questions, as before). Not done: the shared Drive copy of the config.
- [x] Real run of v1.8 (8 Dec, `--all-outputs`, real folders): 12 ok, 9 OUT OF SCOPE, 2 BLOCKED (LNOB_2026,
      IIAG_2024). `check_outputs.py` on the real `Metadata_Automation_index_<n>_20261208.xlsx`: RESULT: PASS for
      GII 2026, HDI 2025, GHI 2025, EGDI 2024 and SDG Index 2026; WPS 2025 RESULT: DIFFERENCES on the same two
      Palestine records as in the scratchpad. TEST 2026 is not in the real manifest: its workbook is the scratch one.
- [x] Reply drafted: `reply.txt`. To attach: `delivery/check_outputs.txt` (step 1, TEST 2026, the six real
      workbooks), `delivery/Metadata_Automation_index_TEST.xlsx` (test 9) and the real
      `Metadata_Automation_index_7_20261208.xlsx` (test 8, in `Metadata Automation Outputs`).
- [x] Commit (8 Dec, branch `batch-5`, not pushed).
- [x] Manifest 2026-12-08b (approved and done 10 Dec). On 8 Dec, after our real run, the DQP team replaced the
      historical files (numbers stored with 16 significant digits put back to the source's exact number; largest
      relative change 4.1e-16) and put the old ones in the trash, so the files of 28b no longer exist. Shared manifests
      `2026-12-08a` and `08b` (SHA-256 of 08b ce4cd1ed...). In the real `current23_manifest.csv`, 18 rows replaced by
      those of 08b: 12 historical files (EGDI, WPS, GII, HDI, GDI, FII, EPI, WJP, BTI, EPART, GCI, and a first one
      for LNOB 2026), GTMI 2022 historical, and 5 metadata files (FII, GTMI, LNOB, BTI, EPART). The manifest of
      28b is kept as `manifest_28b.csv`. `--list` exits 0 for v1.3 to v1.8 (v1.8: 85 of 86). Gate: LNOB_2026 now
      runs (PASS_KPI_NOT_RECONCILED; it was HOLD); IIAG_2024 still blocked.
      Re-run of the six editions on the 08b files (metadata only, `Metadata_Automation_index_<n>_20261210.xlsx`):
      `check_outputs.py` RESULT: PASS for GII, HDI, GHI, EGDI, SDI; WPS the same two Palestine records. Same results
      as on 28b.
- [x] Reply sent (after 08b, before Batch 9).
- [ ] Code on Drive; shared `DQP Manifest` copy.
