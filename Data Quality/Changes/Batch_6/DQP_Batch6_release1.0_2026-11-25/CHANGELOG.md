# Change log — Batch 6

## Release 1.0 — 25 November 2026

**What changed.** The source metadata file of an index edition is read (five manifest rows of role `source_metadata` added). Each indicator carries its `source_type`. The gate summary carries seven new columns: `score_only`, `score_reason`, `score_scale`, `n_score`, `n_indicators`, `scope_in_force`, `scope_check`. The scope in force is decided by the field `score_only` when the index edition is tagged, and by the test of Batch 5 when it is not.

**Why.** Rules `SOURCE-TYPE-2026-11-24` (where the value of each indicator comes from), `SCORE-ONLY-REASON-2026-11-24` (why the data behind an index edition made of scores cannot be checked: `expert_assessment`, `opinion_survey`, `document_review`, `measurements_not_released`, `research_model`, `government_questionnaire`; the field decides, the test is supplementary) and `COUNT-DISTINCT-KPI-ID-2026-11-24` (an indicator is a distinct KPI_ID), of 24 November 2026. The values are set in the source metadata, by two independent readings of the publisher's documents, and read from there by every tool.

**Outputs that move.** Of the 23 index editions of your manifest (the one of the Batch 3 package of 16 November): 5 receive their fields (EGDI_2024, WPS_2025, GHI_2025, SDI_2026, BTI_2026), 185 of their 186 indicators (distinct KPI_ID) receive a source type. No gate status changes; no index edition starts or stops running (the field and the test agree for the five, the test alone applies to the eighteen others); no category and no count of any profile changes.

**Documents updated in the same step.** This release only. The methodological note of the Data Quality Profile takes the rules at its next issue.
