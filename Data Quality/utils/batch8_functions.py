"""
Batch 8 (DQP Batch 8, release 1.1 of 30 Nov 2026; Changes/Batch_8/SPECIFICATION.md).

Used by 'Metadata Automation v1.8.ipynb' and metadata_v1.8.py. Kept apart from the Batch 1-7 utils so that v1.7 and
older are unchanged.

- Matching (section 3b): each index value against each year of the country's series, in exact decimals on the numbers
  rounded to 8 places. First test that holds: identical, truncated (new), close. Precision floor of two significant
  digits on identical and truncated. Year used = the most recent year found, whatever the match.
- Recent years (section 3): year_ref = the most recent identical or truncated year, else the most recent close year;
  y1, y2 and a_years_from are counted on year_ref. floor_year = edition year - 4. A: year used >= max(a_years_from,
  floor_year); B otherwise, b_reason behind / common_old. A1 (cap) first: not matched, not counted, no year.
- Indicators without a usable series (section 5): kpi_no_series (no row in the historical file), kpi_not_reconciled
  (Reference Data/DQP Manifest/kpi_not_reconciled.csv). Not compared: C with an index value, G without.
- Publisher's declarations (section 6): sheet 'provenance' of the UCE provenance file (manifest role uce_output,
  title provenance_*.xlsx): declared = not_applicable / estimate / calculation_value; published_value.
- page_category A B C D F G NA (section 4), note_ids (section 7), sheet KPI_review with F1 to F4 (section 8).
- Buckets of the profiles: A and B follow section 3; C, D, E, F, G are those of Batch 4 on the new matching.
- Gate: an index edition whose only open index-level findings are KPI_NOT_RECONCILED runs (status
  PASS_KPI_NOT_RECONCILED). A KPI of kpi_not_reconciled.csv is not compared; another one is compared and listed in
  KPI_review (F4, situation 1).
- Inputs: a manifest row with a local_path is read there (TEST 2026, the constructed edition of test 9).
"""
from __future__ import annotations

from dataclasses import dataclass, fields, replace
from decimal import Decimal
from pathlib import Path

import numpy as np
import pandas as pd

from utils import batch3_functions as b3
from utils import batch4_functions as b4
from utils import batch5_functions as b5
from utils import batch6_functions as b6

RULE = 'DQP Batch 8 release 1.1 (2026-11-30)'
MAX_DECIMALS = 6
ROUND_PLACES = 8
CLOSE_TOL = Decimal('0.01')
RECENT_YEARS = 4                      # floor_year = edition year - 4
SHORT_SERIES_MAX_YEARS = 5
TRUNCATE_WHOLE = False                # WHOLE-NUMBERS-NO-TRUNCATION-2026-11-28 (final)

FACTORS_CSV = 'factors.csv'
NOT_RECONCILED_CSV = 'kpi_not_reconciled.csv'
CONFIG_FILES = (FACTORS_CSV, NOT_RECONCILED_CSV)
PROVENANCE_ROLE = 'uce_output'
PROVENANCE_SHEET = 'provenance'
FILE_ROLES = (*b6.FILE_ROLES, PROVENANCE_ROLE)
PASS_KPI_NOT_RECONCILED = 'PASS_KPI_NOT_RECONCILED'
KPI_NOT_RECONCILED = 'KPI_NOT_RECONCILED'
REVIEW_SHEET = 'KPI_review'

IDENTICAL, TRUNCATED, CLOSE, CAP, NONE = 'identical', 'truncated', 'close', 'cap', 'none'
NO_INDEX_VALUE, NOT_COMPARED = 'no index value', 'not compared'
_RANK = {IDENTICAL: 0, TRUNCATED: 1, CLOSE: 2}
NOT_APPLICABLE, ESTIMATE, CALCULATION_VALUE = 'not_applicable', 'estimate', 'calculation_value'
ESTIMATE_CODES_RAW = {'publisher_imputed', 'publisher_estimate', 'group_mean', 'group_mean_raw'}
ESTIMATE_CODES_SCORE = {'group_mean'}
CALCULATION_CODES = {'publisher_imputed', 'publisher_calculation_value'}
SCORE_ONLY_TYPE = 'published_score_only'

# Columns added to the Metadata_automated sheet (after those of Batch 4)
METADATA_COLS_B8 = ['published_value', 'declared', 'match', 'year_ref', 'second_year', 'floor_year', 'recent_from',
                    'years_at_source', 'short_series', 'bucket_batch4', 'page_category', 'b_reason', 'kpi_no_series',
                    'kpi_not_reconciled', 'note_ids']
_TEXT_COLS = ['declared', 'match', 'bucket_batch4', 'page_category', 'b_reason', 'kpi_no_series',
              'kpi_not_reconciled', 'note_ids']
REVIEW_COLS = ['index_id', 'edition', 'KPI', 'countries_matched', 'y1', 'y1_pct', 'y2', 'y2_pct', 'a_years_from',
               'floor_year', 'threshold', 'best_two_year_pct', 'best_two_year_span', 'F1', 'F2', 'F3',
               'coherence_countries_compared', 'coherence_countries_equal', 'coherence_share_equal_pct', 'F4',
               'situation', 'coherence_examples']


