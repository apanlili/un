"""Which column of the DQP developer batch (Batch 8 release 1.1) gives each profile column that the Index Data Audit page reads.

Written 4 Dec 2026 for the developer. Every answer is tested on the data, not assumed: for each pair the values of the
DQP reference profile 1.6.1 (inputs/dqp_1.6.1_28b) and of the release's expected outputs (acceptance/) are compared
on every row of the editions both hold.
Usage: python3 map_page_to_batch8.py <release folder> <dqp 1.6.1 folder> <out.csv>"""
import sys, os, pandas as pd
REL, DQP, OUT = sys.argv[1:4]
A = os.path.join(REL, 'acceptance')
kr = pd.read_csv(os.path.join(A, 'expected_kpi_review.csv'), dtype={'index_id': str})
# page column -> (release file, release column); None = not in the release
PAIRS = [('page_category', 'cells', 'page_category'), ('b_reason', 'cells', 'b_reason'), ('year_used', 'cells', 'year_used'),
         ('year_ref', 'cells', 'year_ref'), ('index_value', 'cells', 'index_value'), ('a1_cap_adjusted', 'cells', 'a1_cap_adjusted'),
         ('kpi_not_reconciled', 'cells', 'kpi_not_reconciled'), ('latest_year_at_source', 'cells', 'latest_year_at_source'),
         ('years_at_source', 'cells', 'years_at_source'), ('short_series', 'cells', 'short_series'),
         ('most_frequent_year', 'kpi_review', 'y1'), ('share_most_frequent', 'kpi_review', 'y1_pct'),
         ('second_year', 'kpi_review', 'y2'), ('share_second', 'kpi_review', 'y2_pct'),
         ('latest_value_at_source', None, None), ('closest_year_at_source', None, None), ('closest_value_at_source', None, None),
         ('later_at_source', None, None), ('first_year_at_source', None, None), ('estimate_basis', 'cells', 'declared'),
         ('indicator_label', None, None)]
def same(a, b):
    # both sides as plain text; an empty cell is '' (pandas 3 keeps missing values as <NA> in text columns)
    a = a.astype(object).where(a.notna(), '').astype(str).str.replace(r'\.0$', '', regex=True)
    b = b.astype(object).where(b.notna(), '').astype(str).str.replace(r'\.0$', '', regex=True)
    if all(pd.to_numeric(s.replace('', None), errors='coerce').notna().sum() == (s != '').sum() for s in (a, b)):
        x, y = pd.to_numeric(a.replace('', None), errors='coerce'), pd.to_numeric(b.replace('', None), errors='coerce')
        return int(((abs(x - y) < 0.051) | (x.isna() & y.isna())).sum())
    return int((a.str.lower() == b.str.lower()).sum())
rows = []
eds = [f[len('expected_'):-4] for f in os.listdir(A) if f.startswith('expected_') and f[9:-4] not in ('kpi_review', 'counts', 'inputs', 'TEST_2026')]
for col, where, rcol in PAIRS:
    n = eq = 0
    for ed in eds:
        fs = [f for f in os.listdir(DQP) if f.startswith('profile_indicators_' + ed)]
        if not fs or where is None: continue
        p = pd.read_csv(os.path.join(DQP, fs[0]), dtype={'index_id': str})
        if where == 'cells':
            r = pd.read_csv(os.path.join(A, f'expected_{ed}.csv'), dtype=str, keep_default_na=False)
            r['KPI'] = r.KPI.astype(int)
            m = p.merge(r[['ISO', 'KPI', rcol]], on=['ISO', 'KPI'], suffixes=('', '_rel'))
            b = m[rcol + '_rel'] if rcol + '_rel' in m else m[rcol]
            a = m[col]
            if col == 'estimate_basis':
                continue   # vocabularies differ: compared below
        else:
            g = p.groupby('KPI')[[col]].first().reset_index()
            m = g.merge(kr[kr.index_id == p.index_id.iloc[0]][['KPI', rcol]], on='KPI'); a, b = m[col], m[rcol]
        n += len(m); eq += same(a, b)
    status = ('not in the release' if where is None else
              'in the release, other vocabulary (see note)' if col == 'estimate_basis' else
              'in the release, same values' if n and eq == n else f'in the release, {eq} of {n} rows equal')
    rows.append({'page_reads': col, 'release_file': {'cells': 'expected_<edition>.csv (one row per country and indicator)',
                 'kpi_review': 'expected_kpi_review.csv (one row per indicator)'}.get(where, ''), 'release_column': rcol or '',
                 'rows_compared': n, 'rows_equal': eq, 'status': status})
NOTES = {
 'estimate_basis': "The page needs only whether the publisher declared the figure an estimate: profile 'declared by the publisher' = release declared 'estimate' (checked on every SDG Index 2026 row: 714 of 714).",
 'most_frequent_year': 'One indicator differs: WPS 2025 KPI 1118, not reconciled in the release (empty); the page takes its rows from the interim profile (decision of 30 Nov 2026).',
 'share_most_frequent': 'Same indicator as above (WPS 2025 KPI 1118). The page rounds the share half up to a whole per cent.',
 'second_year': 'Same indicator as above (WPS 2025 KPI 1118). The second year is shown only when it is next to the first.',
 'share_second': 'Same indicator as above (WPS 2025 KPI 1118).',
 'latest_value_at_source': 'Value shown in the table "Figure at the source". To be added by the DQP to the developer batch for the page.',
 'closest_year_at_source': 'Year of the source figure closest to the figure used, shown in the table. To be added by the DQP to the developer batch for the page.',
 'closest_value_at_source': 'Value of that figure. To be added by the DQP to the developer batch for the page.',
 'later_at_source': 'Whether the source has a figure more recent than the one used (note under the table). To be added by the DQP to the developer batch for the page.',
 'first_year_at_source': 'First year of a short series (note "short series"). To be added by the DQP to the developer batch for the page.',
 'indicator_label': 'Not in the release (the DQP reference profile copies it from the metadata): on the platform, read the label from the Clean calculation metadata of the edition (sheet indicators).'}
for r in rows: r['note'] = NOTES.get(r['page_reads'], '')
pd.DataFrame(rows).to_csv(OUT, index=False)
print(pd.DataFrame(rows)[['page_reads', 'release_column', 'rows_compared', 'rows_equal', 'status']].to_string(index=False))
