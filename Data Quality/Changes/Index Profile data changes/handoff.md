# Handoff: Index Data Audit page data and developer guide

State as of 14 December 2026 (evening). Committed on branch `batch-5` (not pushed).

## What this is

The Index Data Audit page on ISPAR shows, for one country and one index edition, how the figures used by the index
compare with the international sources. It sorts indicators into six boxes, gives a conclusion, and has tables per
box, a year-of-data table, a pillar table and a comparison with country groups.

Nathalie Grand (DQP) specified the page in a package of 8 December 2026: texts file, reference inputs, data map,
test cases and reference pages. The web team is Samer's.

Our job is to deliver one Excel workbook per index edition that the web team can show without logic of its own, and
a guide that wires the workbook to the page.

## Design in one paragraph

The workbook `Profile_Input_ISPAR_v2_<index>.xlsx` holds only what changes with the country, the index or the figures
(Alfonso, 14 December, later: "if a column or header is the same in each page view, then it's not a datapoint I need
to provide"). Three kinds of text:
- **Fixed** (box titles and lines, captions, links, legend, button, foot, table headers T1-T9, labels): the web
  team's, from Nathalie's texts file by code. Not in the workbook.
- **Template with a name, a count or a year** (S1-S6 titles and links, F1, F2, F4, E3-E6, S4a, Y10, the score-only
  notice): the template is the web team's; the values are in `Countries` (names and counts) and `Edition`.
- **Chosen or built by the data-map rules** (conclusion, F6, box 2 explanation, notes, table cells): written in full
  in the workbook, from the texts file by code. No sentence is typed in our code, apart from the three small pieces
  listed under open questions.

The web team filters a sheet by `ISO` and `lang` (en or ar), sorts by `order`, shows the cells and fills the
templates. They count S1b on the tree themselves (indicator rows under a node; checked equal to our counts on all
1,179 nodes of the test editions) and pick singular or Arabic dual forms by the count, as the texts file gives them.
This is close to Nathalie's spec; the difference is that the codes of the rule-chosen texts are chosen in our run.

## Where things are

| What | Path (from `Data Quality/`) |
|---|---|
| Workbook assembly: data sheets, release values, Columns, allowed values | `utils/audit_page.py` |
| The page data: rule-chosen texts, tables, tree, names and counts for the templates; Arabic forms | `utils/audit_view.py` |
| Conclusion rules; loading the texts file and reference inputs; Arabic form choice | `utils/audit_texts.py` |
| Called from | `metadata_v1.9.py --ispar` (and the v1.9 notebook, cells "Country Profile Input into ISPAR v2") |
| Checks (with `as_shown`: the page as the web team builds it) | `Changes/Index Profile data changes/check_audit_page.py` |
| Guide generator | `Changes/Index Profile data changes/make_guide.py` |
| Guides (HTML and checklist xlsx) | `Changes/Index Profile data changes/page_wiring.html` (Lebanon GII 2026), `page_wiring_egdi.html` (Somalia EGDI 2024), plus their `.xlsx` |
| Nathalie's package (inputs read by the code) | `Changes/Index Profile data changes/Index_Data_Audit latest update/Platform package - Index Data Audit page (2026-12-08)/` |
| Country groups reference | Drive inputs folder, else `Index_Data_Audit latest update/Country groups reference (2026-12-08b)/` |
| Working log, decisions, open items | `Index_Data_Audit latest update/notes.md` |
| Draft note to Nathalie (not sent) | `Index_Data_Audit latest update/note_nathalie.md` |
| 11 index rows missing from the reference inputs (draft for the DQP) | `Index_Data_Audit latest update/indices_draft.xlsx` |
| Real output folder | `C:\Users\alfon\Desktop\UN\Data\Profile Input ISPAR` |
| Published guide (private claude.ai artifact) | "Audit Page Data Wiring", https://claude.ai/artifact/EWUuxgbyBbfjaL4Z73eg88 |

## The workbook

| Sheet | One row per | Notes |
|---|---|---|
| Read me, Columns | | How to read it; every column with its meaning and allowed values |
| Edition | the edition | `page` = audit or score-only notice; index names; date; Y10 years; notice fields (`score_scale` carries its "from") |
| Countries | country, language | `country` (starts a text: "The Sudan"), `country_in_text` ("the Sudan"), the six box counts, `n_in_boxes`, `n_later_at_source` |
| Page texts | country, language, text | Only the rule-chosen texts: conclusion (no F2 heading), F6, box 2 explanation, notes; `codes` trace each to the texts file |
| Tree | country, language, indicator | `level_1`-`level_3` (more if an index is deeper; empty where a branch is shorter), `KPI`, `indicator`, `box`, `label_code`, chart |
| Box tables | country, language, box, indicator | `pillar`, `pillar_text` (S2a, shown where the pillar changes), named columns of T1-T5 (`indicator`, `year_used`, `value_used` ...; empty where the box's table has no such column), chart |
| Recent, Years, Pillars, Compare | country, language, row | Named columns in the order of T6-T9; Recent `latest_year_at_source` is the year only, the page adds S3a |
| Cells | country, indicator | Release values; not for the page, kept for the checks |

- **Score-only editions** (BTI, WBL, ODPI, GTMI, GCI) get Edition, Countries (names of the 21 ESCWA members, for F1
  and F2) and Page texts: the notice written in full, `main` = SO2 and `body` = SO3 plus the two paragraphs
  `score_reason` picks, one paragraph per line (Alfonso, 14 Dec).
- **Arabic rows** follow the same rules. Numbers are figures, and the Arabic form (one, two, three to ten, eleven and
  more) is chosen by its content. A cell stays empty while a name in it has no Arabic: today that's the countries,
  most indices, the groups, the organisations and the date.

## How to run

The Python is `C:/Users/alfon/repos/un/.venv/Scripts/python.exe`. Set `PYTHONUTF8=1`. Run from `Data Quality/`.

```bash
# test run into a scratch folder (always first)
python metadata_v1.9.py --ispar --no-metadata --out <scratch folder> --index index_9 index_1051 index_1053 index_1022 index_1050 index_1032_2026 index_7

# real run, all editions, into the ISPAR folder (ask first; see below)
python metadata_v1.9.py --ispar --no-metadata

# checks: box counts and all 1,027 coded texts of the 9 test cases, columns, release values
python "Changes/Index Profile data changes/check_audit_page.py" <folder> --release "Changes/Batch_9/DQP_Batch9_release1.1_2026-12-08/acceptance"

# guides (from Changes/Index Profile data changes/)
python make_guide.py --audit <folder>/Profile_Input_ISPAR_v2_index_7.xlsx --notice <folder>/Profile_Input_ISPAR_v2_index_1053.xlsx
python make_guide.py --audit <folder>/Profile_Input_ISPAR_v2_index_9.xlsx --notice <folder>/Profile_Input_ISPAR_v2_index_1053.xlsx \
  --iso SOM --case SOM_EGDI_2024 --refpage zip --title "Audit Page Data Wiring (Somalia, EGDI 2024)" \
  --out page_wiring_egdi.html --xlsx page_wiring_egdi.xlsx
```

A full real run takes a few minutes. Test editions: `index_9` EGDI 2024, `index_1051` LNOB 2026, `index_1053` BTI
2026, `index_1022` WPS 2025, `index_1050` GHI 2025, `index_1032_2026` SDG Index 2026, `index_7` GII 2026.

## Current state

- **Lean layout (only what changes):** built 14 December (later) and tested in a scratch run of the seven editions
  above (`run9` in that session's scratchpad).
  - `check_audit_page.py` now fills the templates and adds the fixed texts the way the web team will (`as_shown`), then
    compares: 976 of the 1,027 coded texts equal, the same as the previous layout.
  - Box counts (now read from `Countries`) match 8 of 9 cases; columns are all described; release values are equal.
  - Every remaining difference is explained by data, listed below.
  - Size, GII 2026: Page texts 690 -> 52 rows; Boxes sheet gone; the BTI notice 210 rows of paragraphs -> Edition plus
    42 name rows.
- **Real folder:** all 22 workbooks were rerun on 14 December (night) with the tree by levels and the notice in two
  cells. The latest layout (named table columns, Box tables with `pillar` and `pillar_text`, no pillar rows) is in
  only the three guide editions: GII 2026 (index_7), EGDI 2024 (index_9) and BTI 2026 (index_1053), rerun on Alfonso's
  instruction. **The other 19 still have `c1`... table columns and pillar rows: rerun them before the platform team
  gets the files** (`python metadata_v1.9.py --ispar --no-metadata`, about 30 minutes; ask first).
- **Guides:** both in the repo are built from the scratch workbooks.
  - One example of each kind of row, one path down the tree, one arrow per table row; fixed texts grey with their
    code; templates with only their values wired.
  - No "Open points" card or sheet (removed 14 Dec on Alfonso's request; the open points live in
    `note_nathalie.md` and the notes).
  - Lebanon GII: 52 arrows (was 90); 50 of 50 texts equal to the reference page of 30 November.
  - Somalia EGDI: 41 arrows (was 67); 85 of 86 texts equal to test case 1 (the label typo).
- **Published guides (private):** "Audit Page Data Wiring" (GII), https://claude.ai/artifact/EWUuxgbyBbfjaL4Z73eg88,
  version 1797248374-1a89 (named columns, two tree rows, no open points); "Audit Page Data Wiring (Somalia, EGDI 2024)", https://claude.ai/artifact/3K1oUe7w9VEXJf6NRnxPxr.
  Not to be shared with the platform team before Nathalie replies on the mapping sheet.
- **Reply to Nathalie:** `note_nathalie.md`, with a placeholder for the rework answer (her point 2). Not sent;
  Alfonso sends it with `page_wiring.xlsx` and `page_wiring.html`.
- **Backups** of the files before this change: that session's scratchpad `backup/` (not durable).

### Known differences against the test cases (not bugs)

- **State of Palestine, WPS 2025:** our reading of the historical file (PES read as PSE), decided by Alfonso.
- **SDG Index 2026 pillar names:** our Clean metadata writes "SDG16- Peace, …"; the plan writes "Goal 16: Peace, …".
- **EGDI label typo:** our metadata says "E-government Iteracy"; the UCE corrects it in v45b.
- **BTI notice scale:** the plan writes "from 1 to 10"; we write the full scale "1 to 10 (10 best, 1 worst)".
- **Kuwait LNOB ST3 sentence:** Batch 9 source types mark two box-1 indicators as surveys. The plan page has none and
  was likely made before the source types existed. The test case passes; it is noted for Nathalie.

## Nathalie's email of 14 December (`email_12-14/email.txt`) and what was done

1. **Manifest.** Our runs read `Reference Data/DQP Manifest/current23_manifest.csv`. Compared with
   `shared_manifest_2026-12-08b.csv` (Drive, `02 Indices/0000 Cross-index ...`): all 95 raw, historical, metadata and
   source-metadata rows and every provenance file are the same Drive ids; one extra local row (ODPI 2022 corrected
   source metadata, 6 Dec). No rerun was needed for it. Each workbook's Read me ("Made by") now names the manifest
   and its sha256. Reading the shared manifest directly is for the code rework (out of scope here). Asked her which
   seven files the gate status of 11 Dec names.
2. **Rework / release 1.1:** out of scope here (Alfonso's other thread); the audit checks use release 1.1.
3. **N1:** she quotes Y13's wording. Y13 (carried_since) is no longer shown (`audit_view.View.comparison`) until
   Batch 10; N1 was already not shown. Asked her to confirm.
4. **Mapping sheet:** the guide's wiring lists and `page_wiring.xlsx` (sheet Values) have a column "Data map" citing
   her data map 08e (D01-D24, text codes, data fields; not exhaustive, Alfonso: "as long as it is tracked to the
   same guide"). Sheet "Not in the data map" lists what the workbook carries that the map does not have
   (`make_guide.NOT_IN_MAP`); she asked us to list such fields, not add them, and to see the sheet before the
   platform team. The guide may be published privately; it is not to be shared with the platform team before she
   replies.
5. **Reply:** `note_nathalie.md` is now the reply to her email (date given: 16 December). Point 2 has a placeholder
   for Alfonso's rework answer. Alfonso sends it, with `page_wiring.xlsx` and `page_wiring.html`.

## Next

1. Alfonso fills point 2 of the reply and sends it, with the checklist and the guide (promised for 16 December).
2. Nathalie's answers: which seven files the gate status names; Y13 confirmed; the "Not in the data map" list (keep
   the computed values in the workbook, or leave them to the page as her map says).
3. Then: share the guide with the platform team, and announce the format change once.

## Open questions for Nathalie

These are all in `note_nathalie.md`:

1. Arabic names: a sheet of pillar names in Arabic, and what the Arabic page shows while names are missing.
2. Someone who reads Arabic to review the generated Arabic for the nine test cases.
3. When only one indicator needs action, no form of C10 reads correctly, so we show no pillar sentence. Is that right?
4. "the" before country names: we add it for ARE, SDN and SYR. Can the reference inputs carry the form used in a
   sentence?
5. Forms given only as edits with ellipses (C4, C5a, C8, X3, C10, C10a, C10b, Y6): we spell them out and stop the run
   if the wording changes. Full sentences would remove that step.
6. Three typed pieces need codes or an exact rule: "from" in SO3, "of" in the Compare country row, and the list of
   organisations in F6.
7. T9 first column title: the texts file says "Countries", the plan says "Share of the {N} {index} indicators…". We
   follow the texts file.
8. Which countries list a score-only index in the selector.

Other items still open (see `notes.md`, "Still open"):
- UCE source metadata for GII 2026 and FII 2025.
- The UCE display list of organisations, with Arabic.
- The combined series for WPS 2025 indicator 1118.
- Y3 and N1, which need DQP fields.
- Confirmation of `indices_draft.xlsx`: IDI, EPI, HDI 2024 and PHDI 2024 currently fall back to the key prefix as
  their index name.
- Five out-of-scope editions (DARE, EPART, WBL2, WJP, WPF) that aren't tagged score-only and get no workbook.

## Decisions to keep

- **Format:** one workbook per edition, Excel, the fixed name `Profile_Input_ISPAR_v2_<index>.xlsx`, replaced on each
  run. The v1 workbook is untouched.
- **Profile countries:** the 21 ESCWA members, taken from the country groups reference (DJI in, COM out).
- **Group statistics:** computed over every country of the edition.
- **Categories and values:** those of the DQP release, never recomputed.
- **Small chart (Y12):** counts countries by `year_ref` (Nathalie, 30 November). The axis runs from the first year,
  or the edition year minus five if that's earlier, to the edition year. The country's bar is dark only in boxes 1
  and 2; the dashed line is at the edition year minus four.
- **Numbers:** English writes one to twenty in words in sentences, figures elsewhere. Index values have two decimals
  at most. Source figures are rounded half up to two decimals, as on the reference pages.
- **Only what changes goes in the workbook** (Alfonso, 14 December, later; replaces "the workbook is the page" of
  the same morning). Fixed texts and templates are the web team's, from the texts file. Keep it lean: no node counts
  in the tree (no indicator sits under two parents in any edition, so a plain count is safe).

## Risks and gotchas

- **Two copies of the rules:** they now live in our code and in Nathalie's own builder. A rule change of hers must be
  made here too, and the test cases are the only guard.
- **Changes need a rerun:** a new texts file, new reference inputs or Arabic names reach the page only at the next
  run. The code picks the newest `..._texts_for_the_platform_<version>.json` and `..._reference_inputs_EN-AR_<date>.xlsx`
  in the package folder of the repo, so a new version has to be copied there.
- **Format changes:** the format has changed several times this week (four times, with the lean layout), and Samer's
  import must follow. Announce it once, with the note.
- **Templates on the web side:** a template the web team fills must get the same values we used to write (country in
  its sentence form, singular and dual forms by the count). `check_audit_page.as_shown` is our copy of that logic;
  if the web team's page differs from it, compare with it first.
- **Locked output file:** a workbook open in Excel makes its edition fail with `PermissionError`. Close it and rerun
  that edition with `--index`.
- **No history:** pages say "Audit of {date}", but each run overwrites the workbooks. Keep dated copies if history
  matters.
- **Tooling:**
  - In Bash heredocs a double backslash arrives as a single one; write Python that needs backslashes with a file.
  - `python -I` ignores `PYTHONUTF8`; use `-X utf8`.
  - Headless Edge screenshots sometimes write nothing; retry with a new `--user-data-dir`.