# ---------------------------------------------------------------------------
# 1. Configuration of the batch (next to the manifest)
# ---------------------------------------------------------------------------
def check_config(config_dir: str | Path) -> None:
    missing = [f for f in CONFIG_FILES if not (Path(config_dir) / f).is_file()]
    if missing:
        raise FileNotFoundError(f'Batch 8 files not found in {config_dir}: {missing} '
                                f'(copy them from Changes/Batch_8/config)')


def _kpi(v) -> str:
    return str(v).strip().removesuffix('.0')


def read_factors(config_dir: str | Path, index_id: str, edition: str) -> dict:
    """{KPI: factor} of the index edition in factors.csv (index value = historical value x factor)."""
    f = pd.read_csv(Path(config_dir) / FACTORS_CSV, dtype=str, keep_default_na=False)
    f = f[(f['index_id'].str.strip() == str(index_id)) & (f['edition'].str.strip() == str(edition))]
    return {_kpi(k): float(v) for k, v in zip(f['KPI_ID'], f['factor'])}


def read_not_reconciled(config_dir: str | Path, index_id: str, edition: str) -> set:
    """KPIs of the index edition in kpi_not_reconciled.csv."""
    f = pd.read_csv(Path(config_dir) / NOT_RECONCILED_CSV, dtype=str, keep_default_na=False)
    f = f[(f['index_id'].str.strip() == str(index_id)) & (f['edition'].str.strip() == str(edition))]
    return {_kpi(k) for k in f['KPI_ID']}


# ---------------------------------------------------------------------------
# 2. Matching of one pair (section 3b), in exact decimals
# ---------------------------------------------------------------------------
_NUM_CACHE: dict = {}


def _num(x):
    """(value as Decimal, decimals in positional notation capped at 6, floor(log10 |value|)) of a stored number,
    read on round(float(x), 8)."""
    hit = _NUM_CACHE.get(x)
    if hit is None:
        d = Decimal(repr(round(float(x), ROUND_PLACES)))
        if d == 0:
            d = Decimal(0)
        dec = min(max(0, -d.normalize().as_tuple().exponent), MAX_DECIMALS)
        hit = _NUM_CACHE[x] = (d, dec, d.adjusted() if d else 0)
    return hit


def n_decimals(x) -> int:
    return _num(x)[1]


def pair_match(v, h):
    """Match type of index value v against source figure h: identical, truncated, close or None."""
    dv, nv, adj = _num(v)
    dh, nh, _ = _num(h)
    d = min(nv, nh)
    floor_met = dv == 0 or d >= min(nv, max(0, 1 - adj))
    diff = abs(dv - dh)
    if floor_met:
        if d == 0:
            if dv == dh:
                return IDENTICAL
        elif diff <= Decimal(5).scaleb(-d - 1):
            return IDENTICAL
        if nv != nh and (d > 0 or TRUNCATE_WHOLE) and dv != 0:
            x, y = (dv, dh) if nv > nh else (dh, dv)
            if 0 <= (x - y) * (1 if y > 0 else -1 if y < 0 else 0) < Decimal(1).scaleb(-d):
                return TRUNCATED
    if dv != 0 and diff <= CLOSE_TOL * abs(dv):
        return CLOSE
    return None


def get_match_data(simulator_data, historical_kpi_data_long, kpi_country_summary_df, comparison_factors=None):
    """b3.get_match_data (v1.2 columns, factors) plus, per index value x year of the series: pair_match (identical,
    truncated, close or None), value_compared (stored value x factor), decimals_index, decimals_historical."""
    md = b3.get_match_data(simulator_data, historical_kpi_data_long, kpi_country_summary_df,
                           comparison_factors=comparison_factors)
    v = pd.to_numeric(md['data_report'], errors='coerce').astype(float).to_numpy()
    h = pd.to_numeric(b3.comparison_values(md, comparison_factors), errors='coerce').astype(float).to_numpy()
    ok = ~(np.isnan(v) | np.isnan(h))
    out = np.full(len(md), None, dtype=object)
    dec_v, dec_h = np.full(len(md), np.nan), np.full(len(md), np.nan)
    for i in np.flatnonzero(ok):
        out[i] = pair_match(v[i], h[i])
        dec_v[i], dec_h[i] = _NUM_CACHE[v[i]][1], _NUM_CACHE[h[i]][1]
    md['pair_match'] = out
    md['value_compared'] = h
    md['decimals_index'], md['decimals_historical'] = dec_v, dec_h
    md['identical'] = md['pair_match'].isin([IDENTICAL, TRUNCATED]).to_numpy()   # "equal" (not close)
    md['close'] = (md['pair_match'] == CLOSE).to_numpy()
    md['exact_match'] = md['identical']
    return md


# ---------------------------------------------------------------------------
# 3. Publisher's declarations (section 6)
# ---------------------------------------------------------------------------
def _empty(x) -> bool:
    return x is None or (isinstance(x, float) and np.isnan(x)) or str(x).strip() == ''


