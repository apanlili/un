# Metadata Automation (v1.10)

Two ways to run the same thing:

- **Notebook:** `Metadata Automation v1.10.ipynb` runs one index at a time. Set the options in the **Setup** cell, then run all cells.
- **Script:** `metadata_v1.10.py` runs every index edition of the page (or the ones you name) in one go, using command-line flags.

Both produce the same outputs for the same settings.

---

## Quick start (script)

```
python metadata_v1.10.py --list                       # the files of the manifest in force, and whether they are readable on G:
python metadata_v1.10.py --gate-only                  # check every page edition's input files, don't run anything else
python metadata_v1.10.py                              # run every page edition, metadata file only
python metadata_v1.10.py --index FII_2025 --all-outputs
python metadata_v1.10.py --manifest shared_manifest_2026-12-08a.csv   # refused: superseded
```

---

## Options

### Where the input files come from

| Script flag | Notebook setting | What it does to the input |
|---|---|---|
| (always, v1.10) | `input_source = 'manifest'` | Reads the files listed for the index edition in the **manifest in force**, straight from Google Drive, each checked against the SHA-256 the manifest gives. Files are checked by the **gate** first (see below). The legacy inputs (`--inputs legacy`, `data_files_dict`) are not in v1.10: they named indices in the code. |
| `--manifest NAME_OR_FILE` | `manifest = None` | Default: the one `in_force` row of `Reference Data/DQP Manifest/manifest_register.csv`, read on G: by its Drive id. A name or Drive id of the register, or the path of a file, picks another one; it is refused unless `in_force` (Batch 10). |
| `--drive-root G:/` | `drive_root = 'G:/'` | Drive letter where Google Drive for Desktop is mounted. Manifest only. |
| `--db-env prod` | `db_env` | Database environment of `--db-diagnostic`. |
| `--db-diagnostic` | `db_diagnostic = True` | Manifest only. Runs a second time on the latest DB data and writes a comparison file. Does not change the main result. Needs a `.env` file. |
| `--data-root FOLDER` | `data_path` | Base data folder. Default `C:/Users/alfon/Desktop/UN/Data`. |
| `--gdrive` | `use_gdrive = True` | Uses the shared `ISPAR Team Shared/Metadata Automation` folder for data **and** outputs. |

### Which indices to run

| Script flag | Notebook setting | What it does |
|---|---|---|
| `--index NAME [NAME ...]` | `index_name = '...'` | Only run these. Accepts `index_1024`, `FII_2025`, `1024` or `1024/2025`. An index with several editions on the page is named `index_<id>_<edition>` (e.g. `index_1027_2024`, `index_1027_2025`). Script default: every edition of `page_scope.csv` that has a raw and a historical file in the manifest (v1.10). |
| `--list` | — | Prints the files of the manifest in force and whether they are found, then exits. |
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
- **PASS_KPI_NOT_RECONCILED (Batch 8, v1.8):** the gate's only open findings are indicators it could not reconcile with their series. The index runs. An indicator listed as `not_compared` in `Reference Data/DQP Manifest/decisions_register.csv` (v1.10; `kpi_not_reconciled.csv` in v1.8 and v1.9) is not compared (`kpi_not_reconciled` = yes); any other one is compared as usual and shows in the `KPI_review` sheet.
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

### Nothing about indices in the code, one manifest in force (Batch 10, v1.10)

Rules: `Changes/Batch_10/DQP_Batch10_release1.0_2026-12-14/SPECIFICATION.md`. Code: `utils/batch10_functions.py`. Notes: `Changes/Batch_10/notes.md`.

Four data files in `Reference Data/DQP Manifest` decide what used to be written in the code. A non-programmer can update them; an update of the indices needs no code change.

| File | What it decides |
|---|---|
| `manifest_register.csv` | Each manifest with its Drive id, SHA-256 and status. The run uses the one `in_force`; a manifest absent from the register, `superseded`, or whose SHA-256 differs is **refused** (exit code 4). Two rows `in_force`: name one with `--manifest`. |
| `page_scope.csv` | The index editions of the Index Data Audit page: the editions that run. Editions of the manifest that are not on it are listed as "not on the page"; editions on it without a raw or historical file as "not read" (run log, gate summary). |
| `decisions_register.csv` | `not_compared` indicators (replaces `kpi_not_reconciled.csv`) and `id_correspondence` (an id of the historical file read as the id of the raw file, e.g. BTI 1244 -> BTI_Q13F). Another `kind` stops the run. |
| `settings.csv` | `WHOLE_PUBLICATION_SHARE` (0.95) and `N1_INCLUDE_NOT_COMPARED` (no). |

