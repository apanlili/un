
"""
DQP Batch 3 — Alfonso input-boundary adapter
============================================

Purpose
-------
Keep the Batch-3 cleaning/governance gate OUTSIDE Alfonso's DQP calculation logic.

Production authority:
    frozen validated files selected by the shared manifest.

Optional comparison:
    latest data read from ISPAR DB, for the latest/current vintage only.

The DB comparison NEVER replaces the frozen vintage input. It is diagnostic evidence:
the same existing DQP runner is executed twice and the outputs are compared.

Expected integration point
--------------------------
Alfonso's existing DQP code should expose (or wrap) one callable:

    run_dqp(simulator_data, historical_kpi_data_long, **kwargs) -> dict[str, pd.DataFrame]

The function can contain his existing matching/classification/profile logic unchanged.

This adapter supplies simulator_data and historical_kpi_data_long.
"""

from dataclasses import dataclass
from typing import Callable, Dict, Optional, Any
import pandas as pd


@dataclass(frozen=True)
class DQPInputBundle:
    index_id: str
    edition: str
    source_mode: str                 # "FROZEN_VALIDATED" or "ISPAR_DB_LATEST"
    simulator_data: pd.DataFrame
    historical_data: pd.DataFrame
    provenance: Dict[str, Any]


def load_frozen_validated_inputs(
    *,
    index_id: str,
    edition: str,
    manifest,
    frozen_loader: Callable[[Any, Any], tuple[pd.DataFrame, pd.DataFrame]],
) -> DQPInputBundle:
    """
    Resolve the authoritative DQP vintage through the shared manifest.

    Required manifest roles:
      - raw_input
      - historical_data

    frozen_loader is a small local wrapper around Alfonso's EXISTING Excel readers.
    It receives the two manifest FileRecord objects and returns:
        (simulator_data, historical_kpi_data_long)

    The manifest-selected files remain the authority for the vintage.
    """
    resolved = manifest.resolve(
        str(index_id), str(edition), ["raw_input", "historical_data"]
    )
    raw_rec = resolved["raw_input"]
    hist_rec = resolved["historical_data"]

    simulator_data, historical_data = frozen_loader(raw_rec, hist_rec)

    return DQPInputBundle(
        index_id=str(index_id),
        edition=str(edition),
        source_mode="FROZEN_VALIDATED",
        simulator_data=simulator_data,
        historical_data=historical_data,
        provenance={
            "raw_file_id": raw_rec.file_id,
            "raw_title": raw_rec.title,
            "historical_file_id": hist_rec.file_id,
            "historical_title": hist_rec.title,
            "authority": "DQP_VINTAGE_SOURCE_OF_TRUTH",
        },
    )


def load_latest_ispar_db_inputs(
    *,
    index_id: str,
    edition: str,
    kpi_list: list,
    connection_string: str,
    get_latest_sim_data: Callable,
    get_latest_hist_data: Callable,
    db_comparison_allowed: bool,
) -> Optional[DQPInputBundle]:
    """
    Load the latest ISPAR DB data for a DIAGNOSTIC comparison only.

    The technical team stores only the latest/current vintage in ISPAR DB.
    Therefore callers MUST set db_comparison_allowed=False for older vintages.

    Returns None when DB comparison is not applicable.
    """
    if not db_comparison_allowed:
        return None

    simulator_data = get_latest_sim_data(connection_string, kpi_list)
    historical_data = get_latest_hist_data(connection_string, kpi_list)

    return DQPInputBundle(
        index_id=str(index_id),
        edition=str(edition),
        source_mode="ISPAR_DB_LATEST",
        simulator_data=simulator_data,
        historical_data=historical_data,
        provenance={
            "database": "ISPAR",
            "query_contract": "LATEST_BY_ISO_KPI",
            "authority": "DIAGNOSTIC_ONLY_NOT_VINTAGE_AUTHORITY",
        },
    )


