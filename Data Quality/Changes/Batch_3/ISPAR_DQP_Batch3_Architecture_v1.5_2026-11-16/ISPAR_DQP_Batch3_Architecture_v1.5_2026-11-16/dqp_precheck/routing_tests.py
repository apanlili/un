"""Known-answer routing tests R01-R14. Run: python -m dqp_precheck.routing_tests"""
import numpy as np
import pandas as pd

from .checks import Result
from .routing import route, merge_alfonso, counterfactual_queue
from .uce import build_uce_evidence


def _result(sim_rows, hist_rows=(), *, scale_factor=1.0, scale_basis='none', issues=(), index_id='9999', edition=2026):
    sim = pd.DataFrame(sim_rows, columns=['ISO','Country','KPI','KPI name','v'])
    hist = pd.DataFrame(hist_rows, columns=['ISO','KPI','year','h']) if hist_rows else pd.DataFrame(columns=['ISO','KPI','year','h'])
    hist['h_scaled'] = pd.to_numeric(hist.get('h'), errors='coerce') * float(scale_factor) if len(hist) else pd.Series(dtype=float)
    kpis = pd.DataFrame([{'KPI':str(k),'scale_factor':scale_factor,'scale_basis':scale_basis,
                          'countries_comparable':8,'share_matched':1.0} for k in sim.KPI.astype(str).unique()])
    issue_df = pd.DataFrame(issues, columns=['check','severity','KPI','ISO','n','detail']) if issues else pd.DataFrame(columns=['check','severity','KPI','ISO','n','detail'])
    return Result('refuse' if (issue_df.severity=='refuse').any() else ('review' if (issue_df.severity=='review').any() else 'pass'),
                  sim, hist, issue_df, pd.DataFrame(columns=['kind','file','from','to','rows','reason']), kpis,
                  pd.DataFrame(columns=['ISO','in_simulator']), {'index_id':index_id,'edition':edition,'params':{}})


def _uce(rows=(), meta=()):
    # rows: ISO,KPI,effective,provenance,declared
    declared=[]; eff=[]
    for iso,kpi,val,prov,decl in rows:
        r={'vintage':'X_2026','index_id':'X','year':2026,'ISO':iso,'KeyID':kpi,'stage':'raw',
           'value_received':val,'override_value':np.nan,'override_rule_id':'R','effective_value':val,'provenance_code':prov}
        (declared if decl else eff).append(r)
    md=pd.DataFrame(meta) if meta else None
    return build_uce_evidence(pd.DataFrame(declared), pd.DataFrame(eff), md, uce_index_id='X', year=2026)


CASES=[]
def case(cid,text):
    def deco(f): CASES.append((cid,text,f)); return f
    return deco


@case('R01','UCE not_applicable closes before Alfonso as N/A')
def r01():
    pre=_result([('FRA','France','1','X',1.0)], [('FRA','1',2024,1.0)])
    ue=_uce([('FRA','1',1.0,'not_applicable',True)])
    rr=route(pre,ue)
    x=rr.routing_manifest.iloc[0]
    return x.routing_action=='CLOSE_BEFORE_ALFONSO' and x.preclassified_bucket=='N/A'


@case('R02','Declared UCE imputation closes before Alfonso as D')
def r02():
    pre=_result([('FRA','France','1','X',2.5)], [('FRA','1',2024,2.0)])
    ue=_uce([('FRA','1',2.5,'publisher_imputed',True)])
    x=route(pre,ue).routing_manifest.iloc[0]
    return x.preclassified_bucket=='D' and x.classification_source=='UCE'


@case('R03','Effective value missing but history exists -> F')
def r03():
    pre=_result([('FRA','France','1','X',np.nan)], [('FRA','1',2024,2.0)])
    x=route(pre).routing_manifest.iloc[0]
    return x.preclassified_bucket=='F'


@case('R04','Effective value missing and no history -> G')
def r04():
    pre=_result([('FRA','France','1','X',np.nan)])
    x=route(pre).routing_manifest.iloc[0]
    return x.preclassified_bucket=='G'


@case('R05','Effective value present and no usable history -> E')
def r05():
    pre=_result([('FRA','France','1','X',3.0)])
    x=route(pre).routing_manifest.iloc[0]
    return x.preclassified_bucket=='E'


