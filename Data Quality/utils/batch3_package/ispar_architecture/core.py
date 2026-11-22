
from __future__ import annotations
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable, Callable, Any, Optional
import csv, hashlib, json, math, re

BLOCKING = {"REVIEW", "HOLD"}
RUNNABLE = {"PASS", "PASS_APPROVED_RULE", "NOT_APPLICABLE"}
ACTIVE_DECISIONS = {"RESOLVED", "APPROVED", "DECIDED", "VERIFIED", "APPLIED"}

@dataclass(frozen=True)
class ManifestRecord:
    index_id: str
    edition: str
    role: str
    source_type: str            # FILE | DB | PACKAGE
    source_id: str              # Drive file ID, DB contract id, or package Drive ID
    title: str
    authority_status: str       # FROZEN_VALIDATED | CLEAN | DIAGNOSTIC_ONLY | TO_RESOLVE | HOLD
    local_path: str = ""
    package_member: str = ""
    source_as_of: str = ""
    provenance: str = ""
    notes: str = ""

@dataclass(frozen=True)
class RuleRecord:
    rule_id: str
    status: str
    scope: str
    index_id: str = ""
    edition: str = ""
    role: str = ""
    key: str = ""
    rule_type: str = ""
    parameter: str = ""
    source_register: str = ""
    evidence: str = ""
    decision_date: str = ""
    notes: str = ""

@dataclass
class Finding:
    code: str
    status: str                 # PASS | PASS_APPROVED_RULE | REVIEW | HOLD | NOT_APPLICABLE
    index_id: str
    edition: str
    role: str = ""
    key: str = ""
    message: str = ""
    rule_id: str = ""
    owner: str = ""
    country: str = ""          # ISO code when the finding concerns one country only (v1.3)

@dataclass
class ValidatedInputBundle:
    index_id: str
    edition: str
    gate_status: str
    simulator_data: Any = None
    historical_data: Any = None
    metadata: Any = None
    kpi_list: Any = None
    findings: list | None = None
    provenance: dict | None = None
    comparison_factors: dict | None = None
    blocked_countries: dict | None = None    # {ISO: [reasons]}: no profile for these countries (v1.3)   # {KPI: approved factor}, applied to the historical value in the comparison only

class SharedManifest:
    def __init__(self, records: Iterable[ManifestRecord]):
        self.records = list(records)
        self.validate()

    @classmethod
    def from_csv(cls, path):
        with open(path, newline="", encoding="utf-8-sig") as f:
            return cls(ManifestRecord(**{k:(v or "") for k,v in row.items()})
                       for row in csv.DictReader(f))

    def validate(self):
        # One authoritative FILE/PACKAGE source per index × edition × role.
        groups = {}
        for r in self.records:
            if not (r.index_id and r.edition and r.role and r.source_type):
                raise ValueError(f"incomplete manifest record: {r}")
            if r.authority_status in {"FROZEN_VALIDATED","CLEAN","CHECKED_WITH_OPEN_QUESTIONS"}:
                groups.setdefault((r.index_id,r.edition,r.role), []).append(r)
        dup = {k:v for k,v in groups.items() if len(v) > 1}
        if dup:
            raise ValueError(f"multiple authoritative records: {list(dup)[:5]}")

    def rows(self, index_id, edition, role=None):
        rows=[r for r in self.records
              if r.index_id==str(index_id) and r.edition==str(edition)]
        if role is not None:
            rows=[r for r in rows if r.role==role]
        return rows

    def authoritative(self, index_id, edition, role):
        rows=[r for r in self.rows(index_id,edition,role)
              if r.authority_status in {"FROZEN_VALIDATED","CLEAN","CHECKED_WITH_OPEN_QUESTIONS"}]
        if len(rows)!=1:
            raise KeyError(f"expected exactly one authoritative {role} for "
                           f"{index_id}/{edition}; found {len(rows)}")
        return rows[0]

    def diagnostic_db(self, index_id, edition, role):
        rows=[r for r in self.rows(index_id,edition,role)
              if r.source_type=="DB" and r.authority_status=="DIAGNOSTIC_ONLY"]
        if len(rows)>1:
            raise ValueError(f"multiple diagnostic DB records for {index_id}/{edition}/{role}")
        return rows[0] if rows else None

class RuleRegistry:
    def __init__(self, rules: Iterable[RuleRecord]):
        self.rules=list(rules)

    @classmethod
    def from_csv(cls,path):
        with open(path,newline="",encoding="utf-8-sig") as f:
            return cls(RuleRecord(**{k:(v or "") for k,v in row.items()})
                       for row in csv.DictReader(f))

    def applicable(self,index_id,edition,role="",key=""):
        out=[]
        for r in self.rules:
            if r.status.upper() not in ACTIVE_DECISIONS:
                continue
            if r.index_id and r.index_id != str(index_id): continue
            if r.edition and r.edition != str(edition): continue
            if r.role and role and r.role != role: continue
            if r.key and key and r.key != str(key): continue
            out.append(r)
        return out