def read_declarations(path: str | Path) -> pd.DataFrame:
    """Sheet 'provenance', rows table = KPI -> one row per (KPI ID, ISO): declared, calculation_value
    (effective_value of the raw-stage row, where declared = calculation_value)."""
    p = pd.read_excel(path, sheet_name=PROVENANCE_SHEET, dtype=object)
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
        # "on an empty received value": the value_received of the row of that stage
        raw_empty = raw is None or _empty(raw.get('value_received'))
        score_empty = score is None or _empty(score.get('value_received'))
        declared, calc = '', np.nan
        if NOT_APPLICABLE in (code.get('raw'), code.get('score')) or na_override:
            declared = NOT_APPLICABLE
        elif ((raw_empty and code.get('raw') in ESTIMATE_CODES_RAW)
              or (score_empty and code.get('score') in ESTIMATE_CODES_SCORE)):
            declared = ESTIMATE
        elif not raw_empty and code.get('raw') in CALCULATION_CODES:
            declared, calc = CALCULATION_VALUE, pd.to_numeric(raw['effective_value'], errors='coerce')
        if declared:
            rows.append({'KPI ID': kpi, 'ISO': iso, 'declared': declared, 'calculation_value': calc})
    return pd.DataFrame(rows, columns=['KPI ID', 'ISO', 'declared', 'calculation_value'])


def calculation_value_is_compared(published, calculation) -> bool:
    """The calculation value replaces the published one in the comparison when they differ by more than half a unit
    of the published value's last decimal and by more than 0.1 % of the published value."""
    dp, n, _ = _num(published)
    dc = Decimal(repr(float(calculation)))
    diff = abs(dp - dc)
    return diff > Decimal(5).scaleb(-n - 1) and diff > Decimal('0.001') * abs(dp)


def apply_declarations(simulator_data: pd.DataFrame, declarations: pd.DataFrame | None) -> pd.DataFrame:
    """simulator_data plus 'declared' and 'published_value'; data_report becomes the value compared (the calculation
    value where it applies, the published value kept in published_value)."""
    sim = simulator_data.copy()
    sim['declared'], sim['published_value'] = '', np.nan
    if declarations is None or declarations.empty:
        return sim
    key = pd.MultiIndex.from_arrays([sim['KPI ID'].map(_kpi), sim['ISO'].astype(str).str.strip().str.upper()])
    d = declarations.drop_duplicates(['KPI ID', 'ISO']).set_index(['KPI ID', 'ISO'])
    unknown = d.index.difference(key)
    if len(unknown):
        print(f'⚠️ Declarations for {len(unknown)} cells that are not in the raw file (ignored), e.g. {list(unknown[:3])}')
    sim['declared'] = d['declared'].reindex(key).fillna('').to_numpy()
    calc = d['calculation_value'].reindex(key).to_numpy(dtype=float)
    pub = pd.to_numeric(sim['data_report'], errors='coerce').astype(float).to_numpy()
    for i in np.flatnonzero((sim['declared'] == CALCULATION_VALUE).to_numpy() & ~np.isnan(calc) & ~np.isnan(pub)):
        if calculation_value_is_compared(pub[i], calc[i]):
            sim.iat[i, sim.columns.get_loc('published_value')] = pub[i]
            sim.iat[i, sim.columns.get_loc('data_report')] = calc[i]
    n = sim['declared'].value_counts().to_dict()
    n.pop('', None)
    print(f"Batch 8 declarations: {n or 'none'}; calculation value compared on "
          f"{int(sim['published_value'].notna().sum())} cells")
    return sim


# ---------------------------------------------------------------------------
# 4. Year used, year_ref, A or B (sections 3 and 3b)
# ---------------------------------------------------------------------------
def _reference_years(years: pd.DataFrame) -> pd.DataFrame:
    """years: 'KPI ID', 'year' (year_ref of each matched record). Per KPI: y1, y2 (ties: the more recent year),
    their counts and a_years_from."""
    rows = []
    for kpi, ys in years.dropna(subset=['year']).groupby('KPI ID')['year']:
        counts = ys.astype(int).value_counts()
        ranked = sorted(counts.items(), key=lambda kv: (-kv[1], -kv[0]))
        (y1, n1), (y2, n2) = ranked[0], (ranked[1] if len(ranked) > 1 else (None, None))
        rows.append({'KPI ID': kpi, 'y1': y1, 'n1': n1, 'y2': y2, 'n2': n2, 'n_matched': int(counts.sum()),
                     'a_years_from': min(y1, y2) if y2 is not None and abs(y1 - y2) == 1 else y1})
    return pd.DataFrame(rows, columns=['KPI ID', 'y1', 'n1', 'y2', 'n2', 'n_matched', 'a_years_from'])


def kpis_not_compared(simulator_data, historical_kpi_data_long, not_reconciled=()) -> set:
    """KPIs of section 5: not reconciled, or without any row in the historical file."""
    with_series = set(historical_kpi_data_long['KPI ID'].map(_kpi))
    return {_kpi(k) for k in not_reconciled} | {k for k in simulator_data['KPI ID'].map(_kpi).unique()
                                                if k not in with_series}


