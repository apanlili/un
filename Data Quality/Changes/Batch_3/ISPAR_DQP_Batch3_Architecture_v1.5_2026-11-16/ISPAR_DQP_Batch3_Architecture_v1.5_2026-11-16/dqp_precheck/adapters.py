"""Excel adapters for the simulator and historical files. Kept as the entry points used by routing; the reading
itself is done by readers.py, which handles both historical layouts (ISO codes in row 1 or row 2), extra identifier
columns, header spellings, KeyIDs with _female/_male (any case), and states every layout change it makes."""
from __future__ import annotations

import pandas as pd

from .checks import clean_kpi_id
from .readers import read_simulator, read_historical


def read_simulator_excel(path, sheet_name=0) -> pd.DataFrame:
    """raw_<INDEX>_<YEAR>.xlsx -> ISO, Country, KPI, KPI name, v."""
    d = read_simulator(path, sheet=sheet_name)
    d['KPI'] = d['KPI'].map(clean_kpi_id)
    d['v'] = pd.to_numeric(d['v'], errors='coerce')
    return d[['ISO', 'Country', 'KPI', 'KPI name', 'v']]


def read_historical_excel(path, sheet_name=0, notes=None) -> pd.DataFrame:
    """Historical wide file -> ISO, KPI, KPI name, year, h. Layout changes are appended to `notes` when given."""
    d = read_historical(path, sheet=sheet_name, notes=notes)
    d['KPI'] = d['KPI'].map(clean_kpi_id)
    d['year'] = pd.to_numeric(d['year'], errors='coerce')
    d['h'] = pd.to_numeric(d['h'], errors='coerce')
    return d[['ISO', 'KPI', 'KPI name', 'year', 'h']].dropna(subset=['year'])
