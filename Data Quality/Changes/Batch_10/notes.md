# Batch 10 — notes (v1.10)

Release: `DQP_Batch10_release1.0_2026-12-14` (email in `email.txt`). The 42 files of the release agree with its
`SHA256SUMS.txt`. The 78 input files of `acceptance/expected_inputs.csv` and the two manifests of the register
(08a, 08b) are readable on G: and agree with their SHA-256 (15 Dec).

## What was made

- `utils/batch10_functions.py`: all the logic of the batch.
- `metadata_v1.10.py`, `Metadata Automation v1.10.ipynb`: copies of v1.9 with the Batch 10 hooks. `VERSION = '1.10'`.
  The notebook is made from the committed v1.9 notebook (outputs cleared).
- `README.md` → v1.10, with a section "Nothing about indices in the code, one manifest in force".
- v1.9 and older, and `utils/batch3..9_functions.py`, are not touched.

## How v1.10 reads the batch

| Spec | In v1.10 |
|---|---|
| 2 data files | `manifest_register.csv`, `page_scope.csv`, `decisions_register.csv`, `settings.csv` in `Reference Data/DQP Manifest`, as given. `decisions_register.csv` replaces `kpi_not_reconciled.csv` (no longer read for the KPIs not compared). An unknown `kind` or a setting that cannot be read stops the run. |
| 3 manifest in force | `b10.manifest_in_force`: the one `in_force` row of the register, found on G: by its Drive id; `--manifest` (notebook `manifest`) names another by file name, Drive id or path. Refused (exit code 4) when absent from the register, not `in_force`, without SHA-256 or with another SHA-256; also when two rows are `in_force` and none is named. The manifest file is read as it is (912 rows, its `sha256` column kept aside); the package reader is given the rows the DQP reads (raw, historical, metadata, source metadata, source questions, DB comparison and the `provenance_*.xlsx` row of role `uce_output`: the other `uce_output` rows would break its one-authoritative-row check). Name and SHA-256 in the run log, each `Run Info` and the gate summary. |
| 3 input SHA-256 | `b10.DriveLocator.path`: every file is hashed and compared with the manifest before it is read; a difference stops the run with the file's name (`STOPPED`, exit code 3). A file without a SHA-256 in the manifest is read with a warning and listed in `Run Info`. |
| 4 editions | `b10.page_editions`: `page_scope.csv` ∩ editions with a raw and a historical row, in the order of the page file. Names `index_<id>` or `index_<id>_<edition>` counted on the page (so `index_1051` becomes `index_1051_2026`, LNOB 2025 being added; the other names are those of v1.9). Not on the page / not read: run log, batch summary, gate summary. |
| 5 rounded as published | `b10.get_match_data`: after `b8.get_match_data`; share of whole index values per KPI over its cells with an index value (`data_report`, numbers read on 8 decimals as in Batch 8); source figure after the factor, rounded to the nearest whole number, a half to the even number (as the expected tables). Column `rounded_as_published` in the match data only. |
| 6 floors and caps | `b10.read_bounds` on the calculation metadata of the gate: sheet `indicators`, column `transform`, each step of a `;` chain; `min(x,c)` cap, `max(x,c)` floor. Same columns as Snippet 2 (`uce_floor`, `uce_cap`, `uce_semantics` = the steps, `uce_a1_eligible` = 1), so the A1 test of Batch 8 is unchanged, with one precision: a source figure on the bound (tolerance 1e-9, as for the index value) is not beyond it (`b10.a1_mask`, `b10.beyond_bound`; critical review, point 2). The UCE bounds extract, `UCE_VINTAGES` and `REVIEWED_A1_KPIS` are not used; `--legacy-a1`, `--uce-csv` and `--inputs legacy` are removed. |
| 7 source_carried_since | `b10.add_source_carried_since` after `b9.add_series_columns`: page category C, `kpi_not_reconciled` and `kpi_no_series` empty (unless `N1_INCLUDE_NOT_COMPARED` = yes), from `most_recent_year` back with `b9.carried_since`. |

## Acceptance (scratchpad, 15 Dec 2026)

