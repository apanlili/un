"""Independent check of the expected tables of Batch 10 (written apart from the builder; it reads only CSV files).
1. On the 12 editions of Batch 9, every Batch 10 table equals the Batch 9 table on every Batch 9 column, except on rows explained by
   a rule of Batch 10: ROUNDED-AS-PUBLISHED (the Batch 10 match is 'identical', the Batch 9 match was not or the year differs) and
   floors and caps read from the metadata (match 'cap' in Batch 10 and not in Batch 9). Columns that follow from the match on the
   same row (year, category, notes, carried and series columns) may change on these rows only. On the other rows of the same
   indicator, only the indicator-level reference years may change (most_frequent_year, second_year, a_years_from, floor_year,
   recent_from, year_ref), because they are computed from the years used by all countries.
2. source_carried_since is filled only on rows of page category C with kpi_not_reconciled and kpi_no_series empty.
3. The counts file equals the counts recomputed from the tables.
Usage: python3 -I check_batch10_vs_batch9.py <Batch 9 acceptance folder> <Batch 10 acceptance folder>"""
import sys, os, glob
import pandas as pd
b9, b10 = sys.argv[1:3]; res = []
rd = lambda p: pd.read_csv(p, dtype=str, keep_default_na=False)
for f in sorted(glob.glob(os.path.join(b10, 'expected_*_*.csv'))):
    ed = os.path.basename(f)[9:-4]
    if ed in ('scope_and_coverage',): continue
    t = rd(f)
    bad = t[(t.source_carried_since != '') & ~((t.page_category == 'C') & (t.kpi_not_reconciled == '') & (t.kpi_no_series == ''))]
    res.append((f'{ed}: source_carried_since only on compared C rows', len(bad) == 0, f'{len(bad)} rows outside'))
    p9 = os.path.join(b9, os.path.basename(f))
    if not os.path.exists(p9): continue
    o = rd(p9); cols = [c for c in o.columns if c not in ('ISO', 'KPI')]
    m = o.merge(t, on=['ISO', 'KPI'], suffixes=('_9', '_10'), how='outer', indicator=True)
    same_rows = (m._merge == 'both').all()
    diff = pd.Series(False, index=m.index)
    for c in cols: diff |= m[c + '_9'] != m[c + '_10']
    expl = ((m.match_10 == 'identical') & ((m.match_9 != 'identical') | (m.year_used_9 != m.year_used_10))) | ((m.match_10 == 'cap') & (m.match_9 != 'cap'))
    KL = ['most_frequent_year', 'second_year', 'a_years_from', 'floor_year', 'recent_from', 'year_ref']
    diff_other = pd.Series(False, index=m.index)
    for c in cols:
        if c not in KL: diff_other |= m[c + '_9'] != m[c + '_10']
    kpi_expl = m.KPI.isin(set(m[expl & diff].KPI))
    un = m[diff & ~expl & ~(kpi_expl & ~diff_other)]
    res.append((f'{ed}: same rows as Batch 9, differences only on explained rows', same_rows and len(un) == 0, f'{int(diff.sum())} rows differ, {len(un)} unexplained'))
c = rd(os.path.join(b10, 'expected_counts.csv'))
ok = True
for r in c.itertuples():
    t = rd(os.path.join(b10, f'expected_{r.index_edition}.csv'))
    ok &= int(r.records) == len(t) and all(int(getattr(r, k)) == int((t.page_category == k).sum()) for k in 'ABCFDG') and int(r.source_carried_since) == int((t.source_carried_since != '').sum())
res.append(('counts file equals the tables', ok, f'{len(c)} editions'))
for n, k, d in res: print('PASS' if k else 'FAIL', n, d)
print(f'{sum(k for _, k, _ in res)} of {len(res)} checks passed' + ('' if all(k for _, k, _ in res) else ' — FAILED'))
