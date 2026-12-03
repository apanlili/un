# Specification — Batch 6: source type of each indicator, and the fields that say why an index edition holds scores

Release 1.0, 25 November 2026. Rules of the register of 24 November 2026: `SOURCE-TYPE-2026-11-24`, `SCORE-ONLY-REASON-2026-11-24`, `COUNT-DISTINCT-KPI-ID-2026-11-24`.

## 1. Terms

Each term has one meaning in the documents and in the code.

- **Index edition**: one index in one edition, identified by `index_id` and `edition`. `vintage_code` (BTI_2026) is the label your reference file gives it.
- **Calculation metadata file**: the workbook read by Batch 5 (manifest role `metadata`, sheet `indicators`).
- **Source metadata file**: a second workbook of the index edition (manifest role `source_metadata`). It describes where each indicator comes from. Its first sheet has one row per indicator; its sheet `Index` has one row per index edition.
- **Indicator**: one distinct `KPI_ID` of the sheet `indicators` of the calculation metadata file, as in Batch 5 (rule `COUNT-DISTINCT-KPI-ID-2026-11-24`). Every number of indicators in this release counts distinct `KPI_ID`.
- **Empty cell**: a missing cell, or a cell that holds only spaces. A word such as `N/A`, `NA` or `None` is text, not an empty cell (read the workbook without the default list of missing-value words of your library).
- **Identifier**: a `KPI_ID` (or the column `KPI ID` of the source metadata file) read as text: spaces around it are removed, and a whole number written with a decimal part of zeros (3667.0, stored as a number or as text) is written without it (3667). Any other difference makes two different identifiers: 280 and 2800, 280 and 0280, 3667 and 3667.5.
- **Cell value**: every other cell of the source metadata file is read as text, with the spaces around it removed (`hard_data ` is `hard_data`). Values are compared exactly, and upper and lower case differ: `Yes` is not `yes`, `Unverified` is not `unverified`. The names of the sheet `Index` and of the columns are exact in the same way.
- **Source type**: where the value of an indicator comes from. Five values (section 2.1).
- **Not set**: the source type of an indicator is not set when the source metadata file has no row for it, when the cell is empty, or when it holds the word `unverified`. An index edition without a source metadata file has no source type set.
- **Tagged**: an index edition is tagged when the sheet `Index` of its source metadata file has a row for it with `score_only` filled.

The manifest has a column that is also named `source_type` (`FILE` or `DB`: how the file is stored). It has nothing to do with the source type of an indicator.

## 2. The rules

### 2.1 Source type of an indicator (rule `SOURCE-TYPE-2026-11-24`)

| `source_type` | Where the value comes from |
|---|---|
| `hard_data` | Official statistics or physical measurements, including the estimates of the United Nations agencies built from national data |
| `survey_national_respondents` | A survey in which people or firms of the country answer the questions, run by an international or private provider, whether the question is about opinion or behaviour |
| `assessed_by_publisher` | The organisation that produces the value assesses the country itself: expert ratings, review of documents, events coded from news reports, or an index published by its own producer when that producer publishes its criteria or questions |
| `published_score_only` | Only a score is published: neither the value behind it nor the method that produces it is released |
| `research_model` | The value is produced by a model built by a research team or a private organisation, outside the official statistical system |

The value is read from the column `source_type` of the source metadata file, for the row whose identifier equals the identifier of the indicator. The code never derives it from anything else: not from the column `Hard data/ survey` of the same file, not from the unit, not from a name.

**The category of an indicator does not depend on its source type.** The source type changes the comment shown next to the indicator, never its category. The texts of the comments, that of `research_model` included, come with the batch of the page texts, not with this one, so no comment is to be written in the code. Only an indicator whose source type is not set has no comment of this kind; its source type stays empty: it is not `hard_data`.

An indicator `published_score_only` inside an index edition that has a profile keeps the category the comparison gives it and is counted as today (rule `BOX-COUNT-ALL-INDICATORS-2026-11-24`, decided 24 November 2026). Nothing is coded for it in this batch; its note comes with the batch of the page texts.

When the source type is not set, `source_type` and `source_type_evidence` are both written empty in the outputs, whatever the evidence cell holds.

A value that is not in `config/source_field_values.csv` stops the index edition with an error that names the identifier and the value, on any row that has an identifier, including a row whose identifier the calculation metadata does not hold. A new source type is added in that file.

An identifier that only the source metadata file holds is counted (`only_in_source_metadata`) and has no other effect. An identifier that only the calculation metadata holds has a source type not set.

