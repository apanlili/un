"""
DQP Batch 3 acceptance checks for metadata_v1.3.py (review evidence; not needed to run the Metadata Automation).
Kept in Changes/Batch_3; run it from the 'Data Quality' folder:

  python Changes/Batch_3/check_batch3.py                 # 1-3; 4 and 5 read the manifest files on G:
  python Changes/Batch_3/check_batch3.py --out "D:/tmp/batch3_check"

1. The six test scripts of the shared package (the full package in Changes/Batch_3, tests/) print PASS.
2. Blocked country, end to end through the real gate (synthetic index 900/2025): a simulator column 'Somalia' with
   no ISO code -> SOM in bundle.blocked_countries, the index-edition runs, SOM is BLOCKED_BY_GATE with the reason
   in the coverage table, no SOM row in the metadata / ISPAR input, no SOM sheet in the country profile.
3. Approved comparison factor, end to end (same synthetic index): KPI 101 is approved x100 -> it matches (bucket A)
   with the factor and not without; the stored historical values are unchanged; KPI 102 (no factor) is the same.
4. FII 2025 KPI 1332 on the manifest files: buckets with and without the factor against
   the package evidence current23_matching_with_without_factors_v1.4.csv (needs the two FII files readable on G:).
5. Gate of the 23 index-editions against Reference Data/DQP Manifest/current23_gate_status_v1.5.csv (needs all files).
Outputs go to --out (default: a temporary folder).
"""
from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parents[2]          # the 'Data Quality' folder (code)
PACKAGE_FULL = Path(__file__).resolve().parent / 'ISPAR_DQP_Batch3_Architecture_v1.5_2026-11-16' / \
    'ISPAR_DQP_Batch3_Architecture_v1.5_2026-11-16'   # the full package as delivered (tests, evidence)
sys.path.insert(0, str(HERE))
from utils import batch3_functions as b3                                  # noqa: E402  (adds batch3/ to sys.path)
from ispar_architecture.core import SharedManifest, ManifestRecord        # noqa: E402
from ispar_architecture.rule_gate import ExecutableRuleSet                # noqa: E402
from ispar_architecture.factory import GovernedInputFactory               # noqa: E402

RESULTS: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = '') -> bool:
    RESULTS.append((name, bool(ok), detail))
    print(f"   {'PASS' if ok else 'FAIL'}  {name}" + (f'  ({detail})' if detail else ''))
    return ok


