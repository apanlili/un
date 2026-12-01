"""
Data Quality Profile - scope test of an index edition (Batch 5).

The Data Quality Profile compares the figures a publisher used with the figures of the original source.
An index edition whose indicators are, for 90 % or more, scores or assessments that enter the index as they are
has no such figures: no profile is produced for it. This module holds the test that decides it.

The test reads one table: the sheet `indicators` of the calculation metadata file of the index edition
(manifest role `metadata`). The header is the first row. Columns read, by their exact names:
    KPI_ID          identifier of the indicator
    normalization   how the publisher turns the figure into a score: `minmax`, `zscore`, ... or `none`
    goalpost_min    lower bound used by the normalization (may be empty)
    goalpost_max    upper bound used by the normalization (may be empty)

Definitions (the same words are used in SPECIFICATION.md)
    empty cell      a missing cell, or a cell that holds only spaces
    indicator       one distinct KPI_ID. Rows with an empty KPI_ID are ignored. An indicator that enters two parents
                    is written on two rows with the same KPI_ID: it is ONE indicator.
    score row       a row whose normalization is `none` or empty AND whose two goalposts are both empty
    score taken as it is   an indicator of which EVERY row is a score row

The index edition is out of scope when
    number of scores taken as they are >= min_share x number of indicators      (and there is at least one indicator).

Nothing else is read: not the unit, not the indicator name, not the index name.

Command line (prints one line per file):
    python dqp_scope.py --min-share 0.90 metadata_BTI_2026.xlsx metadata_PHDI_2025.xlsx
"""
from __future__ import annotations

import argparse

import pandas as pd

IN_SCOPE = 'IN_SCOPE'
OUT_OF_SCOPE = 'OUT_OF_SCOPE'
NOT_ESTABLISHED = 'NOT_ESTABLISHED'      # set by the caller when the index edition has no usable metadata row
SHEET = 'indicators'
COLUMNS = ('KPI_ID', 'normalization', 'goalpost_min', 'goalpost_max')


def read_indicators(metadata_path) -> pd.DataFrame:
    """Input: path of a calculation metadata workbook (.xlsx). Output: its sheet `indicators` as a table,
    one row per row of the sheet, columns as in the file. No row is removed here."""
    return pd.read_excel(metadata_path, sheet_name=SHEET)


def _empty(column: pd.Series) -> pd.Series:
    """True where the cell is missing or holds only spaces."""
    return column.isna() | column.astype(str).str.strip().eq('')


def index_scope(indicators: pd.DataFrame, min_share: float) -> dict:
    """Scope test of one index edition.

    Inputs
        indicators  the table returned by read_indicators. The four columns of COLUMNS must be present
                    (a KeyError names the missing one); other columns are ignored.
        min_share   a share between 0 and 1 (no unit); the value in force is in config/scope_parameters.csv.
    Output: a dict with four keys
        indicators                             number of distinct KPI_ID (count)
        without_normalization_and_goalposts    number of scores taken as they are (count)
        share                                  the second count divided by the first, not rounded (0 to 1);
                                               0.0 when there is no indicator
        scope                                  'OUT_OF_SCOPE' or 'IN_SCOPE'
    Order of the tests
        1. no indicator at all                 -> IN_SCOPE (the comparison below is not made)
        2. scores >= min_share x indicators    -> OUT_OF_SCOPE, otherwise IN_SCOPE
    The comparison is made on the two counts, never on a rounded share. 1e-12 is SUBTRACTED from the product so
    that a floating-point error cannot turn a case that is exactly on the boundary into IN_SCOPE.
    """
    missing = [c for c in COLUMNS if c not in indicators.columns]
    if missing:
        raise KeyError(f'sheet {SHEET}: column(s) missing: {missing}')
    ind = indicators[~_empty(indicators['KPI_ID'])].copy()
    ind['_id'] = ind['KPI_ID'].astype(str).str.strip()
    no_goalpost = _empty(ind['goalpost_min']) & _empty(ind['goalpost_max'])
    no_normalization = _empty(ind['normalization']) | ind['normalization'].astype(str).str.strip().str.lower().eq('none')
    ind['_score_row'] = no_normalization & no_goalpost
    per_indicator = ind.groupby('_id')['_score_row'].all()
    n = int(len(per_indicator))
    k = int(per_indicator.sum())
    if n == 0:
        return {'indicators': 0, 'without_normalization_and_goalposts': 0, 'share': 0.0, 'scope': IN_SCOPE}
    out = k >= min_share * n - 1e-12
    return {'indicators': n, 'without_normalization_and_goalposts': k, 'share': k / n,
            'scope': OUT_OF_SCOPE if out else IN_SCOPE}


def main() -> None:
    ap = argparse.ArgumentParser(description='Scope test of index editions from their metadata workbooks.')
    ap.add_argument('--min-share', type=float, required=True, help='value of config/scope_parameters.csv')
    ap.add_argument('metadata', nargs='+', help='metadata workbooks (.xlsx)')
    a = ap.parse_args()
    for p in a.metadata:
        r = index_scope(read_indicators(p), a.min_share)
        print(f"{p}: {r['scope']}  ({r['without_normalization_and_goalposts']} of {r['indicators']} indicators "
              f"are scores taken as they are, share {r['share']:.4f})")


if __name__ == '__main__':
    main()
