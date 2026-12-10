# Metadata Automation (v1.9)

Two ways to run the same thing:

- **Notebook:** `Metadata Automation v1.9.ipynb` runs one index at a time. Set the options in the **Setup** cell, then run all cells.
- **Script:** `metadata_v1.9.py` runs every index (or the ones you name) in one go, using command-line flags.

Both produce the same outputs for the same settings.

---

## Quick start (script)

```
python metadata_v1.9.py --list                        # which indices exist, and whether their files are readable on G:
python metadata_v1.9.py --gate-only                   # check every index's input files, don't run anything else
python metadata_v1.9.py                               # run every index, metadata file only
python metadata_v1.9.py --index FII_2025 --all-outputs
python metadata_v1.9.py --inputs legacy --index index_9
```

---

## Options

### Where the input files come from

| Script flag | Notebook setting | What it does to the input |
|---|---|---|
| `--inputs manifest` (default) | `input_source = 'manifest'` | Reads the two files (historical + simulator) listed for the index in `Reference Data/DQP Manifest/current23_manifest.csv`, straight from Google Drive. Files are checked by the **gate** first (see below). |
| `--inputs legacy` | `input_source = 'legacy'` | Reads the old way: file names from `utils/index_files.py` (script) or `data_files_dict` (notebook), from the `Historical` and `Simulator Data` folders. No gate. Ad-hoc runs only. |
| `--drive-root G:/` | `drive_root = 'G:/'` | Drive letter where Google Drive for Desktop is mounted. Manifest only. |
| `--from-db` / `--db-env prod` | `read_from_db = True` / `db_env` | Pulls the historical and simulator data from the database instead of Excel. **Legacy only.** Needs a `.env` file. |
| `--db-diagnostic` | `db_diagnostic = True` | Manifest only. Runs a second time on the latest DB data and writes a comparison file. Does not change the main result. Needs a `.env` file. |
| `--hist FOLDER`, `--sim FOLDER` | (folders in `data_path`) | Legacy only. Use different folders for the historical/simulator files. |
| `--data-root FOLDER` | `data_path` | Base data folder. Default `C:/Users/alfon/Desktop/UN/Data`. |
| `--gdrive` | `use_gdrive = True` | Uses the shared `ISPAR Team Shared/Metadata Automation` folder for data **and** outputs. |

### Which indices to run

| Script flag | Notebook setting | What it does |
|---|---|---|
| `--index NAME [NAME ...]` | `index_name = '...'` | Only run these. Manifest accepts `index_1024`, `FII_2025`, or `1024`. An index with several editions in the manifest is named `index_<id>_<edition>` (e.g. `index_1027_2024`, `index_1027_2025`). Legacy needs a key from the file list (e.g. `index_9`). Script default: all indices. |
| `--list` | — | Prints the indices and whether their files are found, then exits. |
| `--gate-only` | — | Runs only the input checks and writes `Gate_Summary_<date>.xlsx`. |
| `--stop-on-error` | — | Stop the whole batch at the first failing index (default: keep going). |

### The gate (manifest only, always on)

Before anything runs, each index is checked in two steps.

**1. Scope (Batch 5 and Batch 6).** First the Batch 5 test: the `indicators` sheet of the index's metadata file (manifest role `metadata`) is read. If 90 % or more of the indicators are scores used as they are (normalization `none`, no goalposts), the index gets no profile:

- **OUT_OF_SCOPE:** skipped before its data files are read; nothing is written (shows `OUT OF SCOPE` in the batch summary; the notebook stops at Setup).
- **IN_SCOPE:** goes on to the gate.
- **NOT_ESTABLISHED:** no metadata file in the manifest yet; goes on to the gate as before.

The 90 % threshold is `min_share` in `Reference Data/DQP Manifest/scope_parameters.csv`. The gate summary has three columns for it: `scope`, `scope_indicators`, `scope_without_normalization_and_goalposts`.

Then the source fields (Batch 6, v1.6). If the manifest has a `source_metadata` file for the index, it is read. Its first sheet gives each indicator's `source_type` and its sheet `Index` gives `score_only` / `score_reason` / `score_scale`. **The field decides:** `score_only` = yes means OUT_OF_SCOPE and = no means IN_SCOPE, whatever the test says. An index that is not tagged keeps the test's result. Seven more gate-summary columns: `score_only`, `score_reason`, `score_scale`, `n_score`, `n_indicators`, `scope_in_force`, `scope_check`. Indices where the field and the test disagree are listed at the end of the run (nothing is stopped). Errors in the source metadata file (unreadable, missing column, a value not in `Reference Data/DQP Manifest/source_field_values.csv`, ...) give `GATE_ERROR`.

