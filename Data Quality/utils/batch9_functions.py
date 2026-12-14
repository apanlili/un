"""
Batch 9 (DQP Batch 9, release 1.1 of 8 Dec 2026; Changes/Batch_9/DQP_Batch9_release1.1_2026-12-08/SPECIFICATION.md).

Used by 'Metadata Automation v1.9.ipynb' and metadata_v1.9.py. Kept apart from the Batch 1-8 utils so that v1.8 and
older are unchanged.

- Countries not covered by the index (section 3): a row of the provenance file with table = structure, id = the index
  id of the edition and provenance_code = not_applicable, at any stage. The rows of these countries are removed from
  the raw and historical data before any computation: they are in no output and no count. not_applicable rows of
  other structure nodes are ignored.
- Declared estimates at the score stage (section 4): group_mean or publisher_imputed at the score stage on an empty
  received value of the raw stage -> declared = estimate (Batch 8: group_mean only, on the score row's own value).
- Carried-forward values (section 5, release 1.1): carried_since = the earliest year from which the country's series
  (after the factor) holds the figure of the year used without a gap, figures compared at 15 significant digits;
  carried_forward = yes when it is filled. A or B cells with a year used only.
- Five columns on the country's series (section 6): first_year_at_source, latest_value_at_source,
  closest_value_at_source / closest_year_at_source (difference rounded to 10 decimals; ties -> the more recent year),
  later_at_source.
- Inputs: manifest 2026-12-08b; ODPI 2022 out of scope by its source metadata (code of Batches 6 and 7, unchanged).
"""
from __future__ import annotations

from dataclasses import dataclass, fields, replace
from pathlib import Path

import numpy as np
import pandas as pd

from utils import batch3_functions as b3
from utils import batch5_functions as b5
from utils import batch6_functions as b6
from utils import batch8_functions as b8
from utils.batch8_functions import _kpi, _empty

RULE = 'DQP Batch 9 release 1.1 (2026-12-08)'
STRUCTURE_TABLE = 'structure'
ESTIMATE_CODES_SCORE = {'group_mean', 'publisher_imputed'}     # Batch 8: {'group_mean'}
SIG_DIGITS = 15                       # carried_since: figures compared at 15 significant digits (release 1.1)
CLOSEST_DECIMALS = 10                 # closest value: differences rounded to 10 decimals, so that ties are exact
YES = 'yes'

# Columns added to the Metadata_automated sheet (after those of Batch 8)
METADATA_COLS_B9 = ['carried_forward', 'carried_since', 'first_year_at_source', 'latest_value_at_source',
                    'closest_value_at_source', 'closest_year_at_source', 'later_at_source']


# ---------------------------------------------------------------------------
# 1. Provenance file: countries not covered (section 3), declarations (section 4)
# ---------------------------------------------------------------------------
def _read_provenance(path: str | Path) -> pd.DataFrame:
    return pd.read_excel(path, sheet_name=b8.PROVENANCE_SHEET, dtype=object)


def not_covered_countries(provenance: pd.DataFrame, index_id: str) -> list:
    """ISO codes for which the publisher declares the index itself not applicable: table = structure, id = index id,
    provenance_code = not_applicable, at any stage."""
    p = provenance
    for c in ('table', 'id', 'provenance_code', 'ISO'):
        if c not in p.columns:
            raise ValueError(f'provenance sheet: column {c!r} missing')
    sel = ((p['table'].astype(str).str.strip() == STRUCTURE_TABLE)
           & (p['id'].map(_kpi) == str(index_id).strip())
           & (p['provenance_code'].astype(str).str.strip() == b8.NOT_APPLICABLE))
    return sorted(set(p.loc[sel, 'ISO'].astype(str).str.strip().str.upper()) - {''})