class PropagationGraph:
    def __init__(self,edges):
        self.edges=list(edges)

    @classmethod
    def from_csv(cls,path):
        with open(path,newline="",encoding="utf-8-sig") as f:
            return cls(list(csv.DictReader(f)))

    def impact(self, changed_role):
        frontier=[changed_role]; seen={changed_role}; out=[]
        while frontier:
            u=frontier.pop(0)
            for e in self.edges:
                if e["upstream_role"] != u:
                    continue
                out.append(e)
                v=e["downstream_role"]
                if v not in seen:
                    seen.add(v); frontier.append(v)
        return out

def combine_status(findings):
    statuses={f.status for f in findings}
    if "HOLD" in statuses: return "HOLD"
    if "REVIEW" in statuses: return "REVIEW"
    if any(s=="PASS_APPROVED_RULE" for s in statuses): return "PASS_APPROVED_RULE"
    if statuses and statuses <= {"PASS","NOT_APPLICABLE"}: return "PASS"
    return "PASS" if not statuses else "REVIEW"

def sha256_file(path, chunk=1024*1024):
    p=Path(path)
    h=hashlib.sha256()
    with p.open("rb") as f:
        while True:
            b=f.read(chunk)
            if not b: break
            h.update(b)
    return h.hexdigest()

def provenance_for_record(r: ManifestRecord):
    out={
        "role":r.role, "source_type":r.source_type, "source_id":r.source_id,
        "title":r.title, "authority_status":r.authority_status,
        "source_as_of":r.source_as_of, "package_member":r.package_member,
        "notes":r.notes
    }
    if r.local_path and Path(r.local_path).exists():
        out["local_path"]=r.local_path
        out["sha256"]=sha256_file(r.local_path)
    return out

class GovernanceGate:
    def __init__(self, manifest: SharedManifest, rules: RuleRegistry|None=None):
        self.manifest=manifest
        self.rules=rules

    def authority_findings(self,index_id,edition,required_roles):
        out=[]
        for role in required_roles:
            rows=self.manifest.rows(index_id,edition,role)
            authoritative=[r for r in rows if r.authority_status in {"FROZEN_VALIDATED","CLEAN","CHECKED_WITH_OPEN_QUESTIONS"}]
            hold=[r for r in rows if r.authority_status=="HOLD"]
            unresolved=[r for r in rows if r.authority_status=="TO_RESOLVE"]
            if len(authoritative)==1:
                out.append(Finding("AUTHORITATIVE_INPUT_PRESENT","PASS",
                                   str(index_id),str(edition),role,
                                   message=authoritative[0].title))
                if authoritative[0].authority_status=="CHECKED_WITH_OPEN_QUESTIONS":
                    # v1.5: a checked file with open questions is authoritative. The index-edition runs;
                    # the open questions are reported with the run (decision of 16 Nov 2026).
                    out.append(Finding("INPUT_WITH_OPEN_QUESTIONS","PASS",
                                       str(index_id),str(edition),role,
                                       message=open_questions_of(authoritative[0])))
            elif hold:
                out.append(Finding("INPUT_AUTHORITY_HOLD","HOLD",
                                   str(index_id),str(edition),role,
                                   message=" | ".join(r.title for r in hold)))
            elif unresolved or not rows:
                out.append(Finding("INPUT_AUTHORITY_UNRESOLVED","REVIEW",
                                   str(index_id),str(edition),role,
                                   message="authoritative input not yet resolved"))
            else:
                out.append(Finding("INPUT_AUTHORITY_INVALID","HOLD",
                                   str(index_id),str(edition),role,
                                   message=f"{len(authoritative)} authoritative records"))
        return out

    def gate(self,index_id,edition,required_roles,additional_findings=None):
        findings=self.authority_findings(index_id,edition,required_roles)
        if additional_findings:
            findings.extend(additional_findings)
        return combine_status(findings), findings

    @staticmethod
    def assert_runnable(status):
        if status in {"REVIEW","HOLD"}:
            raise RuntimeError(f"governance gate closed: {status}")

# -------- Generic normalization utilities --------

MISSING_TOKENS={"","..","-","–","—","n.a.","na","n/a","null","none"}
_SUFFIX={"K":1_000.0,"M":1_000_000.0,"B":1_000_000_000.0}