- **The manifest in force** is read as it is on Drive (all its rows; the `uce_output` rows other than `provenance_*.xlsx` are not inputs). Its name and SHA-256 are printed, and written in each `Run Info` sheet and the gate summary.
- **Each input file is checked against the SHA-256 of the manifest** before it is read. A difference stops the run with the file's name (`STOPPED`, exit code 3). A file without a SHA-256 in the manifest is read, with a warning, and listed in `Run Info` ("Inputs without a SHA-256 in the manifest").
- **Floors and caps** are read from the calculation metadata of the edition (sheet `indicators`, column `transform`): `min(x,c)` is a cap, `max(x,c)` a floor, each step of a chain such as `max(x,a); min(x,b); log(x+c)` read on its own; other transforms are not bounds. Any other form with `min(`/`max(` is flagged and not used. The A1 rule is unchanged (index value on the bound, source beyond it). The UCE bounds extract, `UCE_VINTAGES` and the reviewed A1 list are no longer used; the columns keep their names `uce_floor`, `uce_cap`, `uce_semantics` (the transform).
- **Rounded as published.** For an indicator whose index values are whole numbers in at least 95 % of its cells, a pair that is not already identical becomes `identical` when the index value is a whole number equal to the source figure rounded to the nearest whole number (a half to the even number, as in the expected tables: 124.5 gives 124, 520.5 gives 520). WPS 2025, KPI 1580: 58 cells change category.
- **`source_carried_since`** (new column, after those of Batch 9): on page category C rows of compared indicators, the earliest year from which the source holds its latest figure without a gap (15 significant digits); empty otherwise.
  On the Index Data Audit page it is a column of the sheet `Cells` and fills note N1 in the table "Check the figure used" (box 3): "The international source reports the same figure for {source_carried_since}–{latest year}…", in place of N2–N4 (`utils/audit_view.py`, `check_note`). Workbooks of v1.9 and older have the column empty.

### Index Data Audit page (data for the platform team, 11 Dec 2026, updated 14 Dec)

Package: `Changes/Index Profile data changes/Index_Data_Audit latest update` (notes and decisions in its `notes.md`). Code: `utils/audit_page.py`. Check: `Changes/Index Profile data changes/check_audit_page.py`.

