# Batch 3 acceptance checklist for Alfonso (v1.4)

- [ ] The five test scripts in `tests/` print PASS on your machine.
- [ ] `data_files_dict` and the current production file discovery are bypassed.
- [ ] The DQP runner receives its inputs from `prepare_checked`.
- [ ] The gate status of the 23 index-editions equals `current23_gate_status_v1.4.csv`.
- [ ] A PASS index-edition runs through the existing DQP logic.
- [ ] A REVIEW index-edition is blocked before profile writing.
- [ ] A HOLD index-edition is blocked before profile writing.
- [ ] A blocked index-edition does not stop the others.
- [ ] `bundle.comparison_factors` is applied in the comparison only; source values are unchanged.
- [ ] FII 2025 KPI 1332: buckets equal the test workbook.
- [ ] No profile for a country in `bundle.blocked_countries`; it is reported as BLOCKED_BY_GATE in the coverage table. In the current 23, the approved WPF/IDI controls leave `blocked_countries` empty. Isolated `VALUE_MATCHES_ANOTHER_COUNTRY` diagnostics must not enter `blocked_countries`.
- [ ] The `index_<id>.xlsx` copies in the DQP folder are not read in production.
- [ ] Previous vintages do not require the ISPAR DB; the latest-vintage DB comparison is diagnostic only.
- [ ] Input file IDs and applied rules are saved with each run.
- [ ] Batch 1 and Batch 2 regression tests remain green.

- [ ] WPF 2026 resolves Liechtenstein=LIE, Cyprus=CYP and Northern Cyprus=XNC at ingestion; these do not reappear as REVIEW.
- [ ] IDI 2024 treats raw `n.a.` as missing and historical `ANT` as a valid predecessor code; neither blocks the run.
