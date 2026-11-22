"""Pre-check bridge (v1.3): the gate runs the universal pre-check on the manifest-selected files.

v1.0 applied approved rules to findings that the caller had to supply. With no findings supplied, only the
manifest was checked and every product with one file per role passed. This module produces the findings from the
data, applies the approved rules, and hands the approved comparison factors to the DQP engine.

    bundle, precheck = prepare_checked(factory, index_id, edition, file_loader)

file_loader(records) must return a dict with
    simulator_long   DataFrame ISO, KPI, v            (as read; values not converted)
    historical_long  DataFrame ISO, KPI, year, h      (as read; values not converted)
    reader_notes     list of str from the historical reader (optional)
plus any of simulator_data, historical_data, metadata, kpi_list for the DQP engine.

Rules:
- every pre-check item of severity review becomes a REVIEW finding, every refuse item a HOLD finding;
- a non-numeric token in the historical file is one finding per distinct token (an approved missing token or
  numeric shorthand passes; anything else stays REVIEW);
- a detected scale factor passes only when an approved rule exists for that KPI AND the factor in the rule
  equals the factor detected from the data (regression condition); the approved factor is then returned in
  bundle.comparison_factors. An approved rule whose factor is no longer detected is a REVIEW
  (APPROVED_SCALE_RULE_NOT_CONFIRMED): the rule is not applied blindly;
- a KeyID-year pair on more than one historical row with different values is a HOLD.
- genuine country-specific defects (a column without a code, an unknown code, one code for two entities, a unit that differs for one country) do not block the index-edition: the country is listed in bundle.blocked_countries and gets no profile until the finding is closed;
- an isolated numerical equality with another country's history is diagnostic only. It does NOT block the country and is not evidence of copying or publisher vintage. Only a coherent systematic `rows shifted` pattern is blocking at the integrity-check level;
Source values are never changed.
"""
from __future__ import annotations
import json, re
import numpy as np
import pandas as pd
from .core import Finding, parse_numeric_token, combine_status

COUNTRY_SCOPED = {'country column without a code', 'country code not recognised', 'one code for two entities',
                  'unit differs for one country', 'country appears twice in the file'}

ROLE_OF = {'simulator': 'raw_input', 'historical': 'historical_data'}


def _code(check):
    return re.sub(r'[^A-Z0-9]+', '_', str(check).upper()).strip('_')


def _tokens(series):
    out = {}
    for x in series:
        if x is None or (isinstance(x, float) and np.isnan(x)):
            continue
        if isinstance(x, str):
            t = x.strip()
            try:
                float(t)
            except ValueError:
                out[t] = out.get(t, 0) + 1
    return out


def _comparison_copy(df, col, role, idx, ed, executable_rules):
    """Copy of a long table in which the cells holding an APPROVED numeric shorthand (1.4K) carry the parsed number.
    Returns (copy, number of cells parsed). Without an approved rule for the role, nothing is parsed (v1.5)."""
    if executable_rules is None:
        return df, 0
    out, n = df, 0
    for t in _tokens(df[col]):
        parsed, st = parse_numeric_token(t)
        if st != 'numeric_shorthand':
            continue
        f, _ = executable_rules.apply(Finding('VALUE_NOT_NUMERIC', 'REVIEW', idx, ed, role, key=t), {'token': t})
        if f.status != 'PASS_APPROVED_RULE':
            continue
        if out is df:
            out = df.copy(); out[col] = out[col].astype(object)
        mask = out[col].map(lambda x: isinstance(x, str) and x.strip() == t)
        out.loc[mask, col] = parsed; n += int(mask.sum())
    return out, n


def approved_provisional_ids(config_dir, index_id):
    """Provisional KPI identifiers approved for this index (config/approved_provisional_kpi_ids.csv). They are valid
    identifiers; the KPIs are kept in every comparison (decision of 16 Nov 2026, v1.5)."""
    import csv, os
    p = os.path.join(config_dir, 'approved_provisional_kpi_ids.csv')
    if not os.path.exists(p):
        return []
    with open(p, newline='', encoding='utf-8-sig') as f:
        return [r['kpi'] for r in csv.DictReader(f) if r['index_id'] == str(index_id)]


KPI_SCOPED = 'KPI_IN_SIMULATOR_NOT_IN_HISTORICAL_FILE'   # reported for that KPI only; the index-edition runs


