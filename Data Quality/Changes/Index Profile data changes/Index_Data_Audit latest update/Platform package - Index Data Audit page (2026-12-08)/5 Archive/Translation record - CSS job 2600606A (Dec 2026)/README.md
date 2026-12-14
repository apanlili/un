# Translation record: CSS job 2600606A (texts of the Index Data Audit page)

*Version of 8 December 2026. This record describes the work as it stands on that date.*

This folder keeps how the Arabic of the texts of the Index Data Audit page was made, for the archive. The page reads its texts from the texts file in folder `1 Texts and Arabic`; nothing here is needed to build the page.

## Files

| File | What it is |
|---|---|
| Translation_record_CSS_2600606A_2026-12-08.xlsx | The record. Sheet Rows has one row per text code (121 rows) with these columns: English; Arabic returned by CSS on 4 Dec; ESCWA remark of 7 Dec; Arabic revised by CSS on 8 Dec; how CSS answered; ESCWA correction of 8 Dec; final Arabic; what happened. Sheets Timeline and Files complete it. |
| Index_Data_Audit_page_texts_Arabic_CSS_2600606A_as_returned_2026-12-04.docx | Arabic as returned by CSS on 4 Dec 2026 |
| Index_Data_Audit_page_texts_Arabic_CSS_2600606A_ESCWA_remarks_FINAL_2026-12-07.docx | ESCWA remarks sent to CSS on 7 Dec 2026 (15 rows) |
| Index_Data_Audit_page_texts_Arabic_CSS_2600606A_revised_by_CSS_2026-12-08.docx | Revision by CSS (Cécile Fakhoury), sent by DCU to Jasmine on 8 Dec 2026 |
| ESCWA_corrections_2026-12-08.csv | The 5 corrections made by ESCWA on 8 Dec 2026, in rows B1, C10 and C10a |
| Translation_record_code_and_check_2026-12-08.zip | The program that made the record, its independent check, the inputs and the result |

The final Arabic, which is the CSS revision with the ESCWA corrections, is in folder `1 Texts and Arabic`.

## In short

The Arabic of 4 Dec was revised in three steps.

**ESCWA remarks (7 Dec).** ESCWA sent remarks on 15 rows. CSS applied 13 of them as suggested. For C10 and C10a, CSS wrote one form for every number instead of the forms for one, two and several. Nathalie Grand kept that choice (decision CSS-2600606A-REVISION-ACCEPTED-2026-12-08).

**CSS harmonisation (8 Dec).** CSS also harmonised 15 rows without a remark: quotation marks «» and no shadda. The words are unchanged.

**ESCWA corrections (8 Dec).** ESCWA corrected three rows itself, with no new round with CSS:
- B1: line break restored;
- C10a: {pillar1} and {pillar2} written without the space;
- C10: «منها» put back, as in the CSS file of 4 Dec;
- C10a: comma put back, as in the CSS file of 4 Dec.

**Check.** `check_translation_record.py`, written apart from the program, reads the Word XML. It finds every Arabic of the record equal to its file, the remarks on the 15 rows that carry one, and the corrections on the rows of the log: 6 checks, 0 failed.
