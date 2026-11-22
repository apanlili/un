
from __future__ import annotations
from dataclasses import replace
import csv, json
from .core import parse_numeric_token, resolve_historical_code

class ExecutableRuleSet:
    def __init__(self, rows):
        self.rows=list(rows)

    @classmethod
    def from_csv(cls,path):
        with open(path,newline="",encoding="utf-8-sig") as f:
            return cls(list(csv.DictReader(f)))

    @staticmethod
    def _scope_match(rule,finding):
        return (
            (not rule.get("index_id") or rule["index_id"]==str(finding.index_id)) and
            (not rule.get("edition") or rule["edition"]==str(finding.edition)) and
            (not rule.get("role") or rule["role"]==str(finding.role)) and
            (not rule.get("key") or rule["key"]==str(finding.key))
        )

    def matching(self,finding):
        return [r for r in self.rows
                if r.get("status","").upper() in {"APPROVED","DECIDED","VERIFIED","APPLIED"}
                and r.get("trigger_code","")==finding.code
                and self._scope_match(r,finding)]

    def apply(self,finding,context=None):
        context=context or {}
        current=finding
        applied=[]
        for r in self.matching(finding):
            action=r["action"]
            params=json.loads(r.get("parameter_json") or "{}")
            applied.append(r["rule_id"])

            if action in {"NORMALIZE_LAYOUT_AND_PASS","APPLY_COMPARISON_TRANSFORM_AND_PASS"}:
                current=replace(current,status="PASS_APPROVED_RULE",
                                message=(current.message+" | approved rule applied").strip(" |"),
                                rule_id=r["rule_id"])

            elif action=="MISSING_TOKEN_IS_MISSING":
                token=str(context.get("token","")).strip()
                if token in set(params.get("tokens",[])):
                    current=replace(current,status="PASS_APPROVED_RULE",
                                    message="approved missing token; raw preserved",
                                    rule_id=r["rule_id"])

            elif action=="PARSE_NUMERIC_SHORTHAND":
                parsed,status=parse_numeric_token(context.get("token"))
                if status=="numeric_shorthand":
                    current=replace(current,status="PASS_APPROVED_RULE",
                                    message=f"numeric shorthand parsed for comparison as {parsed}; raw preserved",
                                    rule_id=r["rule_id"])

            elif action=="RESOLVE_CODE_HISTORY":
                rr=resolve_historical_code(
                    context.get("code"),context.get("year"),
                    context.get("code_history_rows") or []
                )
                if rr.get("status")=="HISTORICAL_CODE_VALID":
                    current=replace(current,status="PASS_APPROVED_RULE",
                                    message="historical geographic code valid in period; no silent successor mapping",
                                    rule_id=r["rule_id"])

            elif action=="HISTORICAL_SPLIT_PREDECESSOR_IS_VALID":
                current=replace(current,status="PASS_APPROVED_RULE",
                                message="approved historical predecessor code; preserved as historical evidence with no successor collapse",
                                rule_id=r["rule_id"])

            elif action in {"PROHIBIT_LABEL_BASED_REMAP","AUDIT_ONLY_NO_REMAP"}:
                current=replace(current,
                                message=(current.message+f" | protective rule {r['rule_id']} active").strip(" |"),
                                rule_id=r["rule_id"])
        return current,applied
