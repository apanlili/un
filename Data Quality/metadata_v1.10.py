"""
Metadata Automation - Batch 10 - script version of 'Metadata Automation v1.10.ipynb' (version 1.10).

Batch 10 (Changes/Batch_10/DQP_Batch10_release1.0_2026-12-14/SPECIFICATION.md, release 1.0 of 14 Dec 2026; code in
utils/batch10_functions.py):
- Nothing about indices written in the code. Data files in <data-root>/Reference Data/DQP Manifest:
  manifest_register.csv, page_scope.csv, decisions_register.csv (replaces kpi_not_reconciled.csv), settings.csv.
- One manifest in force: the in_force row of manifest_register.csv, read on G: by its Drive id (--manifest names
  another one, or a file); a manifest absent from the register or not in_force is refused (exit code 4). Its name and
  SHA-256 are in the run log, the Run Info sheets and the gate summary. Each input file is checked against the SHA-256
  of the manifest before it is read; a difference stops the run with the file's name (exit code 3). A file without a
  SHA-256 in the manifest is read and listed in Run Info.
- Editions: those of page_scope.csv with a raw and a historical row in the manifest (20 of 21, ODPI 2022 out of
  scope); the others of the manifest are listed as "not on the page". The legacy inputs (utils/index_files.py) are
  not available in v1.10.
- Floors and caps: the calculation metadata of the edition, sheet indicators, column transform (min(x,c) cap,
  max(x,c) floor); the UCE bounds extract, UCE_VINTAGES and the reviewed A1 list are not used. A1 rule unchanged.
- Rounded as published: a KPI with whole index values in >= WHOLE_PUBLICATION_SHARE of its cells; an index value
  equal to the source figure rounded to a whole number is identical (WPS 2025 KPI 1580).
- New column source_carried_since (page category C, indicators compared), after those of Batch 9.
- Acceptance: Changes/Batch_10/DQP_Batch10_release1.0_2026-12-14/acceptance/check_outputs.py.

Version 1.9 - Batch 9 (Changes/Batch_9/DQP_Batch9_release1.1_2026-12-08/SPECIFICATION.md, release 1.1 of 8 Dec 2026; code in
utils/batch9_functions.py):
- Countries not covered by the index: the provenance file's structure rows (id = the index id, not_applicable) name
  them; their rows are removed before any computation (no row, no count). PHDI 2024: 38 countries.
- A publisher imputation at the score stage (group_mean or publisher_imputed) on an empty raw cell is a declared
  estimate (EPI 2026: 2 cells, G -> D).
- Carried-forward values: carried_forward, carried_since (figures compared at 15 significant digits; a missing year
  stops the search). A or B cells with a year used.
- Five columns on the country's series: first_year_at_source, latest_value_at_source, closest_value_at_source,
  closest_year_at_source (ties -> the more recent year), later_at_source.
- Manifest 2026-12-08b; six more index editions (HDI 2024, PHDI 2024, SDG Index 2023 to 2025, EPI 2026); ODPI 2022
  out of scope by its source metadata (score_only yes).
- Acceptance: Changes/Batch_9/DQP_Batch9_release1.1_2026-12-08/acceptance/check_outputs.py.

Version 1.8 - Batch 8 (Changes/Batch_8/SPECIFICATION.md, release 1.1 of 30 Nov 2026; code in utils/batch8_functions.py):
- Matching: identical, truncated (new: a figure cut to the decimals of the other), close, in exact decimals; precision
  floor of two significant digits; year used = the most recent year found, whatever the match (column match).
- Recent years: year_ref (the most recent identical or truncated year, else close) counts y1, y2 and a_years_from;
  floor_year = edition year - 4; A: year used >= max(a_years_from, floor_year); B otherwise, with b_reason
  (behind, common_old). An A1 record has no year used.
- Every cell of the raw file gets a page_category (A B C D F G NA) and its note_ids. Buckets of the profiles: A and B
  follow the new rule; C, D, E, F, G are those of Batch 4 on the new matching.
- Indicators without a usable series: kpi_no_series, kpi_not_reconciled (Reference Data/DQP Manifest/
  kpi_not_reconciled.csv): not compared. Factors: Reference Data/DQP Manifest/factors.csv.
- Publisher's declarations: the provenance file of the index edition (manifest role uce_output, provenance_*.xlsx):
  declared, published_value; the calculation value is compared where it differs from the published one.
- Sheet KPI_review: reference years, F1 to F4, situation, examples, one row per KPI with a series.
- Gate: an index edition whose only open findings are KPI_NOT_RECONCILED runs (PASS_KPI_NOT_RECONCILED).
- Acceptance: Changes/Batch_8/acceptance/check_outputs.py on Metadata_Automation_<index>_<date>.xlsx.

Version 1.7 - Batch 7 (Changes/Batch_7/DQP_Batch7_release1.0_2026-11-26/RELEASE_NOTE.md): data only, no new function. The code is that of
version 1.6 (utils/batch6_functions.py, utils/batch6_package/dqp_source_fields.py), unchanged:
- Manifest: twelve rows of role 'source_metadata' in place of the five of Batch 6 (EGDI_2024, WPS_2025, GHI_2025 as
  before; a new file for BTI_2026 and SDI_2026; new: GCI_2024, GTMI_2022, HDI_2025, PHDI_2025, GDI_2025, WBL_2026,
  LNOB_2026). Reference Data/DQP Manifest/source_field_values.csv is the file of Batch 6.
- Expected: GTMI_2022 OUT_OF_SCOPE by its field (scope_check disagree; REVIEW in current23_gate_status_batch5.csv,
  so the reference check lists it); 486 of 487 indicators with a source type (GTMI_I_31_3 not set); the same ten
  index editions run; in the profiles only the column source_type moves.
- Acceptance: the package's acceptance/check_source_fields.py on Gate_Summary_<date>.xlsx and Source_Types_<date>.xlsx.

Version 1.6 - Batch 6 (Changes/Batch_6/DQP_Batch6_release1.0_2026-11-25/SPECIFICATION.md; code in utils/batch6_functions.py, the
package's functions imported unchanged from utils/batch6_package/dqp_source_fields.py):
- Source metadata file of an index edition (manifest role 'source_metadata'): source_type of each indicator (first
  sheet) and score_only / score_reason / score_scale of the index edition (sheet 'Index'). No row: not tagged, no
  source type set. Allowed values: Reference Data/DQP Manifest/source_field_values.csv.
- The field decides the scope: score_only yes -> OUT_OF_SCOPE, no -> IN_SCOPE, not tagged -> the test of Batch 5.
  Errors of the source metadata (incl. a file not readable on G:) -> GATE_ERROR.
- Gate summary: columns score_only, score_reason, score_scale, n_score, n_indicators, scope_in_force, scope_check
  after the three of Batch 5; disagreements listed at the end of the run. Source_Types_<date>.xlsx beside it (one row
  per index edition and indicator). Acceptance: the package's acceptance/check_source_fields.py on the two files.
- Profile rows: a source_type column after 'KPI ID' (Metadata_automated, Older data table, Country Level tables of
  Profile_ESCWA); empty when not set. Categories and counts unchanged. Run Info: the source metadata file and fields.

Version 1.5 - Batch 5 (Changes/Batch_5/DQP_Batch5_release1.0_2026-11-24/SPECIFICATION.md; code in utils/batch5_functions.py, the
package's test imported unchanged from utils/batch5_package/dqp_scope.py):
- Scope: an index edition of which min_share (0.90, Reference Data/DQP Manifest/scope_parameters.csv) or more of the
  indicators are scores taken as they are (normalization none, no goalposts; sheet 'indicators' of its metadata file,
  manifest role 'metadata') gets no profile: gate OUT_OF_SCOPE, tested before the raw and historical files are read.
  No metadata row: scope NOT_ESTABLISHED, the gate runs as before.
- Gate summary: columns scope, scope_indicators, scope_without_normalization_and_goalposts; reference check against
  current23_gate_status_batch5.csv. Batch summary label 'OUT OF SCOPE'.
- Run Info: the metadata file (Drive ID, SHA-256) and the scope of the index edition. The other sheets are as in 1.4.

Version 1.4 - Batch 4 (Changes/Batch_4/DQP_Batch4_v1.2_2026-11-19/SPECIFICATION.md; code in utils/batch4_functions.py):
- Identical after rounding: decimals read number by number (the smaller of the two; a whole number is not rounded),
  half a unit -> identical; close = within 1 % (exactly 1 % included). A_exact/B_exact = identical, _approx = close.
- Year used: the most recent identical year, else the most recent close year.
- A or B: per KPI, A-years start at the year most countries are on (or the second when consecutive); A1 first.
- New columns match_type, decimals_index, decimals_historical, a_years_from, later_value_in_source; year
  statistics second_year, second_year_pct, a_years_from (A and B records only). The B conclusion text is written
  only when later_value_in_source is false. Run Info: Drive ID and SHA-256 of each input file.
- Assumptions on the points still open with the DQP team: utils/batch4_functions.py (ASSUMPTIONS), listed in
  every Run Info sheet.

Version 1.3 (Batch 3): Batch 1 and Batch 2 as in metadata_v1.2.py, plus the DQP Batch 3 input boundary
(Changes/Batch_3/ALFONSO_BATCH3_COMPLETE_HANDOFF.md; shared package code in utils/batch3_package/, the connection in
utils/batch3_functions.py):
- Inputs (--inputs manifest, the default): the DQP reads only the two files named by the shared manifest
  (<data-root>/Reference Data/DQP Manifest/current23_manifest.csv) for each index-edition, read where they are on Drive: each Drive file ID
  is found on G: through Google Drive for Desktop (folders shared with you must be added to My Drive as shortcuts;
  --list shows what is missing). No copies; data_files_dict / utils/index_files.py, folder searches and the
  index_<id>.xlsx copies are not used. --inputs legacy keeps the v1.2 behaviour (DATA_FILES,
  --from-db) for ad-hoc runs; it is not the production path.
- Gate: prepare_checked runs the universal pre-check and the approved rules on the two files. PASS /
  PASS_APPROVED_RULE: the DQP runs. REVIEW / HOLD: that index-edition is not run (BLOCKED in the batch summary),
  the others continue. Every run writes Gate_Summary_<date>.xlsx (sheet 'Gate by index-edition', the findings,
  the manifest files and a check against Reference Data/DQP Manifest/current23_gate_status_v1.5.csv).
- Blocked countries (bundle.blocked_countries): removed before matching, no profile, reported in the
  'Country Profile Coverage' table as BLOCKED_BY_GATE with the reason.
- Approved comparison factors (bundle.comparison_factors, e.g. FII 2025 KPI 1332 x100): the historical value is
  multiplied by the factor in the comparison only (matching and the A1 bound test); the stored value is unchanged.
- Provenance: a 'Gate Provenance' sheet in the metadata workbook with the input file IDs, sha256, gate status,
  rules applied, factors, blocked countries and open questions. 'Gate Provenance' and 'Run Info' are the last two
  sheets (after the 'outliers' plot sheet).
- Latest ISPAR DB (--db-diagnostic): the same engine is run on the DB data and compared with the manifest result in
  DB_Diagnostic_<index>_<date>.xlsx. Diagnostic only: it never replaces the manifest result.
- UCE bounds vintage: the manifest vintage code (e.g. GDI_2025) instead of UCE_VINTAGES.

Examples
--------
  python metadata_v1.10.py --list                                 # manifest files and whether they are readable on G:
  python metadata_v1.10.py --gate-only                            # gate of every page edition, no DQP
  python metadata_v1.10.py --index FII_2025 --all-outputs
  python metadata_v1.10.py --manifest shared_manifest_2026-12-08a.csv   # refused: superseded

Outputs (per index; <date> = run date, e.g. 20261119; _2, _3 ... for more runs that day)
  Metadata_Automation_<index>_<date>.xlsx    default on   (--no-metadata to turn off)
  Profile_Input_ISPAR_<index>.xlsx           default off  (--ispar; no date, replaced each run)
  Profile_Input_ISPAR_v2_<index>.xlsx        with --ispar: data of the Index Data Audit page (utils/audit_page.py;
                                             no date, replaced each run); a score-only edition (OUT_OF_SCOPE,
                                             score_only yes) gets this workbook with the sheet Edition only
  Profile_ESCWA_<index>_<date>.xlsx          default off  (--profile)
  Gate_Summary_<date>.xlsx                   manifest inputs, one per run (metadata folder)
  Source_Types_<date>.xlsx                   manifest inputs, one per run, beside the gate summary
  DB_Diagnostic_<index>_<date>.xlsx          --db-diagnostic
Each workbook has a 'Run Info' sheet (run time, version 1.9, input files with Drive ID and SHA-256, scope,
source fields).
Out-of-scope index editions write nothing else; they are listed in the gate summary.

Index Data Audit page (11 Dec 2026; package of 8 Dec 2026, Changes/Index Profile data changes/Index_Data_Audit latest
update, notes.md there): Profile_Input_ISPAR_v2_<index>.xlsx holds the data the platform reads: the release columns of
Metadata_automated for every country (same names as expected_<edition>.csv), the reference years of KPI_review, labels
and structure from the Clean calculation metadata, the source organisation from the UCE source metadata, and the
comparison groups. No sentence is written (texts file of the page, by code). ESCWA member States: the 21 of the
maintained country groups reference (country_groups_<version>.csv), in place of the 22 codes of ESCWA_MEMBERS.
"""
import os
import re
os.environ.setdefault('MPLBACKEND', 'Agg')   # outlier plots are rendered off-screen

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from utils.runner import build_parser, resolve, run_batch, utf8_console
from utils.formatting_functions import (                                         # Batch 2 (moved from utils/batch2.py)
    pct100_columns, profile_quality_summary_table_pct100, prepare_metadata_export_percentages, check_pct100,
    country_presence_audit, print_country_audit, load_country_reference, COUNTRY_REFERENCE_NAME,
    iso_corrections, apply_iso_corrections,
    build_profile_coverage_table, profile_isos_to_generate, print_coverage, AUDIT_SHEET, COVERAGE_SHEET)
