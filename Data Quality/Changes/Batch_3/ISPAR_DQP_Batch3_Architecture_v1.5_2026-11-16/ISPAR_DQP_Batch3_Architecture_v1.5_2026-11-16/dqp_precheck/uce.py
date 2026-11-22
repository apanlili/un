"""Adapters that turn UCE evidence tables into the record-level fields used by the DQP router.

The router never assumes UCE tables are complete. Missing UCE rows mean "no explicit UCE evidence for this cell",
not that the publisher value is wrong or that a value is not imputed.
"""
from __future__ import annotations

import re
from typing import Optional

import numpy as np
import pandas as pd

from .checks import clean_kpi_id

DECLARED_IMPUTATION_CODES = {
    'publisher_imputed', 'group_mean'
}

# UCE provenance codes `reconstructed` and `fallback` are calculation/provenance context, not publisher imputations.
# The v41 dqp_tables_README defines them as triplet means/ratios recomputed from, or retained from, publisher components.
# They therefore remain available as atomic evidence but must not close D by themselves.


def _norm_keyid(s: pd.Series) -> pd.Series:
    return s.map(clean_kpi_id)


def _filter_uce(df: Optional[pd.DataFrame], *, uce_index_id=None, year=None, vintage=None) -> pd.DataFrame:
    if df is None or len(df) == 0:
        return pd.DataFrame()
    d = df.copy()
    if uce_index_id is not None and 'index_id' in d.columns:
        d = d[d['index_id'].astype(str) == str(uce_index_id)]
    if year is not None and 'year' in d.columns:
        d = d[pd.to_numeric(d['year'], errors='coerce') == int(year)]
    if vintage is not None and 'vintage' in d.columns:
        d = d[d['vintage'].astype(str) == str(vintage)]
    if 'stage' in d.columns:
        raw = d[d['stage'].astype(str).str.lower() == 'raw']
        if len(raw):
            d = raw
    if 'ISO' in d.columns:
        d['ISO'] = d['ISO'].astype(str).str.strip().str.upper()
    keycol = 'KeyID' if 'KeyID' in d.columns else ('KPI' if 'KPI' in d.columns else None)
    if keycol:
        d['KPI'] = _norm_keyid(d[keycol])
    return d


def _first_nonnull(s):
    q = s.dropna()
    return q.iloc[0] if len(q) else np.nan