def assign_matches(metadata_automated: pd.DataFrame, match_data: pd.DataFrame, edition_year: int, a1_mask=None,
                   skip_kpis=()) -> pd.DataFrame:
    """One row per KPI x country -> the v1.2 A/B columns by the rule of Batch 8, plus match, year_ref, floor_year,
    b_reason, a_years_from, second_year, and the columns of Batch 4 (match_type = match).

    a1_mask: A1 records (not matched, not counted, no year). skip_kpis: KPIs of section 5 (not compared).
    A_exact / B_exact = identical or truncated, A_approx / B_approx = close."""
    drop = [c for c in b4._AB_COLS + b4.METADATA_COLS_B4 + ['match', 'year_ref', 'floor_year', 'b_reason',
                                                           'second_year'] if c in metadata_automated.columns]
    meta = metadata_automated.drop(columns=drop)
    a1 = np.zeros(len(meta), bool) if a1_mask is None else np.asarray(a1_mask, dtype=bool)
    skip = meta['KPI ID'].map(_kpi).isin({_kpi(k) for k in skip_kpis}).to_numpy()
    a1 = a1 & ~skip

    hits = match_data[match_data['pair_match'].notna()].copy()
    hits['_rank'] = hits['pair_match'].map(_RANK)
    by = ['ISO', 'KPI ID']
    # year used: the most recent year found; its match = the best type at that year
    used = (hits.sort_values(by + ['year_historical_automated', '_rank'], ascending=[True, True, False, True])
                .drop_duplicates(by))
    # year_ref: the most recent identical or truncated year, else the most recent close year
    ref = (hits.assign(_c=hits['_rank'].eq(_RANK[CLOSE]))
               .sort_values(by + ['_c', 'year_historical_automated'], ascending=[True, True, True, False])
               .drop_duplicates(by))
    best = used[by + ['year_historical_automated', 'data_historical_automated', 'value_difference',
                      'value_difference_percentage', 'pair_match', 'decimals_index', 'decimals_historical']].rename(
        columns={'year_historical_automated': '_m_year', 'data_historical_automated': '_m_data',
                 'value_difference': '_m_diff', 'value_difference_percentage': '_m_diff_pct', 'pair_match': '_m_type'})
    best = best.merge(ref[by + ['year_historical_automated']].rename(columns={'year_historical_automated': '_m_ref'}),
                      on=by, validate='1:1')
    n0 = len(meta)
    meta = meta.merge(best, how='left', on=by, validate='m:1')
    assert len(meta) == n0, 'assign_matches: row count changed'

    found = meta['_m_year'].notna().to_numpy() & ~skip
    meta['A1_overrode_A_B'] = (a1 & found).astype(int)
    matched = found & ~a1
    matched_s = pd.Series(matched, index=meta.index)

    stats = _reference_years(pd.DataFrame({'KPI ID': meta.loc[matched, 'KPI ID'], 'year': meta.loc[matched, '_m_ref']}))
    meta = meta.merge(stats[['KPI ID', 'a_years_from', 'y2']].rename(columns={'y2': 'second_year'}), how='left',
                      on='KPI ID', validate='m:1')
    meta['a_years_from'] = meta['a_years_from'].astype(float)
    meta['second_year'] = pd.to_numeric(meta['second_year'], errors='coerce').astype(float)
    meta['floor_year'] = np.nan if edition_year is None else int(edition_year) - RECENT_YEARS

    year = meta['_m_year'].astype(float)
    behind = matched & (year < meta['a_years_from']).to_numpy()
    old = matched & ~behind & (year < meta['floor_year']).to_numpy()
    in_b = behind | old
    in_a = matched & ~in_b
    meta['b_reason'] = np.select([behind, old], ['behind', 'common_old'], default='')
    equal = meta['_m_type'].isin([IDENTICAL, TRUNCATED]).to_numpy()
    for bucket, sel in (('A', in_a), ('B', in_b)):
        for kind, ksel in (('exact', equal), ('approx', ~equal)):
            mask = pd.Series(sel & ksel, index=meta.index)
            meta[f'{bucket}_{kind}_year'] = meta['_m_year'].where(mask)
            meta[f'{bucket}_{kind}_data'] = meta['_m_data'].where(mask)
            meta[f'{bucket}_{kind}_value_diff'] = meta['_m_diff'].where(mask)
            meta[f'{bucket}_{kind}_value_diff_pct'] = meta['_m_diff_pct'].where(mask)
            meta[f'{bucket}_{kind}'] = mask.astype(int)
    meta['A_total'] = meta['A_exact'] + meta['A_approx']
    meta['B_total'] = meta['B_exact'] + meta['B_approx']
    meta['A_B_match_total'] = meta['A_total'] + meta['B_total']

    has_value = meta['data_report'].notna().to_numpy()
    meta['match'] = np.select([~has_value, skip, a1, matched], [NO_INDEX_VALUE, NOT_COMPARED, CAP,
                                                              meta['_m_type'].fillna(NONE)], default=NONE)
    meta['match_type'] = meta['match']
    meta['year_ref'] = meta['_m_ref'].astype(float).where(matched_s)
    # bucket of Batch 4 on the new matching, before the floor (for information)
    meta['_b4_a'] = a1 | (matched & (year >= meta['a_years_from']).to_numpy())
    meta['_b4_b'] = matched & ~meta['_b4_a'].to_numpy()
    meta['decimals_index'] = meta['decimals_index'].where(matched_s)
    meta['decimals_historical'] = meta['decimals_historical'].where(matched_s)
    later = pd.to_numeric(meta['latest_year_nonnull'], errors='coerce').astype(float) > year
    meta['later_value_in_source'] = pd.array(np.where(matched, later, None), dtype='boolean')
    for c in ('a_years_from', 'second_year'):          # not computed for the KPIs of section 5
        meta.loc[skip, c] = np.nan
    return meta.drop(columns=['_m_year', '_m_data', '_m_diff', '_m_diff_pct', '_m_type', '_m_ref'])