### 2.2 Index-level fields and the scope in force (rule `SCORE-ONLY-REASON-2026-11-24`)

| Field | Values | Read from |
|---|---|---|
| `score_only` | `yes`, `no`; empty when the index edition is not tagged | sheet `Index`, row whose column `index` equals the `vintage_code` |
| `score_reason` | `expert_assessment`, `opinion_survey`, `document_review`, `measurements_not_released`, `research_model`, `government_questionnaire`; empty when `score_only` is not yes | same row |
| `score_scale` | text, as the publisher writes it | same row |
| `n_indicators` | whole number: indicators (distinct `KPI_ID`) of the calculation metadata file | Batch 5: key `indicators` of the dict returned by `index_scope`, column `scope_indicators` of the gate summary |
| `n_score` | whole number: those that are scores taken as they are | Batch 5: key `without_normalization_and_goalposts`, column `scope_without_normalization_and_goalposts` |
| `scope_in_force` | `OUT_OF_SCOPE`, `IN_SCOPE`, `NOT_ESTABLISHED` | computed, below |
| `scope_check` | `agree`, `disagree`, `not_tagged`, `not_established` | computed, below |

When the index edition is not tagged (no file, no row for it, or a row whose `score_only` and `score_reason` are both empty), the three fields `score_only`, `score_reason` and `score_scale` are written empty, whatever the cell of `score_scale` holds. A row whose `score_only` is empty and whose `score_reason` is filled is an error (below). Rows of the sheet `Index` whose label is empty are ignored.

`n_indicators` is the count of Batch 5, and the rows of the indicator table are the distinct identifiers as section 1 defines them. The two are equal on the 21 calculation metadata files. They could differ only for a file that writes one identifier in two ways (3667 and the text 3667.0), which Batch 5 counts twice.

`score_only` = yes means that the indicators of the index edition are scores and not measured values, so that the data behind them cannot be checked. `score_reason` says where the scores come from: experts assess the country (`expert_assessment`); people or firms are asked what they think or experience (`opinion_survey`); the publisher reads laws, regulations or official documents (`document_review`); measurements exist but neither the values nor the scoring method are released (`measurements_not_released`); all or nearly all the indicators pass through a research model (`research_model`); the government of the country answers the publisher's questionnaire itself, with supporting documents; the publisher checks and scores the answers (`government_questionnaire`). The reason is always written with the flag.

**Errors.** Each of these stops the index edition with an error that says what is wrong (gate status `GATE_ERROR`, section 3.3): a column of section 4 missing, or present twice (the same name twice, or two names equal after the spaces around them are removed), in the first sheet or in the sheet `Index`; the sheet `Index` missing; an identifier on two rows of the first sheet; two rows of the sheet `Index` with the label of the index edition; `score_only` or `score_reason` holding a value that is not allowed; `score_only` = yes with no reason; a reason with `score_only` not yes; a source type that is not allowed; a scope that is not a value of Batch 5. One more is raised by your own code when it selects the manifest row: two usable manifest rows of role `source_metadata` for one index edition. Two things are not errors: no manifest row (the index edition is not tagged, no source type is set), and a sheet `Index` that has no row for the index edition (not tagged). Order: the workbook is read and its structure checked first (columns, sheet, repeated identifiers), then the source types, then the index-level fields.

**The field decides.** Two things say whether an index edition is made of scores: the field `score_only`, set by reading the publisher's documents twice, and the test of Batch 5, computed from the calculation metadata (90 % or more of the indicators are scores taken as they are). The field prevails; the test is supplementary information. That an index has goalposts is information too, not evidence that its values are measured.

| `score_only` | Test of Batch 5 | `scope_in_force` | `scope_check` |
|---|---|---|---|
| yes | `OUT_OF_SCOPE` | `OUT_OF_SCOPE` | `agree` |
| yes | `IN_SCOPE` | `OUT_OF_SCOPE` | `disagree` |
| yes | `NOT_ESTABLISHED` | `OUT_OF_SCOPE` | `not_established` |
| no | `IN_SCOPE` | `IN_SCOPE` | `agree` |
| no | `OUT_OF_SCOPE` | `IN_SCOPE` | `disagree` |
| no | `NOT_ESTABLISHED` | `IN_SCOPE` | `not_established` |
| empty (not tagged) | any | the result of the test | `not_tagged` |

`scope_in_force` replaces the result of the test wherever Batch 5 uses it: an index edition whose `scope_in_force` is `OUT_OF_SCOPE` has no profile and takes the gate status `OUT_OF_SCOPE`; one whose `scope_in_force` is `IN_SCOPE` goes through the gate as usual. The three columns of Batch 5 stay as they are and keep the result of the test.

