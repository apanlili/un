"""Test of check_outputs.py (Batch 8). Run from acceptance/:   python test_check_outputs_NA.py
1. A workbook written from expected_TEST_2026.csv must PASS.
2. The same workbook with page_category left empty where NA is expected (TEST 2026, Afghanistan, KPI 9001) must give DIFFERENCES.
Prints TEST PASSED when both hold."""
import subprocess, sys, os, tempfile, pandas as pd
here = os.path.dirname(os.path.abspath(__file__)); exp = os.path.join(here, 'expected_TEST_2026.csv')
e = pd.read_csv(exp, dtype=str, keep_default_na=False)
w = e.rename(columns={'KPI': 'KPI ID', 'year_used': 'year_inferred'})
res = []
with tempfile.TemporaryDirectory() as t:
    for name, frame in [('as expected', w), ('NA left empty', w.assign(page_category=w.page_category.where(~((w.ISO == 'AFG') & (w['KPI ID'] == '9001')), '')))]:
        p = os.path.join(t, 'wb.xlsx'); frame.to_excel(p, sheet_name='Metadata_automated', index=False)
        r = subprocess.run([sys.executable, os.path.join(here, 'check_outputs.py'), p, exp], capture_output=True, text=True)
        verdict = 'PASS' if 'RESULT: PASS' in r.stdout else 'DIFFERENCES'
        print(f'{name}: {verdict}'); res.append(verdict)
assert e[(e.ISO == 'AFG') & (e.KPI == '9001')].page_category.iloc[0] == 'NA'
print('TEST PASSED' if res == ['PASS', 'DIFFERENCES'] else 'TEST FAILED')