def read_declarations(provenance: pd.DataFrame) -> pd.DataFrame:
    """b8.read_declarations with the rule of Batch 9, section 4: group_mean or publisher_imputed at the score stage on
    an empty received value of the raw stage -> estimate. The other declarations are those of Batch 8."""
    p = provenance
    need = ['ISO', 'id', 'stage', 'value_received', 'override_value', 'effective_value', 'provenance_code', 'table']
    missing = [c for c in need if c not in p.columns]
    if missing:
        raise ValueError(f'provenance sheet: columns missing {missing}')
    p = p[p['table'].astype(str).str.strip() == 'KPI']
    rows = []
    for (kpi, iso), g in p.groupby([p['id'].map(_kpi), p['ISO'].astype(str).str.strip().str.upper()], sort=False):
        st = {str(s).strip().lower(): r for s, r in zip(g['stage'], g.to_dict('records'))}
        raw, score = st.get('raw'), st.get('score')
        code = {k: str(r['provenance_code']).strip() for k, r in st.items()}
        na_override = any(str(r['override_value']).strip().lower() == 'n/a' for r in (raw, score) if r is not None)
        raw_empty = raw is None or _empty(raw.get('value_received'))      # the received value = the raw stage's
        declared, calc = '', np.nan
        if b8.NOT_APPLICABLE in (code.get('raw'), code.get('score')) or na_override:
            declared = b8.NOT_APPLICABLE
        elif raw_empty and (code.get('raw') in b8.ESTIMATE_CODES_RAW or code.get('score') in ESTIMATE_CODES_SCORE):
            declared = b8.ESTIMATE
        elif not raw_empty and code.get('raw') in b8.CALCULATION_CODES:
            declared, calc = b8.CALCULATION_VALUE, pd.to_numeric(raw['effective_value'], errors='coerce')
        if declared:
            rows.append({'KPI ID': kpi, 'ISO': iso, 'declared': declared, 'calculation_value': calc})
    return pd.DataFrame(rows, columns=['KPI ID', 'ISO', 'declared', 'calculation_value'])


def drop_not_covered(df: pd.DataFrame, isos) -> pd.DataFrame:
    """Rows of the countries the index does not cover removed (section 3: before any computation)."""
    if not isos:
        return df
    return df[~df['ISO'].astype(str).str.strip().str.upper().isin(set(isos))].reset_index(drop=True)


NOT_COVERED_REASON = 'not covered by the index edition (the publisher declares the index not applicable)'


def coverage_with_reason(coverage: pd.DataFrame, isos) -> pd.DataFrame:
    """Coverage table: a requested country that the index does not cover gets the reason of section 3."""
    if not isos or coverage is None or coverage.empty:
        return coverage
    cov = coverage.copy()
    sel = cov['ISO'].astype(str).str.upper().isin(set(isos)) & (cov['reason'].fillna('') == '')
    cov.loc[sel, 'reason'] = NOT_COVERED_REASON
    return cov


# ---------------------------------------------------------------------------
# 2. Carried-forward values and the country's series (sections 5 and 6)
# ---------------------------------------------------------------------------
def same_figure(a: float, b: float) -> bool:
    """Two figures of the source are the same at 15 significant digits (release 1.1, section 5)."""
    return float('%.*G' % (SIG_DIGITS, a)) == float('%.*G' % (SIG_DIGITS, b))


def carried_since(series: dict, year: int):
    """Earliest year from which the series holds the figure of `year` without a gap; None when it is `year` itself."""
    v = series[year]
    y = year
    while (y - 1) in series and same_figure(series[y - 1], v):
        y -= 1
    return y if y < year else None


def closest(series_years: np.ndarray, series_values: np.ndarray, value: float):
    """(figure, year) of the series closest to value; differences rounded to 10 decimals; ties -> the more recent."""
    d = np.round(np.abs(series_values - value), CLOSEST_DECIMALS)
    best = d.min()
    i = int(np.flatnonzero(d == best)[-1])         # series sorted by year: the last tie is the most recent
    return float(series_values[i]), int(series_years[i])


def _series(historical_kpi_data_long: pd.DataFrame, comparison_factors=None) -> dict:
    """{(KPI, ISO): (years sorted, values)} of the figures of the historical file, after the factor."""
    h = historical_kpi_data_long[['KPI ID', 'ISO', 'year_historical_automated', 'data_historical_automated']].copy()
    h['_v'] = pd.to_numeric(b3.comparison_values(h, comparison_factors), errors='coerce').astype(float)
    h['_y'] = pd.to_numeric(h['year_historical_automated'], errors='coerce')
    h = h[h['_v'].notna() & h['_y'].notna()]
    h['_k'] = h['KPI ID'].map(_kpi)
    h['_i'] = h['ISO'].astype(str).str.strip().str.upper()
    dup = h.duplicated(['_k', '_i', '_y'])
    if dup.any():
        print(f'⚠️ Batch 9: {int(dup.sum())} (KPI, country, year) figures written twice in the historical file; '
              f'the last one is used')
        h = h[~h.duplicated(['_k', '_i', '_y'], keep='last')]
    h = h.sort_values(['_k', '_i', '_y'])
    out = {}
    for (k, i), g in h.groupby(['_k', '_i'], sort=False):
        out[(k, i)] = (g['_y'].astype(int).to_numpy(), g['_v'].to_numpy())
    return out