A disagreement stops nothing. It is shown in the gate summary so that it can be reviewed: please list the index editions whose `scope_check` is `disagree` at the end of the gate run. None of the 23 index editions disagrees today.

### Worked examples (real files)

| Index edition | Indicators (distinct KPI_ID) | Source types | `score_only` / `score_reason` | `n_score` of `n_indicators` | Test of Batch 5 | `scope_in_force` | `scope_check` |
|---|---|---|---|---|---|---|---|
| BTI_2026 (1053 / 2026) | 53 | 50 `assessed_by_publisher`, 2 `published_score_only`, 1 not set (`BTI_Q13F`; its row in the source metadata file carries the identifier 1244) | yes / `expert_assessment` | 52 of 53 | OUT_OF_SCOPE | OUT_OF_SCOPE | agree |
| SDI_2026 (1032 / 2026) | 101 | 64 `hard_data`, 18 `research_model`, 15 `assessed_by_publisher`, 3 `survey_national_respondents`, 1 `published_score_only` | no / empty | 0 of 101 | IN_SCOPE | IN_SCOPE | agree |
| EGDI_2024 (9 / 2024) | 15 | 9 `hard_data`, 6 `assessed_by_publisher` | no / empty | 0 of 15 | IN_SCOPE | IN_SCOPE | agree |
| WPS_2025 (1022 / 2025) | 13 | 6 `hard_data`, 4 `assessed_by_publisher`, 3 `survey_national_respondents` | no / empty | 0 of 13 | IN_SCOPE | IN_SCOPE | agree |
| GHI_2025 (1050 / 2025) | 4 | 4 `hard_data` | no / empty | 0 of 4 | IN_SCOPE | IN_SCOPE | agree |
| HDI_2025 (1027 / 2025) | 4 | none set: no source metadata file | empty | 0 of 4 | IN_SCOPE | IN_SCOPE | not_tagged |
| WJP_2025 (1052 / 2025) | 42 | none set: no source metadata file | empty | 42 of 42 | OUT_OF_SCOPE | OUT_OF_SCOPE | not_tagged |

## 3. What to change in the code

Suggested places are those of `batch3_functions.py` of 22 November 2026 (Metadata Automation version 1.3) with Batch 5; the result matters, not the place.

1. **Manifest.** Append the five rows of `config/manifest_rows_source_metadata.csv` to `current23_manifest.csv`. They are rows of the shared manifest in force (`shared_manifest_2026-11-25a.csv`). Add `source_metadata` to the roles your code locates on Drive (`FILE_ROLES`). Place `config/source_field_values.csv` in `Reference Data/DQP Manifest`.
2. **Source metadata row of an index edition.** Take the row of role `source_metadata` whose `authority_status` is in your set `AUTHORITATIVE`, as for the metadata row in Batch 5 (one of the five rows has `CHECKED_WITH_OPEN_QUESTIONS`). No row: the index edition is not tagged and no source type is set; go on without error. The index edition is the one of the manifest row; the title of the file is not read (two titles carry the year 2026 for the editions WPS_2025 and GHI_2025).
3. **Gate summary**, sheet `Gate by index-edition`: seven new columns for every index edition, after the three columns of Batch 5: `score_only`, `score_reason`, `score_scale`, `n_score`, `n_indicators`, `scope_in_force`, `scope_check`. They are filled also for the index editions the gate stops. Calls, in this order:

   ```python
   allowed = read_allowed_values('<Reference Data/DQP Manifest>/source_field_values.csv')
   indicators, index = read_source_metadata(path)          # only when the manifest has the row
   fields = indicator_fields(metadata_ids, indicators, allowed)      # indicators = None when there is no row
   x = index_fields(vintage_code, index, scope_result, allowed)      # index = None when there is no row
   ```

   `metadata_ids` is the column `KPI_ID` of the sheet `indicators` read by Batch 5 (an empty list when the index edition has no calculation metadata); `scope_result` is the dict returned by `index_scope` of Batch 5, or `None` when the scope is not established (a dict whose scope is `NOT_ESTABLISHED` is read as `None`, and its counts are not used). `x` gives the seven columns, and the key `scope_batch5`, which repeats the result of the test. The gate then uses `x['scope_in_force']` where Batch 5 used the result of the test (section 2.2). An error raised by these functions is a failure of the inputs of the index edition: gate status `GATE_ERROR` with the message, as for the other input failures.
