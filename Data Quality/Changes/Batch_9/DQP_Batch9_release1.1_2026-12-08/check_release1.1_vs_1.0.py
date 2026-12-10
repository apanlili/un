"""Compares the expected tables of release 1.1 with those of release 1.0, column by column (written apart from the builder).
Expected: only latest_value_at_source and closest_value_at_source change, by less than 1e-14 in relative terms, and
WPS 2025 carried_forward / carried_since change on one row (Belarus, KPI 1581, since 2023).
Usage: python3 check_release1.1_vs_1.0.py <acceptance 1.0> <acceptance 1.1>"""
import sys, glob, os
import pandas as pd
A, B = sys.argv[1:3]; ok = True
for f in sorted(glob.glob(os.path.join(B, 'expected_*_20*.csv'))):
    b = os.path.basename(f)
    a = pd.read_csv(os.path.join(A, b), dtype=str, keep_default_na=False); n = pd.read_csv(f, dtype=str, keep_default_na=False)
    ok &= list(a.columns) == list(n.columns) and len(a) == len(n) and (a[['ISO', 'KPI']].values == n[['ISO', 'KPI']].values).all()
    for c in a.columns:
        d = a[c] != n[c]
        if not d.any(): continue
        if c in ('latest_value_at_source', 'closest_value_at_source'):
            x = pd.to_numeric(a[c][d]); y = pd.to_numeric(n[c][d]); r = float(((x - y).abs() / y.abs()).max()); ok &= r < 1e-14
            print(b, c, int(d.sum()), f'max relative change {r:.1e}')
        elif b == 'expected_WPS_2025.csv' and c in ('carried_forward', 'carried_since'):
            rows = n[d][['ISO', 'KPI', c]].values.tolist(); ok &= rows == [['BLR', '1581', 'yes' if c == 'carried_forward' else '2023']]
            print(b, c, rows)
        else:
            ok = False; print('UNEXPECTED', b, c, int(d.sum()))
print('RESULT', 'PASS' if ok else 'FAIL')
