# Data Quality Profile — Batch 5, release 1.0 (24 November 2026)

For Metadata Automation version 1.3 (the code of 22 November 2026 with Batch 3). Batch 4 does not need to be finished first: this batch touches the gate, Batch 4 touches the matching.

## What is asked

One change. An index edition whose indicators are, for 90 % or more, scores that enter the index as they are gets no Data Quality Profile. These are the indices made of the publisher's own scores or assessments. The profile compares the figures the publisher used with the figures of the original source; for such an index there is no figure to compare, and a profile showing every indicator as "accurate and timely" would say nothing true.

The test is short and reads one sheet of the metadata file of the index edition. The function is ready in `code/dqp_scope.py`: please import it as it is. If you rewrite it, section 4 of the specification lists the cases a rewrite must reproduce, and `code/test_dqp_scope.py` tests them. What you add around it is described in section 3 of `SPECIFICATION.md`: where the metadata file comes from, the new gate status `OUT_OF_SCOPE`, three new columns in the gate summary.

## Effect on the 23 index editions of your manifest

| | Index editions |
|---|---|
| Out of scope: no profile any more | 8: DARE_2020, WBL_2026, WBL2_2026, WPF_2026, WJP_2025, BTI_2026, EPART_2024, GCI_2024 |
| In scope: nothing changes | 13 |
| Scope not established (no metadata row in the manifest, because the Clean layer has no metadata file for them yet): nothing changes | 2: IIAG_2024, IDI_2024 |

Today 18 of the 23 run; after this batch 10 run: 9 in scope and IDI_2024, whose scope is not established. The 8 that stop are all index editions that run today.

## How acceptance is decided

Run the gate on the 23 index editions and then:

```
python acceptance/check_scope.py Gate_Summary_<date>.xlsx
```

The batch is accepted when the script prints `23 index editions compared, 5 columns each: no difference`, and when, for the 10 index editions that still run, the profile workbooks are the same as before the batch. The five columns are `scope`, `scope_indicators`, `scope_without_normalization_and_goalposts`, `gate` and `dqp_runs`. The script says what it checks and what it does not.

## What does not change

The gate statuses of the 15 index editions that are not out of scope, the matching, the buckets, every output of the 10 index editions that still run. The table `acceptance/expected_scope.csv` shows it row by row (`gate_before` = `gate_expected`, `changed` = no).

## Questions

Questions and disagreements with the rule are welcome before coding: write to Nathalie. 
## Date of delivery

Please answer with the date at which your code with this batch will be on Drive. The date is asked for every batch and recorded in the README of the release folder.
