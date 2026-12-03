"""Tests of dqp_source_fields.py. Run from the folder `code`:
    python test_dqp_source_fields.py                     constructed cases only
    python test_dqp_source_fields.py <folder> [<folder 2>]   also the real files: <folder> holds the five source
                                                         metadata workbooks named <vintage_code>.xlsx (for example
                                                         BTI_2026.xlsx); <folder 2>, when given, holds the calculation
                                                         metadata workbooks metadata_<vintage_code>.xlsx, and the
                                                         identifiers are then read from their sheet `indicators`
                                                         instead of the expected table
The cases are those of acceptance/edge_cases.csv (E01 to E21; E05 and E06 are covered by the acceptance tables)."""
import os, sys, tempfile
import pandas as pd
import dqp_source_fields as sf

HERE = os.path.dirname(os.path.abspath(__file__))
ALLOWED = sf.read_allowed_values(os.path.join(HERE, '..', 'config', 'source_field_values.csv'))
TMP = tempfile.mkdtemp()


def book(rows, index_rows, name, index_sheet=True, header=('KPI ID', 'source_type', 'source_type_evidence')):
    """Writes a small source metadata workbook and returns its path."""
    p = os.path.join(TMP, name)
    with pd.ExcelWriter(p) as w:
        pd.DataFrame(rows, columns=list(header)).to_excel(w, sheet_name='Sheet1', index=False)
        if index_sheet:
            pd.DataFrame(index_rows, columns=['index', 'score_only', 'score_reason', 'score_scale', 'evidence']
                         ).to_excel(w, sheet_name='Index', index=False)
    return p


def fails(fn, *a):
    try:
        fn(*a)
    except ValueError:
        return True
    return False


SCOPE_IN = {'indicators': 3, 'without_normalization_and_goalposts': 0, 'scope': 'IN_SCOPE'}
SCOPE_OUT = {'indicators': 3, 'without_normalization_and_goalposts': 3, 'scope': 'OUT_OF_SCOPE'}
IDX = [['X_2026', 'no', None, '0 to 1', 'p. 1']]

# E07 decimal identifier; E03 header with spaces; empty rows ignored
ind, idx = sf.read_source_metadata(book([[3667.0, 'hard_data', 'p. 2'], [None, None, None], [3668.0, 'hard_data', 'p. 3']],
                                         IDX, 'e07.xlsx', header=('KPI ID ', ' source_type', 'source_type_evidence')))
