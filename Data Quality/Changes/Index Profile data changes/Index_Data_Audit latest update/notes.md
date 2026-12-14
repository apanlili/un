# Index Data Audit page: data for the platform team (11 Dec 2026)

Scope: the data the page reads, produced by Metadata Automation v1.9. Texts, Arabic and layout are the platform
team's. Package of 8 Dec 2026: `Platform package - Index Data Audit page (2026-12-08)/`.

## Decisions (the user, 11 Dec)

1. **Format.** The user sends the platform team the Excel file of the new code block:
   `Profile_Input_ISPAR_v2_<index>.xlsx`, one per index edition.
2. **ESCWA members.** Switch to the 21 member States of the country groups reference, which include Djibouti and
   not the Comoros.
3. **Palestine, WPS 2025.** Our reading goes to the platform. The historical file codes Palestine `PES`, which we
   read as PSE.
4. **Editions.** The code is not limited to the 11 indices of the reference inputs. It writes a workbook for every
   edition that runs.

## What was built

- `utils/audit_page.py` builds the workbook from what the run has already computed. It recomputes nothing and
  writes no sentence.
- Sheets:
  - `Read me`: the edition, the date, the groups file, and every column with its data-map element or text code.
  - `Edition`: one row with the page kind (audit or score-only notice), the profile date and the index fields.
  - `Countries`: the 21 ESCWA members, with subregion, coverage and box counts (a check).
  - `Indicators`: label, pillar, source type, `international_source`, flags, and y1, y1_pct, y2, y2_pct.
  - `Structure`: the tree of the Clean calculation metadata.
  - `Cells`: every country and indicator, with the release cells-file columns under the same names.
  - `Groups` and `Group shares`: members and box shares of ESCWA, GCC, Mashreq, Maghreb, Arab LDCs and World.
- `Columns` (added 13 Dec): every column of every sheet, with "Read by the page" (key, yes, no), its meaning and
  its values.
- Score-only editions such as BTI 2026 get `Read me`, `Columns` and `Edition` only, so the notice page has its fields.
- Notebook v1.9: cells 25-27 now call the module. The Setup cell reads the 21 ESCWA members and writes the
  notice workbook for a score-only edition before it stops.
- Script v1.9: `--ispar` and `--all-outputs` also write the v2 workbook, including the notice for score-only
  editions. The batch runner has an optional hook for that (`utils/batch9_functions.py`).
- Country groups: the newest approved `country_groups_<version>.csv` in the UCE Drive inputs folder, else the
  copy in `Country groups reference (2026-12-08b)/`.
- `utils/index_files.ESCWA_MEMBERS` (22 codes) and `utils/ispar_page_texts.py` are unchanged, for v1.5 to v1.8.
- Check: `../check_audit_page.py <folder> --release <acceptance folder>`.

## Checks (scratchpad, 11 Dec)

| Check | Result |
|---|---|
| The 9 test cases (box counts, N, F4, notice) | 8 of 9 equal. Case 6 (PSE WPS 2025) differs by decision 3. |
| `Cells` against `expected_<edition>.csv` of Batch 9 release 1.1, every column | Equal for EGDI 2024, GHI 2025, GII 2026, HDI 2025 and SDG 2026. WPS 2025 differs on Palestine (decision 3) and on four untested columns of KPI 1118 (see below). |
| Release `check_outputs.py` after the ESCWA switch | PASS (GHI 2025, EGDI 2024) |
| Notebook run (copy, GHI 2025) against the script | Same workbook except the run id |

## Real run (11 Dec, approved)

`python metadata_v1.9.py --ispar`, every edition of the manifest, exit 0. It wrote 22 workbooks
`Profile_Input_ISPAR_v2_<index>.xlsx` to `Desktop/UN/Data/Profile Input ISPAR`. It also replaced the v1 ISPAR
inputs and wrote new dated Metadata Automation workbooks and a gate summary.

| Result | Editions |
|---|---|
| Audit workbook (17) | EGDI 2024, EPI 2026, FII 2025, GDI 2025, GHI 2025, GII 2026, HDI 2024, HDI 2025, IDI 2024, LNOB 2026, PHDI 2024, PHDI 2025, SDG 2023, SDG 2024, SDG 2025, SDG 2026, WPS 2025 |
| Score-only notice (5) | BTI 2026, GCI 2024, GTMI 2022, ODPI 2022, WBL 2026 |
| Out of scope by the Batch 5 test, not tagged score-only: no workbook (5) | DARE 2020, EPART 2024, WBL2 2026, WJP 2025, WPF 2026 |
| Blocked by the gate (1) | IIAG 2024 (KPI 3051, as before) |

