"""Record classification rule decided on 27 October 2026 (Nathalie Grand). Reference implementation for the profile code.

For one KPI of one index edition, every country with an index value gets one bucket:

  A   the index value is identical to a source value (after rounding to the precision the index publishes, and after
      a confirmed unit factor) at the KPI's reference year or a later year
  A1  A, and the source value is beyond an authoritative bound (cap, floor or goalpost, from the UCE metadata): the
      data are accurate and timely, and the score does not move with the indicator on that side of the bound (rule
      of 6 November 2026). It does not matter whether the simulator holds the raw value or the value after the
      bound: when no simulator value lies beyond the bound, the source is compared after the bound is applied;
      otherwise the raw values are compared. The flag says which end: 'best end' (further progress does not change
      the score) or 'worst end' (improvement up to the goalpost does not change the score)
  A2  revised figure: not identical, but at the reference year the gap between the index value and the country's own
      source value is smaller than the gap to other countries' source values in 95% of cases (a coincidence at most
      1 time in 20; pairs of countries with the same index value, such as countries at a cap, are left out of that
      comparison). Only when the KPI passes the rank check (below)
  B   identical only at a year before the reference year
  C   source data exist, none of the above; flag 'no recent value' (no source value at the reference year or later)
      or 'unexplained'
  E   no source data for the country under its code; flag 'absent from historical file' when the code is absent from
      the whole historical file while present in the simulator (the column was lost or coded wrongly; the country is
      not to blame). Codes only: a column under another code (e.g. 'Korea' coded PRK) is not taken by its name; the
      code-name check (namecheck.py) reports it for review

Reference year: the year at which the most countries (non-zero values) are identical; when fewer than 3 countries
are identical at any year, the year with the smallest median gap relative to the cross-country spread.

Rank check: at the reference year, the rank correlation between index values and source values is at least 0.95.
A revision barely changes the order of countries; a wrong series does. A KPI that fails the check gets no A2.

No fixed percentage tolerance anywhere, so negative and zero values need no special case: identity is tested
after rounding, and the A2 tolerance is a distance in the units of the KPI. Deterministic: no model, no metadata on
release dates.

Bounds: a historical file that already holds values at the bound (at least 3 values exactly at it and none beyond)
cannot show whether a country is beyond it; those records keep their bucket and get the flag 'source holds
bounded values'.
"""
import numpy as np
import pandas as pd

CHANCE = 0.05      # decided 27 Oct 2026: 1 in 20
RANK_MIN = 0.95


def _decimals(v, maxd=6):
    v = np.asarray(v, dtype=float); v = v[np.isfinite(v)]
    if not len(v):
        return 0
    out = []
    for x in v:
        for d in range(maxd + 1):
            if abs(x * 10 ** d - round(x * 10 ** d)) < 1e-6:
                out.append(d); break
        else:
            out.append(maxd)
    return int(np.quantile(out, 0.9))


def _spearman(a, b):
    a = pd.Series(a).rank(); b = pd.Series(b).rank()
    if a.std() == 0 or b.std() == 0:
        return np.nan
    return float(np.corrcoef(a, b)[0, 1])


def _bounds(bound):
    if bound is None:
        return []
    if isinstance(bound, tuple) and len(bound) == 2 and isinstance(bound[0], str):
        return [bound]
    return list(bound)


def _beyond(x, kind, b):
    tol = 1e-9 * max(1.0, abs(b))
    return (x > b + tol) if kind == 'UPPER_CAP' else (x < b - tol)


def _end(kind, direction):
    """Which end of the scale a bound closes: an upper cap on a higher-is-better indicator is its best end."""
    if direction not in (1, -1):
        return ''
    good_up = direction == 1
    return 'best end' if (kind == 'UPPER_CAP') == good_up else 'worst end'


