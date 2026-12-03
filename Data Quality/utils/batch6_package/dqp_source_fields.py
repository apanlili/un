"""
Data Quality Profile - source type of each indicator and index-level fields (Batch 6).

Two things are read from the SOURCE METADATA workbook of an index edition (manifest role `source_metadata`):

    first sheet (one row per indicator), columns found by their exact names after spaces around the name are removed
        KPI ID                  identifier of the indicator
        source_type             where the value of the indicator comes from (allowed values: config/source_field_values.csv)
        source_type_evidence    the publisher's document and page that support it
    sheet `Index` (one row per index edition)
        index                   the label of the index edition, for example BTI_2026
        score_only              yes / no
        score_reason            why the index holds only scores (empty when score_only is no)
        score_scale             the scale of the scores, as the publisher writes it

Nothing here decides a value: the code carries what the file says and reports what is missing.

Definitions (the same words are used in SPECIFICATION.md)
    empty cell      a missing cell, or a cell that holds only spaces
    identifier      KPI ID read as text: spaces around it removed; a whole number written with a decimal part of
                    zeros (3667.0, as a number or as text) is written without it (3667). Any other difference makes
                    two different identifiers (280 and 2800, 280 and 0280, 3667 and 3667.5).
    cell values     every cell is read as text with the spaces around it removed. Values are compared exactly:
                    upper and lower case differ (`Yes` is not `yes`). Sheet and column names are exact too.
    not set         the source type of an indicator is not set when the source metadata file has no row for it,
                    when the cell is empty, or when it holds the word `unverified`.

Command line (prints the two tables of one file):
    python dqp_source_fields.py --values ../config/source_field_values.csv --index BTI_2026 source_metadata_file.xlsx
"""
from __future__ import annotations

import argparse
import math
import re

import pandas as pd

ID_COLUMN = 'KPI ID'
INDICATOR_COLUMNS = (ID_COLUMN, 'source_type', 'source_type_evidence')
INDEX_SHEET = 'Index'
INDEX_COLUMNS = ('index', 'score_only', 'score_reason', 'score_scale')
NOT_SET_WORD = 'unverified'


def _text(value) -> str:
    """One cell as text. Empty cell -> ''. A whole number stored as a decimal is written without decimals."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ''
    if isinstance(value, float) and math.isfinite(value) and value == int(value):
        value = int(value)
    return str(value).strip()


def norm_id(value) -> str:
    """Identifier of an indicator as text (see `identifier` above). Input: one cell. Output: text, '' when empty."""
    t = _text(value)
    return re.sub(r'\.0+$', '', t) if re.fullmatch(r'-?\d+\.0+', t) else t


def read_allowed_values(path) -> dict:
    """Input: path of config/source_field_values.csv (columns field, value, meaning).
    Output: a dict field -> set of allowed values, for the fields source_type, score_only and score_reason."""
    t = pd.read_csv(path, dtype=str, keep_default_na=False)
    return {f: set(g['value']) for f, g in t.groupby('field')}


def _sheet(book, name, needed, label) -> pd.DataFrame:
    """One sheet as a table of cells, the first row being the header. Only a missing cell is empty: words such as
    N/A or None are kept as text. Error (ValueError) when a needed column is missing or present twice."""
    raw = book.parse(name, header=None, dtype=object, keep_default_na=False, na_values=[])
    names = [_text(c) for c in raw.iloc[0]] if len(raw) else []
    missing = [c for c in needed if c not in names]
    if missing:
        raise ValueError(f'{label}: column(s) missing: {missing}')
    twice = [c for c in needed if names.count(c) > 1]
    if twice:
        raise ValueError(f'{label}: column(s) present twice: {twice}')
    keep = [names.index(c) for c in needed]
    t = raw.iloc[1:, keep].copy()
    t.columns = list(needed)
    return t.reset_index(drop=True)


def read_source_metadata(path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Reads one source metadata workbook.

    Input: path of the workbook (.xlsx).
    Output: two tables of text.
        indicators  one row per row of the first sheet that has an identifier; columns KPI_ID, source_type,
                    source_type_evidence. Rows without identifier are ignored (the sheets carry empty rows).
        index       the rows of the sheet `Index`; columns index, score_only, score_reason, score_scale.
    Errors (ValueError, with the reason): a column is missing or present twice; the sheet `Index` is missing; an
    identifier is written on two rows. The header is the first row of each sheet.
    """
    book = pd.ExcelFile(path)
    first = _sheet(book, book.sheet_names[0], INDICATOR_COLUMNS, 'first sheet')
    ind = pd.DataFrame({'KPI_ID': first[ID_COLUMN].map(norm_id),
                        'source_type': first['source_type'].map(_text),
                        'source_type_evidence': first['source_type_evidence'].map(_text)})
    ind = ind[ind['KPI_ID'] != ''].reset_index(drop=True)
    twice = sorted(ind.loc[ind['KPI_ID'].duplicated(), 'KPI_ID'].unique())
    if twice:
        raise ValueError(f'first sheet: identifier(s) on more than one row: {twice}')
    if INDEX_SHEET not in book.sheet_names:
        raise ValueError(f'sheet {INDEX_SHEET} is missing')
    idx = _sheet(book, INDEX_SHEET, INDEX_COLUMNS, f'sheet {INDEX_SHEET}')
    idx = idx[list(INDEX_COLUMNS)].apply(lambda col: col.map(_text))
    return ind, idx[idx['index'] != ''].reset_index(drop=True)