Checks on the real files: test cases 8 of 9 (Palestine by decision). Release `check_outputs.py` PASS on 11 of 12
editions; WPS 2025 differs on Palestine only. `Cells` equals the release cells file for 11 editions; WPS 2025
differs on Palestine and four untested 1118 columns.

## Ease of use for the developer (13 Dec, the user: "yes")

Review of the 22 workbooks and the guide as the developer would use them. Done:

1. **Names that look like display names.** Renamed so they read as data values: `Cells.country` (the publisher's
   spelling: "lebanon", "Egypt, Arab Rep.") and `Countries.country` / `Groups.country` ("Palestine, State of") are
   `country_as_written`; `group_name` is `group_name_as_written`; `Edition.index_full_name` ("SDG", "WPS", empty for
   IDI) is `index_name_as_written`; `Edition.index_name` (index_1051) is `automation_name`. `Countries.subregion_name`
   is dropped (the name comes from the reference inputs, sheet Groups, by `subregion`). The Read me says every name
   shown comes from the reference inputs, by key.
2. **Editions missing from the reference inputs.** 11 of the 22 editions have no row in the sheet Indices, so the page
   has no {index} for them. `indices_draft.xlsx` drafts the 11 rows for the DQP: HDI 2024, PHDI 2024 and SDG 2023-2025
   copy the row of their other edition; EPI 2026, IDI 2024 and WBL 2026 have a proposed name (the metadata gives only
   an acronym or nothing); GCI 2024, GTMI 2022 and ODPI 2022 take the name of the Clean metadata.
3. **Which columns to read.** New sheet `Columns`; in every sheet the keys come first, then the columns the page
   reads, then the others. Cells: 18 read, 12 kept only to match the release (country_as_written, published_value,
   match, a1_cap_adjusted, most_frequent_year, second_year, a_years_from, floor_year, recent_from, bucket_batch4,
   note_ids, carried_forward). `second_year` of Cells is not y2 of Indicators: the guide and `Columns` say so.
   The Read me also says: read every cell as text (IDs, and page_category "NA", which pandas would read as missing),
   flags are "yes" or empty, short_series and a1_cap_adjusted are TRUE/FALSE as in the release, and how the sheets
   join.
4. **Check.** `check_audit_page.py` also checks that every column is in `Columns` and holds only its allowed values
   (`audit_page.ALLOWED`).

Rerun 13 Dec (approved): `python metadata_v1.9.py --ispar --no-metadata`, exit 0, with the changes below. The same
22 workbooks (17 audit, 5 notices), 5 untagged out of scope, IIAG 2024 blocked. Checks on the real files:
test cases 8 of 9 (Palestine by decision); every column of the 22 workbooks described in `Columns` and its values
allowed; `Cells` equal to the release cells file for 11 editions, WPS 2025 different on Palestine and on KPI 1118
only, in columns the page does not read (most_frequent_year, second_year, a_years_from, recent_from, bucket_batch4).

## Less is more (14 Dec, the user: "simplify the mapping")

- Workbook: only the columns the page reads, 64 instead of 123. Gone: the `Groups` sheet, the name columns
  (`*_as_written`; every name comes from the reference inputs), the index_id/edition key on every row, the release
  columns the page does not read, `kind` and `order` of Structure, the trace columns of Edition (now in the Read me).
  source_type and the two KPI flags are in `Indicators` only; short_series is `yes` or empty like the other flags.
  IDI 2024 (no Clean metadata) takes the series name as indicator_label.
- Guide: each value wired once (country, index, edition, date in 01; indicator name, source, small chart in 05; one
  group row in 13): 102 wires instead of 132. Header: two short cards, open points folded, no sheet table. Section 15:
  41 grouped rules for the 123 codes. Checks folded at the end. Still 59 of 59 texts equal.
