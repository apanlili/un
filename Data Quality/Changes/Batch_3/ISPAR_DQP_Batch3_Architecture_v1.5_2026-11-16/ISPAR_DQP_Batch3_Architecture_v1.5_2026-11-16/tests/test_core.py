
from pathlib import Path
import csv, math, sys, tempfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ispar_architecture.core import *

def run():
    # Numeric parser
    assert parse_numeric_token("1.4K") == (1400.0,"numeric_shorthand")
    assert parse_numeric_token("..")[1] == "missing"

    # Historical code: never silently collapse a split predecessor.
    rows=[
      {"old_code":"ANT","old_name":"Netherlands Antilles","last_year_valid":2010,"current_code":"CUW","status":"official"},
      {"old_code":"ANT","old_name":"Netherlands Antilles","last_year_valid":2010,"current_code":"SXM","status":"official"},
      {"old_code":"ANT","old_name":"Netherlands Antilles","last_year_valid":2010,"current_code":"BES","status":"official"},
    ]
    r=resolve_historical_code("ANT",1999,rows)
    assert r["status"]=="HISTORICAL_CODE_VALID"
    assert r["map_to_successor"] is False

    # Gate blocks unresolved authority and passes one authoritative record.
    records=[
      ManifestRecord("1","2026","raw_input","FILE","A","raw","FROZEN_VALIDATED"),
      ManifestRecord("1","2026","historical_data","FILE","B","hist","FROZEN_VALIDATED"),
      ManifestRecord("2","2026","raw_input","FILE","C","raw2","TO_RESOLVE"),
      ManifestRecord("2","2026","historical_data","FILE","D","hist2","FROZEN_VALIDATED"),
    ]
    m=SharedManifest(records)
    g=GovernanceGate(m)
    assert g.gate("1","2026",("raw_input","historical_data"))[0]=="PASS"
    assert g.gate("2","2026",("raw_input","historical_data"))[0]=="REVIEW"

    # DB is diagnostic only.
    assert latest_db_diagnostic_contract("1","2026",True)["authority"]=="FROZEN_VALIDATED_FILES"
    assert latest_db_diagnostic_contract("1","2025",False)["status"]=="NOT_APPLICABLE"

    # Engine handoff respects block.
    b=ValidatedInputBundle("1","2026","HOLD",findings=[])
    assert engine_handoff(b,"DQP")["status"]=="BLOCKED"

if __name__=="__main__":
    run()
    print("core architecture tests: PASS")
