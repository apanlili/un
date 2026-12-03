"""Batch 6 acceptance, second part: the workbooks of v1.6 are those of v1.5 apart from the new column source_type
(and Run Info / Gate Provenance, which hold run details).

    python compare_outputs.py <v1.5 output folder> <v1.6 output folder>

Each sheet is read cell by cell (no header), so stacked tables (Profile_ESCWA country sheets) are compared too. In the
v1.6 sheet, the column under a header cell 'source_type' is removed from that header row down, then every cell must
equal the v1.5 cell. Prints the source_type values found per workbook."""
import sys
from pathlib import Path

import pandas as pd

SKIP = {'Run Info', 'Gate Provenance'}
COL = 'source_type'


def without_source_type(df: pd.DataFrame):
    """Sheet without the source_type column(s); and the values that were under it."""
    df = df.copy()
    values = []
    hits = [(r, c) for r in range(len(df)) for c in range(df.shape[1]) if df.iat[r, c] == COL]
    for r, c in sorted(hits, key=lambda h: -h[1]):                  # right to left: positions stay valid
        values += df.iloc[r + 1:, c].tolist()
        tail = df.iloc[r:, c + 1:].to_numpy()
        df.iloc[r:, c:-1] = tail
        df.iloc[r:, -1] = None
    df = df.dropna(axis=1, how='all')
    return df, values


def main():
    a_dir, b_dir = Path(sys.argv[1]), Path(sys.argv[2])
    a = {p.name: p for p in a_dir.rglob('*.xlsx') if not p.name.startswith(('Gate_Summary', 'Source_Types'))}
    b = {p.name: p for p in b_dir.rglob('*.xlsx') if not p.name.startswith(('Gate_Summary', 'Source_Types'))}
    print(f'{len(a)} workbooks in {a_dir.name}, {len(b)} in {b_dir.name}')
    for n in sorted(set(a) ^ set(b)):
        print(f'only in {a_dir.name if n in a else b_dir.name}: {n}')
    diffs = 0
    for n in sorted(set(a) & set(b)):
        sa = pd.read_excel(a[n], sheet_name=None, header=None, dtype=object)
        sb = pd.read_excel(b[n], sheet_name=None, header=None, dtype=object)
        if list(sa) != list(sb):
            diffs += 1
            print(f'{n}: sheets differ {list(sa)} vs {list(sb)}')
        found = []
        for s in [s for s in sa if s in sb and s not in SKIP]:
            y, vals = without_source_type(sb[s])
            found += vals
            x = sa[s].dropna(axis=1, how='all')
            x.columns, y.columns = range(x.shape[1]), range(y.shape[1])
            same = x.shape == y.shape and (x.fillna('<NA>').astype(str) == y.fillna('<NA>').astype(str)).all().all()
            if not same:
                diffs += 1
                print(f'{n} / {s}: DIFFERENT {x.shape} vs {y.shape}')
        counts = pd.Series(found, dtype=object).fillna('(not set)').value_counts().to_dict()
        print(f'{n}: source_type values {counts}')
    print(f'{len(set(a) & set(b))} workbooks compared: ' +
          ('no difference apart from source_type, Run Info and Gate Provenance' if not diffs
           else f'{diffs} difference(s)'))
    sys.exit(1 if diffs else 0)


if __name__ == '__main__':
    main()