- **Output:** `Profile_Input_ISPAR_v2_<index>.xlsx`, one per index edition, in the ISPAR input folder (script `--ispar` or `--all-outputs`; notebook cells "Country Profile Input into ISPAR v2"). No date in the name; replaced each run.
- **What it holds: only what changes** (14 Dec, later). The texts the rules choose or build (`Page texts`: conclusion, line F6, box 2 explanation, notes of each box), the table cells (`Box tables`, `Recent`, `Years`, `Pillars`, `Compare`), the structure tree (`Tree`: one row per indicator with the levels above it in `level_1`, `level_2` ..., depths differing by index and branch, and its `box`; the page counts S1b), and the names and counts the page's templates take (`Countries`: `country`, `country_in_text` and the box counts; `Edition`: index names, years, date, notice fields). Fixed texts (box titles and lines, captions, links, legend, foot, table headers, labels) and templates ("How {country} compares", "Show the {n} indicators" ...) are the web team's, from the texts file by code. Tables have no header row: their columns are named after the titles of the table's header code (T1-T9, a fixed order: `indicator`, `year_used`, `ref_years` ...), the small chart in `chart_*`; `label_code` beside the indicator name, `note` under it. `Box tables` has one row per indicator with `pillar` and `pillar_text` (the S2a header, shown where the pillar changes). The web team filters by `ISO` and `lang` (en, ar) and sorts by `order`. `Cells` (release values) is kept for the checks only; `Columns` describes every column. Built by `utils/audit_view.py` from the data sheets of `utils/audit_page.py` (which are not written).
- **Texts and names:** every wording is read from the texts file of the package by its code, and the codes are chosen by the rules of the data map (`utils/audit_view.py`, conclusion in `utils/audit_texts.py`); names from the reference inputs. English numbers in words from one to twenty in sentences; Arabic in figures, its form (one, two, three to ten, eleven and more) chosen by content. An Arabic cell stays empty while a name in it has no Arabic. A change of wording or of a name reaches the page at the next run.
- **Score-only editions** (OUT_OF_SCOPE, `score_only` yes, e.g. BTI 2026) get `Read me`, `Columns`, `Edition` (the notice's index names, scale, counts and `score_reason`, which picks its two paragraphs) `Countries` (the names of the 21 ESCWA members, for the title and heading templates F1, F2) and `Page texts` (the notice written in full: `main` = SO2, `body` = SO3 and the two paragraphs `score_reason` picks, one per line).
- **Country groups:** the newest approved `country_groups_<version>.csv` of the UCE (Drive inputs folder, else the copy in the package folder). Its 21 ESCWA member States are also the default requested countries (the Comoros is not a member; `utils/index_files.ESCWA_MEMBERS`, 22 codes, is kept for the older versions).
- **Check:** `python "Changes/Index Profile data changes/check_audit_page.py" <folder> --release <acceptance folder>` compares the workbooks with the test cases of the package (box counts, and every coded text of the nine plan pages, sheet Expected texts, against the page as the web team builds it: the workbook cells plus the fixed texts and filled templates, `as_shown`), with the release cells files, and checks that every column is described in `Columns` and holds only its allowed values.
- **Guide for the developer:** `python "Changes/Index Profile data changes/make_guide.py"` writes `page_wiring.html` (Lebanon GII 2026: each section with one example of each kind of row, an arrow from each cell that changes, fixed texts grey with their code, templates with their values wired), each wiring list citing the DQP data map of 8 Dec (column Data map: D01-D24, text codes, fields) and `page_wiring.xlsx` (the same as a checklist, with a sheet "Not in the data map"); with `--iso SOM --case SOM_EGDI_2024 --refpage zip --out page_wiring_egdi.html` the Somalia EGDI 2024 version.

### Countries

| Script flag | Notebook setting | What it does to the input |
|---|---|---|
| `--escwa-only` | `only_escwa_countries = True` | Metadata sheet, summary stats and long data are cut down to the 21 ESCWA member States (country groups reference). |
| `--countries ISO [ISO ...]` | `requested_countries = ['SOM']` | Which countries get coverage checks and country profiles. Default: the 21 ESCWA member States of the country groups reference. |
| `--country-reference FILE` | `country_reference_file` | Country list used to check ISO codes. Default is in `Reference Data`. |
| `--no-country-reference` | `use_country_reference = False` | Skip checking codes against the reference. Also turns off ISO fixing. |
| `--no-iso-fix` | `fix_iso = False` | Keep country codes exactly as they are in the files. Default: alias codes (e.g. `KSV`, `PES`) are changed to the standard code before matching. |

### Cap/floor bounds (bucket A1)

From v1.10 the bounds are those of the calculation metadata of the edition (see Batch 10 above). There is no option: `--legacy-a1` and `--uce-csv` (v1.9 and older) are gone. An edition without a metadata file in the manifest has no bound, so no A1.

### Outputs

| Script flag | Notebook | Output |
|---|---|---|
| (default on) `--no-metadata` to turn off | always | `Metadata_Automation_<index>_<date>.xlsx` |
| `--ispar` | ISPAR input cell | `Profile_Input_ISPAR_<index>.xlsx` (no date, replaced each run) |
| `--ispar` | ISPAR v2 cells | `Profile_Input_ISPAR_v2_<index>.xlsx`: data of the Index Data Audit page (no date, replaced each run) |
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
- The `transform` column of the calculation metadata (v1.10): decides which records land in bucket A1.
- `--no-iso-fix` / `--no-country-reference`: alias codes no longer match, so some countries can move buckets.
- `--manifest`: a different manifest (only one `in_force` of the register runs).
- Gate blocked countries and comparison factors: applied automatically, not toggled by a flag.
- `factors.csv`, `decisions_register.csv` (v1.10; `kpi_not_reconciled.csv` before) and the provenance file of the manifest (v1.8): applied automatically.
- `settings.csv` (v1.10): `WHOLE_PUBLICATION_SHARE` changes which pairs are identical; `N1_INCLUDE_NOT_COMPARED` which rows get `source_carried_since`.
- Countries the provenance file declares not covered by the index (v1.9): removed automatically.
