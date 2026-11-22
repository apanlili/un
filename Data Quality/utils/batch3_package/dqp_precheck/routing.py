"""Route DQP records after the universal precheck and UCE evidence layer.

Architecture
------------
Universal pre-check -> UCE evidence -> pre-classification -> Alfonso residual DQP -> canonical DQP
-> UCE counterfactual -> policy integration.

This module does *not* replace Alfonso's matching/classification code. It decides what is already closed, what must be
held for review, and which residual records Alfonso should receive.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from .checks import Result


@dataclass
class RoutingResult:
    routing_manifest: pd.DataFrame
    preclassified_records: pd.DataFrame
    alfonso_residual_input: pd.DataFrame
    qa_holds: pd.DataFrame
    bound_reference_distribution: pd.DataFrame
    bound_country_evidence: pd.DataFrame

    def summary(self):
        return (self.routing_manifest.groupby(['routing_action','preclassified_bucket'], dropna=False)
                .size().rename('records').reset_index())


def _first_nonnull(s):
    q = s.dropna()
    return q.iloc[0] if len(q) else np.nan


def _hist_summary(hist: pd.DataFrame) -> pd.DataFrame:
    h = hist.copy()
    if 'h_scaled' not in h.columns:
        h['h_scaled'] = h['h']
    h = h[h['h'].notna()].copy()
    if h.empty:
        return pd.DataFrame(columns=['ISO','KPI','historical_series_available','historical_latest_year',
                                     'historical_latest_value_raw','historical_latest_value_comparison'])
    latest = h.sort_values('year').groupby(['ISO','KPI'], as_index=False).tail(1)
    latest = latest[['ISO','KPI','year','h','h_scaled']].rename(columns={
        'year':'historical_latest_year',
        'h':'historical_latest_value_raw',
        'h_scaled':'historical_latest_value_comparison'
    })
    latest['historical_series_available'] = True
    return latest


def _issue_hold_mask(records: pd.DataFrame, issues: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Return (hold mask, reason text) from non-info precheck issues.

    Detected scale-factor reviews are handled separately so a confirmed scale can later proceed.
    """
    mask = pd.Series(False, index=records.index)
    reasons = pd.Series('', index=records.index, dtype=object)
    if issues is None or len(issues) == 0:
        return mask, reasons
    q = issues[issues['severity'].isin(['review','refuse'])].copy()
    q = q[q['check'] != 'scale factor between files']
    for row in q.itertuples(index=False):
        m = pd.Series(True, index=records.index)
        kpi = str(getattr(row, 'KPI', '') or '').strip()
        iso = str(getattr(row, 'ISO', '') or '').strip()
        if kpi:
            m &= records['KPI'].astype(str).eq(kpi)
        if iso:
            m &= records['ISO'].astype(str).eq(iso)
        if not kpi and not iso and getattr(row, 'severity') == 'review':
            # index-wide review without a location is not enough to quarantine all records
            continue
        mask |= m
        txt = str(getattr(row, 'check'))
        reasons.loc[m & reasons.eq('')] = txt
        reasons.loc[m & ~reasons.eq('') & ~reasons.str.contains(txt, regex=False)] += '; ' + txt
    return mask, reasons


def _comparison_conflict_mask(records: pd.DataFrame, issues: pd.DataFrame) -> pd.Series:
    """Issues that make the numerical historical comparison itself ambiguous.

    These must block A1/reference-year closure. Generic low match-share warnings do not: an authoritative cap can
    itself be the reason a KPI has a low raw match share.
    """
    mask = pd.Series(False, index=records.index)
    if issues is None or len(issues) == 0:
        return mask
    blocking = {
        'two series under one KPI ID (historical)',
        'duplicate row, different values (simulator)',
        'one KPI ID, several names (simulator)',
    }
    q = issues[issues['check'].isin(blocking) & issues['severity'].isin(['review','refuse'])]
    for row in q.itertuples(index=False):
        m = pd.Series(True, index=records.index)
        kpi = str(getattr(row, 'KPI', '') or '').strip()
        iso = str(getattr(row, 'ISO', '') or '').strip()
        if kpi:
            m &= records['KPI'].astype(str).eq(kpi)
        if iso:
            m &= records['ISO'].astype(str).eq(iso)
        mask |= m
    return mask