# ---------------------------------------------------------------------------
# 5. Categories of the page and notes (sections 4, 5, 7)
# ---------------------------------------------------------------------------
def add_page_columns(metadata_automated: pd.DataFrame, historical_kpi_data_long: pd.DataFrame, not_reconciled=(),
                     source_types: dict | None = None) -> pd.DataFrame:
    """After the buckets: recent_from, years_at_source, short_series, kpi_no_series, kpi_not_reconciled,
    bucket_batch4, page_category, note_ids. year_inferred is emptied for A1 records (no year used)."""
    m = metadata_automated.copy()
    kpi = m['KPI ID'].map(_kpi)
    hist = historical_kpi_data_long
    hk = hist['KPI ID'].map(_kpi)
    hv = hist[hist['data_historical_automated'].notna()]
    years_kpi = hv.groupby(hv['KPI ID'].map(_kpi))['year_historical_automated'].nunique()

    no_series = ~kpi.isin(set(hk)).to_numpy()
    not_rec = kpi.isin({_kpi(k) for k in not_reconciled}).to_numpy()
    sec5 = no_series | not_rec
    m['kpi_no_series'] = np.where(no_series, 'yes', '')
    m['kpi_not_reconciled'] = np.where(not_rec, 'yes', '')

    n_years = pd.to_numeric(m['nonnull_rows'], errors='coerce').fillna(0).astype(int)
    latest = pd.to_numeric(m['latest_year_nonnull'], errors='coerce').astype(float)
    m['years_at_source'] = n_years
    short = ((n_years >= 1) & (n_years <= SHORT_SERIES_MAX_YEARS)
             & (n_years < kpi.map(years_kpi).fillna(0).to_numpy() / 2)).to_numpy()
    m['short_series'] = short

    # recent_from = max(a_years_from, floor_year); no matched country: the latest year at the source most countries share
    with_fig = m[n_years.to_numpy() >= 1]
    fallback = {}
    for k, ys in with_fig.groupby(with_fig['KPI ID'].map(_kpi))['latest_year_nonnull']:
        c = pd.to_numeric(ys, errors='coerce').dropna().astype(int).value_counts()
        if len(c):
            fallback[k] = sorted(c.items(), key=lambda kv: (-kv[1], -kv[0]))[0][0]
    start = m['a_years_from'].astype(float).where(m['a_years_from'].notna(), kpi.map(fallback).astype(float))
    m['recent_from'] = np.fmax(start, m['floor_year'].astype(float))
    m.loc[sec5, 'recent_from'] = np.nan

    has_value = m['data_report'].notna().to_numpy()
    has_fig = (n_years >= 1).to_numpy()
    declared = m['declared'] if 'declared' in m.columns else pd.Series('', index=m.index)
    na, est = (declared == NOT_APPLICABLE).to_numpy(), (declared == ESTIMATE).to_numpy()
    a1 = (m['match'] == CAP).to_numpy()
    in_a, in_b = (m['A_total'] == 1).to_numpy() | a1, (m['B_total'] == 1).to_numpy()
    recent = (latest >= m['recent_from']).fillna(False).to_numpy()
    m['page_category'] = np.select(
        [~has_value & na, sec5 & has_value, sec5, ~has_value & est, ~has_value & has_fig, ~has_value, est,
         in_a, in_b, has_fig & recent],
        ['NA', 'C', 'G', 'D', 'F', 'G', 'D', 'A', 'B', 'C'], default='D')

    # bucket of Batch 4 with the matching of Batch 8 and without the floor (for information; not for section 5)
    share = (100 * n_years / kpi.map(years_kpi).to_numpy()).round(2)
    d4 = has_fig & (n_years <= SHORT_SERIES_MAX_YEARS).to_numpy() & (share < 50).to_numpy()
    m['bucket_batch4'] = np.select(
        [sec5, ~has_value & has_fig, ~has_value, m['_b4_a'].to_numpy(), m['_b4_b'].to_numpy(), ~has_fig, d4],
        ['', 'F', 'G', 'A', 'B', 'E', 'D'], default='C')

    st = {_kpi(k): v for k, v in (source_types or {}).items()}
    score_only = kpi.map(lambda k: st.get(k, '') == SCORE_ONLY_TYPE).to_numpy()
    n1 = (n_years == 1).to_numpy()
    flags = [('Y11', (m['b_reason'] == 'common_old').to_numpy()), ('X6a', no_series & has_value),
             ('X6b', no_series & ~has_value), ('X6c', not_rec), ('X1', short & ~n1), ('X2', short & n1),
             ('SO1', score_only)]
    notes = np.full(len(m), '', dtype=object)
    for note, mask in flags:
        notes[mask] = [f'{t};{note}' if t else note for t in notes[mask]]
    m['note_ids'] = notes

    m.loc[a1, 'year_inferred'] = np.nan            # an A1 record has no year used
    for c in _TEXT_COLS:
        m[c] = m[c].fillna('').astype(object)
    for c in ('published_value',):
        if c not in m.columns:
            m[c] = np.nan
    return m.drop(columns=['_b4_a', '_b4_b'])