4. **Indicator table.** Write, in the gate summary workbook or beside it, one table with one row per index edition and indicator, for the index editions that have a source metadata row: `vintage_code`, `KPI_ID`, `source_type`, `source_type_evidence`. The expected table carries `index_id` and `edition` as well, for reading. It is `fields['table']` with the label of the index edition.
5. **Profile rows.** In the profile of an index edition that runs, each row (country and indicator) receives one new column, `source_type`, joined by identifier. The category and every other column of the row are those of today.
6. **Nothing else.** The matching, the categories, the counts and the gate statuses other than `OUT_OF_SCOPE` are not touched.

## 4. Data contract

**Source metadata file, first sheet** (input; manifest role `source_metadata`). The header is the first row. Columns are found by name after the spaces around the name are removed (the files carry `KPI name in the report ` with a space at the end); the other columns of the sheet are not read.

| Column | Type | Allowed values | Key | Missing value | Meaning |
|---|---|---|---|---|---|
| `KPI ID` | whole number, or text for a provisional identifier | identifiers of the index edition | yes; a repeated identifier is an error | rows with an empty cell are ignored (the sheets carry empty rows below the data) | Identifier of the indicator |
| `source_type` | text | the five values of section 2.1; `unverified` | no | empty or `unverified` = not set | Where the value comes from |
| `source_type_evidence` | text | free text | no | empty when not set | The publisher's document and page |

**Source metadata file, sheet `Index`** (input). One row per index edition.

| Column | Type | Allowed values | Key | Missing value | Meaning |
|---|---|---|---|---|---|
| `index` | text | the `vintage_code` of the index edition | yes; two rows with the same label are an error | no row = not tagged | Label of the index edition |
| `score_only` | text | `yes`, `no` | no | empty = not tagged | Section 2.2 |
| `score_reason` | text | the six values of section 2.2 | no | empty when `score_only` is not yes | Section 2.2 |
| `score_scale` | text | free text | no | may be empty | Scale of the scores, as the publisher writes it |

**Outputs.** Gate summary, seven columns (section 3.3): text, and whole numbers for `n_score` and `n_indicators`, which are empty when the index edition has no calculation metadata. Indicator table (section 3.4): no order is required: the acceptance script matches the rows by their keys. Profile rows (section 3.5): one text column.

## 5. Cases a rewrite must reproduce

`acceptance/edge_cases.csv` lists 21 cases, each with its reason: 6 real (BTI_2026, SDI_2026, EGDI_2024, GHI_2025, HDI_2025, IIAG_2024) and 15 constructed (an index edition tagged yes with the reason `government_questionnaire`; identifier stored as a decimal; a different identifier; `unverified`; a value that is not allowed; an identifier on two rows; flag without reason and reason without flag; the field and the test disagreeing in each direction; the field without the test; two rows for one index edition; no sheet `Index`; an indicator on two rows of the calculation metadata; malformed files and values). `code/test_dqp_source_fields.py` builds and tests the constructed cases and, given the folder of the five files, the five real files, among them those of cases E01 to E04 (E05 and E06 are shown by the expected tables; for the real files the test takes the counts and the result of the test of Batch 5 from the expected table: it tests the reading of the source metadata, not Batch 5).

Tolerances: there is no number to round in this batch. Identifiers and cell values are compared as text, exactly, as section 1 defines them.

## 6. What does not change, and how it is shown

- **Gate statuses and index editions that run**: in `acceptance/expected_index_fields.csv`, `scope_in_force` equals `scope_batch5` for the 23 index editions; the reference for "before" is the gate summary of your code with Batch 5.
- **Profiles**: no category and no count changes; the profile workbooks are those of before the batch with one more column.
- **The 18 index editions without a source metadata file**: `score_only`, `score_reason`, `score_scale` are empty; `n_score`, `n_indicators` come from Batch 5 (empty for IIAG_2024 and IDI_2024, which have no calculation metadata); `scope_in_force` is the result of the test; `scope_check` is `not_tagged`. In `expected_index_fields.csv` the three counts for reading are 0 for IIAG_2024 and IDI_2024.

## 7. Inputs

The five source metadata files, by Drive id and SHA-256, are in `acceptance/expected_inputs.csv` and in `config/manifest_rows_source_metadata.csv`. The 21 calculation metadata files of the 23 index editions are those of Batch 5 (`expected_inputs.csv` of Batch 5). The manifest in force is `shared_manifest_2026-11-25a.csv`: the manifest of 22 November with these five rows added and a note added to three rows of role `historical_data` (index 1027, edition 2025; index 1051, editions 2025 and 2026). No other cell differs.