def _match_years_for_kpi(sim_kpi, hist_kpi, value_col='effective_value', rel_tol=0.01):
    """Latest admissible historical match per country, searched from newest to oldest.

    Matching is deliberately simple and ordered by year:
      1) exact numeric equality;
      2) equality at the coarser observed decimal precision;
      3) sign-safe approximate match within ``rel_tol`` using abs(publisher value).

    A non-exact zero never receives a percentage-based approximate match.  The first
    acceptable year encountered while moving backwards is retained.  This helper is
    used to infer a KPI reference vintage; it does not itself assign A/B/C.
    """
    if hist_kpi.empty:
        return pd.DataFrame(columns=['ISO','selected_match_year','selected_match_value','selected_match_type'])
    h = hist_kpi.copy()
    if 'h_scaled' not in h.columns:
        h['h_scaled'] = h['h']
    svals = pd.to_numeric(sim_kpi[value_col], errors='coerce')
    hvals = pd.to_numeric(h['h_scaled'], errors='coerce')

    def dec_count(x):
        out=[]
        for v in pd.Series(x).dropna().astype(float):
            found=6
            for d in range(7):
                if abs(v*(10**d)-round(v*(10**d))) < 1e-6:
                    found=d; break
            out.append(found)
        return int(np.nanquantile(out,0.9)) if out else 6

    d = min(dec_count(svals), dec_count(hvals))
    rows=[]
    for r in sim_kpi[['ISO',value_col]].itertuples(index=False):
        iso=getattr(r,'ISO'); v=getattr(r,value_col)
        if pd.isna(v):
            continue
        hh=h[h['ISO']==iso].copy()
        if hh.empty:
            continue
        hh=hh.sort_values('year', ascending=False)
        for z in hh.itertuples(index=False):
            hv=pd.to_numeric(pd.Series([getattr(z,'h_scaled')]), errors='coerce').iloc[0]
            if pd.isna(hv):
                continue
            match_type=None
            if np.isclose(float(hv), float(v), rtol=0, atol=1e-9):
                match_type='exact'
            elif round(float(hv), d) == round(float(v), d):
                match_type='rounded'
            elif float(v) != 0 and abs(float(hv)-float(v))/abs(float(v)) <= rel_tol:
                match_type='approx'
            if match_type:
                rows.append({'ISO':iso,
                             'selected_match_year':int(getattr(z,'year')),
                             'selected_match_value':float(hv),
                             'selected_match_type':match_type})
                break
    return pd.DataFrame(rows)


