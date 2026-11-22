# DQP Batch 3 — integration notes (Metadata Automation v1.3)

Package integrated: `ISPAR_DQP_Batch3_Architecture_v1.5_2026-11-16`. Its run-time code is copied unchanged into `utils/batch3_package/`; its manifest and rules are in `<data root>/Reference Data/DQP Manifest/`; the full package (tests, evidence, documents) stays in `Changes/Batch_3/`.
Batch 1 and Batch 2 are kept. Matching, classification and profile code are unchanged except where listed below.

## Files

| File | What |
|---|---|
| `Metadata Automation v1.3.ipynb` | Notebook, one index-edition per run (`input_source = 'manifest'`) |
| `metadata_v1.3.py` | Script mirror of the notebook, all index-editions in one run |
| `utils/batch3_functions.py` | All Batch 3 code, kept apart from the Batch 1/2 utils: files found on G: by Drive ID, `prepare_checked`, engine tables, matching with factors, coverage with blocked countries, provenance, gate summary, DB diagnostic |
| `utils/batch3_package/` | Run-time code of the shared package (dqp_precheck, ispar_architecture, ispar_reference) and its 4 country-code snapshots, unchanged |
| `Reference Data/DQP Manifest/` | `current23_manifest.csv`, `compiled_rules.csv`, `executable_rule_projection.csv`, `approved_provisional_kpi_ids.csv`, `current23_gate_status_v1.5.csv` (data root, local or shared Drive) |
| `Changes/Batch_3/check_batch3.py` | Acceptance checks for the review (package tests, blocked country, factor, FII 1332, gate of the 23); not needed to run the DQP |
| `metadata_v1.2.py` | Previous script, renamed from `metadata_batch2.py` (unchanged) |

## How the input is chosen

- `--inputs manifest` (default) reads only the two files named in `Reference Data/DQP Manifest/current23_manifest.csv` for each index-edition.
- Each file is read **where it is on Drive**, with no copies, in line with the single source-of-truth folder. Its Drive file ID is looked up in the local database of Google Drive for Desktop, which gives the file's path on G:, and its size is checked against Drive's. The provenance records the ID, the path read and the sha256.
- `data_files_dict`, folder searches and the `index_<id>.xlsx` copies are not read.
- `--inputs legacy` keeps the v1.2 behaviour for ad-hoc runs. On the same files it gives the same output as v1.2: checked on index_9, index_1024 and index_1036, every sheet matched.

Setup for each user (once):
1. Install Google Drive for Desktop and sign in with the account the files are shared with.
2. In Drive on the web, add these folders to My Drive as shortcuts (folder name → Organize → Add shortcut → My Drive):
   - "02 Indices" (the source-of-truth folders);
   - "20261112_Corrected";
   - "ISPAR Team Shared".
3. Run `python metadata_v1.3.py --list`. It shows which manifest files are readable on G:, which folders are still missing, and which files are not shared with the account.

When the manifest changes (a new package), replace the files of `Reference Data/DQP Manifest/` (local and on the shared Drive) and run `--list` again. If the package code changes too, replace `utils/batch3_package/`. If a file disappears or moves out of reach, that index-edition stops with "not found" and the others run; an old copy is never used.

## Running

```
python metadata_v1.3.py --gate-only            # gate of the 23 + Gate_Summary_<date>.xlsx
python metadata_v1.3.py --all-outputs          # gate, then the DQP for every runnable index-edition
python metadata_v1.3.py --index FII_2025 --all-outputs
python Changes/Batch_3/check_batch3.py         # acceptance checks
```

## Where each review item is

| Review item | Evidence |
|---|---|
| The package test scripts print PASS | `check_batch3.py` step 1 (six scripts in v1.5, including `test_v1_5.py`) |
| Gate status and blocked countries of the 23 | `Gate_Summary_<date>.xlsx`: sheets `Gate by index-edition` and `Reference check` (against `current23_gate_status_v1.5.csv`); also `check_batch3.py` step 5 |
| A REVIEW index-edition is blocked while the others run | Batch summary: `BLOCKED gate REVIEW …` for WPS 2025, GTMI 2022, IIAG 2024 and GII 2026; the others continue |
| A blocked country is reported as BLOCKED_BY_GATE with no profile | `check_batch3.py` step 2. A synthetic index goes through the real gate with a column "Somalia" that has no code: SOM is blocked, has no row in the metadata or ISPAR input and no profile sheet, and the coverage table gives the reason. The manifest files currently have no blocked country (v1.5 evidence). |
| FII 2025 KPI 1332 buckets | `check_batch3.py` step 4, against `current23_matching_with_without_factors_v1.4.csv` |
| Input file IDs and rules applied are saved with each run | `Gate Provenance` sheet in the metadata workbook (file IDs, sha256, gate status, rules applied, factors, blocked countries, open questions). It is the second-to-last sheet, before `Run Info`. The full list of findings for all index-editions is in `Gate_Summary_<date>.xlsx` (script) |

