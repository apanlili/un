"""
DQP Batch 3 functions (used by metadata_v1.3.py and 'Metadata Automation v1.3.ipynb'; kept apart from the
Batch 1/2 utils, which v1.2 and the archived versions use unchanged).

The shared ISPAR/DQP architecture decides which files the DQP reads and whether an index-edition may run. This
module only connects it to the existing DQP engine:

    shared manifest (<data-root>/Reference Data/DQP Manifest/current23_manifest.csv: one raw and one historical file
    per index-edition, by Drive file ID)
      -> each file read on G: (Google Drive for Desktop), found by its Drive file ID
      -> prepare_checked(): universal pre-check + approved rules -> ValidatedInputBundle with a gate status
      -> PASS / PASS_APPROVED_RULE: the existing DQP runs on bundle.simulator_data / bundle.historical_data
         REVIEW / HOLD: that index-edition does not run; the others continue

Reading the files
-----------------
Production reads only the files named by the manifest, where they are on Drive: each Drive file ID is looked up in
the local database of Google Drive for Desktop and read on G: (DriveLocator). No copies, no folder search, no
'newest file' logic, no index_<id>.xlsx copies. A folder shared with you appears on G: once it is added to My Drive as
a shortcut; `python metadata_v1.3.py --list` shows which files are readable and which folders to add.

Engine tables
-------------
The pre-check reads the files with the package readers (simulator_long, historical_long). The engine tables are
built from the same reader / grid normalisation, with the package's country-code reconciliation and approved
numeric-shorthand rule, then put in the columns the DQP engine uses:
    simulator_data            Country, ISO, Series Name, KPI ID, data_report
    historical_kpi_data_long  KPI ID, Series Name, year_historical_automated, ISO, data_historical_automated
The historical table keeps empty cells (as the Excel path of v1.2 did): total_rows / nonnull_pct, and so bucket D,
count them. No cleaning rule is re-implemented here.

Where things are
----------------
utils/batch3_package/                   the code of the shared package that the DQP runs (dqp_precheck,
                                        ispar_architecture, ispar_reference) and the country-code snapshots it reads
                                        (reference/); copied unchanged from
                                        Changes/Batch_3/ISPAR_DQP_Batch3_Architecture_v1.5_2026-11-16 (the full
                                        package, with its tests and evidence, stays there)
<data-root>/Reference Data/DQP Manifest/ the manifest and the approved rules of the package (data, replaced when a new
                                        package arrives): current23_manifest.csv, compiled_rules.csv,
                                        executable_rule_projection.csv, approved_provisional_kpi_ids.csv, and
                                        current23_gate_status_v1.5.csv (vintage codes such as FII_2025, and the
                                        reference gate status of the 23 index-editions)
"""
from __future__ import annotations

import json
import re
import shutil
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

PACKAGE_DIR = Path(__file__).resolve().parent / 'batch3_package'
if str(PACKAGE_DIR) not in sys.path:
    sys.path.append(str(PACKAGE_DIR))    # at the end: never shadows another module

from ispar_architecture.factory import GovernedInputFactory                       # noqa: E402
from ispar_architecture.precheck_bridge import prepare_checked, _comparison_copy  # noqa: E402
from ispar_architecture.engine_adapters import prepare_dqp_engine_request         # noqa: E402
from ispar_architecture.core import sha256_file                                   # noqa: E402
from dqp_precheck.readers import read_simulator, read_historical, normalise_historical_grid  # noqa: E402
from dqp_precheck.checks import reconcile_codes, duplicate_countries, _Log        # noqa: E402
from ispar_reference import CountryCodes                                          # noqa: E402

ARCHITECTURE_VERSION = 'ISPAR_DQP_Batch3_Architecture_v1.5_2026-11-16'
CONFIG_DIRNAME = Path('Reference Data') / 'DQP Manifest'      # under the data root (local or the shared Drive)
MANIFEST_CSV = 'current23_manifest.csv'
COMPILED_RULES_CSV = 'compiled_rules.csv'
EXECUTABLE_RULES_CSV = 'executable_rule_projection.csv'
REFERENCE_GATE_CSV = 'current23_gate_status_v1.5.csv'
CONFIG_FILES = (MANIFEST_CSV, COMPILED_RULES_CSV, EXECUTABLE_RULES_CSV, 'approved_provisional_kpi_ids.csv',
                REFERENCE_GATE_CSV)

AUTHORITATIVE = {'FROZEN_VALIDATED', 'CLEAN', 'CHECKED_WITH_OPEN_QUESTIONS'}
FILE_ROLES = ('raw_input', 'historical_data', 'source_questions')
RUNNABLE = {'PASS', 'PASS_APPROVED_RULE', 'NOT_APPLICABLE'}
INPUT_NOT_FOUND = 'INPUT_NOT_FOUND'            # local status: a manifest file cannot be read on G: (not a gate status)
BLOCKED_BY_GATE = 'BLOCKED_BY_GATE'

GATE_SHEET = 'Gate by index-edition'
PROVENANCE_SHEET = 'Gate Provenance'

# as in format_historical_kpi_data (v1.2), so series names stay the same
SERIES_NAME_REPLACEMENTS = {'Mean years of schooling': 'Mean Year of Schooling',
                            'Expected years of schooling': 'Expected Year of Schooling'}


# ---------------------------------------------------------------------------
# Factory, index-editions, names
# ---------------------------------------------------------------------------
def get_factory(config_dir: str | Path) -> GovernedInputFactory:
    """Shared manifest + compiled decisions + executable rules, from config_dir
    (<data-root>/Reference Data/DQP Manifest). factory.config_dir is that folder."""
    config_dir = Path(config_dir)
    missing = [f for f in CONFIG_FILES if not (config_dir / f).is_file()]
    if missing:
        raise FileNotFoundError(f'DQP manifest files not found in {config_dir}: {missing}')
    return GovernedInputFactory.from_files(config_dir / MANIFEST_CSV, config_dir / COMPILED_RULES_CSV,
                                           config_dir / EXECUTABLE_RULES_CSV)


def reference_gate_csv(factory) -> Path:
    """The package's gate status of the 23 index-editions, next to the manifest."""
    return Path(factory.config_dir) / REFERENCE_GATE_CSV


