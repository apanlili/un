
from pathlib import Path
import pandas as pd, json

FINAL_PREFIXES=("Decided","Resolved","Applied","Recorded")
OPEN_WORDS=("open","proposal","proposed","in progress","pending","ambiguous","partly")

def compile_rule_snapshot(decisions_xlsx, keyid_xlsx, concordance_xlsx, out_csv):
    rules=[]
    dec=pd.read_excel(decisions_xlsx,sheet_name="Decisions",dtype=str).fillna("")
    for _,r in dec.iterrows():
        status=r.get("Status","").strip()
        decision=r.get("Decision","").strip()
        if not decision:
            continue
        if not any(status.startswith(p) for p in FINAL_PREFIXES):
            continue
        if any(w in status.lower() for w in OPEN_WORDS):
            continue
        rules.append({
            "rule_id":r.get("ID",""),
            "status":"DECIDED" if not status.startswith("Applied") else "APPLIED",
            "scope":"DECISION",
            "index_id":r.get("Index",""),
            "edition":r.get("Vintage",""),
            "role":"",
            "key":"",
            "rule_type":r.get("Decision type",""),
            "parameter":decision,
            "source_register":"ISPAR Decisions Register",
            "evidence":r.get("Evidence",""),
            "decision_date":r.get("Decision date",""),
            "notes":r.get("Topic",""),
        })

    can=pd.read_excel(keyid_xlsx,sheet_name="Canonical",dtype=str).fillna("")
    for _,r in can.iterrows():
        # Canonical tab is verified-only by register design.
        kid=r.get("KeyID",r.get("KPI_ID",""))
        if not kid: 
            continue
        rules.append({
            "rule_id":f"KEYID::{r.get('Index ID',r.get('Index_ID',''))}::{r.get('Vintage','')}::{kid}",
            "status":"VERIFIED",
            "scope":"KEYID_CANONICAL",
            "index_id":r.get("Index ID",r.get("Index_ID","")),
            "edition":r.get("Vintage",""),
            "role":"identity",
            "key":kid,
            "rule_type":"CANONICAL_KEYID",
            "parameter":r.get("Label",r.get("Indicator","")),
            "source_register":"ISPAR KeyID Canonical Register",
            "evidence":r.get("Notes",""),
            "decision_date":"",
            "notes":"",
        })

    xls=pd.ExcelFile(concordance_xlsx)
    sheet=next((s for s in xls.sheet_names if "KPI_Vintage_Map" in s),xls.sheet_names[-1])
    con=pd.read_excel(concordance_xlsx,sheet_name=sheet,dtype=str).fillna("")
    for _,r in con.iterrows():
        review=r.get("Review_status","")
        if not ("Decided" in review or "Verified by NG" in review):
            continue
        kid=r.get("KeyID","")
        if not kid:
            continue
        rules.append({
            "rule_id":f"CONCORDANCE::{r.get('Index_ID','')}::{r.get('Vintage','')}::{kid}",
            "status":"VERIFIED" if "Verified" in review else "DECIDED",
            "scope":"KEYID_CONCORDANCE",
            "index_id":r.get("Index_ID",""),
            "edition":r.get("Vintage",""),
            "role":"identity",
            "key":kid,
            "rule_type":"CONCORDANCE",
            "parameter":r.get("Canonical_KeyID",""),
            "source_register":"ISPAR KeyID Concordance",
            "evidence":r.get("Evidence",""),
            "decision_date":"",
            "notes":r.get("Issue",""),
        })

    out=pd.DataFrame(rules)
    out.to_csv(out_csv,index=False)
    return {
        "rules":len(out),
        "decision_rules":int((out.source_register=="ISPAR Decisions Register").sum()),
        "canonical_rules":int((out.source_register=="ISPAR KeyID Canonical Register").sum()),
        "concordance_rules":int((out.source_register=="ISPAR KeyID Concordance").sum()),
    }

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument("--decisions",required=True)
    p.add_argument("--keyids",required=True)
    p.add_argument("--concordance",required=True)
    p.add_argument("--out",required=True)
    a=p.parse_args()
    print(json.dumps(compile_rule_snapshot(a.decisions,a.keyids,a.concordance,a.out),indent=2))