from utils.excel_functions import append_sheet                                  # Batch 2
# Snippet 2: bounds of the metadata and the A1 test are in utils/batch10_functions.py since Batch 10
from utils.bound_rules import kpi_summary_official_bounds    # official UCE floor/cap in the KPI summary
from utils.outlier_detection import detect_outliers_by_series
from utils.formatting_functions import (
    format_simulator_data, format_historical_kpi_data, get_simulator_data_cap,
    get_kpi_country_summary, get_match_data, get_kpi_totals, get_kpi_year_stats,
    get_summary_stats, run_exact_match_checks,
    profile_data_quality_summary, profile_quality_summary_table,
)
from utils.excel_functions import write_dataframes_to_excel, write_country_sheets_to_excel
from utils.ispar_profile import get_profile_data_ispar, MAJORITY_THRESHOLD
from utils.run_stamp import (run_info_df, append_run_info, ensure_new, file_input, RUN_INFO_SHEET,
                             output_path as output_path_for)   # Snippet 3
from utils import batch3_functions as b3                                         # Batch 3 (all Batch 3 code)
from utils import batch4_functions as b4                                         # Batch 4 (all Batch 4 code)
from utils import batch5_functions as b5                                         # Batch 5 (all Batch 5 code)
from utils import batch6_functions as b6                                         # Batch 6 (all Batch 6 code)
from utils import batch8_functions as b8                                         # Batch 8 (all Batch 8 code)
from utils import batch9_functions as b9                                         # Batch 9 (all Batch 9 code)
from utils import batch10_functions as b10                                       # Batch 10 (all Batch 10 code)
from utils import audit_page as ap                                               # Index Data Audit page

# Internal version (Snippet 3): original pipeline 1.0, Batch 1 1.1, Batch 2 1.2, Batch 3 1.3, Batch 4 1.4, Batch 5 1.5, Batch 6 1.6, Batch 7 1.7 (data only), Batch 8 1.8, Batch 9 1.9, Batch 10 1.10. Raise it when the code changes.
VERSION = '1.10'

# ESCWA member States: the 21 of the country groups reference (11 Dec 2026; ESCWA_MEMBERS, kept for the older
# versions, has 22 codes with the Comoros, which is not a member)
escwa_members = ap.escwa_members()

# Bucket column -> label used in the country profile outputs
COL_RENAMES = {'A_total'                            : 'Bucket A: Data timely and accurate',
               'A1_cap_adjusted_match'              : 'Bucket A1: Data timely and accurate but capped',
               'B_total'                            : 'Bucket B: Data old but accurate',
               'C_data_available_no_match'          : 'Bucket C: Historical data available but no match',
               'D_possible_impute'                  : 'Bucket D: Expert judgement / imputed',
               'E_no_historical_data'               : 'Bucket E: No Historical data available (Report data available)',
               'F_no_report_data'                   : 'Bucket F: No Report data available (Historical data available)',
               'G_no_historical_and_report_data'    : 'Bucket G: Neither Historical nor Report data available'}


