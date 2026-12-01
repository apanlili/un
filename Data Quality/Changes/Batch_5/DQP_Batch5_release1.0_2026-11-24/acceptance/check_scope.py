"""Compares a gate summary workbook written by Metadata Automation with acceptance/expected_scope.csv.

    python check_scope.py Gate_Summary_<date>.xlsx

What it checks, for every index edition of expected_scope.csv, in the sheet `Gate by index-edition`:
    scope, scope_indicators, scope_without_normalization_and_goalposts   (the three new columns)
    gate, dqp_runs                                                        (existing columns)
Each index edition is found by its vintage_code, not by row order. It also checks that no index edition is missing
from the workbook and that none is there twice.
What it does not check: the profile workbooks themselves (for an index edition in scope they must be the ones your
code wrote before this batch), blocked countries, findings, kpis_in_engine, and index editions that are not in expected_scope.csv.
Exit code 0 when everything is the same, 1 otherwise.
"""
import sys
from pathlib import Path

import pandas as pd

SHEET = 'Gate by index-edition'
COLUMNS = {'scope': 'scope', 'scope_indicators': 'indicators',
           'scope_without_normalization_and_goalposts': 'without_normalization_and_goalposts',
           'gate': 'gate_expected', 'dqp_runs': 'dqp_runs_expected'}


def text(x) -> str:
    """A cell as text: empty for a missing value, 21 for 21.0."""
    if pd.isna(x):
        return ''
    s = str(x).strip()
    return s[:-2] if s.endswith('.0') and s[:-2].isdigit() else s


def main() -> None:
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    exp = pd.read_csv(Path(__file__).resolve().parent / 'expected_scope.csv', dtype=str, keep_default_na=False)
    got = pd.read_excel(sys.argv[1], sheet_name=SHEET)
    missing_columns = [c for c in ['vintage_code', *COLUMNS] if c not in got.columns]
    if missing_columns:
        sys.exit(f'columns missing from sheet "{SHEET}": {missing_columns}')
    got['vintage_code'] = got['vintage_code'].map(text)
    differences = 0
    for r in exp.itertuples():
        rows = got[got.vintage_code == r.vintage_code]
        if len(rows) != 1:
            differences += 1
            print(f'{r.vintage_code}: {len(rows)} rows in the workbook, 1 expected')
            continue
        for mine, theirs in COLUMNS.items():
            a, b = text(rows.iloc[0][mine]), text(getattr(r, theirs))
            if a != b:
                differences += 1
                print(f'{r.vintage_code}: {mine} is "{a}", expected "{b}"')
    print(f'{len(exp)} index editions compared, {len(COLUMNS)} columns each: '
          + ('no difference' if not differences else f'{differences} difference(s)'))
    sys.exit(1 if differences else 0)


if __name__ == '__main__':
    main()
