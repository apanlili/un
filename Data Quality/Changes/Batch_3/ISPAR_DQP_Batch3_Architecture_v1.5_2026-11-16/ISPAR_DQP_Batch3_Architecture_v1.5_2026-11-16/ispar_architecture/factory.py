
from dataclasses import asdict
from .core import SharedManifest, RuleRegistry, prepare_validated_bundle
from .rule_gate import ExecutableRuleSet

class GovernedInputFactory:
    def __init__(self,manifest,compiled_rules=None,executable_rules=None):
        self.manifest=manifest
        self.compiled_rules=compiled_rules
        self.executable_rules=executable_rules

    @classmethod
    def from_files(cls,manifest_csv,compiled_rules_csv=None,executable_rules_csv=None):
        import os
        obj = cls(
            SharedManifest.from_csv(manifest_csv),
            RuleRegistry.from_csv(compiled_rules_csv) if compiled_rules_csv else None,
            ExecutableRuleSet.from_csv(executable_rules_csv) if executable_rules_csv else None,
        )
        obj.config_dir = os.path.dirname(os.path.abspath(str(manifest_csv)))   # v1.5: for config/approved_provisional_kpi_ids.csv
        return obj

    def prepare(self,index_id,edition,required_roles=("raw_input","historical_data"),
                precheck_findings=None,finding_contexts=None,file_loader=None):
        findings=list(precheck_findings or [])
        contexts=finding_contexts or {}
        applied=[]
        if self.executable_rules:
            ruled=[]
            for i,f in enumerate(findings):
                f2,ids=self.executable_rules.apply(f,contexts.get(i,{}))
                ruled.append(f2); applied.extend(ids)
            findings=ruled

        bundle=prepare_validated_bundle(
            index_id=index_id,edition=edition,manifest=self.manifest,
            required_roles=required_roles,file_loader=file_loader,
            additional_findings=findings
        )

        applicable=[]
        if self.compiled_rules:
            applicable=[asdict(r) for r in self.compiled_rules.applicable(index_id,edition)]

        bundle.provenance=bundle.provenance or {"inputs":[]}
        bundle.provenance["compiled_governance_rules"]=applicable
        bundle.provenance["executable_rules_applied"]=sorted(set(applied))
        bundle.provenance["architecture_contract"]="ISPAR_DQP_BATCH3_SHARED_GOVERNANCE_V1"
        return bundle
