"""v1.1: the gate runs the pre-check on the data, applies approved rules and returns approved comparison factors."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import pandas as pd
from ispar_architecture.core import SharedManifest, ManifestRecord
from ispar_architecture.rule_gate import ExecutableRuleSet
from ispar_architecture.factory import GovernedInputFactory
from ispar_architecture.precheck_bridge import prepare_checked
from ispar_architecture.engine_adapters import prepare_dqp_engine_request

ISO = ['JOR', 'EGY', 'MAR', 'TUN', 'SAU', 'FRA', 'DEU', 'BRA']
SHARE = [0.11, 0.23, 0.35, 0.47, 0.52, 0.68, 0.74, 0.86]
LEVEL = [3.1, 4.2, 5.3, 6.4, 7.5, 8.6, 9.7, 1.8]


def data(extra_hist=None):
    sim = pd.DataFrame([{'ISO': c, 'Country': c, 'KPI': '101', 'KPI name': 'share', 'v': s * 100} for c, s in zip(ISO, SHARE)]
                       + [{'ISO': c, 'Country': c, 'KPI': '102', 'KPI name': 'level', 'v': x} for c, x in zip(ISO, LEVEL)])
    hist = pd.DataFrame([{'ISO': c, 'KPI': '101', 'KPI name': 'share', 'year': 2024, 'h': s} for c, s in zip(ISO, SHARE)]
                        + [{'ISO': c, 'KPI': '102', 'KPI name': 'level', 'year': 2024, 'h': x} for c, x in zip(ISO, LEVEL)]
                        + (extra_hist or []))
    return sim, hist


def factory(rules):
    m = SharedManifest([ManifestRecord('900', '2025', 'raw_input', 'FILE', 'A', 'raw', 'FROZEN_VALIDATED'),
                        ManifestRecord('900', '2025', 'historical_data', 'FILE', 'B', 'hist', 'FROZEN_VALIDATED')])
    return GovernedInputFactory(m, None, ExecutableRuleSet(rules))


RULE = {'rule_id': 'T-900-101', 'status': 'APPROVED', 'index_id': '900', 'edition': '2025', 'role': 'historical_data', 'key': '101',
        'trigger_code': 'SCALE_FACTOR_BETWEEN_FILES', 'action': 'APPLY_COMPARISON_TRANSFORM_AND_PASS',
        'parameter_json': '{"factor": 100, "preserve_raw": true}'}
TOKENS = {'rule_id': 'T-TOKENS', 'status': 'APPROVED', 'index_id': '', 'edition': '', 'role': 'historical_data', 'key': '',
          'trigger_code': 'VALUE_NOT_NUMERIC', 'action': 'MISSING_TOKEN_IS_MISSING', 'parameter_json': '{"tokens": [".."]}'}


def loader(sim, hist, notes=None):
    return lambda records: {'simulator_long': sim, 'historical_long': hist, 'reader_notes': notes or [],
                            'simulator_data': sim, 'historical_data': hist}


def run():
    sim, hist = data()
    # 1. v1.0 behaviour: no findings supplied, the gate checks the manifest only
    assert factory([]).prepare('900', '2025').gate_status == 'PASS'
    # 2. the same files through the pre-check: an unapproved factor blocks the product
    b, _ = prepare_checked(factory([]), '900', '2025', loader(sim, hist))
    assert b.gate_status == 'REVIEW' and prepare_dqp_engine_request(b)['status'] == 'BLOCKED'
    assert any(f.code == 'SCALE_FACTOR_CANDIDATE' and f.key == '101' for f in b.findings)
    assert b.comparison_factors is None
    # 3. approved rule confirmed by the data: runs, factor handed to the engine, source values untouched
    b, _ = prepare_checked(factory([RULE]), '900', '2025', loader(sim, hist))
    assert b.gate_status == 'PASS_APPROVED_RULE' and b.comparison_factors == {'101': 100.0}
    assert list(b.historical_data[b.historical_data.KPI == '101'].h) == SHARE
    assert 'T-900-101' in b.provenance['executable_rules_applied']
    # 4. approved rule that the data no longer confirm: not applied blindly
    sim2 = sim.copy(); sim2.loc[sim2.KPI == '101', 'v'] = SHARE
    b, _ = prepare_checked(factory([RULE]), '900', '2025', loader(sim2, hist))
    assert b.gate_status == 'REVIEW' and any(f.code == 'APPROVED_SCALE_RULE_NOT_CONFIRMED' for f in b.findings)
    # 5. tokens: an approved missing token passes, any other text is a review
    s3, h3 = data([{'ISO': 'JOR', 'KPI': '102', 'KPI name': 'level', 'year': 2023, 'h': '..'}])
    b, _ = prepare_checked(factory([RULE, TOKENS]), '900', '2025', loader(s3, h3))
    assert b.gate_status == 'PASS_APPROVED_RULE'
    s4, h4 = data([{'ISO': 'JOR', 'KPI': '102', 'KPI name': 'level', 'year': 2023, 'h': 'see note'}])
    b, _ = prepare_checked(factory([RULE, TOKENS]), '900', '2025', loader(s4, h4))
    assert b.gate_status == 'REVIEW'
    # 6. two rows for one KeyID and year in the historical file: hold
    b, _ = prepare_checked(factory([RULE]), '900', '2025',
                           loader(sim, hist, ['SCHEMA DEFECT: 1 KeyID-year pair(s) on more than one row']))
    assert b.gate_status == 'HOLD'
    # 7. a column with a country name and no code: that country is blocked, the index-edition runs (v1.3)
    s7, h7 = data([{'ISO': 'Kosovo', 'KPI': '102', 'KPI name': 'level', 'year': 2024, 'h': 2.2}])
    b, _ = prepare_checked(factory([RULE]), '900', '2025', loader(s7, h7))
    assert b.gate_status == 'PASS_APPROVED_RULE' and prepare_dqp_engine_request(b)['status'] == 'READY'
    assert list(b.blocked_countries) == ['XKX'] and b.comparison_factors == {'101': 100.0}


if __name__ == '__main__':
    run()
    print('pre-check bridge tests: PASS')
