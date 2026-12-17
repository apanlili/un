"""Writes the acceptance table of SPECIFICATION.md (section 9) from acceptance/expected_counts.csv, so that no figure is typed by hand.
Usage: python3 -I write_acceptance_table.py <acceptance folder> <output .md>"""
import sys, os
import pandas as pd
A, out = sys.argv[1:3]
c = pd.read_csv(os.path.join(A, 'expected_counts.csv'))
f = lambda n: f'{int(n):,}'
L = ['| Test | File | Records | A | B | C | F | D | G | carried_forward | source_carried_since |', '|---|---|---|---|---|---|---|---|---|---|---|']
for i, r in enumerate(c.itertuples(), 1):
    L.append(f'| {i} {r.index_edition} | expected_{r.index_edition}.csv | {f(r.records)} | {f(r.A)} | {f(r.B)} | {f(r.C)} | {f(r.F)} | {f(r.D)} | {f(r.G)} | {f(r.carried_forward)} | {f(r.source_carried_since)} |')
s = pd.read_csv(os.path.join(A, 'expected_scope_and_coverage.csv'), keep_default_na=False)
for r in s[s.status == 'out of scope'].itertuples(): L.append(f'| {len(c) + 1} {r.edition} | expected_scope_and_coverage.csv | out of scope | | | | | | | | |')
tot = int(c.source_carried_since.sum()); C = int(c.C.sum())
L.append(''); L.append(f'Over the {len(c)} editions, `source_carried_since` is filled on {tot:,} of the {C:,} rows of page category C.')
open(out, 'w', encoding='utf-8').write('\n'.join(L) + '\n'); print('\n'.join(L[-3:]))