def _vintage_codes(factory) -> dict[tuple[str, str], str]:
    ref = pd.read_csv(reference_gate_csv(factory), dtype=str)
    return {(r.index_id, r.edition): r.vintage_code for r in ref.itertuples()}


def index_editions(factory: GovernedInputFactory) -> list[dict[str, str]]:
    """One row per index-edition of the manifest, in manifest order:
    index_id, edition, vintage_code (e.g. FII_2025), index_name (index_<id>, or index_<id>_<edition> when the
    manifest has several editions of the index)."""
    pairs = []
    for r in factory.manifest.records:
        if r.role in ('raw_input', 'historical_data') and (r.index_id, r.edition) not in pairs:
            pairs.append((r.index_id, r.edition))
    n_ed = pd.Series([i for i, _ in pairs]).value_counts().to_dict() if pairs else {}
    codes = _vintage_codes(factory)
    return [{'index_id': i, 'edition': e, 'vintage_code': codes.get((i, e), f'{i}_{e}'),
             'index_name': f'index_{i}' if n_ed[i] == 1 else f'index_{i}_{e}'} for i, e in pairs]


def select_index_editions(factory, wanted=None) -> list[dict[str, str]]:
    """Filter by index name (index_1024), index ID (1024), vintage code (FII_2025) or 1024/2025."""
    rows = index_editions(factory)
    if not wanted:
        return rows
    out, unknown = [], []
    for w in wanted:
        w = str(w).strip()
        hit = [r for r in rows if w in (r['index_name'], r['index_id'], r['vintage_code'],
                                         f"{r['index_id']}/{r['edition']}", f"index_{r['index_id']}")]
        if not hit:
            unknown.append(w)
        out += [r for r in hit if r not in out]
    if unknown:
        raise KeyError(f"not in the manifest: {unknown}. Known: {', '.join(r['vintage_code'] for r in rows)}")
    return out


def view_url(source_id: str) -> str:
    return f'https://drive.google.com/file/d/{source_id}/view'


# ---------------------------------------------------------------------------
# Manifest files on G: (Google Drive for Desktop), found by Drive file ID
# ---------------------------------------------------------------------------
DRIVEFS_DIR = Path.home() / 'AppData' / 'Local' / 'Google' / 'DriveFS'


class ManifestFileMissing(FileNotFoundError):
    """A file named by the manifest cannot be read on G:."""


def _file_records(factory):
    return [r for r in factory.manifest.records
            if r.source_type == 'FILE' and r.role in FILE_ROLES and r.authority_status in AUTHORITATIVE]


def drivefs_locate(file_ids, drive_root: str = 'G:/') -> dict[str, dict]:
    """Where Google Drive for Desktop shows each Drive file ID on G:, from its local metadata database (read from a
    temporary copy; nothing in DriveFS is changed). Paths are built from the ID's own parent folders, never from a
    name search. Returns {id: {'path': Path or None, 'size': bytes per Drive, 'drive_path': folder path, 'reason'}}.

    A folder reached through a shortcut is shown at G:/.shortcut-targets-by-id/<folder id>/<folder>/...; a folder
    shared with you but not added to My Drive is not on G: ('add a shortcut')."""
    import sqlite3
    import tempfile
    dbs = sorted(DRIVEFS_DIR.glob('*/metadata_sqlite_db'))
    if not dbs:
        raise FileNotFoundError(f'Google Drive for Desktop metadata not found under {DRIVEFS_DIR}: '
                                f'install Google Drive for Desktop and sign in')
    items, parents, shortcut_targets = {}, {}, set()
    with tempfile.TemporaryDirectory() as tmp:
        for k, db in enumerate(dbs):                     # one database per signed-in account
            for f in db.parent.glob('metadata_sqlite_db*'):
                if f.is_file():
                    shutil.copy2(f, Path(tmp) / f'{k}_{f.name}')
            con = sqlite3.connect(Path(tmp) / f'{k}_metadata_sqlite_db')
            try:
                for sid, fid, title, size in con.execute(
                        'select stable_id, id, local_title, file_size from items where is_tombstone = 0 and trashed = 0'):
                    items[(k, sid)] = (fid, title, size)
                for c, p in con.execute('select item_stable_id, parent_stable_id from stable_parents'):
                    parents.setdefault((k, c), []).append((k, p))
                shortcut_targets |= {(k, t) for (t,) in con.execute('select target_stable_id from shortcut_details')}
            finally:
                con.close()
    by_id = {}
    for key, (fid, title, size) in items.items():
        by_id.setdefault(fid, key)
    root = Path(drive_root)

    def candidates(key, below=()):
        """Every path at which the item is shown on G:."""
        fid, title, _ = items[key]
        here = (title,) + below
        out = []
        if key in shortcut_targets:
            out.append(root / '.shortcut-targets-by-id' / fid / Path(*here))
        ps = [p for p in parents.get(key, []) if p in items]
        if not ps and title == 'My Drive':
            out.append(root / Path(*here))
        for p in ps:
            out += candidates(p, here)
        return out

    def drive_folder_path(key, seen=()):
        """Drive folder path of the item (first parent at each level), for messages."""
        ps = [p for p in parents.get(key, []) if p in items and p not in seen]
        title = items[key][1]
        return f'{drive_folder_path(ps[0], seen + (key,))}/{title}' if ps else title

    found = {}
    for fid in file_ids:
        key = by_id.get(fid)
        if key is None:
            found[fid] = {'path': None, 'size': None, 'drive_path': '',
                          'reason': 'not shared with this Google account (ID unknown to Drive for Desktop)'}
            continue
        size = items[key][2]
        hit = next((p for p in candidates(key) if p.is_file() and (size is None or p.stat().st_size == size)), None)
        found[fid] = {'path': hit, 'size': size, 'drive_path': drive_folder_path(key),
                      'reason': '' if hit else 'its folder is not on G: (add the folder to My Drive as a shortcut)'}
    return found


