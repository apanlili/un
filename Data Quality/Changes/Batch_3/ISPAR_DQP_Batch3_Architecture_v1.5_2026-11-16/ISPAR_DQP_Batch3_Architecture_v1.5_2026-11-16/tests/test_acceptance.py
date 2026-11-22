
from pathlib import Path
import sys, pandas as pd, csv, zipfile, re
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ispar_architecture.core import SharedManifest

ROOT=Path(__file__).resolve().parents[1]

def run():
    # Current-23 manifest: 23 unique products; every non-HOLD product has both authoritative roles.
    m=SharedManifest.from_csv(ROOT/"config/current23_manifest.csv")
    products=sorted(set((r.index_id,r.edition) for r in m.records if r.role=="raw_input"))
    assert len(products)==23
    AUTH={"FROZEN_VALIDATED","CLEAN","CHECKED_WITH_OPEN_QUESTIONS"}   # v1.5: a checked file with open questions runs
    hold=0
    for idx,ed in products:
        raw=m.rows(idx,ed,"raw_input")
        hist=m.rows(idx,ed,"historical_data")
        if any(r.authority_status=="HOLD" for r in raw+hist):
            hold += 1
            continue
        assert len([r for r in raw if r.authority_status in AUTH])==1
        assert len([r for r in hist if r.authority_status in AUTH])==1
    assert hold==1   # LNOB: no historical file

    # Gate status evidence (v1.5): pre-check run on the 23 index-editions, files of the manifest in force on 16 Nov 2026.
    s=pd.read_csv(ROOT/"evidence/current23/current23_gate_status_v1.5.csv",dtype=str).fillna("")
    assert len(s)==23
    assert (s["dqp_runs"]=="yes").sum()==18
    assert set(s.loc[s.gate_v1_5=="HOLD","vintage_code"])=={"LNOB_2026"}
    assert set(s.loc[s.gate_v1_5=="REVIEW","vintage_code"])=={"WPS_2025","GTMI_2022","IIAG_2024","GII_2026"}
    ss=s.set_index("vintage_code")
    assert (s.blocked_countries=="").all()
    # index-editions whose historical file is checked with open questions run, and the questions are reported
    for v in ("EGDI_2024","EPART_2024","WPF_2026","PHDI_2025","IDI_2024","BTI_2026"):
        assert ss.dqp_runs[v]=="yes" and "historical_data" in ss.inputs_with_open_questions[v] and ss.open_questions[v]!=""
    # a KPI of the simulator with no historical series is reported for that KPI only; the index-edition runs
    assert ss.kpis_missing_from_historical_file["BTI_2026"]=="BTI_Q13F" and ss.dqp_runs["BTI_2026"]=="yes"
    assert ss.kpis_missing_from_historical_file["GTMI_2022"]=="GTMI_I_31_3"
    # WBL 2.0 is compared through the file with the role source_questions
    assert ss.comparison_through_source_questions["WBL2_2026"]=="True"
    # approved comparison factors (evidence of v1.4, unchanged): one rule, confirmed by the data
    k=pd.read_csv(ROOT/"evidence/current23/current23_matching_with_without_factors_v1.4.csv",dtype=str)
    f=k[k.factor_detected.astype(float)!=1]
    assert set(zip(f.vintage_code,f.KPI))=={("FII_2025","1332")}
    assert (f.factor_approved.astype(float)==100).all()

    # UCE v43: 74 validated vintage folders and role gate previously proven complete.
    u=pd.read_csv(ROOT/"evidence/uce_v43/uce_v43_required_role_gate.csv",dtype=str).fillna("")
    assert len(u)==74
    assert (u.role_gate=="PASS").all()

    # Product universe is 76 (74 UCE v43 + IDI 2024 + IIAG 2024).
    d=pd.read_csv(ROOT/"config/dqp_product_universe_76.csv",dtype=str).fillna("")
    assert len(d)==76
    assert set(["IDI_2024","IIAG_2024"]).issubset(set(d.vintage_code))

    # Rules are compiled from authoritative registers, not manually invented.
    r=pd.read_csv(ROOT/"config/compiled_rules.csv",dtype=str).fillna("")
    assert len(r)>0
    assert set(r.source_register).issubset({
        "ISPAR Decisions Register","ISPAR KeyID Canonical Register","ISPAR KeyID Concordance"
    })
    assert not r.status.str.contains("OPEN|PROPOS",case=False,regex=True).any()

if __name__=="__main__":
    run()
    print("architecture acceptance tests: PASS")
