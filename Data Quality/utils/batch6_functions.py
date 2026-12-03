"""
Batch 6 (DQP Batch 6, release 1.0 of 25 Nov 2026; Changes/Batch_6/DQP_Batch6_release1.0_2026-11-25/SPECIFICATION.md).

Used by 'Metadata Automation v1.6.ipynb' and metadata_v1.6.py. Kept apart from the Batch 1-5 utils so that v1.3, v1.4
and v1.5 are unchanged.

What Batch 6 adds (rules SOURCE-TYPE, SCORE-ONLY-REASON, COUNT-DISTINCT-KPI-ID of 24 Nov 2026):
- The SOURCE METADATA file of an index edition (manifest role `source_metadata`, authority_status in
  b3.AUTHORITATIVE) is read with the package's functions, imported unchanged (utils/batch6_package/dqp_source_fields.py).
  No row: the index edition is not tagged and no source type is set; nothing else changes.
- Each indicator carries its source_type (empty when not set: never `hard_data` by default). The category of an
  indicator never depends on it.
- Index level: score_only, score_reason, score_scale (from the file), n_score, n_indicators (the counts of Batch 5),
  scope_in_force and scope_check. THE FIELD DECIDES: score_only yes -> OUT_OF_SCOPE, no -> IN_SCOPE, not tagged -> the
  test of Batch 5. scope_in_force replaces the result of the test wherever Batch 5 used it; the three Batch 5 columns
  keep the result of the test. A disagreement stops nothing: it is listed at the end of the gate run.
- Errors of the source metadata (file not readable on G:, structure, values not allowed, two manifest rows) stop the
  index edition: GATE_ERROR with the message.
- Allowed values: <data-root>/Reference Data/DQP Manifest/source_field_values.csv (a new value goes there, never here).
- Outputs: 7 new columns in the gate summary (after the 3 of Batch 5); Source_Types_<date>.xlsx beside it (one row per
  index edition and indicator, for the editions with a source metadata row); a source_type column after `KPI ID` in the
  profile rows (Metadata_automated, Older data table, the country tables of Profile_ESCWA); Run Info rows.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass, field, fields
from pathlib import Path

import pandas as pd

from utils import batch3_functions as b3
from utils import batch5_functions as b5

PACKAGE_DIR = Path(__file__).resolve().parent / 'batch6_package'
if str(PACKAGE_DIR) not in sys.path:
    sys.path.append(str(PACKAGE_DIR))    # at the end: never shadows another module

from dqp_source_fields import (read_allowed_values, read_source_metadata, indicator_fields,  # noqa: E402
                               index_fields, norm_id)

RULE = 'DQP Batch 6 release 1.0 (2026-11-25)'
SOURCE_ROLE = 'source_metadata'
SOURCE_FIELD_VALUES_CSV = 'source_field_values.csv'
FILE_ROLES = (*b5.FILE_ROLES, SOURCE_ROLE)
OUT_OF_SCOPE, IN_SCOPE, NOT_ESTABLISHED, GATE_ERROR = b5.OUT_OF_SCOPE, b5.IN_SCOPE, b5.NOT_ESTABLISHED, b5.GATE_ERROR
INDEX_FIELD_COLS = ['score_only', 'score_reason', 'score_scale', 'n_score', 'n_indicators', 'scope_in_force',
                    'scope_check']
INDICATOR_TABLE_COLS = ['vintage_code', 'index_id', 'edition', 'KPI_ID', 'source_type', 'source_type_evidence']
SOURCE_TYPE_COL = 'source_type'
INDICATOR_SHEET = 'Source types'


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
def check_config(config_dir: str | Path) -> None:
    """The Batch 5 files and source_field_values.csv must be next to the manifest."""
    b5.check_config(config_dir)
    if not (Path(config_dir) / SOURCE_FIELD_VALUES_CSV).is_file():
        raise FileNotFoundError(f'Batch 6 file not found in {config_dir}: {SOURCE_FIELD_VALUES_CSV} '
                                f'(from Changes/Batch_6/DQP_Batch6_release1.0_2026-11-25/config)')


def read_allowed(config_dir: str | Path) -> dict:
    """Allowed values of source_type, score_only and score_reason (source_field_values.csv)."""
    return read_allowed_values(Path(config_dir) / SOURCE_FIELD_VALUES_CSV)


# ---------------------------------------------------------------------------
# Source metadata file of an index edition (manifest role `source_metadata`), located on G: by Drive ID
# ---------------------------------------------------------------------------
def source_metadata_records(factory, index_id: str, edition: str) -> list:
    """Manifest rows of role `source_metadata` with an authoritative status (spec 3.2: as the metadata row of
    Batch 5; BTI_2026's row is CHECKED_WITH_OPEN_QUESTIONS, which b3.AUTHORITATIVE includes)."""
    return [r for r in factory.manifest.rows(index_id, edition, SOURCE_ROLE)
            if r.source_type == 'FILE' and r.authority_status in b3.AUTHORITATIVE]


class DriveLocator(b5.DriveLocator):
    """b5.DriveLocator that also finds the source metadata files (one read of the Drive for Desktop database)."""

    def __init__(self, factory, drive_root: str = 'G:/'):
        self.drive_root = drive_root
        self.config_dir = Path(factory.config_dir)
        self.records = [r for r in factory.manifest.records
                        if r.source_type == 'FILE' and r.role in FILE_ROLES and r.authority_status in b3.AUTHORITATIVE]
        self.where = b3.drivefs_locate([r.source_id for r in self.records], drive_root)


# ---------------------------------------------------------------------------
# Gate: scope test of Batch 5, source fields, scope in force, then the gate of Batch 3
# ---------------------------------------------------------------------------
@dataclass
class GateResult(b5.GateResult):
    """b5.GateResult plus the source fields of the index edition."""
    source_record: object = None
    source_path: Path | None = None
    index_fields: dict = field(default_factory=dict)    # the 7 columns + scope_batch5 ({} when not computed)
    source_table: pd.DataFrame | None = None            # KPI_ID, source_type, source_type_evidence (None: no row)
    not_set: list = field(default_factory=list)
    only_in_source: list = field(default_factory=list)

    @classmethod
    def extend(cls, gr: b3.GateResult, **more) -> 'GateResult':
        """A b3.GateResult (gate of Batch 3) plus the scope of Batch 5 and the source fields (**more)."""
        return cls(**{f.name: getattr(gr, f.name) for f in fields(b3.GateResult)}, **more)

    @property
    def source_types(self) -> dict:
        """{KPI_ID: source_type} of the indicators whose source type is set."""
        t = self.source_table
        return {} if t is None else {k: v for k, v in zip(t['KPI_ID'], t['source_type']) if v}

    @property
    def source_detail(self) -> str:
        if self.source_table is None:
            return 'no source metadata file in the manifest'
        counts = self.source_table['source_type'].replace('', 'not set').value_counts()
        text = ', '.join(f'{n} {k}' for k, n in counts.items())
        if self.only_in_source:
            text += f"; only in the source metadata file: {' '.join(self.only_in_source)}"
        return text


def run_gate(factory, locator, ie: dict[str, str], min_share: float, allowed: dict) -> GateResult:
    """Spec 3.3: the scope test of Batch 5, the source fields, then the gate with scope_in_force in place of the
    result of the test. Errors of the inputs -> GATE_ERROR with the message."""
    base = dict(index_id=ie['index_id'], edition=ie['edition'], vintage_code=ie['vintage_code'],
                index_name=ie['index_name'])

    # 1. calculation metadata: the test of Batch 5 (as in b5.run_gate)
    recs = b5.metadata_records(factory, ie['index_id'], ie['edition'])
    if len(recs) > 1:
        return GateResult(status=GATE_ERROR, error=f'{len(recs)} authoritative metadata rows in the manifest', **base)
    scope, scope_result, metadata_ids = dict(scope=NOT_ESTABLISHED), None, []
    if recs:
        rec = recs[0]
        try:
            path = locator.path(rec)
            table = b5.read_indicators(path)
            r = b5.index_scope(table, min_share)
        except Exception as exc:
            return GateResult(status=GATE_ERROR, metadata_record=rec,
                              error=f"metadata file '{rec.title}' ({rec.source_id}): {type(exc).__name__}: {exc}",
                              **base)
        scope = dict(scope=r['scope'], scope_indicators=r['indicators'],
                     scope_scores=r['without_normalization_and_goalposts'], scope_share=r['share'],
                     metadata_record=rec, metadata_path=path)
        scope_result, metadata_ids = r, table['KPI_ID'].tolist()

    # 2. source metadata (no row: not tagged, no source type set)
    srecs = source_metadata_records(factory, ie['index_id'], ie['edition'])
    if len(srecs) > 1:
        return GateResult(status=GATE_ERROR, error=f'{len(srecs)} authoritative {SOURCE_ROLE} rows in the manifest',
                          **scope, **base)
    src, ind, idx = {}, None, None
    if srecs:
        srec = srecs[0]
        src['source_record'] = srec
        try:
            src['source_path'] = locator.path(srec)
            ind, idx = read_source_metadata(src['source_path'])
        except Exception as exc:          # not on G:, sheet / column missing, identifier on two rows, unreadable
            return GateResult(status=GATE_ERROR, error=f"source metadata file '{srec.title}' ({srec.source_id}): "
                                                       f"{type(exc).__name__}: {exc}", **scope, **src, **base)

    # 3. the fields: source types first, then the index level (order of spec 2.2)
    try:
        f = indicator_fields(metadata_ids, ind, allowed)
        x = index_fields(ie['vintage_code'], idx, scope_result, allowed)
    except ValueError as exc:
        return GateResult(status=GATE_ERROR, error=f'source metadata: {exc}', **scope, **src, **base)
    src.update(index_fields=x, source_table=f['table'] if srecs else None, not_set=f['not_set'],
               only_in_source=f['only_in_source_metadata'])

    # 4. the field decides; OUT_OF_SCOPE: nothing else is read
    if x['scope_in_force'] == OUT_OF_SCOPE:
        paths = {k: p for k, p in ((b5.METADATA_ROLE, scope.get('metadata_path')),
                                   (SOURCE_ROLE, src.get('source_path'))) if p is not None}
        return GateResult(status=OUT_OF_SCOPE, paths=paths, **scope, **src, **base)
    gr = b3.run_gate(factory, locator, ie)
    return GateResult.extend(gr, **scope, **src)


def scope_note(gr: GateResult) -> str:
    """Why an index edition is out of scope (note of the gate summary, message of the notebook)."""
    x = gr.index_fields or {}
    test = gr.scope_detail or 'no calculation metadata'
    if x.get('score_only') == 'yes':
        return f"score_only yes ({x['score_reason']}); test of Batch 5: {test} ({x['scope_check']})"
    return test


def print_gate(gr: GateResult) -> None:
    if gr.status == OUT_OF_SCOPE:
        x = gr.index_fields
        print('=' * 60)
        print(f"SCOPE IN FORCE: {gr.vintage_code} ({gr.index_name})  ->  {OUT_OF_SCOPE}")
        print('=' * 60)
        for role, p in gr.paths.items():
            print(f'   {role:<16} {Path(p).name}')
        print(f"   score_only {x['score_only'] or '(not tagged)'}"
              f"{' (' + x['score_reason'] + ')' if x['score_reason'] else ''}; test of Batch 5: "
              f"{x['scope_batch5']}{' - ' + gr.scope_detail if gr.scope_detail else ''}; scope_check {x['scope_check']}")
        print(f'   Source types: {gr.source_detail}')
        print('   ⛔ No Data Quality Profile for this index edition.')
        return
    b5.print_gate(gr)                               # GATE_ERROR or the gate of Batch 3, with the scope of Batch 5
    x = gr.index_fields
    if x:
        print(f"   Scope in force: {x['scope_in_force']} (score_only {x['score_only'] or 'not tagged'}, "
              f"scope_check {x['scope_check']})")
        print(f'   Source types: {gr.source_detail}')


# ---------------------------------------------------------------------------
# Gate summary, indicator table, disagreements
# ---------------------------------------------------------------------------
def gate_summary_row(gr: GateResult, factory=None) -> dict:
    """b5.gate_summary_row plus the 7 columns of Batch 6 right after the 3 of Batch 5 (empty when the source fields
    could not be computed, i.e. a GATE_ERROR before them)."""
    row = b5.gate_summary_row(gr, factory)
    if gr.status == OUT_OF_SCOPE:
        row['note'] = scope_note(gr)
    x = gr.index_fields or {}
    new = {c: x.get(c, '') for c in INDEX_FIELD_COLS}
    keys = list(row)
    at = keys.index(b5.SCOPE_COLS[-1]) + 1
    return {**{k: row[k] for k in keys[:at]}, **new, **{k: row[k] for k in keys[at:]}}


def gate_summary(results: list[GateResult], factory=None) -> pd.DataFrame:
    df = pd.DataFrame([gate_summary_row(g, factory) for g in results])
    for c in [*b5.SCOPE_COLS[1:], 'n_score', 'n_indicators']:
        df[c] = pd.to_numeric(df[c].map(lambda v: None if v == '' else v), errors='coerce').astype('Int64')
    return df


def indicator_table(results: list[GateResult]) -> pd.DataFrame:
    """Spec 3.4: one row per index edition and indicator, for the index editions with a source metadata row."""
    parts = [g.source_table.assign(vintage_code=g.vintage_code, index_id=g.index_id, edition=g.edition)
             for g in results if g.source_table is not None]
    if not parts:
        return pd.DataFrame(columns=INDICATOR_TABLE_COLS)
    return pd.concat(parts, ignore_index=True)[INDICATOR_TABLE_COLS]


def print_scope_check(summary: pd.DataFrame) -> None:
    """Spec 2.2: list the index editions whose scope_check is `disagree` (a disagreement stops nothing)."""
    counts = summary['scope_check'].replace('', '(not computed)').value_counts()
    print('Scope check (score_only vs the test of Batch 5): ' + ', '.join(f'{n} {k}' for k, n in counts.items()))
    dis = summary[summary['scope_check'] == 'disagree']
    if dis.empty:
        print('   No index edition disagrees.')
    for r in dis.itertuples():
        print(f'   DISAGREE {r.vintage_code:<11} score_only {r.score_only:<4} test of Batch 5 {r.scope:<13} '
              f'-> scope in force {r.scope_in_force} (to review)')


def write_gate_summary(gates: list[GateResult], locator, out_dir, run_time, min_share: float, flat=False,
                       factory=None) -> tuple[Path, Path]:
    """Gate_Summary_<date>.xlsx as in b5.write_gate_summary with the Batch 6 columns, and Source_Types_<date>.xlsx
    beside it (first sheet = the indicator table, as acceptance/check_source_fields.py reads it)."""
    from utils.excel_functions import write_dataframes_to_excel
    from utils.run_stamp import output_path, ensure_new
    summary = gate_summary(gates, factory)
    check = b5.compare_with_reference(summary, locator.config_dir / b5.REFERENCE_GATE_CSV)
    findings = pd.concat([b3.findings_table(g).assign(vintage_code=g.vintage_code) for g in gates] or [pd.DataFrame()],
                         ignore_index=True)
    if not findings.empty:
        findings = findings[['vintage_code'] + [c for c in findings.columns if c != 'vintage_code']]
    info = pd.DataFrame([('Run time', run_time.isoformat(sep=' ', timespec='seconds')),
                         ('Architecture', b3.ARCHITECTURE_VERSION),
                         ('Scope rule', b5.RULE),
                         ('min_share', f'{min_share} ({locator.config_dir / b5.SCOPE_PARAMETERS_CSV})'),
                         ('Source fields rule', RULE),
                         ('Allowed values', str(locator.config_dir / SOURCE_FIELD_VALUES_CSV)),
                         ('Manifest', str(locator.config_dir / b3.MANIFEST_CSV)),
                         ('Files read from', f'{locator.drive_root} (Google Drive for Desktop), by Drive file ID'),
                         ('Reference', str(locator.config_dir / b5.REFERENCE_GATE_CSV))],
                        columns=['Field', 'Value'])
    fmt = dict(freeze_header=True, autofit_columns=True, header_bold=True, add_borders=True, add_autofilter=True,
               index=False)
    path = output_path(out_dir, 'Gate_Summary', run_time, flat)
    ensure_new(path, flat)
    write_dataframes_to_excel({b3.GATE_SHEET: summary, 'Reference check': check, 'Findings': findings,
                               'Manifest files': locator.status(), 'Run Info': info}, output_path=path, **fmt)
    table_path = output_path(out_dir, 'Source_Types', run_time, flat)
    ensure_new(table_path, flat)
    write_dataframes_to_excel({INDICATOR_SHEET: indicator_table(gates), 'Run Info': info},
                              output_path=table_path, **fmt)
    b5.print_reference_check(check)
    print_scope_check(summary)
    return path, table_path


# ---------------------------------------------------------------------------
# Profile rows: source_type joined by identifier (spec 3.5; nothing else of the row changes)
# ---------------------------------------------------------------------------
def add_source_type(df: pd.DataFrame, source_types: dict | None, after: str = 'KPI ID') -> pd.DataFrame:
    """df plus a column source_type right after `after`, joined by identifier (norm_id); '' when not set."""
    out = df.copy()
    if SOURCE_TYPE_COL in out.columns:
        out = out.drop(columns=SOURCE_TYPE_COL)
    st = source_types or {}
    values = out[after].map(lambda v: st.get(norm_id(v), '')) if len(out) else pd.Series(dtype=object)
    out.insert(out.columns.get_loc(after) + 1, SOURCE_TYPE_COL, values)
    return out


def write_country_sheets_to_excel(metadata_automated, kpi_year, diagnosis_assessment_template, country_iso_list,
                                  quality_cols, static_tables, source_types, output_path='output.xlsx',
                                  index_title=None, title=None, skip_missing=True, **kwargs):
    """utils.excel_functions.write_country_sheets_to_excel with source_type in the 'Country Level' table (after
    KPI ID). The General Overview is computed on the table without it, as before."""
    from utils import excel_functions as ef
    from utils.formatting_functions import profile_country_kpi_tbl, profile_country_kpi_summary
    used_names, written = set(), 0
    with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
        for country_iso in country_iso_list:
            tbl = profile_country_kpi_tbl(metadata_automated, country_iso, quality_cols, kpi_year)
            if tbl.empty and skip_missing:
                print(f'  ! skipped {country_iso}: no rows in metadata')
                continue
            overview = profile_country_kpi_summary(tbl, diagnosis_assessment_template)
            table_dict = {**static_tables,
                          f'{country_iso} General Overview': overview,
                          f'Country Level - {country_iso}': add_source_type(tbl, source_types)}
            ef._write_tables_to_sheet(writer, table_dict, sheet_name=ef._unique_sheet_name(country_iso, used_names),
                                      index_title=index_title, title=title, **kwargs)
            written += 1
    print(f"Saved: {output_path} ({written} sheet{'s' if written != 1 else ''})")


# ---------------------------------------------------------------------------
# Run Info
# ---------------------------------------------------------------------------
def drive_ids(gate: GateResult) -> dict:
    """b5.drive_ids plus the source metadata file."""
    out = b5.drive_ids(gate)
    if getattr(gate, 'source_record', None) is not None:
        out[SOURCE_ROLE] = gate.source_record.source_id
    return out


def scope_info(gate: GateResult, min_share: float) -> list[tuple[str, str]]:
    """Run Info rows: the scope of Batch 5, then the source fields of Batch 6."""
    rows = b5.scope_info(gate, min_share)
    x = getattr(gate, 'index_fields', None) or {}
    if x:
        rows += [('Source fields rule', RULE),
                 ('score_only', x['score_only'] or '(not tagged)'),
                 ('score_reason', x['score_reason']),
                 ('score_scale', x['score_scale']),
                 ('Scope in force', f"{x['scope_in_force']} (scope_check {x['scope_check']})"),
                 ('Source types', gate.source_detail)]
    return rows


def run_info_df(manifest: dict) -> pd.DataFrame:
    """b5.run_info_df with the source metadata file named."""
    df = b5.run_info_df(manifest)
    df['Field'] = df['Field'].str.replace(rf'^{SOURCE_ROLE}\b', 'Source metadata file', regex=True)
    return df


# ---------------------------------------------------------------------------
# Batch loop (metadata_v1.6.py, --inputs manifest): b5.run_manifest_batch with the source fields
# ---------------------------------------------------------------------------
def run_manifest_batch(run_index, args, script_file, version: str, stamp_inputs=None, stamp_options=None) -> int:
    """Scope test, source fields and gate for every selected index-edition, the DQP for the runnable ones, the gate
    summary and the indicator table."""
    import time
    import traceback
    from datetime import datetime
    from utils.run_stamp import file_input, make_run_manifest
    from utils.runner import base_options

    config_dir = args.data_root / b3.CONFIG_DIRNAME
    try:
        factory = b3.get_factory(config_dir)
        check_config(config_dir)
        min_share = b5.read_min_share(config_dir)
        allowed = read_allowed(config_dir)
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
    print(f"Scope rule:        {b5.RULE}, min_share {min_share}")
    print(f"Source fields:     {RULE}, allowed values {Path(factory.config_dir) / SOURCE_FIELD_VALUES_CSV}")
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
            gr = run_gate(factory, locator, ie, min_share, allowed)
        except Exception as exc:      # a reader / pre-check failure stops this index-edition only
            traceback.print_exc()
            gr = GateResult(status=GATE_ERROR, error=f'{type(exc).__name__}: {exc}', index_id=ie['index_id'],
                            edition=ie['edition'], vintage_code=ie['vintage_code'], index_name=name)
        gates.append(gr)
        print_gate(gr)
        if gr.status == OUT_OF_SCOPE:
            results.append((name, ie['vintage_code'], 'OUT OF SCOPE', scope_note(gr)))
            continue
        if not gr.runnable:
            label = {b3.INPUT_NOT_FOUND: 'NOT FOUND', GATE_ERROR: 'FAILED'}.get(gr.status, 'BLOCKED')
            detail = ('file cannot be read on G: (see --list)' if gr.status == b3.INPUT_NOT_FOUND
                      else gr.error or f'gate {gr.status}: ' + b3._open_findings_text(gr)[:100])
            results.append((name, ie['vintage_code'], label, detail))
            continue
        if args.gate_only:
            results.append((name, ie['vintage_code'], 'gate only',
                            f"gate {gr.status}, {gr.index_fields.get('scope_in_force', gr.scope)}"))
            continue
        inputs = [file_input(b3.INPUT_ROLE_LABELS.get(role, role), p) for role, p in gr.paths.items()]
        if gr.metadata_path is not None:
            inputs.append(file_input(b5.METADATA_ROLE, gr.metadata_path))
        if gr.source_path is not None:
            inputs.append(file_input(SOURCE_ROLE, gr.source_path))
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
    summary_path, table_path = write_gate_summary(gates, locator, args.out_dirs['metadata'], run_time, min_share,
                                                  args.flat, factory=factory)
    print(f"Gate summary: {summary_path}")
    print(f"Source types: {table_path}")

    print('\n' + '=' * 70 + '\nBATCH SUMMARY\n' + '=' * 70)
    for name, vc, status, detail in results:
        print(f'{name:<14} {vc:<11} {status:<12} {detail}')
    counts = pd.Series([s for _, _, s, _ in results]).value_counts().to_dict()
    print('\n' + ', '.join(f'{v} {k}' for k, v in counts.items()))
    return 1 if counts.get('FAILED') else 0