def add_series_columns(metadata_automated: pd.DataFrame, historical_kpi_data_long: pd.DataFrame,
                       comparison_factors=None) -> pd.DataFrame:
    """After b8.add_page_columns: carried_forward, carried_since (section 5), first_year_at_source,
    latest_value_at_source, closest_value_at_source, closest_year_at_source, later_at_source (section 6)."""
    m = metadata_automated.copy()
    series = _series(historical_kpi_data_long, comparison_factors)
    keys = list(zip(m['KPI ID'].map(_kpi), m['ISO'].astype(str).str.strip().str.upper()))
    value = pd.to_numeric(m['data_report'], errors='coerce').astype(float).to_numpy()
    year_used = pd.to_numeric(m['year_inferred'], errors='coerce').astype(float).to_numpy()
    matched = (m['page_category'].isin(['A', 'B']) & (m['match'] != b8.CAP)).to_numpy() & ~np.isnan(year_used)

    n = len(m)
    first_y, latest_v, close_v, close_y, since = (np.full(n, np.nan) for _ in range(5))
    later = np.zeros(n, bool)
    for r, key in enumerate(keys):
        s = series.get(key)
        if s is None:
            continue
        ys, vs = s
        first_y[r], latest_v[r] = ys[0], vs[-1]
        if not np.isnan(value[r]):
            close_v[r], close_y[r] = closest(ys, vs, value[r])
        if matched[r]:
            y = int(year_used[r])
            later[r] = ys[-1] > y
            d = dict(zip(ys.tolist(), vs.tolist()))
            if y in d:
                c = carried_since(d, y)
                since[r] = np.nan if c is None else c
            else:
                print(f'⚠️ Batch 9: year used {y} not in the series of {key}')
    m['carried_since'] = since
    m['carried_forward'] = np.where(~np.isnan(since), YES, '')
    m['first_year_at_source'] = first_y
    m['latest_value_at_source'] = latest_v
    m['closest_value_at_source'] = close_v
    m['closest_year_at_source'] = close_y
    m['later_at_source'] = np.where(later, YES, '')
    for c in ('carried_forward', 'later_at_source'):
        m[c] = m[c].astype(object)
    return m


def print_summary(metadata_automated: pd.DataFrame, not_covered=()) -> None:
    m = metadata_automated
    print(f"Batch 9 ({RULE}): carried_forward {int((m['carried_forward'] == YES).sum())}, "
          f"later_at_source {int((m['later_at_source'] == YES).sum())}, "
          f"closest value on {int(m['closest_value_at_source'].notna().sum())} of {len(m)} cells; "
          f"countries not covered: {len(not_covered)}" + (f" ({' '.join(not_covered)})" if not_covered else ''))


# ---------------------------------------------------------------------------
# 3. Gate: the gate of Batch 8, then the provenance file read with the rules of Batch 9
# ---------------------------------------------------------------------------
@dataclass
class GateResult(b8.GateResult):
    not_covered: tuple = ()

    @classmethod
    def extend(cls, gr, **more) -> 'GateResult':
        return cls(**{f.name: getattr(gr, f.name) for f in fields(b8.GateResult)}, **more)


def run_gate(factory, locator, ie: dict, min_share: float, allowed: dict) -> GateResult:
    """b8.run_gate; then the provenance file (when the manifest names one) gives the declarations by the rule of
    Batch 9 and the countries not covered by the index."""
    gr = GateResult.extend(b8.run_gate(factory, locator, ie, min_share, allowed))
    if not gr.runnable or gr.provenance_path is None:
        return gr
    try:
        prov = _read_provenance(gr.provenance_path)
        return replace(gr, declarations=read_declarations(prov),
                       not_covered=tuple(not_covered_countries(prov, ie['index_id'])))
    except Exception as exc:
        return replace(gr, status=b6.GATE_ERROR,
                       error=f"provenance file '{gr.provenance_path.name}': {type(exc).__name__}: {exc}")


def print_gate(gr: GateResult) -> None:
    b8.print_gate(gr)
    if gr.runnable and gr.not_covered:
        print(f"   Batch 9: {len(gr.not_covered)} countries not covered by the index (no row): {' '.join(gr.not_covered)}")


def scope_info(gate: GateResult, min_share: float) -> list:
    """Run Info rows of Batches 5 to 8 plus the rule of Batch 9 and the countries not covered."""
    return b8.scope_info(gate, min_share) + [
        ('Batch 9 rule', RULE),
        ('Countries not covered by the index', ' '.join(gate.not_covered) or 'none')]


