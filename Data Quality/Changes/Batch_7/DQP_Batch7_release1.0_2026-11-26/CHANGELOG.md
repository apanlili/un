# Change log — Batch 7

## Release 1.0 — 26 November 2026

**Inputs that change.** The rows of role `source_metadata` of the manifest go from five to twelve. Three are the rows of Batch 6, cell for cell (EGDI_2024, WPS_2025, GHI_2025). Two name a new file (BTI_2026: the row of the level-of-difficulty factor is written under `BTI_Q13F`; SDI_2026: indicators 1406 and 1436 become `research_model`). Seven are new (GCI_2024, GTMI_2022, HDI_2025, PHDI_2025, GDI_2025, WBL_2026, LNOB_2026). Manifest in force: `shared_manifest_2026-11-26c.csv`.

**Code that changes.** None. The functions and the allowed values of Batch 6 are used as they are.

**Outputs that move.** GTMI_2022 goes OUT_OF_SCOPE by its field (`score_only` yes, `government_questionnaire`) although the test of Batch 5 says IN_SCOPE: `scope_check` = `disagree`; its gate status goes from REVIEW to OUT_OF_SCOPE; it had no profile and has none. `scope_in_force`: 12 IN_SCOPE, 9 OUT_OF_SCOPE, 2 NOT_ESTABLISHED (13, 8, 2 before). The ten index editions that run are the same. Twelve index editions are tagged (five before). 486 of the 487 indicators (distinct KPI_ID) of the twelve index editions receive a source type; `GTMI_I_31_3` does not. BTI_2026: 53 of 53 (52 before). SDI_2026: 20 `research_model` (18 before). No profile row changes category; the column `source_type` takes new values in SDI_2026 (1406, 1436) and is filled in HDI_2025, PHDI_2025 and GDI_2025.

**Statements of Batch 6 replaced.** Listed in the release note (the counts and examples that described its five files). **Corrections to an earlier release.** None. The point noted in Batch 6 on `BTI_Q13F` is closed by the new BTI file, not by a change of code.
