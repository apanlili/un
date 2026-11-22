"""dqp_precheck: universal checks and routing before the Data Quality Profile matching."""
from .checks import run, Result, PARAMS, ESCWA, clean_kpi_id
from .routing import route, RoutingResult, merge_alfonso, counterfactual_queue, infer_bound_reference_evidence
from .uce import build_uce_evidence, read_uce_tables
from .adapters import read_simulator_excel, read_historical_excel
__version__ = "0.2"