Batch 7 (v1.7) changes no code. It brings twelve `source_metadata` files in place of the five of Batch 6. GTMI_2022 becomes OUT_OF_SCOPE by its field (the only index where the field and the test disagree), and the same ten indices run.

**2. Gate.** The two data files are checked.

- **PASS / PASS_APPROVED_RULE:** the index runs.
- **PASS_KPI_NOT_RECONCILED (Batch 8, v1.8):** the gate's only open findings are indicators it could not reconcile with their series. The index runs. An indicator listed in `Reference Data/DQP Manifest/kpi_not_reconciled.csv` is not compared (`kpi_not_reconciled` = yes); any other one is compared as usual and shows in the `KPI_review` sheet.
- **REVIEW / HOLD:** the index is skipped (shows `BLOCKED` in the batch summary; the notebook stops at Setup).

The gate can also change the input:

- **Blocked countries** are removed before matching. They get no profile and show as `BLOCKED_BY_GATE` in the `Country Profile Coverage` table.
- **Comparison factors** (e.g. FII 2025, KPI 1332 ×100) multiply the historical value *only when comparing* it to the simulator value. The stored value is not changed. From v1.8 the factors in force are those of `Reference Data/DQP Manifest/factors.csv`; a warning is printed if the gate's approved rules give something else.

### Matching and categories (Batch 8, v1.8)

Rules: `Changes/Batch_8/SPECIFICATION.md`. Code: `utils/batch8_functions.py`.

- **Matching.** Each index value is compared with every year of the country's series, in exact decimals. The first test that holds gives the `match`: `identical` (same after rounding to the decimals of the coarser figure), `truncated` (one figure is the other cut to fewer decimals), `close` (within 1 %). Identical and truncated need two significant digits of the index value. Other values of `match`: `cap` (A1), `none`, `no index value`, `not compared`.
- **Year used** (`year_inferred`): the most recent year found, whatever the match. An A1 record has no year used.
- **A or B.** `year_ref` is the most recent identical or truncated year, else the most recent close year; it counts the reference years of the indicator (`a_years_from`). `floor_year` = edition year − 4. A when the year used is at or after the later of the two, B otherwise, with `b_reason`: `behind` (older than for most countries) or `common_old` (the year of most countries, but old).
- **`page_category`** for every cell of the raw file: A, B, C (no match, the source has a recent figure), D (no match and the source is old or empty; and every declared estimate), F (no index value, figures at the source), G (neither), NA (declared not applicable, not counted). `recent_from` is the year from which a source figure counts as recent.
- **Declarations.** If the manifest has the provenance file of the index (role `uce_output`, title `provenance_*.xlsx`), its sheet `provenance` gives `declared` (`not_applicable`, `estimate`, `calculation_value`). Where the publisher's calculation value differs from the published value, the calculation value is compared and the published one is kept in `published_value`.
- **Indicators without a usable series:** `kpi_no_series` (no row in the historical file) and `kpi_not_reconciled`. They are not compared: C with an index value, G without.
- **`note_ids`:** Y11, X6a, X6b, X6c, X1, X2, SO1, separated by `;`.
- **Old bucket columns.** `A_total` and `B_total` follow the new rule. C, D, E, F, G are the Batch 4 buckets on the new matching, so they are not the same as `page_category` C, D, F, G. `bucket_batch4` is the Batch 4 bucket before the floor, for information.
- **`KPI_review` sheet:** one row per indicator with a series: reference years, flags F1 (low two-year coverage), F2 (top years not consecutive), F3 (most common year old), F4 (fewer than half of the countries equal to the source), `situation` and examples. The flags decide nothing; read the sheet at each run.
- A manifest row with a `local_path` is read from that path instead of G: (used for the constructed test edition TEST 2026).

### Countries not covered, carried-forward values, the country's series (Batch 9, v1.9)

Rules: `Changes/Batch_9/DQP_Batch9_release1.1_2026-12-08/SPECIFICATION.md`. Code: `utils/batch9_functions.py`.

