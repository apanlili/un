"""Compare the workbooks of two output folders sheet by sheet (values), ignoring Run Info."""
import sys
from pathlib import Path

import pandas as pd

SKIP = {'Run Info'}
a_dir, b_dir = Path(sys.argv[1]), Path(sys.argv[2])
a = {p.name: p for p in a_dir.rglob('*.xlsx') if not p.name.startswith('Gate_Summary')}
b = {p.name: p for p in b_dir.rglob('*.xlsx') if not p.name.startswith('Gate_Summary')}
print(f'{len(a)} workbooks in {a_dir.name}, {len(b)} in {b_dir.name}')
for n in sorted(set(a) ^ set(b)):
    print(f'only in {"v14" if n in a else "v15"}: {n}')
diffs = 0
for n in sorted(set(a) & set(b)):
    sa, sb = pd.read_excel(a[n], sheet_name=None), pd.read_excel(b[n], sheet_name=None)
    if list(sa) != list(sb):
        diffs += 1
        print(f'{n}: sheets differ {list(sa)} vs {list(sb)}')
    for s in [s for s in sa if s in sb and s not in SKIP]:
        x, y = sa[s], sb[s]
        if not (x.shape == y.shape and list(x.columns) == list(y.columns) and x.equals(y)):
            try:
                same = x.shape == y.shape and (x.fillna('<NA>').astype(str) == y.fillna('<NA>').astype(str)).all().all()
            except Exception:
                same = False
            if not same:
                diffs += 1
                print(f'{n} / {s}: DIFFERENT {x.shape} vs {y.shape}')
print(f'{len(set(a) & set(b))} workbooks compared: ' + ('no difference outside Run Info' if not diffs
                                                         else f'{diffs} difference(s)'))
