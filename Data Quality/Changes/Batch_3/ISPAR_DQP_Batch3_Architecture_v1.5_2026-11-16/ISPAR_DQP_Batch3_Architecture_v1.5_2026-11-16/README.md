# ISPAR / DQP Batch 3 — Shared Architecture v1.5
Date: 16 November 2026

## What v1.5 changes (16 November 2026)

v1.5 replaces v1.4. The integration point is the same (`prepare_checked`); four things change, because the files of the Clean folder have changed since 11 November.

1. **Files with open questions run.** A file checked with open questions has the status `CHECKED_WITH_OPEN_QUESTIONS` in the manifest. v1.4 refused it. In v1.5 it is an authoritative file: the index-edition runs, and the open questions are returned with the run, as a finding `INPUT_WITH_OPEN_QUESTIONS` (status PASS) and in `bundle.provenance["open_questions"]`. Please save them with the outputs.
2. **Identifier columns of the raw files.** The raw files of the Clean folder (`raw_<INDEX>_<YEAR>.xlsx`) carry `ISO_num` next to `Country`, `ISO`, `Region`, `Sub-region`, `Income Type`, `Group`. The reader now skips `ISO_num` too.
3. **Indicators with a provisional identifier, and indicators with no historical series.** `GTMI_I_31_3` (GTMI 2022) and `BTI_Q13F` (BTI 2026) are indicators that have no KeyID yet. Their identifiers are valid (list in `config/approved_provisional_kpi_ids.csv`) and they are kept in every comparison. They have no series in the historical file yet. An indicator of the simulator with no historical series does not stop the index-edition: it is reported for that indicator only, as a finding `KPI_IN_SIMULATOR_NOT_IN_HISTORICAL_FILE` (status REVIEW, "answer needed") and in `bundle.provenance["kpis_missing_from_historical_file"]`. In the profile such an indicator has no historical data.
4. **WBL 2.0 2026.** Its raw file holds scores and its historical file holds the answers to 83 questions. The manifest names a third file for this index-edition, with the role `source_questions`. When the manifest has such a row, `prepare_checked` passes it to your loader as `records["source_questions"]`; the loader returns it read as `comparison_long`, and the comparison is made through it. The engine still receives the raw file. See `alfonso_integration_snippet.py`.

Two corrections: an approved numeric shorthand (`1.4K`) now stays in the comparison (it was read as missing); a KeyID suffix written in the file (`26_male`) is never rewritten from the category column, it is reported.

`config/current23_manifest.csv` now names the files in force on 16 November 2026 (70 rows: the 69 of v1.4 and the `source_questions` row of WBL 2.0).

Real-file run (`evidence/current23/current23_gate_status_v1.5.csv`): 18 index-editions run; 4 REVIEW (WPS 2025, GTMI 2022, IIAG 2024, GII 2026); 1 HOLD (LNOB 2026, no historical file); no blocked country. BTI 2026 runs with `BTI_Q13F` reported; GTMI 2022 is under review for other KPIs. Against v1.4: IIAG 2024 and GII 2026 go from HOLD to REVIEW (their historical files were corrected on 12 November). Six test scripts print PASS (`tests/test_v1_5.py` is new); `python -m dqp_precheck.tests`: 44 of 44.


## What v1.4 changes (11 November 2026, final of the day)
v1.4 replaces v1.3. The code is the code of v1.3; only `config/current23_manifest.csv` and the evidence files change.

