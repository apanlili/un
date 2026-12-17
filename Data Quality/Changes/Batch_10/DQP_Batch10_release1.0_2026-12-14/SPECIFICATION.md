# Data Quality Profile — Batch 10 — Specification

Release 1.0, 14 December 2026. Applies to the Metadata Automation code after Batch 9 (release 1.1). The rules and outputs to reproduce are fixed; how to write the code is yours to decide. If a point seems wrong or unclear on a real case, please say so before coding it (section 8).

## 1. What this batch asks

| # | Item | Change existing code or add | In Batch 9 today |
|---|---|---|---|
| 1 | Nothing about indices written in the code: editions, statuses of indicators, floors and caps, rule settings are read from data files (section 2). | change | partly in configuration |
| 2 | One manifest in force; a superseded or unknown manifest is refused (section 3). | add | the manifest is named in the configuration |
| 3 | Eight more index editions: FII 2025, GDI 2025, HDI 2022, IDI 2024, LNOB 2025, LNOB 2026, PHDI 2022, PHDI 2025 (section 4). | add (editions, by data only) | 12 editions |
| 4 | Provenance and metadata read whenever the manifest holds them (section 4). | change | FII 2025, LNOB 2025 and LNOB 2026 were not part of Batch 9 |
| 5 | Rounded as published: a new case of the match `identical` (section 5). | change (one condition) | — |
| 6 | Floors and caps of the publisher read from the calculation metadata (section 6). | change | caps in the configuration |
| 7 | New column `source_carried_since`, announced in Batch 9, section 9.3 (section 7). | add | — |

Nothing else changes: the rules of Batches 8 and 9 stay as they are.

## 2. Nothing about indices written in the code

Decision of the head of unit, 14 December 2026 (NO-HARD-CODING-2026-12-14): no index, edition, indicator, status or factor is written in the code. An update of the indices must never require rewriting code; when the code cannot do something, it flags it and never works around it. The data files of this batch, in `config/`:

| File | Content | What it replaces |
|---|---|---|
| `manifest_register.csv` | each manifest, its Drive id, SHA-256 and status (`in_force` or `superseded`) | the manifest named in the configuration |
| `page_scope.csv` | the index editions of the Index Data Audit page, one row each, with the date and source of the decision | a list of editions to run |
| `decisions_register.csv` | indicators not compared and identifier correspondences, one row per decision, with reason and date | the list of indicators not reconciled of Batch 8 |
| `settings.csv` | `WHOLE_PUBLICATION_SHARE` (section 5) and `N1_INCLUDE_NOT_COMPARED` (section 7) | — |

The factors stay in the factor file of Batch 8. You may keep these files in the form that suits your code (for example sheets of your configuration workbook), as long as they are data that a non-programmer can update and that the tests of section 9.2 pass.

## 3. One manifest in force

Decision of the head of unit, 14 December 2026 (ONE-MANIFEST-IN-FORCE-2026-12-14). One list of files is in force: the shared manifest, today `shared_manifest_2026-12-08b.csv` (Drive `1HREf-aEtxMR4EIlOdiUQzETnhzoeHvJ6`, SHA-256 ce4cd1edc112a7af53ce96b166ba6f892dc49c4db8c2b4aa2d3f1bfaeece1697). Please:
- read the manifest directly from that file, by its Drive id, and never from a copy of the list packaged with the code;
- record in every run log the file name and SHA-256 of the manifest used;
- refuse to run on a manifest that is not `in_force` in the register (example: `shared_manifest_2026-12-08a.csv`, Drive `1PTxT7cEuiUncOYokJC_2Xy9AvM2j9zDG`, status superseded) and on a manifest absent from the register;
- check each input file against the SHA-256 given by the manifest before reading it, and stop with the file's name when it differs.

## 4. Eight more index editions

The editions to run are those of `page_scope.csv` that have one raw and one historical file in the manifest. The eight new ones need no code: they are read like the twelve editions of Batch 9. The files read, with Drive id and SHA-256, are in `acceptance/expected_inputs.csv`.
- **Provenance and metadata** are read for every edition whose manifest rows hold them (the UCE provenance file `provenance_<edition>.xlsx` and the calculation metadata). This applies to FII 2025, LNOB 2025 and LNOB 2026, whose declared estimates and calculation values then follow the rules of Batches 8 and 9. In LNOB 2026, 359 rows are declared estimates of the publisher (rule LNOB_R01) and are in page category D (case `declared_by_provenance`, Afghanistan, KPI 3283).
- **ODPI 2022** stays out of scope (Batch 9, section 2).
- Editions of the manifest that are not in `page_scope.csv` are not run; please list them in your run log as "not on the page". Editions of `page_scope.csv` that lack a raw or historical row in the manifest are listed as "not read".

