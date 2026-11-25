# Change log — Data Quality Profile, Batch 4

The numbers below are the releases of this package, not versions of the code.

## 1.2 — 19 November 2026
Change of rule, section 3 of the specification. The number of decimals is now read number by number, on the index value and on the historical value compared with it. In 1.0 and 1.1 it was read on the whole KPI in the raw file and on the year row in the historical file (the whole KPI when the row had fewer than 10 values); that reading and its threshold are withdrawn. Added: when one of the two values is a whole number, zero included, there is no rounding and the two are identical only when equal. Stated: a difference of exactly half a unit is identical, a difference of exactly 1 % is close, and both tests use a relative tolerance of 1e-9 for floating point.

Expected tables. HDI 2025 and SDI 2026: no bucket, match or year changes. GHI 2025: A 381, B 35, C 34, D 29, E 13 (was A 386, B 32, C 32); 10 records change. EGDI 2024: A 2,461 (A1 106), B 137, C 211, D 32, E 54 (was A 2,459, B 133, C 217); 77 records change their match, bucket or year, most of them between identical and close inside the same bucket. In all four tables the column `decimals_historical_row` is renamed `decimals_historical`, and the two decimals columns now hold the decimals of the two numbers compared. In GHI 2025 and EGDI 2024 the year statistics and `later_value_in_source` follow the new matches (for example EGDI KeyID 1941: second year 2020 instead of 2023).

Edge cases: 44 rows (cases 18 to 21 added: whole numbers, exactly 1 %, two close values, two identical values; one row added to case 01, EGDI 274 Somalia). Three rows change with the rule: EGDI 1941 Benin moves from case 04 to case 01 and EGDI 1941 Fiji stays in case 07, both now identical; EGDI 1942 Lithuania moves from case 02 to case 18, its year used going from 2015 to 2010.

Specification, besides section 3: the percentages of the examples of section 4; the counts of section 5; the figures quoted in sections 3 and 5 (about 2,200 records; 2,419 of 2,895); the six KeyIDs of section 2 are named; the definitions of D, E and A1 used by the tables, the scope of `check_outputs.py` and the four commands are written out; the reservation on KeyIDs 280 to 282 says the row will be removed. `check_outputs.py` and `expected_inputs.csv` are unchanged.

## 1.1 — 18 November 2026
Correction. In 1.0 the expected table of EGDI 2024 did not apply A1, although the specification said A1 was unchanged and counted with A: 106 records (KeyIDs 271 and 274) were expected in A, B or C instead of A1. The table now applies A1 first, as v1.2 does; these records have no year used and are left out of the count of years per KPI. EGDI 2024 becomes A 2,459 (A1 106), B 133, C 217, D 32, E 54 (was A 2,362, B 167, C 280). The three other expected tables are unchanged apart from two new columns. Specification: section 4 states that A1 comes first. Edge cases: 37 (two A1 records added). `check_outputs.py` compares the year used only where one is expected.

## 1.0 — 18 November 2026
First issue. Input files from the manifest; identical after rounding; A or B by the years most countries are on; column `later_value_in_source`. Four acceptance tables, 35 edge cases, a comparison script.
