Subject: Re: Index Data Audit page: files in force, N1, and the first version of the mapping sheet

Dear Nathalie,

Thank you. Answers on the four points, then the mapping sheet for your review.

1. Files in force. Our runs read our copy of the manifest, current23_manifest.csv. I compared it file by file
   with shared_manifest_2026-12-08b.csv: for every index edition we run, the raw, historical, metadata, source
   metadata and provenance files are the same (95 rows, same Drive ids), so the files repaired on 8 December are
   the ones we read. The only extra row in our copy is the corrected source metadata of ODPI 2022 (6 December), a
   score-only index. Which seven files does the gate status of 11 December name? I would like to check them
   against the run. From now on, each workbook records the manifest it was built from (name and checksum, sheet
   "Read me"). Reading the manifest in force directly, rather than a copy, will be part of the rework.

2. Rework and release 1.1. [ALFONSO: rework answer and the acceptance logs before and after.] The checks of the
   audit page run on the acceptance files of Batch 9 release 1.1 (8 December); release 1.0 can be removed.

3. Note N1. N1 is not shown. The sentence you quote, "The source reports the same figure since...", is Y13 in the
   texts file, filled from carried_since. We have removed it from the page until the Batch 10 definition. Could
   you confirm that Y13 is the note you meant?

4. Mapping sheet and guide. Attached is a first version, for you only, before anything goes to the platform team:
   - page_wiring.xlsx: every value the page shows, with a column "Data map" citing your data map of 8 December
     (element ids D01-D24, text codes, data fields).
   - Its sheet "Not in the data map" lists what the workbook carries that your data map does not have, for you
     to decide. Two groups:
     a. Values the data map leaves to the page that the workbook gives computed: the box counts (D01, D03), the
        share of countries using the reference years (D08), the small chart (D16), the first and last year
        (D19), the pillar and comparison tables (D20, D21), and the texts built from the rules (conclusion,
        notes, comparison sentences, the score-only notice D22). Should they stay in the workbook, or be left to the page as in the map?
     b. New fields: the country name in a sentence ("the Sudan", question 4 below), the code of the violet
        label, the tree as a table (one row per indicator with the levels above it, and its box), the word "from" in the scale of SO3 (question 6),
        and the Arabic of the index name and of the scale.
   - page_wiring.html: the same as a guide, one section per page section, with the data map references in each
     wiring list.

   The workbook carries only what changes with the country, the index or the figures: fixed texts and table
   headers stay with the web team, read from the texts file by code, and templates such as "How {country}
   compares" are filled from the workbook's names and counts.

Timing: the rework and the mapping sheet by 16 December.

Check against the test cases (the workbook cells, with the fixed texts and templates filled as the web team will):
of the 1,027 coded texts of the nine plan pages, all are equal except these, which differ because of the data, not
the rules:
- State of Palestine, WPS 2025: our reading of the historical file, as agreed.
- SDG Index 2026 (Somalia and Lebanon): the pillar names. The data map says "text as in the metadata"; our Clean
  metadata writes "SDG16- Peace, Justice and Strong Institutions", the plan "Goal 16: Peace, Justice and Strong
  Institutions". Which metadata do the plan pages use?
- EGDI 2024 (Somalia and Egypt): our metadata writes the label "E-government Iteracy" (one of the typos the UCE is
  correcting in v45b).
- BTI 2026 notice: the plan writes the scale "from 1 to 10"; the Edition fields give "from 1 to 10 (10 best, 1
  worst)".

Open questions on the page:
1. Arabic names. A cell stays empty while a name in it has no Arabic: today the countries, most indices, the
   groups, the organisations and the date. Could the reference inputs get a sheet of pillar names in Arabic? And
   what should the Arabic page show meanwhile?
2. Checking the Arabic. Could someone at the DQP or CSS read the Arabic of the nine test cases once the names are
   in?
3. One indicator that needs action. When only one indicator is outside box 1, no form of C10, C10a or C10b reads
   right ("Of the one indicators ..."), so we show no pillar sentence. Is that what you intend?
4. Country names in a sentence. The plan writes "the United Arab Emirates"; the reference inputs give "United Arab
   Emirates". We add "the" for the United Arab Emirates, the Sudan and the Syrian Arab Republic. Could the
   reference inputs carry the form used in a sentence?
5. Edits in the texts file. Some forms come only as edits with ellipses (the singular of C5a, C8, X3, C10 and C10a;
   the plural of C4; "All {n}" of C10b; "year of data" of Y6). A full sentence for each form would remove the step
   in which we spell them out.
6. Three small pieces are not in the texts file: the word "from" before the scale in SO3, "of" in the country row
   of "How {country} compares" ("60 (9 of 15)"), and the list of organisations in the meta line F6 (we list them
   all, most frequent first). Could they get codes, or the exact rule?
7. T9: the texts file says "Countries" for the first column title of "How {country} compares"; the plan shows
   "Share of the {N} {index} indicators in each category (%)". We follow the texts file until you send one wording.
8. Score-only notices: the workbook of a score-only index lists the 21 ESCWA members. Which countries should list a
   score-only index in the selector?

Best regards,
Alfonso