def infer_bound_reference_evidence(records: pd.DataFrame, hist: pd.DataFrame):
    """Reference-year evidence for authoritative UCE upper/lower bounds.

    First-pass reference-year inference uses *non-boundary anchor countries*: records whose publisher/effective value is
    not exactly at the bound, so the bound cannot have hidden their raw value.  Boundary countries are then inspected in
    the inferred year.  If their raw value is beyond the bound they support A1; if it equals the bound they remain useful
    corroborating information but are not treated as cap-affected.
    """
    distributions=[]; countries=[]
    h=hist.copy()
    if 'h_scaled' not in h.columns:
        h['h_scaled']=h['h']
    for kpi, g in records.groupby('KPI'):
        types = g['confirmed_bound_type'].dropna().astype(str).unique().tolist() if 'confirmed_bound_type' in g.columns else []
        vals = pd.to_numeric(g.get('confirmed_bound_value'), errors='coerce').dropna().unique().tolist() if 'confirmed_bound_value' in g.columns else []
        if not types or not vals:
            continue
        btype=types[0]; bound=float(vals[0])
        if btype not in ('UPPER_CAP','LOWER_FLOOR'):
            continue
        gg=g.copy()
        vv=pd.to_numeric(gg['effective_value'], errors='coerce')
        boundary=np.isclose(vv, bound, rtol=0, atol=1e-9)
        non_boundary=gg[~boundary & vv.notna()].copy()
        matches=_match_years_for_kpi(non_boundary, h[h['KPI']==kpi], 'effective_value')
        if matches.empty:
            ref_year=None; freq=0; share=np.nan; tie=False
        else:
            counts=matches['selected_match_year'].value_counts().sort_index()
            mx=int(counts.max()); tied=sorted(int(y) for y,c in counts.items() if int(c)==mx)
            ref_year=max(tied); freq=mx; share=mx/len(matches); tie=len(tied)>1
            for y,c in counts.items():
                distributions.append({'KPI':kpi,'bound_type':btype,'bound_value':bound,'matched_year':int(y),
                                      'country_count':int(c),'share':float(c/len(matches)),
                                      'reference_year_selected':int(y)==ref_year})
        for row in gg[boundary].itertuples(index=False):
            iso=row.ISO
            hh=h[(h['KPI']==kpi)&(h['ISO']==iso)&h['h_scaled'].notna()].copy()
            ref_val=np.nan; supported=False; status='NO_REFERENCE_YEAR_COULD_BE_INFERRED'; fallback_year=np.nan; fallback_val=np.nan; boundary_relation='UNKNOWN'
            if ref_year is not None:
                rr=hh[hh['year']==ref_year]
                if len(rr):
                    ref_val=float(rr.iloc[0]['h_scaled'])
                    supported = ref_val > bound if btype=='UPPER_CAP' else ref_val < bound
                    if supported:
                        status='SUPPORTED_AT_REFERENCE_YEAR'; boundary_relation='BEYOND_BOUND'
                    elif np.isclose(ref_val, bound, rtol=0, atol=1e-9):
                        status='AT_BOUNDARY_NOT_CAP_AFFECTED'; boundary_relation='EQUAL_BOUND'
                    else:
                        status='NOT_SUPPORTED_AT_REFERENCE_YEAR'; boundary_relation='WITHIN_BOUND'
                else:
                    status='INSUFFICIENT_REFERENCE_YEAR_EVIDENCE'
                    fb=hh[hh['year']<=ref_year].sort_values('year')
                    if len(fb):
                        fallback_year=float(fb.iloc[-1]['year']); fallback_val=float(fb.iloc[-1]['h_scaled'])
            countries.append({'ISO':iso,'KPI':kpi,'bound_type':btype,'bound_value':bound,'reference_year':ref_year,
                              'reference_year_frequency':freq,'reference_year_share':share,'reference_year_tie':tie,
                              'reference_year_value':ref_val,'bound_supported_at_reference_year':bool(supported),
                              'boundary_relation_at_reference_year':boundary_relation,
                              'bound_evidence_status':status,'fallback_latest_year_at_or_before_reference':fallback_year,
                              'fallback_latest_value':fallback_val})
    return pd.DataFrame(distributions), pd.DataFrame(countries)