class DriveLocator:
    """Drive file ID -> the file on G:, for every file of the manifest. Built once per run (one read of the Drive for
    Desktop database); the files are read where they are on Drive - no copies."""

    def __init__(self, factory, drive_root: str = 'G:/'):
        self.drive_root = drive_root
        self.config_dir = Path(factory.config_dir)
        self.records = _file_records(factory)
        self.where = drivefs_locate([r.source_id for r in self.records], drive_root)

    def path(self, record) -> Path:
        w = self.where.get(record.source_id) or drivefs_locate([record.source_id], self.drive_root)[record.source_id]
        if w['path'] is None:
            folder = f" (Drive folder: {w['drive_path'].rsplit('/', 1)[0]})" if '/' in w['drive_path'] else ''
            raise ManifestFileMissing(
                f"{record.index_id}/{record.edition} {record.role}: '{record.title}' (Drive ID {record.source_id}) "
                f"cannot be read on G: - {w['reason']}{folder}. {view_url(record.source_id)}")
        return w['path']

    def status(self) -> pd.DataFrame:
        """Every file the manifest names and whether it can be read on G:."""
        rows = []
        for r in self.records:
            w = self.where[r.source_id]
            rows.append({'index_id': r.index_id, 'edition': r.edition, 'role': r.role, 'source_id': r.source_id,
                         'title': r.title, 'authority_status': r.authority_status, 'source_as_of': r.source_as_of,
                         'on_G': w['path'] is not None, 'path_on_G': str(w['path'] or ''),
                         'drive_folder': w['drive_path'].rsplit('/', 1)[0] if '/' in w['drive_path'] else '',
                         'reason': w['reason'], 'drive_link': view_url(r.source_id)})
        return pd.DataFrame(rows)


def print_file_status(locator: DriveLocator) -> pd.DataFrame:
    st = locator.status()
    for r in st.itertuples():
        print(f"{r.index_id:>5}/{r.edition}  {r.role:<16} {'on G:  ' if r.on_G else 'MISSING'}  {r.title:<45} "
              f"{'' if r.on_G else r.reason}")
    missing = st[~st['on_G']]
    if len(missing):
        folders = sorted({f for f in missing['drive_folder'] if f})
        if folders:
            print('\nDrive folders to add to My Drive as a shortcut:')
            for f in folders:
                print(f'   {f}')
        no_access = missing[missing['drive_folder'] == '']
        for r in no_access.itertuples():
            print(f'Not shared with this account: {r.title}  {r.drive_link}')
    print(f"\n{int(st['on_G'].sum())} of {len(st)} manifest files readable on G:")
    return st


# ---------------------------------------------------------------------------
# Engine tables (package readers + package code reconciliation, engine column names)
# ---------------------------------------------------------------------------
_COUNTRY_CODES: CountryCodes | None = None


def country_codes() -> CountryCodes:
    global _COUNTRY_CODES
    if _COUNTRY_CODES is None:
        _COUNTRY_CODES = CountryCodes.from_reference()
    return _COUNTRY_CODES


def _blank(x) -> bool:
    return x is None or (isinstance(x, float) and pd.isna(x)) or str(x).strip() == ''


def _kpi_id(s: pd.Series) -> pd.Series:
    return s.astype(str).str.strip().str.replace(r'\.0+$', '', regex=True)


def _canonical_iso(df: pd.DataFrame, which: str, index_id: str) -> pd.Series:
    """Canonical ISO for every row (None = not a country / no approved code), with the package reconciliation
    (aliases, old codes, approved index-scoped names such as WPF 2026 Liechtenstein -> LIE)."""
    has_name = 'Country' in df.columns
    keys = df[['ISO'] + (['Country'] if has_name else [])].astype(object).drop_duplicates().reset_index(drop=True)
    # reconcile_codes returns only the rows it keeps (same index); the others have no code (None)
    rec = reconcile_codes(keys.assign(KPI=''), which, country_codes(), index_id, _Log())
    new = rec['ISO'].reindex(keys.index)
    mapping = {(str(a), str(b) if has_name else ''): (None if pd.isna(iso) else iso)
               for a, b, iso in zip(keys['ISO'], keys['Country'] if has_name else [''] * len(keys), new)}
    return pd.Series([mapping.get((str(a), str(b) if has_name else '')) for a, b in
                      zip(df['ISO'], df['Country'] if has_name else [''] * len(df))], index=df.index, dtype=object)


def engine_simulator(sim_long: pd.DataFrame, index_id: str, edition: str, executable_rules) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(simulator_data, kpi_key) for the engine, from read_simulator's long table."""
    s, _ = _comparison_copy(sim_long, 'v', 'raw_input', str(index_id), str(edition), executable_rules)
    s = s.copy()
    s['ISO'] = _canonical_iso(s, 'simulator', str(index_id))
    s = s[s['ISO'].notna()]
    # one code written for two entities (WPF 2026: CYP for Cyprus and Northern Cyprus): approved name mapping
    # re-codes (XNC), otherwise the rows are set aside - as in dqp_precheck.checks.run
    s = duplicate_countries(s, country_codes(), _Log(), str(index_id))
    out = pd.DataFrame({'Country': s['Country'].values,
                        'ISO': s['ISO'].values,
                        'Series Name': s['KPI name'].astype(str).str.strip().values,
                        'KPI ID': _kpi_id(s['KPI']).values,
                        'data_report': pd.to_numeric(s['v'], errors='coerce').values})
    kpi_key = out[['KPI ID', 'Series Name']].drop_duplicates('KPI ID').reset_index(drop=True)
    return out.reset_index(drop=True), kpi_key


def engine_historical(path: str | Path, index_id: str, edition: str, executable_rules) -> pd.DataFrame:
    """historical_kpi_data_long for the engine: the package's grid normalisation (layout, header rows, category
    suffix), every cell kept (empty cells included), package code reconciliation, approved shorthand parsed."""
    raw = pd.read_excel(path, header=None, dtype=object)
    g, _ = normalise_historical_grid(raw)
    nid = 3 if str(g.iat[1, 1]).strip() == 'Series name' else 2
    isos = g.iloc[0].tolist()
    body = g.iloc[2:].reset_index(drop=True)
    frames = []
    for j in range(nid, g.shape[1]):
        iso = isos[j] if not _blank(isos[j]) else g.iat[1, j]    # no code above: the name stands in (as read_historical)
        if _blank(iso):
            continue
        frames.append(pd.DataFrame({'ISO': iso, 'KPI': body[0],
                                    'KPI name': body[1] if nid == 3 else None,
                                    'year': body[nid - 1], 'h': body[j]}))
    if not frames:
        return pd.DataFrame(columns=['KPI ID', 'Series Name', 'year_historical_automated', 'ISO',
                                     'data_historical_automated'])
    h = pd.concat(frames, ignore_index=True)
    h['year'] = pd.to_numeric(h['year'], errors='coerce')
    h = h[h['year'].notna() & h['KPI'].map(lambda k: not _blank(k))]
    h, _ = _comparison_copy(h, 'h', 'historical_data', str(index_id), str(edition), executable_rules)
    h = h.copy()
    h['ISO'] = _canonical_iso(h, 'historical', str(index_id))
    h = h[h['ISO'].notna()]
    out = pd.DataFrame({
        'KPI ID': _kpi_id(h['KPI']).values,
        'Series Name': h['KPI name'].astype(str).str.strip().replace(SERIES_NAME_REPLACEMENTS).values,
        'year_historical_automated': pd.to_numeric(h['year'], errors='coerce').astype('Int64').values,
        'ISO': h['ISO'].values,
        'data_historical_automated': pd.to_numeric(h['h'], errors='coerce').astype('Float64').values,
    })
    return out.reset_index(drop=True)


