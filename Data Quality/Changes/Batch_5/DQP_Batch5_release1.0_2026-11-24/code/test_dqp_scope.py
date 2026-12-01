"""Tests of dqp_scope.index_scope on the edge cases of acceptance/edge_cases.csv (constructed tables) and, when the
metadata workbooks are given, on the expected results of acceptance/expected_scope.csv.

    python test_dqp_scope.py                                  constructed cases only
    python test_dqp_scope.py <folder of metadata workbooks>   also the real files (named as in expected_inputs.csv)
"""
import sys
from pathlib import Path

import pandas as pd

from dqp_scope import index_scope, read_indicators

HERE = Path(__file__).resolve().parent
ACC = HERE.parent / 'acceptance'
MIN_SHARE = float(pd.read_csv(HERE.parent / 'config' / 'scope_parameters.csv').set_index('parameter').value['min_share'])


def table(n_scores, n_normalised, n_none_with_goalposts=0, n_empty_id=0, n_empty_normalization=0,
          n_repeated_score_rows=0, n_mixed=0):
    """A constructed sheet `indicators`. Every row has its own KPI_ID, except:
    n_repeated_score_rows  extra rows that repeat the KPI_ID of the first score rows (an indicator with two parents);
    n_mixed                indicators written on two rows, one a score row and one normalised (not a score)."""
    score = {'normalization': 'none', 'goalpost_min': None, 'goalpost_max': None}
    norm = {'normalization': 'minmax', 'goalpost_min': 0, 'goalpost_max': 1}
    rows = ([{'KPI_ID': f'S{i}', **score} for i in range(n_scores)]
            + [{'KPI_ID': f'N{i}', **norm} for i in range(n_normalised)]
            + [{'KPI_ID': f'G{i}', 'normalization': 'none', 'goalpost_min': 0, 'goalpost_max': None} for i in range(n_none_with_goalposts)]
            + [{'KPI_ID': None, **score} for _ in range(n_empty_id)]
            + [{'KPI_ID': f'E{i}', 'normalization': None, 'goalpost_min': None, 'goalpost_max': None} for i in range(n_empty_normalization)]
            + [{'KPI_ID': f'S{i}', **score} for i in range(n_repeated_score_rows)]
            + [r for i in range(n_mixed) for r in ({'KPI_ID': f'M{i}', **score}, {'KPI_ID': f'M{i}', **norm})])
    return pd.DataFrame(rows, columns=['KPI_ID', 'normalization', 'goalpost_min', 'goalpost_max'])


def main():
    fails = 0
    edge = pd.read_csv(ACC / 'edge_cases.csv')
    for r in edge[edge.kind.eq('constructed')].itertuples():
        got = index_scope(table(*(int(x) for x in (r.n_scores, r.n_normalised, r.n_none_with_goalposts, r.n_empty_id,
                                                   r.n_empty_normalization, r.n_repeated_score_rows, r.n_mixed))),
                          MIN_SHARE)
        ok = (got['indicators'], got['without_normalization_and_goalposts'], got['scope']) == \
             (r.indicators, r.without_normalization_and_goalposts, r.scope)
        fails += not ok
        print(('ok   ' if ok else 'FAIL ') + r.case)
    if len(sys.argv) > 1:
        exp = pd.read_csv(ACC / 'expected_scope.csv', dtype=str)
        for r in exp[exp.metadata_title.notna()].itertuples():
            got = index_scope(read_indicators(Path(sys.argv[1]) / r.metadata_title), MIN_SHARE)
            ok = (str(got['indicators']), str(got['without_normalization_and_goalposts']), got['scope']) == \
                 (r.indicators, r.without_normalization_and_goalposts, r.scope)
            fails += not ok
            print(('ok   ' if ok else 'FAIL ') + r.vintage_code)
    print('ALL TESTS PASS' if not fails else f'{fails} FAILURE(S)')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