#####################################################
########## Data Checks and Validation ###############
#####################################################
def compare_kpi_sets(historical_long, simulator_data, kpi_key):
    """Compare KPI IDs between historical and simulator data, with series names."""
    hist_names = (historical_long[['KPI ID', 'Series Name']]
                  .drop_duplicates('KPI ID').set_index('KPI ID')['Series Name'])
    sim_names = kpi_key.drop_duplicates('KPI ID').set_index('KPI ID')['Series Name']

    hist_set = set(historical_long['KPI ID'].unique())
    sim_set = set(simulator_data['KPI ID'].unique())

    only_in_historical = sorted(hist_set - sim_set)
    only_in_simulator = sorted(sim_set - hist_set)

    print('=' * 60)
    print('KPI ID CHECK: historical vs simulator')
    print('=' * 60)
    print(f'Historical KPIs: {len(hist_set)}')
    print(f'Simulator KPIs:  {len(sim_set)}')
    print(f'In both:         {len(hist_set & sim_set)}')
    print()

    print(f'In SIMULATOR but MISSING from HISTORICAL ({len(only_in_simulator)}):')
    for kpi in only_in_simulator:
        print(f'   {kpi:>6}  {sim_names.get(kpi, "(no name in kpi_key)")}')
    if not only_in_simulator:
        print('   none')
    print()

    print(f'In HISTORICAL but MISSING from SIMULATOR ({len(only_in_historical)}):')
    for kpi in only_in_historical:
        print(f'   {kpi:>6}  {hist_names.get(kpi, "(no name)")}')
    if not only_in_historical:
        print('   none')
    print()

    passed = not only_in_simulator and not only_in_historical
    print('RESULT:', '✅ PASS, same KPI set' if passed else '⚠️ FAIL, KPI sets differ')
    print('=' * 60)

    report = pd.DataFrame(
        [{'KPI ID': k, 'Series Name': sim_names.get(k), 'Missing from': 'Historical'}
         for k in only_in_simulator] +
        [{'KPI ID': k, 'Series Name': hist_names.get(k), 'Missing from': 'Simulator'}
         for k in only_in_historical],
        columns=['KPI ID', 'Series Name', 'Missing from'])
    return report


def load_legacy_inputs(index_name, index_historical_kpi_data_path, index_simulator_data_path, args):
    """v1.2 inputs (--inputs legacy): DATA_FILES Excel files, or the DB with --from-db. Not the production path."""
    ###############
    #### Setup ####
    ###############
    # Read raw data
    historical_kpi_data_raw = pd.read_excel(index_historical_kpi_data_path)
    simulator_data_raw = pd.read_excel(index_simulator_data_path)

    kpi_key = (simulator_data_raw.iloc[0]
               .rename('Series Name')
               .rename_axis('KPI ID')
               .reset_index()
               .dropna(subset=['Series Name']))
    kpi_key['Series Name'] = kpi_key['Series Name'].astype(str).str.strip()
    kpi_key['KPI ID'] = kpi_key['KPI ID'].astype(str).str.strip()
    kpi_list = kpi_key['KPI ID'].unique().tolist()

    ###############################################
    #### Format Simulator and Historical Data #####
    ###############################################
    if args.from_db:
        simulator_data, historical_kpi_data_long = b3.load_db_data(kpi_list, args.db_env)
    else:
        simulator_data = format_simulator_data(simulator_data_raw, kpi_key,
                                               pivot_names=('Country', 'ISO', 'Region', 'Sub-region', 'Income Type'))
        historical_kpi_data_long = format_historical_kpi_data(historical_kpi_data_raw, iso_filter=None)
    return simulator_data, historical_kpi_data_long, kpi_key