def route(precheck: Result, uce_evidence: Optional[pd.DataFrame] = None, *, source_independence=None,
          run_id=None, edition_vintage=None) -> RoutingResult:
    sim=precheck.sim.copy()
    sim['KPI']=sim['KPI'].astype(str)
    rec=sim.rename(columns={'v':'simulator_value'}).copy()
    rec['run_id']=run_id
    rec['index_id']=precheck.meta.get('index_id')
    rec['edition_vintage']=edition_vintage or precheck.meta.get('edition')

    hs=_hist_summary(precheck.hist)
    rec=rec.merge(hs,on=['ISO','KPI'],how='left')
    rec['historical_series_available']=rec['historical_series_available'].eq(True)

    # KPI precheck evidence: scale factor/basis and reconciliation share.
    kcols=[c for c in ['KPI','scale_factor','scale_basis','countries_comparable','share_matched'] if c in precheck.kpis.columns]
    rec=rec.merge(precheck.kpis[kcols].drop_duplicates('KPI'),on='KPI',how='left')
    rec['scale_factor']=pd.to_numeric(rec.get('scale_factor',1.0),errors='coerce').fillna(1.0)
    rec['scale_basis']=rec.get('scale_basis',pd.Series('none',index=rec.index)).fillna('none').astype(str)

    # UCE evidence: cell-level rows and KPI metadata rows can coexist. KPI-only metadata are expanded on merge.
    if uce_evidence is not None and len(uce_evidence):
        ue=uce_evidence.copy(); ue['KPI']=ue['KPI'].astype(str)
        cell=ue[ue['ISO'].notna()].copy() if 'ISO' in ue.columns else pd.DataFrame()
        meta=ue[ue['ISO'].isna()].drop(columns=['ISO']).drop_duplicates('KPI') if 'ISO' in ue.columns else ue.drop_duplicates('KPI')
        if len(meta): rec=rec.merge(meta,on='KPI',how='left',suffixes=('','_meta'))
        if len(cell): rec=rec.merge(cell,on=['ISO','KPI'],how='left',suffixes=('','_cell'))
        # If a column exists in both metadata and cell merges, cell evidence wins when present.
        for c in ['indicator_label','unit','direction','normalization','goalpost_min','goalpost_max','weight','notes',
                  'confirmed_bound_type','confirmed_bound_value','applicability_status','uce_declared_record',
                  'publisher_imputed','imputation_type','value_received','override_value','override_rule_id','effective_value','provenance_code']:
            cc=c+'_cell'
            if cc in rec.columns:
                if c in rec.columns: rec[c]=rec[cc].combine_first(rec[c])
                else: rec[c]=rec[cc]
            cm=c+'_meta'
            if cm in rec.columns:
                if c in rec.columns: rec[c]=rec[c].combine_first(rec[cm])
                else: rec[c]=rec[cm]
    # Defaults when UCE is silent.
    if 'effective_value' not in rec.columns: rec['effective_value']=np.nan
    rec['effective_value']=pd.to_numeric(rec['effective_value'],errors='coerce').combine_first(pd.to_numeric(rec['simulator_value'],errors='coerce'))
    if 'value_received' not in rec.columns: rec['value_received']=np.nan
    rec['value_received']=pd.to_numeric(rec['value_received'],errors='coerce').combine_first(pd.to_numeric(rec['simulator_value'],errors='coerce'))
    if 'applicability_status' not in rec.columns: rec['applicability_status']='APPLICABLE'
    rec['applicability_status']=rec['applicability_status'].fillna('APPLICABLE')
    if 'publisher_imputed' not in rec.columns: rec['publisher_imputed']=False
    rec['publisher_imputed']=rec['publisher_imputed'].eq(True)
    if 'uce_declared_record' not in rec.columns: rec['uce_declared_record']=False
    rec['uce_declared_record']=rec['uce_declared_record'].eq(True)

    # Source-independence is explicit evidence. Silence defaults to PASS, not to a statistical assertion.
    rec['source_independence_status']='PASS'
    if source_independence is not None and len(source_independence):
        si=source_independence.copy(); si['KPI']=si['KPI'].astype(str)
        key=['KPI'] + (['ISO'] if 'ISO' in si.columns else [])
        rec=rec.merge(si[key+['source_independence_status']].drop_duplicates(key),on=key,how='left',suffixes=('','_evidence'))
        rec['source_independence_status']=rec['source_independence_status_evidence'].combine_first(rec['source_independence_status'])
        rec=rec.drop(columns=['source_independence_status_evidence'])

    # Precheck issue holds and transform review.
    hold_mask, hold_reason=_issue_hold_mask(rec, precheck.issues)
    rec['precheck_hold']=hold_mask
    rec['precheck_hold_reason']=hold_reason
    rec['comparison_conflict_hold']=_comparison_conflict_mask(rec, precheck.issues)
    rec['transform_review_status']=np.where((rec['scale_factor']!=1)&rec['scale_basis'].eq('detected'),'PENDING',
                                            np.where((rec['scale_factor']!=1)&rec['scale_basis'].str.contains('confirmed',case=False),'APPROVED','NONE'))
    rec['comparison_transform_type']=np.where(rec['scale_factor']!=1,'SCALE','NONE')
    rec['comparison_scale']=rec['scale_factor']

    # Bound reference-year evidence is calculated before routing A1.
    dist, bcountry=infer_bound_reference_evidence(rec, precheck.hist)
    if len(bcountry):
        rec=rec.merge(bcountry,on=['ISO','KPI'],how='left')
    else:
        rec['bound_evidence_status']=pd.NA
        rec['bound_supported_at_reference_year']=False
    if 'bound_supported_at_reference_year' not in rec.columns:
        rec['bound_supported_at_reference_year']=False
    rec['bound_supported_at_reference_year']=rec['bound_supported_at_reference_year'].eq(True)

    rec['routing_action']=''
    rec['preclassified_bucket']=pd.NA
    rec['classification_source']=pd.NA
    rec['routing_reason_code']=''

    def assign(mask, action, bucket, source, reason):
        m=mask & rec['routing_action'].eq('')
        rec.loc[m,'routing_action']=action
        if bucket is not None: rec.loc[m,'preclassified_bucket']=bucket
        if source is not None: rec.loc[m,'classification_source']=source
        rec.loc[m,'routing_reason_code']=reason

    # A true index-level refusal blocks routing before any cell-level classification.
    if (precheck.issues['severity']=='refuse').any() if len(precheck.issues) else False:
        assign(pd.Series(True,index=rec.index),'HOLD_REVIEW','QA HOLD','PRECHECK','PRECHECK_INDEX_REFUSED')

    assign(rec['applicability_status'].eq('NOT_APPLICABLE'),'CLOSE_BEFORE_ALFONSO','N/A','UCE','UCE_NOT_APPLICABLE')
    assign(rec['publisher_imputed'],'CLOSE_BEFORE_ALFONSO','D','UCE','UCE_DECLARED_IMPUTATION')

    eff=rec['effective_value']
    hist_av=rec['historical_series_available']

    # Deterministic missingness is resolved before representation/match warnings. If there is no report value or no
    # usable history, a scale candidate cannot change that factual state. Index-wide REFUSE has already blocked all rows.
    assign(eff.isna() & hist_av,'CLOSE_BEFORE_ALFONSO','F','PRECHECK_UCE','REPORT_MISSING_HISTORY_AVAILABLE')
    assign(eff.isna() & ~hist_av,'CLOSE_BEFORE_ALFONSO','G','PRECHECK_UCE','REPORT_AND_HISTORY_MISSING')
    assign(eff.notna() & ~hist_av,'CLOSE_BEFORE_ALFONSO','E','PRECHECK','NO_USABLE_HISTORICAL_SERIES')

    # First-time representation candidates and source-independence doubts block only records that actually have a
    # value-to-history comparison to perform.
    comparable = eff.notna() & hist_av
    assign(comparable & rec['transform_review_status'].eq('PENDING'),'HOLD_REVIEW','QA HOLD','PRECHECK','TRANSFORM_REVIEW_REQUIRED')
    assign(comparable & rec['source_independence_status'].isin(['REVIEW','FAIL']),'HOLD_REVIEW','QA HOLD','PRECHECK','SOURCE_INDEPENDENCE_REVIEW')

    # A1 is decisive evidence and is evaluated before generic low-match-share warnings. A cap/floor can itself explain
    # a low raw match share. Genuine conflicting historical series still block A1.
    a1 = rec.get('confirmed_bound_type',pd.Series(index=rec.index,dtype=object)).isin(['UPPER_CAP','LOWER_FLOOR']) \
         & rec['bound_supported_at_reference_year'] & rec['source_independence_status'].eq('PASS') \
         & ~rec['comparison_conflict_hold']
    assign(a1,'CLOSE_BEFORE_ALFONSO','A1','PRECHECK_UCE','CURRENT_VALUE_VALID_BOUND_TREATMENT')

    # Other unresolved precheck issues remain QA holds for the residual comparison.
    assign(rec['precheck_hold'],'HOLD_REVIEW','QA HOLD','PRECHECK','PRECHECK_UNRESOLVED')

    assign(pd.Series(True,index=rec.index),'SEND_TO_ALFONSO','UNRESOLVED',None,'ALFONSO_RESIDUAL')

    preclassified=rec[rec['routing_action'].eq('CLOSE_BEFORE_ALFONSO')].copy()
    residual=rec[rec['routing_action'].eq('SEND_TO_ALFONSO')].copy()
    holds=rec[rec['routing_action'].eq('HOLD_REVIEW')].copy()
    return RoutingResult(rec.reset_index(drop=True),preclassified.reset_index(drop=True),residual.reset_index(drop=True),
                         holds.reset_index(drop=True),dist.reset_index(drop=True),bcountry.reset_index(drop=True))


