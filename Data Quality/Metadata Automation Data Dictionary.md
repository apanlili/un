# Metadata Automation Data Dictionary

This document contains definitions for the data fields contained within the metadata automation files produced, named ‘Metadata_Automation_{index_name}_{date}.xlsx’ (‘Metadata_Automation_{index_name}.xlsx’ with --no-date).

Version: Metadata Automation v1.9 (DQP Batch 9, release 1.1 of 8 Dec 2026). Updated 10 Dec 2026.

The workbook has these sheets, in this order: Metadata_automated, KPI Data Summary, KPI_review, Summary Stats, Summary Stats by KPI, Summary Stats by Country, Country code audit, Country Profile Coverage, Raw Data Long format, Outliers data, outliers, Gate Provenance (manifest runs only), Run Info.

Rows cover all countries of the files, or only the 22 ESCWA members when run with --escwa-only. Countries blocked by the gate, and from v1.9 countries the publisher declares the index does not cover, have no row in any sheet.

## Metadata_automated Sheet

Description: One row per country and KPI of the index's raw (simulator) file. Bucket columns are 0/1. “Comparison factor” means the factor of factors.csv applied to the historical figure when it is compared with the index value (e.g. FII 2025, KPI 1332 ×100); stored values are not changed.

### Main fields

- **`Country`**
- **`ISO`** - ISO 3166 alpha-3 code. Alias codes (e.g. KSV, PES) are changed to the standard code unless --no-iso-fix is used
- **`Series Name`**
- **`KPI ID`**
- **`source_type`** - Source type of the KPI, from the index's source metadata file. Empty when not set (it never defaults to hard_data). Changes no bucket or count
- **`data_report`** - Data value in simulator file (the index value). Where the publisher declares a calculation value that differs from the published value, this is the calculation value and the published value is in published_value

### Data fields

- **`total_rows`** - Total row count in historical file for Country/KPI combination
- **`nonnull_rows`** - Total non-null rows in historical file for Country/KPI combination
- **`nonnull_pct`** - Percentage (0-100) of non-null rows in historical file (nonnull_rows/total_rows × 100)
- **`latest_year_nonnull`** - Latest year with a non-null value in the historical file for Country/KPI combination
- **`uce_floor`** - Official lower bound (floor) of the KPI, from the UCE bounds extract for the index edition. Empty when the KPI has none. Replaces possible_floor and floor_count, which are no longer written
- **`uce_cap`** - Official upper bound (cap) of the KPI, from the UCE bounds extract. Empty when the KPI has none. Replaces possible_cap, cap_count and cap_present, which are no longer written
- **`max_kpi_value_hist`** - Max value of the KPI across countries in the most recent year of the historical file
- **`n_unique_categorical_simulator`** - Count of possible categorical (boolean included) value if detected in simulator data
- **`unique_categorical_values_simulator`** - List of the categorical values (Ex. {0, 1, 2} )
- **`most_recent_year`** - Most recent year available in the historical data that is nonnull for Country/KPI combination
- **`most_recent_data`** - Most recent data available in the historical data that is nonnull for Country/KPI combination (stored value, before any comparison factor)
- **`year_inferred`** - Year used: the most recent year of the country's series whose figure matches the index value (identical, truncated or close; see match). Empty when there is no match, and for A1 records, which have no year used
- **`data_inferred`** - Historical figure at the year used (for A1 records, the index value)
- **`year_difference_inferred`** - Difference between recent and inferred years (most_recent_year - year_inferred if both available)
- **`value_difference_inferred`** - Absolute difference between the index value and the historical figure at the year used, after any comparison factor (0 for A1)
- **`value_difference_ratio_inferred`** - value_difference_inferred / |data_report|, as a ratio (e.g. 0.0061). Formerly value_difference_percentage_inferred
- **`value_difference_pct_inferred`** - The same as a percentage, 0-100 (ratio × 100, 2 decimals; e.g. 0.61)

### Buckets and Totals (0:False, 1:True)