def run_dqp(index_name, simulator_data, historical_kpi_data_long, kpi_key, args, manifest, uce_vintage,
            comparison_factors=None, blocked_countries=None, gate_sheets=None, write=True, source_types=None,
            edition_year=None, declarations=None, not_reconciled=(), edition_id=None, not_covered=(),
            audit=None, bounds=None, whole_share=1.0, n1_include_not_compared=False, manifest_file=None):
    """Notebook cells 5-26 for one index (the v1.2 engine). Returns (files written, result tables).

    Batch 3: comparison_factors {KPI ID: factor} (comparison only), blocked_countries {ISO: [reasons]} (reported as
    BLOCKED_BY_GATE; their rows must already be removed), gate_sheets {sheet: frame} added to the metadata workbook.
    None for all three = the v1.2 behaviour. write=False computes the tables only (DB diagnostic).
    Batch 6: source_types {KPI_ID: source_type} -> column source_type in the profile rows ('' when not set).
    Batch 8: edition_year (floor of the recent years; None: no floor), declarations (b8.read_declarations of the
    provenance file; None: none read), not_reconciled (KPIs not compared), edition_id (index_id, edition) for the
    KPI_review sheet.
    Batch 9: not_covered (ISO codes the index does not cover; their rows must already be removed) -> reason in the
    coverage table. Declarations read by b9.read_declarations (score-stage publisher imputation).
    Index Data Audit page: audit {index_fields, metadata_path, source_path} of the gate (None: legacy inputs, no
    labels, structure or organisations) for Profile_Input_ISPAR_v2_<index>.xlsx (--ispar).
    Batch 10: bounds (b10.read_bounds of the calculation metadata; None: no bound), whole_share (rounded as
    published), n1_include_not_compared (source_carried_since), manifest_file (the manifest in force)."""
    only_escwa_countries = args.escwa_only
    OUTPUT_SUFFIX = args.suffix
    written = []

    # Snippet 2 - authoritative cap/floor bounds, evaluated before A/B. Batch 10: the publisher's floors and caps of
    # the calculation metadata (column transform), never a list in the configuration
    USE_UCE_BOUNDS = True

    historical_kpi_data_long_escwa = historical_kpi_data_long[historical_kpi_data_long['ISO'].isin(escwa_members)]

    kpi_mismatch_report = compare_kpi_sets(historical_kpi_data_long, simulator_data, kpi_key)

    # Batch 2 Snippet 1: country-code audit in both directions (saved as 'Country code audit')
    country_names = {}
    for df in (historical_kpi_data_long, simulator_data):
        if 'Country' in df.columns:
            country_names.update(dict(zip(df['ISO'].astype(str).str.strip().str.upper(), df['Country'])))
    index_id = re.match(r'index_([^_]+)', index_name).group(1)     # '1036' for publisher-scoped aliases
    country_audit = country_presence_audit(simulator_data, historical_kpi_data_long, names=country_names,
                                           country_reference=args.country_ref, index_id=index_id)
    # ISO correction: alias codes -> canonical code in both data tables (the audit above records the file codes).
    # Codes outside the reference are kept as they are (UNKNOWN in the audit). A correction that would give a
    # country two rows for the same KPI/year stops this index (IsoCorrectionConflict).
    corrections = iso_corrections(country_audit) if args.fix_iso else {}
    country_audit['iso_corrected'] = country_audit['ISO'].isin(corrections.keys())
    simulator_data = apply_iso_corrections(simulator_data, corrections, ['ISO', 'KPI ID'], 'simulator')
    historical_kpi_data_long = apply_iso_corrections(
        historical_kpi_data_long, corrections, ['ISO', 'KPI ID', 'year_historical_automated'], 'historical')
    historical_kpi_data_long_escwa = historical_kpi_data_long[historical_kpi_data_long['ISO'].isin(escwa_members)]
    print_country_audit(country_audit)

    # Batch 8 (section 6): publisher's declarations; data_report becomes the value compared (the calculation value
    # where it differs from the published one, which is kept in published_value)
    simulator_data = b8.apply_declarations(simulator_data, declarations)

    #############################################
    #### Reference Tables + Outlier Detection ###
    #############################################
    # Simulator Data Cap/Floor
    simulator_data_cap = get_simulator_data_cap(simulator_data, historical_kpi_data_long)   # legacy (kept for reference columns)

    # Batch 10 (section 6) - floors and caps of the calculation metadata
    uce_bounds = b10.empty_bounds() if bounds is None else bounds
    print(f"Bounds of the calculation metadata for {index_name} ({uce_vintage}): {len(uce_bounds)} KPIs, "
          f"{int(uce_bounds['uce_cap'].notna().sum())} caps, {int(uce_bounds['uce_floor'].notna().sum())} floors")

    # Summary KPI/Country data
    kpi_country_summary_df = get_kpi_country_summary(historical_kpi_data_long)

    # Match Data - to be used for bucketing records
    # Batch 3: approved factors multiply the historical value in the comparison only (None: legacy inputs)
    # Batch 8: identical / truncated / close in exact decimals, precision floor (section 3b)
    # Batch 10 (section 5): rounded as published (KPIs with whole index values)
    match_data, whole_kpis = b10.get_match_data(simulator_data, historical_kpi_data_long, kpi_country_summary_df,
                                                comparison_factors=comparison_factors, whole_share=whole_share)

    # Newest KPI Data for each country
    newest_kpi_data = historical_kpi_data_long.copy()
    newest_kpi_data = newest_kpi_data.dropna(subset=['data_historical_automated'])                            # drop na
    newest_kpi_data = newest_kpi_data[
        newest_kpi_data['year_historical_automated'] ==
        newest_kpi_data.groupby(['ISO', 'KPI ID'])['year_historical_automated'].transform('max')]
    newest_kpi_data = newest_kpi_data[['KPI ID', 'ISO', 'year_historical_automated', 'data_historical_automated']]
    newest_kpi_data = newest_kpi_data.rename(columns={'year_historical_automated': 'most_recent_year',
                                                      'data_historical_automated': 'most_recent_data'})

    # Detected Outliers
    start_time = time.perf_counter()

    # Columns downstream code expects
    OUTLIER_MARKER_COLS = ['KPI ID', 'ISO', 'year_inferred', 'outlier_detected']

    # Exclude categorical KPIs
    kpi_categorical = (
        simulator_data_cap[simulator_data_cap['unique_categorical_values_simulator'].notna()]['KPI ID']
        .unique()
        .tolist()
    )

    # Filter to non-categorical KPIs for ESCWA countries
    kpi_data_for_outliers = historical_kpi_data_long_escwa[
        ~historical_kpi_data_long_escwa['KPI ID'].isin(kpi_categorical)
    ]

    if kpi_data_for_outliers.empty:
        print(f"Outlier detection skipped: all {historical_kpi_data_long_escwa['KPI ID'].nunique()} "
              f"KPIs in the ESCWA data are categorical.")
        outliers = pd.DataFrame()
        outliers_marker = pd.DataFrame(columns=OUTLIER_MARKER_COLS)
    else:
        outliers = detect_outliers_by_series(kpi_data_for_outliers)

        # Also guard against the detector returning nothing / no flag column
        if outliers is None or outliers.empty or 'outlier_total' not in outliers.columns:
            print("Outlier detection returned no results; no outliers flagged.")
            outliers = pd.DataFrame() if outliers is None else outliers
            outliers_marker = pd.DataFrame(columns=OUTLIER_MARKER_COLS)
        else:
            outliers_marker = outliers[outliers['outlier_total'] >= 3].copy().reset_index(drop=True)
            outliers_marker['outlier_detected'] = 1
            outliers_marker = outliers_marker[
                ['KPI ID', 'ISO', 'year_historical_automated', 'outlier_detected']
            ].rename(columns={'year_historical_automated': 'year_inferred'})

    end_time = time.perf_counter()
    print(f"Outlier detection execution time: {end_time - start_time:.6f} seconds")

    ###########################
    #### Recreate metadata ####
    ###########################
    # Start from simulator data
    metadata_automated = simulator_data.copy()
    print(f"Baseline Simulator data structure: {metadata_automated.shape}")
    baseline_sim_len = metadata_automated.shape[0]

    metadata_automated = metadata_automated.merge(kpi_country_summary_df, how='left', on=['KPI ID', 'ISO'])
    metadata_automated = metadata_automated.merge(simulator_data_cap, how='left', on=['KPI ID'])
    metadata_automated = metadata_automated.merge(uce_bounds, how='left', on=['KPI ID'])           # Snippet 2
    metadata_automated = metadata_automated.merge(newest_kpi_data, how='left', on=['KPI ID', 'ISO'])  # Include most recent year
    metadata_automated['uce_beyond_bound'] = b10.beyond_bound(metadata_automated)                 # Snippet 2 - info flag, any bound type
    print(f"Structure after additional data: {metadata_automated.shape}")
    metadata_sim_len = metadata_automated.shape[0]

    if metadata_sim_len != baseline_sim_len:
        print(f"⚠️ Row count changed after merges: {baseline_sim_len} → {metadata_sim_len} "
              f"({metadata_sim_len - baseline_sim_len:+} rows). Check for duplicate keys in the merged tables.")
    else:
        print(f"✅ Confirmed: row count unchanged after merges ({metadata_sim_len} rows).")

    # Col Names
    A1_cap_adj_year = 'A1_cap_adj_year'
    A1_cap_adj_data = 'A1_cap_adj_data'
    A1_cap_adj_value_diff = 'A1_cap_adj_value_diff'
    A1_cap_adj_value_diff_pct = 'A1_cap_adj_value_diff_pct'
    A_exact_year, A_approx_year, B_exact_year, B_approx_year = 'A_exact_year', 'A_approx_year', 'B_exact_year', 'B_approx_year'
    A_exact_data, A_approx_data, B_exact_data, B_approx_data = 'A_exact_data', 'A_approx_data', 'B_exact_data', 'B_approx_data'
    A_exact_value_diff, A_approx_value_diff = 'A_exact_value_diff', 'A_approx_value_diff'
    B_exact_value_diff, B_approx_value_diff = 'B_exact_value_diff', 'B_approx_value_diff'
    A_exact_value_diff_pct, A_approx_value_diff_pct = 'A_exact_value_diff_pct', 'A_approx_value_diff_pct'
    B_exact_value_diff_pct, B_approx_value_diff_pct = 'B_exact_value_diff_pct', 'B_approx_value_diff_pct'

    # Batch 4 - A1 first (UCE bounds), then identical / close matching and A or B by the years most countries are on
    if USE_UCE_BOUNDS:
        ##### Snippet 2 - authoritative UCE bound, evaluated before A/B #####
        # A1: data_report sits on the UCE cap/floor and the most recent historical value is beyond it
        #     (only report-value bounds: RAW_PRETRANSFORM_CLIP / RAW_TRUNCATE).
        # Batch 3: the bound test compares the historical value with the approved factor (stored value unchanged)
        a1_hist = b3.comparison_values(metadata_automated, comparison_factors, value_col='most_recent_data')
        a1_mask = b10.a1_mask(metadata_automated.assign(most_recent_data_compare=a1_hist),
                              report_col='data_report', hist_col='most_recent_data_compare')
    else:
        a1_mask = None    # legacy A1: only on records without a match (below)

    # Batch 8: year used = the most recent year found; year_ref counts the reference years of the KPI; A from
    # max(a_years_from, floor_year) on, B before (b_reason). A1 records are not matched and not counted; the KPIs
    # not reconciled are not compared
    metadata_automated = b8.assign_matches(metadata_automated, match_data, edition_year, a1_mask=a1_mask,
                                           skip_kpis=b8.kpis_not_compared(simulator_data, historical_kpi_data_long,
                                                                          not_reconciled))

    # A_1_cap_adjusted match
    if USE_UCE_BOUNDS:
        a1_mask = pd.Series(np.asarray(a1_mask, dtype=bool), index=metadata_automated.index)
        a1_mask &= metadata_automated['match'] != b8.NOT_COMPARED          # Batch 8: no A1 on a KPI not compared
        metadata_automated[A1_cap_adj_year] = metadata_automated['most_recent_year'].where(a1_mask)
        metadata_automated[A1_cap_adj_data] = metadata_automated['data_report'].where(a1_mask)
        metadata_automated[A1_cap_adj_value_diff] = np.where(a1_mask, 0, np.nan)      # - value equals the bound, 0 diff
        metadata_automated[A1_cap_adj_value_diff_pct] = np.where(a1_mask, 0, np.nan)
        metadata_automated['A1_cap_adjusted_match'] = a1_mask.astype(int)

        print(f"UCE A1 records: {int(a1_mask.sum())} "
              f"(of which with a match: {int(metadata_automated['A1_overrode_A_B'].sum())}); "
              f"records beyond a UCE bound: {int(metadata_automated['uce_beyond_bound'].sum())}")
    else:
        ##### Legacy A1 logic (inferred cap, only when no A/B match) - kept, not active when USE_UCE_BOUNDS #####
        metadata_automated['A1_overrode_A_B'] = 0
        cap_adjusted_match = metadata_automated.copy()
        # Batch 3: compare with the approved factor applied (the stored most_recent_data is unchanged)
        cap_adjusted_match['most_recent_data_compare'] = b3.comparison_values(
            cap_adjusted_match, comparison_factors, value_col='most_recent_data')
        mask = (
            (cap_adjusted_match['A_B_match_total'] == 0) &                                   # - No A or B match
            (cap_adjusted_match['cap_present'] == 1) &                                       # - cap_present == 1
            (cap_adjusted_match['most_recent_data'].notna()) &                               # - most_recent_data available
            (cap_adjusted_match['most_recent_data_compare'] > cap_adjusted_match['possible_cap']) &  # - most_recent_data > likely_cap
            (cap_adjusted_match['data_report'] == cap_adjusted_match['possible_cap'])        # - data_report == likely_cap
        )
        cap_adjusted_match = cap_adjusted_match[mask]
        cap_adjusted_match[A1_cap_adj_year] = cap_adjusted_match['most_recent_year']
        cap_adjusted_match[A1_cap_adj_data] = cap_adjusted_match['data_report']
        cap_adjusted_match[A1_cap_adj_value_diff] = 0     # - Assume values is the same as data_report, 0 diff
        cap_adjusted_match[A1_cap_adj_value_diff_pct] = 0
        cap_adjusted_match['A1_cap_adjusted_match'] = 1
        # - join into df
        cap_adjusted_match = cap_adjusted_match[['KPI ID', 'ISO', A1_cap_adj_year, A1_cap_adj_data,
                                                 A1_cap_adj_value_diff, A1_cap_adj_value_diff_pct, 'A1_cap_adjusted_match']]
        metadata_automated = metadata_automated.merge(cap_adjusted_match, how='left', on=['KPI ID', 'ISO'])

    metadata_automated['A1_cap_adjusted_match'] = metadata_automated['A1_cap_adjusted_match'].fillna(0)
    metadata_automated.loc[metadata_automated['A1_cap_adjusted_match'] == 1, 'match_type'] = b4.MATCH_CAP   # Batch 4
    metadata_automated['A_A1_B_match_total'] = metadata_automated['A_total'] + metadata_automated['B_total'] + metadata_automated['A1_cap_adjusted_match']

    #### NO MATCH BUCKETS ####
    # Bucket D - possible impute
    # No matches (A, A1, or B) & less than or equal to 5 years of historical data
    metadata_automated['D_possible_impute'] = (
        (metadata_automated['A_A1_B_match_total'] == 0) &  # No A/B/C matches
        (metadata_automated['most_recent_data'].notna()) &  # Historical data exists
        (metadata_automated['nonnull_rows'] <= 5) &         # Less than or equal to 5 yrs historical data
        (metadata_automated['nonnull_pct'] < 50)            # Non-null pct is greater than .50
    ).fillna(False).astype(int)

    no_hist = metadata_automated['most_recent_data'].isna()
    no_report = metadata_automated['data_report'].isna()
    # Bucket E - No historical data exists
    metadata_automated['E_no_historical_data'] = (no_hist & ~no_report).astype(int)
    # Bucket F - No report/simulator data
    metadata_automated['F_no_report_data'] = (no_report & ~no_hist).astype(int)
    # Bucket G - No historical AND report/simulator data
    metadata_automated['G_no_historical_and_report_data'] = (no_hist & no_report).astype(int)
    # - if there is no report data then clear D to 0
    metadata_automated['D_possible_impute'] = np.where(no_report, 0, metadata_automated['D_possible_impute'])

    # Bucket C - everything else
    flag_cols_e = ['A_A1_B_match_total',
                   'D_possible_impute',
                   'E_no_historical_data',
                   'F_no_report_data',
                   'G_no_historical_and_report_data']
    metadata_automated['C_data_available_no_match'] = (
        (metadata_automated[flag_cols_e] == 0).all(axis=1)
    ).fillna(False).astype(int)
    # Values matches for A, B, C_cap_adjusted
    metadata_automated['year_inferred'] = metadata_automated[[A_exact_year, A_approx_year, B_exact_year, B_approx_year, A1_cap_adj_year]].bfill(axis=1).iloc[:, 0]
    metadata_automated['data_inferred'] = metadata_automated[[A_exact_data, A_approx_data, B_exact_data, B_approx_data, A1_cap_adj_data]].bfill(axis=1).iloc[:, 0]
    metadata_automated['year_difference_inferred'] = metadata_automated['most_recent_year'] - metadata_automated['year_inferred']
    metadata_automated['value_difference_inferred'] = metadata_automated[[A_exact_value_diff, A_approx_value_diff,
                                                                          B_exact_value_diff, B_approx_value_diff,
                                                                          A1_cap_adj_value_diff]].bfill(axis=1).iloc[:, 0]
    metadata_automated['value_difference_percentage_inferred'] = metadata_automated[[A_exact_value_diff_pct, A_approx_value_diff_pct,
                                                                                     B_exact_value_diff_pct, B_approx_value_diff_pct,
                                                                                     A1_cap_adj_value_diff_pct]].bfill(axis=1).iloc[:, 0]

    # Final Count (A. B, C, D, E, F buckets)
    metadata_automated['total_buckets'] = metadata_automated[
        ['A_A1_B_match_total', 'C_data_available_no_match', 'D_possible_impute', 'E_no_historical_data', 'F_no_report_data', 'G_no_historical_and_report_data']
    ].sum(axis=1)

    ### Profile Buckets ###
    tol_yr_old = 4
    # Percent Accurate [A + C]
    metadata_automated['Accurate_A_A1'] = metadata_automated['A_total'] + metadata_automated['A1_cap_adjusted_match']
    # Percent Old - Batch 4 assumption Q5: years behind the A-years start of the KPI (a_years_from - year used),
    # <= tol_yr_old Old, > tol_yr_old Very old (v1.3: years behind the country's own last year)
    metadata_automated = b4.add_old_b_flags(metadata_automated, max_years=tol_yr_old)
    # Percent Unmatched (D, E, F)
    metadata_automated['Unmatched_C_D_E_F'] = metadata_automated[
        ['C_data_available_no_match', 'D_possible_impute', 'E_no_historical_data', 'F_no_report_data']
    ].sum(axis=1)
    metadata_automated['total_profile'] = metadata_automated[
        ['Accurate_A_A1', 'Old_B', 'Very_Old_B', 'Unmatched_C_D_E_F']
    ].sum(axis=1)

    # Merge outliers only on matched data values
    metadata_automated = metadata_automated.merge(outliers_marker, how='left')

    print(f"Structure after data quality info: {metadata_automated.shape}")
    metadata_2_sim_len = metadata_automated.shape[0]

    if metadata_2_sim_len != baseline_sim_len:
        print(f"⚠️ Row count changed after data quality merges: {baseline_sim_len} → {metadata_2_sim_len} "
              f"({metadata_2_sim_len - baseline_sim_len:+} rows). Check for duplicate keys in the merged tables.")
    else:
        print(f"✅ Confirmed: row count unchanged after data quality merges ({metadata_2_sim_len} rows).")

    print("Rows (first datapoint) should match")
    bad_buckets = metadata_automated[metadata_automated['total_buckets'] != 1]
    if len(bad_buckets) > 0:
        print(f"⚠️ {len(bad_buckets)} rows are not in exactly one bucket (total_buckets != 1)")
    else:
        print("✅ Confirmed: every row is in exactly one bucket.")
    violations = metadata_automated[
        (metadata_automated['B_total'] == 1) &
        (metadata_automated['most_recent_year'].isna() | metadata_automated['year_inferred'].isna())
    ]

    if len(violations) > 0:
        print(f"⚠️ {len(violations)} rows have B_total==1 but are missing most_recent_year or year_inferred")
    else:
        print("✅ Confirmed: all B_total==1 rows have both most_recent_year and year_inferred.")

    # Batch 8: page_category, recent_from, short series, notes (sections 4, 5, 7); A1 records lose their year
    metadata_automated = b8.add_page_columns(metadata_automated, historical_kpi_data_long,
                                             not_reconciled=not_reconciled, source_types=source_types)
    b8.print_summary(metadata_automated)
    # Batch 9: carried-forward values and the country's series (sections 5 and 6), after the factor
    metadata_automated = b9.add_series_columns(metadata_automated, historical_kpi_data_long, comparison_factors)
    b9.print_summary(metadata_automated, not_covered)
    # Batch 10 (section 7): source_carried_since on page category C rows of compared indicators
    metadata_automated = b10.add_source_carried_since(metadata_automated, historical_kpi_data_long, comparison_factors,
                                                      include_not_compared=n1_include_not_compared)
    b10.print_summary(metadata_automated)
    kpi_review = b8.kpi_review(metadata_automated, match_data, historical_kpi_data_long,
                               *(edition_id or (index_id, '')), not_reconciled=not_reconciled)
    b8.print_review(kpi_review)

    # For Summary sheet
    b4.print_match_summary(metadata_automated)
    # Batch 8: the years of a KPI are counted on year_ref (A and B only, ties -> recent)
    ab = (metadata_automated['A_total'] + metadata_automated['B_total']) > 0
    kpi_year = b4._year_stats(pd.DataFrame({'KPI ID': metadata_automated.loc[ab, 'KPI ID'],
                                            'year': metadata_automated.loc[ab, 'year_ref']}),
                              all_kpis=metadata_automated['KPI ID'])
    kpi_data = get_kpi_totals(metadata_automated).merge(kpi_year, on='KPI ID', how='left')
    kpi_data = kpi_summary_official_bounds(kpi_data, uce_bounds)   # official UCE floor/cap, not the inferred ones

    # Final column ordering (official UCE floor/cap; the inferred possible_cap/floor columns are not written)
    base_cols = ['Country', 'ISO', 'Series Name', 'KPI ID', 'data_report', 'total_rows',
                 'nonnull_rows', 'nonnull_pct', 'latest_year_nonnull', 'uce_floor', 'uce_cap',
                 'max_kpi_value_hist',
                 'n_unique_categorical_simulator', 'unique_categorical_values_simulator',
                 'most_recent_year', 'most_recent_data']
    inferred_cols = ['year_inferred', 'data_inferred', 'year_difference_inferred', 'value_difference_inferred', 'value_difference_percentage_inferred']
    totals_cols = ['A_exact', 'A_approx', 'A_total', 'A1_cap_adjusted_match', 'B_exact', 'B_approx', 'B_total', 'A_B_match_total', 'A_A1_B_match_total',
                   'C_data_available_no_match', 'D_possible_impute', 'E_no_historical_data', 'F_no_report_data', 'G_no_historical_and_report_data', 'total_buckets']
    misc_cols = ['outlier_detected',
                 # Snippet 2 - UCE bounds
                 'uce_semantics', 'uce_a1_eligible', 'uce_beyond_bound', 'A1_overrode_A_B',
                 # Batch 4
                 *b4.METADATA_COLS_B4,
                 # Batch 8
                 *b8.METADATA_COLS_B8,
                 # Batch 9
                 *b9.METADATA_COLS_B9,
                 # Batch 10
                 *b10.METADATA_COLS_B10]

    # All Countries
    metadata_automated = metadata_automated[base_cols + inferred_cols + totals_cols + misc_cols]
    # ESCWA
    metadata_automated_escwa = metadata_automated[metadata_automated['ISO'].isin(escwa_members)].reset_index(drop=True).copy()
    metadata_automated_escwa = metadata_automated_escwa[base_cols + inferred_cols + totals_cols + misc_cols]

    ######################
    #### Outlier Sheet ###
    ######################
    # Only run on ESCWA countries
    detected_outliers = metadata_automated_escwa[
        metadata_automated_escwa['outlier_detected'] == 1
    ].copy()

    # Keys for flagged years
    keys = detected_outliers[['ISO', 'KPI ID', 'year_inferred']].copy()
    keys['flagged_year'] = 'X'
    keys.columns = ['ISO', 'KPI ID', 'year_historical_automated', 'flagged_year']
    keys = keys.drop_duplicates(['ISO', 'KPI ID', 'year_historical_automated'])

    # If ISO / KPI ID ended up in the index, bring them back as columns
    if 'ISO' not in outliers.columns and 'ISO' in (outliers.index.names or []):
        outliers = outliers.reset_index()

    required_cols = {'ISO', 'KPI ID', 'year_historical_automated'}

    if outliers.empty or detected_outliers.empty or not required_cols.issubset(outliers.columns):
        print("No outliers detected (or outlier output missing key columns); outlier sheet will be empty.")
        df_outliers = pd.DataFrame(columns=list(outliers.columns) + ['flagged_year']
                                   if len(outliers.columns) else
                                   ['KPI ID', 'ISO', 'year_historical_automated', 'flagged_year'])
    else:
        # Pull in only series with a detected outlier (one row per series, no duplication)
        series_keys = keys[['ISO', 'KPI ID']].drop_duplicates()
        df_outliers = outliers.merge(series_keys, on=['ISO', 'KPI ID'], how='inner')
        df_outliers = df_outliers.sort_values(
            ['KPI ID', 'ISO', 'year_historical_automated'],
            ascending=[True, True, False]
        ).reset_index(drop=True)

        df_outliers_before_len = df_outliers.shape[0]
        df_outliers = df_outliers.merge(
            keys, on=['ISO', 'KPI ID', 'year_historical_automated'], how='left'
        )
        df_outliers_after_len = df_outliers.shape[0]

        if df_outliers_before_len != df_outliers_after_len:
            print(f"⚠️ Row count changed in outlier df: {df_outliers_before_len} → {df_outliers_after_len} "
                  f"({df_outliers_after_len - df_outliers_before_len:+} rows). "
                  f"Check for duplicate keys in the merged tables.")
        else:
            print(f"✅ Confirmed: row count unchanged after outlier df ({df_outliers_after_len} rows).")

    print(df_outliers.shape)

    ############################
    #### Summary Statistics ####
    ############################
    quality_cols = ['A_total',
                    'A1_cap_adjusted_match',
                    'B_total',
                    'C_data_available_no_match',
                    'D_possible_impute',
                    'E_no_historical_data',
                    'F_no_report_data',
                    'G_no_historical_and_report_data']

    summary_stats, summary_stats_kpi, summary_stats_country = get_summary_stats(
        metadata_automated_escwa if only_escwa_countries else metadata_automated,
        quality_cols, simulator_data,
        only_escwa_countries=only_escwa_countries, escwa_members=escwa_members,
    )
    # Batch 2 Snippet 2: _pct columns on a 0-100 scale (get_summary_stats stores fractions)
    summary_stats_kpi = pct100_columns(summary_stats_kpi, quality_cols)
    summary_stats_country = pct100_columns(summary_stats_country, quality_cols)
    check_pct100(summary_stats_kpi, [c + '_pct' for c in quality_cols], 'Summary Stats by KPI')
    check_pct100(summary_stats_country, [c + '_pct' for c in quality_cols], 'Summary Stats by Country')

    ###############################
    #### Data Checks and Flags ####
    ###############################
    iso_to_country = dict(zip(metadata_automated["ISO"], metadata_automated["Country"]))
    escwa_countries = [iso_to_country[iso] for iso in escwa_members if iso in iso_to_country]
    summary_country_escwa = summary_stats_country[
        summary_stats_country["Country"].isin(escwa_countries)
    ][["Country", "A_total_pct", "A1_cap_adjusted_match_pct"]]
    # The shared check expects fractions (it scales them by 100); pass fractions so its result stays exact
    summary_country_escwa = summary_country_escwa.assign(
        A_total_pct=summary_country_escwa["A_total_pct"] / 100,
        A1_cap_adjusted_match_pct=summary_country_escwa["A1_cap_adjusted_match_pct"] / 100)

    overall_check, per_kpi_check, per_escwa_country_check = run_exact_match_checks(
        summary_stats, summary_stats_kpi, summary_country_escwa,
        escwa_members, iso_to_country)

    # Batch 2 Snippet 3: explicit coverage for the requested countries (default: ESCWA members)
    requested_countries = list(args.countries or escwa_members)
    if blocked_countries is None:                     # v1.2 (legacy inputs)
        country_coverage = build_profile_coverage_table(metadata_automated, requested_countries, names=country_names)
        print_coverage(country_coverage)
    else:
        # Batch 3: every country blocked by the gate is reported (BLOCKED_BY_GATE + reason), requested or not
        country_coverage = b3.build_profile_coverage_table(metadata_automated, requested_countries,
                                                           names=country_names, blocked=blocked_countries)
        country_coverage = b9.coverage_with_reason(country_coverage, not_covered)   # Batch 9 (section 3)
        b3.print_coverage(country_coverage)

    results = {'metadata_automated': metadata_automated, 'kpi_data': kpi_data, 'summary_stats': summary_stats,
               'summary_stats_kpi': summary_stats_kpi, 'summary_stats_country': summary_stats_country,
               'country_coverage': country_coverage, 'kpi_review': kpi_review}
    if not write:                         # Batch 3: DB diagnostic computes the tables only
        return written, results

    ##############################################
    #### Metadata Automation Output to file ######
    ##############################################
    if args.write_metadata:
        output_path = output_path_for(args.out_dirs['metadata'], f"Metadata_Automation_{index_name}{OUTPUT_SUFFIX}", args.run_time, args.flat)   # Snippet 3: run date in the name

        # only ESCWA countries in long format
        data_long_escwa = historical_kpi_data_long_escwa if only_escwa_countries else historical_kpi_data_long
        metadata_sheet = (metadata_automated_escwa if only_escwa_countries else metadata_automated).copy()
        metadata_sheet = prepare_metadata_export_percentages(metadata_sheet)   # Batch 2: ratio + pct columns
        metadata_sheet = b6.add_source_type(metadata_sheet, source_types)      # Batch 6: after KPI ID

        sheets = {
            'Metadata_automated': metadata_sheet,
            'KPI Data Summary': kpi_data,
            b8.REVIEW_SHEET: kpi_review,        # Batch 8 (section 8)
            'Summary Stats': summary_stats,
            'Summary Stats by KPI': summary_stats_kpi,
            'Summary Stats by Country': summary_stats_country,
            AUDIT_SHEET: country_audit,         # Batch 2 Snippet 1
            COVERAGE_SHEET: country_coverage,   # Batch 2 Snippet 3
            'Raw Data Long format': data_long_escwa,
            'Outliers data': df_outliers,
            **(gate_sheets or {}),                   # Batch 3: Gate Provenance
            RUN_INFO_SHEET: b8.run_info_df(manifest),   # Snippet 3
        }
        ensure_new(output_path, args.flat)
        write_dataframes_to_excel(
            sheets,
            output_path=output_path,
            freeze_header=True,
            autofit_columns=True,
            header_bold=True,
            add_borders=True,
            add_autofilter=True,
            index=False,
            plot_df=df_outliers,          # the frame with the plot columns
        )
        # v1.3: Gate Provenance and Run Info are the last sheets (after the 'outliers' plot sheet)
        b3.move_sheets_to_end(output_path, [*(gate_sheets or {}), RUN_INFO_SHEET])
        written.append(output_path)

    if not (args.write_ispar or args.write_profile):
        return written, results

    ################################
    #### Country Profile Output ####
    ################################
    quality_cols = list(COL_RENAMES.values())
    metadata_renamed = metadata_automated.rename(columns=COL_RENAMES)

    ###########################################
    #### Country Profile Input into ISPAR #####
    ###########################################
    if args.write_ispar:
        profile_ispar, country_data_tbl_ispar = get_profile_data_ispar(
            metadata_automated_escwa, kpi_data, index_name=index_name,
            old_only=True, threshold=MAJORITY_THRESHOLD,
        )
        country_data_tbl_ispar = country_data_tbl_ispar.rename(columns={"year_inferred": "year_used"})
        # Batch 4: the B sentence only when the source has no figure after the year used
        country_data_tbl_ispar = b4.b_conclusion_where_no_later_value(country_data_tbl_ispar, metadata_automated_escwa)
        country_data_tbl_cols = ['Index_ID', 'Country', 'ISO', 'Series Name', 'KPI ID', 'year_used', 'most_common_year', 'most_common_year_pct',
                                 'Conclusion', 'Assessed']
        country_data_tbl_ispar = country_data_tbl_ispar[country_data_tbl_cols]
        country_data_tbl_ispar = b6.add_source_type(country_data_tbl_ispar, source_types)   # Batch 6

        # ISPAR input: fixed name without the run date, replaced on each run (by decision)
        output_path = output_path_for(args.out_dirs['ispar'], f"Profile_Input_ISPAR_{index_name}{OUTPUT_SUFFIX}", args.run_time, flat=True)
        sheets = {
            'Profile_counts': profile_ispar,
            'Older data table': country_data_tbl_ispar,
            COVERAGE_SHEET: country_coverage,   # Batch 2 Snippet 3 (last sheet; no Run Info in the ISPAR input, by decision)
        }
        ensure_new(output_path, allow_overwrite=True)
        write_dataframes_to_excel(
            sheets,
            output_path=output_path,
            freeze_header=True,
            autofit_columns=True,
            header_bold=True,
            add_borders=True,
            add_autofilter=True,
            index=False,
        )
        written.append(output_path)

        # Index Data Audit page: data for the platform team (utils/audit_page.py; package of 8 Dec 2026)
        a = audit or {}
        audit_index_id, audit_edition = edition_id or (index_id, '')
        audit_sheets = ap.audit_workbook(
            metadata_automated, kpi_review, country_coverage,
            index_id=audit_index_id, edition=audit_edition, index_key=uce_vintage or index_name, index_name=index_name,
            run_time=args.run_time, version=VERSION, run_id=manifest.get('run_id', ''), source_types=source_types,
            index_fields=a.get('index_fields'), metadata_path=a.get('metadata_path'), source_path=a.get('source_path'),
            manifest_file=manifest_file)
        ap.print_summary(audit_sheets)
        written.append(ap.write_workbook(audit_sheets, args.out_dirs['ispar'], index_name, args.run_time, OUTPUT_SUFFIX))

    ########################################
    #### Country profiles (ESCWA) Excel ####
    ########################################
    if args.write_profile:
        # Reference template (for Country Profile)
        diagnosis_assessment_template = pd.read_excel(args.template)

        # Static Tables
        summary_stats_all = profile_data_quality_summary(metadata_renamed, quality_cols)
        summary_stats_escwa = profile_data_quality_summary(metadata_automated_escwa.rename(columns=COL_RENAMES), quality_cols)
        summary_stats_kpi_profile = profile_quality_summary_table_pct100(metadata_renamed, quality_cols, groupby=['KPI ID', 'Series Name'], pct_only=True)   # Batch 2: 0-100

        index_title = index_name
        output_path = output_path_for(args.out_dirs['profile'], f"Profile_ESCWA_{index_title}{OUTPUT_SUFFIX}", args.run_time, args.flat)   # Snippet 3: run date in the name
        title = 'General Overview: Overall Quality of Index'

        # constant across every sheet, in the order they should be stacked
        static_tables = {
            'All Countries': summary_stats_all,
            'ESCWA Countries': summary_stats_escwa,
            f'{index_title} - KPI Quality (All Countries)': summary_stats_kpi_profile,
        }

        # Batch 2 Snippet 3: country sheets only for AVAILABLE countries
        country_iso_list = profile_isos_to_generate(country_coverage)

        ensure_new(output_path, args.flat)
        if country_iso_list:
            b6.write_country_sheets_to_excel(       # Batch 6: source_type in the Country Level tables
                metadata_renamed,
                kpi_year,
                diagnosis_assessment_template,
                country_iso_list,
                quality_cols,
                static_tables,
                source_types,
                output_path=output_path,
                index_title=index_title,
                title=title,
            )
            append_sheet(output_path, COVERAGE_SHEET, country_coverage)   # Batch 2 Snippet 3
            append_run_info(output_path, b8.run_info_df(manifest))   # Snippet 3
        else:
            # Batch 2 Snippet 3: no requested country is covered by this edition -> no country sheets;
            # the workbook states the coverage instead of being empty or broken
            print("No requested country is covered by this index edition: "
                  "country profile workbook contains the coverage table only.")
            write_dataframes_to_excel(
                {COVERAGE_SHEET: country_coverage, RUN_INFO_SHEET: b8.run_info_df(manifest)},
                output_path=output_path, freeze_header=True, autofit_columns=True,
                header_bold=True, add_borders=True, add_autofilter=True, index=False,
            )
        written.append(output_path)

    return written, results


