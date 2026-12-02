"""
Batch 5 (DQP Batch 5, release 1.0 of 24 Nov 2026; Changes/Batch_5/DQP_Batch5_release1.0_2026-11-24/SPECIFICATION.md).

Used by 'Metadata Automation v1.5.ipynb' and metadata_v1.5.py. Kept apart from the Batch 1-4 utils so that v1.3 and
v1.4 are unchanged.

Rule: an index edition of which min_share (0.90) or more of the indicators are scores taken as they are
(normalization `none` or empty, no goalposts) gets no Data Quality Profile: gate status OUT_OF_SCOPE.

- The test is the package's dqp_scope.py, imported unchanged (utils/batch5_package/dqp_scope.py).
- Metadata file: the manifest row of role `metadata` whose authority_status is in b3.AUTHORITATIVE (includes
  CHECKED_WITH_OPEN_QUESTIONS). None -> scope NOT_ESTABLISHED, the gate runs as before. File not readable on G:,
  sheet or column missing -> GATE_ERROR, scope empty, reason in `note`. (More than one row cannot reach this code:
  the package's Manifest.validate() refuses the whole manifest when a role has two authoritative rows.)
- min_share is read from <data-root>/Reference Data/DQP Manifest/scope_parameters.csv (never written in the code).
- OUT_OF_SCOPE is tested before prepare_checked: the raw and historical files are not read, nothing is written.
- Gate summary: three new columns scope, scope_indicators, scope_without_normalization_and_goalposts; the reference
  check reads current23_gate_status_batch5.csv (current23_gate_status_v1.5.csv stays for v1.3 / v1.4).
- Run Info (index editions that run): the metadata file (name, Drive ID, SHA-256), its scope and min_share.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, fields
from pathlib import Path

import pandas as pd

from utils import batch3_functions as b3
from utils import batch4_functions as b4

PACKAGE_DIR = Path(__file__).resolve().parent / 'batch5_package'
if str(PACKAGE_DIR) not in sys.path:
    sys.path.append(str(PACKAGE_DIR))    # at the end: never shadows another module

from dqp_scope import (index_scope, read_indicators, IN_SCOPE, OUT_OF_SCOPE, NOT_ESTABLISHED,  # noqa: E402
                       SHEET as SCOPE_SHEET)

RULE = 'DQP Batch 5 release 1.0 (2026-11-24)'
SCOPE_PARAMETERS_CSV = 'scope_parameters.csv'
REFERENCE_GATE_CSV = 'current23_gate_status_batch5.csv'
CONFIG_FILES = (SCOPE_PARAMETERS_CSV, REFERENCE_GATE_CSV)
METADATA_ROLE = 'metadata'
FILE_ROLES = (*b3.FILE_ROLES, METADATA_ROLE)
GATE_ERROR = 'GATE_ERROR'
SCOPE_COLS = ['scope', 'scope_indicators', 'scope_without_normalization_and_goalposts']


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
def check_config(config_dir: str | Path) -> None:
    """The two Batch 5 files must be next to the manifest."""
    config_dir = Path(config_dir)
    missing = [f for f in CONFIG_FILES if not (config_dir / f).is_file()]
    if missing:
        raise FileNotFoundError(f'Batch 5 files not found in {config_dir}: {missing} '
                                f'(from Changes/Batch_5/DQP_Batch5_release1.0_2026-11-24/config)')


def read_min_share(config_dir: str | Path) -> float:
    """min_share from scope_parameters.csv (columns parameter, value)."""
    p = pd.read_csv(Path(config_dir) / SCOPE_PARAMETERS_CSV, dtype=str).set_index('parameter')['value']
    v = float(p['min_share'])
    if not 0 < v <= 1:
        raise ValueError(f'{SCOPE_PARAMETERS_CSV}: min_share must be in (0, 1], got {v}')
    return v


def reference_gate_csv(factory) -> Path:
    return Path(factory.config_dir) / REFERENCE_GATE_CSV


# ---------------------------------------------------------------------------
# Metadata file of an index edition (manifest role `metadata`), located on G: by Drive ID
# ---------------------------------------------------------------------------
def metadata_records(factory, index_id: str, edition: str) -> list:
    """Manifest rows of role `metadata` with an authoritative status (not manifest.authoritative(): the spec asks
    for the filter on b3.AUTHORITATIVE)."""
    return [r for r in factory.manifest.rows(index_id, edition, METADATA_ROLE)
            if r.source_type == 'FILE' and r.authority_status in b3.AUTHORITATIVE]


class DriveLocator(b3.DriveLocator):
    """b3.DriveLocator that also finds the metadata files (one read of the Drive for Desktop database per run)."""

    def __init__(self, factory, drive_root: str = 'G:/'):
        self.drive_root = drive_root
        self.config_dir = Path(factory.config_dir)
        self.records = [r for r in factory.manifest.records
                        if r.source_type == 'FILE' and r.role in FILE_ROLES and r.authority_status in b3.AUTHORITATIVE]
        self.where = b3.drivefs_locate([r.source_id for r in self.records], drive_root)


# ---------------------------------------------------------------------------
# Gate with the scope test
# ---------------------------------------------------------------------------
@dataclass
class GateResult(b3.GateResult):
    """b3.GateResult plus the scope of the index edition."""
    scope: str = ''                       # IN_SCOPE, OUT_OF_SCOPE, NOT_ESTABLISHED; '' when it could not be read
    scope_indicators: int | None = None
    scope_scores: int | None = None       # scores taken as they are
    scope_share: float | None = None
    metadata_record: object = None
    metadata_path: Path | None = None

    @classmethod
    def extend(cls, gr: b3.GateResult, **scope) -> 'GateResult':
        return cls(**{f.name: getattr(gr, f.name) for f in fields(b3.GateResult)}, **scope)

    @property
    def scope_detail(self) -> str:
        if self.scope_indicators is None:
            return ''
        n, k = self.scope_indicators, self.scope_scores
        return f"{k} of {n} indicator{'s' if n != 1 else ''} {'are scores' if k != 1 else 'is a score'} taken as " \
               f"{'they are' if k != 1 else 'it is'}"


def run_gate(factory, locator, ie: dict[str, str], min_share: float) -> GateResult:
    """Scope test (spec section 2, steps 1-4), then b3.run_gate for an index edition that is not out of scope."""
    base = dict(index_id=ie['index_id'], edition=ie['edition'], vintage_code=ie['vintage_code'],
                index_name=ie['index_name'])
    recs = metadata_records(factory, ie['index_id'], ie['edition'])
    if not recs:                                                   # step 1: no metadata row
        return GateResult.extend(b3.run_gate(factory, locator, ie), scope=NOT_ESTABLISHED)
    if len(recs) > 1:                                              # not reachable with the package manifest (validate)
        return GateResult(status=GATE_ERROR, error=f'{len(recs)} authoritative metadata rows in the manifest', **base)
    rec = recs[0]
    try:                                                           # step 2: read and count
        path = locator.path(rec)
        r = index_scope(read_indicators(path), min_share)
    except Exception as exc:                                       # file not on G:, sheet / column missing, unreadable
        return GateResult(status=GATE_ERROR, metadata_record=rec,
                          error=f"metadata file '{rec.title}' ({rec.source_id}): {type(exc).__name__}: {exc}", **base)
    scope = dict(scope=r['scope'], scope_indicators=r['indicators'],
                 scope_scores=r['without_normalization_and_goalposts'], scope_share=r['share'],
                 metadata_record=rec, metadata_path=path)
    if r['scope'] == OUT_OF_SCOPE:                                 # step 3: stop, nothing else is read
        return GateResult(status=OUT_OF_SCOPE, paths={METADATA_ROLE: path}, **scope, **base)
    gr = b3.run_gate(factory, locator, ie)                         # step 4: the gate as before
    return GateResult.extend(gr, **scope)


def print_gate(gr: GateResult) -> None:
    if gr.status == OUT_OF_SCOPE:
        print('=' * 60)
        print(f"BATCH 5 SCOPE: {gr.vintage_code} ({gr.index_name})  ->  {OUT_OF_SCOPE}")
        print('=' * 60)
        print(f'   {METADATA_ROLE:<16} {gr.metadata_path.name}')
        print(f'   {gr.scope_detail} (share {gr.scope_share:.4f})')
        print('   ⛔ No Data Quality Profile for this index edition (scores taken as they are).')
        return
    if gr.status == GATE_ERROR:
        print('=' * 60)
        print(f"GATE: {gr.vintage_code} ({gr.index_name})  ->  {GATE_ERROR}")
        print('=' * 60)
        print('   ' + gr.error)
        return
    b3.print_gate(gr)
    detail = f' ({gr.scope_detail})' if gr.scope_detail else ' (no metadata file in the manifest)'
    print(f'   Scope: {gr.scope}{detail}')


# ---------------------------------------------------------------------------
# Gate summary and reference check
# ---------------------------------------------------------------------------
INPUT_ROLES = ('raw_input', 'historical_data', 'source_questions')


def inputs_with_open_questions(factory, gr: GateResult) -> str:
    """Roles of the edition's input files whose manifest status is CHECKED_WITH_OPEN_QUESTIONS, read from the
    manifest (the package's provenance holds them only for an edition that passes the gate). Empty when out of
    scope: the input files are not read."""
    if gr.status == OUT_OF_SCOPE:
        return ''
    roles = {r.role for r in factory.manifest.rows(gr.index_id, gr.edition)
             if r.role in INPUT_ROLES and r.source_type == 'FILE' and r.authority_status == 'CHECKED_WITH_OPEN_QUESTIONS'}
    return ' '.join(sorted(roles))


def gate_summary_row(gr: GateResult, factory=None) -> dict:
    row = b3.gate_summary_row(gr)
    # Batch 5 review (Nathalie, 2 Dec 2026): empty when the input files were not read (out of scope, or stopped by
    # the authority gate before reading, e.g. HOLD); True / False when the pre-check ran
    prov = (gr.bundle.provenance or {}) if gr.bundle is not None else {}
    if 'comparison_through_source_questions' not in prov:
        row['comparison_through_source_questions'] = ''
    if factory is not None:                                          # REVIEW editions too, not only the runnable
        row['inputs_with_open_questions'] = inputs_with_open_questions(factory, gr)
    scope = {'scope': gr.scope, 'scope_indicators': gr.scope_indicators,
             'scope_without_normalization_and_goalposts': gr.scope_scores}
    if gr.status == OUT_OF_SCOPE and not row['note']:
        row['note'] = gr.scope_detail
    keys = list(row)
    at = keys.index('dqp_runs') + 1                                  # the three columns right after dqp_runs
    return {**{k: row[k] for k in keys[:at]}, **scope, **{k: row[k] for k in keys[at:]}}


def gate_summary(results: list[GateResult], factory=None) -> pd.DataFrame:
    return pd.DataFrame([gate_summary_row(g, factory) for g in results]).astype({c: 'Int64' for c in SCOPE_COLS[1:]})


def compare_with_reference(summary: pd.DataFrame, ref_csv: str | Path, only_run: bool = True) -> pd.DataFrame:
    """b3.compare_with_reference plus the three scope columns, against current23_gate_status_batch5.csv."""
    cmp_cols = ['gate', 'dqp_runs', 'blocked_countries', *SCOPE_COLS]
    ref = pd.read_csv(ref_csv, dtype=str).fillna('')
    if only_run:
        ref = ref[ref['vintage_code'].isin(summary['vintage_code'])]
    ref = ref.rename(columns={'gate_v1_5': 'gate'})[['vintage_code', *cmp_cols, 'open_findings']]
    mine = summary[['vintage_code', *cmp_cols, 'open_findings']].astype(object).where(summary.notna(), '').astype(str)
    m = ref.merge(mine, on='vintage_code', how='outer', suffixes=('_reference', '_this_run'), indicator=True)
    for c in cmp_cols:
        m[f'{c}_same'] = m[f'{c}_reference'].fillna('') == m[f'{c}_this_run'].fillna('')
    m['all_same'] = m[[f'{c}_same' for c in cmp_cols]].all(axis=1) & (m['_merge'] == 'both')
    return m.drop(columns='_merge')


def print_reference_check(check: pd.DataFrame) -> None:
    n_same = int(check['all_same'].sum())
    print(f"Reference check (gate, dqp_runs, blocked countries, scope vs {REFERENCE_GATE_CSV}): "
          f"{n_same} of {len(check)} index-editions the same")
    for r in check[~check['all_same']].itertuples():
        print(f"   {r.vintage_code:<11} reference {r.gate_reference or '-':<19} this run {r.gate_this_run or '-'}"
              f"   scope '{r.scope_reference}' vs '{r.scope_this_run}'"
              f"   blocked: '{r.blocked_countries_reference}' vs '{r.blocked_countries_this_run}'")


def write_gate_summary(gates: list[GateResult], locator, out_dir, run_time, min_share: float, flat=False,
                       factory=None) -> Path:
    """Gate_Summary_<date>.xlsx as in b3.write_gate_summary, with the scope columns and the Batch 5 reference."""
    from utils.excel_functions import write_dataframes_to_excel
    from utils.run_stamp import output_path, ensure_new
    summary = gate_summary(gates, factory)
    check = compare_with_reference(summary, locator.config_dir / REFERENCE_GATE_CSV)
    findings = pd.concat([b3.findings_table(g).assign(vintage_code=g.vintage_code) for g in gates] or [pd.DataFrame()],
                         ignore_index=True)
    if not findings.empty:
        findings = findings[['vintage_code'] + [c for c in findings.columns if c != 'vintage_code']]
    info = pd.DataFrame([('Run time', run_time.isoformat(sep=' ', timespec='seconds')),
                         ('Architecture', b3.ARCHITECTURE_VERSION),
                         ('Scope rule', RULE),
                         ('min_share', f'{min_share} ({locator.config_dir / SCOPE_PARAMETERS_CSV})'),
                         ('Manifest', str(locator.config_dir / b3.MANIFEST_CSV)),
                         ('Files read from', f'{locator.drive_root} (Google Drive for Desktop), by Drive file ID'),
                         ('Reference', str(locator.config_dir / REFERENCE_GATE_CSV))],
                        columns=['Field', 'Value'])
    path = output_path(out_dir, 'Gate_Summary', run_time, flat)
    ensure_new(path, flat)
    write_dataframes_to_excel({b3.GATE_SHEET: summary, 'Reference check': check, 'Findings': findings,
                               'Manifest files': locator.status(), 'Run Info': info},
                              output_path=path, freeze_header=True, autofit_columns=True, header_bold=True,
                              add_borders=True, add_autofilter=True, index=False)
    print_reference_check(check)
    return path


# ---------------------------------------------------------------------------
# Run Info
# ---------------------------------------------------------------------------
def drive_ids(gate: GateResult) -> dict:
    """b4.drive_ids plus the metadata file."""
    out = b4.drive_ids(gate)
    if getattr(gate, 'metadata_record', None) is not None:
        out[METADATA_ROLE] = gate.metadata_record.source_id
    return out


def scope_info(gate: GateResult, min_share: float) -> list[tuple[str, str]]:
    """Run Info rows of the scope test (manifest inputs)."""
    rows = [('Scope rule', RULE), ('Scope', gate.scope)]
    if gate.scope_detail:
        rows += [('Scope detail', f'{gate.scope_detail} (share {gate.scope_share:.4f}, min_share {min_share})')]
    return rows


def run_info_df(manifest: dict) -> pd.DataFrame:
    """b4.run_info_df plus the scope rows (manifest['scope_info']); the metadata file is listed with the inputs."""
    df = b4.run_info_df(manifest)
    df['Field'] = df['Field'].str.replace(rf'^{METADATA_ROLE}\b', 'Metadata file', regex=True)
    extra = manifest.get('scope_info') or []
    return pd.concat([df, pd.DataFrame(extra, columns=['Field', 'Value'])], ignore_index=True).astype({'Value': str})


# ---------------------------------------------------------------------------
# Batch loop (metadata_v1.5.py, --inputs manifest): b3.run_manifest_batch with the scope test
# ---------------------------------------------------------------------------
def run_manifest_batch(run_index, args, script_file, version: str, stamp_inputs=None, stamp_options=None) -> int:
    """Scope test and gate for every selected index-edition, the DQP for the runnable ones, the gate summary."""
    import time
    import traceback
    from datetime import datetime
    from utils.run_stamp import file_input, make_run_manifest
    from utils.runner import base_options

    config_dir = args.data_root / b3.CONFIG_DIRNAME
    try:
        factory = b3.get_factory(config_dir)
        check_config(config_dir)
        min_share = read_min_share(config_dir)
        locator = DriveLocator(factory, args.drive_root)
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(exc)
        return 2
    try:
        todo = b3.select_index_editions(factory, args.index)
    except KeyError as exc:
        print(exc)
        return 2

    if args.list:
        b3.print_file_status(locator)
        return 0

    run_time = datetime.now().astimezone().replace(microsecond=0)
    args.run_time = run_time
    args.min_share = min_share
    outputs = [] if args.gate_only else [k for k, on in (('metadata', args.write_metadata), ('ispar', args.write_ispar),
                                                         ('profile', args.write_profile)) if on]
    for k in set(outputs) | {'metadata'}:
        args.out_dirs[k].mkdir(parents=True, exist_ok=True)

    print(f"Manifest:          {Path(factory.config_dir) / b3.MANIFEST_CSV} ({b3.ARCHITECTURE_VERSION})")
    print(f"Scope rule:        {RULE}, min_share {min_share}")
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
            gr = run_gate(factory, locator, ie, min_share)
        except Exception as exc:      # a reader / pre-check failure stops this index-edition only
            traceback.print_exc()
            gr = GateResult(status=GATE_ERROR, error=f'{type(exc).__name__}: {exc}', index_id=ie['index_id'],
                            edition=ie['edition'], vintage_code=ie['vintage_code'], index_name=name)
        gates.append(gr)
        print_gate(gr)
        if gr.status == OUT_OF_SCOPE:
            results.append((name, ie['vintage_code'], 'OUT OF SCOPE', gr.scope_detail))
            continue
        if not gr.runnable:
            label = {b3.INPUT_NOT_FOUND: 'NOT FOUND', GATE_ERROR: 'FAILED'}.get(gr.status, 'BLOCKED')
            detail = ('file cannot be read on G: (see --list)' if gr.status == b3.INPUT_NOT_FOUND
                      else gr.error or f'gate {gr.status}: ' + b3._open_findings_text(gr)[:100])
            results.append((name, ie['vintage_code'], label, detail))
            continue
        if args.gate_only:
            results.append((name, ie['vintage_code'], 'gate only', f'gate {gr.status}, {gr.scope}'))
            continue
        inputs = [file_input(b3.INPUT_ROLE_LABELS.get(role, role), p) for role, p in gr.paths.items()]
        if gr.metadata_path is not None:
            inputs.append(file_input(METADATA_ROLE, gr.metadata_path))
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
    summary_path = write_gate_summary(gates, locator, args.out_dirs['metadata'], run_time, min_share, args.flat,
                                      factory=factory)
    print(f"Gate summary: {summary_path}")

    print('\n' + '=' * 70 + '\nBATCH SUMMARY\n' + '=' * 70)
    for name, vc, status, detail in results:
        print(f'{name:<14} {vc:<11} {status:<12} {detail}')
    counts = pd.Series([s for _, _, s, _ in results]).value_counts().to_dict()
    print('\n' + ', '.join(f'{v} {k}' for k, v in counts.items()))
    return 1 if counts.get('FAILED') else 0