A record is A when its year used is at or after the later of a_years_from and floor_year, and B otherwise (see b_reason). Exact = identical or truncated match; approx = close match (within 1%).

- **`A_exact`** - A record with an identical or truncated match
- **`A_approx`** - A record with a close match
- **`A_total`** - A_exact + A_approx, should not exceed 1
- **`A1_cap_adjusted_match`** - Cap adjusted match: the index value sits on the official UCE cap (floor) and the most recent historical figure, after any comparison factor, is above it (below it). Only for KPIs with uce_a1_eligible = 1. A1 takes precedence over a match, is not counted in the reference years and has no year used
- **`B_exact`** - B record with an identical or truncated match
- **`B_approx`** - B record with a close match
- **`B_total`** - B_exact + B_approx, should not exceed 1
- **`A_B_match_total`** - A_total + B_total
- **`A_A1_B_match_total`** - All matches (A_total + A1_cap_adjusted_match + B_total)
- **`C_data_available_no_match`** - Historical data and index value available, but no A, A1 or B match and not D
- **`D_possible_impute`** - No A, A1 or B match, historical data available but sparse (at most 5 non-null years and nonnull_pct below 50), index value available
- **`E_no_historical_data`** - Index value available, no historical data for this Country/KPI
- **`F_no_report_data`** - Historical data available, no index value
- **`G_no_historical_and_report_data`** - Neither historical data nor index value
- **`total_buckets`** - Total of A, A1, B, C, D, E, F, G buckets. Should be 1; for overlap detection and data quality purposes

Note: C to G are the Batch 4 buckets on the new matching. They are not the same as page_category C, D, F, G.

### Outliers and UCE bounds

- **`outlier_detected`** - 1 when the historical figure at the year used is flagged as an outlier of the country's series (at least 3 of the 4 detection methods). ESCWA members and non-categorical KPIs only; empty otherwise
- **`uce_semantics`** - How the UCE bound is applied (e.g. RAW_PRETRANSFORM_CLIP, RAW_TRUNCATE, SCORE_*); several values joined with “/”
- **`uce_a1_eligible`** - 1 when the bound applies to the raw value (RAW_PRETRANSFORM_CLIP or RAW_TRUNCATE) and the KPI is on the reviewed A1 list for the edition; only these KPIs can be A1
- **`uce_beyond_bound`** - 1 when the most recent historical figure is above the UCE cap or below the UCE floor, whatever the semantics. Information only
- **`A1_overrode_A_B`** - 1 when an A1 record also had a match, which A1 replaced

### Matching details