def category_counts(metadata_automated: pd.DataFrame) -> dict:
    m = metadata_automated
    c = m['page_category'].value_counts().to_dict()
    out = {'records': len(m), **{k: int(c.get(k, 0)) for k in ('A', 'B', 'C', 'F', 'D', 'G', 'NA')}}
    out['B_behind'] = int((m['b_reason'] == 'behind').sum())
    out['B_common_old'] = int((m['b_reason'] == 'common_old').sum())
    return out


def print_summary(metadata_automated: pd.DataFrame) -> None:
    m = metadata_automated
    print(f"Batch 8 ({RULE}): match {m['match'].value_counts().to_dict()}")
    print(f"   page_category {category_counts(m)}")
    print(f"   year_ref differs from the year used on {int((m['year_ref'].notna() & (m['year_ref'] != m['year_inferred'])).sum())} records; "
          f"notes {m.loc[m['note_ids'] != '', 'note_ids'].value_counts().to_dict()}")


# ---------------------------------------------------------------------------
# 6. Review report per KPI (section 8)
# ---------------------------------------------------------------------------
def _fmt(x) -> str:
    return f'{float(x):g}'


def kpi_review(metadata_automated: pd.DataFrame, match_data: pd.DataFrame, historical_kpi_data_long: pd.DataFrame,
               index_id: str, edition: str, not_reconciled=()) -> pd.DataFrame:
    """One row per KPI that has a series in the historical file: reference years counted on year_ref (F1 to F3, empty
    without matched countries) and the check of the series (F4, situation, examples)."""
    m = metadata_automated
    kpi = m['KPI ID'].map(_kpi)
    not_rec = {_kpi(k) for k in not_reconciled}
    with_series = set(historical_kpi_data_long['KPI ID'].map(_kpi))
    a1 = set(zip(kpi[m['match'] == CAP], m.loc[m['match'] == CAP, 'ISO']))

    md = match_data[match_data['data_report'].notna() & match_data['value_compared'].notna()].copy()
    md['_k'] = md['KPI ID'].map(_kpi)
    md = md[[(k, i) not in a1 for k, i in zip(md['_k'], md['ISO'])]] if a1 else md
    rows = []
    for k in pd.unique(kpi):
        if k not in with_series:
            continue
        sel = (kpi == k).to_numpy()
        yr = m.loc[sel & m['year_ref'].notna().to_numpy(), 'year_ref'].astype(int)
        row = dict.fromkeys(REVIEW_COLS, '')
        row.update(index_id=index_id, edition=edition, KPI=k)
        if len(yr):
            st = _reference_years(pd.DataFrame({'KPI ID': k, 'year': yr})).iloc[0]
            n, floor = len(yr), m.loc[sel, 'floor_year'].iloc[0]
            floor = None if pd.isna(floor) else int(floor)          # None: no edition year (legacy inputs)
            counts = yr.value_counts()
            best_y, best_n = None, -1
            for y in range(int(yr.min()), int(yr.max()) + 1):
                c = int(counts.get(y, 0) + counts.get(y + 1, 0))
                if c > best_n:
                    best_y, best_n = y, c
            y2 = st['y2']
            has_y2 = y2 is not None and not pd.isna(y2)
            row.update(countries_matched=n, y1=int(st['y1']), y1_pct=round(100 * st['n1'] / n, 1),
                       y2=int(y2) if has_y2 else '', y2_pct=round(100 * st['n2'] / n, 1) if has_y2 else '',
                       a_years_from=int(st['a_years_from']), floor_year='' if floor is None else floor,
                       threshold=max(int(st['a_years_from']), floor or 0),
                       best_two_year_pct=round(100 * best_n / n, 1), best_two_year_span=f'{best_y}-{best_y + 1}',
                       F1=bool(2 * best_n <= n),
                       F2=bool(has_y2 and abs(int(st['y1']) - int(y2)) > 1 and 10 * st['n2'] >= n),
                       F3=bool(floor is not None and int(st['y1']) < floor))
        g = md[md['_k'] == k]
        compared = g['ISO'].nunique()
        equal_iso = set(g.loc[g['pair_match'].isin([IDENTICAL, TRUNCATED]), 'ISO'])
        f4 = bool(compared and 2 * len(equal_iso) < compared)
        close = g[(g['pair_match'] == CLOSE) & ~g['ISO'].isin(equal_iso)]
        close = close.sort_values(['ISO', 'year_historical_automated'], ascending=[True, False]).drop_duplicates('ISO')
        examples = '; '.join(f"{r.ISO} {int(r.year_historical_automated)}: index {_fmt(r.data_report)}, "
                             f"source {_fmt(r.value_compared)}" for r in close.head(3).itertuples())
        row.update(coherence_countries_compared=int(compared), coherence_countries_equal=len(equal_iso),
                   coherence_share_equal_pct=round(100 * len(equal_iso) / compared, 1) if compared else '',
                   F4=f4, situation=2 if k in not_rec else 1 if f4 else '', coherence_examples=examples)
        rows.append(row)
    return pd.DataFrame(rows, columns=REVIEW_COLS)


def print_review(review: pd.DataFrame) -> None:
    if review.empty:
        return
    n = {f: int((review[f] == True).sum()) for f in ('F1', 'F2', 'F3', 'F4')}          # noqa: E712
    print(f"KPI review: {len(review)} KPIs; flags {n}; "
          f"situation 1: {' '.join(review.loc[review['situation'] == 1, 'KPI']) or 'none'}; "
          f"situation 2: {' '.join(review.loc[review['situation'] == 2, 'KPI']) or 'none'}")