f = sf.indicator_fields([3667, '3668'], ind, ALLOWED)
assert list(ind.KPI_ID) == ['3667', '3668'] and f['not_set'] == [] and f['only_in_source_metadata'] == []
ind, idx = sf.read_source_metadata(book([['3667.0', 'hard_data', 'p. 2'], [3667.5, 'hard_data', 'p. 3']], IDX, 'e07b.xlsx'))
f = sf.indicator_fields([3667], ind, ALLOWED)                 # text 3667.0 is 3667; 3667.5 is another identifier
assert f['not_set'] == [] and f['only_in_source_metadata'] == ['3667.5']
# E08 a different identifier
ind, idx = sf.read_source_metadata(book([[2800, 'hard_data', 'p. 2']], IDX, 'e08.xlsx'))
f = sf.indicator_fields([280], ind, ALLOWED)
assert f['not_set'] == ['280'] and f['only_in_source_metadata'] == ['2800'] and f['table'].source_type.tolist() == ['']
# E09 unverified
ind, idx = sf.read_source_metadata(book([[1, 'unverified', 'passes disagree'], [2, None, None]], IDX, 'e09.xlsx'))
f = sf.indicator_fields([1, 2], ind, ALLOWED)
assert f['not_set'] == ['1', '2'] and f['table'].source_type_evidence.tolist() == ['', '']
# E10 value not allowed, also on a row the calculation metadata does not hold, also by its case
ind, idx = sf.read_source_metadata(book([[1, 'opinion', 'p. 2']], IDX, 'e10.xlsx'))
assert fails(sf.indicator_fields, [1], ind, ALLOWED) and fails(sf.indicator_fields, [2], ind, ALLOWED)
try: sf.indicator_fields([1], ind, ALLOWED)
except ValueError as e: assert '1' in str(e) and 'opinion' in str(e)
ind, idx = sf.read_source_metadata(book([[1, 'Hard_Data', 'p. 2']], IDX, 'e10b.xlsx'))
assert fails(sf.indicator_fields, [1], ind, ALLOWED)
ind, idx = sf.read_source_metadata(book([[1, 'hard_data ', 'p. 2']], IDX, 'e10c.xlsx'))      # spaces around are removed
assert sf.indicator_fields([1], ind, ALLOWED)['not_set'] == []
# E11 identifier twice
assert fails(sf.read_source_metadata, book([[1, 'hard_data', 'a'], [1, 'hard_data', 'b']], IDX, 'e11.xlsx'))
try: sf.read_source_metadata(book([[88, 'hard_data', 'a'], [88, 'hard_data', 'b']], IDX, 'e11b.xlsx'))
except ValueError as e: assert '88' in str(e)
# E12, E13 flag and reason
_, i12 = sf.read_source_metadata(book([[1, 'hard_data', 'a']], [['X_2026', 'yes', None, '1 to 10', 'p']], 'e12.xlsx'))
assert fails(sf.index_fields, 'X_2026', i12, SCOPE_OUT, ALLOWED)
_, i13 = sf.read_source_metadata(book([[1, 'hard_data', 'a']], [['X_2026', 'no', 'expert_assessment', '', 'p']], 'e13.xlsx'))
assert fails(sf.index_fields, 'X_2026', i13, SCOPE_IN, ALLOWED)
# E14, E15, E16 scope_check; agree in both directions; not tagged
_, iy = sf.read_source_metadata(book([[1, 'hard_data', 'a']], [['X_2026', 'yes', 'document_review', '0 to 1', 'p']], 'e14.xlsx'))
_, ino = sf.read_source_metadata(book([[1, 'hard_data', 'a']], IDX, 'e15.xlsx'))
r = sf.index_fields('X_2026', iy, SCOPE_IN, ALLOWED)             # E14: the field decides
assert (r['scope_check'], r['scope_in_force'], r['scope_batch5']) == ('disagree', 'OUT_OF_SCOPE', 'IN_SCOPE')
r = sf.index_fields('X_2026', ino, SCOPE_OUT, ALLOWED)           # E15
assert (r['scope_check'], r['scope_in_force'], r['scope_batch5']) == ('disagree', 'IN_SCOPE', 'OUT_OF_SCOPE')
assert sf.index_fields('X_2026', iy, None, ALLOWED)['scope_in_force'] == 'OUT_OF_SCOPE'      # E16
assert sf.index_fields('Y_2026', ino, SCOPE_OUT, ALLOWED)['scope_in_force'] == 'OUT_OF_SCOPE'  # not tagged: the test applies
assert sf.index_fields('X_2026', iy, None, ALLOWED)['scope_check'] == 'not_established'
assert sf.index_fields('X_2026', iy, {'indicators': '', 'without_normalization_and_goalposts': '', 'scope': 'NOT_ESTABLISHED'},
                       ALLOWED)['scope_check'] == 'not_established'
assert sf.index_fields('X_2026', iy, SCOPE_OUT, ALLOWED)['scope_check'] == 'agree'
assert sf.index_fields('X_2026', ino, SCOPE_IN, ALLOWED)['scope_check'] == 'agree'
r = sf.index_fields('Y_2026', ino, SCOPE_IN, ALLOWED)          # no row for this index edition
assert (r['score_only'], r['scope_check'], r['n_indicators'], r['n_score']) == ('', 'not_tagged', 3, 0)
r = sf.index_fields('Y_2026', None, None, ALLOWED)             # no file at all
assert (r['score_only'], r['scope_in_force'], r['scope_check'], r['n_indicators']) == ('', 'NOT_ESTABLISHED', 'not_tagged', '')
# E17 two rows for one index edition; E18 no sheet Index
_, i17 = sf.read_source_metadata(book([[1, 'hard_data', 'a']], IDX + IDX, 'e17.xlsx'))
assert fails(sf.index_fields, 'X_2026', i17, SCOPE_IN, ALLOWED)
assert fails(sf.read_source_metadata, book([[1, 'hard_data', 'a']], IDX, 'e18.xlsx', index_sheet=False))
# E20 columns missing or present twice; words such as N/A are text, not empty cells; unknown scope; values of the flag
assert fails(sf.read_source_metadata, book([[1, 'hard_data']], IDX, 'e20a.xlsx', header=('KPI ID', 'source_type')))
assert fails(sf.read_source_metadata, book([[1, 'hard_data', 'a', 'hard_data']], IDX, 'e20b.xlsx',
                                           header=('KPI ID', 'source_type', 'source_type_evidence', 'source_type')))
p = os.path.join(TMP, 'e20h.xlsx')                           # a needed column missing in the sheet Index
with pd.ExcelWriter(p) as w:
    pd.DataFrame([[1, 'hard_data', 'a']], columns=list(sf.INDICATOR_COLUMNS)).to_excel(w, sheet_name='Sheet1', index=False)
    pd.DataFrame([['X_2026', 'no', '0 to 1']], columns=['index', 'score_only', 'score_scale']).to_excel(w, sheet_name='Index', index=False)
