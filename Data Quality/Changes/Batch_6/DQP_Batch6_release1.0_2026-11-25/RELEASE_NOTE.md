# Data Quality Profile — Batch 6, release 1.0 (25 November 2026)

For Metadata Automation version 1.3 with Batch 5. Batch 6 uses the result of Batch 5 (the number of indicators of an index edition and the test of scope). It does not need Batch 4.

## What is asked

The profile must say, for each indicator, where its value comes from, and for each index edition, whether its indicators are scores and why. Both are written in the source metadata file of the index edition, and your code reads them from there. Nothing is decided in the code.

1. **Read the source metadata file** of an index edition: five new manifest rows, role `source_metadata` (`config/manifest_rows_source_metadata.csv`). The functions are ready in `code/dqp_source_fields.py`: please import them as they are.
2. **Each indicator carries its `source_type`**: `hard_data`, `survey_national_respondents`, `assessed_by_publisher`, `published_score_only` or `research_model`. The category of an indicator never changes with its source type. When the source type is not set, the field stays empty: it is never filled with `hard_data` by default.
3. **Each index edition carries** `score_only` (yes / no), `score_reason` (`expert_assessment`, `opinion_survey`, `document_review`, `measurements_not_released`, `research_model` or `government_questionnaire`), `score_scale`, `n_score` and `n_indicators`.
4. **The field decides the scope.** An index edition tagged `score_only` = yes has no profile; one tagged no is in scope and goes through the gate as usual; for an index edition not tagged yet, the test of Batch 5 applies. The gate summary shows the scope in force (`scope_in_force`) and whether the field and the test agree (`scope_check`).

With points 3 and 4 this makes seven new columns in the gate summary. Section 3 of `SPECIFICATION.md` says where each change goes.

## Effect on the 23 index editions of your manifest

| | Index editions |
|---|---|
| Source metadata file available: fields filled | 5: EGDI_2024, WPS_2025, GHI_2025, SDI_2026, BTI_2026 |
| No source metadata file yet: the fields stay empty, nothing else changes | 18 |

Of the 186 indicators (distinct KPI_ID) of the five index editions, 185 receive a source type: 83 `hard_data`, 75 `assessed_by_publisher`, 18 `research_model`, 6 `survey_national_respondents`, 3 `published_score_only`; one indicator of BTI_2026 has no source type set: the calculation metadata names it `BTI_Q13F`, the source metadata file holds its row under the identifier 1244, and the two do not match (the row is counted in `only_in_source_metadata`). It will be set when the two files carry the same identifier; nothing is to be coded for it.

No index edition starts or stops running, because the field and the test agree for the five index editions that are tagged (BTI_2026: yes, `expert_assessment`, and out of scope by the test; the four others: no, and in scope by the test) and the test alone applies to the eighteen others. The rule matters for the files to come: an index edition can be tagged yes while the test keeps it in scope, and it then leaves the profile.

No profile changes: no category, no count.

## Not in this batch

An indicator whose source type is `published_score_only` inside a measured index (indicator 1452 of SDI_2026 is the only case today) keeps the category your code gives it and is counted as today. This was decided on 24 November 2026 (rule `BOX-COUNT-ALL-INDICATORS-2026-11-24`: the categories add up to the indicators of the index, and no indicator is left out). The note shown next to such an indicator comes with the batch of the page texts. Please do not code any special treatment for it.

A sheet `Index` that gives the reason per pillar (several rows for one index edition) is not read by this release; it comes with a later batch. Until then no such workbook is placed in the manifest.

## How acceptance is decided

Run the gate on the 23 index editions, write the indicator table described in section 3.4 of the specification, and then:

```
python acceptance/check_source_fields.py Gate_Summary_<date>.xlsx <indicator table>
```

The batch is accepted when the script prints `23 index editions compared, 7 columns each; 186 indicators compared, 1 column each: no difference`, and when the profile workbooks of the index editions that run are the same as before the batch, apart from the new column `source_type`. The script says what it checks and what it does not.

## Questions

Questions and disagreements with the rule are welcome before coding: write to Nathalie.

## Date of delivery

Please answer with the date at which your code with this batch will be on Drive. The date is asked for every batch and recorded in the README of the release folder.