# ---------------------------------------------------------------------------
# 7. Manifest files: the provenance file, and rows read at their local_path
# ---------------------------------------------------------------------------
def provenance_records(factory, index_id: str, edition: str) -> list:
    """Manifest rows of role uce_output that are the provenance file of the index edition (provenance_*.xlsx)."""
    return [r for r in factory.manifest.records
            if (r.index_id, r.edition, r.role) == (str(index_id), str(edition), PROVENANCE_ROLE)
            and r.source_type == 'FILE' and r.authority_status in b3.AUTHORITATIVE
            and str(r.title).lower().startswith('provenance_') and str(r.title).lower().endswith('.xlsx')]


class DriveLocator(b6.DriveLocator):
    """b6.DriveLocator that also finds the provenance files, and reads a manifest row that has a local_path there
    (TEST 2026; a relative path is taken from the folder of the manifest)."""

    def __init__(self, factory, drive_root: str = 'G:/'):
        self.drive_root = drive_root
        self.config_dir = Path(factory.config_dir)
        self.records = [r for r in factory.manifest.records
                        if r.source_type == 'FILE' and r.role in FILE_ROLES and r.authority_status in b3.AUTHORITATIVE]
        self.local = {r.source_id: p for r in self.records if (p := self._local(r)) is not None}
        self.where = b3.drivefs_locate([r.source_id for r in self.records if r.source_id not in self.local], drive_root)
        for sid, p in self.local.items():
            self.where[sid] = {'path': p, 'size': p.stat().st_size, 'drive_path': '', 'reason': ''}

    def _local(self, record):
        lp = str(getattr(record, 'local_path', '') or '').strip()
        if not lp:
            return None
        p = Path(lp) if Path(lp).is_absolute() else self.config_dir / lp
        return p if p.is_file() else None


# ---------------------------------------------------------------------------
# 8. Gate: the gate of Batch 6, the provenance file, and KPI_NOT_RECONCILED does not stop the index edition
# ---------------------------------------------------------------------------
@dataclass
class GateResult(b6.GateResult):
    provenance_record: object = None
    provenance_path: Path | None = None
    declarations: pd.DataFrame | None = None
    factors_in_force: dict | None = None
    not_reconciled: tuple = ()
    kpis_flagged_by_gate: tuple = ()

    @classmethod
    def extend(cls, gr, **more) -> 'GateResult':
        return cls(**{f.name: getattr(gr, f.name) for f in fields(b6.GateResult)}, **more)

    @property
    def runnable(self) -> bool:
        return self.status in b3.RUNNABLE or self.status == PASS_KPI_NOT_RECONCILED

    @property
    def comparison_factors(self) -> dict:
        return dict(self.factors_in_force) if self.factors_in_force is not None else super().comparison_factors


def _only_kpi_not_reconciled(gr) -> list:
    """KPIs of the KPI_NOT_RECONCILED findings when they are the only open index-level findings, else []."""
    if gr.status != 'REVIEW' or gr.bundle is None:
        return []
    from ispar_architecture.precheck_bridge import KPI_SCOPED
    open_ = [f for f in (gr.bundle.findings or []) if f.status in ('REVIEW', 'HOLD')
             and not (f.country or f.code == KPI_SCOPED)]
    if not open_ or any(f.code != KPI_NOT_RECONCILED for f in open_):
        return []
    return sorted({_kpi(f.key) for f in open_})


def run_gate(factory, locator, ie: dict, min_share: float, allowed: dict) -> GateResult:
    """b6.run_gate, then: (1) REVIEW only for KPI_NOT_RECONCILED -> the files are read and the index edition runs
    (PASS_KPI_NOT_RECONCILED); (2) factors of factors.csv; (3) the declarations of the provenance file."""
    gr = GateResult.extend(b6.run_gate(factory, locator, ie, min_share, allowed))
    config_dir = Path(factory.config_dir)
    flagged = _only_kpi_not_reconciled(gr)
    if flagged:
        old, sink = gr.bundle, {}
        bundle = factory.prepare(ie['index_id'], ie['edition'],
                                 file_loader=b3.make_loader(locator, factory, ie['index_id'], ie['edition'], sink))
        if bundle.gate_status in b3.RUNNABLE:
            bundle.findings = old.findings
            bundle.blocked_countries = old.blocked_countries
            bundle.comparison_factors = (old.provenance or {}).get('approved_comparison_factors') or {}
            bundle.gate_status = PASS_KPI_NOT_RECONCILED
            for k, v in (old.provenance or {}).items():
                if k != 'inputs':
                    bundle.provenance.setdefault(k, v)
            gr = replace(gr, status=PASS_KPI_NOT_RECONCILED, bundle=bundle, paths=sink.get('paths', {}),
                         kpi_key=sink.get('kpi_key'), kpis_flagged_by_gate=tuple(flagged))
    if not gr.runnable:
        return gr

    gr.not_reconciled = tuple(sorted(read_not_reconciled(config_dir, ie['index_id'], ie['edition'])))
    gate_factors = {_kpi(k): float(v) for k, v in b6.GateResult.comparison_factors.fget(gr).items()}
    gr.factors_in_force = read_factors(config_dir, ie['index_id'], ie['edition'])
    if gate_factors != gr.factors_in_force:
        print(f"⚠️ Factors: {FACTORS_CSV} {gr.factors_in_force} is used; the approved rules of the gate give {gate_factors}")

    recs = provenance_records(factory, ie['index_id'], ie['edition'])
    if len(recs) > 1:
        return replace(gr, status=b6.GATE_ERROR, error=f'{len(recs)} provenance files in the manifest')
    if recs:
        try:
            path = locator.path(recs[0])
            gr = replace(gr, provenance_record=recs[0], provenance_path=path, declarations=read_declarations(path))
        except Exception as exc:
            return replace(gr, status=b6.GATE_ERROR, provenance_record=recs[0],
                           error=f"provenance file '{recs[0].title}' ({recs[0].source_id}): {type(exc).__name__}: {exc}")
    return gr