def make_loader(locator, factory, index_id: str, edition: str, sink: dict):
    """file_loader for prepare_checked: reads ONLY the files named by the manifest records it receives."""
    def load_manifest_selected_inputs(records):
        paths = {role: locator.path(rec) for role, rec in records.items()}
        sink['paths'], sink['records'] = paths, records
        notes: list[str] = []
        simulator_long = read_simulator(paths['raw_input'])
        historical_long = read_historical(paths['historical_data'], notes=notes)
        simulator_data, kpi_key = engine_simulator(simulator_long, index_id, edition, factory.executable_rules)
        historical_data = engine_historical(paths['historical_data'], index_id, edition, factory.executable_rules)
        sink['kpi_key'] = kpi_key
        out = {'simulator_long': simulator_long, 'historical_long': historical_long, 'reader_notes': notes,
               'simulator_data': simulator_data, 'historical_data': historical_data, 'metadata': None,
               'kpi_list': kpi_key['KPI ID'].tolist()}
        if 'source_questions' in records:      # v1.5 (WBL 2.0): the pre-check compares through this file
            out['comparison_long'] = read_simulator(paths['source_questions'])
        return out
    return load_manifest_selected_inputs


# ---------------------------------------------------------------------------
# Gate
# ---------------------------------------------------------------------------
@dataclass
class GateResult:
    index_id: str
    edition: str
    vintage_code: str
    index_name: str
    status: str                       # gate status, or INPUT_NOT_FOUND
    bundle: Any = None
    precheck: Any = None
    paths: dict = field(default_factory=dict)
    kpi_key: Any = None
    error: str = ''

    @property
    def runnable(self) -> bool:
        return self.status in RUNNABLE

    @property
    def comparison_factors(self) -> dict:
        return dict((self.bundle.comparison_factors or {}) if self.bundle is not None else {})

    @property
    def blocked_countries(self) -> dict:
        return dict((self.bundle.blocked_countries or {}) if self.bundle is not None else {})


def run_gate(factory, locator, ie: dict[str, str]) -> GateResult:
    """prepare_checked for one index-edition (ie = a row of index_editions)."""
    sink: dict = {}
    base = dict(index_id=ie['index_id'], edition=ie['edition'], vintage_code=ie['vintage_code'],
                index_name=ie['index_name'])
    try:
        bundle, pre = prepare_checked(factory, ie['index_id'], ie['edition'],
                                      make_loader(locator, factory, ie['index_id'], ie['edition'], sink))
    except ManifestFileMissing as exc:
        return GateResult(status=INPUT_NOT_FOUND, error=str(exc), **base)
    request = prepare_dqp_engine_request(bundle)          # 'BLOCKED' exactly when the gate is REVIEW / HOLD
    assert (request['status'] == 'BLOCKED') == (bundle.gate_status not in RUNNABLE), request['status']
    return GateResult(status=bundle.gate_status, bundle=bundle, precheck=pre, paths=sink.get('paths', {}),
                      kpi_key=sink.get('kpi_key'), **base)


def blocking_findings(gr: GateResult) -> list:
    return [f for f in (gr.bundle.findings or []) if f.status in ('REVIEW', 'HOLD')] if gr.bundle else []


def print_gate(gr: GateResult) -> None:
    print('=' * 60)
    print(f"BATCH 3 GATE: {gr.vintage_code} ({gr.index_name})  ->  {gr.status}")
    print('=' * 60)
    if gr.status == INPUT_NOT_FOUND:
        print('   ' + gr.error)
        return
    for role, p in gr.paths.items():
        print(f'   {role:<16} {p.name}')
    if gr.runnable:
        if gr.comparison_factors:
            print(f'   Approved comparison factors: {gr.comparison_factors}')
        if gr.blocked_countries:
            print(f'   Blocked countries ({BLOCKED_BY_GATE}): {", ".join(sorted(gr.blocked_countries))}')
        missing = (gr.bundle.provenance or {}).get('kpis_missing_from_historical_file') or []
        if missing:
            print(f'   KPIs with no historical series (reported, not blocking): {", ".join(missing)}')
        print('   ✅ The DQP runs for this index-edition.')
    else:
        fs = blocking_findings(gr)
        print(f'   ⛔ Not run: {len(fs)} open finding(s)')
        for f in fs[:8]:
            print(f'      {f.status:<6} {f.code}{":" + str(f.key) if f.key else ""}  {str(f.message)[:110]}')
        if len(fs) > 8:
            print(f'      ... {len(fs) - 8} more (Gate Findings)')


# ---------------------------------------------------------------------------
# Gate summary (same columns as the 'Gate by index-edition' sheet) and reference check
# ---------------------------------------------------------------------------
def _open_findings_text(gr: GateResult) -> str:
    if gr.bundle is None:
        return ''
    out = []
    for f in gr.bundle.findings or []:
        if f.status in ('REVIEW', 'HOLD') and not f.country:
            t = f'{f.code}:{f.key}' if f.key else f.code
            if t not in out:
                out.append(t)
    return ' | '.join(sorted(out))


