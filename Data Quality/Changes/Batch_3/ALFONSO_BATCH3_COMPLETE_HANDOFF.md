> **Version 1.5 (16 November 2026).** This package replaces v1.4 behind the same link. What changes is at the top of `README.md` inside the architecture zip and in `RELEASE_NOTE.md`: files checked with open questions run; the loader returns `comparison_long` when the manifest has a `source_questions` row (WBL 2.0); the manifest names the files in force on 16 November; an indicator with no historical series is reported for that indicator only and does not stop the index-edition. Wherever the text below says v1.4, read v1.5; the expected result of the run on the 23 index-editions is now 18 run, 4 REVIEW (WPS 2025, GTMI 2022, IIAG 2024, GII 2026), 1 HOLD (LNOB 2026), in `DQP_Batch3_v1.5_test_on_manifest_files_2026-11-16.xlsx`.

# DQP Batch 3 — Complete Handoff for Alfonso (v1.4)
Date: 11 November 2026
Architecture: ISPAR_DQP_Batch3_Architecture_v1.4_2026-11-11 (replaces all earlier versions of 11 November)

Note on versions: the email of 11 November names the files "v1.2". The links of that email now open this package (v1.4) and its test workbook; v1.4 is the version to integrate.

## Purpose
Batch 3 moves three things upstream of the DQP calculation: the choice of input files, the cleaning gate, and the application of approved rules. Your matching, classification, summary and country-profile code stays the downstream engine.

## Required change
Replace or bypass the production input-selection block so that the DQP pipeline receives a `ValidatedInputBundle` from `prepare_checked` (see `alfonso_integration_snippet.py`).

In production, do not independently:
- select files from `data_files_dict`;
- search Drive folders for the newest or current-looking file;
- derive the production KPI universe from an independently selected Excel file;
- use the latest ISPAR DB data as vintage authority;
- implement Batch 3 cleaning rules inside the DQP calculation functions.

## What the shared layer does
1. Reads the shared manifest (`config/current23_manifest.csv`): one file per index, edition and role, identified by its Drive file ID.
2. Runs the universal pre-check (`dqp_precheck`, included in the package) on the two manifest-selected files.
3. Applies the approved rules (`config/executable_rule_projection.csv`, generated from the Decisions Register, the KeyID Canonical Register and the Concordance).
4. Returns a bundle with: the gate status, the simulator and historical data, the findings, the approved comparison factors, the blocked countries, and the provenance (file IDs, rules applied).

## Gate behaviour
- PASS or PASS_APPROVED_RULE: the DQP runs for that index-edition.
- REVIEW or HOLD: that index-edition does not run; the others continue.

## Blocked countries
A genuine country-specific defect (for example a missing/unknown ISO code, one code used for two entities, or a country-specific unit defect) does not block the whole index-edition. `bundle.blocked_countries` contains only such actionable country defects. An isolated value equal to another country's historical value is diagnostic INFO only: it does not block the country, does not imply copying, and does not infer publisher vintage. A coherent systematic `rows shifted` pattern remains a REVIEW upstream.


### Closed decisions that must not be reopened
- GCI 2024 / LAO: the equality with STP is diagnostic only and does not block.
- WPF 2026 geography: Liechtenstein=LIE; Cyprus=CYP; Northern Cyprus=XNC. These mappings are applied at ingestion and recorded in pre-check mapping provenance.
- IDI 2024: `n.a.` is an approved missing token; `ANT` is the historical Netherlands Antilles code and is not mapped to CUW/SXM/BES.

The targeted rerun on the actual WPF and IDI files passes with no blocked country.

## Comparison factors
`bundle.comparison_factors` is a dictionary {KPI: factor}. Multiply the historical value by the factor in the comparison only; never change the stored source value. Today there is one: FII 2025 KPI 1332 (x100). A factor is applied only when an approved rule exists and the data confirm it. Do not rescale from the KPI name or the unit label.

## Sex-disaggregated series (Global Gender Gap)
In the GGG historical file, sex comes from the category code (2 = female, 3 = male, 4 = total). The reader in the package sets the KeyID suffix (_FEMALE, _MALE) from that code. The series name is never used. GGG is not yet in the manifest; it will be added with its corrected files.

## Tested on the real files (11 November 2026)
`DQP_Batch3_v1.4_test_on_manifest_files_2026-11-11.xlsx` gives, for the 23 index-editions of the manifest: the gate status, the blocked countries, every open finding with the link to the file concerned, the audit of the manifest files, and the buckets of all 1,164 KPIs without and with the approved factor.
- 18 index-editions run, including WPF 2026 and IDI 2024 after consuming their already-approved identity/missing-value controls.
- 2 are under review: WPS 2025 and GTMI 2022.
- 3 are on hold: LNOB 2026 (no authoritative historical file), GII 2026 (KeyID 1905 has two different rows for 2024), IIAG 2024 (KeyID 3071 has two rows for 2023).
These statuses change as the files are corrected and the manifest is updated; the code does not.

For the 14 index-editions already frozen to Clean copies, the manifest names the files of the Clean folder of each index: "02 Indices / <index> / 1 Clean (source of truth)" (https://drive.google.com/drive/folders/14WtkHpw8c_YCFnYzlIv4cSuSP1hP28tA). These are checked copies that nobody edits; the `notes` column of the manifest keeps the Drive ID of the file each one was copied from. For the other 9 index-editions the manifest names the files kept by Maria and Jeanette until their open findings are closed; they then move to the Clean folder and the manifest is updated. The code does not change when the manifest changes.

Please do not read the `index_<id>.xlsx` copies of the DQP folder in production.

## Batch 1 and Batch 2
Keep the Batch 1 and Batch 2 changes already in your code. Batch 3 is an input boundary; it does not replace them.

## Acceptance
1. Production input comes from the shared manifest, not `data_files_dict`.
2. The bundle from `prepare_checked` feeds the existing DQP calculations.
3. Your run reproduces the gate status of the 23 index-editions in `evidence/current23/current23_gate_status_v1.4.csv`.
4. A REVIEW or HOLD blocks only the index-edition concerned.
5. For FII 2025 KPI 1332, your buckets with the factor match the workbook (sheet "KPIs with a factor"); for every other KPI the factor changes nothing.
5b. No profile is written for a blocked country; it appears in the coverage table as BLOCKED_BY_GATE.
6. Previous vintages run without the ISPAR DB; for the latest vintage the DB comparison is diagnostic only.
7. The exact input file IDs and the rules applied are saved with each run.
8. Batch 1 and Batch 2 regression tests remain green.

## Not requested
- no rewrite of the DQP matching or profile logic;
- no second manifest or decision register;
- no mapping of KeyIDs from labels;
- no replacement of source values.


## Scope note for v1.4
The packaged `dqp_precheck/routing.py` is supporting/development code and is not part of the Batch-3 implementation requested from you. Batch 3 ends at the governed input bundle and gate; downstream historical-match interpretation and imputation/Bucket-D work follow separately.