def print_gate(gr: GateResult) -> None:
    b6.print_gate(gr)
    if gr.status == PASS_KPI_NOT_RECONCILED:
        listed = [k for k in gr.kpis_flagged_by_gate if k in gr.not_reconciled]
        other = [k for k in gr.kpis_flagged_by_gate if k not in gr.not_reconciled]
        print(f"   Batch 8: the gate's only open findings are {KPI_NOT_RECONCILED}; the index edition runs."
              + (f" Not compared ({NOT_RECONCILED_CSV}): {' '.join(listed)}." if listed else '')
              + (f" Compared, to read in {REVIEW_SHEET}: {' '.join(other)}." if other else ''))
    if gr.runnable:
        print(f"   Provenance file: {gr.provenance_path.name if gr.provenance_path else 'none in the manifest (no declaration read)'}"
              f"; factors {gr.factors_in_force or 'none'}; not reconciled {' '.join(gr.not_reconciled) or 'none'}")


def drive_ids(gate: GateResult) -> dict:
    out = b6.drive_ids(gate)
    if getattr(gate, 'provenance_record', None) is not None:
        out['provenance'] = gate.provenance_record.source_id
    return out


def scope_info(gate: GateResult, min_share: float) -> list:
    """Run Info rows of Batch 5/6 plus the rule and inputs of Batch 8."""
    return b6.scope_info(gate, min_share) + [
        ('Batch 8 rule', RULE),
        ('Gate status', gate.status + (f" (gate: {KPI_NOT_RECONCILED} {' '.join(gate.kpis_flagged_by_gate)})"
                                       if gate.kpis_flagged_by_gate else '')),
        ('Edition year', str(gate.edition)),
        ('Factors', str(gate.factors_in_force or 'none')),
        ('KPIs not reconciled', ' '.join(gate.not_reconciled) or 'none'),
        ('Provenance file', gate.provenance_path.name if gate.provenance_path else 'none in the manifest')]


def run_info_df(manifest: dict) -> pd.DataFrame:
    """b6.run_info_df with the matching rule of Batch 8 in place of that of Batch 4."""
    df = b6.run_info_df(manifest)
    df = df[~df['Field'].isin(['Assumption Q5 Old_B'])].copy()
    df.loc[df['Field'] == 'Matching rule', 'Value'] = RULE
    df['Field'] = df['Field'].str.replace(r'^provenance\b', 'Provenance file', regex=True)
    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# 9. Batch loop (metadata_v1.8.py, --inputs manifest): b6.run_manifest_batch with the gate of Batch 8
# ---------------------------------------------------------------------------
def run_manifest_batch(run_index, args, script_file, version: str, stamp_inputs=None, stamp_options=None) -> int:
    import time
    import traceback
    from datetime import datetime
    from utils.run_stamp import file_input, make_run_manifest
    from utils.runner import base_options

    config_dir = args.data_root / b3.CONFIG_DIRNAME
    try:
        factory = b3.get_factory(config_dir)
        b6.check_config(config_dir)
        check_config(config_dir)
        min_share = b5.read_min_share(config_dir)
        allowed = b6.read_allowed(config_dir)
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
    print(f"Source fields:     {b6.RULE}")
    print(f"Batch 8:           {RULE}; {FACTORS_CSV}, {NOT_RECONCILED_CSV} in {factory.config_dir}")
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
            results.append((name, ie['vintage_code'], 'OUT OF SCOPE', b6.scope_note(gr)))
            continue
        if not gr.runnable:
            label = {b3.INPUT_NOT_FOUND: 'NOT FOUND', b6.GATE_ERROR: 'FAILED'}.get(gr.status, 'BLOCKED')
            detail = ('file cannot be read on G: (see --list)' if gr.status == b3.INPUT_NOT_FOUND
                      else gr.error or f'gate {gr.status}: ' + b3._open_findings_text(gr)[:100])
            results.append((name, ie['vintage_code'], label, detail))
            continue
        if args.gate_only:
            results.append((name, ie['vintage_code'], 'gate only',
                            f"gate {gr.status}, {gr.index_fields.get('scope_in_force', gr.scope)}"))
            continue
        inputs = [file_input(b3.INPUT_ROLE_LABELS.get(role, role), p) for role, p in gr.paths.items()]
        for role, p in ((b5.METADATA_ROLE, gr.metadata_path), (b6.SOURCE_ROLE, gr.source_path),
                        ('provenance', gr.provenance_path)):
            if p is not None:
                inputs.append(file_input(role, p))
        inputs += [file_input(f, config_dir / f) for f in CONFIG_FILES]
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
