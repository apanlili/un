# Batch 3 (v1.5) integration boundary for Alfonso
#
# REPLACE/BYPASS the production block that uses data_files_dict, direct production
# pd.read_excel selection, or independent Drive discovery.
# The existing DQP calculations start AFTER this boundary.

from pathlib import Path
import sys

ARCH_ROOT = Path(r"<PATH_TO_UNPACKED_ISPAR_DQP_Batch3_Architecture_v1.5_2026-11-16>")
sys.path.insert(0, str(ARCH_ROOT))

from ispar_architecture.factory import GovernedInputFactory
from ispar_architecture.precheck_bridge import prepare_checked
from ispar_architecture.engine_adapters import prepare_dqp_engine_request
from dqp_precheck.readers import read_simulator, read_historical

factory = GovernedInputFactory.from_files(
    ARCH_ROOT / "config" / "current23_manifest.csv",
    ARCH_ROOT / "config" / "compiled_rules.csv",
    ARCH_ROOT / "config" / "executable_rule_projection.csv",
)


def load_manifest_selected_inputs(records):
    """Read ONLY the two files named by the manifest. This function must not decide
    which file or vintage is authoritative.

    records["raw_input"].source_id and records["historical_data"].source_id are the
    Drive file IDs; resolve_record() is your function that returns the local path of
    a Drive file ID.
    """
    raw_path = resolve_record(records["raw_input"])
    hist_path = resolve_record(records["historical_data"])

    notes = []
    simulator_long = read_simulator(raw_path)                  # ISO, Country, KPI, KPI name, v
    historical_long = read_historical(hist_path, notes=notes)  # ISO, KPI, KPI name, year, h

    out = {
        # read by the pre-check (values as stored in the files)
        "simulator_long": simulator_long,
        "historical_long": historical_long,
        "reader_notes": notes,
        # handed to your DQP engine; use your own formatters here if you prefer,
        # as long as they read the same two files
        "simulator_data": simulator_long,
        "historical_data": historical_long,
        "metadata": None,
        "kpi_list": sorted(simulator_long["KPI"].astype(str).unique()),
    }
    # v1.5: when the manifest names a file with the role source_questions (WBL 2.0 2026), the comparison with the
    # historical file is made through it. The engine still receives the raw file above.
    if "source_questions" in records:
        out["comparison_long"] = read_simulator(resolve_record(records["source_questions"]))
    return out


bundle, precheck = prepare_checked(factory, index_id, edition, load_manifest_selected_inputs)
request = prepare_dqp_engine_request(bundle)

if request["status"] == "BLOCKED":
    # this index-edition does not run; continue with the next one
    blocked = [(f.status, f.code, f.key, f.message) for f in bundle.findings if f.status in ("REVIEW", "HOLD")]
    raise RuntimeError(f"DQP gate blocked {index_id}/{edition}: {bundle.gate_status}: {blocked[:5]}")

# Existing DQP engine begins here.
simulator_data = bundle.simulator_data
historical_kpi_data_long = bundle.historical_data
kpi_list = bundle.kpi_list

# Approved comparison factors: {KPI: factor}. Apply to the historical value in the
# comparison only; never overwrite the stored source value.
factors = bundle.comparison_factors or {}
# e.g. historical_kpi_data_long["h_compare"] = historical_kpi_data_long["h"] * historical_kpi_data_long["KPI"].map(factors).fillna(1.0)

# Countries with an open finding of their own: {ISO: [reasons]}. Write no profile for them;
# report them in the coverage table as BLOCKED_BY_GATE.
blocked_countries = bundle.blocked_countries or {}

# existing DQP calculations...
# dqp_outputs = run_existing_dqp_pipeline(...)

# Save with the outputs: bundle.provenance (input file IDs, rules applied, approved factors).
# v1.5: bundle.provenance also holds "open_questions" ({role: text}) for inputs checked with open questions,
# "kpis_missing_from_historical_file" (indicators with no historical series: reported, not blocking) and
# "comparison_through_source_questions". An index-edition with open questions runs.

# Latest/current vintage diagnostic comparison: ispar_architecture.dqp_dual_source_adapter with
# your get_latest_sim_data() / get_latest_hist_data() helpers. The manifest-selected result
# remains authoritative.


# Closed rules already consumed upstream: do not re-create them downstream.
# WPF 2026: Liechtenstein=LIE, Cyprus=CYP, Northern Cyprus=XNC.
# IDI 2024: n.a. is missing; ANT is historical Netherlands Antilles and is not collapsed to successor territories.