def build_uce_evidence(
    declared: Optional[pd.DataFrame] = None,
    effective_vs_pasted: Optional[pd.DataFrame] = None,
    indicators: Optional[pd.DataFrame] = None,
    *,
    uce_index_id=None,
    year=None,
    vintage=None,
) -> pd.DataFrame:
    """Return one UCE evidence row per (ISO, KPI).

    `declared` is the UCE declared-imputation/N-A table.
    `effective_vs_pasted` contains cells where the effective value differs from the first paste.
    `indicators` is the UCE indicator metadata sheet for the vintage.

    Bound extraction is deliberately conservative: an upper input cap is inferred only when the notes explicitly
    contain a cap/capped/caps statement and goalpost_max is present. Floors are *not* inferred from generic
    "floored at 0" score-transform notes because those can describe the score function rather than the raw input.
    Explicit future `confirmed_bound_type/value` columns, if present, take precedence.
    """
    ddecl = _filter_uce(declared, uce_index_id=uce_index_id, year=year, vintage=vintage)
    deff = _filter_uce(effective_vs_pasted, uce_index_id=uce_index_id, year=year, vintage=vintage)

    frames = []
    if len(ddecl):
        x = ddecl.copy()
        x['_declared_record'] = True
        x['_effective_record'] = False
        frames.append(x)
    if len(deff):
        x = deff.copy()
        x['_declared_record'] = False
        x['_effective_record'] = True
        frames.append(x)

    if frames:
        all_rows = pd.concat(frames, ignore_index=True, sort=False)
        keep_cols = [c for c in [
            'ISO','KPI','value_received','override_value','override_rule_id','effective_value','provenance_code',
            '_declared_record','_effective_record'
        ] if c in all_rows.columns]
        all_rows = all_rows[keep_cols]
        agg = {c: _first_nonnull for c in all_rows.columns if c not in ('ISO','KPI','_declared_record','_effective_record')}
        if '_declared_record' in all_rows.columns:
            agg['_declared_record'] = 'max'
        if '_effective_record' in all_rows.columns:
            agg['_effective_record'] = 'max'
        ev = all_rows.groupby(['ISO','KPI'], as_index=False).agg(agg)
    else:
        ev = pd.DataFrame(columns=['ISO','KPI'])

    if len(ev):
        pc = ev.get('provenance_code', pd.Series(index=ev.index, dtype=object)).astype(str).str.lower()
        ev['applicability_status'] = np.where(pc.eq('not_applicable'), 'NOT_APPLICABLE', 'APPLICABLE')
        ev['uce_declared_record'] = ev.get('_declared_record', pd.Series(False, index=ev.index)).eq(True)
        ev['publisher_imputed'] = ev['uce_declared_record'] & pc.isin(DECLARED_IMPUTATION_CODES)
        ev['imputation_type'] = np.where(ev['publisher_imputed'], pc, np.where(pc.eq('not_applicable'), 'not_applicable', pd.NA))
    else:
        ev['applicability_status'] = pd.Series(dtype=object)
        ev['uce_declared_record'] = pd.Series(dtype=bool)
        ev['publisher_imputed'] = pd.Series(dtype=bool)
        ev['imputation_type'] = pd.Series(dtype=object)

    # KPI-level calculation metadata.
    if indicators is not None and len(indicators):
        m = indicators.copy()
        keycol = 'KeyID' if 'KeyID' in m.columns else ('KPI' if 'KPI' in m.columns else None)
        if keycol is None:
            raise ValueError('UCE indicator metadata must contain KeyID or KPI')
        m['KPI'] = _norm_keyid(m[keycol])
        cols = [c for c in [
            'KPI','indicator_label','unit','direction','normalization','goalpost_min','goalpost_max','weight','notes',
            'confirmed_bound_type','confirmed_bound_value'
        ] if c in m.columns]
        m = m[cols].drop_duplicates('KPI')

        if 'confirmed_bound_type' not in m.columns:
            m['confirmed_bound_type'] = pd.NA
        if 'confirmed_bound_value' not in m.columns:
            m['confirmed_bound_value'] = np.nan

        notes_raw = m.get('notes', pd.Series('', index=m.index)).fillna('').astype(str)
        notes = notes_raw.str.lower()
        cap_value = pd.to_numeric(m.get('goalpost_max', np.nan), errors='coerce')
        explicit_missing = m['confirmed_bound_type'].isna() | m['confirmed_bound_type'].astype(str).str.strip().eq('')

        # Conservative fallback for legacy UCE metadata without explicit confirmed_bound_* columns.
        # A generic mention of a cap is insufficient: the note may describe an ignored alternative or a score-space cap.
        # Infer an input upper cap only if the numeric goalpost_max itself is explicitly mentioned in a cap-related note
        # and the note does not say that the candidate cap is ignored.
        def goalpost_named(note, value):
            if pd.isna(value):
                return False
            nums = re.findall(r'(?<![A-Za-z])[-+]?\d+(?:\.\d+)?', str(note))
            return any(np.isclose(float(tok), float(value), rtol=0, atol=max(1e-9, abs(float(value))*1e-9)) for tok in nums)

        cap_note = notes.str.contains(r'\bcap(?:s|ped|ping)?\b', regex=True)
        ignored = notes.str.contains(r'\bignored?\b|not\s+(?:an?\s+)?cap', regex=True)
        named = pd.Series([goalpost_named(n, v) for n, v in zip(notes_raw, cap_value)], index=m.index)
        inferred = explicit_missing & cap_note & ~ignored & cap_value.notna() & named
        m.loc[inferred, 'confirmed_bound_type'] = 'UPPER_CAP'
        m.loc[inferred, 'confirmed_bound_value'] = cap_value[inferred]

        if len(ev):
            ev = ev.merge(m, on='KPI', how='outer')
        else:
            # no cell-level evidence: metadata still matters; ISO is unknown until merge to simulator in router
            ev = m.copy()
            ev['ISO'] = pd.NA
            ev['applicability_status'] = pd.NA
            ev['uce_declared_record'] = False
            ev['publisher_imputed'] = False
            ev['imputation_type'] = pd.NA
    return ev


def read_uce_tables(declared_csv=None, effective_csv=None, metadata_xlsx=None, **kwargs) -> pd.DataFrame:
    declared = pd.read_csv(declared_csv, dtype={'KeyID':str}) if declared_csv else None
    effective = pd.read_csv(effective_csv, dtype={'KeyID':str}) if effective_csv else None
    indicators = pd.read_excel(metadata_xlsx, sheet_name='indicators') if metadata_xlsx else None
    return build_uce_evidence(declared, effective, indicators, **kwargs)