def load_v13():
    spec = importlib.util.spec_from_file_location('metadata_v13', HERE / 'metadata_v1.3.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def engine_args(v13, out: Path, extra=()):
    """Parsed and resolved arguments of metadata_v1.3.py (as main() does), outputs into `out`."""
    from utils.formatting_functions import load_country_reference
    from datetime import datetime
    parser = v13.build_parser('')
    for a, kw in (('--inputs', dict(default='manifest')), ('--db-diagnostic', dict(action='store_true')),
                  ('--legacy-a1', dict(action='store_true')), ('--uce-csv', dict(type=Path)),
                  ('--suffix', dict(default='')), ('--countries', dict(nargs='+')),
                  ('--country-reference', dict(type=Path)), ('--no-country-reference', dict(action='store_true')),
                  ('--no-iso-fix', dict(dest='fix_iso', action='store_false'))):
        parser.add_argument(a, **kw)
    args = b3.resolve_manifest_args(parser.parse_args(['--out', str(out), *extra]))
    args.countries = None
    ref = args.data_root / 'Reference Data' / v13.COUNTRY_REFERENCE_NAME
    args.country_ref = load_country_reference(ref) if ref.is_file() else None
    args.country_ref_files = [ref] if ref.is_file() else []
    args.uce_csv = args.uce_csv or args.data_root / 'Reference Data' / v13.UCE_BOUNDS_CSV_NAME
    if not args.uce_csv.is_file():
        args.legacy_a1 = True
    args.run_time = datetime.now().astimezone().replace(microsecond=0)
    out.mkdir(parents=True, exist_ok=True)
    return args


def run_manifest(v13, gate, args):
    from utils.run_stamp import make_run_manifest
    m = make_run_manifest(index_id=gate.index_name, edition=gate.vintage_code, version=v13.VERSION,
                          script='metadata_v1.3.py', inputs=[], options={'check': 'check_batch3.py'},
                          run_time=args.run_time)
    return v13.run_index(gate.index_name, None, None, args, m, gate=gate)


# ---------------------------------------------------------------------------
# 1. package tests
# ---------------------------------------------------------------------------
def package_tests():
    print('\n1. Shared package tests (batch3/tests)')
    for t in sorted((PACKAGE_FULL / 'tests').glob('test_*.py')):
        r = subprocess.run([sys.executable, str(t)], cwd=PACKAGE_FULL, capture_output=True, text=True)
        last = (r.stdout.strip().splitlines() or [''])[-1]
        check(f'{t.name}', r.returncode == 0 and 'PASS' in last, last)


# ---------------------------------------------------------------------------
# 2-3. synthetic index through the real gate
# ---------------------------------------------------------------------------
ESCWA = ['DZA', 'BHR', 'COM', 'DJI', 'EGY', 'IRQ', 'JOR', 'KWT', 'LBN', 'LBY', 'MRT', 'MAR', 'OMN', 'PSE', 'QAT',
         'SAU', 'SOM', 'SDN', 'SYR', 'TUN', 'ARE', 'YEM']
OTHERS = ['FRA', 'DEU', 'BRA', 'IND', 'CHN', 'USA', 'ZAF', 'MEX']
NAMES = {'SOM': 'Somalia'}


def synthetic_files(folder: Path):
    """raw (simulator) and historical files of index 900 / 2025 in the layouts of the manifest files."""
    isos = ESCWA + OTHERS
    share = {c: round(0.05 + 0.03 * i, 4) for i, c in enumerate(isos)}          # KPI 101: source 0-1, index 0-100
    level = {c: round(1.5 + 0.25 * i, 4) for i, c in enumerate(isos)}           # KPI 102: same scale
    # simulator: row 1 Country, ISO, KPI IDs; row 2 KPI names; Somalia's ISO cell holds the name, not the code
    sim = [['Country', 'ISO', '101', '102'], [None, None, 'Share of something (%)', 'Level of something']]
    for c in isos:
        sim.append([NAMES.get(c, c), 'Somalia' if c == 'SOM' else c, round(share[c] * 100, 4), level[c]])
    raw = folder / 'TESTRAW900__raw_TEST_2025.xlsx'
    pd.DataFrame(sim).to_excel(raw, header=False, index=False)
    # historical: row 1 ISO codes; row 2 KeyID, Series name, year, country names; one row per KPI and year
    hist = [[None, None, None] + isos, ['KeyID', 'Series name', 'year'] + [NAMES.get(c, c) for c in isos]]
    for y, d in ((2023, 0.01), (2024, 0.0)):
        hist.append(['101', 'Share of something (%)', y] + [round(share[c] - d, 4) for c in isos])
        hist.append(['102', 'Level of something', y] + [round(level[c] + d, 4) for c in isos])
    hfile = folder / 'TESTHIST900__historical_TEST_2025.xlsx'
    pd.DataFrame(hist).to_excel(hfile, header=False, index=False)
    return raw, hfile


class FolderLocator:
    """Test only: the synthetic files are in a folder, named '<ID>__<title>' (production reads G:)."""

    def __init__(self, folder: Path):
        self.folder, self.drive_root = Path(folder), str(folder)

    def path(self, record) -> Path:
        hits = list(self.folder.glob(f'{record.source_id}__*'))
        if not hits:
            raise b3.ManifestFileMissing(record.source_id)
        return hits[0]


def synthetic_factory():
    manifest = SharedManifest([
        ManifestRecord('900', '2025', 'raw_input', 'FILE', 'TESTRAW900', 'raw_TEST_2025.xlsx', 'FROZEN_VALIDATED'),
        ManifestRecord('900', '2025', 'historical_data', 'FILE', 'TESTHIST900', 'historical_TEST_2025.xlsx',
                       'FROZEN_VALIDATED')])
    rule = {'rule_id': 'TEST-900-101-X100', 'status': 'APPROVED', 'index_id': '900', 'edition': '2025',
            'role': 'historical_data', 'key': '101', 'trigger_code': 'SCALE_FACTOR_BETWEEN_FILES',
            'action': 'APPLY_COMPARISON_TRANSFORM_AND_PASS', 'parameter_json': '{"factor": 100, "preserve_raw": true}'}
    return GovernedInputFactory(manifest, None, ExecutableRuleSet([rule]))


def synthetic_checks(v13, out: Path):
    print('\n2-3. Synthetic index 900/2025 through the real gate (blocked country, approved factor)')
    cache = out / 'synthetic_cache'
    cache.mkdir(parents=True, exist_ok=True)
    synthetic_files(cache)
    factory = synthetic_factory()
    ie = {'index_id': '900', 'edition': '2025', 'vintage_code': 'TEST_2025', 'index_name': 'index_900'}
    gate = b3.run_gate(factory, FolderLocator(cache), ie)
    b3.print_gate(gate)
    check('gate runs the index-edition with a country-scoped finding', gate.runnable, gate.status)
    check('SOM is in bundle.blocked_countries', 'SOM' in gate.blocked_countries, str(gate.blocked_countries)[:150])
    check('approved factor returned for KPI 101 only', gate.comparison_factors == {'101': 100.0},
          str(gate.comparison_factors))
    if not gate.runnable:
        return

    args = engine_args(v13, out / 'synthetic_outputs', ['--all-outputs'])
    written = run_manifest(v13, gate, args)
    files = {Path(w).name.split('_2026')[0].split('_index')[0]: Path(w) for w in written}
    meta = pd.read_excel(next(Path(w) for w in written if Path(w).name.startswith('Metadata_Automation')), sheet_name=None)
    cov = meta['Country Profile Coverage'].set_index('ISO')
    check('coverage: SOM is BLOCKED_BY_GATE with the reason', cov.loc['SOM', 'profile_status'] == 'BLOCKED_BY_GATE'
          and isinstance(cov.loc['SOM', 'reason'], str) and len(cov.loc['SOM', 'reason']) > 0,
          str(cov.loc['SOM', 'reason'])[:100])
    check('metadata: no SOM row', 'SOM' not in set(meta['Metadata_automated']['ISO']))
    prof = next(Path(w) for w in written if Path(w).name.startswith('Profile_ESCWA'))
    sheets = pd.ExcelFile(prof).sheet_names
    check('country profile: no SOM / Somalia sheet', not any('SOM' in s or 'Somalia' in s for s in sheets),
          f'{len(sheets)} sheets')
    isp = pd.read_excel(next(Path(w) for w in written if Path(w).name.startswith('Profile_Input_ISPAR')), sheet_name=None)
    check('ISPAR input: no SOM row (outside the coverage table)',
          all('SOM' not in set(df.get('ISO', pd.Series(dtype=str))) for sh, df in isp.items()
              if sh != 'Country Profile Coverage')
          and isp['Country Profile Coverage'].set_index('ISO').loc['SOM', 'profile_status'] == 'BLOCKED_BY_GATE')
    prov = meta['Gate Provenance'].set_index('Field')['Value']
    check('provenance: file IDs, rules applied, factor, blocked country saved',
          prov.get('Input raw_input: Drive file ID') == 'TESTRAW900' and 'TEST-900-101-X100' in prov.get('Executable rules applied', '')
          and '101' in prov.get('Approved comparison factors', '') and 'SOM' in prov.get('Blocked countries', ''))
    check('metadata workbook: Gate Provenance and Run Info are the last two sheets',
          list(meta)[-2:] == ['Gate Provenance', 'Run Info'], ', '.join(list(meta)[-3:]))

    md = meta['Metadata_automated']
    k101 = md[md['KPI ID'].astype(str) == '101']
    check('KPI 101 with the factor: every country matched (A)', bool((k101['A_total'] == 1).all()),
          f"A {int(k101['A_total'].sum())} of {len(k101)}")
    raw_long = meta['Raw Data Long format']
    h101 = raw_long[raw_long['KPI ID'].astype(str) == '101']['data_historical_automated']
    check('stored historical value of KPI 101 unchanged (0-1 scale)', float(h101.max()) < 1.5, f'max {h101.max()}')

    # same bundle, factor not applied: KPI 101 must not match, KPI 102 must not change
    gate.bundle.comparison_factors = {}
    args2 = engine_args(v13, out / 'synthetic_outputs_no_factor', [])
    written2 = run_manifest(v13, gate, args2)
    md2 = pd.read_excel(next(Path(w) for w in written2 if Path(w).name.startswith('Metadata_Automation')),
                        sheet_name='Metadata_automated')
    k101b = md2[md2['KPI ID'].astype(str) == '101']
    check('KPI 101 without the factor: no match', int(k101b['A_total'].sum() + k101b['B_total'].sum()) == 0,
          f"A+B {int(k101b['A_total'].sum() + k101b['B_total'].sum())}")
    cols = ['ISO', 'A_total', 'B_total', 'C_data_available_no_match']
    a = md[md['KPI ID'].astype(str) == '102'][cols].sort_values('ISO').reset_index(drop=True)
    b = md2[md2['KPI ID'].astype(str) == '102'][cols].sort_values('ISO').reset_index(drop=True)
    check('KPI 102 (no factor): identical with and without', a.equals(b))


# ---------------------------------------------------------------------------
# 4. FII 2025 KPI 1332 on the manifest files
# ---------------------------------------------------------------------------
def fii_1332(v13, factory, locator, out: Path):
    print('\n4. FII 2025 KPI 1332 on the manifest files')
    ie = b3.select_index_editions(factory, ['FII_2025'])[0]
    gate = b3.run_gate(factory, locator, ie)
    if gate.status == b3.INPUT_NOT_FOUND:
        print('   SKIPPED: ' + gate.error)
        return
    b3.print_gate(gate)
    check('FII 2025 gate = PASS_APPROVED_RULE (reference)', gate.status == 'PASS_APPROVED_RULE', gate.status)
    check('FII 2025 factor = {1332: 100}', gate.comparison_factors == {'1332': 100.0}, str(gate.comparison_factors))
    if not gate.runnable:
        return
    ref = pd.read_csv(PACKAGE_FULL / 'evidence' / 'current23' / 'current23_matching_with_without_factors_v1.4.csv',
                      dtype={'KPI': str})
    ref = ref[(ref['vintage_code'] == 'FII_2025')].set_index('KPI')
    counts = {}
    for label, factors in (('approved', gate.comparison_factors), ('without', {})):
        gate.bundle.comparison_factors = factors
        args = engine_args(v13, out / f'fii_{label}', [])
        written = run_manifest(v13, gate, args)
        md = pd.read_excel(next(Path(w) for w in written if Path(w).name.startswith('Metadata_Automation')),
                           sheet_name='Metadata_automated')
        md['bucket'] = b3.bucket_of(md)
        counts[label] = md.assign(k=md['KPI ID'].astype(str)).groupby(['k', 'bucket']).size().unstack(fill_value=0)
    gate.bundle.comparison_factors = {'1332': 100.0}
    for label in ('without', 'approved'):
        c = counts[label].loc['1332'] if '1332' in counts[label].index else pd.Series(dtype=int)
        # the reference has no bucket D (Batch 5): D (possible impute, no match) is counted with C
        mine = {'A': int(c.get('A_total', 0)) + int(c.get('A1_cap_adjusted_match', 0)), 'B': int(c.get('B_total', 0)),
                'C': int(c.get('C_data_available_no_match', 0)) + int(c.get('D_possible_impute', 0))}
        r = ref.loc['1332']
        theirs = {'A': int(r[f'A_{label}']) + int(r[f'A1_{label}']) + int(r[f'A2_{label}']),
                  'B': int(r[f'B_{label}']), 'C': int(r[f'C_{label}'])}
        check(f'KPI 1332 matched (A+B) {label} factor = reference', mine['A'] + mine['B'] == theirs['A'] + theirs['B'],
              f"this run {mine['A'] + mine['B']} | reference {theirs['A'] + theirs['B']}")
        check(f'KPI 1332 buckets A / B / C {label} factor = reference', all(mine[k] == theirs[k] for k in theirs),
              f'this run {mine} | reference {theirs}')
    other = [k for k in counts['approved'].index if k != '1332']
    same = counts['approved'].loc[other].equals(counts['without'].reindex(index=other, columns=counts['approved'].columns, fill_value=0))
    check('every other FII KPI unchanged by the factor', same, f'{len(other)} KPIs')


# ---------------------------------------------------------------------------
# 5. gate of the 23 index-editions
# ---------------------------------------------------------------------------
def gate_23(factory, locator, out: Path):
    print('\n5. Gate of the 23 index-editions vs ' + b3.REFERENCE_GATE_CSV)
    status = locator.status()
    if not status['on_G'].all():
        print(f"   SKIPPED: {int((~status['on_G']).sum())} of {len(status)} manifest files not readable on G: "
              f"(python metadata_v1.3.py --list)")
        return
    gates = [b3.run_gate(factory, locator, ie) for ie in b3.index_editions(factory)]
    check_tbl = b3.compare_with_reference(b3.gate_summary(gates), b3.reference_gate_csv(factory), only_run=False)
    b3.print_reference_check(check_tbl)
    check_tbl.to_csv(out / 'gate_23_reference_check.csv', index=False)
    check('gate status, dqp_runs and blocked countries of the 23 = reference', bool(check_tbl['all_same'].all()),
          f"{int(check_tbl['all_same'].sum())} of {len(check_tbl)}")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--drive-root', default='G:/', help='Drive letter of Google Drive for Desktop (default: G:/)')
    p.add_argument('--data-root', type=Path, help='Data folder with Reference Data/DQP Manifest (default: the local data root)')
    p.add_argument('--out', type=Path, help='Output folder for the checks (default: a temporary folder)')
    a = p.parse_args(argv)
    from utils.runner import utf8_console
    utf8_console()
    out = a.out or Path(tempfile.mkdtemp(prefix='batch3_check_'))
    out.mkdir(parents=True, exist_ok=True)
    print(f'Outputs of the checks: {out}\nManifest files read from: {a.drive_root} (by Drive file ID)')
    v13 = load_v13()
    package_tests()
    synthetic_checks(v13, out)
    try:
        from utils.runner import DEFAULT_DATA_ROOT
        factory = b3.get_factory((a.data_root or DEFAULT_DATA_ROOT) / b3.CONFIG_DIRNAME)
        locator = b3.DriveLocator(factory, a.drive_root)
    except FileNotFoundError as exc:
        print(f'\n4-5. SKIPPED: {exc}')
        locator = None
    if locator is not None:
        fii_1332(v13, factory, locator, out)
        gate_23(factory, locator, out)
    n_fail = sum(not ok for _, ok, _ in RESULTS)
    print('\n' + '=' * 60 + f"\n{len(RESULTS) - n_fail} of {len(RESULTS)} checks PASS" + (f', {n_fail} FAIL' if n_fail else ''))
    return 1 if n_fail else 0


if __name__ == '__main__':
    sys.exit(main())
