"""Compares a Metadata_Automation workbook with the expected table of the same index-edition.
Usage:  python check_outputs.py Metadata_Automation_index_<n>_<date>.xlsx expected_<INDEX>_<YEAR>.csv
It reads the sheet 'Metadata_automated' (columns KPI ID, ISO, year_inferred, A_total, A1_cap_adjusted_match, B_total,
C_data_available_no_match, D_possible_impute, E_no_historical_data) and prints, for the bucket and for the year used,
how many country-KPI records agree and the first records that differ. A and A1 are counted together as A;
the year used is compared on the records that have one (A1 records have none).
Exit code 0 when everything agrees, 1 otherwise."""
import sys
import pandas as pd

def bucket(r):
    if r.get('A1_cap_adjusted_match', 0) == 1 or r.get('A_total', 0) >= 1: return 'A'
    if r.get('B_total', 0) >= 1: return 'B'
    if r.get('D_possible_impute', 0) == 1: return 'D'
    if r.get('E_no_historical_data', 0) == 1: return 'E'
    if r.get('C_data_available_no_match', 0) == 1: return 'C'
    return 'F/G'

def main(workbook, expected):
    out = pd.read_excel(workbook, sheet_name='Metadata_automated')
    out['KPI'] = out['KPI ID'].astype(str).str.strip()
    out['bucket_output'] = out.apply(bucket, axis=1)
    out = out[['KPI', 'ISO', 'bucket_output', 'year_inferred']].rename(columns={'year_inferred': 'year_output'})
    exp = pd.read_csv(expected, dtype={'KPI': str})
    j = exp.merge(out, on=['KPI', 'ISO'], how='outer', indicator=True)
    only_exp = j[j._merge == 'left_only']; only_out = j[(j._merge == 'right_only') & (j.bucket_output != 'F/G')]
    both = j[j._merge == 'both']
    same_bucket = both.bucket == both.bucket_output
    matched = both[both.bucket.isin(['A', 'B']) & both.year_used.notna()]   # A1 records have no year used
    same_year = matched.year_used.astype(float) == pd.to_numeric(matched.year_output, errors='coerce').astype(float)
    print(f'records expected {len(exp)}; in both {len(both)}; expected only {len(only_exp)}; output only {len(only_out)}')
    print(f'bucket: {int(same_bucket.sum())} of {len(both)} agree')
    print(f'year used (records expected in A or B): {int(same_year.sum())} of {len(matched)} agree')
    diff = both[~same_bucket]
    if len(diff):
        print('\nfirst differences of bucket (expected -> output):')
        print(diff[['KPI', 'ISO', 'index_value', 'year_used', 'bucket', 'bucket_output', 'year_output']].head(25).to_string(index=False))
        print('\nby KPI:'); print((diff.bucket + ' -> ' + diff.bucket_output).groupby(diff.KPI).value_counts().to_string())
    ok = len(only_exp) == 0 and len(only_out) == 0 and same_bucket.all() and same_year.all()
    print('\nRESULT:', 'PASS' if ok else 'DIFFERENCES')
    return 0 if ok else 1

if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
