# Data Quality Profile — Batch 7, release 1.0 (26 November 2026)

**Source metadata, second lot: nine files. No new function.**

## What this batch is

Batch 6 gave the functions that read the source type of each indicator and the fields of each index edition from its source metadata file, and five files. This batch gives **nine files** and the expected results with them. **Nothing changes in the code**: the functions of Batch 6 (`dqp_source_fields.py`, SHA-256 bf3ba3eedc32959e887ac51a07eebd67d8e10b7bf969c65cd1cab2ae49690979) read the new files as they are. Batch 6 must be in place before this one.

## What to do

1. **Manifest.** `config/manifest_rows_source_metadata.csv` holds the twelve rows of role `source_metadata` now in force, in the columns of the manifest. In `current23_manifest.csv`, replace the five rows appended with Batch 6 by these twelve:
   - three are the rows of Batch 6, cell for cell (EGDI_2024, WPS_2025, GHI_2025);
   - two name a new file for the same index edition (BTI_2026, SDI_2026). The files of 24 November that Batch 6 named for them are no longer in the manifest;
   - seven are new (GCI_2024, GTMI_2022, HDI_2025, PHDI_2025, GDI_2025, WBL_2026, LNOB_2026).

   The files are found by their Drive id, as in Batch 6. `acceptance/expected_inputs.csv` gives, for each, its Drive id, SHA-256, size and number of rows with an identifier. The shared manifest that carries these twelve rows is `shared_manifest_2026-11-26c.csv` (Drive `1vO9puIBubnmpuWQOCUkCRGF5casDljuq`, SHA-256 a309ed866454c627f0f1273cc0faee11e46d8c710e07626210d28b1857d857c1). For the 23 index editions it is the manifest of 25 November in which the five rows of role `source_metadata` are replaced by the twelve, and nothing else. It also carries two rows that the 23 index editions do not read: the historical files of two earlier editions of the SDG Index (2024, replaced; 2025, added).
2. **Run** the gate and the profiles as after Batch 6. Nothing else is to be placed or changed.
3. **Compare** with the expected tables: `python acceptance/check_source_fields.py Gate_Summary_<date>.xlsx <indicator table>`. The script is the one of Batch 6, byte for byte; it reads the expected tables of the folder it is in, so here it compares with the tables of Batch 7 (its help text still says "Batch 6" and "186 rows").

**The batch is accepted when** the script prints `23 index editions compared, 7 columns each; 487 indicators compared, 1 column each: no difference`, and when the profile workbooks of the index editions that run are the same as after Batch 6, apart from the values of the column `source_type` (listed under "Outputs that move"). The list of disagreements asked in Batch 6 (specification, section 2.2) now shows one index edition: GTMI_2022.

## Outputs that move

