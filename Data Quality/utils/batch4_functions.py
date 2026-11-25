"""
Batch 4 (DQP Batch 4, release 1.2 of 19 Nov 2026; Changes/Batch_4/DQP_Batch4_v1.2_2026-11-19/SPECIFICATION.md).

Used by 'Metadata Automation v1.4.ipynb' and metadata_v1.4.py. Kept apart from the Batch 1-3 utils so that v1.3
is unchanged.

- Identical after rounding (spec section 3): decimals read number by number (rounded to 8 places, at most 6); with d
  the smaller of the two, d = 0 -> identical only when equal, d >= 1 -> |index - historical| <= 0.5 x 10^-d.
  Close: not identical, index value not 0, |index - historical| <= 1 % of |index|. Both tests with a relative
  tolerance of 1e-9 (no round()).
- Year used (section 3): most recent year with an identical value, else most recent year with a close value.
- A or B (section 4): per KPI, y1 = the year with most countries, y2 the next (ties -> more recent year); A-years
  start at min(y1, y2) when consecutive, else y1. A1 (cap) comes first: not matched, not counted.
- later_value_in_source (section 4): the country's series has a value for a year later than the year used.
- Run Info: Drive ID and SHA-256 of each input file (section 2).

Assumptions on the points still open with the DQP team (ASSUMPTIONS below; listed in every Run Info sheet):
  Q1 manifest     current23_manifest.csv is the manifest in force (same Drive IDs / SHA-256 as expected_inputs.csv).
  Q2 factors      with an approved comparison factor (FII 2025 KPI 1332 x100) the decimals of the historical value
                  are read on the value compared (stored value x factor): DECIMALS_ON_COMPARED_VALUE.
  Q3 D            D unchanged from v1.3: nonnull_pct = years with a value / rows of the historical file for the
                  country and KPI (the DQP tables use years with a value / years with data for the KPI).
  Q4 aggregates   rows of the historical file that are not countries (HDI ZZA.VHHD ... ZZK.WORLD) are dropped by the
                  Batch 3 reader; the counts of expected_inputs.csv include them.
  Q5 Old_B        Old_B / Very_Old_B on years_behind = a_years_from - year used (<= 4 / > 4); v1.3 used the
                  years behind the country's own last year (a B country on its last year counted 0).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from utils import batch3_functions as b3
from utils.run_stamp import run_info_df as _run_info_df, ROLE_LABELS

RULE = 'DQP Batch 4 release 1.2 (2026-11-19)'
MAX_DECIMALS = 6          # decimals counted after rounding to 8 places, at most 6
ROUND_PLACES = 8
REL_TOL = 1e-9            # floating-point tolerance on both limits (exactly half a unit; exactly 1 %)
CLOSE_TOL = 0.01          # 1 % (v1.2 tolerance)

# Q2: True -> decimals of the historical value read on stored value x approved factor; False -> on the stored value
DECIMALS_ON_COMPARED_VALUE = True

# Open points with the DQP team and the assumption v1.4 runs on (see the module docstring); written to Run Info
ASSUMPTIONS = [
    ('Q1 manifest', 'current23_manifest.csv is the manifest in force'),
    ('Q2 factors', 'decimals read on the value compared (stored x factor)' if DECIMALS_ON_COMPARED_VALUE
                   else 'decimals read on the stored value'),
    ('Q3 D', 'unchanged from v1.3: years with a value / rows of the historical file (country x KPI)'),
    ('Q4 aggregates', 'non-country rows of the historical file (e.g. HDI ZZ* aggregates) are dropped'),
    ('Q5 Old_B', 'years behind the A-years start: a_years_from - year used (<= 4 Old, > 4 Very old)'),
]
OLD_B_MAX_YEARS = 4       # Old_B: at most 4 years behind a_years_from; Very_Old_B: more

MATCH_IDENTICAL, MATCH_CLOSE, MATCH_CAP, MATCH_NONE = 'identical', 'close', 'cap', 'none'
YEAR_STATS_NEW_COLS = ['second_year', 'second_year_pct', 'a_years_from']
# Columns added to the Metadata_automated sheet
METADATA_COLS_B4 = ['match_type', 'decimals_index', 'decimals_historical', 'a_years_from', 'later_value_in_source',
                    'years_behind']

_AB_COLS = [f'{b}_{k}_{f}' for b in ('A', 'B') for k in ('exact', 'approx')
            for f in ('year', 'data', 'value_diff', 'value_diff_pct')]


# ---------------------------------------------------------------------------
# 1. Identical after rounding / close
# ---------------------------------------------------------------------------
def _decimals_of(v: float) -> int:
    s = f'{round(float(v), ROUND_PLACES):.{ROUND_PLACES}f}'.rstrip('0').rstrip('.')
    return min(len(s.split('.')[1]) if '.' in s else 0, MAX_DECIMALS)


def n_decimals(values) -> pd.Series:
    """Number of decimals of each stored number (4.0 -> 0, 7.359999999999999 -> 2, 72.4000015258789 -> 6). NaN stays NaN."""
    s = pd.to_numeric(pd.Series(values), errors='coerce').astype(float)
    lut = {v: _decimals_of(v) for v in pd.unique(s.dropna())}
    return s.map(lut).astype(float)


def identical_close(index_value, historical_value, dec_index=None, dec_historical=None):
    """(identical, close) boolean arrays for pairs of values; NaN on either side -> False, False."""
    a = pd.to_numeric(pd.Series(index_value), errors='coerce').astype(float).to_numpy()
    b = pd.to_numeric(pd.Series(historical_value), errors='coerce').astype(float).to_numpy()
    di = n_decimals(a).to_numpy() if dec_index is None else np.asarray(dec_index, dtype=float)
    dh = n_decimals(b).to_numpy() if dec_historical is None else np.asarray(dec_historical, dtype=float)
    valid = ~(np.isnan(a) | np.isnan(b))
    d = np.fmin(di, dh)
    diff = np.abs(a - b)
    with np.errstate(invalid='ignore'):
        half_unit = 0.5 * np.power(10.0, -np.nan_to_num(d)) * (1 + REL_TOL)
        identical = valid & np.where(d == 0, a == b, diff <= half_unit)
        close = valid & ~identical & (a != 0) & (diff <= CLOSE_TOL * np.abs(a) * (1 + REL_TOL))
    return identical, close


def get_match_data(simulator_data, historical_kpi_data_long, kpi_country_summary_df, comparison_factors=None):
    """b3.get_match_data (v1.2 columns, approved factors) plus the Batch 4 fields per index value x historical year:
    decimals_index, decimals_historical (on the value compared), identical, close.
    exact_match now means identical (the column name is kept for the code that reads it)."""
    md = b3.get_match_data(simulator_data, historical_kpi_data_long, kpi_country_summary_df,
                           comparison_factors=comparison_factors)
    hist_compare = b3.comparison_values(md, comparison_factors)
    md['decimals_index'] = n_decimals(md['data_report']).to_numpy()
    md['decimals_historical'] = n_decimals(hist_compare if DECIMALS_ON_COMPARED_VALUE              # assumption Q2
                                           else md['data_historical_automated']).to_numpy()
    md['identical'], md['close'] = identical_close(md['data_report'], hist_compare,
                                                   md['decimals_index'], md['decimals_historical'])
    md['exact_match'] = md['identical']
    return md


# ---------------------------------------------------------------------------
# 2. Year statistics per KPI (A and B countries only; A1 and no match are not counted)
# ---------------------------------------------------------------------------
def _year_stats(kpi_years: pd.DataFrame, all_kpis=None) -> pd.DataFrame:
    """kpi_years: columns 'KPI ID', 'year' (one row per matched country). Shares in % of the matched countries."""
    rows = []
    for kpi, years in kpi_years.dropna(subset=['year']).groupby('KPI ID')['year']:
        years = years.astype(int)
        counts = years.value_counts()
        total = int(counts.sum())
        ranked = sorted(counts.items(), key=lambda kv: (-kv[1], -kv[0]))      # ties -> more recent year first
        (y1, n1), second = ranked[0], (ranked[1] if len(ranked) > 1 else (None, None))
        y2, n2 = second
        a_from = min(y1, y2) if y2 is not None and abs(y1 - y2) == 1 else y1
        dist = {int(y): round(100 * n / total, 1) for y, n in ranked}
        rows.append({'KPI ID': kpi,
                     'year_min': float(years.min()), 'year_max': float(years.max()),
                     'year_range': float(years.max() - years.min()), 'year_median': float(years.median()),
                     'most_common_year': float(y1), 'most_common_year_pct': round(100 * n1 / total, 1),
                     'n_distinct_years': int(counts.size),
                     'year_distribution': dist,
                     'year_distribution_formatted': ', '.join(f'{k}: {v}%' for k, v in dist.items()),
                     'second_year': float(y2) if y2 is not None else np.nan,
                     'second_year_pct': round(100 * n2 / total, 1) if y2 is not None else np.nan,
                     'a_years_from': float(a_from),
                     'n_countries_matched': total})
    cols = ['KPI ID', 'year_min', 'year_max', 'year_range', 'year_median', 'most_common_year',
            'most_common_year_pct', 'n_distinct_years', 'year_distribution', 'year_distribution_formatted',
            *YEAR_STATS_NEW_COLS, 'n_countries_matched']
    out = pd.DataFrame(rows, columns=cols)
    if all_kpis is not None:
        missing = [k for k in pd.unique(pd.Series(all_kpis)) if k not in set(out['KPI ID'])]
        if missing:
            empty = pd.DataFrame({'KPI ID': missing, 'n_distinct_years': 0, 'n_countries_matched': 0,
                                  'year_distribution': [{} for _ in missing], 'year_distribution_formatted': ''})
            out = pd.concat([out, empty], ignore_index=True)[cols]
    return out.sort_values('KPI ID').reset_index(drop=True)


def kpi_year_stats(metadata_automated: pd.DataFrame) -> pd.DataFrame:
    """get_kpi_year_stats for Batch 4: on the year used of the A and B records only (A1 and no match not counted),
    ties -> more recent year, plus second_year, second_year_pct and a_years_from."""
    m = metadata_automated
    ab = (m['A_total'] + m['B_total']) > 0
    return _year_stats(pd.DataFrame({'KPI ID': m.loc[ab, 'KPI ID'], 'year': m.loc[ab, 'year_inferred']}),
                       all_kpis=m['KPI ID'])


# ---------------------------------------------------------------------------
# 3. Matches, A / B, later_value_in_source
# ---------------------------------------------------------------------------
def assign_matches(metadata_automated: pd.DataFrame, match_data: pd.DataFrame, a1_mask=None) -> pd.DataFrame:
    """One row per KPI x country (metadata_automated) -> the v1.2 A/B columns filled by the Batch 4 rule.

    a1_mask: records in A1 (UCE bounds, evaluated first). They are not matched and not counted in the years.
    Adds A_exact/A_approx/B_exact/B_approx (+ _year, _data, _value_diff, _value_diff_pct), A_total, B_total,
    A_B_match_total, A1_overrode_A_B, match_type, decimals_index, decimals_historical, a_years_from,
    later_value_in_source. A_exact / B_exact mean identical, A_approx / B_approx close."""
    meta = metadata_automated.drop(columns=[c for c in _AB_COLS + METADATA_COLS_B4 if c in metadata_automated.columns])
    a1 = np.zeros(len(meta), bool) if a1_mask is None else np.asarray(a1_mask, dtype=bool)

    hits = match_data[match_data['identical'] | match_data['close']].copy()
    hits['_rank'] = np.where(hits['identical'], 0, 1)                    # identical before close, then most recent
    hits = (hits.sort_values(['ISO', 'KPI ID', '_rank', 'year_historical_automated'],
                             ascending=[True, True, True, False])
                .drop_duplicates(['ISO', 'KPI ID']))
    best = hits[['ISO', 'KPI ID', 'year_historical_automated', 'data_historical_automated', 'value_difference',
                 'value_difference_percentage', 'identical', 'decimals_index', 'decimals_historical']].rename(
        columns={'year_historical_automated': '_m_year', 'data_historical_automated': '_m_data',
                 'value_difference': '_m_diff', 'value_difference_percentage': '_m_diff_pct',
                 'identical': '_m_identical'})
    n0 = len(meta)
    meta = meta.merge(best, how='left', on=['ISO', 'KPI ID'], validate='m:1')
    assert len(meta) == n0, 'assign_matches: row count changed'

    found = meta['_m_year'].notna().to_numpy()
    meta['A1_overrode_A_B'] = (a1 & found).astype(int)        # A1 has precedence over a match
    matched = found & ~a1

    stats = _year_stats(pd.DataFrame({'KPI ID': meta.loc[matched, 'KPI ID'], 'year': meta.loc[matched, '_m_year']}))
    meta = meta.merge(stats[['KPI ID', 'a_years_from']], how='left', on='KPI ID', validate='m:1')

    year = meta['_m_year'].astype(float)
    in_a = matched & (year >= meta['a_years_from']).to_numpy()
    in_b = matched & ~in_a
    ident = meta['_m_identical'].fillna(False).astype(bool).to_numpy()
    for bucket, sel in (('A', in_a), ('B', in_b)):
        for kind, ksel in (('exact', ident), ('approx', ~ident)):
            mask = pd.Series(sel & ksel, index=meta.index)
            meta[f'{bucket}_{kind}_year'] = meta['_m_year'].where(mask)
            meta[f'{bucket}_{kind}_data'] = meta['_m_data'].where(mask)
            meta[f'{bucket}_{kind}_value_diff'] = meta['_m_diff'].where(mask)
            meta[f'{bucket}_{kind}_value_diff_pct'] = meta['_m_diff_pct'].where(mask)
            meta[f'{bucket}_{kind}'] = mask.astype(int)
    meta['A_total'] = meta['A_exact'] + meta['A_approx']
    meta['B_total'] = meta['B_exact'] + meta['B_approx']
    meta['A_B_match_total'] = meta['A_total'] + meta['B_total']

    matched_s = pd.Series(matched, index=meta.index)
    meta['match_type'] = np.select([a1, matched & ident, matched], [MATCH_CAP, MATCH_IDENTICAL, MATCH_CLOSE],
                                   default=MATCH_NONE)
    meta['decimals_index'] = meta['decimals_index'].where(matched_s)
    meta['decimals_historical'] = meta['decimals_historical'].where(matched_s)
    later = pd.to_numeric(meta['latest_year_nonnull'], errors='coerce').astype(float) > year
    meta['later_value_in_source'] = pd.array(np.where(matched, later, None), dtype='boolean')
    return meta.drop(columns=['_m_year', '_m_data', '_m_diff', '_m_diff_pct', '_m_identical'])


def add_old_b_flags(metadata_automated: pd.DataFrame, max_years: int = OLD_B_MAX_YEARS) -> pd.DataFrame:
    """Assumption Q5: years_behind = a_years_from - year used, on B records (>= 1 by construction);
    Old_B = B and years_behind <= max_years, Very_Old_B = B and years_behind > max_years."""
    m = metadata_automated
    is_b = m['B_total'] == 1
    m['years_behind'] = (pd.to_numeric(m['a_years_from'], errors='coerce')
                         - pd.to_numeric(m['year_inferred'], errors='coerce')).where(is_b)
    m['Old_B'] = (is_b & (m['years_behind'] <= max_years)).astype(int)
    m['Very_Old_B'] = (is_b & (m['years_behind'] > max_years)).astype(int)
    return m


def print_match_summary(metadata_automated: pd.DataFrame) -> None:
    m = metadata_automated
    print(f"Batch 4 ({RULE}): match {m['match_type'].value_counts().to_dict()}; "
          f"A {int(m['A_total'].sum())}, B {int(m['B_total'].sum())}, A1 {int((m['match_type'] == MATCH_CAP).sum())}; "
          f"later value in source (A/B): {int(m['later_value_in_source'].fillna(False).sum())}")


# ---------------------------------------------------------------------------
# 4. Conclusion text (section 4): the B sentence only when the source has no later value
# ---------------------------------------------------------------------------
def b_conclusion_where_no_later_value(country_tbl: pd.DataFrame, metadata_automated: pd.DataFrame,
                                      col: str = 'Conclusion') -> pd.DataFrame:
    """Blank `col` on the rows whose series holds a value later than the year used."""
    key = metadata_automated[['ISO', 'KPI ID', 'later_value_in_source']].copy()
    key['KPI ID'] = key['KPI ID'].astype(str).str.strip()
    out = country_tbl.copy()
    out['_k'] = out['KPI ID'].astype(str).str.strip()
    later = out[['ISO', '_k']].merge(key.rename(columns={'KPI ID': '_k'}), how='left', on=['ISO', '_k'],
                                     validate='m:1')['later_value_in_source'].fillna(False).astype(bool).to_numpy()
    out.loc[later, col] = pd.NA
    return out.drop(columns='_k')


# ---------------------------------------------------------------------------
# 5. Run Info with the Drive ID and SHA-256 of each input file
# ---------------------------------------------------------------------------
def drive_ids(gate) -> dict:
    """{run-info role ('historical', 'simulator', ...): Drive file ID} of the manifest files of a gate result."""
    prov = (gate.bundle.provenance or {}) if getattr(gate, 'bundle', None) is not None else {}
    out = {}
    for rec in prov.get('inputs', []):
        if rec.get('source_id'):
            out[b3.INPUT_ROLE_LABELS.get(rec.get('role'), rec.get('role'))] = rec['source_id']
    return out


def run_info_df(manifest: dict) -> pd.DataFrame:
    """utils.run_stamp.run_info_df plus, per input file, its Drive ID (manifest inputs; manifest['drive_ids'])
    and its SHA-256, and the Batch 4 rule."""
    base = _run_info_df(manifest)
    ids = manifest.get('drive_ids') or {}
    rows = [('Matching rule', RULE)] + [(f'Assumption {k}', v) for k, v in ASSUMPTIONS]
    for i in manifest.get('inputs', []):
        label = ROLE_LABELS.get(i['role'], i['role'])
        if i['role'] in ids:
            rows.append((f'{label} - Drive ID', ids[i['role']]))
        rows.append((f'{label} - SHA-256', i.get('sha256', '')))
    return pd.concat([base, pd.DataFrame(rows, columns=['Field', 'Value'])], ignore_index=True).astype({'Value': str})