- **`match_type`** - Same as match (kept for earlier versions)
- **`decimals_index`** - Number of decimals of the index value (capped at 6). Matched records only
- **`decimals_historical`** - Number of decimals of the historical figure compared (after any comparison factor). Matched records only
- **`a_years_from`** - Start of the KPI's reference years: the most common year_ref among the matched countries (y1); when the second most common (second_year) is the year next to it, the earlier of the two
- **`later_value_in_source`** - True when the source has a figure for a year after the year used; matched records only (A1 included), empty otherwise. Batch 4 column; see also later_at_source
- **`years_behind`** - a_years_from - year used, on B records
- **`published_value`** - Published index value, when the publisher's calculation value replaced it in data_report; empty otherwise
- **`declared`** - Publisher's declaration, from the provenance file of the index edition: not_applicable, estimate or calculation_value; empty when none. From v1.9, group_mean or publisher_imputed at the score stage on an empty raw value is an estimate
- **`match`** - Result of comparing the index value with each year of the country's series, first test that holds: identical (same after rounding to the decimals of the coarser figure), truncated (one figure is the other cut to fewer decimals), close (within 1%). Other values: cap (A1), none, no index value, not compared (KPI without a usable series)
- **`year_ref`** - Most recent year with an identical or truncated match, else the most recent close year. Used to count the KPI's reference years
- **`second_year`** - Second most common year_ref of the KPI among the matched countries (ties: the more recent year)
- **`floor_year`** - Edition year - 4
- **`recent_from`** - Year from which a source figure counts as recent: the later of a_years_from and floor_year. When no country is matched, a_years_from is replaced by the latest year at the source shared by most countries
- **`years_at_source`** - Number of years with a figure in the country's series (= nonnull_rows)
- **`short_series`** - True when the country's series has 1 to 5 years with a figure and fewer than half of the years the KPI has at the source
- **`bucket_batch4`** - Batch 4 bucket (A, B, C, D, E, F, G) on the new matching, before the floor year. Information only
- **`page_category`** - Category shown on the country page: A (recent match), B (older match), C (no match; the source has a recent figure; also a KPI without a usable series that has an index value), D (no match and the source figure is old or missing; also every declared estimate), F (no index value, figures at the source), G (neither), NA (declared not applicable, not counted)
- **`b_reason`** - Why a record is B: behind (year used older than a_years_from) or common_old (the year of most countries, but before floor_year)
- **`kpi_no_series`** - yes when the KPI has no row in the historical file
- **`kpi_not_reconciled`** - yes when the KPI is listed in kpi_not_reconciled.csv for the edition (not compared)
- **`note_ids`** - Notes, separated by “;”: Y11 (B, common_old), X6a (no series, index value), X6b (no series, no index value), X6c (KPI not reconciled), X1 (short series of more than one year), X2 (short series of one year), SO1 (source type published_score_only)

### Carried-forward values and the country's series (new in v1.9)

Figures of the series are taken after any comparison factor. These columns change no category or count.

- **`carried_forward`** - yes when carried_since is filled, empty otherwise
- **`carried_since`** - For an A or B record with a year used (not A1): the earliest year from which the country's series holds the same figure as in the year used, without a gap (figures compared at 15 significant digits). Empty when the figure of the year before is different or missing
- **`first_year_at_source`** - First year with a figure in the country's series
- **`latest_value_at_source`** - Figure of the latest year of the country's series
- **`closest_value_at_source`** - Figure of the country's series nearest to the index value (differences rounded to 10 decimals; on a tie the more recent year). Every record with an index value and a series, A1 and KPIs not reconciled included
- **`closest_year_at_source`** - Year of closest_value_at_source
- **`later_at_source`** - yes when an A or B record (not A1) with a year used has a figure at the source for a later year, empty otherwise

## KPI Data Summary Sheet (All Countries)

Description: Contains summary info by KPI for all countries (ESCWA members only with --escwa-only)

### Main fields

- **`KPI ID`**
- **`Series Name`**
- **`n_unique_categorical_simulator`** - Count of possible categorical (boolean included) value if detected
- **`unique_categorical_values_simulator`** - List of the categorical values (Ex. {0, 1, 2} )
- **`uce_floor`** - Official UCE floor of the KPI (replaces possible_floor and floor_count)
- **`uce_cap`** - Official UCE cap of the KPI (replaces possible_cap and cap_count)
- **`max_kpi_value_hist`** - Max value of kpi based on most recent year of data

### Totals

- **`n_datapoints`** - Number of datapoints per KPI
- **`A_exact_sum`** - Sum of A_exact in metadata
- **`A_approx_sum`** - Sum of A_approx in metadata
- **`A1_cap_adj_sum`** - Sum of A1_cap_adjusted_match in metadata
- **`B_exact_sum`** - Sum of B_exact in metadata
- **`B_approx_sum`** - Sum of B_approx in metadata
- **`total_sum`** - Sum of A, A cap adjusted and B matches (A_A1_B_match_total in metadata)
- **`A_sum`** - A_exact_sum + A_approx_sum + A1_cap_adj_sum
- **`B_sum`** - B_exact_sum + B_approx_sum
- **`exact_sum`** - A_exact_sum + A1_cap_adj_sum + B_exact_sum (Consider cap adjusted matches exact matches after adjustment)
- **`approx_sum`** - A_approx_sum + B_approx_sum