## 5. Rounded as published (change)

Decision of the head of unit, 14 December 2026 (ROUNDED-AS-PUBLISHED, general rule). Some publishers round the source figure to a whole number. For a KPI whose index values are whole numbers in at least `WHOLE_PUBLICATION_SHARE` (0.95) of its cells, a pair (index value, source figure of a year) that is not already identical becomes **identical** when the index value is a whole number and equals the source figure rounded to the nearest whole number. The year used and the category then follow the rules of Batch 8 unchanged.
- Case `rounded_as_published`: WPS 2025, Albania, KPI 1580 (maternal mortality): 7 in the index, 6.87 at the source for 2023. In Batch 9: close to 7.03 (2020), category B. Now identical, year 2023, category A.
- Effect: WPS 2025, KPI 1580 only: 58 rows change category (`acceptance/category_changes_reference_1.6.4_to_1.6.5.csv`). The indicator-level years of KPI 1580 (most frequent year, second year, recent years, year of reference) change with it. No other edition changes.

## 6. Floors and caps from the calculation metadata (change)

Decision of the head of unit, 14 December 2026 (SIMULATOR-REPRODUCES-PUBLISHER): floors and caps are the publisher's rule and are read from the calculation metadata of the edition, sheet `indicators`, column `transform`: `min(x,c)` is a cap c, `max(x,c)` a floor c; other transforms (for example `log(x+c)`) are not bounds. Please remove any floor or cap written in your configuration and read them from the metadata. The A1 rule of Batch 8 (an index value equal to a bound is matched as `cap`) is unchanged.
- Case `cap_from_metadata`: GII 2026, Cambodia, KPI 1245: index value 11.0711714332002, the cap `min(x,11.0711714332002)` of the GII 2026 metadata. In Batch 9: no match, category C. Now `cap`, category A. This is the only change in GII 2026.
- EGDI 2024: the caps of KPIs 271, 274 (120) and 280 (100) are in the metadata; nothing changes.

## 7. New column `source_carried_since` (add; note N1 of the page)

Announced in Batch 9, section 9.3, with one change decided on 14 December 2026 (N1, variant A): the column is computed on rows of **page category C** of **indicators compared** only (`kpi_not_reconciled` and `kpi_no_series` empty). From `latest_year_at_source`, go back year by year while the source has a figure for the previous year equal, at 15 significant digits, to its latest figure; `source_carried_since` is the earliest year reached when it is earlier than the latest year, empty otherwise. A missing year stops the search. The figure counts given in Batch 9, section 9.3 (423 of 2,183) are replaced by those of section 9.
- Case `n1_filled`: WPS 2025, Armenia, KPI 1119: page category C; the source holds the same figure from 2022 to 2023: source_carried_since = 2022.
- Case `n1_not_compared`: WPS 2025, Afghanistan, KPI 1118: page category C, KPI not compared: empty.

## 8. Your critical review

As in every batch: please add to your delivery a short section "Critical review": anything in this specification, the rules or the expected tables that you find wrong, unclear or questionable, with the case. Please also tell us by when you expect to have the batch in place.

## 9. Acceptance

### 9.1 Expected tables

Run, from `acceptance/`, once per index edition:
```
python check_outputs.py Metadata_Automation_index_<n>_<date>.xlsx expected_<INDEX>_<YEAR>.csv
```
It compares every column of Batch 9 and `source_carried_since` (as a number).

