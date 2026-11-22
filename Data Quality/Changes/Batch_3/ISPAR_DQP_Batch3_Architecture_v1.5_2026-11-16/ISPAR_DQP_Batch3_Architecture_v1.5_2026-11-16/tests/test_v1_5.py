from pathlib import Path
import sys, tempfile, csv, os
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import pandas as pd
from ispar_architecture.factory import GovernedInputFactory
from ispar_architecture.precheck_bridge import prepare_checked

ROOT=Path(__file__).resolve().parents[1]
COLS=["index_id","edition","role","source_type","source_id","title","authority_status","local_path","package_member","source_as_of","provenance","notes"]

def run():
    d=tempfile.mkdtemp()
    rows=[["9999","2024","raw_input","FILE","r1","raw.xlsx","FROZEN_VALIDATED","","","","",""],
          ["9999","2024","historical_data","FILE","h1","hist.xlsx","CHECKED_WITH_OPEN_QUESTIONS","","","","","Written today. Open: one cell to confirm at the source"]]
    with open(os.path.join(d,"m.csv"),"w",newline="") as f:
        w=csv.writer(f); w.writerow(COLS); w.writerows(rows)
    with open(os.path.join(d,"approved_provisional_kpi_ids.csv"),"w") as f:
        f.write("index_id,kpi,approved,note\n9999,PROV_X,2026-11-16,test\n")
    fac=GovernedInputFactory.from_files(os.path.join(d,"m.csv"),None,ROOT/"config/executable_rule_projection.csv")
    iso=["DZA","BHR","EGY","IRQ","JOR","KWT","LBN","LBY","MAR","OMN","QAT","SAU"]; v=[1400,2310,155,980,412,77,1203,64,890,301,57,2450]
    sim=pd.concat([pd.DataFrame({"ISO":iso,"KPI":"9001","v":v}),pd.DataFrame({"ISO":iso,"KPI":"PROV_X","v":v})])
    hist=pd.DataFrame({"ISO":iso,"KPI":"9001","year":2024,"h":[("1.4K" if c=="DZA" else float(x)) for c,x in zip(iso,v)]},dtype=object)
    L=lambda records: {"simulator_long":sim,"historical_long":hist,"reader_notes":[],"simulator_data":sim,"historical_data":hist,"kpi_list":["9001","PROV_X"]}
    b,res=prepare_checked(fac,"9999","2024",L)
    assert b.gate_status in ("PASS","PASS_APPROVED_RULE"), b.gate_status                    # open questions do not block
    assert any(f.code=="INPUT_WITH_OPEN_QUESTIONS" and "one cell to confirm" in f.message for f in b.findings)
    assert b.provenance["open_questions"]["historical_data"].startswith("one cell")
    # a KPI with an approved provisional id and no historical series: valid id, kept, reported for that KPI only
    assert any(f.code=="KPI_ID_NOT_VALID" and f.key=="PROV_X" and f.status=="PASS" for f in b.findings)
    assert any(f.code=="KPI_IN_SIMULATOR_NOT_IN_HISTORICAL_FILE" and f.key=="PROV_X" and f.status=="REVIEW" for f in b.findings)
    assert b.provenance["kpis_missing_from_historical_file"]==["PROV_X"] and "PROV_X" in b.kpi_list
    k=res.kpis.set_index("KPI"); assert int(k.countries_comparable["9001"])==12            # the approved 1.4K stays in the comparison
    assert hist.loc[0,"h"]=="1.4K"                                                          # the caller's table is not changed
    print("PASS test_v1_5")

if __name__=="__main__":
    run()