- Then (the user: "do 1"): the workbook does the counting and rounding, so the page copies instead of computing.
  New: `Chart` (KPI, year, n_countries for Y12), `Tree counts` (per country and node: indicators under it and the
  country's rows per box, for S1b, S2a, T8 and C10), `ref_years` / `ref_share` in Indicators, `years_behind` in Cells
  (Y4), `pct_*` in Countries, whole per cent in Group shares. Cells keeps only the countries of Countries (SDG 2026:
  1,919 rows instead of 17,069). Guide: worked-out wires 44 -> 25 (the rest choose sentences); 59 of 59 still equal.
- Asked of the DQP next (not done): the workbook choosing the text codes (a sheet of codes and values per page), and
  a texts file with one cell per piece of text.
- Real run of three editions only (14 Dec, the user: "just run a few"): LNOB 2026, BTI 2026, EGDI 2024 in the new
  format; test cases 1, 2, 4, 8 equal, columns and release check PASS. Guide rebuilt from the real LNOB/BTI files
  (102 wires, 59 of 59) and republished (artifact version 1797227416-d7bc).
- Real run of the other 19 (14 Dec, the user: "In my local folder? yes"): `--ispar --no-metadata --index ...`, exit 0,
  15 audit workbooks and 4 notices (WBL 2026, ODPI 2022, GTMI 2022, GCI 2024); gate summary
  `Gate_Summary_20261214_2.xlsx`. All 22 workbooks of the folder are now in the new format (17 audit, 5 notices).
  Checks on the whole folder: test cases 8 of 9 (case 6, Palestine WPS 2025, by decision 3); every column described
  and its values allowed; `Cells` equal to the release cells file for 11 editions, WPS 2025 different on Palestine
  only. The KPI 1118 difference of 13 Dec is gone because `Cells` no longer has the columns it was in.
- Conclusion written in full (14 Dec, the user: "go ahead with consolidating the conclusion texts, well within the
  requirements"): new sheet `Page texts` (ISO, place, codes, english, arabic), built by `utils/audit_texts.py` from
  the texts file and the reference inputs; four places (title F2, main C1-C3, violet ST4/ST3/RM2, body C4-C10b). The
  web team shows the cells. Guide section 03 is now four copied cells (96 wires); the conclusion's eight text rules
  are one; open point 1 is now the Arabic of the conclusion. `check_audit_page.py` checks the conclusion against
  the Expected texts.
  Scratch run of six editions (run7): 19 of 24 conclusion texts equal. The others: PSE WPS 2025 (2, by decision 3),
  SDG Index 2026 pillar names (2: our metadata "SDG16- Peace, ..." against the plan's "Goal 16, Peace, ..."),
  Kuwait LNOB ST3 (1: Batch 9 source types give two box-1 indicators as surveys; the plan page has no source-type
  text). Arabic: forms chosen by content (tested for 1, 2 and 6 on every code), numbers in figures; empty for now
  (no Arabic country names in the reference inputs; no sheet for pillar names). One indicator outside box 1: no
  pillar sentence (no form reads right). "the" before ARE, SDN, SYR. Questions in `note_nathalie.md` (not sent).
  Not yet in the real folder: the real rerun and the guide's republish wait for approval.
- Two guides (14 Dec, the user: "base the wiring helper on Lebanon GII, and another version on Somalia/EGDI 2024"):
  `../page_wiring.html` (Lebanon GII 2026, all six boxes; 56 of 57 checks equal against lebanon-gii.html of 30 Nov,
  the miss is F7, added 7 Dec) and `../page_wiring_egdi.html` (Somalia EGDI 2024, test case 1; 41 of 41 against the
  test cases and reference page of 8 Dec; boxes 2, 4 and 6 empty, so those sections keep only their title and why).
  Built from the scratch workbooks (run7). `make_guide.py` takes --iso, --case, --refpage, --title; examples are
  chosen from the data. Fixed on the way: source figures two decimals at most, half up (both reference pages:
  53.958 -> 53.96; the guide wrote them as the source does); the small chart per technical note 4 (years from the
  first year or the edition minus five to the edition, dark bar only in boxes 1-2, "year: count", 120 x 26);
  Y6 filled; X1 under the name in boxes 3 and 5; "0" not "0 (0)" in the comparison row.
- Real rerun (14 Dec, the user: "Rerun and rebuild the guides"): `--ispar --no-metadata`, all editions; EGDI 2024
  failed once (its workbook was open in Excel) and was rerun alone. All 22 workbooks now have Page texts. Checks:
  test cases 8 of 9 (PSE), conclusion 19 of 24 (the five data differences above), columns valid, release equal
  except PSE in WPS 2025. Warnings: IDI 2024, EPI 2026, HDI 2024, PHDI 2024 not in the reference inputs, so
  {index} is the key prefix (indices_draft.xlsx). Both guides rebuilt from the real files (GII 56 of 57, EGDI 41 of
  41). Not republished.
- The page as tables (14 Dec, the user: "1 to 1 between a section of the page and a table of the workbook ... simple
  for the web team; redundancy is fine"; "texts like the comparison column should be one thing the developer
  pastes"). New `utils/audit_view.py`: one sheet per section (Page texts, Boxes, Tree, Box tables, Recent, Years,
  Pillars, Compare), rows for lang en and ar, every cell as shown (texts chosen and filled, sentences joined, numbers
  formatted, small chart in chart_*). The data sheets (Countries, Indicators, Structure, Tree counts, Chart, Group
  shares) are built but no longer written; Cells is kept for the checks; Edition gives the page kind. Notices: Page
  texts for the 21 members. `check_audit_page.py` now checks all 1,027 coded texts of the nine plan pages (sheet
  Expected texts). Scratch run8: all equal except data (PSE; SDG pillar names "SDG16-" against "Goal 16:"; EGDI label
  typo "E-government Iteracy", UCE v45b) and open point SO3 scale. `make_guide.py` rewritten: one panel per section,
  one copied arrow per column (EGDI 67 arrows, 85 of 86; GII 90 arrows, 39 of 39 against the page of 30 Nov, F7
  aside). `text_rules.py` deleted (its rules are in audit_view.py; copy in the scratchpad). note_nathalie.md
  rewritten for the whole page (8 questions). Real folder not rerun yet.
- Y12 "Years used, all countries" (data map D16, texts Y12, technical note 4): per indicator, the countries of the
  edition by year_ref (Nathalie, 30 Nov, option A), not year_used; `Chart` already counts it so.

## Only what changes (14 Dec, later, the user's feedback on the guide)

The user: static texts and headers are the platform's; "only a text that is dynamic is where I would provide a
datapoint". Measured on the scratch workbooks first: box titles and lines, captions, links, legend, foot and every
table header had one value across six editions and 21 countries (headers apart from "Year used for {country}").

- Workbook: Page texts keeps only the rule-chosen texts (conclusion without F2, F6, box 2 explanation, notes); new
  sheet Countries (country, country_in_text, the six counts, n_in_boxes, n_later_at_source); Boxes removed; tables
  without header rows; label -> label_code; Recent c5 = the year (the page adds S3a); Tree = ID, parent_ID, box (no
  count text, no box title: the page counts S1b, equal to ours on all 1,179 nodes); Edition + index names and Arabic,
  score_scale with "from" (question 6), score_scale_ar; score-only workbooks = Edition + Countries.
- No indicator sits under two parents in any of the 22 editions, so the user chose to keep the tree lean (no counts).
- Check: `as_shown` fills the templates as the web team will; 976 of 1,027 equal (unchanged).
- Guide: one example per kind of row, one path down the tree, one arrow per row; GII 90 -> 51 arrows, EGDI 67 -> 40.
- Found: in SO2 and SO3 {index} stands for "index edition" ("The BTI 2026 publishes only scores"), while F6 and C1
  have {index} {edition} apart. Written in the Columns meaning of index_name and in the guide.

## Nathalie's email of 14 Dec

- Manifest: our copy current23_manifest.csv = shared_manifest_2026-12-08b.csv for every file we read (95 rows +
  provenance); extra local row ODPI 2022 source metadata (6 Dec). Workbooks now record the manifest (Read me).
- Y13 removed until Batch 10 (her "N1" quotes Y13's wording; N1 was never shown).
- Guide and checklist cite the data map 08e in a column "Data map"; checklist sheet "Not in the data map".
- Reply drafted in note_nathalie.md (16 Dec), placeholder for the rework answer.

## Guide for the developer

`../page_wiring.html`, made by `../make_guide.py` from the real Kuwait LNOB 2026 and BTI 2026 workbooks. Published
as a new version of the private claude.ai artifact "Audit Page Data Wiring" (EWUuxgbyBbfjaL4Z73eg88).
- It has 14 sections in the order of the page plan, with 132 wires from workbook cells to page values.
- Each wire is copied, worked out, or looked up in the reference inputs. Each page text carries its code.
- Every text and table row it fills from the workbook was compared with the plan page: 59 of 59 equal.
- The old `page_map.md` is marked as superseded.

Reviewed for clarity on 13 Dec:
- A "Start here" card at the top: one workbook per edition and its key, the page kind, the rows of the country,
  texts by code, names by key, columns by header name and the joins, read cells as text, the checklist.
- "Rules for every number": words or figures, rounding, decimals, years, the dash, when a section shows, order.
- "Open points (waiting on the DQP)": the seven points, each with what to do meanwhile. The sections refer to them
  by number instead of carrying notes to the DQP.
- Section 15 "Every text and when it is shown": all 123 codes of the texts file, each with its condition and what
  fills its placeholders, in workbook columns (`../text_rules.py`). 54 codes are not on the Kuwait page (ST, RM, SO1,
  X6, C2-C4, C10, C10b, N1-N3, Y3 ...); their rules are there too.
- Wiring lists give `Sheet.column` first and the example cell after it, since the rows differ by country.
- Code tags for the table headers (T2-T8); checks section renamed "How this guide was checked" (not needed to build).
- `../page_wiring.xlsx`: the same as a checklist (sheets Texts, Values, Number rules, Open points, with a column Done).
- Rebuilt from the real workbooks of 13 Dec (59 of 59 equal) and republished to the artifact (version 1797144383-dfcf).

Found while building it, for the DQP:
- The texts file gives the C8 singular only as edits with ellipses, not as a full sentence.
- The notice writes the score scale as "from 1 to 10", without the bracket of the Edition cell and the
  reference inputs.
- Data-map rule D13 says N2 when the source has fewer decimals, but the plan page shows N4 for 27 against 48.96.
  We read N2 as "fewer decimals and equal once rounded".
- In S1b the plan pages write the counts in figures. The data map says words.

## Clarifications

**Source organisations.** The spec gives each indicator's organisation from the UCE source metadata. The display
names and their Arabic go in the reference inputs, sheet `Source organisations`. That sheet says: "The list comes
from the source metadata (UCE)… When the UCE issues the list, add it here and to the next file for CSS". So the UCE
issues the list, and the DQP adds it with its Arabic. We supply the organisation per indicator, as written in the
file (`international_source`). GII 2026 and FII 2025 have no source metadata row in the manifest. Their organisation
and source type stay empty until the UCE files them.

**WPS 2025, KPI 1118 (parliamentary representation).**
- The source series counts the lower or single chamber; the index uses both chambers.
- The DQP lists it as not reconciled, so it is not compared. All 181 countries are in box C, with note X6c, and no
  reference years.
- Our workbook follows the release, so the box counts equal the test cases (Jordan passes).
- The reference pages instead read 1118 from an interim profile (Nathalie's decision of 30 Nov). They show a
  year chart for it, no X6c note, and slightly different comparison shares.
- The Batch 9 cells file fills most_frequent_year 2024 and second_year 2023 for 1118, but its indicator file
  leaves them empty. Neither the release check nor the page reads those cell columns.
- The fix is the combined series, which the DQP has requested. When it is in the manifest, a rerun updates 1118.

**Y3.** "Same year as most countries (the index uses a {n}-year average that matches the international source)".
- It is for a box-1 indicator whose value is an average of several years of the source.
- It is one of the 26 codes on no plan page.
- No field marks averaging in Batch 8 or 9, and the matching rules do not test averages.
- Such a value would land in box C today. Y3 needs a DQP rule and a field, such as a match value "average" with
  the number of years, in a later batch.

## Still open

1. GII 2026 and FII 2025 source metadata (UCE): needed for `international_source` and `source_type`.
2. The display list of source organisations, with its Arabic (UCE, then DQP).
3. KPI 1118: the combined series (DQP).
4. Y3: whether the DQP will add a rule and a field.
5. The seven open points of the guide (its card "Open points"; four of them are listed above).
6. The DQP to confirm the 11 rows of `indices_draft.xlsx` and give their Arabic.
7. Notice workbooks have no country list: which countries list a score-only index in the selector (guide, open
   point 6; meanwhile wherever ISPAR lists the index).
8. DARE 2020, EPART 2024, WBL2 2026, WJP 2025 and WPF 2026 are out of scope but not tagged score-only, so they get
   no workbook: greyed out, a notice, or left out of the selector?
9. `international_source` is written as the UCE files write it, so one organisation can appear in several ways
   ("UN-DESA" and "UNDESA", "UN Habitat" and "UN-Habitat"). The UCE's display names will settle the list of F6.