- **GTMI_2022 goes OUT_OF_SCOPE by its field.** Its file tags it `score_only` = yes (reason `government_questionnaire`: the government answers the publisher's questionnaire itself, and the publisher checks and scores the answers). The test of Batch 5 says IN_SCOPE, because its calculation metadata has goalposts. **The field decides** (Batch 6, specification section 2.2): `scope_in_force` = OUT_OF_SCOPE and `scope_check` = `disagree`. Its gate status becomes OUT_OF_SCOPE; it was REVIEW. It had no profile before this batch and has none after. The disagreement is a record for us and stops nothing. It is the first real case of one.
- **`scope_in_force`: 12 index editions IN_SCOPE, 9 OUT_OF_SCOPE, 2 NOT_ESTABLISHED** (13, 8 and 2 after Batch 6). **The index editions that run do not change: ten**, the same as after Batch 5.
- **Twelve index editions are tagged** (five after Batch 6): `scope_check` is `agree` for eleven, `disagree` for one, `not_tagged` for the other eleven.
- **Of the 487 indicators (distinct KPI_ID) of the twelve index editions, 486 receive a source type:** 331 `assessed_by_publisher`, 123 `hard_data`, 20 `research_model`, 9 `survey_national_respondents`, 3 `published_score_only`. The one not set is `GTMI_I_31_3` of GTMI_2022: its file has no row for it (the row is asked of our data team; this is why the manifest row of GTMI_2022 has the status `CHECKED_WITH_OPEN_QUESTIONS`, which your code accepts as it did for BTI_2026 in Batch 6).
- **BTI_2026:** the 53 indicators now have a source type (52 after Batch 6). The new file writes the level-of-difficulty factor under `BTI_Q13F`, as the calculation metadata does (`BTI_Q13F` is a provisional identifier: it is matched as it is written and nothing waits for a permanent one, rule `PROVISIONAL-ID-NEVER-BLOCKS-2026-11-25`); the point noted in Batch 6 is closed, and its manifest row is now `CLEAN`.
- **SDI_2026:** indicators 1406 and 1436 become `research_model` (rule `SDI-1406-1436-RESEARCH-MODEL-2026-11-25`; they were `survey_national_respondents` and `assessed_by_publisher`); 20 indicators of 101 are now `research_model` (18 after Batch 6).
- **Profiles.** No row of any profile changes category. In the column `source_type`:
  - SDI_2026: the rows of indicators 1406 and 1436 take the new value;
  - HDI_2025, PHDI_2025 and GDI_2025: the column, empty after Batch 6, is filled for every row;
  - EGDI_2024 and GHI_2025: nothing changes.
  LNOB_2026 and WPS_2025 are tagged but do not run (gate HOLD and REVIEW, unchanged), so they have no profile.

## What this batch replaces in the documents of Batch 6

The rules of Batch 6 all stand. These statements of its documents described the five files of the time and are replaced by this note:

| Batch 6 | Now |
|---|---|
| Specification 2.2: "None of the 23 index editions disagrees today"; section 6: "`scope_in_force` equals `scope_batch5` for the 23" | One disagrees: GTMI_2022 |
| Worked examples: BTI_2026 (50 + 2, one not set, identifier 1244); SDI_2026 (18 `research_model`); HDI_2025 (no source metadata file) | BTI_2026: 51 + 2, none not set. SDI_2026: 64 `hard_data`, 20 `research_model`, 14 `assessed_by_publisher`, 2 `survey_national_respondents`, 1 `published_score_only`. HDI_2025 has its file; an index edition without one is, for example, EPI_2026 |
| Section 3 and section 7: five rows, manifest `shared_manifest_2026-11-25a.csv`; one row `CHECKED_WITH_OPEN_QUESTIONS` (BTI_2026) | Twelve rows, manifest `shared_manifest_2026-11-26c.csv`; the row with that status is GTMI_2022 |
| Section 6: "the 18 index editions without a source metadata file" | Eleven |
| Release note: acceptance sentence with 186 indicators | 487 indicators |
| Release note, README and change log: the counts of the five files (5 tagged and 18 not; 185 of 186 with a source type: 83 / 75 / 18 / 6 / 3; the sentence on the identifier 1244) | The counts under "Outputs that move" |
| `acceptance/edge_cases.csv`, real cases E01 (BTI_2026), E02 (SDI_2026) and E05 (HDI_2025 without a file), and the list of them in specification section 5 | Cases R04, R05 and R08 of this batch. The other cases of Batch 6 stand |
| `code/test_dqp_source_fields.py` run on the real files | The constructed cases still pass. The part on the real files compares with the expected tables of Batch 6 and stops at BTI_2026 with the new file: this is expected. For the real files, the check is the script of step 3 |

## Three things you will see, and need not code

- **PHDI_2025:** the file has five rows; two of them (1361, 1363) are not indicators of the index — the publisher computes them from the other three. The function counts them in `only_in_source_metadata` (2). This is expected.
- **Titles of files.** "PAHDI" (PHDI_2025) and "WBL 1.0" (WBL_2026, index 1021) are titles only; the index edition is the one of the manifest row and of the sheet `Index`.
- **GCI_2024 and WBL_2026** are tagged `score_only` = yes and were already OUT_OF_SCOPE by the test: nothing moves for them.

## Not in this batch

- The source metadata of earlier editions (SDG Index 2024 first) and of the other index editions: later lots of the same form.
- A sheet `Index` with a reason per pillar; the notes shown on the page: later batches, as said in Batch 6.

## Checks made before release

The expected tables were produced by the functions of Batch 6, unchanged, checked by fingerprint, and reproduced by a separate program written from the specification of Batch 6, with the scope function of Batch 5 (322 and 1,948 cells, no difference). The source types of ten of the twelve index editions were also compared with a second, separately written statement of the same values (266 values, no difference); GCI_2024 and GTMI_2022 have no second statement and rest on their file alone.

## Questions, and date of delivery

Questions are welcome before you start: write to Nathalie. Please answer with the date at which your code with this batch will be on Drive.