def gate_summary_row(gr: GateResult) -> dict:
    prov = (gr.bundle.provenance or {}) if gr.bundle is not None else {}
    ids = {i.get('role'): i.get('source_id', '') for i in prov.get('inputs', [])} if gr.runnable else {}
    sim = gr.bundle.simulator_data if gr.bundle is not None else None
    oq = prov.get('open_questions') or {}
    return {
        'vintage_code': gr.vintage_code, 'index_id': gr.index_id, 'edition': gr.edition,
        'gate': gr.status, 'dqp_runs': 'yes' if gr.runnable else 'no',
        'blocked_countries': ' '.join(sorted(gr.blocked_countries)),
        'blocked_country_reasons': ' || '.join(f'{k}: {"; ".join(v)}' for k, v in sorted(gr.blocked_countries.items())),
        'open_findings': _open_findings_text(gr),
        'inputs_with_open_questions': ' '.join(sorted(oq)),
        'kpis_in_engine': int(sim['KPI ID'].nunique()) if gr.runnable and sim is not None else 0,
        'kpis_missing_from_historical_file': ' '.join(prov.get('kpis_missing_from_historical_file') or []),
        'comparison_factors': json.dumps(gr.comparison_factors) if gr.comparison_factors else '',
        'comparison_through_source_questions': bool(prov.get('comparison_through_source_questions', False)),
        'raw_input_id': ids.get('raw_input', ''), 'historical_id': ids.get('historical_data', ''),
        'note': gr.error,
    }


def gate_summary(results: list[GateResult]) -> pd.DataFrame:
    return pd.DataFrame([gate_summary_row(g) for g in results])


def compare_with_reference(summary: pd.DataFrame, ref_csv: str | Path, only_run: bool = True) -> pd.DataFrame:
    """Gate status, dqp_runs and blocked countries of this run against the package evidence (v1.5 real-file run).
    only_run: compare only the index-editions in `summary` (a run of some index-editions)."""
    ref = pd.read_csv(ref_csv, dtype=str).fillna('')
    if only_run:
        ref = ref[ref['vintage_code'].isin(summary['vintage_code'])]
    ref = ref.rename(columns={'gate_v1_5': 'gate'})[['vintage_code', 'gate', 'dqp_runs', 'blocked_countries',
                                                     'open_findings']]
    mine = summary[['vintage_code', 'gate', 'dqp_runs', 'blocked_countries', 'open_findings']].astype(str)
    m = ref.merge(mine, on='vintage_code', how='outer', suffixes=('_reference', '_this_run'), indicator=True)
    for c in ('gate', 'dqp_runs', 'blocked_countries'):
        m[f'{c}_same'] = m[f'{c}_reference'].fillna('') == m[f'{c}_this_run'].fillna('')
    m['all_same'] = m[['gate_same', 'dqp_runs_same', 'blocked_countries_same']].all(axis=1) & (m['_merge'] == 'both')
    return m.drop(columns='_merge')


def print_reference_check(check: pd.DataFrame) -> None:
    n_same = int(check['all_same'].sum())
    print(f"Reference check (gate, dqp_runs, blocked countries vs {REFERENCE_GATE_CSV}): "
          f"{n_same} of {len(check)} index-editions the same")
    for r in check[~check['all_same']].itertuples():
        print(f"   {r.vintage_code:<11} reference {r.gate_reference or '-':<19} this run {r.gate_this_run or '-'}"
              f"   blocked: '{r.blocked_countries_reference}' vs '{r.blocked_countries_this_run}'")


# ---------------------------------------------------------------------------
# Provenance (saved with every run)
# ---------------------------------------------------------------------------
def provenance_record(gr: GateResult, run_id: str = '') -> dict:
    """Input file IDs, gate status, rules applied, factors, blocked countries, open questions, findings."""
    prov = (gr.bundle.provenance or {}) if gr.bundle is not None else {}
    inputs = []
    for role, path in gr.paths.items():
        rec = next((r for r in prov.get('inputs', []) if r.get('role') == role), None)
        if rec is None:      # source_questions is not in the bundle's provenance inputs
            rec = {'role': role}
        inputs.append({**rec, 'drive_link': view_url(rec['source_id']) if rec.get('source_id') else '',
                       'read_from': str(path), 'sha256': sha256_file(path), 'size_bytes': path.stat().st_size})
    return {
        'run_id': run_id,
        'architecture': ARCHITECTURE_VERSION,
        'architecture_contract': prov.get('architecture_contract', ''),
        'index_id': gr.index_id, 'edition': gr.edition, 'vintage_code': gr.vintage_code, 'index_name': gr.index_name,
        'gate_status': gr.status,
        'inputs': inputs,
        'executable_rules_applied': prov.get('executable_rules_applied', []),
        'compiled_governance_rules': [r.get('rule_id') for r in prov.get('compiled_governance_rules', [])],
        'approved_comparison_factors': gr.comparison_factors,
        'blocked_countries': gr.blocked_countries,
        'open_questions': prov.get('open_questions', {}),
        'kpis_missing_from_historical_file': prov.get('kpis_missing_from_historical_file', []),
        'comparison_through_source_questions': prov.get('comparison_through_source_questions', False),
        'findings': [asdict(f) for f in ((gr.bundle.findings or []) if gr.bundle is not None else [])],
        'precheck_mappings': prov.get('precheck_mappings', []),
    }


def provenance_sheet(prov: dict) -> pd.DataFrame:
    """Readable (Field, Value) table of provenance_record."""
    rows = [('Architecture', prov['architecture']), ('Contract', prov['architecture_contract']),
            ('Index-edition', f"{prov['vintage_code']} (index {prov['index_id']}, edition {prov['edition']})"),
            ('Gate status', prov['gate_status'])]
    for i in prov['inputs']:
        rows += [(f"Input {i.get('role')}: Drive file ID", i.get('source_id', '')),
                 (f"Input {i.get('role')}: title", i.get('title', '')),
                 (f"Input {i.get('role')}: authority", f"{i.get('authority_status', '')}  |  as of {i.get('source_as_of', '')}"),
                 (f"Input {i.get('role')}: sha256", i.get('sha256', '')),
                 (f"Input {i.get('role')}: link", i.get('drive_link', ''))]
    rows += [('Executable rules applied', ', '.join(prov['executable_rules_applied']) or 'none'),
             ('Compiled governance rules (applicable)', ', '.join(map(str, prov['compiled_governance_rules'])) or 'none'),
             ('Approved comparison factors', json.dumps(prov['approved_comparison_factors']) if prov['approved_comparison_factors'] else 'none'),
             ('Blocked countries', '; '.join(f"{k}: {' / '.join(v)}" for k, v in sorted(prov['blocked_countries'].items())) or 'none'),
             ('Open questions', ' || '.join(f'{k}: {v}' for k, v in prov['open_questions'].items()) or 'none'),
             ('KPIs missing from the historical file', ', '.join(prov['kpis_missing_from_historical_file']) or 'none'),
             ('Comparison through source_questions', str(prov['comparison_through_source_questions'])),
             ('Pre-check mappings applied at ingestion', str(len(prov['precheck_mappings'])))]
    return pd.DataFrame(rows, columns=['Field', 'Value']).astype({'Value': str})


