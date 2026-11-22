
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from ispar_architecture import *
from ispar_architecture.factory import GovernedInputFactory

ROOT=Path(__file__).resolve().parents[1]

def run():
    factory=GovernedInputFactory.from_files(
        ROOT/"config/current23_manifest.csv",
        ROOT/"config/compiled_rules.csv",
        ROOT/"config/executable_rule_projection.csv",
    )
    f=Finding("HISTORICAL_FILE_LAYOUT","REVIEW","1052","2025","historical_data",message="ISO row 2")
    b=factory.prepare("1052","2025",precheck_findings=[f])
    assert b.gate_status=="PASS_APPROVED_RULE"
    assert "DQP-WJP-2025-HIST-LAYOUT" in b.provenance["executable_rules_applied"]

    f2=Finding("SCALE_FACTOR_BETWEEN_FILES","REVIEW","1024","2025","historical_data","1332","x100")
    b2=factory.prepare("1024","2025",precheck_findings=[f2])
    assert b2.gate_status=="PASS_APPROVED_RULE"

    f3=Finding("CONFLICTING_HISTORICAL_SERIES","HOLD","7","2026","historical_data","1905","two 2024 series")
    b3=factory.prepare("7","2026",precheck_findings=[f3])
    assert b3.gate_status=="HOLD"
    assert "compiled_governance_rules" in b3.provenance

if __name__=="__main__":
    run()
    print("rule-consumption tests: PASS")


def test_idi_ant_and_raw_missing_tokens():
    from ispar_architecture.core import Finding
    from ispar_architecture.rule_gate import ExecutableRuleSet
    rules=ExecutableRuleSet.from_csv(ROOT/'config'/'executable_rule_projection.csv')
    f=Finding('VALUE_NOT_NUMERIC','REVIEW','5','2024','raw_input',key='n.a.',message='raw n.a.')
    a,_=rules.apply(f,{'token':'n.a.'})
    assert a.status=='PASS_APPROVED_RULE'
    f=Finding('COUNTRY_CODE_NOT_RECOGNISED','REVIEW','5','2024','historical_data',key='ANT',message='ANT historical')
    a,_=rules.apply(f,{})
    assert a.status=='PASS_APPROVED_RULE'
