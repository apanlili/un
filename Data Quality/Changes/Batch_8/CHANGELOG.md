# Change log

## Release 1.1 — 30 Nov 2026

- `check_outputs.py` reads both files with `keep_default_na=False`: the category NA (TEST 2026, Afghanistan 9001) is compared as text; with the pandas defaults it was read as missing on both sides, so an empty category where NA is expected was not reported. An empty cell must be left empty (not "nan" or "None").
- `test_check_outputs_NA.py` added: a workbook from `expected_TEST_2026.csv` must pass, and the same with that category left empty must give DIFFERENCES.
- Nothing else changes: specification rules, expected tables, edge cases, review report and configuration are those of release 1.0.

## Release 1.0 — 30 Nov 2026

- **Manifest 28b** (section 2). EGDI 2024: raw and provenance files of UCE package v45a; the cap cells of 271 and 274 hold the source value (EGDI-CAP-SOURCE-VALUE-2026-11-24): A1 records 109 → 8, A 2,011 → 2,012, C 303 → 302 (Philippines 271). SDG Index 2026: raw and provenance files of v45a; no expected value changes. HDI 2025, GHI 2025, WPS 2025: unchanged.
- **Factor of LNOB 2025 KPI 3286 withdrawn** (FIX-LNOB-2025-3286-SCALE-2026-11-23: the raw file of 28b is on the source scale).
- **Test 8: GII 2026** (BATCH8-UNEXERCISED-RULES-TESTED-2026-11-30): category F, the precision floor, negative values, two figures at the 6-decimal cap.
- **Test 9: TEST 2026, a constructed edition** (same rule): 27 constructed cells, one or more for each rule the real editions do not contain (section 10).
- Section 3b: two figures with the same number of decimals, including both at the 6-decimal cap, are not tested for truncation (CAP-NO-TRUNCATION-2026-11-29); 4 records of GII 2026 are `close`, not `truncated`.
- Section 3: the effect of `year_ref` on 28b (EGDI 2024 KPI 274: `a_years_from` 2021, 19 records A).
- Section 6: the result for a cell that is both not applicable and a calculation value with a published value.
- Section 10: tests 8 and 9 required; the rules they cover; what is still not covered.
- Edge cases 92 (the 51 of before, refreshed on 28b, with the two `a1` cases replaced by three real A1 records, since the two cells of before now hold the source value; 13 of GII 2026; 27 of TEST 2026). Review report 220 rows.
- Section 6: the calculation value is `effective_value`; order of the declarations with section 5 and A1.

## Draft 5 — 29 Nov 2026

Reference years of an indicator counted on the new column `year_ref` (REFERENCE-YEAR-LADDER-2026-11-29, section 3); review report counted on `year_ref`. Floating point computed on `Decimal(repr(round(float(x), 8)))` (Lebanon EGDI 272 example); Batch 4 rules written out (A1, ties of y1 and y2, C/D/E of `bucket_batch4`, not tested); short series needs at least one year; columns not tested for the KPIs of section 5; countries counted in the `recent_from` fallback; decimals of the published value; manifest rows, texts file and source types added in `inputs/`; `check_outputs.py` also tests `declared`, `floor_year`, `recent_from`, `published_value` and `year_ref`. Section 6 states the four values of `declared`; trailing zeros not counted as decimals; exact floor(log10); tolerance of the close test; y2 when two years tie or only one year; rounding of the review shares; years written as integers in `edge_cases.csv`.

## Draft 4 — 29 Nov 2026

Rules of 28 Nov with their ids (section 3b): YEAR-USED-MOST-RECENT-FOUND-2026-11-28, PRECISION-FLOOR-2SIG-2026-11-28, WHOLE-NUMBERS-NO-TRUNCATION-2026-11-28, DECIMALS-PER-PAIR-CONFIRMED-2026-11-28. Expected tables recomputed: EGDI 2024 A 2,011, B 365; WPS 2025 A 1,658, B 142. Edge cases 49. requirements.txt pinned. Decimals rounded to 8 places as the number is stored; whole-number equality on values rounded to 8 places.

## Draft 3 — 28 Nov 2026

MATCH-LADDER-2026-11-28 (section 3b, column `match`, truncation, decimals in positional notation); KPI-COHERENCE-CHECK-2026-11-28 in the review report (F4, situation); texts file 28b; truncation tested only when the decimals differ; review report row set and coherence columns defined; F1-F3 empty without matched countries.

## Draft 2 — 28 Nov 2026

A1 of EGDI 280 stated; short series, calculation value, `a_years_from` and `recent_from` worded exactly; D before F for declared estimates; check script checks the year on every cell and duplicates; NA column; cases not covered listed.

## Draft 1 — 28 Nov 2026

First issue. AB-RECENT-FLOOR-2026-11-26; six page categories; indicators without usable series; publisher's declarations; note IDs from texts file 27b; review report per KPI; manifest 28a.