@case('R06','Confirmed cap plus reference-year evidence closes A1')
def r06():
    sim=[]; hist=[]
    # Six unaffected countries reveal 2023 as the reference year.
    for i,iso in enumerate(['FRA','DEU','ITA','ESP','NLD','BEL']):
        v=80+i
        sim.append((iso,iso,'1','X',v))
        hist += [(iso,'1',2022,v-1),(iso,'1',2023,v)]
    sim.append(('BHR','Bahrain','1','X',120.0))
    hist += [('BHR','1',2022,119.0),('BHR','1',2023,153.9)]
    pre=_result(sim,hist)
    meta=[{'KeyID':'1','indicator_label':'X','goalpost_max':120.0,'goalpost_min':np.nan,'unit':'x','direction':1,
           'normalization':'zscore','weight':1,'notes':'publisher caps the source value at 120'}]
    ue=_uce([],meta)
    rr=route(pre,ue)
    x=rr.routing_manifest.query("ISO=='BHR'").iloc[0]
    return x.preclassified_bucket=='A1' and bool(x.bound_supported_at_reference_year) and int(x.reference_year)==2023


@case('R07','First-time detected scale factor is held for review')
def r07():
    pre=_result([('FRA','France','1','X',100.0)], [('FRA','1',2024,1.0)], scale_factor=100, scale_basis='detected')
    x=route(pre).routing_manifest.iloc[0]
    return x.routing_action=='HOLD_REVIEW' and x.routing_reason_code=='TRANSFORM_REVIEW_REQUIRED'


@case('R08','Confirmed scale factor changes comparison space but residual proceeds to Alfonso')
def r08():
    pre=_result([('FRA','France','1','X',100.0)], [('FRA','1',2024,1.0)], scale_factor=100, scale_basis='confirmed in metadata')
    x=route(pre).routing_manifest.iloc[0]
    return x.routing_action=='SEND_TO_ALFONSO' and x.comparison_transform_type=='SCALE' and x.comparison_scale==100


@case('R09','Index-level ambiguous identity/refusal blocks routing')
def r09():
    issues=[('one code for two countries','refuse','','CYP',2,'ambiguous')]
    pre=_result([('CYP','Cyprus','1','X',1.0)], [('CYP','1',2024,1.0)], issues=issues)
    x=route(pre).routing_manifest.iloc[0]
    return x.routing_action=='HOLD_REVIEW' and x.routing_reason_code=='PRECHECK_INDEX_REFUSED'


@case('R10','Explicit source-independence failure is held, not classified A')
def r10():
    pre=_result([('FRA','France','1','X',1.0)], [('FRA','1',2024,1.0)])
    si=pd.DataFrame([{'ISO':'FRA','KPI':'1','source_independence_status':'FAIL'}])
    x=route(pre,source_independence=si).routing_manifest.iloc[0]
    return x.routing_action=='HOLD_REVIEW' and x.routing_reason_code=='SOURCE_INDEPENDENCE_REVIEW'


@case('R11','Clean unresolved observation is sent to Alfonso')
def r11():
    pre=_result([('FRA','France','1','X',1.0)], [('FRA','1',2024,0.9),('FRA','1',2023,1.0)])
    x=route(pre).routing_manifest.iloc[0]
    return x.routing_action=='SEND_TO_ALFONSO' and x.preclassified_bucket=='UNRESOLVED'


@case('R12','Canonical merge accepts Alfonso only for routed residual')
def r12():
    pre=_result([('FRA','France','1','X',1.0)], [('FRA','1',2024,1.0)])
    rr=route(pre)
    c=merge_alfonso(rr,pd.DataFrame([{'ISO':'FRA','KPI':'1','bucket':'A'}]))
    return c.final_bucket.iloc[0]=='A' and c.classification_source.iloc[0]=='ALFONSO'


@case('R13','Defensible alternative enters post-DQP UCE counterfactual queue')
def r13():
    canonical=pd.DataFrame([{'ISO':'FRA','KPI':'1','final_bucket':'B'}])
    alt=pd.DataFrame([{'ISO':'FRA','KPI':'1','counterfactual_candidate_value':2.0,'counterfactual_value_source':'Source 2025'}])
    q=counterfactual_queue(canonical,alt).iloc[0]
    return bool(q.counterfactual_eligible) and q.counterfactual_reason=='READY_FOR_UCE_SCENARIO'


@case('R14','No defensible alternative means no counterfactual')
def r14():
    canonical=pd.DataFrame([{'ISO':'FRA','KPI':'1','final_bucket':'C'}])
    q=counterfactual_queue(canonical).iloc[0]
    return not bool(q.counterfactual_eligible) and q.counterfactual_reason=='NO_DEFENSIBLE_ALTERNATIVE'