def findings_table(gr: GateResult) -> pd.DataFrame:
    cols = ['status', 'code', 'role', 'key', 'country', 'rule_id', 'message']
    if gr.bundle is None:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame([asdict(f) for f in gr.bundle.findings or []]).reindex(columns=cols)


def move_sheets_to_end(xlsx_path: str | Path, sheet_names: list[str]) -> None:
    """Put these sheets last, in this order (e.g. Gate Provenance, Run Info after the 'outliers' plot sheet, which
    the shared writer always adds last). Values, formatting and images are kept: the number of images in the file is
    checked after saving, and the original file is restored if any image was lost."""
    import openpyxl
    import tempfile
    import zipfile
    path = Path(xlsx_path)

    def n_images(p):
        with zipfile.ZipFile(p) as z:
            return sum(n.startswith('xl/media/') for n in z.namelist())

    wb = openpyxl.load_workbook(path)
    names = [n for n in sheet_names if n in wb.sheetnames]
    if wb.sheetnames[-len(names):] == names:
        return                                          # already last
    before = n_images(path)
    with tempfile.TemporaryDirectory() as tmp:
        backup = Path(tmp) / path.name
        shutil.copy2(path, backup)
        for n in names:                                 # each moved to the end in turn -> given order
            wb.move_sheet(n, offset=len(wb.sheetnames) - 1 - wb.sheetnames.index(n))
        wb.save(path)
        if n_images(path) != before:
            shutil.copy2(backup, path)
            print(f'⚠️ Sheet order left unchanged in {path.name}: reordering would have lost images')


# ---------------------------------------------------------------------------
# Blocked countries
# ---------------------------------------------------------------------------
def drop_blocked_countries(df: pd.DataFrame, blocked: dict) -> pd.DataFrame:
    """Rows of the countries blocked by the gate removed (they get no profile and no bucket)."""
    if not blocked:
        return df
    return df[~df['ISO'].astype(str).str.upper().isin({str(k).upper() for k in blocked})].reset_index(drop=True)


# ---------------------------------------------------------------------------
# Engine hooks: approved comparison factors (comparison only)
# ---------------------------------------------------------------------------
def comparison_values(df, comparison_factors=None, value_col='data_historical_automated', kpi_col='KPI ID'):
    """Historical value as used in the comparison = stored value x approved factor of its KPI
    (bundle.comparison_factors, e.g. {'1332': 100.0}). The stored value is never changed. No factor -> the value."""
    if not comparison_factors:
        return df[value_col]
    factor = df[kpi_col].astype(str).map({str(k): float(v) for k, v in comparison_factors.items()}).fillna(1.0)
    return df[value_col] * factor


def get_match_data(simulator_data, historical_kpi_data_long, kpi_country_summary_df, comparison_factors=None):
    """utils.formatting_functions.get_match_data with the Batch 3 approved factors.

    Same steps and columns as the v1.2 function; the only difference is that exact_match and value_difference use
    comparison_values() (stored value x factor). data_historical_automated keeps the stored source value.
    comparison_factors=None gives the v1.2 result. Keep in step with the v1.2 function if that one changes."""
    import numpy as np
    # Attach historical data
    match_data = simulator_data.merge(
        historical_kpi_data_long.drop(columns='Series Name'),
        how='left',
        on=['ISO', 'KPI ID'],
    )
    # Include summary data, for reasoning down the line
    match_data = match_data.merge(
        kpi_country_summary_df, how='left', on=['KPI ID', 'ISO']
    )
    match_data = match_data[[
        'Country', 'ISO', 'Series Name', 'KPI ID', 'data_report',
        'year_historical_automated', 'data_historical_automated',
        'total_rows', 'nonnull_rows', 'nonnull_pct', 'latest_year_nonnull',
    ]].copy()

    # Batch 3: value used in the comparison (stored value x approved factor; the stored value is unchanged)
    hist_compare = comparison_values(match_data, comparison_factors)

    # Calculated fields
    match_data['exact_match'] = (
        match_data['data_report'] == hist_compare
    )
    match_data['latest_year'] = (
        match_data['year_historical_automated'] == match_data['latest_year_nonnull']
    )

    # Value difference & pct (as in v1.2: abs(report) as denominator; report 0 -> NaN, 0 == 0 still exact)
    match_data['value_difference'] = abs(
        match_data['data_report'] - hist_compare
    )
    denom = match_data['data_report'].abs().replace(0, np.nan)
    condition = (match_data['value_difference'] == 0).fillna(False)
    match_data['value_difference_percentage'] = np.where(
        condition,
        0,
        match_data['value_difference'] / denom,
    )

    return match_data


# ---------------------------------------------------------------------------
# Country Profile Coverage with the countries blocked by the gate
# ---------------------------------------------------------------------------
def build_profile_coverage_table(metadata: pd.DataFrame, requested_isos, names: dict | None = None,
                                 iso_col: str = 'ISO', blocked: dict | None = None) -> pd.DataFrame:
    """The Batch 2 coverage table (utils.formatting_functions) plus the gate: a country in blocked
    (bundle.blocked_countries, {ISO: [reasons]}) is BLOCKED_BY_GATE with the gate's reason, whatever its data, and
    gets no profile. Every blocked country is listed, requested or not. Columns: ISO, Country, profile_status, reason."""
    from utils.formatting_functions import AVAILABLE, NOT_COVERED
    available = set(metadata[iso_col].dropna().astype(str).str.strip().str.upper()) - {''}
    blocked_up = {str(k).strip().upper(): v for k, v in (blocked or {}).items()}
    isos = [str(i).strip().upper() for i in requested_isos]
    isos += [c for c in sorted(blocked_up) if c not in isos]
    rows = []
    for code in isos:
        if code in blocked_up:
            status, reason = BLOCKED_BY_GATE, ' | '.join(map(str, blocked_up[code]))
        else:
            status, reason = (AVAILABLE if code in available else NOT_COVERED), ''
        rows.append({'ISO': code, 'Country': (names or {}).get(code), 'profile_status': status, 'reason': reason})
    return pd.DataFrame(rows, columns=['ISO', 'Country', 'profile_status', 'reason'])