# ---------------------------------------------------------------------------
# 4. Vintage codes of the editions added by Batch 9
# ---------------------------------------------------------------------------
def index_editions(factory) -> list[dict[str, str]]:
    """b3.index_editions; an edition that is not in the gate reference of Batch 3 (current23_gate_status_v1.5.csv:
    the 23 editions of that batch) is named after another edition of the same index there: 1032/2023 -> SDI_2023
    (b3 would give '1032_2023'). The code names the UCE bounds vintage and the --index selection."""
    rows = b3.index_editions(factory)
    acronym = {}
    for (i, e), code in b3._vintage_codes(factory).items():
        if str(code).endswith(f'_{e}'):
            acronym.setdefault(i, str(code)[:-len(f'_{e}')])
    for r in rows:
        if r['vintage_code'] == f"{r['index_id']}_{r['edition']}" and r['index_id'] in acronym:
            r['vintage_code'] = f"{acronym[r['index_id']]}_{r['edition']}"
    return rows


def select_index_editions(factory, wanted=None) -> list[dict[str, str]]:
    """b3.select_index_editions on index_editions of Batch 9 (index name, id, vintage code or id/edition)."""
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


# ---------------------------------------------------------------------------
# 5. Batch loop (metadata_v1.9.py, --inputs manifest): b8.run_manifest_batch with the gate of Batch 9
# ---------------------------------------------------------------------------
def run_manifest_batch(run_index, args, script_file, version: str, stamp_inputs=None, stamp_options=None,
                       on_out_of_scope=None) -> int:
    import time
    import traceback
    from datetime import datetime
    from utils.run_stamp import file_input, make_run_manifest
    from utils.runner import base_options

    config_dir = args.data_root / b3.CONFIG_DIRNAME
    try:
        factory = b3.get_factory(config_dir)
        b6.check_config(config_dir)
        b8.check_config(config_dir)
        min_share = b5.read_min_share(config_dir)
        allowed = b6.read_allowed(config_dir)
        locator = b8.DriveLocator(factory, args.drive_root)
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(exc)
        return 2
    try:
        todo = select_index_editions(factory, args.index)          # Batch 9: vintage codes of the new editions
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
    print(f"Source fields:     {b6.RULE}")
    print(f"Batch 8:           {b8.RULE}; {b8.FACTORS_CSV}, {b8.NOT_RECONCILED_CSV} in {factory.config_dir}")
    print(f"Batch 9:           {RULE}")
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
        except Exception as exc:
            traceback.print_exc()
            gr = GateResult(status=b6.GATE_ERROR, error=f'{type(exc).__name__}: {exc}', index_id=ie['index_id'],
                            edition=ie['edition'], vintage_code=ie['vintage_code'], index_name=name)
        gates.append(gr)
        print_gate(gr)
        if gr.status == b6.OUT_OF_SCOPE:
            detail = b6.scope_note(gr)
            if on_out_of_scope is not None and not args.gate_only:   # e.g. the score-only notice of the audit page
                detail += ''.join(f'  {Path(w).name}' for w in (on_out_of_scope(gr, args) or []))
            results.append((name, ie['vintage_code'], 'OUT OF SCOPE', detail))
            continue
        if not gr.runnable:
            label = {b3.INPUT_NOT_FOUND: 'NOT FOUND', b6.GATE_ERROR: 'FAILED'}.get(gr.status, 'BLOCKED')
            detail = ('file cannot be read on G: (see --list)' if gr.status == b3.INPUT_NOT_FOUND
                      else gr.error or f'gate {gr.status}: ' + b3._open_findings_text(gr)[:100])
            results.append((name, ie['vintage_code'], label, detail))
            continue
        if args.gate_only:
            results.append((name, ie['vintage_code'], 'gate only',
                            f"gate {gr.status}, {gr.index_fields.get('scope_in_force', gr.scope)}"
                            + (f", {len(gr.not_covered)} countries not covered" if gr.not_covered else '')))
            continue
        inputs = [file_input(b3.INPUT_ROLE_LABELS.get(role, role), p) for role, p in gr.paths.items()]
        for role, p in ((b5.METADATA_ROLE, gr.metadata_path), (b6.SOURCE_ROLE, gr.source_path),
                        ('provenance', gr.provenance_path)):
            if p is not None:
                inputs.append(file_input(role, p))
        inputs += [file_input(f, config_dir / f) for f in b8.CONFIG_FILES]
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
    summary_path, table_path = b6.write_gate_summary(gates, locator, args.out_dirs['metadata'], run_time, min_share,
                                                     args.flat, factory=factory)
    print(f"Gate summary: {summary_path}")
    print(f"Source types: {table_path}")

    print('\n' + '=' * 70 + '\nBATCH SUMMARY\n' + '=' * 70)
    for name, vc, status, detail in results:
        print(f'{name:<14} {vc:<11} {status:<12} {detail}')
    counts = pd.Series([s for _, _, s, _ in results]).value_counts().to_dict()
    print('\n' + ', '.join(f'{v} {k}' for k, v in counts.items()))
    return 1 if counts.get('FAILED') else 0