@case('R15','A note about an ignored alternative cap does not create a false UCE bound')
def r15():
    pre=_result([('KHM','Cambodia','1245','Loans',11.071171)], [('KHM','1245',2024,11.361378)])
    meta=[{'KeyID':'1245','indicator_label':'Loans','goalpost_max':11.071171,'goalpost_min':np.nan,'unit':'x','direction':1,
           'normalization':'minmax_observed','weight':1,
           'notes':'simulator also caps at 8.54637 (> 8.54637 -> 100): 0 economies between that value and the max; ignored'}]
    ue=_uce([],meta)
    assert ue['confirmed_bound_type'].isna().all()
    x=route(pre,ue).routing_manifest.iloc[0]
    return x.preclassified_bucket=='UNRESOLVED' and x.routing_action=='SEND_TO_ALFONSO'


@case('R16','UCE reconstructed/fallback provenance is context, not automatic D')
def r16():
    pre=_result([('FRA','France','1','X',2.5)], [('FRA','1',2024,2.5)])
    ue=_uce([('FRA','1',2.5,'reconstructed',True)])
    x=route(pre,ue).routing_manifest.iloc[0]
    return x.routing_action=='SEND_TO_ALFONSO' and x.preclassified_bucket=='UNRESOLVED'


@case('R17','Pending scale does not block deterministic E when no historical series exists')
def r17():
    pre=_result([('FRA','France','1','X',100.0)], [], scale_factor=100, scale_basis='detected')
    x=route(pre).routing_manifest.iloc[0]
    return x.routing_action=='CLOSE_BEFORE_ALFONSO' and x.preclassified_bucket=='E'


@case('R18','Reference-year search starts with the latest available acceptable match, not an older exact match')
def r18():
    sim=[]; hist=[]
    # Four anchor countries: 2024 is within 1%; 2022 is exact. Latest-first logic must choose 2024.
    for i,iso in enumerate(['FRA','DEU','ITA','ESP']):
        v=100.0+i
        sim.append((iso,iso,'1','X',v))
        hist += [(iso,'1',2022,v),(iso,'1',2024,v*0.995)]
    sim.append(('BHR','Bahrain','1','X',120.0))
    hist += [('BHR','1',2022,120.0),('BHR','1',2024,153.9)]
    pre=_result(sim,hist)
    meta=[{'KeyID':'1','indicator_label':'X','goalpost_max':120.0,'goalpost_min':np.nan,'unit':'x','direction':1,
           'normalization':'zscore','weight':1,'notes':'publisher caps the source value at 120'}]
    rr=route(pre,_uce([],meta))
    x=rr.routing_manifest.query("ISO=='BHR'").iloc[0]
    return int(x.reference_year)==2024 and x.preclassified_bucket=='A1'


@case('R19','A country equal to the cap in the reference year is informative but is not cap-affected A1')
def r19():
    sim=[]; hist=[]
    for i,iso in enumerate(['FRA','DEU','ITA','ESP']):
        v=80.0+i
        sim.append((iso,iso,'1','X',v))
        hist += [(iso,'1',2023,v-1),(iso,'1',2024,v)]
    sim.append(('BHR','Bahrain','1','X',120.0))
    hist += [('BHR','1',2024,120.0)]
    pre=_result(sim,hist)
    meta=[{'KeyID':'1','indicator_label':'X','goalpost_max':120.0,'goalpost_min':np.nan,'unit':'x','direction':1,
           'normalization':'zscore','weight':1,'notes':'publisher caps the source value at 120'}]
    rr=route(pre,_uce([],meta))
    x=rr.routing_manifest.query("ISO=='BHR'").iloc[0]
    return x.routing_action=='SEND_TO_ALFONSO' and x.bound_evidence_status=='AT_BOUNDARY_NOT_CAP_AFFECTED'

def main():
    res=[]
    for cid,text,f in CASES:
        try:
            ok=bool(f()); err=''
        except Exception as e:
            ok=False; err=f'{type(e).__name__}: {e}'
        res.append((cid,'pass' if ok else 'FAIL',text,err))
    for x in res:
        print(f'{x[0]}  {x[1]:4}  {x[2]}' + (f' [{x[3]}]' if x[3] else ''))
    n=sum(x[1]=='pass' for x in res)
    print(f'\n{n} of {len(res)} routing tests pass')
    return n==len(res)

if __name__=='__main__':
    import sys
    sys.exit(0 if main() else 1)