def indicator_fields(metadata_ids, source_indicators: pd.DataFrame, allowed: dict) -> dict:
    """Source type of every indicator of an index edition.

    Inputs
        metadata_ids        the KPI_ID of the sheet `indicators` of the CALCULATION metadata file (any list; cells are
                            turned into identifiers by norm_id; empty ones are ignored; repeated ones count once)
        source_indicators   first table returned by read_source_metadata, or None when the index edition has no
                            source metadata file
        allowed             dict returned by read_allowed_values
    Output: a dict with three keys
        table       one row per distinct identifier of the calculation metadata, sorted as text; columns KPI_ID,
                    source_type ('' when not set), source_type_evidence ('' when not set)
        not_set     sorted list of the identifiers of the calculation metadata whose source type is not set
        only_in_source_metadata   sorted list of the identifiers that the source metadata file holds and the
                    calculation metadata does not
    Error (ValueError): a source type that is neither empty, nor `unverified`, nor an allowed value, on any row of
    the source metadata file (also a row whose identifier the calculation metadata does not hold). The value and
    the identifier are named. A new source type is added in config/source_field_values.csv, not in the code.
    """
    ids = sorted({norm_id(v) for v in metadata_ids} - {''})
    src = {} if source_indicators is None else {
        r.KPI_ID: (r.source_type, r.source_type_evidence) for r in source_indicators.itertuples()}
    for k, (t, _) in src.items():
        if t not in ('', NOT_SET_WORD) and t not in allowed['source_type']:
            raise ValueError(f'KPI_ID {k}: source_type {t!r} is not an allowed value')
    rows, not_set = [], []
    for k in ids:
        t, ev = src.get(k, ('', ''))
        if t in ('', NOT_SET_WORD):
            t, ev = '', ''
            not_set.append(k)
        rows.append({'KPI_ID': k, 'source_type': t, 'source_type_evidence': ev})
    table = pd.DataFrame(rows, columns=['KPI_ID', 'source_type', 'source_type_evidence'])
    return {'table': table, 'not_set': not_set, 'only_in_source_metadata': sorted(set(src) - set(ids))}


