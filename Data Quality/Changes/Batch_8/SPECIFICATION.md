# Data Quality Profile — Batch 8 — Specification

Release 1.1, 30 November 2026. Applies to the Metadata Automation code after Batches 4 to 7. "v1.4" means your code as delivered on 26 November.

## 1. What this batch asks

Batch 4 gave the buckets A to E. This batch turns every country-indicator cell into one of the six categories of the page, with the reason of a B and the notes the page shows. It also changes recent years (section 3) and the matching (section 3b: one step more, a precision floor, and the year used), adds a check of each indicator's series to the review report (section 8), and counts the reference years of an indicator on a year of their own (section 3, `year_ref`). Two acceptance tests exercise the rules that the five editions do not contain: GII 2026 on real data (test 8) and a constructed edition, TEST 2026 (test 9) (section 10). The rule and the outputs to reproduce are fixed; how to write the code is yours to decide. If a point seems wrong or unclear on a real case, say so before coding it (section 9).

| # | Change | In v1.4 today |
|---|---|---|
| 1 | Input files from manifest `shared_manifest_2026-11-28b.csv`. | Manifest of Batch 4 (17a). |
| 2 | A recent year is no more than four years before the edition (section 3). | A-years start at the most common year(s). |
| 3 | New columns `match` (section 3b), `year_ref` (section 3), `page_category`, `b_reason`, `floor_year`, `recent_from`, `kpi_no_series`, `kpi_not_reconciled`, `declared`, `published_value`, `note_ids`. | Buckets A to G only. |
| 4 | An indicator with no usable series: `kpi_no_series`, `kpi_not_reconciled` (section 5). | No such case. |
| 5 | Declared estimates of the publisher (section 6). | Not read. |
| 6 | Note IDs per row, from the texts file (section 7). | One conclusion text per row. |
| 7 | A review report per KPI (section 8), with a check of each indicator's series. | Your file `B4_year_spread.xlsx`, by hand. |
| 8 | A figure cut to the decimals of the other counts as found, before the 1 % (section 3b). | Identical (rounding) or within 1 %. |
| 9 | Year used: the most recent year at which the figure is found, whatever the match (section 3b). | The most recent identical year; only if none, the most recent close year. |
| 10 | Precision floor: identical and truncated need two significant digits (section 3b). | No floor. |
| 11 | The reference years of an indicator (y1, y2, `a_years_from`) are counted on `year_ref`: the most recent identical or truncated year, else the most recent close year (section 3). | Counted on the year used. |

Not changed: identical, close and A1 of Batch 4, except that the decimals are read in positional notation, that close now comes after truncated, and the floor (section 3b); the factor of FII 2025 KPI 1332 (your code already applies it). The factor of LNOB 2025 KPI 3286 is withdrawn (section 2).

**A1 in EGDI 2024:** KPIs 271 and 274 (cap 120) and 280 (cap 100), as in Batch 4. Rule: the index value is on the cap (|v − cap| ≤ 10^−9 × max(1, |cap|)) and the country's most recent figure at the source (latest year of its series) is above the cap. An A1 record is category A, `match` = `cap`, and is left out of the year used, `year_ref` and the counts of section 3. In manifest 28b the raw file of EGDI 2024 holds the source value instead of the cap on the cells of 271 and 274 that the cap had replaced (rule EGDI-CAP-SOURCE-VALUE-2026-11-24; the scores do not change, the cap is applied in the calculation): 102 cells, which are now compared with the source like any other cell. A1 records: 8, against 109 on the files of manifest 28a: 271: 3 and 274: 3 (cells that still hold 120 while the country's latest figure at the source is above 120), and 280: 2 (Argentina and Saint Kitts and Nevis: index value 100, latest value at the source above 100). Code the rule as it stands: it applies wherever the index value is on the cap. Edge cases `a1`: Iceland 271, Austria 274, Argentina 280.

## 2. Inputs