1. Clean folder. For the 14 index-editions that run with no open finding (WBL 2026, WBL 2.0 2026, ODPI 2022, HDI 2025,
   GDI 2025, PHDI 2025, SDI 2026, EPI 2026, WJP 2025, BTI 2026, E-Participation 2024, DARE 2020, GHI 2025, FII 2025)
   the raw and historical files were copied to the Clean folder of each index ("02 Indices / <index> / 1 Clean
   (source of truth)") and the manifest names these copies. Each copy has the size of the file tested in v1.2; the
   `notes` column keeps the Drive ID of the file it was copied from. The other 9 index-editions keep their files
   until their findings are closed.
2. Real-file run. The gate of v1.4 was run on the 23 index-editions with the v1.4 manifest. Result: 17 run, 3 REVIEW
   (WPS 2025, IDI 2024, GTMI 2022), 3 HOLD (LNOB 2026, GII 2026, IIAG 2024); blocked countries: WPF 2026 (CYP, LIE,
   XNC) and IDI 2024 (ANT); seven isolated equalities reported as INFO (WPS BHR and NAM, GCI LAO, EGDI BLR, GRD, THA
   and TON), none blocking. Statuses and findings equal those of v1.3.

Evidence: `current23_gate_status_v1.4.csv`, `current23_findings_v1.4.csv`, `current23_collision_diagnostics_v1.4.csv`,
`current23_matching_with_without_factors_v1.4.csv`.

## What v1.3 changes (11 November 2026, audited correction)
v1.3 supersedes v1.2 without changing the architecture or Alfonso input boundary.

1. Collision diagnostic corrected. An isolated `value matches another country` result is now INFO only. It does not block a country, does not imply copying, and does not infer publisher vintage. The existing `rows shifted` test remains REVIEW because a broad coherent displacement pattern is a genuine data-integrity problem.
2. Manifest exception provenance tightened. PHDI 2025 and WPF 2026 are explicitly labelled validated exception copies pending source-owner reconciliation; IIAG 2024 is labelled a corrected validated copy pending source-owner correction.
3. Scope clarified. `dqp_precheck/routing.py` remains packaged as supporting/development code but is not part of Alfonso's Batch-3 implementation request; downstream routing/Batch 4/Batch 5 are separate.

Executed v1.2 numerical results are unchanged except for the gating interpretation of the seven isolated cross-country collision diagnostics: WPS BHR/NAM, GCI LAO, and EGDI BLR/GRD/THA/TON are no longer blocked on that basis.

## What v1.2 changes (11 November 2026, second run)
v1.2 replaces v1.1.

1. Manifest audited. For 17 index-editions the manifest named a historical file copied into the DQP folder in
   September. Each was compared cell by cell with the file kept by Maria and Jeanette and both were run through
   the gate (`evidence/current23/manifest_file_audit_2026-11-11.csv`). The manifest now names the M&J file for 14
   index-editions; IIAG 2024, WPF 2026 and PHDI 2025 keep their file (reason in the `notes` column).
2. Country scope. A genuine country-specific defect (no code, unknown code, one code for two entities, country-specific unit defect) does not block the index-edition; the affected country is listed in `bundle.blocked_countries`. Isolated equality with another country's historical value is INFO only and never blocks by itself.
3. Rules. `DQP-GLOBAL-HIST-LAYOUT-CODES-ROW-2` added (ISO codes in row 2: the reader swaps the header rows,
   values untouched). `DQP-WPS-2025-1120-REPRESENTATION` retired (needed only for the September copy).

Result on the 23 index-editions: 17 run, 3 REVIEW (WPS 2025, IDI 2024, GTMI 2022), 3 HOLD (LNOB 2026, GII 2026,
IIAG 2024).

## What v1.1 changes (11 November 2026)
v1.1 replaces v1.0. Three changes, all tested on the 23 manifest products:

1. The gate runs the pre-check. In v1.0 `GovernedInputFactory.prepare()` applied approved rules to findings
   that the caller had to supply; with none supplied only the manifest was tested, and 22 of the 23 products
   passed, including GII 2026, IIAG 2024, FII 2025 and WPS 2025. `ispar_architecture/precheck_bridge.py`
   (`prepare_checked`) now runs the universal pre-check (`dqp_precheck`, included) on the two
   manifest-selected files, turns each review or refuse item into a finding, applies the approved rules and
   blocks the product on any remaining REVIEW or HOLD.
2. Approved comparison factors reach the DQP engine. A scale rule now carries its factor
   (`parameter_json: {"factor": 100}`); the bundle returns `comparison_factors` ({KPI: factor}), to be applied
   to the historical value in the comparison only. A rule is applied only when the factor detected from the
   data equals the approved one; otherwise the product is a REVIEW (`APPROVED_SCALE_RULE_NOT_CONFIRMED`).
3. Evidence from real files replaces the v0.4 status table. `evidence/current23/`:
   `current23_gate_status_v1.1.csv`, `current23_findings_v1.1.csv`,
   `current23_matching_with_without_factors_v1.1.csv`. The v0.4 table is kept for the record.

Result of v1.1 on the previous manifest: 11 run, 9 REVIEW, 3 HOLD; superseded by the v1.2 result above.

Tests: `python tests/test_core.py`, `test_acceptance.py`, `test_rule_consumption.py`, `test_dual_source.py`,
`test_precheck_bridge.py` (each prints PASS).

## Status
Architecture implementation: COMPLETE RELEASE CANDIDATE.
Operational evidence/data closure: NOT COMPLETE.

This distinction is deliberate. The architecture must represent unresolved vintages as REVIEW/HOLD
without silently repairing them.

## Implemented
- one shared manifest model: index × vintage × role;
- authoritative frozen-file vs diagnostic-DB separation;
- executable rule compilation from existing registers;
- generic cleaning-gate status contract;
- validated-input bundle;
- provenance with exact source IDs and optional file hashes;
- propagation graph;
- generic numeric-token parser;
- historical geographic-code resolver;
- common DQP/UCE/Generator I/O boundary;
- latest-DB diagnostic contract;
- current-23 manifest;
- 76-product DQP universe representation;
- UCE-v43 validation-universe representation;
- architecture acceptance tests.

## Acceptance evidence
- current DQP universe: 23 products represented;
- current manifest integrity: all tests PASS; LNOB explicitly isolated as authority HOLD;
- gate evidence v1.3 (v1.2 real-file run with corrected collision gating): 17 run; 3 REVIEW; 3 HOLD;
- UCE v43 validation universe: 74/74 role-gate PASS;
- total DQP validation universe currently represented: 76 vintages.

## Not claimed
- that all 76 vintages have their DQP historical/source files resolved;
- that all current REVIEW/HOLD findings are closed;
- that IDI 2024 / IIAG 2024 UCE-Generator reconciliation is finished;
- that Batch 5 provenance/Bucket-D semantics are finished.

Those are data/methodological work on top of the completed architecture.

## Batch-3 completion criterion
Batch 3 may be frozen for Alfonso when:
1. architecture tests pass;
2. the current-23 manifest is accepted as the first production manifest;
3. the final gate code consumes compiled decisions and produces `ValidatedInputBundle`;
4. Alfonso's integration point remains the small input-boundary change already defined.

The architecture does NOT require every current product to PASS before delivery.
A correct HOLD is an accepted architecture outcome.

## RC1 integration closure
RC1 closes the package-level integration gaps:
- compiled governance rules are actively consumed and attached to each governed run;
- machine-readable executable rules are applied by the shared gate;
- the tested frozen-files-versus-latest-DB dual-run adapter is included;
- DQP, UCE and Generator have a common code-level handoff boundary.

`executable_rule_projection.csv` is a machine projection with explicit source authority/evidence.
It is not a competing governance register.

## v1.4 closed-rule propagation repair — 11 November 2026
The executable gate now consumes previously approved geographic/missing-value decisions rather than rediscovering them as active findings:
- GCI 2024 LAO cross-country equality remains diagnostic only and non-blocking;
- WPF 2026 applies the approved identities Liechtenstein=LIE, Cyprus=CYP and Northern Cyprus=XNC at ingestion;
- IDI 2024 treats raw `n.a.` as an approved missing token and accepts historical `ANT` as Netherlands Antilles without collapsing it to successor territories.
Targeted reruns on the real WPF and IDI files pass. These are propagation fixes, not new methodological decisions.
