# Batch 3 — Common governed-input contract

## One architecture, three consumers
The shared governance layer resolves authoritative inputs and decisions once.
DQP, UCE and Generator consume the governed result through their I/O boundary.

No engine should independently:
- search Drive for the newest-looking file;
- choose an authoritative vintage by filename;
- implement Batch-3 cleaning rules locally;
- infer KeyID identity from labels;
- silently overwrite raw source values.

## DQP / Alfonso
Replace or bypass the current production input-selection block.
Consume:
- validated simulator/raw dataframe;
- validated historical dataframe;
- KPI universe / metadata;
- provenance;
- gate status.

If gate = REVIEW or HOLD, do not generate the affected DQP profile.
For the latest vintage, the same DQP runner may additionally execute against ISPAR DB,
but the DB output is diagnostic only.

## UCE
UCE remains the independent calculation/validation engine.
Where a DQP/shared-governance vintage is relevant, resolve inputs/rules through the same
manifest and decision export rather than maintaining a competing file-selection rule.
UCE regression evidence remains separate from DQP data-quality classification.

## Generator
Generator remains the workbook/specification authoring tool.
It consumes the same governed identities/rules at the boundary.
Generated workbooks are derivatives: regenerate them after authoritative upstream changes;
do not manually patch derived output as a substitute for source correction.

## Gate vocabulary
PASS
PASS_APPROVED_RULE
REVIEW
HOLD
NOT_APPLICABLE

REVIEW/HOLD block only the affected index/vintage/profile, not unrelated products.