Scratch data root = a copy of the real `Reference Data` plus the four files of the release, and `3283_PRE2026` added
to `approved_provisional_kpi_ids.csv` (ASSUMED, see point 9). Inputs read from G: by Drive id, each checked against
the SHA-256 of manifest 08b.

| Test | Result |
|---|---|
| 9.1, 20 expected tables | **RESULT: PASS on 18** (final run after the two fixes). WPS 2025: Palestine only (point 5, as in Batch 9; it also gives the count differences A +1, B +1, D −2, later_at_source +1). IDI 2024: Palestine code (10 cells, point 4) and Burundi KPI 1629 (point 3). FII 2025 passes since the fix of point 2. |
| 9.1, counts | as `expected_counts.csv` on the 18; `source_carried_since` as expected on all 20 (329 of the rows of category C). |
| Edge cases (5) | all five as `edge_cases_Batch10.csv`. |
| ODPI 2022 | **in scope** (point 6), not out of scope as expected. |
| NH1 new edition | RESULT: PASS against `expected_TEST_2025_test_NH1.csv`, no change of code (register row + page row, run with `--manifest manifest_test_NH1_new_edition.csv`, see point 8). |
| NH2 status change | 181 rows differ from the base WPS run, all KPI 1118; against `expected_WPS_2025_test_NH2.csv` only the Palestine cells of point 5 differ. |
| NH3 superseded | 08a by name and by Drive id: refused (exit code 4), message names 08b, the manifest in force. |
| NH4 unknown | the NH1 manifest with the base register: refused (exit code 4). |
| Extra: wrong SHA-256 | `raw_GHI_2025.xlsx` with another SHA-256 in a test manifest: `STOPPED` (exit code 3), file named with both SHA-256; no workbook written. |
| Extra: two manifests in force | refused unless one is named. |

Fixes made on the way (both in `batch10_functions.py`): ties of rounded-as-published to the even number (point 1);
a source figure on a bound is not beyond it (point 2).

## Critical review (section 8)

1. **Rounded as published, halves.** "Rounded to the nearest whole number" does not say where a half goes. The expected
   tables round a half to the even number: WPS 2025 KPI 1580, Afghanistan 521 in the index, 520.5 at the source (2023):
   `close`; Dominican Republic 124 / 124.5 and Indonesia 140 / 140.5: `identical`. v1.10 follows the tables. Rounding
   half away from zero would give the opposite on these three cells and move `recent_from` of KPI 1580 (181 rows) and
   two `year_ref`. Please confirm ties to even is the rule.
2. **Bounds written with fewer digits than the data.** FII 2025, KPI 1145: the metadata gives `max(x,3.021628172)`;
   Afghanistan has 3.021628172 in the index and 3.02162817171687 at the source (2019), 3e-10 below the floor. Read
   literally, the A1 rule makes it `cap`; the expected table says `identical`, year 2019, category B. v1.10 treats a
   source figure within 1e-9 of the bound (the tolerance already used for the index value) as on it, not beyond.
   Please confirm, or write the bounds of the metadata with all their digits.
