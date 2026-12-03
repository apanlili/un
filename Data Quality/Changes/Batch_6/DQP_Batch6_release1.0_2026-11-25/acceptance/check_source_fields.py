"""Compares the output of your code with the expected tables of Batch 6.

    python check_source_fields.py <gate summary workbook> <indicator table>

<gate summary workbook>  your Gate_Summary_<date>.xlsx, sheet `Gate by index-edition`, with the column vintage_code and
                         the seven columns of this batch: score_only, score_reason, score_scale, n_score,
                         n_indicators, scope_in_force, scope_check
<indicator table>        a .csv or .xlsx with one row per index edition and indicator that has a source metadata file:
                         columns vintage_code, KPI_ID, source_type

What it checks: the seven columns of the 23 index editions against expected_index_fields.csv, and source_type of
the 186 rows against expected_indicator_fields.csv. Rows are matched by vintage_code and by
vintage_code + KPI_ID; their order does not matter. Empty cells and missing cells are the same; whole numbers are
compared as numbers (53 = 53.0); identifiers are compared as text (1452 is not 01452).
What it does not check: source_type_evidence (free text) and the profile workbooks. It exits with code 1 when there
is a difference."""
import os, re, sys
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
INDEX_COLS = ['score_only', 'score_reason', 'score_scale', 'n_score', 'n_indicators', 'scope_in_force', 'scope_check']


def cell(v):
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ''
    s = str(v).strip()
    try:
        f = float(s)
        return str(int(f)) if f == int(f) else s
    except ValueError:
        return s


def ident(v):
    """An identifier as text: spaces removed; a whole number written with a decimal part of zeros read without it.
    Any other difference is a different identifier (1452 is not 01452)."""
    if v is None or (isinstance(v, float) and pd.isna(v)):
        return ''
    if isinstance(v, float) and v == int(v):
        v = int(v)
    s = str(v).strip()
    return re.sub(r'\.0+$', '', s) if re.fullmatch(r'-?\d+\.0+', s) else s


def table(path, sheet=None):
    """Reads a table; only a missing cell is empty (words such as N/A are kept as text)."""
    t = pd.read_excel(path, sheet_name=sheet or 0, dtype=object, keep_default_na=False, na_values=['']) \
        if str(path).lower().endswith('.xlsx') else pd.read_csv(path, dtype=object, keep_default_na=False)
    return pd.DataFrame({c: t[c].map(ident if c in ('KPI_ID', 'vintage_code') else cell) for c in t.columns})


def compare(got, want, keys, cols, what):
    diffs = []
    missing = [c for c in keys + cols if c not in got.columns]
    if missing:
        print(f'{what}: column(s) missing in your file: {missing}'); return 1
    g = got.set_index(keys); w = want.set_index(keys)
    if g.index.duplicated().any():
        print(f'{what}: repeated key(s) in your file: {sorted(set(g.index[g.index.duplicated()]))[:10]}'); return 1
    for k in w.index:
        if k not in g.index:
            diffs.append((k, 'row missing', '', '')); continue
        for c in cols:
            if g.loc[k, c] != w.loc[k, c]:
                diffs.append((k, c, w.loc[k, c], g.loc[k, c]))
    extra = [k for k in g.index if k not in w.index]
    for d in diffs[:40]:
        print(f'{what}: {d[0]} {d[1]}: expected {d[2]!r}, found {d[3]!r}')
    if extra:
        print(f'{what}: {len(extra)} row(s) not expected, for example {extra[:5]}')
    return len(diffs) + len(extra)


def main():
    if len(sys.argv) != 3:
        print(__doc__); sys.exit(2)
    wi = table(os.path.join(HERE, 'expected_index_fields.csv'))
    wk = table(os.path.join(HERE, 'expected_indicator_fields.csv'))
    n1 = compare(table(sys.argv[1], 'Gate by index-edition'), wi, ['vintage_code'], INDEX_COLS, 'index edition')
    n2 = compare(table(sys.argv[2]), wk, ['vintage_code', 'KPI_ID'], ['source_type'], 'indicator')
    if n1 + n2 == 0:
        print(f'{len(wi)} index editions compared, {len(INDEX_COLS)} columns each; {len(wk)} indicators compared, '
              f'1 column each: no difference')
        sys.exit(0)
    print(f'{n1 + n2} difference(s)'); sys.exit(1)


if __name__ == '__main__':
    main()