- **Countries not covered by the index.** When the provenance file says the index itself is `not_applicable` to a country (a `structure` row with the index id), that country's rows are removed before anything is computed: it has no row and is in no count. A requested country removed this way shows `NOT_COVERED` in the coverage table with the reason. PHDI 2024: 38 countries.
- **Declared estimates at the score stage.** `group_mean` or `publisher_imputed` at the score stage on an empty raw cell is a declared estimate (`page_category` D).
- **`carried_forward`, `carried_since`.** For an A or B cell with a year used: the earliest year from which the country's series holds the same figure as in the year used, without a gap (figures compared at 15 significant digits). Empty when the figure of the year before is different or missing.
- **The country's series** (after the factor): `first_year_at_source`, `latest_value_at_source`, `closest_value_at_source` / `closest_year_at_source` (the figure nearest the index value; on a tie the more recent year), `later_at_source` (yes when the source has a figure after the year used of an A or B cell).
- These columns are at the end of the `Metadata_automated` sheet. They change no category or count.

### Countries

| Script flag | Notebook setting | What it does to the input |
|---|---|---|
| `--escwa-only` | `only_escwa_countries = True` | Metadata sheet, summary stats and long data are cut down to the 22 ESCWA members. |
| `--countries ISO [ISO ...]` | `requested_countries = ['SOM']` | Which countries get coverage checks and country profiles. Default: the 22 ESCWA members. |
| `--country-reference FILE` | `country_reference_file` | Country list used to check ISO codes. Default is in `Reference Data`. |
| `--no-country-reference` | `use_country_reference = False` | Skip checking codes against the reference. Also turns off ISO fixing. |
| `--no-iso-fix` | `fix_iso = False` | Keep country codes exactly as they are in the files. Default: alias codes (e.g. `KSV`, `PES`) are changed to the standard code before matching. |

### Cap/floor bounds (bucket A1)

| Script flag | Notebook setting | What it does |
|---|---|---|
| (default) | `USE_UCE_BOUNDS = True` | A1 uses the cap/floor values from the UCE bounds CSV. |
| `--legacy-a1` | `USE_UCE_BOUNDS = False` | A1 uses the old logic: the cap is guessed from the simulator data. |
| `--uce-csv FILE` | `UCE_BOUNDS_CSV` | Use a different bounds CSV. |

With manifest inputs, the bounds are looked up by the manifest's vintage code (e.g. `GDI_2025`). With legacy inputs, they're looked up in `uce_vintage_dict` / `UCE_VINTAGES`. If the vintage is `None`, no A1 is assigned for that index.

### Outputs

| Script flag | Notebook | Output |
|---|---|---|
| (default on) `--no-metadata` to turn off | always | `Metadata_Automation_<index>_<date>.xlsx` |
| `--ispar` | ISPAR input cell | `Profile_Input_ISPAR_<index>.xlsx` (no date, replaced each run) |
| `--profile` | Country profile cell | `Profile_ESCWA_<index>_<date>.xlsx` (needs the template) |
| `--all-outputs` | — | Same as `--ispar --profile` |
| `--out FOLDER` | `output_folder` | Put every output in one folder |
| `--no-date` (or `--flat`) | `use_date_in_filename = False` | Old names with no date. Earlier files are **overwritten**. |
| `--suffix TEXT` | `output_suffix` | Adds text to the end of the output file names |
| `--template FILE` | `diagnosis_assessment_template_path` | Template for country profiles |

Also written automatically:
- `Gate_Summary_<date>.xlsx`: one per manifest run, in the metadata folder.
- `Source_Types_<date>.xlsx`: one per manifest run, beside the gate summary. One row per index and indicator (indices with a source metadata file).
- `DB_Diagnostic_<index>_<date>.xlsx`: only with `--db-diagnostic`.

If you run more than once in a day, file names get `_2`, `_3`, and so on. Every workbook ends with a `Run Info` sheet (run time, version, input files, settings). Metadata workbooks from manifest runs also have a `Gate Provenance` sheet.

Rows per country and indicator (`Metadata_automated`, `Older data table`, the `Country Level` tables of the country profiles) have a `source_type` column after `KPI ID`. It is empty when not set and never defaults to `hard_data`. It does not change any bucket or count.

---

## Options that change the numbers

Most options only control which files are read, which indices run, and where outputs go. These ones can change the results:

- `--escwa-only`: summary stats cover ESCWA countries only.
- `--legacy-a1` / `--uce-csv`: change which records land in bucket A1.
- `--no-iso-fix` / `--no-country-reference`: alias codes no longer match, so some countries can move buckets.
- `--inputs` / `--from-db`: a different data source can mean different values.
- Gate blocked countries and comparison factors: applied automatically, not toggled by a flag.
- `factors.csv`, `kpi_not_reconciled.csv` and the provenance file of the manifest (v1.8): applied automatically.
- Countries the provenance file declares not covered by the index (v1.9): removed automatically.