def print_coverage(coverage: pd.DataFrame) -> None:
    from utils.formatting_functions import AVAILABLE, NOT_COVERED
    not_cov = coverage.loc[coverage['profile_status'] == NOT_COVERED, 'ISO'].tolist()
    blocked = coverage.loc[coverage['profile_status'] == BLOCKED_BY_GATE, 'ISO'].tolist()
    n_avail = int((coverage['profile_status'] == AVAILABLE).sum())
    print(f"Country Profile Coverage: {n_avail} of {len(coverage)} countries AVAILABLE"
          + (f"; {NOT_COVERED}: {', '.join(not_cov)}" if not_cov else '')
          + (f"; {BLOCKED_BY_GATE}: {', '.join(blocked)}" if blocked else ''))


# ---------------------------------------------------------------------------
# Script options in manifest mode (utils.runner.resolve is for the DATA_FILES inputs)
# ---------------------------------------------------------------------------
def resolve_manifest_args(args):
    """utils.runner.resolve for --inputs manifest: the same data root, output folders, output flags and template
    check, without the --hist / --sim folders and DATA_FILES index names (not used with the manifest)."""
    from utils.runner import DEFAULT_DATA_ROOT, TEMPLATE_REL, OUTPUT_DIRS
    if args.gdrive:
        from utils.excel_functions import find_shared_folder
        base = Path(find_shared_folder('ISPAR Team Shared')) / 'Metadata Automation'
        root = args.data_root or base / 'Data'
        out_dirs = {k: base / v[1] for k, v in OUTPUT_DIRS.items()}
    else:
        root = args.data_root or DEFAULT_DATA_ROOT
        out_dirs = {k: root / v[0] for k, v in OUTPUT_DIRS.items()}
    if args.out:
        out_dirs = {k: args.out for k in OUTPUT_DIRS}
    args.data_root = root
    args.template = args.template or root / TEMPLATE_REL
    args.out_dirs = out_dirs
    args.write_metadata = not args.no_metadata
    args.write_ispar = args.ispar or args.all_outputs
    args.write_profile = args.profile or args.all_outputs
    if args.write_profile and not args.template.is_file():
        sys.exit(f'--profile needs the reference template, not found: {args.template}')
    return args


# ---------------------------------------------------------------------------
# Latest ISPAR DB: diagnostic comparison (never replaces the manifest result)
# ---------------------------------------------------------------------------
BUCKET_ORDER = ['A_total', 'A1_cap_adjusted_match', 'B_total', 'C_data_available_no_match', 'D_possible_impute',
                'E_no_historical_data', 'F_no_report_data', 'G_no_historical_and_report_data']


def load_db_data(kpi_list, db_env):
    """Latest ISPAR DB data, in the engine's columns (as v1.2 --from-db / read_from_db)."""
    from utils.db_functions import get_connection_string, get_latest_sim_data, get_latest_hist_data
    connection_string = get_connection_string(env=db_env)
    simulator_data = get_latest_sim_data(connection_string, kpi_list)
    historical_kpi_data_long = get_latest_hist_data(connection_string, kpi_list)
    historical_kpi_data_long['data_historical_automated'] = pd.to_numeric(
        historical_kpi_data_long['data_historical_automated'], errors='coerce').astype('Float64')
    historical_kpi_data_long['KPI ID'] = historical_kpi_data_long['KPI ID'].astype(str).str.strip()
    historical_kpi_data_long['year_historical_automated'] = pd.to_numeric(
        historical_kpi_data_long['year_historical_automated'], errors='coerce').astype('Int64')
    return simulator_data, historical_kpi_data_long


def bucket_of(metadata):
    """One bucket label per (ISO, KPI ID) row: the first of BUCKET_ORDER that is 1."""
    b = metadata[BUCKET_ORDER].fillna(0).astype(float)
    return b.idxmax(axis=1).where(b.max(axis=1) > 0, 'none')


def db_comparison_sheets(results, db_results, gate):
    """Bucket of every (ISO, KPI ID) record: manifest result vs DB result, with the provenance of the manifest run."""
    keys = ['ISO', 'KPI ID']
    a = results['metadata_automated'].assign(bucket=lambda d: bucket_of(d))[keys + ['data_report', 'bucket']]
    b = db_results['metadata_automated'].assign(bucket=lambda d: bucket_of(d))[keys + ['data_report', 'bucket']]
    cmp = a.merge(b, on=keys, how='outer', suffixes=('_manifest', '_db'), indicator='present_in')
    cmp['present_in'] = cmp['present_in'].map({'both': 'both', 'left_only': 'manifest only', 'right_only': 'DB only'})
    cmp['same_bucket'] = cmp['bucket_manifest'] == cmp['bucket_db']
    summary = cmp.groupby(['bucket_manifest', 'bucket_db'], dropna=False).size().rename('records').reset_index()
    note = pd.DataFrame([('Authority', f'Manifest files (gate {gate.status}). The DB result is diagnostic only.'),
                         ('Records compared', len(cmp)), ('Same bucket', int(cmp['same_bucket'].sum()))],
                        columns=['Field', 'Value']).astype({'Value': str})
    print(f"DB diagnostic: {int(cmp['same_bucket'].sum())} of {len(cmp)} records in the same bucket")
    return {'Note': note, 'Bucket changes': summary, 'By record': cmp,
            PROVENANCE_SHEET: provenance_sheet(provenance_record(gate))}

# ---------------------------------------------------------------------------
# Batch loop (metadata_v1.3.py, --inputs manifest)
# ---------------------------------------------------------------------------
INPUT_ROLE_LABELS = {'raw_input': 'simulator', 'historical_data': 'historical', 'source_questions': 'source_questions'}