def run_index(index_name, index_historical_kpi_data_path, index_simulator_data_path, args, manifest, gate=None):
    """One index. gate=None: --inputs legacy (v1.2 inputs). gate = utils.batch3_functions.GateResult of a runnable
    index-edition: the bundle of the Batch 3 gate feeds the engine. Returns the list of files written."""
    if gate is None:
        # Batch 10 (section 2): the legacy inputs name indices in the code (utils/index_files.py); not in v1.10
        raise ValueError('v1.10 reads the manifest in force only (no legacy inputs)')

    ##############################################
    #### Batch 3: validated input bundle #########
    ##############################################
    assert gate.runnable, f'{gate.vintage_code}: gate {gate.status} - the DQP must not run'
    bundle = gate.bundle
    blocked = gate.blocked_countries                     # {ISO: [reasons]}: no profile, BLOCKED_BY_GATE
    factors = gate.comparison_factors                    # {KPI: factor}: comparison only
    simulator_data = b3.drop_blocked_countries(bundle.simulator_data, blocked)
    historical_kpi_data_long = b3.drop_blocked_countries(bundle.historical_data, blocked)
    # Batch 9 (section 3): countries the index does not cover - no row, before any computation
    simulator_data = b9.drop_not_covered(simulator_data, gate.not_covered)
    historical_kpi_data_long = b9.drop_not_covered(historical_kpi_data_long, gate.not_covered)
    # Batch 10: identifier correspondences of the decisions register (historical id -> id of the raw file)
    historical_kpi_data_long = b10.apply_id_correspondence(historical_kpi_data_long, gate.id_map)
    kpi_key = gate.kpi_key

    # Batch 3: input file IDs, rules applied, factors, blocked countries, open questions -> 'Gate Provenance'
    gate_sheets = {b3.PROVENANCE_SHEET: b3.provenance_sheet(b3.provenance_record(gate, run_id=manifest['run_id']))}
    manifest = {**manifest, 'drive_ids': b8.drive_ids(gate),      # Batch 4: Drive IDs in Run Info (+ metadata files)
                'scope_info': b10.scope_info(gate, args.min_share, args.manifest_in_force,
                                             args.settings)}         # Batch 5/6/8/9/10

    written, results = run_dqp(index_name, simulator_data, historical_kpi_data_long, kpi_key, args, manifest,
                               uce_vintage=gate.vintage_code, comparison_factors=factors,
                               blocked_countries=blocked, gate_sheets=gate_sheets,
                               source_types=gate.source_types,    # Batch 6
                               audit=dict(index_fields=gate.index_fields, metadata_path=gate.metadata_path,
                                          source_path=gate.source_path),   # Index Data Audit page
                               **batch8_inputs(gate, args))       # Batch 8, 9, 10
    if args.db_diagnostic:
        written += db_diagnostic(index_name, gate, kpi_key, results, args, manifest)
    return written


