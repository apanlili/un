"""Batch 10 (release 1.0, 14 December 2026): compares a Metadata_Automation workbook with the expected table of the same index edition.
As Batch 9, plus the column of Batch 10, 'source_carried_since' (number, empty where none is expected). As Batch 8, plus the columns of Batch 9: 'carried_forward' and 'later_at_source' (yes or empty), 'carried_since', 'first_year_at_source',
'closest_year_at_source', 'latest_value_at_source' and 'closest_value_at_source' (numbers, values compared to 1e-9). A country the index does not
cover must have no row (it is reported as "output only"; the first 15 such rows are listed). A column absent from the expected table is not compared:
the expected table of TEST 2026 (Batch 8) has none of the columns of Batch 9 and is checked on the columns of Batch 8 only.
Usage:  python check_outputs.py Metadata_Automation_index_<n>_<date>.xlsx expected_<INDEX>_<YEAR>.csv
Reads the sheet 'Metadata_automated', columns 'KPI ID', 'ISO', 'year_inferred' and the new columns of Batch 8:
'match' (identical, truncated, close, cap, none, no index value or not compared), 'page_category' (A, B, C, F, D, G or NA), 'b_reason' (behind, common_old or empty), 'kpi_not_reconciled' and
'kpi_no_series' (yes or empty), 'note_ids' (IDs separated by ';', any order), 'declared' (estimate, calculation_value, not_applicable or empty),
'floor_year', 'recent_from' (not compared for the KPIs not reconciled or without series), 'published_value' (compared to 1e-9), 'year_ref'.
Every country-KPI cell of the raw file is compared, with or without an index value. Both files are read with keep_default_na=False:
every text, including the category NA, is compared as text, and an empty cell must be left empty (not 'nan' or 'None'). Exit code 0 when all agree."""
import sys
import pandas as pd

def norm(x):
    return '' if pd.isna(x) else str(x).strip()

def notes(x):
    return ';'.join(sorted(n for n in norm(x).split(';') if n))

def main(workbook, expected):
    # keep_default_na=False: the category 'NA' (and any other text) is read as text, never as a missing value
    out = pd.read_excel(workbook, sheet_name='Metadata_automated', dtype={'KPI ID': str}, keep_default_na=False)
    out['KPI'] = out['KPI ID'].astype(str).str.strip().str.replace(r'\.0$', '', regex=True)
    exp = pd.read_csv(expected, dtype={'KPI': str}, keep_default_na=False)
    cols = ['match', 'page_category', 'b_reason', 'kpi_not_reconciled', 'kpi_no_series', 'note_ids', 'declared', 'carried_forward', 'later_at_source']
    nums = ['floor_year', 'recent_from', 'published_value', 'year_ref', 'carried_since', 'first_year_at_source', 'closest_year_at_source', 'latest_value_at_source', 'closest_value_at_source', 'source_carried_since']
    skipped = [c for c in cols + nums if c not in exp.columns]
    if skipped: print('not in the expected table, not compared:', skipped)
    cols = [c for c in cols if c in exp.columns]; nums = [c for c in nums if c in exp.columns]
    missing = [c for c in cols + nums + ['year_inferred'] if c not in out.columns]
    if missing:
        print('columns missing in the workbook:', missing); print('RESULT: DIFFERENCES'); return 1
    j = exp.merge(out[['KPI', 'ISO', 'year_inferred'] + cols + nums], on=['KPI', 'ISO'], how='outer', suffixes=('', '_output'), indicator=True)
    both = j[j._merge == 'both']; print(f"records expected {len(exp)}; in both {len(both)}; expected only {(j._merge=='left_only').sum()}; output only {(j._merge=='right_only').sum()}")
    ok = (j._merge == 'both').all()
    for side, label in (('left_only', 'expected only'), ('right_only', 'output only')):
        x = j[j._merge == side]
        if len(x): print(f'{label} (first 15):'); print(x[['ISO', 'KPI']].head(15).to_string(index=False))
    for c in cols:
        f = notes if c == 'note_ids' else norm
        same = both[c].map(f) == both[c + '_output'].map(f)
        print(f'{c}: {int(same.sum())} of {len(both)} agree'); ok &= bool(same.all())
        if not same.all():
            print(both.loc[~same, ['KPI', 'ISO', 'index_value', 'year_used', c, c + '_output']].head(15).to_string(index=False))
    sec5 = both.kpi_no_series.map(norm).eq('yes') | both.kpi_not_reconciled.map(norm).eq('yes')
    for c in nums:
        e = pd.to_numeric(both[c], errors='coerce'); o = pd.to_numeric(both[c + '_output'], errors='coerce')
        same = ((e - o).abs() <= 1e-9 * e.abs().clip(lower=1)) | (e.isna() & o.isna())
        if c == 'recent_from': same |= sec5
        print(f'{c}: {int(same.sum())} of {len(both)} agree'); ok &= bool(same.all())
        if not same.all(): print(both.loc[~same, ['KPI', 'ISO', 'index_value', c, c + '_output']].head(15).to_string(index=False))
    ye = pd.to_numeric(both.year_used, errors='coerce'); yo = pd.to_numeric(both.year_inferred, errors='coerce')
    sy = (ye == yo) | (ye.isna() & yo.isna())
    print(f'year used (every cell; empty where none is expected): {int(sy.sum())} of {len(both)} agree'); ok &= bool(sy.all())
    if not sy.all(): print(both.loc[~sy, ['KPI', 'ISO', 'page_category', 'year_used', 'year_inferred']].head(15).to_string(index=False))
    dup = out.duplicated(['KPI', 'ISO']).sum()
    print(f'(KPI, ISO) written twice in the workbook: {int(dup)}'); ok &= dup == 0
    print('\nRESULT:', 'PASS' if ok else 'DIFFERENCES'); return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