def _normalize_comparison_table(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    out = df.copy()
    missing = [c for c in keys if c not in out.columns]
    if missing:
        raise KeyError(f"comparison keys absent from DQP output: {missing}")
    return out.sort_values(keys).reset_index(drop=True)


def compare_dqp_outputs(
    authoritative_outputs: Dict[str, pd.DataFrame],
    db_outputs: Dict[str, pd.DataFrame],
    *,
    comparison_keys: Optional[Dict[str, list[str]]] = None,
) -> Dict[str, pd.DataFrame]:
    """
    Compare same-pipeline results from:
      A = authoritative frozen validated vintage files
      B = latest ISPAR DB

    The comparison is evidence only. It does NOT change the authoritative output.

    comparison_keys can specify keys by output table, e.g.
      {
        "metadata": ["ISO", "KPI ID"],
        "summary_kpi": ["KPI ID"],
        "country_coverage": ["ISO"],
      }

    If keys are not supplied for a table, a compact table-level comparison is made.
    """
    comparison_keys = comparison_keys or {}
    result = {}

    all_names = sorted(set(authoritative_outputs) | set(db_outputs))
    for name in all_names:
        a = authoritative_outputs.get(name)
        b = db_outputs.get(name)

        if a is None or b is None:
            result[name] = pd.DataFrame([{
                "table": name,
                "status": "MISSING_ONE_SIDE",
                "authoritative_present": a is not None,
                "db_present": b is not None,
            }])
            continue

        keys = comparison_keys.get(name)
        if not keys:
            result[name] = pd.DataFrame([{
                "table": name,
                "status": "TABLE_SHAPE_COMPARISON",
                "authoritative_rows": len(a),
                "db_rows": len(b),
                "authoritative_columns": len(a.columns),
                "db_columns": len(b.columns),
                "same_column_set": set(a.columns) == set(b.columns),
            }])
            continue

        aa = _normalize_comparison_table(a, keys)
        bb = _normalize_comparison_table(b, keys)

        merged = aa.merge(
            bb,
            on=keys,
            how="outer",
            suffixes=("_frozen", "_db"),
            indicator=True,
        )
        merged.insert(0, "comparison_table", name)
        result[name] = merged

    return result


def run_authoritative_and_db_comparison(
    *,
    authoritative_bundle: DQPInputBundle,
    db_bundle: Optional[DQPInputBundle],
    run_dqp: Callable[..., Dict[str, pd.DataFrame]],
    run_kwargs: Optional[dict] = None,
    comparison_keys: Optional[Dict[str, list[str]]] = None,
):
    """
    Execute Alfonso's SAME existing DQP pipeline on both sources.

    Returns
    -------
    dict with:
      authoritative_outputs  -- RELEASE/DQP authority
      db_outputs             -- diagnostic only (None for old vintages)
      comparison             -- side-by-side evidence
      provenance
    """
    run_kwargs = run_kwargs or {}

    authoritative_outputs = run_dqp(
        authoritative_bundle.simulator_data,
        authoritative_bundle.historical_data,
        **run_kwargs,
    )

    if db_bundle is None:
        return {
            "authoritative_outputs": authoritative_outputs,
            "db_outputs": None,
            "comparison": {},
            "provenance": {
                "authoritative": authoritative_bundle.provenance,
                "db": "NOT_APPLICABLE_FOR_THIS_VINTAGE",
            },
        }

    db_outputs = run_dqp(
        db_bundle.simulator_data,
        db_bundle.historical_data,
        **run_kwargs,
    )

    comparison = compare_dqp_outputs(
        authoritative_outputs,
        db_outputs,
        comparison_keys=comparison_keys,
    )

    return {
        "authoritative_outputs": authoritative_outputs,
        "db_outputs": db_outputs,
        "comparison": comparison,
        "provenance": {
            "authoritative": authoritative_bundle.provenance,
            "db": db_bundle.provenance,
        },
    }


# ---------------------------------------------------------------------------
# Minimal integration pattern for Alfonso
# ---------------------------------------------------------------------------

ALFONSO_INTEGRATION_EXAMPLE = r"""
# OLD production selection block (bypass for governed production):
# data_files_dict = {...}
# raw_path = ...
# historical_path = ...
# if read_from_db:
#     simulator_data = get_latest_sim_data(...)
#     historical_data = get_latest_hist_data(...)

# NEW:
authoritative = load_frozen_validated_inputs(
    index_id=index_id,
    edition=edition,
    manifest=manifest,
    frozen_loader=load_manifest_selected_excel_files,  # wrapper around existing readers
)

latest_db = load_latest_ispar_db_inputs(
    index_id=index_id,
    edition=edition,
    kpi_list=kpi_list,
    connection_string=connection_string,
    get_latest_sim_data=get_latest_sim_data,
    get_latest_hist_data=get_latest_hist_data,
    db_comparison_allowed=is_latest_vintage,  # False for previous vintages
)

result = run_authoritative_and_db_comparison(
    authoritative_bundle=authoritative,
    db_bundle=latest_db,
    run_dqp=run_existing_dqp_pipeline,         # Alfonso's existing logic
    comparison_keys={
        "metadata": ["ISO", "KPI ID"],
        "summary_kpi": ["KPI ID"],
        "country_coverage": ["ISO"],
    },
)

# RELEASE authority:
authoritative_outputs = result["authoritative_outputs"]

# DIAGNOSTIC evidence only:
db_comparison = result["comparison"]
"""