def score_only_notice(gate, args):
    """Index Data Audit page: a score-only edition (OUT_OF_SCOPE, score_only yes) shows the notice; with --ispar its
    workbook Profile_Input_ISPAR_v2_<index>.xlsx holds the sheet Edition (index-level fields). Returns the files."""
    if not args.write_ispar or (gate.index_fields or {}).get('score_only') != 'yes':
        return []
    sheets = ap.notice_workbook(index_id=gate.index_id, edition=gate.edition, index_key=gate.vintage_code,
                                index_name=gate.index_name, run_time=args.run_time, version=VERSION,
                                index_fields=gate.index_fields, metadata_path=gate.metadata_path,
                                manifest_file=args.manifest_in_force.path)
    return [ap.write_workbook(sheets, args.out_dirs['ispar'], gate.index_name, args.run_time, args.suffix)]


def batch8_inputs(gate, args=None):
    """run_dqp arguments of Batches 8, 9 and 10 from the gate result: edition year, declarations, KPIs not compared,
    countries not covered; bounds of the metadata, settings and the manifest in force (args of the run)."""
    out = dict(edition_year=int(gate.edition), declarations=gate.declarations,
               not_reconciled=gate.not_reconciled, edition_id=(gate.index_id, gate.edition),
               not_covered=gate.not_covered, bounds=gate.bounds)
    if args is not None:
        out.update(whole_share=args.settings[b10.WHOLE_SHARE_SETTING],
                   n1_include_not_compared=args.settings[b10.N1_SETTING],
                   manifest_file=args.manifest_in_force.path)
    return out