def approved_factor_rules(executable_rules, index_id, edition):
    out = {}
    for r in executable_rules.rows:
        if (r.get('trigger_code') == 'SCALE_FACTOR_BETWEEN_FILES' and r.get('status', '').upper() == 'APPROVED'
                and r.get('index_id') == str(index_id) and r.get('edition') in ('', str(edition)) and r.get('key')):
            p = json.loads(r.get('parameter_json') or '{}')
            if 'factor' in p:
                out[str(r['key'])] = (float(p['factor']), r['rule_id'])
    return out


def precheck_findings(sim_long, hist_long, index_id, edition, executable_rules=None, reader_notes=None, run_kwargs=None):
    from dqp_precheck import run
    idx, ed = str(index_id), str(edition)
    F, C = [], {}

    def add(f, ctx=None):
        if ctx:
            C[len(F)] = ctx
        F.append(f)

    for t, n in sorted(_tokens(hist_long['h']).items()):
        add(Finding('VALUE_NOT_NUMERIC', 'REVIEW', idx, ed, 'historical_data', key=t,
                    message=f'historical file: {n} cells hold "{t}"'), {'token': t})
    for t, n in sorted(_tokens(sim_long['v']).items()):
        add(Finding('VALUE_NOT_NUMERIC', 'REVIEW', idx, ed, 'raw_input', key=t,
                    message=f'simulator file: {n} cells hold "{t}"'), {'token': t})
    for note in reader_notes or []:
        if 'KeyID-year pair' in note:
            add(Finding('CONFLICTING_HISTORICAL_SERIES', 'HOLD', idx, ed, 'historical_data', message=note))
        elif note.startswith('SCHEMA DEFECT'):
            add(Finding('HISTORICAL_SCHEMA_DEFECT', 'REVIEW', idx, ed, 'historical_data', message=note))
        elif 'rows swapped' in note:
            add(Finding('HISTORICAL_FILE_LAYOUT', 'REVIEW', idx, ed, 'historical_data', message=note))

    sim_cmp, n_s = _comparison_copy(sim_long, 'v', 'raw_input', idx, ed, executable_rules)
    hist_cmp, n_h = _comparison_copy(hist_long, 'h', 'historical_data', idx, ed, executable_rules)
    res = run(sim_cmp, hist_cmp, index_id=idx, edition=int(ed), **(run_kwargs or {}))
    res.meta['shorthand_cells_parsed_for_comparison'] = {'raw_input': n_s, 'historical_data': n_h}
    kp = res.kpis.set_index('KPI')
    detected = {str(k): float(f) for k, f in kp['scale_factor'].dropna().items() if float(f) != 1.0}
    approved = approved_factor_rules(executable_rules, idx, ed) if executable_rules else {}
    factors = {}
    for k, f in detected.items():
        if k in approved and np.isclose(approved[k][0], f):
            factors[k] = f
            add(Finding('SCALE_FACTOR_BETWEEN_FILES', 'REVIEW', idx, ed, 'historical_data', key=k,
                        message=f'index value = source value x {f:g}; detected from the data'))
        elif k in approved:
            add(Finding('APPROVED_SCALE_RULE_NOT_CONFIRMED', 'REVIEW', idx, ed, 'historical_data', key=k,
                        message=f'rule {approved[k][1]} approves x {approved[k][0]:g}; the data now give x {f:g}'))
        else:
            add(Finding('SCALE_FACTOR_CANDIDATE', 'REVIEW', idx, ed, 'historical_data', key=k,
                        message=f'index value = source value x {f:g}; detected, not approved'))
    for k, (f, rid) in approved.items():
        if k not in detected and k in kp.index:
            add(Finding('APPROVED_SCALE_RULE_NOT_CONFIRMED', 'REVIEW', idx, ed, 'historical_data', key=k,
                        message=f'rule {rid} approves x {f:g}; no factor is detected in the current files'))
    skip = {'scale factor between files', 'value not numeric'}
    for i in res.issues.itertuples():
        if i.severity not in ('review', 'refuse') or i.check in skip:
            continue
        role = 'raw_input' if str(i.detail).startswith('simulator') or '(simulator)' in i.check else 'historical_data'
        country = ''
        if i.check in COUNTRY_SCOPED:
            m = re.match(r'^([A-Z]{3}):', str(i.detail))
            iso = i.ISO if isinstance(i.ISO, str) and re.fullmatch(r'[A-Z]{3}', i.ISO) else None
            country = iso or (m.group(1) if m else '')
        add(Finding(_code(i.check), 'HOLD' if i.severity == 'refuse' else 'REVIEW', idx, ed, role,
                    key=str(i.KPI or i.ISO or ''), message=str(i.detail)[:400], country=country))
    return F, C, factors, res