def index_fields(index_label: str, source_index, scope_result, allowed: dict) -> dict:
    """Index-level fields of one index edition.

    Inputs
        index_label     the label of the index edition (vintage_code of the gate file), for example BTI_2026
        source_index    second table returned by read_source_metadata, or None when there is no source metadata file
        scope_result    the dict returned by index_scope of Batch 5 (keys indicators,
                        without_normalization_and_goalposts, scope), or None when the scope is not established
                        (a dict whose scope is 'NOT_ESTABLISHED' is read as None)
        allowed         dict returned by read_allowed_values
    Output: a dict with eight keys (text; counts are whole numbers or ''). Seven of them are the new columns of the
    gate summary; the key scope_batch5 repeats the result of the test of Batch 5.
        score_only      'yes', 'no', or '' when the index edition is not tagged yet
        score_reason    one of the allowed reasons, or ''
        score_scale     text, or ''
        n_indicators    number of indicators (distinct KPI_ID) of the calculation metadata: scope_result['indicators']
        n_score         number of them that are scores taken as they are:
                        scope_result['without_normalization_and_goalposts']
        scope_batch5    scope_result['scope'], or 'NOT_ESTABLISHED'
        scope_in_force  THE FIELD DECIDES: 'OUT_OF_SCOPE' when score_only is yes; 'IN_SCOPE' when score_only is no;
                        scope_batch5 when the index edition is not tagged
        scope_check     'not_tagged' when score_only is ''; 'not_established' when the test of Batch 5 is not
                        established; 'agree' when (score_only yes and the test says OUT_OF_SCOPE) or (score_only no
                        and the test says IN_SCOPE); 'disagree' otherwise. A disagreement is to be reported for
                        review; it stops nothing.
    Errors (ValueError): more than one row of the sheet `Index` carries index_label; score_only or score_reason is
    not an allowed value; the scope is not IN_SCOPE, OUT_OF_SCOPE or NOT_ESTABLISHED; score_only is yes and score_reason is empty; score_only is no or empty and score_reason is filled.
    """
    out = {'score_only': '', 'score_reason': '', 'score_scale': ''}
    if source_index is not None:
        rows = source_index[source_index['index'] == index_label]
        if len(rows) > 1:
            raise ValueError(f'sheet {INDEX_SHEET}: {len(rows)} rows for {index_label}')
        if len(rows) == 1:
            out = {c: rows.iloc[0][c] for c in ('score_only', 'score_reason', 'score_scale')}
    so, reason = out['score_only'], out['score_reason']
    if so == '' and reason == '':
        out['score_scale'] = ''          # not tagged: the three fields are written empty
    if so not in allowed['score_only'] | {''}:
        raise ValueError(f'{index_label}: score_only {so!r} is not an allowed value')
    if reason not in allowed['score_reason'] | {''}:
        raise ValueError(f'{index_label}: score_reason {reason!r} is not an allowed value')
    if so == 'yes' and reason == '':
        raise ValueError(f'{index_label}: score_only is yes and score_reason is empty')
    if so in ('no', '') and reason != '':
        raise ValueError(f'{index_label}: score_reason is filled and score_only is not yes')
    if scope_result is not None and scope_result.get('scope') == 'NOT_ESTABLISHED':
        scope_result = None
    if scope_result is not None and scope_result.get('scope') not in ('IN_SCOPE', 'OUT_OF_SCOPE'):
        raise ValueError(f"{index_label}: scope {scope_result.get('scope')!r} is not a value of Batch 5")
    if scope_result is None:
        out.update(n_indicators='', n_score='', scope_batch5='NOT_ESTABLISHED')
    else:
        out.update(n_indicators=int(scope_result['indicators']),
                   n_score=int(scope_result['without_normalization_and_goalposts']),
                   scope_batch5=scope_result['scope'])
    out['scope_in_force'] = {'yes': 'OUT_OF_SCOPE', 'no': 'IN_SCOPE'}.get(so, out['scope_batch5'])
    if so == '':
        check = 'not_tagged'
    elif scope_result is None:
        check = 'not_established'
    elif (so == 'yes') == (out['scope_batch5'] == 'OUT_OF_SCOPE'):
        check = 'agree'
    else:
        check = 'disagree'
    out['scope_check'] = check
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description='Source type and index-level fields of one source metadata workbook.')
    ap.add_argument('--values', required=True, help='config/source_field_values.csv')
    ap.add_argument('--index', required=True, help='label of the index edition, for example BTI_2026')
    ap.add_argument('workbook', help='source metadata workbook (.xlsx)')
    a = ap.parse_args()
    allowed = read_allowed_values(a.values)
    ind, idx = read_source_metadata(a.workbook)
    f = indicator_fields(ind['KPI_ID'], ind, allowed)
    print(f['table']['source_type'].replace('', '(not set)').value_counts().to_string())
    print({k: v for k, v in index_fields(a.index, idx, None, allowed).items() if k.startswith('score')})


if __name__ == '__main__':
    main()
