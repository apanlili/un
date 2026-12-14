> **Superseded (11 Dec 2026).** This map is for the v1.5 workbook and the mock-up of 20 Nov. The page now follows the package of 8 Dec 2026 (`Index_Data_Audit latest update/`), and the data map for the developer is `page_wiring.html`, made by `make_guide.py` from the v2 workbook of `utils/audit_page.py`. Kept for the record.

# Index Data Audit page: data map (mock-up → Profile_Input_ISPAR_v2)

Mock-up: `DQP_page_mockup_Lebanon_GII_2026_interactive.html`. It is byte-identical to the 20 Nov file in `email_11-20/`.
Text IDs (F1, C5a, T2…) are those of `email_11-24/Index_Data_Audit_page_texts_2026-11-23_v5.docx`.
Code: `Metadata Automation v1.5.ipynb`, cell 26 ("Country Profile Input into ISPAR v2"). Line numbers are within that cell.

Status:
- **OK**: written by the v2 code now
- **Page**: the page works it out from v2 rows (no code change)
- **Empty**: column exists but is a placeholder or default
- **Missing**: no field yet, so the code needs to change

Sheets: `PC` = Profile_counts, `ODT` = Older data table, `GC` = Group comparison, `II` = Index info, `COV` = Country Profile Coverage.

## 1. Page frame