Percentages are 0-100, 1 decimal, over n_datapoints:

- **`pct_A`** - Percent of A and A1 matches (A_sum / n_datapoints)
- **`pct_A1_cap_adj`** - A1_cap_adj_sum / n_datapoints
- **`pct_B`** - B_sum / n_datapoints
- **`pct_exact`** - exact_sum / n_datapoints
- **`pct_approx`** - approx_sum / n_datapoints
- **`pct_matched`** - Percent of records that were matched within the A, A1, and B buckets (total_sum / n_datapoints)

### Year based fields

Counted on year_ref of the A and B records only (A1 and unmatched records are not counted).

- **`year_min`** - Minimum year_ref for this KPI
- **`year_max`** - Maximum year_ref for this KPI
- **`year_range`** - Range of years from min to max
- **`year_median`** - Median of year_ref for this KPI
- **`most_common_year`** - Most frequent year_ref for this KPI (y1; ties: the more recent year)
- **`most_common_year_pct`** - Percentage of matched countries on most_common_year
- **`n_distinct_years`** - Count of unique years observed for this KPI
- **`year_distribution`** - Percent distribution of how often a year is observed in this KPI {year : pct}, descending order
- **`year_distribution_formatted`** - readable format of year_distribution
- **`second_year`** - Second most frequent year_ref (y2; ties: the more recent year)
- **`second_year_pct`** - Percentage of matched countries on second_year
- **`a_years_from`** - Start of the reference years: most_common_year, or the earlier of most_common_year and second_year when they are next to each other
- **`n_countries_matched`** - Number of A and B records (countries) counted

## KPI_review Sheet

Description: One row per KPI that has a series in the historical file, to read at each run. The flags decide nothing. Reference-year columns are empty when no country is matched.

- **`index_id`** - Index ID
- **`edition`** - Edition year
- **`KPI`** - KPI ID
- **`countries_matched`** - Number of countries with a year_ref
- **`y1`** - Most common year_ref
- **`y1_pct`** - Percentage of countries_matched on y1
- **`y2`** - Second most common year_ref
- **`y2_pct`** - Percentage of countries_matched on y2
- **`a_years_from`** - Start of the reference years (see Metadata_automated)
- **`floor_year`** - Edition year - 4
- **`threshold`** - The later of a_years_from and floor_year: a year used from this year on is A
- **`best_two_year_pct`** - Largest percentage of countries_matched on two consecutive years
- **`best_two_year_span`** - The two years of best_two_year_pct (e.g. 2024-2025)
- **`F1`** - Low two-year coverage: best_two_year_pct is 50 or less
- **`F2`** - y1 and y2 are not consecutive years and y2 holds at least 10% of countries_matched
- **`F3`** - Most common year is old: y1 is before floor_year
- **`coherence_countries_compared`** - Countries with an index value and a source figure for this KPI (A1 records left out)
- **`coherence_countries_equal`** - Countries with an identical or truncated match at some year
- **`coherence_share_equal_pct`** - coherence_countries_equal / coherence_countries_compared × 100
- **`F4`** - Fewer than half of the countries compared are equal to the source
- **`situation`** - 1: F4 on a KPI that is compared; 2: KPI listed in kpi_not_reconciled.csv; empty otherwise
- **`coherence_examples`** - Up to three countries with only a close match: country, year, index value and source figure

## ‘Summary Stats’, ‘Summary Stats by KPI’, ‘Summary Stats by Country’ Sheets

Description: The above sheets contain summary counts and percentages of the identified buckets, for all countries (ESCWA members only with --escwa-only)

Buckets - [A_total, A1_cap_adjusted_match, B_total, C_data_available_no_match, D_possible_impute, E_no_historical_data, F_no_report_data, G_no_historical_and_report_data]