- **Manifest** `shared_manifest_2026-11-28b.csv`, folder 0000 Cross-index, Drive `1RP63GYpQ1PTT7G7ONTgEqDwI4Se6w71F`, SHA-256 ae846e15177e63324c1925a181aa3b294d1c9f2319f201c250a5e452e0cea960. Against manifest 28a, two of the six real editions of this batch have new files (UCE package v45a):
  - EGDI 2024: raw file (cap cells, section 1) and provenance file;
  - SDG Index 2026: raw file and provenance file (no record of the expected table changes).
  The historical files are those of manifest 28a. Against the manifest of Batch 4, four historical files changed: EGDI 2024 (the checked file `1CaWpuc3zlsIgZGh48HIXeYCrceK5NIGf`, without the 2022 row of KPIs 280, 281, 282 that held the index's own values); GII 2026, WPS 2025, LNOB 2026: Clean copies written by us (no number differs from the files of Maria and Jeanette; error cells and texts such as ".." are empty).
- **Factors** (`config/factors.csv`): FII 2025 KPI 1332 × 100. The historical value is multiplied by the factor before matching; decimals are read on the product. **The factor of LNOB 2025 KPI 3286 (× 0.01) is withdrawn:** in manifest 28b the raw file of LNOB 2025 holds 3286 on the scale of the source (rule FIX-LNOB-2025-3286-SCALE-2026-11-23). Applied to the files of 28b, it would put 118 records wrongly in C. A factor belongs to a pair of files: when either file changes, check that the factor still holds.
- **Indicators not reconciled** (`config/kpi_not_reconciled.csv`): WPS 2025 1118, IIAG 2024 3051, and TEST 2026 9004 (constructed, test 9).
- **Provenance** of each index edition: the UCE file `provenance_<INDEX>_<YEAR>.xlsx`, manifest role `uce_output` (section 6).
- **Source types**: from Batch 6 and 7, unchanged.
- **Texts file** of the page: `Index_Data_Audit_page_texts_2026-11-28b.xlsx`, Drive `1YJetWF1sPa6BwO1cXvd4a9DCSW8eNRAw`, SHA-256 adbb47d73e6b90622e6fbec3c8116f3585167166d8a04eb13f8dc680b11b31d5. The IDs of section 7 are its IDs (unchanged from 27b).
- **Edition year** = the edition label of the manifest (2025 for WPS 2025/26, 2026 for GII 2026), not the publication date.
- **In this package** (`inputs/`): `manifest_28b_rows_Batch8.csv`, the rows of manifest 28b for the six real editions (HDI 2025, GHI 2025, SDG Index 2026, EGDI 2024, WPS 2025, GII 2026), column `local_path` left out (the manifest itself: Drive id and SHA-256 above); the texts file 28b; the source types (`source_types_Batch7_release1.0_expected_indicator_fields.csv`, column `source_type`, SHA-256 4fe92de3cbc1ec4424f3c6d0f056d1215355b4b19b2ef74b196cf00f2de448b5, the acceptance file of Batch 7 release 1.0); and `TEST_2026/`, the four files of the constructed edition (section 10). The raw, historical and provenance files of the real editions are named, with Drive id and SHA-256, in `acceptance/expected_inputs.csv`.

## 3. Change of rule: recent years (rules AB-RECENT-FLOOR-2026-11-26 and REFERENCE-YEAR-LADDER-2026-11-29)

Your analysis of 24–26 November showed that the start of the A-years can be old (2015 counted as recent in a 2026 edition). The rule now has a floor.

- `year_ref` (new column, REFERENCE-YEAR-LADDER-2026-11-29) of a matched record: the most recent year at which the pair is `identical` or `truncated`; if there is none, the most recent year at which it is `close`. It is the year used of Batch 4 with the matching of section 3b. It serves only to count the reference years of the indicator; the record keeps its own year used (section 3b) for its category. Empty where `year_used` is empty, and for A1 records.
- y1 = the `year_ref` most frequent among the matched records of the KPI (A1 records left out); y2 = the most frequent of the other years; empty when there is only one year. **Ties: the more recent year**, for y1 and for y2 (as in Batch 4): when two years share the top count, the more recent is y1 and the other is y2.
- `a_years_from` as in Batch 4: `min(y1, y2)` when |y1 − y2| = 1, otherwise y1.
- `floor_year` = edition year − 4.
- **A**: year used ≥ max(`a_years_from`, `floor_year`). A1 stays A.
- **B** otherwise, with `b_reason`:
  - `behind`: year used < `a_years_from` (older than for most countries);
  - `common_old`: `a_years_from` ≤ year used < `floor_year` (the year of most countries, but old).

Examples (expected tables):

| Index edition, KPI | y1 | a_years_from | floor | Country, year used | Result |
|---|---|---|---|---|---|
| SDG Index 2026, 1399 | 2015 | 2015 | 2022 | Somalia, 2015 | B, common_old (A in Batch 4) |
| SDG Index 2026, 1379 | 2021 | 2021 | 2022 | Somalia, 2021 | B, common_old |
| EGDI 2024, 272 | 2022 | 2022 | 2020 | Somalia, 2022 | A |
| SDG Index 2026, 1367 | 2023 | 2022 | 2022 | Somalia, 2009 | B, behind |

Why `year_ref`: counted on the year used, the reference years move when many countries whose figure is identical at one year are also within 1 % at the next. In IDI 2024 (not in this batch), KPI 44: counted on the year used, y1 = 2021, y2 = 2022, `a_years_from` = 2021, and the 9 countries identical in 2020 (the floor year) are B, behind. Counted on `year_ref`: y1 = 2021, y2 = 2020, `a_years_from` = 2020, and they are A. In this batch, on the files of manifest 28b: EGDI 2024 KPI 274, counted on the year used, would have y2 = 2023 and `a_years_from` = 2022, and its 19 records whose year used is 2021 would be B, behind; counted on `year_ref`, y2 = 2021, `a_years_from` = 2021, and they are A. `year_ref` changes `second_year` (y2) on 579 EGDI 2024 cells (KPIs 274, 281, 1941) and 181 WPS 2025 cells, and some columns of the review report (section 8); no other `a_years_from`, `recent_from` or category. `year_ref` differs from `year_used` on 76 EGDI 2024 records, 36 WPS 2025, 1 GHI 2025 and 7 GII 2026 (edge cases `year_ref_*` and `year_used_most_recent_found_*`).

## 3b. Change of rule: matching

Rules: MATCH-LADDER-2026-11-28, PRECISION-FLOOR-2SIG-2026-11-28, YEAR-USED-MOST-RECENT-FOUND-2026-11-28, WHOLE-NUMBERS-NO-TRUNCATION-2026-11-28, DECIMALS-PER-PAIR-CONFIRMED-2026-11-28.

For each country and indicator, the index value v is compared with the source figure h of each year of the country's series, as in Batch 4. d = the smaller of the numbers of decimals of v and h, each read on the number itself, as in Batch 4: round the value to 8 places as the number is stored (Python `round(float(x), 8)`, not the written decimal rounded half-up: the two differ at ties such as 2.674679995), then count its decimals in positional notation, trailing zeros not counted (56.0 has 0 decimals, 2.50 has 1), and cap the count at 6. Nothing is read over a row, a year or a series: only the two numbers of the pair (DECIMALS-PER-PAIR-CONFIRMED-2026-11-28). **Read the decimals on the number written in positional notation**: a very small value that Python prints as `4.6e-05` has 6 decimals (0.000046), not 5.

A pair is tested in this order; the first test that holds is its match type (new column `match`):

| Order | `match` | Test | Example |
|---|---|---|---|
| 1 | `identical` | floor met (below), and: d = 0: v = h exactly, comparing the two values rounded to 8 places (56.00000000000001 is identical to 56); d > 0: \|v − h\| ≤ 0.5 × 10^−d (as in Batch 4) | 26.27 against 26.3 |
| 2 | `truncated` (new) | only when the floor is met, v and h have different numbers of decimals, d > 0 and v ≠ 0. x = the figure with more decimals, y = the other: 0 ≤ (x − y) × sign(y) < 10^−d | EGDI 2024 KPI 274, Angola: 26.27 against 26.2 |
| 3 | `close` | not 1 or 2, v ≠ 0, \|v − h\| ≤ 0.01 × \|v\| (as in Batch 4) | 53.1 against 53.2 |
| — | none | none of the three | |

- **Precision floor** (PRECISION-FLOOR-2SIG-2026-11-28). An `identical` or `truncated` match needs d ≥ min(decimals of v, max(0, 1 − floor(log10 \|v\|))), with the capped decimals count of v and floor(log10 \|v\|) computed exactly (for example `Decimal.adjusted()`, not in floats): the coarser figure must show at least two significant digits of the index value, or all the digits the index value shows if it shows fewer. A pair below the floor is neither identical nor truncated; it can still be `close`. Examples: 2.53 against 2.5: two significant digits need one decimal, 2.5 has one, identical. 0.9 against 0.9: identical (the index value shows one digit). GII 2026 KPI 196, Iran, 0.1375 against 0.1 (2020): 0.1 shows one significant digit, so not identical; not within 1 %; not found. The floor does not apply to v = 0. It changes no record of the five editions of this batch; in GII 2026 it changes four (KPI 196 Bangladesh, Iran, Oman; KPI 194 Lebanon).
- **Floating point.** Compute the tests in exact decimals on the numbers rounded as for the decimals count: `Decimal(repr(round(float(x), 8)))`. This reads each number the same way for its decimals and for the tests (DECIMALS-PER-PAIR-CONFIRMED-2026-11-28). Do not convert the stored float directly: EGDI 2024, Lebanon, KPI 272, index value 90.05 against a source figure stored as 90.10000000000001 is `identical` (90.1, one decimal, |90.05 − 90.1| = 0.05 ≤ 0.05), but `Decimal(str(x))` would read 90.10000000000001 and give `close`. A tolerance of 1e-9 × 10^−d on the identical and truncated comparisons, and of 1e-9 × \|v\| on the close comparison, gives the same results on the five editions. Coded literally in floats, the tests go wrong at their limits: 10.4 − 10.3 gives 0.0999999…, below 0.1, so a pair with equal decimals one unit apart would come out truncated. That is why the truncation test is only made when the decimals differ: with equal decimals it can never hold exactly. This includes two figures that both reach the 6-decimal cap: they are not tested for truncation and fall to the 1 % test (`close` if within 1 %) (CAP-NO-TRUNCATION-2026-11-29). In GII 2026, read as this section says (exact decimals), this decides three records: Costa Rica 193, Mexico and the United States 129 are `close`, not `truncated` (same year, same category). Estonia 129 (27.01929192 against 27.01929092, exactly 10^−6 apart) is `close` in any case, since 10^−6 is not below 10^−6; but a truncation test coded in floats without this condition calls it truncated. The four are edge cases `gii_equal_decimals_not_truncated`. In TEST 2026: case `test9_cap_6_decimals_not_truncated` (0.12345678 against 0.123456).
- **Negative values** are cut toward zero: −3.47 against −3.4 is `truncated`.
- **Whole numbers** (d = 0) never get a truncation test (`TRUNCATE_WHOLE = False`, final: WHOLE-NUMBERS-NO-TRUNCATION-2026-11-28). They are identical only when exactly equal, and can still be `close`. A source figure 0 has 0 decimals, so a source 0 never matches a small index value as identical or truncated.
- **Index value 0** is found only if the source gives 0.
- **Year used** (YEAR-USED-MOST-RECENT-FOUND-2026-11-28): the most recent year at which the pair is `identical`, `truncated` or `close`, whatever the kind of match. The `match` of the row is the type at that year; if a year has several rows, the best type of that year (identical, then truncated, then close). Example: EGDI 2024, Jordan, KPI 271: 67.57 is identical to 67.6 in 2006 and within 1 % of 67.5457 in 2023; the year used is 2023, `close`, and the record is A (it was B, behind, under Batch 4 release 1.2). WPS 2025 KPI 1120: 34 records identical at an old year and within 1 % in 2023 become A.
- **Values of the row:** `match` is `cap` for the A1 records, `none` when no year matches, `no index value` when the cell has no index value (also for a KPI of section 5), `not compared` for a cell of a KPI of section 5 that has an index value.
- The y1, y2 and `a_years_from` of section 3 are computed on `year_ref`, not on the year used (REFERENCE-YEAR-LADDER-2026-11-29, section 3).

Effect on the five editions of this batch, on the files of manifest 28a, against the matching of Batch 4 release 1.2 (with the recent-year rule of section 3 applied in both; on 28b, EGDI 2024 changes further as section 1 says):
- EGDI 2024: 56 records change match (46 identical → close at a more recent year, 8 close → truncated, 1 identical → truncated, 1 none → truncated); 48 change year used; 10 change category: South Sudan 274 C → A (6.97 against 6.9 in 2022, truncated), and 9 B → A (KPI 271 Azerbaijan, Jordan; 280 France, Latvia, Serbia; 281 Australia, El Salvador, Lithuania, Seychelles). `a_years_from` moves on no KPI.
- WPS 2025: 36 records change year used (identical → close); 34 B → A, all on KPI 1120.
- GHI 2025: 1 record changes year used (Papua New Guinea 3231), no category change.
- HDI 2025, SDG Index 2026: no change.
- Precision floor: no record of the five editions; in GII 2026 it changes the category of four records (section 3b, edge cases `gii_precision_floor`), and also the `year_ref` of KPI 196 Cabo Verde and Russia and the `second_year` of KPI 194 (none → 2019), with no other category or `a_years_from` change.
Five records of these changes are in `edge_cases.csv` (cases `truncated_*` and `year_used_most_recent_found_*`).

## 4. The six categories (`page_category`)

| Code | Category | Rule |
|---|---|---|
| A | Accurate and timely | bucket A (A1 included), after section 3 |
| B | Provide more recent data | bucket B, after section 3 |
| C | Check the figure used | index value, no match, and the country's latest year at the source ≥ `recent_from` |
| D | Replace the estimates | index value, no match, and the latest year at the source < `recent_from`, or no figure at the source; and every declared estimate (section 6) |
| F | Follow up on unused figures | no index value, at least one figure at the source |
| G | Produce the data | no index value, no figure at the source |
| NA | not counted | the publisher declares the cell not applicable (section 6) |

- `recent_from` = max(`a_years_from`, `floor_year`). When no country of the KPI is matched, `a_years_from` stays empty in the output, and `recent_from` uses in its place the latest year at the source that most countries of the KPI share (tie: the more recent): the countries counted are all the countries of the raw file, with or without an index value, that have at least one figure in the KPI's historical series, each with the latest year of its series. For the KPIs of section 5, `recent_from` is not used and not tested.
- Buckets C, D and E stay as they are in your outputs, except where the new matching finds a match (EGDI 2024, South Sudan 274). In the expected tables, the column `bucket_batch4` is the bucket computed with the matching of section 3b, before the floor of section 3, by the rules of Batch 4: A1 → A; matched: A if year used ≥ `a_years_from`, else B; no match: E when the country has no figure in the KPI's historical series, D when it has at most 5 years with a figure and these are fewer than 50 % (strictly; share rounded to 2 decimals) of the distinct years of the KPI in the historical file, else C; no index value: F or G. The category of a cell without match follows the test above, not the bucket. `bucket_batch4` is given for information and is not tested.
- A short series is a note (section 7), not a category: the country has **at least one and at most 5 years** with a figure at the source, and these are fewer than half (strictly) of the distinct years at which at least one country of the KPI has a figure in the historical file. A country with no figure is not a short series.
- **Every cell of the raw file is a row**, with or without an index value.

## 5. Indicators without a usable series

- `kpi_no_series` = yes when the KPI has no row in the historical file.
- `kpi_not_reconciled` = yes when (index_id, edition, KPI) is in `config/kpi_not_reconciled.csv`.
- For both: category C when the cell has an index value, G when it has none (NA if the cell is declared not applicable, section 6); no year used and no `year_ref`, `match` as in section 3b (`not compared` or `no index value`), empty `b_reason`. For these KPIs the columns `most_frequent_year`, `second_year`, `a_years_from`, `recent_from` and `bucket_batch4` of the expected tables are not tested: you may leave them empty.
- The 1 % tolerance counts as found on every indicator. The rule "close, not equal" announced in our email of 26 November is withdrawn (27 November): nothing to code for it.

## 6. Publisher's declarations (UCE provenance)

Sheet `provenance`, rows with `table` = KPI. Column `declared` takes one of four values, tested in this order: `not_applicable`, `estimate`, `calculation_value`, or empty.
- **not applicable**: provenance code `not_applicable` at the raw or score stage, or override value "n/a" at the raw or score stage → `declared` = not_applicable (with or without an index value); when the cell has no index value, `page_category` NA, not counted. Since it is tested first, a cell that is both not applicable and a calculation value with a published value is `declared` = not_applicable: the calculation value is not used, the published value is compared, and `published_value` is empty (TEST 2026, Algeria 9001; the same cell without the declaration of not applicable is Argentina 9001).
- **Order with the other rules** (no case in the data): on a KPI of section 5, the category is that of section 5 (C or G) even for a declared estimate, except that a cell declared not applicable and without an index value is NA; the cap test of A1 is made on the compared value (the calculation value where it applies).
- **declared estimate**: provenance code `publisher_imputed`, `publisher_estimate`, `group_mean` or `group_mean_raw` at the raw stage on an empty received value, or `group_mean` at the score stage on an empty received value → `declared` = estimate, `page_category` D. D takes precedence over F: these cells have no published value.
- **calculation value**: provenance code `publisher_imputed` or `publisher_calculation_value` at the raw stage on a cell that has a published value (received value not empty); the calculation value is the column `effective_value` of that raw-stage row (not `override_value`, which can be empty, as in TEST 2026 Argentina 9001) → `declared` = calculation_value, on every such cell, whether or not the compared value changes (EGDI 2024: 935 cells, of which 12 have a `published_value`). In EGDI 2024 (UCE rule EGDI_R02) these are the inputs that the UCE back-solved from the published z-scores, i.e. the values the publisher must have used to compute its scores. When the published value differs from the calculation value by more than half a unit of the published value's last decimal (decimals counted as in section 3b; 0.5 when it is a whole number, zero included) **and** by more than 0.1 % of the published value, the calculation value is compared (column `index_value`) and the published one is kept in `published_value`; otherwise the published value is compared. EGDI 2024 has 12 such cells (e.g. Cyprus 1940: 0.6111 compared, 0.5556 published).

## 7. Note IDs (`note_ids`)

IDs of the texts file, separated by ";":

| ID | When |
|---|---|
| Y11 | `b_reason` = common_old |
| X6a | `kpi_no_series` = yes and an index value |
| X6b | `kpi_no_series` = yes and no index value |
| X6c | `kpi_not_reconciled` = yes |
| X1 | short series at the source, more than one year |
| X2 | short series, one year only |
| SO1 | source type `published_score_only` |

The page-level texts (C, E, ST, Y10 and others) are assembled by the page; they come in a later batch with the page files.

## 8. Review report per KPI (sheet `KPI_review`)

One row per index edition and KPI that has at least one matched country (records in A or B with a `year_ref`; A1 records and the KPIs of section 5 are left out), or that has a series for the check below. The year columns are counted on `year_ref` (section 3), and they and F1 to F3 are empty for a KPI without matched countries: `countries_matched`, `y1`, `y1_pct`, `y2`, `y2_pct` (ties: the more recent year, as in section 3; shares in per cent rounded to one decimal, F1 and F2 tested on the unrounded shares), `a_years_from`, `floor_year`, `threshold` = max of the two, `best_two_year_pct` = the largest share of matched countries whose `year_ref` is y or y + 1, over the years y from the first to the last `year_ref` (tie between two values of y: the earlier y), `best_two_year_span` = "y-(y+1)", and three flags `F1`, `F2`, `F3`:
- **F1** low two-year coverage: the best two consecutive years hold 50 % of the matched countries or less;
- **F2** non-consecutive top years: |y1 − y2| > 1 and y2 holds 10 % or more;
- **F3** most common year old: y1 < `floor_year`.

F1 and F2 are your two tests of 26 November.

**Check of each indicator's series (rule KPI-COHERENCE-CHECK-2026-11-28).** For every KPI of the edition, including the KPIs of section 5 that have a series (for them the ladder of section 3b is run on their pairs for this check only, although their rows are `not compared`). The index value is the one compared in section 6 (the calculation value where it applies), and the historical value is taken after the factor of section 2:
- `coherence_countries_compared`: countries with an index value and at least one figure in the KPI's historical series, the A1 records left out;
- `coherence_countries_equal`: of these, the countries whose index value is `identical` or `truncated` (not `close`) at any year of their series;
- `coherence_share_equal_pct`, rounded to one decimal;
- **F4**: fewer than half of the countries compared are equal (on the unrounded share);
- `situation`: `2` when the KPI is in `config/kpi_not_reconciled.csv` (established mismatch, section 5), else `1` when F4 (a doubt about the series as a whole), else empty;
- `coherence_examples`: up to three countries found only within 1 %, each with the most recent year found within 1 % and both figures. For information: the choice and order of the three are not tested.

Situation 1 changes nothing in the categories, the year used or the notes: the countries keep the result of the country-by-country matching. It is listed for review; we ask the data team which release of the series the index used.

The flags decide nothing; a person reads the report at each run. `acceptance/expected_kpi_review.csv` holds our values for the seven index editions: 220 rows (the five editions 137, GII 2026 79, TEST 2026 4). Five editions: F1 11, F2 6, F3 12, F4 8; GII 2026: F1 1, F2 3, F3 0, F4 3; TEST 2026: none. Situation 1: EGDI 2024 271, 274, 280, 281, 282, WPS 2025 1123, 1580, GII 2026 119, 151, 1245; situation 2: WPS 2025 1118, TEST 2026 9004. On manifest 28b, EGDI 2024 271 and 274 are counted on more countries (the cap cells of section 1 are now compared): 271 146 matched countries, 87 of 190 equal; 274 127 matched, 47 of 190 equal; both stay situation 1.

## 9. Your critical review

Please add to your delivery a short section "Critical review": anything in this specification, in the rules or in our expected tables that you find wrong, unclear or questionable, with the case. We answer each point. Your analysis of 26 November changed the rule of section 3; this is the kind of reading we need.

## 10. Acceptance

| Test | File | Records | A | B (behind / common_old) | C | F | D | G | NA |
|---|---|---|---|---|---|---|---|---|---|
| 0. Inputs | `expected_inputs.csv` | | | | | | | | |
| 1. HDI 2025 | `expected_HDI_2025.csv` | 772 | 772 | 0 | 0 | 0 | 0 | 0 | 0 |
| 2. GHI 2025 | `expected_GHI_2025.csv` | 492 | 381 | 35 (35 / 0) | 14 | 0 | 62 | 0 | 0 |
| 3. SDG Index 2026 | `expected_SDI_2026.csv` | 17,069 | 12,528 | 2,614 (1,434 / 1,180) | 7 | 0 | 719 | 1,201 | 0 |
| 4. EGDI 2024 | `expected_EGDI_2024.csv` | 2,895 | 2,012 | 365 (306 / 59) | 302 | 0 | 216 | 0 | 0 |
| 5. WPS 2025 | `expected_WPS_2025.csv` | 2,353 | 1,658 | 142 (44 / 98) | 252 | 0 | 301 | 0 | 0 |
| 6. Edge cases | `edge_cases.csv` | 92 rows, each with its case | | | | | | | |
| 7. Review report | `expected_kpi_review.csv` | 220 rows | | | | | | | |
| **8. GII 2026 (required)** | `expected_GII_2026.csv` | 10,981 | 8,914 | 629 (629 / 0) | 203 | 360 | 35 | 840 | 0 |
| **9. TEST 2026, constructed (required)** | `expected_TEST_2026.csv` | 50 | 15 | 0 | 18 | 4 | 5 | 7 | 1 |

Test 5 runs only if your gate lets WPS 2025 through with KPI 1118 treated as not reconciled (section 5).

**Tests 8 and 9 exercise rules that the five editions do not contain. Please run them and send the outputs; the batch is accepted only when they pass.**
- **Test 8, GII 2026, real data:** category F (360 records), the precision floor (4 records), 295 negative index values (none truncated), and two figures at the 6-decimal cap (4 records). Its inputs are in manifest 28b like the others. Our gate v1.5b, which you received with Batch 3, lets GII 2026 through on the files of 28b (PASS).
- **Test 9, TEST 2026, constructed:** not an index. Ten real country codes, five indicators 9001 to 9005, figures made up so that each rule has at least one cell: not applicable without and with an index value; not applicable together with a calculation value; the four estimate codes at the raw stage and `group_mean` at the score stage (D, before F); a calculation value that differs from the published value; identical at exactly half a unit; truncated; close at exactly 1 %; just beyond 1 %; the precision floor exactly met and missed by one decimal; two figures at the 6-decimal cap; a negative value truncated and one not truncated; zero against zero; a KPI with no row in the historical file (X6a, X6b); a not-reconciled KPI with short series (X6c with X2 and X1); F and G. The four files are in `inputs/TEST_2026/`, in the formats of the real editions: raw file, historical file, provenance file and metadata file. Treat them as index edition `TEST`, edition 2026, with the roles `raw_input`, `historical_data`, `uce_output` (provenance) and `metadata`; if your gate needs manifest rows, write them for these four files. Each constructed cell is a row of `edge_cases.csv` (cases `test9_*`), and `expected_TEST_2026.csv` holds the whole edition.

First run, from `acceptance/`, `python test_check_outputs_NA.py`: it checks that `check_outputs.py` reports an empty category where NA is expected (it must print TEST PASSED). Then run, once per index edition:
```
python check_outputs.py Metadata_Automation_index_<n>_<date>.xlsx expected_<INDEX>_<YEAR>.csv
```
It compares `match`, `page_category`, `b_reason`, `kpi_not_reconciled`, `kpi_no_series`, `note_ids`, `declared`, `floor_year`, `recent_from` (not for the KPIs of section 5), `published_value` (to 10^−9), the year used and `year_ref` on every cell (a year where none is expected is a difference), and reports any (KPI, ISO) written twice. Both files are read as text (`keep_default_na=False`): the category NA is compared as text, and an empty cell must be left empty, not written "nan" or "None". **Not tested** (for information, and to help you find a difference): `index_value`, `a1_cap_adjusted`, `most_frequent_year`, `second_year`, `a_years_from`, `latest_year_at_source`, `years_at_source`, `short_series`, `bucket_batch4`, `source_type`, `score_only_note`. `a_years_from` and `short_series` are tested through the categories, `b_reason` and the notes they decide.

**Rules covered by tests 8 and 9 and not by the five editions:** category F; category NA; `declared` = not_applicable with and without an index value, and with a calculation value; the four estimate codes at the raw stage and `group_mean` at the score stage; `kpi_no_series` (X6a, X6b); a not-reconciled KPI with short series; the precision floor; a negative value truncated and one not; two figures at the 6-decimal cap; the limits of the identical and close tests. **Still not covered:** a declaration of not applicable by an override value "n/a" (the provenance code is covered); an A1 cap other than those of EGDI 2024. Please code them from the rule.

The batch is accepted when the seven comparisons print `RESULT: PASS`, or when every remaining difference is explained and agreed.

The expected tables were computed with our own code from the files of the manifest (and, for TEST 2026, from the four files of the package), and checked by separate recomputations from this rule text.