def db_diagnostic(index_name, gate, kpi_key, results, args, manifest):
    """Same engine on the latest ISPAR DB data, compared with the manifest result (diagnostic only; meaningful only
    when this edition is the latest vintage in the DB)."""
    print('\n' + '-' * 60 + f'\nDB DIAGNOSTIC (latest ISPAR DB, diagnostic only): {gate.vintage_code}\n' + '-' * 60)
    db_sim, db_hist = b3.load_db_data(kpi_key['KPI ID'].tolist(), args.db_env)
    db_sim = b3.drop_blocked_countries(db_sim, gate.blocked_countries)
    db_hist = b3.drop_blocked_countries(db_hist, gate.blocked_countries)
    db_sim = b9.drop_not_covered(db_sim, gate.not_covered)              # Batch 9
    db_hist = b9.drop_not_covered(db_hist, gate.not_covered)
    db_hist = b10.apply_id_correspondence(db_hist, gate.id_map)        # Batch 10
    _, db_results = run_dqp(index_name, db_sim, db_hist, kpi_key, args, manifest, uce_vintage=gate.vintage_code,
                            comparison_factors=gate.comparison_factors, blocked_countries=gate.blocked_countries,
                            write=False, source_types=gate.source_types, **batch8_inputs(gate, args))
    out = output_path_for(args.out_dirs['metadata'], f'DB_Diagnostic_{index_name}{args.suffix}', args.run_time, args.flat)
    ensure_new(out, args.flat)
    sheets = b3.db_comparison_sheets(results, db_results, gate)
    sheets[RUN_INFO_SHEET] = b8.run_info_df(manifest)
    write_dataframes_to_excel(sheets, output_path=out, freeze_header=True, autofit_columns=True, header_bold=True,
                              add_borders=True, add_autofilter=True, index=False)
    print(f"DB diagnostic -> {out}")
    return [out]


