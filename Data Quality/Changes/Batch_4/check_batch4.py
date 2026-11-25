"""Batch 4 checks that check_outputs.py does not make (SPECIFICATION.md section 5).

Usage:  python check_batch4.py <folder with the Metadata_Automation_index_<n>_<date>.xlsx outputs> [<date>]

Per index-edition of acceptance/expected_inputs.csv, against acceptance/expected_<INDEX>_<YEAR>.csv:
  match            identical / close / cap / none            (column match_type)
  decimals         decimals_index, decimals_historical        (matched records)
  later value      later_value_in_source                      (matched records)
  a_years_from     per record, and the year statistics of the 'KPI Data Summary' sheet
                   (most_common_year, most_common_year_pct, second_year, second_year_pct, a_years_from)
  D definition     share_years_filled (years / kpi_years) against v1.3 nonnull_pct (years / rows of the file)
  inputs           Run Info: Drive ID and SHA-256 of both files; counts of countries, KPIs, values, years
Then the 44 rows of acceptance/edge_cases.csv. Exit code 0 when everything agrees, 1 otherwise."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ACC = Path(__file__).parent / 'DQP_Batch4_v1.2_2026-11-19' / 'acceptance'
NAMES = {'9': 'EGDI', '1027': 'HDI', '1032': 'SDI', '1050': 'GHI'}


def _workbook(folder: Path, index_id: str, date: str | None) -> Path:
    pat = f'Metadata_Automation_index_{index_id}_{date or "*"}*.xlsx'
    hits = sorted(folder.glob(pat), key=lambda p: p.stat().st_mtime)
    if not hits:
        raise FileNotFoundError(f'{folder / pat}')
    return hits[-1]


def _eq(a: pd.Series, b: pd.Series) -> pd.Series:
    """Equal, or both empty (numbers compared as floats)."""
    a, b = pd.to_numeric(a, errors='coerce'), pd.to_numeric(b, errors='coerce')
    return (a.isna() & b.isna()) | (np.isclose(a.fillna(-1e18), b.fillna(-1e18)) & a.notna() & b.notna())


def check_edition(row, folder, date) -> tuple[bool, pd.DataFrame]:
    index_id, edition = str(row.index_id), str(row.edition)
    wb = _workbook(folder, index_id, date)
    print(f'\n=== {NAMES.get(index_id, index_id)} {edition}: {wb.name}')
    out = pd.read_excel(wb, sheet_name='Metadata_automated')
    out['KPI'] = out['KPI ID'].astype(str).str.strip()
    exp = pd.read_csv(ACC / f'expected_{NAMES[index_id]}_{edition}.csv', dtype={'KPI': str})
    j = exp.merge(out, on=['KPI', 'ISO'], how='left', validate='1:1', suffixes=('', '_out'))
    matched = j['match'].isin(['identical', 'close'])
    later_out = j['later_value_in_source_out'].map({True: 1.0, False: 0.0, 'True': 1.0, 'False': 0.0})
    checks = {
        'match': j['match'] == j['match_type'],
        'decimals_index': ~matched | _eq(j['decimals_index'], j['decimals_index_out']),
        'decimals_historical': ~matched | _eq(j['decimals_historical'], j['decimals_historical_out']),
        'later_value_in_source': ~matched | _eq(j['later_value_in_source'], later_out),
        'a_years_from (record)': ~matched | _eq(j['a_years_from'], j['a_years_from_out']),
    }
    ok = True
    for name, s in checks.items():
        bad = int((~s.fillna(False)).sum())
        ok &= bad == 0
        print(f'  {name:<26} {len(s) - bad} of {len(s)} agree')
        if bad:
            print(j.loc[~s.fillna(False), ['KPI', 'ISO', 'index_value', 'match', 'match_type', 'year_used']]
                  .head(10).to_string(index=False))

    # Year statistics per KPI ('KPI Data Summary')
    kd = pd.read_excel(wb, sheet_name='KPI Data Summary')
    kd['KPI'] = kd['KPI ID'].astype(str).str.strip()
    ek = exp[matched].drop_duplicates('KPI')[['KPI', 'most_frequent_year', 'share_most_frequent', 'second_year',
                                               'share_second', 'a_years_from']]
    k = ek.merge(kd, on='KPI', how='left', suffixes=('', '_out'))
    pairs = [('most_frequent_year', 'most_common_year'), ('share_most_frequent', 'most_common_year_pct'),
             ('second_year', 'second_year_out'), ('share_second', 'second_year_pct'),
             ('a_years_from', 'a_years_from_out')]
    bad = sum(int((~_eq(k[e], k[o])).sum()) for e, o in pairs)
    ok &= bad == 0
    print(f'  {"year statistics (KPI)":<26} {len(k)} KPIs, {bad} differences')

    # D definition: expected share = years with a value / kpi_years; v1.3 nonnull_pct = years / rows of the file
    d_exp = exp['bucket'] == 'D'
    d_out = j['D_possible_impute'] == 1
    differ = j[['share_years_filled', 'nonnull_pct']].notna().all(axis=1) & \
             ~np.isclose(j['share_years_filled'], j['nonnull_pct'], atol=0.01)
    flips = (j['years_with_value'] <= 5) & ((j['share_years_filled'] < 50) != (j['nonnull_pct'] < 50)) & \
            ~j['match'].isin(['identical', 'close', 'cap'])
    print(f'  {"D definition":<26} D expected {int(d_exp.sum())}, output {int(d_out.sum())}; '
          f'share differs from nonnull_pct on {int(differ.sum())} records, would change C/D on {int(flips.sum())}')
    ok &= int((d_exp != d_out).sum()) == 0

    # Inputs: Run Info and counts
    ri = pd.read_excel(wb, sheet_name='Run Info').set_index('Field')['Value'].astype(str)
    got = {'raw_drive_id': ri.get('Simulator file - Drive ID'), 'raw_sha256': ri.get('Simulator file - SHA-256'),
           'historical_drive_id': ri.get('Historical file - Drive ID'),
           'historical_sha256': ri.get('Historical file - SHA-256')}
    hist = pd.read_excel(wb, sheet_name='Raw Data Long format')
    hv = hist[hist['data_historical_automated'].notna()]
    got.update({'countries_in_raw': out['ISO'].nunique(), 'kpis_in_raw': out['KPI'].nunique(),
                'index_values': int(out['data_report'].notna().sum()), 'historical_values': len(hv),
                'countries_in_historical': hist['ISO'].nunique(), 'kpis_in_historical': hist['KPI ID'].nunique(),
                'first_year': int(hv['year_historical_automated'].min()),
                'last_year': int(hv['year_historical_automated'].max())})
    diffs = {c: (getattr(row, c), v) for c, v in got.items() if str(getattr(row, c)) != str(v)}
    ok &= not diffs
    print(f'  {"inputs":<26} ' + ('all agree' if not diffs else f'differences (expected, output): {diffs}'))
    print('  RESULT:', 'PASS' if ok else 'DIFFERENCES')
    j['index_id'] = int(index_id)
    return ok, j


def main(folder, date=None):
    folder = Path(folder)
    inputs = pd.read_csv(ACC / 'expected_inputs.csv', dtype={'index_id': str, 'edition': str})
    ok, joined = True, []
    for row in inputs.itertuples():
        o, j = check_edition(row, folder, date)
        ok &= o
        joined.append(j)
    allj = pd.concat(joined, ignore_index=True)

    edge = pd.read_csv(ACC / 'edge_cases.csv', dtype={'KPI': str})
    e = edge.merge(allj[['index_id', 'KPI', 'ISO', 'match_type', 'year_inferred', 'A_total', 'B_total',
                         'A1_cap_adjusted_match', 'C_data_available_no_match', 'D_possible_impute',
                         'E_no_historical_data']], on=['index_id', 'KPI', 'ISO'], how='left')
    e['bucket_out'] = np.select([(e['A_total'] >= 1) | (e['A1_cap_adjusted_match'] == 1), e['B_total'] >= 1,
                                 e['D_possible_impute'] == 1, e['E_no_historical_data'] == 1,
                                 e['C_data_available_no_match'] == 1], list('ABDEC'), 'F/G')
    good = (e['bucket'] == e['bucket_out']) & (e['match'] == e['match_type']) & _eq(e['year_used'], e['year_inferred']).where(
        e['match'].isin(['identical', 'close']), True)
    print(f'\n=== edge cases: {int(good.sum())} of {len(e)} rows agree (bucket, match, year used)')
    if not good.all():
        print(e.loc[~good, ['case', 'KPI', 'ISO', 'bucket', 'bucket_out', 'match', 'match_type', 'year_used',
                            'year_inferred']].to_string(index=False))
    ok &= bool(good.all())
    print('\nRESULT:', 'PASS' if ok else 'DIFFERENCES')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(*sys.argv[1:3]))