def classify_kpi(sim_k, hist_k, bound=None, all_hist_isos=None, chance=CHANCE, rank_min=RANK_MIN, direction=None):
    """sim_k: ISO, v (one KPI). hist_k: ISO, year, h (same KPI, h already in index units). bound: None, one
    ('UPPER_CAP'|'LOWER_FLOOR', value) or a list of them (UCE goalposts). direction: 1 (higher is better), -1, or None.
    all_hist_isos: set of ISO codes present anywhere in the historical file. Returns (records, kpi summary)."""
    bl = _bounds(bound)
    s = sim_k.dropna(subset=['v']).drop_duplicates('ISO')[['ISO', 'v']].copy()
    # a bound that most countries are beyond is in other units than the values (LNOB 2026: goalposts 0-1 in an old
    # metadata copy, values in %): it is not applied and the KPI is reported for review
    bad = [(k, b) for k, b in bl if len(s) and _beyond(s.v, k, b).mean() > 0.5]
    bl = [x for x in bl if x not in bad]
    h = hist_k.dropna(subset=['h', 'year'])[['ISO', 'year', 'h']].copy()
    h['year'] = h.year.astype(int)
    d = _decimals(s.v)
    comp = h.copy()
    sim_beyond = any(_beyond(s.v, k, b).any() for k, b in bl)
    mode = 'raw' if (sim_beyond or not bl) else 'bounded'
    if mode == 'bounded':                      # the simulator holds values after the bound (EGDI 271, 274)
        for kind, b in bl:
            comp['h'] = np.minimum(comp.h, b) if kind == 'UPPER_CAP' else np.maximum(comp.h, b)
    # the source holds values AT the bound and none beyond, while the simulator has values beyond it: the
    # historical file was built from bounded values (Global Gender Gap 2026 KPI 35). A natural limit (0, 100 %)
    # is not this case: there the simulator has no value beyond either.
    src_bounded = [(k, b) for k, b in bl if sim_beyond and _beyond(s.v, k, b).any() and not _beyond(h.h, k, b).any()
                   and np.isclose(h.h, b).sum() >= 3]
    j = s.merge(comp, on='ISO')
    j['ident'] = np.isclose(j.h.round(d), j.v.round(d))
    sd = s.v.std() or 1.0
    idy = j[j.ident & (j.v != 0)].groupby('year').ISO.nunique()
    if len(idy) and idy.max() >= 3:
        ref = int(idy.idxmax())
    elif len(j):
        ref = int(j.assign(z=(j.h - j.v).abs() / sd).groupby('year').z.median().idxmin())
    else:
        ref = None
    band, rho = np.nan, np.nan
    if ref is not None:
        r = j[j.year == ref].drop_duplicates('ISO')
        if len(r) >= 10:
            H = r.h.values; V = r.v.values
            G = np.abs(H[:, None] - V[None, :])
            keep = ~np.isclose(V[:, None], V[None, :])     # pairs of countries with the same index value (cap, categories) are not mix-ups
            off = G[keep]
            band = float(np.quantile(off, chance)) if len(off) else 0.0
            rho = _spearman(r.v, r.h)
    own = {}
    if ref is not None:
        rr = j[j.year == ref].drop_duplicates('ISO')
        own = dict(zip(rr.ISO, (rr.h - rr.v).abs()))
    idents = j[j.ident].groupby('ISO').year.max()
    hraw = h.drop_duplicates(['ISO', 'year']).set_index(['ISO', 'year']).h
    has_hist = set(h.ISO)
    recs = []
    def bound_flag(iso, year):
        if not bl or year is None or (iso, year) not in hraw.index:
            return ''
        x = hraw[(iso, year)]
        for kind, b in bl:
            if _beyond(np.array([x]), kind, b)[0]:
                e = _end(kind, direction)
                return ('beyond upper cap' if kind == 'UPPER_CAP' else 'beyond lower floor') + (f' ({e})' if e else '')
        if any(np.isclose(x, b) for _, b in src_bounded):
            return 'source holds bounded values'
        return ''

    for iso, v in zip(s.ISO, s.v):
        flag = ''
        if iso not in has_hist:
            b_ = 'E'
            if all_hist_isos is not None and iso not in all_hist_isos:
                flag = 'absent from historical file'
        elif iso in idents.index and ref is not None and idents[iso] >= ref:
            flag = bound_flag(iso, int(idents[iso]))
            b_ = 'A1' if flag.startswith('beyond') else 'A'
        elif iso in idents.index and ref is None:
            b_ = 'A'
        elif iso in own and rho >= rank_min and own[iso] <= band:
            b_ = 'A2'; flag = bound_flag(iso, ref)
        elif iso in idents.index:
            b_ = 'B'; flag = bound_flag(iso, int(idents[iso]))
        else:
            b_ = 'C'
            yrs = h[h.ISO == iso].year
            flag = 'no recent value' if ref is not None and not (yrs >= ref).any() else 'unexplained'
        recs.append({'ISO': iso, 'v': v, 'bucket': b_, 'flag': flag})
    out = pd.DataFrame(recs)
    return out, {'reference_year': ref, 'band': band, 'rank_correlation': rho, 'decimals': d, 'bound_comparison': mode if bl else '',
                 'bound_not_applied': '; '.join(f'{k} {b:g}: most values beyond it, other units? review' for k, b in bad),
                 'rank_check': bool(rho >= rank_min) if rho == rho else False}


