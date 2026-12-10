"""Builds the expected tables of Batch 9 from the outputs of DQP reference code 1.6.4 (release 1.1; release 1.0 used 1.6.2) (profile_indicators_<edition>.csv).
Usage: python3 -I build_batch9_release1.1.py <folder of 1.6.4 outputs> <acceptance folder>
The columns of Batch 8 are derived as in Batch 8 (note_ids from the rules of Batch 8, section 7); the columns added by Batch 9 follow."""
import sys, os
import pandas as pd
OUT, A = sys.argv[1:3]; os.makedirs(A, exist_ok=True)
B8 = ['index_id', 'edition', 'ISO', 'KPI', 'index_value', 'published_value', 'declared', 'match', 'year_used', 'year_ref', 'a1_cap_adjusted', 'most_frequent_year',
      'second_year', 'a_years_from', 'floor_year', 'recent_from', 'latest_year_at_source', 'years_at_source', 'short_series', 'bucket_batch4', 'page_category',
      'b_reason', 'kpi_no_series', 'kpi_not_reconciled', 'source_type', 'score_only_note', 'note_ids']
NEW = ['carried_forward', 'carried_since', 'first_year_at_source', 'latest_value_at_source', 'closest_value_at_source', 'closest_year_at_source', 'later_at_source']
EDITIONS = ['HDI_2025', 'GHI_2025', 'SDI_2026', 'EGDI_2024', 'WPS_2025', 'GII_2026', 'HDI_2024', 'PHDI_2024', 'SDI_2023', 'SDI_2024', 'SDI_2025', 'EPI_2026']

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
              'years_at_source', 'carried_since', 'first_year_at_source', 'closest_year_at_source'):
        r[c] = pd.to_numeric(r[c], errors='coerce').round().astype('Int64')
    r['later_at_source'] = r.later_at_source.astype(str).map({'True': 'yes'}).fillna('')
    r = r[B8 + NEW]; r.to_csv(os.path.join(A, f'expected_{e}.csv'), index=False)
    c = r.page_category.value_counts()
    counts.append({'index_edition': e, 'records': len(r), 'countries': r.ISO.nunique(), **{x: int(c.get(x, 0)) for x in ['A', 'B', 'C', 'F', 'D', 'G', 'NA']},
                   'carried_forward': int((r.carried_forward == 'yes').sum()), 'later_at_source': int((r.later_at_source == 'yes').sum())})
pd.DataFrame(counts).to_csv(os.path.join(A, 'expected_counts.csv'), index=False)
print(pd.DataFrame(counts).to_string(index=False))