def merge_alfonso(routing: RoutingResult, alfonso: pd.DataFrame, bucket_col='bucket') -> pd.DataFrame:
    """Merge Alfonso's residual result into one canonical DQP table."""
    a=alfonso.copy(); a['KPI']=a['KPI'].astype(str)
    allowed=set(map(tuple,routing.alfonso_residual_input[['ISO','KPI']].drop_duplicates().to_numpy()))
    incoming=set(map(tuple,a[['ISO','KPI']].drop_duplicates().to_numpy()))
    extra=incoming-allowed
    if extra:
        raise AssertionError(f'Alfonso returned {len(extra)} records that were not routed to him; examples: {list(extra)[:5]}')
    out=routing.routing_manifest.copy()
    out=out.merge(a[['ISO','KPI',bucket_col]].rename(columns={bucket_col:'alfonso_bucket'}),on=['ISO','KPI'],how='left')
    out['final_bucket']=out['preclassified_bucket']
    m=out['routing_action'].eq('SEND_TO_ALFONSO')
    out.loc[m,'final_bucket']=out.loc[m,'alfonso_bucket']
    out.loc[m & out['alfonso_bucket'].notna(),'classification_source']='ALFONSO'
    out['final_reason_code']=np.where(m & out['alfonso_bucket'].notna(),'ALFONSO_'+out['alfonso_bucket'].astype(str),out['routing_reason_code'])
    # Every non-hold record must have exactly one final result.
    bad=out[~out['routing_action'].eq('HOLD_REVIEW') & out['final_bucket'].isna()]
    if len(bad):
        raise AssertionError(f'{len(bad)} non-hold records have no final bucket')
    return out


def counterfactual_queue(canonical: pd.DataFrame, alternatives: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    """Identify DQP findings eligible for the later UCE materiality scenario.

    No alternative value -> no scenario. This function does not calculate scores/ranks itself.
    """
    out=canonical[['ISO','KPI','final_bucket']].copy()
    if alternatives is None or len(alternatives)==0:
        out['counterfactual_candidate_value']=np.nan
        out['counterfactual_eligible']=False
        out['counterfactual_reason']='NO_DEFENSIBLE_ALTERNATIVE'
        return out
    alt=alternatives.copy(); alt['KPI']=alt['KPI'].astype(str)
    out=out.merge(alt,on=['ISO','KPI'],how='left')
    valcol='counterfactual_candidate_value'
    if valcol not in out.columns: raise ValueError(f'alternatives must contain {valcol}')
    out['counterfactual_eligible']=out[valcol].notna()
    out['counterfactual_reason']=np.where(out['counterfactual_eligible'],'READY_FOR_UCE_SCENARIO','NO_DEFENSIBLE_ALTERNATIVE')
    return out
