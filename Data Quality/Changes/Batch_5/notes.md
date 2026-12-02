# Batch 5 — notes (v1.5)

Release: `DQP_Batch5_release1.0_2026-11-24` (email from Nathalie in `email.txt`). Implemented 26 Nov 2026 on branch `batch-5` (from `batch-4`).

## What Batch 5 does

No Data Quality Profile for an index edition where ≥ 90 % of the indicators are scores taken as they are
(normalization `none`/empty and no goalposts, sheet `indicators` of its metadata file). New gate status `OUT_OF_SCOPE`.

| | Before (v1.4) | After (v1.5) |
|---|---|---|
| Index editions that run | 18 | 10 |
| Out of scope (no outputs) | — | 8: DARE_2020, WBL_2026, WBL2_2026, WPF_2026, WJP_2025, BTI_2026, EPART_2024, GCI_2024 |
| Not established (no metadata file) | — | IIAG_2024, IDI_2024 (gate unchanged) |
| Gate Summary | — | + `scope`, `scope_indicators`, `scope_without_normalization_and_goalposts` |
| Workbooks of the 10 that run | — | same as v1.4 except Run Info (metadata file + scope rows) |

## What was changed

Code (v1.4 and `batch3/4_functions.py` not touched):
- `utils/batch5_package/dqp_scope.py`: the package's function, copied unchanged (same SHA-256).
- `utils/batch5_functions.py`: metadata row lookup, locator incl. role `metadata`, `run_gate` with the scope test
  before `prepare_checked`, gate summary columns, reference check, Run Info rows, v1.5 batch loop.
- `metadata_v1.5.py`, `Metadata Automation v1.5.ipynb` (copies of v1.4, VERSION 1.5); README updated to v1.5.

Config in `C:/Users/alfon/Desktop/UN/Data/Reference Data/DQP Manifest` (approved 26 Nov):
- `current23_manifest.csv`: 21 `metadata` rows appended (70 → 91 rows). v1.3/v1.4 ignore them.
- Added `scope_parameters.csv` (min_share 0.90) and `current23_gate_status_batch5.csv` (v1.5 reference).
- `current23_gate_status_v1.5.csv` kept: v1.3/v1.4 need it at startup (`b3.CONFIG_FILES`) and for vintage codes.
- Not done: the shared copy `ISPAR Team Shared/Metadata Automation/Reference Data/DQP Manifest` (checked 1 Dec) is
  the pre-Batch 5 state: its `current23_manifest.csv` is identical to the local file before the 21 rows, and
  `scope_parameters.csv` / `current23_gate_status_batch5.csv` are missing. Note `use_gdrive` / `--gdrive` read
  `Metadata Automation/Data/Reference Data/DQP Manifest` (under `Data/`), which does not exist, so the shared
  copy is not where the code looks (applies to v1.3/v1.4 too).
