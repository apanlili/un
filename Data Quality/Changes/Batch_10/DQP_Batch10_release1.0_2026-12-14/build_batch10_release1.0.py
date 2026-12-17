"""Builds the expected tables of Batch 10 (release 1.0, 14 December 2026) from the outputs of DQP reference code 1.6.5
(profile_indicators_<edition>.csv, scope_and_coverage.csv, inputs_used.csv).
Usage: python3 -I build_batch10_release1.0.py <folder of 1.6.5 outputs> <acceptance folder>
The editions are those the reference code profiled (scope_and_coverage.csv, status 'profiled'); no edition is listed here.
The columns of Batches 8 and 9 are derived as in Batch 9; the column added by Batch 10 is source_carried_since."""
import sys, os
import pandas as pd
OUT, A = sys.argv[1:3]; os.makedirs(A, exist_ok=True)
B8 = ['index_id', 'edition', 'ISO', 'KPI', 'index_value', 'published_value', 'declared', 'match', 'year_used', 'year_ref', 'a1_cap_adjusted', 'most_frequent_year',
      'second_year', 'a_years_from', 'floor_year', 'recent_from', 'latest_year_at_source', 'years_at_source', 'short_series', 'bucket_batch4', 'page_category',
      'b_reason', 'kpi_no_series', 'kpi_not_reconciled', 'source_type', 'score_only_note', 'note_ids']
NEW = ['carried_forward', 'carried_since', 'first_year_at_source', 'latest_value_at_source', 'closest_value_at_source', 'closest_year_at_source', 'later_at_source']
NEW10 = ['source_carried_since']
SC = pd.read_csv(os.path.join(OUT, 'scope_and_coverage.csv'), dtype=str, keep_default_na=False)
EDITIONS = list(SC[SC.status == 'profiled'].edition)
SC[SC.status.isin(['profiled', 'out of scope'])].to_csv(os.path.join(A, 'expected_scope_and_coverage.csv'), index=False)
pd.read_csv(os.path.join(OUT, 'inputs_used.csv'), dtype=str).to_csv(os.path.join(A, 'expected_inputs.csv'), index=False)

def notes(r):
    n = []
    if r.b_reason == 'common_old': n.append('Y11')
    if r.kpi_no_series == 'yes': n.append('X6a' if pd.notna(r.index_value) else 'X6b')
    if r.kpi_not_reconciled == 'yes': n.append('X6c')
    if r.short_series and r.years_at_source == 1: n.append('X2')
    elif r.short_series: n.append('X1')
    if r.score_only_note == 'yes': n.append('SO1')
    return ';'.join(n)

counts = []
for e in EDITIONS:
    r = pd.read_csv(os.path.join(OUT, f'profile_indicators_{e}.csv'), dtype={'KPI': str, 'index_id': str, 'edition': str, 'kpi_no_series': str, 'kpi_not_reconciled': str,
                    'b_reason': str, 'score_only_note': str, 'carried_forward': str, 'declared': str, 'source_type': str}, keep_default_na=True, low_memory=False, float_precision='round_trip')
    for c in ('kpi_no_series', 'kpi_not_reconciled', 'b_reason', 'score_only_note', 'carried_forward', 'declared', 'source_type'): r[c] = r[c].fillna('')
    r['note_ids'] = [notes(x) for x in r.itertuples()]
    for c in ('year_used', 'year_ref', 'most_frequent_year', 'second_year', 'a_years_from', 'floor_year', 'recent_from',
              'years_at_source', 'carried_since', 'first_year_at_source', 'closest_year_at_source', 'source_carried_since'):
        r[c] = pd.to_numeric(r[c], errors='coerce').round().astype('Int64')
    r['later_at_source'] = r.later_at_source.astype(str).map({'True': 'yes'}).fillna('')
    r = r[B8 + NEW + NEW10]; r.to_csv(os.path.join(A, f'expected_{e}.csv'), index=False)
    c = r.page_category.value_counts()
    counts.append({'index_edition': e, 'records': len(r), 'countries': r.ISO.nunique(), **{x: int(c.get(x, 0)) for x in ['A', 'B', 'C', 'F', 'D', 'G', 'NA']},
                   'carried_forward': int((r.carried_forward == 'yes').sum()), 'later_at_source': int((r.later_at_source == 'yes').sum()), 'source_carried_since': int(r.source_carried_since.notna().sum())})
pd.DataFrame(counts).to_csv(os.path.join(A, 'expected_counts.csv'), index=False)
print(pd.DataFrame(counts).to_string(index=False))
