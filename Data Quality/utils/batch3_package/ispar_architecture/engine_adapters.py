
from .core import engine_handoff
def prepare_dqp_engine_request(bundle): return engine_handoff(bundle,"DQP")
def prepare_uce_engine_request(bundle): return engine_handoff(bundle,"UCE")
def prepare_generator_engine_request(bundle): return engine_handoff(bundle,"GENERATOR")