def prepare_checked(factory, index_id, edition, file_loader, run_kwargs=None):
    """Authority gate, then the pre-check on the manifest-selected files, then the approved rules.
    Returns (bundle, pre-check result or None)."""
    b0 = factory.prepare(index_id, edition)
    if b0.gate_status in ('REVIEW', 'HOLD'):
        return b0, None
    roles = ('raw_input', 'historical_data')
    records = {r: factory.manifest.authoritative(index_id, edition, r) for r in roles}
    # v1.5: when the manifest names a file with the role source_questions (WBL 2.0: the raw file holds scores, the
    # history holds the answers to the questions), the comparison with the history is made through that file.
    try:
        records['source_questions'] = factory.manifest.authoritative(index_id, edition, 'source_questions')
    except KeyError:
        pass
    loaded = file_loader(records)
    sim_cmp = loaded.get('comparison_long')
    through_questions = sim_cmp is not None
    if sim_cmp is None:
        sim_cmp = loaded['simulator_long']
    prov = set(approved_provisional_ids(getattr(factory, 'config_dir', '') or '', index_id))
    F, C, factors, res = precheck_findings(sim_cmp, loaded['historical_long'], index_id, edition,
                                           factory.executable_rules, loaded.get('reader_notes'), run_kwargs)
    b = factory.prepare(index_id, edition, precheck_findings=F, finding_contexts=C, file_loader=lambda _r: loaded)
    # v1.5 (decisions of 16 Nov 2026): an approved provisional identifier is a valid identifier; a KPI of the
    # simulator with no historical series is reported for that KPI only (REVIEW, answer needed) and does not stop
    # the index-edition.
    from dataclasses import replace as _replace
    fixed = []
    for f in b.findings:
        if f.code == 'KPI_ID_NOT_VALID' and f.status == 'REVIEW' and str(f.key) in prov:
            f = _replace(f, status='PASS', message=f'approved provisional identifier: {f.key}')
        elif f.code == KPI_SCOPED and f.status == 'REVIEW':
            f = _replace(f, message='indicator missing from the historical file (answer needed); reported for this KPI only')
        fixed.append(f)
    b.findings = fixed
    kpi_missing = sorted({str(f.key) for f in b.findings if f.code == KPI_SCOPED and f.status == 'REVIEW'})
    blocked = {}
    for f in b.findings:
        if f.country and f.status in ('REVIEW', 'HOLD'):
            blocked.setdefault(f.country, []).append(f'{f.code}: {f.message[:160]}')
    index_level = [f for f in b.findings if not ((f.country or f.code == KPI_SCOPED) and f.status in ('REVIEW', 'HOLD'))]
    status = combine_status(index_level)
    if b.gate_status in ('REVIEW', 'HOLD') and status not in ('REVIEW', 'HOLD'):
        # only country-scoped findings remain: the index-edition runs, without the blocked countries
        all_findings = b.findings
        b = factory.prepare(index_id, edition, file_loader=lambda _r: loaded)
        b.findings = all_findings
        b.gate_status = status
        b.provenance['executable_rules_applied'] = sorted({f.rule_id for f in all_findings if f.rule_id})
    b.blocked_countries = blocked
    b.comparison_factors = factors if b.gate_status not in ('REVIEW', 'HOLD') else None
    if b.provenance is not None:
        b.provenance['approved_comparison_factors'] = factors
        b.provenance['blocked_countries'] = sorted(blocked)
        b.provenance['precheck'] = 'dqp_precheck run on the manifest-selected files'
        b.provenance['kpis_missing_from_historical_file'] = kpi_missing
        b.provenance['comparison_through_source_questions'] = bool(through_questions)
        b.provenance['precheck_mappings'] = res.mappings.to_dict('records') if res is not None else []
    return b, res