3. **IDI 2024, Burundi, KPI 1629: the expected row ignores an approved rule.** The historical file has `1.4K` for 2021.
   The approved rule `DQP-GLOBAL-NUMERIC-SHORTHAND` reads it as 1400 (its evidence: "IDI 2024 demonstrated that 1.4K
   must not be silently treated as missing"). Index 1396.2, so `close`, year 2021, category A. The expected table
   treats 2021 as missing: `none`, category C, note X1, closest 899 (2020). We think the expected row is wrong.
4. **IDI 2024, Palestine code.** The raw file codes Palestine `WBG` (World Bank), the historical file `PSE`; the gate
   maps WBG to PSE, and v1.10 writes `PSE` (canonical code; Palestine is an ESCWA member and is found in the ESCWA
   profile). The expected table writes `WBG`. The ten cells agree on every value. Please use PSE in the expected
   table, or tell us which code the page wants.
5. **WPS 2025, Palestine (Batch 8, point 1; Batch 9, point 2) still open.** The historical file codes Palestine `PES`;
   v1.10 reads it as PSE. Five cells differ, as in Batch 9.
6. **ODPI 2022 comes out in scope.** Its score-only status came from its source metadata row, which manifest 08b
   does not hold; nothing in the four data files says it is out of scope. Following NO-HARD-CODING, v1.10 does not
   write it in the code and profiles it (gate PASS, `IN_SCOPE`). Please add the row to the manifest (Batch 11), or tell
   us which data file should carry "out of scope".
7. **Inputs without a SHA-256 in manifest 08b.** The 12 source metadata files (`metadata_KPIs_index_*`), the calculation
   metadata of LNOB 2025 and 2026, and the provenance files of LNOB 2025, LNOB 2026 and FII 2025 have no SHA-256, so
   they cannot be checked as section 3 asks. v1.10 reads them with a warning and lists them in `Run Info`. Please add
   their SHA-256 in the Batch 11 manifest, or tell us to refuse them.
8. **NH1 puts two manifests in force.** The test adds the NH1 manifest as `in_force` without superseding 08b. v1.10
   refuses to choose between two manifests in force, so NH1 is run naming its manifest (`--manifest`). Please confirm
   this is acceptable (or that NH1 should supersede 08b during the test).
9. **LNOB 2025, `3283_PRE2026` (Batch 9, point 1, unanswered).** With the approved list we hold, the gate blocks LNOB
   2025 (`KPI_ID_NOT_VALID:3283_PRE2026`). The expected table assumes the id is valid. We need the approval to run it.
10. **Caps and floors without a reviewed list.** Batch 1 limited A1 to reviewed KPIs (EGDI 271, 274, 280). Reading
    every `min`/`max` of the metadata, A1 now applies to every bound (FII 2025: chains such as
    `max(x,0.0561816); min(x,180); log(...)`, read step by step: 7 caps, 7 floors). The tables agree; we note the
    change of safeguard. A transform with `min(`/`max(` in any other form is flagged and not used.
11. **Note N1 on the page.** `source_carried_since` now fills N1 in the table "Check the figure used" (box 3):
    "The international source reports the same figure for {year1}–{year2}…", year1 = `source_carried_since`,
    year2 = `latest_year_at_source`. The texts file lists N1 first among N1–N4, so we show it in place of N2–N4 (one
    note per cell). Please confirm, or say whether it should be added to the other note. Y13 (boxes 1 and 2, from the
    `carried_since` of Batch 9) stays hidden.

## Still to do

- [x] Real config: the four files copied into `Reference Data/DQP Manifest` (18 Dec, user's approval; same SHA-256 as the release; v1.10 reads them, manifest in force 08b found on G:).
- [x] `3283_PRE2026` (LNOB 2025) added to the real `approved_provisional_kpi_ids.csv` (17 Dec, user's decision; backup
  `approved_provisional_kpi_ids_batch9.csv`).
- [x] Real run (18 Dec, `metadata_v1.10.py --all-outputs`, exit 0): 21 ok (ODPI 2022 included, point 6), LNOB 2025 runs
  with the approval; 10 editions not on the page; outputs `*_20261218.xlsx` and the `Profile_Input_ISPAR*` workbooks.
  Real `check_outputs.py` (`check_outputs.txt` in this folder): RESULT: PASS on 18; WPS 2025 and IDI 2024 differ on
  the same cells as in scratch (points 3, 4, 5); edge cases as expected.
- [x] Commit and push.
- [ ] Reply with the critical review and the date.
- [x] Index Data Audit page (17 Dec, user's decision): `source_carried_since` is a column of `Cells` and fills note N1
  (box 3, "Check the figure used"), first of N1–N4 (`audit_page.py`, `audit_view.py`; v1.9 workbooks: column empty).
  Scratch WPS 2025 and LNOB 2026: N1 on 3 and 14 cells; `check_audit_page.py --release` (Batch 10): LNOB 2026 equal,
  WPS 2025 PSE only. Test case KWT LNOB 2026 of 8 Dec now differs (boxes 4 and 6 to 5: declared estimates of Batch 10).