- **‘Summary Stats’ Sheet** - Overall count and percentage for each bucket (Category, Count, Percentage), with a Total row
- **‘Summary Stats by KPI’ Sheet** - Per KPI count for each bucket, Total, and `<bucket>_pct` (0-100, 2 decimals, of Total)
- **‘Summary Stats by Country’ Sheet** - Per Country count for each bucket, Total, and `<bucket>_pct` (0-100, 2 decimals, of Total)

## Country code audit Sheet

Description: One row per country code found in the simulator and/or historical file

- **`ISO`** - Country code as found in the files
- **`Country`** - Country name
- **`in_simulator`** - True when the code is in the simulator (raw) file
- **`in_historical`** - True when the code is in the historical file
- **`presence_status`** - BOTH, SIMULATOR_ONLY or HISTORICAL_ONLY
- **`canonical_iso_status`** - VALID (a standard code), ALIAS (a publisher alias or old code of a standard code), UNKNOWN, or NOT_CHECKED (no country reference used)
- **`canonical_code`** - Standard code of the country (e.g. KSV → XKX, PES → PSE)
- **`presence_after_mapping`** - presence_status of the standard code once aliases are mapped
- **`iso_corrected`** - True when the code was changed to the standard code in the data

## Country Profile Coverage Sheet

Description: One row per requested country (default: the 22 ESCWA members), plus every country blocked by the gate

- **`ISO`**
- **`Country`**
- **`profile_status`** - AVAILABLE (the country has data for a profile), NOT_COVERED_BY_INDEX_EDITION, or BLOCKED_BY_GATE
- **`reason`** - The gate's reason for a blocked country. From v1.9, a country the publisher declares the index does not cover has “not covered by the index edition (the publisher declares the index not applicable)”. Empty otherwise

## Raw Data Long format Sheet

Description: Raw historical KPI data for reference purposes, one row per KPI, country and year (all countries, or ESCWA members only with --escwa-only)

- **`KPI ID`**
- **`Series Name`**
- **`year_historical_automated`** - Year
- **`ISO`**
- **`data_historical_automated`** - Historical value as stored

## ‘Outliers data’ and ‘outliers’ Sheets

Description: Outlier detection on the historical series of the ESCWA members, non-categorical KPIs only. ‘Outliers data’ lists every year of each series that has a flagged year used; ‘outliers’ shows a chart per series (KPI | ISO).

- **`KPI ID`, `Series Name`, `year_historical_automated`, `ISO`, `data_historical_automated`** - As in Raw Data Long format
- **`fitted_trend`** - Value of the trend fitted to the series
- **`trend_r2`, `logistic_r2`, `gate_r2`** - R² of the trend, of the logistic fit, and the R² used to accept a trend
- **`bic_median`, `bic_linear`, `bic_exponential`, `bic_quadratic`, `bic_logistic`** - Robust BIC of each model tried
- **`resid`** - Residual: value - fitted_trend
- **`outlier_iqr`, `outlier_zscore`, `outlier_isoforest`, `outlier_diff`** - 1 when the method flags the year
- **`outlier_total`** - Number of methods that flag the year (a year counts as an outlier at 3 or more)
- **`trend_method`** - Trend used: logistic, quadratic, exponential, linear, median or rolling_median
- **`trend_candidate`** - Simplest model within the BIC margin of the best one
- **`trend_fallback_reason`** - Why the candidate was not used (e.g. low_r2, too_few_points, constant_series, fit_failed)
- **`flagged_year`** - X on the year used that is flagged as an outlier

## Gate Provenance Sheet (manifest runs only)

Description: Field / Value list of the gate's result for the index edition: architecture and contract, gate status, each input file (Drive file ID, title, authority, SHA-256, link), rules applied, approved comparison factors, blocked countries, open questions, KPIs missing from the historical file.

## Run Info Sheet

Description: Field / Value list of the run: run time and ID, version, index and edition, script, each input file (modification date, Drive ID, SHA-256), the rule of each batch, scope, gate status, edition year, factors, KPIs not reconciled, provenance file, and (from v1.9) the countries not covered by the index.
