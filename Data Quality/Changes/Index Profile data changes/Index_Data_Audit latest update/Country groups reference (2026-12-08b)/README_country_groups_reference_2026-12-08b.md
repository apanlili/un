# Country groups: maintained reference, version 2026-12-08b

## What this is
One file that says which countries belong to each group used by the ISPAR platform and by our tools, with the source of each group, so that every tool and the platform read the same groups. The six groups approved on 30 November 2026 are carried over with the same members; the other groups were approved on 8 December 2026 (decision of Nathalie Grand), with three choices: the economies in transition are shown with the developing economies; the fuel exporters of the World Economic Situation and Prospects are the oil-exporting group, in place of the list the platform uses; the Arab LDC group keeps its six countries. Whether the platform's oil-importing list is dropped is still to confirm.

## What the file holds
`country_groups_2026-12-08b.csv`: 566 rows, 15 groups, 218 countries and economies. 15 groups (566 rows) are approved; 0 are proposed.

| Group | Countries in force | How it is updated | Status |
|---|---|---|---|
| ESCWA member States (`ESCWA`) | 21 | taken from a source | approved 2026-11-30 |
| Gulf Cooperation Council countries (`GCC`) | 6 | taken from a source | approved 2026-11-30 |
| Mashreq (`MASHREQ`) | 6 | set by decision | approved 2026-11-30 |
| Maghreb (`MAGHREB`) | 4 | set by decision | approved 2026-11-30 |
| Arab least developed countries (`ARAB_LDC`) | 6 | derived from other groups | approved 2026-11-30 |
| Intergovernmental Authority on Development (IGAD) member States (`IGAD`) | 7 | taken from a source | approved 2026-11-30 |
| High income (World Bank) (`WB_HIGH_INCOME`) | 87 | taken from a source file | approved 2026-12-08 |
| Upper middle income (World Bank) (`WB_UPPER_MIDDLE_INCOME`) | 59 | taken from a source file | approved 2026-12-08 |
| Lower middle income (World Bank) (`WB_LOWER_MIDDLE_INCOME`) | 47 | taken from a source file | approved 2026-12-08 |
| Low income (World Bank) (`WB_LOW_INCOME`) | 25 | taken from a source file | approved 2026-12-08 |
| Least developed countries (United Nations) (`UN_LDC`) | 43 | taken from a source, with General Assembly decisions | approved 2026-12-08 |
| OECD members (`OECD`) | 38 | taken from a source | approved 2026-12-08 |
| Developed economies (WESP) (`WESP_DEVELOPED`) | 37 | taken from a source | approved 2026-12-08 |
| Developing economies (WESP developing economies and economies in transition) (`DEVELOPING`) | 142 | taken from a source, two tables merged by decision | approved 2026-12-08 |
| Fuel-exporting countries (WESP) (`WESP_FUEL_EXPORTER`) | 37 | taken from a source | approved 2026-12-08 |

Columns: `group_id`, `group_name`, `iso3` (canonical code of the ISPAR geographic reference), `country` (canonical name), `valid_from`, `valid_to` (empty while the country is in the group), `source`, `source_version`, `source_file`, `approval_status`, `used_for`, `used_for_source` (where the platform or a decision names the group; filled for the six groups approved on 30 November 2026), `checked_on`, `note`.
The other files: the table of group definitions; the change log; three tables comparing the list the platform uses (received on 4 December 2026) with this reference.

## What the comparison with the platform shows
| Platform group | Reference | On the platform | In the reference | In both | Platform only | Reference only |
|---|---|---|---|---|---|---|
| ESCWA Member States | ESCWA | 21 | 21 | 21 | 0 | 0 |
| GCC | GCC | 6 | 6 | 6 | 0 | 0 |
| Mashreq | MASHREQ | 5 | 6 | 5 | 0 | 1 |
| Arab LDC | ARAB_LDC | 7 | 6 | 6 | 1 | 0 |
| High-income | WB_HIGH_INCOME | 63 | 87 | 62 | 1 | 25 |
| Upper-middle income | WB_UPPER_MIDDLE_INCOME | 53 | 59 | 47 | 6 | 12 |
| Lower-middle income | WB_LOWER_MIDDLE_INCOME | 52 | 47 | 41 | 11 | 6 |
| Low-income | WB_LOW_INCOME | 29 | 25 | 25 | 4 | 0 |
| Developed Countries | WESP_DEVELOPED | 37 | 37 | 37 | 0 | 0 |
| Developing Countries | DEVELOPING | 165 | 142 | 142 | 23 | 0 |
| Oil Exporting | WESP_FUEL_EXPORTER | 68 | 37 | 33 | 35 | 4 |
| OECD Developed + OECD Developing | OECD | 37 | 38 | 37 | 0 | 1 |

