# Change log — Batch 5

## Release 1.0 — 24 November 2026

**What changed.** New rule: no Data Quality Profile for an index edition of which 90 % or more of the indicators are scores taken as they are (normalization `none` and no goalposts). New gate status `OUT_OF_SCOPE`. Three new columns in the gate summary. The metadata file of each index edition is read (21 manifest rows added).

**Why.** Decision of 20 November 2026, test fixed on 22 November 2026: for these indices the profile has nothing to compare with the original source.

**Outputs that move.** Of the 23 index editions of the manifest of 16 November: 8 change from `PASS` to `OUT_OF_SCOPE` and no longer run (DARE_2020, WBL_2026, WBL2_2026, WPF_2026, WJP_2025, BTI_2026, EPART_2024, GCI_2024). Index editions that run: 18 before, 10 after. 13 in scope and 2 not established: no change.

**Documents updated in the same step.** This release only. The methodological note of the Data Quality Profile takes the rule at its next issue.