def classify_index(sim, hist, bounds=None, scale=None, chance=CHANCE, directions=None):
    """sim: ISO, KPI, v. hist: ISO, KPI, year, h. bounds: {KPI: (kind, value) or list of them}, from the UCE
    metadata (bound_rules_from_uce). directions: {KPI: 1 or -1}. scale: {KPI: factor} applied to h.
    Returns (records, kpi table)."""
    bounds = bounds or {}; scale = scale or {}; directions = directions or {}
    sim = sim.copy(); hist = hist.copy()
    sim['KPI'] = sim.KPI.astype(str); hist['KPI'] = hist.KPI.astype(str)
    sim['v'] = pd.to_numeric(sim.v, errors='coerce'); hist['h'] = pd.to_numeric(hist.h, errors='coerce')
    hist['h'] = hist.h * hist.KPI.map(lambda k: scale.get(k, 1.0)).astype(float)
    all_isos = set(hist.ISO)
    R, K = [], []
    for k, sk in sim.groupby('KPI', sort=False):
        rec, summ = classify_kpi(sk, hist[hist.KPI == k], bounds.get(k), all_isos, chance, direction=directions.get(k))
        rec.insert(0, 'KPI', k); R.append(rec); K.append({'KPI': k, **summ})
    return (pd.concat(R, ignore_index=True) if R else pd.DataFrame()), pd.DataFrame(K)


def bound_rules_from_uce(indicators):
    """Bounds and directions from the UCE metadata indicators sheet, the single source of truth. A bound is read
    wherever the normalisation uses goalposts (minmax, minmax_observed, zscore with goalposts, log, truncate,
    distance_to_target). Returns ({KPI: [(kind, value), ...]}, {KPI: direction})."""
    from .checks import clean_kpi_id
    bounds, dirs = {}, {}
    if indicators is None or 'KeyID' not in indicators:
        return bounds, dirs
    for _, r in indicators.dropna(subset=['KeyID']).iterrows():
        k = clean_kpi_id(r['KeyID'])
        norm = str(r.get('normalization', '') or '').strip().lower()
        lo = pd.to_numeric(pd.Series([r.get('goalpost_min')]), errors='coerce').iat[0]
        hi = pd.to_numeric(pd.Series([r.get('goalpost_max')]), errors='coerce').iat[0]
        if norm == 'truncate':
            lo = np.nan
        if norm not in {'minmax', 'minmax_observed', 'zscore', 'log', 'log_observed_range', 'truncate', 'distance_to_target'}:
            continue
        bl = [(kind, float(b)) for kind, b in (('LOWER_FLOOR', lo), ('UPPER_CAP', hi)) if b == b]
        if bl:
            bounds[k] = bl
        dv = pd.to_numeric(pd.Series([r.get('direction')]), errors='coerce').iat[0]
        if dv in (1, -1):
            dirs[k] = int(dv)
    return bounds, dirs