- **Developed countries:** the 37 countries of the platform are exactly the developed economies of the World Economic Situation and Prospects 2026.
- **Developing countries:** the platform list holds the 142 developing economies and economies in transition of the report, and 23 States and territories that the report does not monitor and that are therefore in no development group of the reference.
- **Oil exporting:** the platform has 68 countries, the report 37 fuel exporters; 33 are in both. 35 countries of the platform are not fuel exporters for the report, and 4 fuel exporters of the report are not on the platform list (Ghana, Guyana, Mozambique, Turkmenistan). The platform list (which includes the United States, Germany, the United Kingdom and China) follows another definition, whose source is not known: the two lists are not like for like.
- **Income groups:** in the table above, "reference only" also counts economies classified by the World Bank that are not on the platform at all (most of the high-income line). Country by country, 22 countries of the platform are in a different World Bank group for fiscal year 2027 than on the platform; 2 classified by the World Bank have no income group on the platform (Cuba, Macao).
- **Syria:** on the platform it is in the Arab LDC group and absent from the Mashreq; it is not on the United Nations list of least developed countries.
- **Oddities of the platform list:** North Macedonia is twice in its developing countries (codes MK and MKD: 166 rows, 165 codes); Mexico is in both OECD groups; "Oil Importing" (129 codes) has no source and is compared with nothing.
- **OECD:** Costa Rica is an OECD member and is in neither OECD group of the platform.

## To redo everything
    python3 code/update_country_groups.py in out_new 2026-12-08b
    python3 code/check_country_groups.py in out_new 2026-12-08b
    python3 code/write_readme.py in out_new 2026-12-08b README_new.md
Python 3 with pandas and openpyxl. The check must end with `FAILURES: 0`. The builder refuses to overwrite an existing version, and stops on any name or code that is not in the geographic reference.

## How a new version is made
1. The source files of a release are placed in the Units folder on Drive. 2. The builder is run with a new version label; it writes a new dated file and the change log against the version in force. 3. The tools that use a group rerun before and after and report what moves. 4. Nathalie approves; `approval_status` of the rows becomes "approved" with the date. 5. The platform team imports the approved file only. The six-monthly check of 15 January and 15 July reads the newest file whose name starts with `country_groups`.

## Limits
- The four tables of the World Economic Situation and Prospects 2026 were transcribed by hand from pages 148 to 150 (file `in/WESP_2026_tables_A_to_D_transcribed.csv`; the text of the pages is in `in/`, the report itself is in the Units folder on Drive, SHA-256 64020fc687899e1b43ff8e35c99fdf124a86248fbed2894aa546835bfa99d5c3); the check verifies that every name is printed in its table and that the counts hold, and an independent reader transcribed the tables again.
- The report monitors 179 economies; a country outside them is in none of its three development groups.
- Arab LDC: the six countries were confirmed on 8 December 2026. The rule that gives them is the members of the League of Arab States on the United Nations list (Comoros included); the membership list of the League is not yet filed as a source, so the rule cannot be recomputed from the package.
- `DEVELOPING` covers only the economies the report monitors (its developing economies and economies in transition); which of the two a row comes from is in the `note` column.
- Oil importing: the platform's list has no source; this reference holds no such group (reading of the decision of 8 December 2026, to confirm).
- GCC, Mashreq and Maghreb are still sourced to a third-party summary; their defining sources are to be filed.
- The graduation of the Lao People's Democratic Republic (24 November 2026) and the deferral for Bangladesh and Nepal rest on the list file prepared on 5 December 2026; Table F of the report (44 least developed countries as at December 2025) agrees with the 44 codes but cannot confirm later decisions.
- GCC, Mashreq, Maghreb and Arab LDC are approved although a defining source is still to file for each (see the definitions table).
- Dates: `valid_from` is a year, a month or a day, as the source gives it; a country is in force when `valid_to` is empty or later than the date of the version. World Bank rows end on 30 June 2027; the rows of the report carry no end date.
- No Arabic names of the groups are in the file; they are to come from the translation service.

---

*Version of 8 December 2026.* *This document describes the work as it stands on that date. Its figures are examples, drawn from the index editions and the data held on that date. The work will continue to be refined, in particular in light of the comments of member States and of the participants in ESCWA training courses, national and regional workshops and other consultations. The results of each index will also change as publishers revise their analytical frameworks and the structure of their indices, and as international sources revise, update or extend their series. The groups that apply are those of the country groups file in force, on the date that file shows.*