| Page element | Data point | Sheet.column | Status |
|---|---|---|---|
| F1 title, all texts | Country name (UN short name; "the" for the Sudan, the Comoros…) | PC/ODT.Country | **Missing** (publisher's spelling, e.g. `comoros` in index_9 output) |
| F1 title, C1–C3 | Index full name "Global Innovation Index" | — | **Missing** |
| F1, C1, F6, T9 header | Index short name "GII", edition "2026" | II.index_edition (`GII_2026`) | **Missing** (one combined string) |
| Selectors (country / index / edition), X7 | Countries with a profile; score-only indices in grey | COV.profile_status, II.score_only | OK / Empty (`no` until file) |
| F6 meta line | Audit date | II.audit_date | OK |
| F6 `({sources})` + hover list | Top 3 organisations by number of indicators, "and {m} others", full list | ODT.international_source | **Empty** |
| F4 line, S3/T6 section | n of A rows with a later source figure | ODT.later_at_source | Page |

## 2. Six boxes, grey lines

| Page element | Data point | Sheet.column | Status |
|---|---|---|---|
| B1 "{a} of {N}" | a, N | PC.n_accurate_timely, PC.n_indicators_compared | OK |
| B2–B6 | Counts | PC.n_more_recent_data, n_check_figure, n_unused_figures, n_replace_estimates, n_produce_data | OK |
| X6 grey line | Not compared | PC.n_not_compared | OK |
| SO1 grey line | Score-only indicators | PC.n_score_only | Empty (0 until source-type file) |

## 3. Conclusion ("What this means for {country}")

| Text | Data point | Source | Status |
|---|---|---|---|
| C1/C2/C3 | a, N, country, index, edition | PC + II | Page, once index/edition/name are fixed |
| C4 | n = A & later_at_source; {year} = max latest_year_at_source of those | ODT | Page |
| C5 + C5a/b/c | B count; k = B & later_at_source | ODT | Page |
| C6 | C count | PC | Page |
| C7 | F count; {year} = max latest_year_at_source over F rows | ODT | Page |
| C8 / X3 | D count; all D rows declared estimates? | ODT.estimate_basis | **Empty** |
| C9 | G count | PC | Page |
| C10/C10a/C10b | Pillar of each indicator, k per pillar, pillar size p | — | **Missing** (no pillar) |
| ST3/ST4 (violet) | Source type of A rows | ODT.source_type | Empty (`hard_data` default) |

## 4. Section "Accurate and timely data" (structure tree)

| Page element | Data point | Status |
|---|---|---|
| S1 title | a, N | OK |
| Tree levels: Input/Output Sub-Index → pillar → sub-pillar → indicator, in publisher order | Full structure + parent of each KPI | **Missing** |
| S1b "{k} of {n} indicators have accurate and timely data" at each level | Rolled up from page_category by node | Page, once structure exists |
| Grey indicator + box title | ODT.page_category | OK |
| ST1/ST2 tags, ST5/ST6 notes | ODT.source_type | Empty |
| Cap note (no wording yet) | ODT.a1_cap_adjusted | OK |

## 5. Box sections (S2) and tables T1–T5

All tables: rows grouped under **S2a "{pillar} — {k} of its {p} indicators"** in publisher pillar order. Pillar is **Missing**.
X1/X2 short-series note under any indicator name: ODT.short_series, years_at_source, first_year_at_source are **OK**.

| Table | Column on page | Sheet.column | Status |
|---|---|---|---|
| T1 Provide more recent data (B) | Indicator | ODT.Series Name | OK |
| | Year used for {country} | ODT.year_used | OK |
| | Reference year(s) | ODT.reference_years | OK |
| | Countries using the reference year(s) | ODT.reference_years_pct | OK |
| | Latest year at the international source | ODT.latest_year_at_source | OK |
| | International source | ODT.international_source | **Empty** |
| T2 Check the figure used (C) | Value used by the index | ODT.index_value | OK |
| | Closest figure (year) | ODT.closest_value_at_source, closest_year_at_source | OK |
| | Latest figure (year) | ODT.latest_value_at_source, latest_year_at_source | OK |
| | **Note** (N1–N4) | ODT.Note | **Empty** (see decision 3) |
| | International source | ODT.international_source | **Empty** |
| T3 Follow up on unused figures (F) | Latest year at source, reference year(s), % countries, years with data | ODT.latest_year_at_source, reference_years, reference_years_pct, years_at_source | OK |
| | International source | ODT.international_source | **Empty** |
| T4 Replace the estimates (D) | Value used, closest figure (year), years with data | ODT.index_value, closest_*, years_at_source | OK |
| | International source | ODT.international_source | **Empty** |
| T5 Produce the data (G) | Indicator, International source | ODT.Series Name, international_source | OK / **Empty**. It must be filled per KPI, even with no data for the country. |
| E2–E6, X5, ST7–ST16 | Static text + {country}, {nfor}, source_type | — | Page / Empty (source_type) |

## 6. "Year of the data for each indicator" (S4, T7)

| Column | Data point | Sheet.column | Status |
|---|---|---|---|
| Indicator | | ODT.Series Name | OK |
| Pillar | | — | **Missing** |
| Year used (Y9) | year, or "Not found" (C) / "Estimate" (D) / "—" (F, G) | ODT.year_used + page_category | Page |
| Y1 same year | | page_category = A | Page |
| Y2 "{year} is also available" | | ODT.later_at_source, latest_year_at_source | Page |
| **Y3 "{n}-year average"** | Number of years the publisher averaged | — | **Missing** (no averaging match in Batch 4) |
| Y4 "{n} years older" | earliest reference year − year_used (2024 − 2020 = 4 in the mock-up) | ODT.reference_years, year_used | Page (string parse) |
| Y5 closest figure | | ODT.closest_value_at_source, closest_year_at_source | OK |
| Y6 latest year, {n} years of data | | ODT.latest_year_at_source, years_at_source | OK |
| Y7, Y8 | | ODT.latest_year_at_source | OK |
| Bar + label "2025: 48%, 2024: 27%…" | Share per year; darkest = reference years | ODT.year_distribution (text) | OK (page parses the string) |

## 7. "Distribution of data problems by pillar" (S5, T8)

| Data point | Status |
|---|---|
| Pillar × six category counts; "Number of indicators" per pillar; pillar named in C10 shown in bold | **Missing** (pillar) |

## 8. "How {country} compares" (S6, T9)

| Row | Data point | Sheet.column | Status |
|---|---|---|---|
| Country "65 (51 of 79)" | share + count per box | PC.n_* / n_indicators_compared | Page |
| **Subregion "Mashreq (3)"** | ISO list per subregion + which subregion the country is in | GC (`SUBREGIONS = {}`) | **Missing** |
| ESCWA region (13), World (139) | n_countries, pct_* | GC | OK |
| S6a caption | static | — | — |

## 9. Index-level (score-only notice, SO2–SO11)

II.score_only, score_reason, score_scale, n_score, n_indicators: **Empty** until `index_source_fields_SOM_course.csv` arrives. The code path exists.

---

# Code changes (cell 26 unless stated)

1. **DONE 1 Dec 2026: index structure + pillar.** Implemented in cells 25–27. The new ODT columns are `pillar`, `pillar_ID`, `pillar_order`, `parent_structure_ID` and `kpi_order`, plus a new sheet `Index structure`. It was tested on GII 2026 / Lebanon against the mock-up: 79/79 indicator paths, 30/30 tree nodes, 28/28 pillar headers. The two GII metadata files have identical structure. The original note follows.
   **Index structure + pillar (largest gap).** This one field feeds the tree (S1b), the S2a pillar headers and table grouping, the T7 Pillar column, T8, C10/C10a/C10b and S5.
   - Source: the UCE calculation metadata. Sheet `structure` has structure_ID, name, level (index / sub-index / pillar / sub_pillar), parent_structure_ID. Sheet `indicators` has KPI_ID, parent_structure_ID. The Batch 5 gate already locates this file (`gate.metadata_path`).
   - Add `load_structure(gate.metadata_path)`.
   - Add a new sheet `Index structure` (node rows + KPI rows, with publisher order).
   - Add `parent_structure_ID`, `pillar`, `pillar_order` to ODT in `build_indicator_table_v2` (l.169–214). `pillar` is the ancestor at level `pillar`; fall back to the first level below the index for indices with no pillar level.
   - Caveats:
     - The manifest metadata ID for GII 2026 resolves to `SUPERSEDED_28a_metadata_GII_2026.xlsx`. A newer `metadata_GII_2026.xlsx` sits next to it. Confirm which one is authoritative.
     - NOT_ESTABLISHED editions (IIAG_2024, IDI_2024) have no metadata row, so they have no structure.
2. **Index identity.** In `build_index_info` (l.257–264), add `index_short`, `edition` and `index_full_name`. There is no full-name table in the repo. The Drive folder name ("0007 GII - Global Innovation Index") or a small reference CSV are candidate sources.
3. **international_source.** Today it is a placeholder (l.201). No organisation field exists in the UCE clean files or the repo. Read it per KPI from the UCE source metadata, e.g. as a column in the same CSV as `source_type`, by extending `load_source_types` (l.69–80). Optionally write `sources_top3` / `sources_n_others` to II for F6.
4. **Subregions.** `SUBREGIONS = {}` (l.47). Two things are needed:
   - the ISO lists
   - a `subregion` column on PC, so the page knows which row to show for the country
   `country_classification_2026.csv` only has an Arab-region flag.
5. **Country display name.** Map ISO to the UN short name, plus a flag for "the", in `build_indicator_table_v2` / `build_counts_v2`. Today Country comes from the publisher file.
6. **Note N1–N4** (only if the page keeps the column; see decision 3). The inputs exist:
   - N1: identical latest values over consecutive years in `historical_kpi_data_long`
   - N2: `decimals_historical` < `decimals_index` (Batch 4 columns)
   - N3: |index − closest| ≤ 5%
   - N4: otherwise
   - Output columns: `note_code`, `note_year1`, `note_year2`, `note_value`
7. **Y3 averaging.** This would need `averaged_years`. The matching rule is out of scope (v4), so leave it empty and tell Nathalie Y3 won't trigger.
8. **Script parity.** `metadata_v1.5.py` writes v1 only (l.693). v2 exists only in the notebook.

Optional (page can derive): `years_older` per row (Y4), `pct_*` per country on PC (T9), structured year distribution.

# Open decisions

1. **Who supplies the structure?** Tech note §2.2 says the platform reads the UCE calculation metadata itself. Nathalie's 24 Nov email says the page reads only what you upload. Recommendation: carry it in the workbook (change 1), since it costs little.
2. **Source organisations.** Who delivers them, and when (UCE, with the source types?).
3. **Note column.** Decision of 24 Nov: no Note column. The mock-up and texts v5 (N1–N4) still show one. Confirm with Nathalie that the page drops it.
4. **Subregion lists** (Mashreq etc.). Still to be followed up.