| Test | File | Records | A | B | C | F | D | G | carried_forward | source_carried_since |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 EGDI_2024 | expected_EGDI_2024.csv | 2,895 | 2,012 | 365 | 302 | 0 | 216 | 0 | 159 | 50 |
| 2 GHI_2025 | expected_GHI_2025.csv | 492 | 381 | 35 | 14 | 0 | 62 | 0 | 59 | 7 |
| 3 WPS_2025 | expected_WPS_2025.csv | 2,353 | 1,716 | 127 | 209 | 0 | 301 | 0 | 431 | 17 |
| 4 SDI_2026 | expected_SDI_2026.csv | 17,069 | 12,528 | 2,614 | 7 | 0 | 719 | 1,201 | 2,113 | 5 |
| 5 HDI_2025 | expected_HDI_2025.csv | 772 | 772 | 0 | 0 | 0 | 0 | 0 | 345 | 0 |
| 6 GDI_2025 | expected_GDI_2025.csv | 1,472 | 1,472 | 0 | 0 | 0 | 0 | 0 | 656 | 0 |
| 7 PHDI_2025 | expected_PHDI_2025.csv | 468 | 468 | 0 | 0 | 0 | 0 | 0 | 7 | 0 |
| 8 GII_2026 | expected_GII_2026.csv | 10,981 | 8,915 | 629 | 202 | 360 | 35 | 840 | 331 | 14 |
| 9 LNOB_2026 | expected_LNOB_2026.csv | 4,890 | 2,965 | 960 | 375 | 15 | 562 | 13 | 406 | 112 |
| 10 LNOB_2025 | expected_LNOB_2025.csv | 4,890 | 2,873 | 1,094 | 423 | 86 | 82 | 332 | 308 | 114 |
| 11 IDI_2024 | expected_IDI_2024.csv | 1,690 | 1,368 | 23 | 64 | 46 | 135 | 54 | 274 | 4 |
| 12 FII_2025 | expected_FII_2025.csv | 9,313 | 6,779 | 852 | 105 | 748 | 105 | 724 | 674 | 2 |
| 13 HDI_2024 | expected_HDI_2024.csv | 772 | 772 | 0 | 0 | 0 | 0 | 0 | 350 | 0 |
| 14 PHDI_2024 | expected_PHDI_2024.csv | 462 | 462 | 0 | 0 | 0 | 0 | 0 | 161 | 0 |
| 15 SDI_2023 | expected_SDI_2023.csv | 16,268 | 10,641 | 3,912 | 0 | 0 | 476 | 1,239 | 1,646 | 0 |
| 16 SDI_2024 | expected_SDI_2024.csv | 16,533 | 11,645 | 3,143 | 0 | 0 | 459 | 1,286 | 1,722 | 0 |
| 17 SDI_2025 | expected_SDI_2025.csv | 17,034 | 12,183 | 2,912 | 6 | 0 | 707 | 1,226 | 1,784 | 4 |
| 18 EPI_2026 | expected_EPI_2026.csv | 8,319 | 6,851 | 846 | 0 | 0 | 25 | 597 | 774 | 0 |
| 19 HDI_2022 | expected_HDI_2022.csv | 764 | 491 | 77 | 52 | 0 | 144 | 0 | 199 | 0 |
| 20 PHDI_2022 | expected_PHDI_2022.csv | 465 | 465 | 0 | 0 | 0 | 0 | 0 | 324 | 0 |
| 21 ODPI_2022 | expected_scope_and_coverage.csv | out of scope | | | | | | | | |

Over the 20 editions, `source_carried_since` is filled on 329 of the 1,759 rows of page category C.

The batch is accepted when the twenty comparisons print `RESULT: PASS`, ODPI 2022 is out of scope, and the tests of 9.2 pass, or when every remaining difference is explained and agreed.

### 9.2 Tests that nothing about indices is written in the code

| Test | What to do | Expected |
|---|---|---|
| NH1 new edition | Add `acceptance/manifest_test_NH1_new_edition.csv` (SHA-256 80c44872cd3ebb1cbe30ce24ad6573ff6ffd787453e375cfb54c0f317c8e9965) to the manifest register as `in_force`, add the row `9999,2025` to the page scope, run. This manifest is the manifest in force plus a copy of the GHI 2025 rows under index id 9999 and the name TEST_2025. | A table for TEST 2025 equal to `expected_TEST_2025_test_NH1.csv` (the GHI 2025 table with index id 9999), with no change of code. |
| NH2 status change | Remove the row `KPI-NOT-RECONCILED-WPS-1118` from the decisions register, run WPS 2025. | `expected_WPS_2025_test_NH2.csv`: 181 rows differ from `expected_WPS_2025.csv`, all of KPI 1118. |
| NH3 superseded manifest | Run on `shared_manifest_2026-12-08a.csv`. | Refused, with a message naming the manifest in force. |
| NH4 unknown manifest | Run on any manifest absent from the register (for example the NH1 manifest before adding it). | Refused. |

Please restore the register and the decisions file after NH1 and NH2.

## 10. What comes next

Batch 11 (target: Friday 18 December 2026) will bring the manifest that takes in the files corrected by the team since 30 November 2026 (GII 2026, LNOB 2025 and 2026, FII 2025, IDI 2024, SDG Index 2024, WPS 2025 parliamentary seats), with refreshed expected tables. It changes data only, not rules: with the code of this batch it should need no code change, which is itself the test of section 2.

The expected tables are built by DQP reference code 1.6.5 with `build_batch10_release1.0.py`; `check_batch10_vs_batch9.py`, written apart, checks them against Batch 9.

*Dated 14 December 2026. The figures in this specification are examples valid on that date; they change when the indices or their source files are updated.*