def write_gate_summary(gates: list[GateResult], locator, out_dir, run_time, flat=False) -> Path:
    """Gate_Summary_<date>.xlsx: gate by index-edition, check against the package evidence, findings, manifest files."""
    from utils.excel_functions import write_dataframes_to_excel
    from utils.run_stamp import output_path, ensure_new
    summary = gate_summary(gates)
    check = compare_with_reference(summary, locator.config_dir / REFERENCE_GATE_CSV)
    findings = pd.concat([findings_table(g).assign(vintage_code=g.vintage_code) for g in gates] or [pd.DataFrame()],
                         ignore_index=True)
    if not findings.empty:
        findings = findings[['vintage_code'] + [c for c in findings.columns if c != 'vintage_code']]
    info = pd.DataFrame([('Run time', run_time.isoformat(sep=' ', timespec='seconds')),
                         ('Architecture', ARCHITECTURE_VERSION),
                         ('Manifest', str(locator.config_dir / MANIFEST_CSV)),
                         ('Files read from', f'{locator.drive_root} (Google Drive for Desktop), by Drive file ID'),
                         ('Reference', str(locator.config_dir / REFERENCE_GATE_CSV))],
                        columns=['Field', 'Value'])
    path = output_path(out_dir, 'Gate_Summary', run_time, flat)
    ensure_new(path, flat)
    write_dataframes_to_excel({GATE_SHEET: summary, 'Reference check': check, 'Findings': findings,
                               'Manifest files': locator.status(), 'Run Info': info},
                              output_path=path, freeze_header=True, autofit_columns=True, header_bold=True,
                              add_borders=True, add_autofilter=True, index=False)
    print_reference_check(check)
    return path


def run_manifest_batch(run_index, args, script_file, version: str, stamp_inputs=None, stamp_options=None) -> int:
    """Gate every selected index-edition of the manifest, run the DQP for the runnable ones (one failure or block
    does not stop the others) and write the gate summary. Mirrors utils.runner.run_batch."""
    import time
    import traceback
    from datetime import datetime
    from utils.run_stamp import file_input, make_run_manifest
    from utils.runner import base_options

    try:
        factory = get_factory(args.data_root / CONFIG_DIRNAME)
        locator = DriveLocator(factory, args.drive_root)
    except FileNotFoundError as exc:
        print(exc)
        return 2
    try:
        todo = select_index_editions(factory, args.index)
    except KeyError as exc:
        print(exc)
        return 2

    if args.list:
        print_file_status(locator)
        return 0

    run_time = datetime.now().astimezone().replace(microsecond=0)
    args.run_time = run_time
    outputs = [] if args.gate_only else [k for k, on in (('metadata', args.write_metadata), ('ispar', args.write_ispar),
                                                         ('profile', args.write_profile)) if on]
    for k in set(outputs) | {'metadata'}:
        args.out_dirs[k].mkdir(parents=True, exist_ok=True)

    print(f"Manifest:          {Path(factory.config_dir) / MANIFEST_CSV} ({ARCHITECTURE_VERSION})")
    print(f"Files read from:   {locator.drive_root} (Google Drive for Desktop), by Drive file ID")
    print(f"Version:           {version}")
    print(f"Run time:          {run_time.isoformat(sep=' ', timespec='seconds')}")
    print(f"Outputs:           {', '.join(outputs) or 'gate summary only'}")
    for k in outputs:
        print(f"  {k:<9} -> {args.out_dirs[k]}")
    print(f"Index-editions:    {len(todo)}")

    gates, results = [], []
    for n, ie in enumerate(todo, 1):
        name = ie['index_name']
        print('\n' + '#' * 70 + f"\n# {name}  {ie['vintage_code']}   ({n}/{len(todo)})\n" + '#' * 70)
        t0 = time.perf_counter()
        try:
            gr = run_gate(factory, locator, ie)
        except Exception as exc:      # a reader / pre-check failure stops this index-edition only
            traceback.print_exc()
            gr = GateResult(status='GATE_ERROR', error=f'{type(exc).__name__}: {exc}', index_id=ie['index_id'],
                            edition=ie['edition'], vintage_code=ie['vintage_code'], index_name=name)
        gates.append(gr)
        print_gate(gr)
        if not gr.runnable:
            label = {INPUT_NOT_FOUND: 'NOT FOUND', 'GATE_ERROR': 'FAILED'}.get(gr.status, 'BLOCKED')
            detail = ('file cannot be read on G: (see --list)' if gr.status == INPUT_NOT_FOUND
                      else gr.error or f'gate {gr.status}: ' + _open_findings_text(gr)[:100])
            results.append((name, ie['vintage_code'], label, detail))
            continue
        if args.gate_only:
            results.append((name, ie['vintage_code'], 'gate only', f'gate {gr.status}'))
            continue
        inputs = [file_input(INPUT_ROLE_LABELS.get(role, role), p) for role, p in gr.paths.items()]
        if args.write_profile:
            inputs.append(file_input('profile_template', args.template))
        inputs += list(stamp_inputs(args, name)) if stamp_inputs else []
        options = {**base_options(args), 'data_source': 'manifest',
                   **(stamp_options(args, name, ie['vintage_code']) if stamp_options else {})}
        m = make_run_manifest(index_id=name, edition=ie['vintage_code'], version=version,
                              script=Path(script_file).name, inputs=inputs, options=options, run_time=run_time)
        print(f"#   run: {m['run_id']}")
        try:
            written = run_index(name, None, None, args, m, gate=gr) or []
            results.append((name, ie['vintage_code'], 'ok', f'{time.perf_counter() - t0:.1f}s  ' +
                            ', '.join(Path(w).name for w in written)))
        except Exception as exc:
            traceback.print_exc()
            results.append((name, ie['vintage_code'], 'FAILED', f'{type(exc).__name__}: {exc}'))
            if args.stop_on_error:
                break

    print('\n' + '=' * 70 + '\nGATE SUMMARY\n' + '=' * 70)
    summary_path = write_gate_summary(gates, locator, args.out_dirs['metadata'], run_time, args.flat)
    print(f"Gate summary: {summary_path}")

    print('\n' + '=' * 70 + '\nBATCH SUMMARY\n' + '=' * 70)
    for name, vc, status, detail in results:
        print(f'{name:<14} {vc:<11} {status:<10} {detail}')
    counts = pd.Series([s for _, _, s, _ in results]).value_counts().to_dict()
    print('\n' + ', '.join(f'{v} {k}' for k, v in counts.items()))
    return 1 if counts.get('FAILED') else 0