## Intentional changes from the reference logic, and why

1. **Engine tables are built with the package's reader and country-code rules.** Without this, the engine would compare different rows from those the gate checked. Rows are dropped for aggregates and for codes without a code or approved mapping, which the gate reports as findings. The engine also gets:
   - the canonical codes from the gate: aliases, and the approved WPF 2026 identities (Liechtenstein→LIE, Cyprus/Northern Cyprus→CYP/XNC);
   - approved numeric shorthand (`1.4K`) read as a number.

   The historical table keeps empty cells, as v1.2 did, because `total_rows` and `nonnull_pct` (and so bucket D) count them.
2. **The Batch 2 country-code audit now sees codes after ingestion.** Most codes are therefore VALID. The original codes and conversions are in `precheck_mappings` in the provenance.
3. **Blocked countries are removed before matching, not only from the profile.** The index-edition runs "without the blocked countries", so summaries exclude them. They appear in the coverage table as `BLOCKED_BY_GATE` with the reason, even if they were not requested.
4. **The comparison factor also applies to the A1 bound test**, because that test is a comparison too. Stored values (`data_historical_automated`, `most_recent_data`, `data_inferred`) are never scaled.
5. **The UCE bounds vintage now comes from the manifest vintage code**, e.g. GDI_2025 instead of the earlier GDI_2024. Which KPIs can be A1 is still controlled by `REVIEWED_A1_KPIS`.
6. **The latest ISPAR DB is a diagnostic only** (`--db-diagnostic`, or `db_diagnostic = True` in the notebook). It writes `DB_Diagnostic_<index>_<date>.xlsx` and never replaces the manifest result. `--from-db` remains for legacy inputs only.
7. **WBL 2.0 2026:** the gate compares through the `source_questions` file, while the engine still receives the raw file, as the snippet specifies.
8. **FII 1332 comparison:** the reference has no bucket D, so D (possible impute, no match) is counted with C.

## Results on the manifest files (19 November 2026)

45 of the 46 manifest files are readable on G: by Drive ID. The IIAG 2024 corrected historical file is not shared with this account.

- **Gate:** 22 of 23 index-editions are identical to `current23_gate_status_v1.5.csv` (gate status, whether the DQP runs, blocked countries).
  - 18 run; WPS 2025, GTMI 2022 and GII 2026 are REVIEW; LNOB 2026 is HOLD; there are no blocked countries.
  - IIAG 2024 could not be checked because its file is missing (the reference has it as REVIEW).
- **FII 2025 KPI 1332:** the gate is PASS_APPROVED_RULE with factor {1332: 100}.
  - Without the factor: 0 matched, C 138, the same as the reference.
  - With the factor: 137 matched, the same total as the reference. The other 66 FII KPIs are unchanged by the factor.
  - The **A/B split differs: 127 A / 10 B here, 131 A / 6 B in the reference.**

**Why the A/B split differs.** The reference buckets come from the package's classifier (`dqp_precheck/classify.py`, rule of 27 October): A = identical at the KPI's *reference year* (for 1332, 2017) or later. The DQP engine keeps its Batch 1/2 rule: A = identical at the *country's own latest year* with data. Run on the same data, the package classifier gives exactly 131 / 6 / 1, so the inputs, gate and factor are the same, and only the A/B rule differs. For example, CHE matches in 2017 and also has a 2018 value: B here, A in the reference.

Changing the A/B rule would change the DQP matching logic, which Batch 3 excludes ("no rewrite of the DQP matching"). The release note places it in Batch 4 ("rule for matches at earlier years"). It is left unchanged; to be confirmed at the review.

## Open points

- The IIAG 2024 corrected historical file needs to be shared (Drive ID `17fYyyMk2oosnWu3wUChQOZhVoZ_J7QjB`) to check the 23rd index-edition.
- The FII 1332 A/B split depends on the Batch 4 rule (see above).
- The DB diagnostic has not been run (no DB access was used for this integration).
