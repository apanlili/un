# Index Data Audit page — reference for the developer (4 December 2026, b)

<!--DISCLAIMER-START-->
*Version of 4 December 2026.*

*This document describes the work as it stands on that date. Its figures are examples, drawn from the index editions and the data held on that date. The work will continue to be refined, in particular in light of the comments of member States and of the participants in ESCWA training courses, national and regional workshops and other consultations. The results of each index will also change as publishers revise their analytical frameworks and the structure of their indices, and as international sources revise, update or extend their series. The results that apply to a country are those shown on the Index Data Audit page of each index, available on the ISPAR platform, ispar.unescwa.org, on the date that page shows.*
<!--DISCLAIMER-END-->

## 1. Is this the final mock-up?

Yes, for the structure, the logic and the English texts. The reference pages are those of 30 November 2026 (Index Data Audit page tools, version 1.10.6):

| File | What it shows |
|---|---|
| `somalia-egdi.html`, `somalia-ghi.html`, `somalia-sdi.html`, `somalia-wps.html` | full audit pages (six categories, tables, small charts, comparison with groups) |
| `somalia-bti.html` | the notice page of an index that publishes only scores |
| `lebanon-gii.html` | a second country, with a different group (Mashreq) |
| `source-types.html` | the labels on the nature of the data |

Do not reproduce two items of these files:
- the banner "Mock-up for discussion …";
- the audit date written in the page. On the platform the date is the date of the data the page reads.

If your copy of a page is older than 30 November 2026, please replace it with these.

## 2. The data mapping

You map the data to the outputs of **DQP Batch 8 release 1.1**, as the DQP told you on 2 December. The pages and the technical note show where each of those columns appears on the page. The two fit together; the table below says exactly how.

- **`page_columns_in_Batch8_release1.1.csv`** gives, for each column the page reads, the file and column of release 1.1 where you find it. It was not written by hand: a script compared the values of the DQP reference profiles with the expected outputs of release 1.1, row by row (34,562 country-indicator rows; 216 indicators).
  - **14 columns are in the release with the same values.** Most are in `expected_<edition>.csv` (one row per country and indicator). The reference years and their shares are in `expected_kpi_review.csv` (one row per indicator): `y1`, `y1_pct`, `y2`, `y2_pct`. One indicator differs, WPS 2025 indicator 1118: the release leaves it empty because it is not yet reconciled, and the page takes its rows from a temporary profile (see section 3).
  - **The publisher's declared estimates** are in the column `declared` (value `estimate`), with other wording than in the reference profile.
  - **Five columns that the page shows are not yet in the release:** the latest figure at the source, the year and value of the source figure closest to the figure used, whether the source has a more recent figure, and the first year of a short series. The DQP adds them to the developer batch for the page; the request is filed today.
  - **The indicator label** is not in the release (the DQP reference profile copies it from the metadata): read it from the Clean calculation metadata of the edition.
- **`03_technical_note.html`** gives, in section 2, every input and the page element each column feeds; section 3 the logic (categories, box B reasons, groups, notes); section 4 the rendering (tables, small charts, colours, sizes); section 6 the checks to reproduce on the platform.
- **`07_data_dictionary.csv`** lists every column that the page reads or writes, with its type, unit, allowed values and meaning.
- **What the page computes, and what it does not.** The page recomputes none of the DQP results. It only counts, groups and displays.

## 3. What will still change, and what it means for your build

Three of the four points below change only the content of cells that the page reads. Build the page once; it will show the new content without any change of code or layout.

1. **Indicator labels.** The page reads the label from the Clean calculation metadata. Today the mock-up corrects four typos in the labels itself; the UCE corrects them in the metadata (version v45b). On your side: read the label column, add no correction of your own.
2. **Arabic texts.** The Arabic translation of the page texts came back on 4 December and is under review. It fills the Arabic column of the page texts file, under the same text IDs and with the same placeholders ({n}, {nfor} and the others) as the English. Reading it is the same mechanism as for the English. Right-to-left display follows the platform's general rule for Arabic pages.
3. **WPS 2025, parliamentary representation (indicator 1118).** These rows come from a temporary profile until the corrected series arrives. The platform reads them like any other row.
4. **The year shown for an edition** is the one point that may touch the layout. A decision is still open:
   - if the page shows the year in the edition's title, or the year its report was published, it is the content of one cell, the edition name;
   - if it shows both, the edition line has one more field: the publication date beside the edition name.
   Please build the edition line so that it can take that second field. The answer will come in a dated handoff before you build that line.

## 4. Country groups: please do not use the platform list as it is

The comparison rows of the page show, for each country, groups of countries:
- Somalia: Arab least developed countries, ESCWA region and World;
- Lebanon: Mashreq, ESCWA region and World.

The groups must be read from the shared list `country_groups.csv`. Its version of 30 November 2026 (`country_groups_2026-11-30a.csv`, Drive 1uJw9JEai24zNBedtv3P3AoRs6xdEdakp) gives a source for every group.

The platform list sent by Abdel (`ISPAR_country_groups.xlsx`) was compared with that list and with the World Bank income classification for fiscal year 2027 (`CLASS_2026_10_08.xlsx`). The comparison was checked independently. Files are in `country_groups_comparison_2026-12-04.zip`.

| Check | Result |
|---|---|
| ESCWA member States (21), GCC (6) | identical |
| Arab least developed countries | the platform list includes the Syrian Arab Republic, which is not a least developed country. With it, Somalia's comparison row would count 7 countries instead of 6. |
| Mashreq | the platform list lacks the Syrian Arab Republic (5 countries instead of 6) |
| Income groups | 23 countries differ from the World Bank classification for fiscal year 2027. For example, Jordan is upper middle income and Uruguay is high income. The platform list appears to come from an older classification. |
| Codes | "MK" (Macedonia, FYR) is not an ISO 3166 alpha-3 code; North Macedonia is MKD. Kosovo is "KSV" in the platform list and "XKX" at the World Bank. |
| Developed / developing, OECD developed / developing, oil exporting / importing | no source is given; they cannot be checked |

The income groups and the other platform groups will be added to the shared list with their sources. Until then, the audit page uses only the groups of the shared list.