def notebook_args(*, escwa_only, country_ref, fix_iso, countries, db_env='prod'):
    """Settings run_dqp(write=False) needs, from the notebook's variables (notebook DB-diagnostic cell)."""
    from types import SimpleNamespace
    return SimpleNamespace(escwa_only=escwa_only, suffix='', country_ref=country_ref, fix_iso=fix_iso,
                           countries=countries, db_env=db_env,
                           write_metadata=False, write_ispar=False, write_profile=False)


def main(argv=None):
    utf8_console()
    parser = build_parser(__doc__)
    g = parser.add_argument_group('batch 3 and 10 (manifest in force and gate)')
    g.add_argument('--manifest', metavar='NAME_OR_FILE',
                   help='Manifest to run on: a file name or Drive id of manifest_register.csv, or the path of a file '
                        '(found in the register by its name). Default: the one manifest in_force of the register, '
                        'read on G: by its Drive id. A manifest absent from the register or not in_force is refused')
    g.add_argument('--drive-root', default='G:/', metavar='DRIVE',
                   help='Drive letter of Google Drive for Desktop (default: G:/). The manifest files are read there, '
                        'found by their Drive file ID')
    g.add_argument('--gate-only', action='store_true',
                   help='Run the gate for the page editions and write the gate summary; no DQP')
    g.add_argument('--db-diagnostic', action='store_true',
                   help='Also run the DQP on the latest ISPAR DB data and compare (diagnostic only; needs .env)')
    g.add_argument('--suffix', default='',
                   help="Output file name suffix (default: none)")
    g = parser.add_argument_group('batch 2 (country audit and coverage)')
    g.add_argument('--countries', nargs='+', metavar='ISO',
                   help='Countries to check coverage for and profile (default: the 21 ESCWA member States of the '
                        'country groups reference)')
    g.add_argument('--country-reference', type=Path, metavar='FILE',
                   help=f"Country reference workbook for the country-code audit and ISO correction "
                        f"(default: <data-root>/Reference Data/{COUNTRY_REFERENCE_NAME})")
    g.add_argument('--no-country-reference', action='store_true',
                   help='Country-code audit without the reference (canonical check NOT_CHECKED, no ISO correction)')
    g.add_argument('--no-iso-fix', dest='fix_iso', action='store_false',
                   help='Audit only: keep the country codes as in the files (default: alias codes are corrected '
                        'to the canonical code before matching)')
    args = parser.parse_args(argv)
    if args.from_db:
        sys.exit('--from-db replaced the inputs in the legacy mode, which v1.10 does not have. The DB is a '
                 'diagnostic comparison: use --db-diagnostic.')
    args = b3.resolve_manifest_args(args)
    if args.db_diagnostic:
        from dotenv import load_dotenv, find_dotenv
        env_path = find_dotenv(usecwd=True)
        if not env_path:
            sys.exit('--db-diagnostic: no .env file found in the current directory or its parents')
        load_dotenv(env_path, override=True)
    args.countries = [c.strip().upper() for c in args.countries] if args.countries else None
    if args.no_country_reference:
        args.country_ref, args.country_ref_files = None, []
    else:
        args.country_reference = args.country_reference or args.data_root / 'Reference Data' / COUNTRY_REFERENCE_NAME
        if not args.country_reference.is_file():
            sys.exit(f'Country reference not found: {args.country_reference}')
        args.country_ref = load_country_reference(args.country_reference)
        args.country_ref_files = [args.country_reference]

    # Snippet 3: settings that change results are part of the fingerprint
    def stamp_inputs(args, index_name):
        return [file_input('country_reference', f) for f in args.country_ref_files]

    def stamp_options(args, index_name, uce_vintage=None):
        return {'a1_logic': 'bounds of the calculation metadata (Batch 10)',
                'vintage': uce_vintage,
                'manifest': args.manifest_in_force.file_name,
                'requested_countries': ','.join(args.countries) if args.countries else 'ESCWA members',
                'inputs': 'manifest'}

    return b10.run_manifest_batch(run_index, args, __file__, VERSION, stamp_inputs, stamp_options,
                                  on_out_of_scope=score_only_notice)


if __name__ == '__main__':
    sys.exit(main())