- 1 Dec: access to the `20261112_Corrected` folder is gone (WBL2 raw file "not shared"); no effect on v1.5
  (WBL2_2026 is out of scope, its raw file isn't read), but v1.4 would fail on WBL2. `--list`: 65 of 67.

## Decisions

- **Point 4 (reference file):** keep the old one next to the new one; only v1.5 points at the new one. Spec says
  "in place of" for the check the code prints; it doesn't ask for the file to be removed.
- **Point 5 (old outputs of the 8):** left as they are for now. Old `Profile_Input_ISPAR_<index>.xlsx` of the
  8 out-of-scope editions are still in the output folders: anything downstream (Index Data Audit page) may still
  pick them up. Decide: archive, flag, or leave.
- **Legacy inputs (`--inputs legacy`):** no gate, so no scope test. Unchanged.
- **Run Info** of the 10 that run gets the metadata file (Drive ID, SHA-256) and the scope; other sheets unchanged.

## Acceptance (scratchpad runs, 26 Nov)

- Package tests: 11 constructed cases pass; all 21 real metadata files give the expected counts and scope, SHA-256 match.
- `metadata_v1.5.py --gate-only`, then `check_scope.py`: 22 of 23 the same. **The one difference is IIAG_2024:**
  `INPUT_NOT_FOUND`, expected `REVIEW`. Its historical file
  (`historical_data_index_1049_Ibrahim_Index_2024_corrected_2026-11-12.xlsx`, Drive ID `17fYyyMk2oosnWu3wUChQOZhVoZ_J7QjB`)
  is not shared with this Google account. v1.4 has the same failure, so this isn't caused by Batch 5. **Fix: request access, then rerun.**
- v1.5 vs v1.4 on the 10 runnable editions (`--all-outputs`): 30 workbooks each (metadata, ISPAR input,
  ESCWA profile), all 10 ok in both. Every sheet is identical apart from Run Info and Gate Provenance, which hold run
  details (run time and run ID; in v1.5 Run Info also adds the scope).
- Notebook Setup cell checked on BTI_2026 (stops OUT_OF_SCOPE), FII_2025 (IN_SCOPE, runs), IDI_2024 (NOT_ESTABLISHED, runs).
- Unreadable metadata file → `GATE_ERROR`, scope empty, reason in `note` (simulated).

## Nathalie's check (2 Dec 2026)

Her run (local copies of the same files, so IIAG readable): `check_scope.py` no difference, reference check 23 of 23.
Her check is in the DQP checks folder (`CHECK_Alfonso_Batch5_v1.5_2026-12-02.md` + zip).

To close Batch 5 she asked:
- a) `metadata_v1.5.py` on Drive (no `metadata_v1.x.py` was on Drive before).
- b) A `--gate-only` run: Gate_Summary + `check_scope.py` output on Drive → `delivery/`.
- c) Confirm the 10 running editions' workbooks are unchanged from v1.4 apart from Run Info → `delivery/outputs_v14_vs_v15.txt`
  (30 workbooks, every sheet except Run Info identical; Gate Provenance identical too).

Small points, fixed in `batch5_functions.gate_summary_row` (b3 unchanged):
- `comparison_through_source_questions` empty when the input files were not read (the 8 out of scope, and LNOB
  HOLD), True/False otherwise.
- `inputs_with_open_questions` from the manifest (roles CHECKED_WITH_OPEN_QUESTIONS), so the REVIEW editions get it
  too; empty when out of scope. The package only puts it in the provenance of editions that pass.
- `__pycache__` in `Code/utils/batch5_package` on Drive: delete it.

After the fix, every shared column matches `current23_gate_status_batch5.csv` except IIAG_2024 (gate, open_findings,
comparison_through_source_questions: file not shared with us) and GTMI_2022 `open_findings` (her reference cell is
cut at 300 characters; ours is the full text and starts with it).

## To send to Nathalie

1. Delivery date for Batch 5 code on Drive (she records it in the release folder README).
2. Spec §3.2 says `manifest.authoritative()` refuses `CHECKED_WITH_OPEN_QUESTIONS`; the package copy we run
   accepts it (`ispar_architecture/core.py` `authoritative`). No effect: we filter on `AUTHORITATIVE` as asked.
3. Spec §3.2 "more than one metadata row → GATE_ERROR for that index edition" can't happen per index: the package's
   `Manifest.validate()` refuses the whole manifest at load. None of the 23 is affected.
4. Kept `current23_gate_status_v1.5.csv` next to the new reference, because earlier code versions read it.
5. IIAG_2024 acceptance difference is the file-access issue above, not Batch 5.

## Still to do

- [ ] Request access to the IIAG historical file; rerun `--gate-only` + `check_scope.py` (expect "no difference").
- [ ] Decide on the old outputs of the 8 out-of-scope editions.
- [ ] If `--gdrive` is to be used with the manifest: create `Reference Data/DQP Manifest` there (whole folder).
- [ ] Real run of v1.5 (to the real output folders), when approved.
- [ ] Commit `batch-5`; reply to Nathalie with the date.
