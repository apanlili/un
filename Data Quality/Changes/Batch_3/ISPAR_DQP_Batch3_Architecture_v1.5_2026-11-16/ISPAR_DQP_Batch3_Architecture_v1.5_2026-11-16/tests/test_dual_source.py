
from pathlib import Path
import sys, pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ispar_architecture.dqp_dual_source_adapter import DQPInputBundle, run_authoritative_and_db_comparison

def runner(sim,hist,**kwargs):
    return {"metadata":sim[["ISO","KPI ID","data_report"]].copy()}

def run():
    a=DQPInputBundle("7","2026","FROZEN_VALIDATED",
        pd.DataFrame({"ISO":["JOR"],"KPI ID":["1"],"data_report":[10.0]}),
        pd.DataFrame({"ISO":["JOR"],"KPI ID":["1"],"h":[9.0]}),
        {"authority":"DQP_VINTAGE_SOURCE_OF_TRUTH"})
    d=DQPInputBundle("7","2026","ISPAR_DB_LATEST",
        pd.DataFrame({"ISO":["JOR"],"KPI ID":["1"],"data_report":[11.0]}),
        pd.DataFrame({"ISO":["JOR"],"KPI ID":["1"],"h":[9.5]}),
        {"authority":"DIAGNOSTIC_ONLY_NOT_VINTAGE_AUTHORITY"})
    r=run_authoritative_and_db_comparison(
        authoritative_bundle=a,db_bundle=d,run_dqp=runner,
        comparison_keys={"metadata":["ISO","KPI ID"]})
    assert r["authoritative_outputs"]["metadata"]["data_report"].iloc[0]==10.0
    assert r["db_outputs"]["metadata"]["data_report"].iloc[0]==11.0

if __name__=="__main__":
    run()
    print("dual-source adapter integration tests: PASS")