def parse_numeric_token(value):
    if value is None:
        return math.nan,"missing"
    if isinstance(value,(int,float)) and not isinstance(value,bool):
        try:
            if math.isnan(value): return math.nan,"missing"
        except TypeError:
            pass
        return float(value),"numeric"
    s=str(value).strip()
    if s.lower() in MISSING_TOKENS or s in MISSING_TOKENS:
        return math.nan,"missing"
    s2=s.replace(",","")
    m=re.fullmatch(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+))\s*([KkMmBb])",s2)
    if m:
        return float(m.group(1))*_SUFFIX[m.group(2).upper()],"numeric_shorthand"
    try:
        return float(s2),"numeric"
    except ValueError:
        return math.nan,"unparsed"

def resolve_historical_code(code, year, code_history_rows):
    code=str(code).strip().upper()
    try: year=int(year)
    except Exception:
        return {"status":"REVIEW","reason":"year_not_numeric"}
    rows=[r for r in code_history_rows
          if str(r.get("old_code","")).strip().upper()==code]
    if not rows:
        return {"status":"REVIEW","reason":"code_not_in_history"}
    valid=[r for r in rows
           if str(r.get("status","")).strip().lower()=="official"
           and r.get("last_year_valid") not in (None,"")
           and year <= int(float(r["last_year_valid"]))]
    if not valid:
        return {"status":"REVIEW","reason":"outside_historical_validity"}
    return {
        "status":"HISTORICAL_CODE_VALID",
        "historical_name":" / ".join(sorted({str(r.get("old_name","")).strip() for r in valid})),
        "last_year_valid":max(int(float(r["last_year_valid"])) for r in valid),
        "successors":sorted({str(r.get("current_code","")).strip() for r in valid}),
        "map_to_successor":False,
    }

# -------- Validated-input / engine boundary --------

def open_questions_of(record):
    """Text of the open questions of a manifest record: what follows 'Open:' in its notes."""
    notes=str(getattr(record,"notes","") or "")
    i=notes.rfind("Open:")
    return (notes[i+5:].strip() if i>=0 else "see the notes of the manifest row") or "see the notes of the manifest row"

def prepare_validated_bundle(
    *,
    index_id,
    edition,
    manifest: SharedManifest,
    required_roles=("raw_input","historical_data"),
    file_loader: Optional[Callable[[dict[str,ManifestRecord]], dict[str,Any]]]=None,
    additional_findings=None,
):
    gate=GovernanceGate(manifest)
    status, findings=gate.gate(index_id,edition,required_roles,additional_findings)
    if status in {"REVIEW","HOLD"}:
        return ValidatedInputBundle(
            str(index_id),str(edition),status,
            findings=findings,
            provenance={"inputs":[]}
        )

    records={role:manifest.authoritative(index_id,edition,role) for role in required_roles}
    loaded=file_loader(records) if file_loader else {}
    provenance={"inputs":[provenance_for_record(r) for r in records.values()],
                "open_questions":{role:open_questions_of(r) for role,r in records.items()
                                  if r.authority_status=="CHECKED_WITH_OPEN_QUESTIONS"}}
    return ValidatedInputBundle(
        str(index_id),str(edition),status,
        simulator_data=loaded.get("simulator_data"),
        historical_data=loaded.get("historical_data"),
        metadata=loaded.get("metadata"),
        kpi_list=loaded.get("kpi_list"),
        findings=findings,
        provenance=provenance
    )

def engine_handoff(bundle: ValidatedInputBundle, engine_name: str):
    """
    Common I/O boundary for DQP, UCE and Generator.
    Engines do not reimplement governance logic.
    """
    if bundle.gate_status in {"REVIEW","HOLD"}:
        return {
            "engine":engine_name,
            "status":"BLOCKED",
            "index_id":bundle.index_id,
            "edition":bundle.edition,
            "gate_status":bundle.gate_status,
            "findings":[asdict(f) for f in (bundle.findings or [])],
        }
    return {
        "engine":engine_name,
        "status":"READY",
        "index_id":bundle.index_id,
        "edition":bundle.edition,
        "gate_status":bundle.gate_status,
        "provenance":bundle.provenance,
    }

def latest_db_diagnostic_contract(index_id,edition,is_latest_vintage):
    if not is_latest_vintage:
        return {"status":"NOT_APPLICABLE","authority":"FROZEN_VALIDATED_FILES"}
    return {
        "status":"AVAILABLE_FOR_DIAGNOSTIC",
        "authority":"FROZEN_VALIDATED_FILES",
        "db_role":"DIAGNOSTIC_ONLY",
        "comparison":"same downstream DQP runner; DB result never overwrites authoritative result",
    }