assert fails(sf.read_source_metadata, p)
p = os.path.join(TMP, 'e20c.xlsx')
with pd.ExcelWriter(p) as w:
    pd.DataFrame([[1, 'hard_data', 'a']], columns=list(sf.INDICATOR_COLUMNS)).to_excel(w, sheet_name='Sheet1', index=False)
    pd.DataFrame([['X_2026', 'no', 'yes', None, '0 to 1']], columns=['index', 'score_only', 'score_only', 'score_reason', 'score_scale']
                 ).to_excel(w, sheet_name='Index', index=False)
assert fails(sf.read_source_metadata, p)
ind, _ = sf.read_source_metadata(book([[1, 'N/A', 'a']], IDX, 'e20d.xlsx'))
assert fails(sf.indicator_fields, [1], ind, ALLOWED)
assert fails(sf.index_fields, 'X_2026', ino, {'indicators': 3, 'without_normalization_and_goalposts': 0, 'scope': 'PASS'}, ALLOWED)
_, iY = sf.read_source_metadata(book([[1, 'hard_data', 'a']], [['X_2026', 'Yes', 'document_review', '', 'p']], 'e20e.xlsx'))
assert fails(sf.index_fields, 'X_2026', iY, SCOPE_OUT, ALLOWED)
_, iR = sf.read_source_metadata(book([[1, 'hard_data', 'a']], [['X_2026', 'yes', 'experts', '', 'p']], 'e20f.xlsx'))
assert fails(sf.index_fields, 'X_2026', iR, SCOPE_OUT, ALLOWED)
_, iS = sf.read_source_metadata(book([[1, 'hard_data', 'a']], [['X_2026', None, None, '0 to 1', 'p']], 'e20g.xlsx'))
assert sf.index_fields('X_2026', iS, SCOPE_IN, ALLOWED)['score_scale'] == ''
# E21 the sixth reason, with the test of Batch 5 saying IN_SCOPE
_, iq = sf.read_source_metadata(book([[1, 'assessed_by_publisher', 'a']], [['X_2026', 'yes', 'government_questionnaire', '0 to 1', 'p']], 'e21.xlsx'))
r = sf.index_fields('X_2026', iq, SCOPE_IN, ALLOWED)
assert (r['score_reason'], r['scope_in_force'], r['scope_check']) == ('government_questionnaire', 'OUT_OF_SCOPE', 'disagree')
# E19 an indicator on two rows of the calculation metadata
ind, _ = sf.read_source_metadata(book([[3639, 'assessed_by_publisher', 'a']], IDX, 'e19.xlsx'))
assert len(sf.indicator_fields([3639, 3639], ind, ALLOWED)['table']) == 1
print('constructed cases: pass')

if len(sys.argv) > 1:
    d = sys.argv[1]
    exp = pd.read_csv(os.path.join(HERE, '..', 'acceptance', 'expected_indicator_fields.csv'), dtype=str, keep_default_na=False)
    exi = pd.read_csv(os.path.join(HERE, '..', 'acceptance', 'expected_index_fields.csv'), dtype=str, keep_default_na=False).set_index('vintage_code')
    for v, g in exp.groupby('vintage_code'):
        ind, idx = sf.read_source_metadata(os.path.join(d, f'{v}.xlsx'))
        ids = g.KPI_ID
        if len(sys.argv) > 2:
            ids = pd.read_excel(os.path.join(sys.argv[2], f'metadata_{v}.xlsx'), sheet_name='indicators')['KPI_ID']
        f = sf.indicator_fields(ids, ind, ALLOWED)
        got = f['table'].sort_values('KPI_ID').reset_index(drop=True)
        want = g[['KPI_ID', 'source_type', 'source_type_evidence']].sort_values('KPI_ID').reset_index(drop=True)
        assert got.equals(want), v
        e = exi.loc[v]
        sc = {'indicators': int(e.n_indicators), 'without_normalization_and_goalposts': int(e.n_score), 'scope': e.scope_batch5}
        x = sf.index_fields(v, idx, sc, ALLOWED)
        assert all(str(x[k]) == e[k] for k in ('score_only', 'score_reason', 'score_scale', 'n_score', 'n_indicators', 'scope_batch5', 'scope_in_force', 'scope_check')), v
        print(f'{v}: {len(got)} indicators, pass')
    print('real files: pass')
print('ALL TESTS PASS')
