# Batch 3 release note — v1.5 (16 November 2026)

v1.5 replaces v1.4. The integration point is unchanged.

v1.5
- Files checked with open questions (`CHECKED_WITH_OPEN_QUESTIONS`) run; the open questions are returned with the run.
- The reader skips the identifier column `ISO_num` of the Clean raw files.
- `GTMI_I_31_3` and `BTI_Q13F` have valid provisional identifiers and are kept in every comparison. An indicator of the simulator with no historical series is reported for that indicator only (`KPI_IN_SIMULATOR_NOT_IN_HISTORICAL_FILE`, REVIEW, answer needed); the index-edition runs.
- WBL 2.0 2026 is compared through the file with the role `source_questions`; the loader returns it as `comparison_long`.
- An approved numeric shorthand stays in the comparison; a KeyID suffix written in the file is never rewritten.
- The manifest names the files in force on 16 November 2026 (70 rows).
- Gate evidence: 18 run, 4 under review (WPS 2025, GTMI 2022, IIAG 2024, GII 2026), 1 on hold (LNOB 2026); no blocked countries.

v1.4
- The manifest names Clean-folder files for the 14 products already frozen there; remaining products use the governed manifest-selected files until frozen.
- Closed-rule propagation repaired: WPF 2026 consumes the approved LIE/CYP/XNC identities; IDI 2024 consumes the approved `n.a.` missing-token rule and historical `ANT` decision.
- Targeted real-file reruns: WPF 2026 PASS; IDI 2024 PASS_APPROVED_RULE.
- Current gate evidence: 18 run, 2 under review (WPS 2025, GTMI 2022), 3 on hold (LNOB 2026, GII 2026, IIAG 2024); no blocked countries.
- GCI 2024 LAO remains a non-blocking collision diagnostic, not an active defect.

v1.3

- Isolated cross-country numerical equalities are INFO-only collision diagnostics and do not block countries. The existing systematic `rows shifted` check remains REVIEW.
- Provenance labels for retained PHDI/WPF/IIAG exception copies are tightened.
- `dqp_precheck/routing.py` is explicitly outside the Batch-3 implementation request; downstream Batch 4/5 remain separate.
- The real-file numerical results from v1.2 are unchanged except that WPS BHR/NAM, GCI LAO, and EGDI BLR/GRD/THA/TON are no longer blocked solely because of cross-country equality.


v1.2
- Manifest audited against the historical files kept by Maria and Jeanette; 14 index-editions now point to the M&J file instead of the September copy in the DQP folder.
- A finding on one country blocks that country only (`bundle.blocked_countries`).
- Global layout rule added (ISO codes in row 2); the WPS 2025 KPI 1120 scale rule is retired.
- Result on the 23 index-editions: 17 run, 3 under review, 3 on hold.

v1.1
- The gate runs the pre-check on the manifest-selected files (`prepare_checked`); in v1.0 the caller had to supply the findings and 22 of 23 index-editions passed on the manifest alone.
- Approved scale rules carry their factor; the bundle returns `comparison_factors`. A rule is applied only when the data confirm it.
- The pre-check package (`dqp_precheck`, with the country reference files) is included.

Not in Batch 3
- Batch 4 (rule for matches at earlier years and matches by chance) and Batch 5 (Bucket D, imputed values) follow separately.