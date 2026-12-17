"""
Batch 10 (DQP Batch 10, release 1.0 of 14 Dec 2026; Changes/Batch_10/DQP_Batch10_release1.0_2026-12-14/SPECIFICATION.md).

Used by 'Metadata Automation v1.10.ipynb' and metadata_v1.10.py. Kept apart from the Batch 1-9 utils so that v1.9 and
older are unchanged.

- Nothing about indices written in the code (section 2, NO-HARD-CODING-2026-12-14). Four data files next to the other
  configuration files (<data-root>/Reference Data/DQP Manifest):
    manifest_register.csv   each manifest, its Drive id, SHA-256 and status (in_force or superseded)
    page_scope.csv          the index editions of the Index Data Audit page
    decisions_register.csv  indicators not compared (kind not_compared) and identifier correspondences
                            (kind id_correspondence); replaces kpi_not_reconciled.csv
    settings.csv            WHOLE_PUBLICATION_SHARE, N1_INCLUDE_NOT_COMPARED
  Floors and caps come from the calculation metadata of the edition (section 6); the UCE bounds extract, its vintage
  table (utils/index_files.UCE_VINTAGES) and the reviewed A1 list (utils/bound_rules.REVIEWED_A1_KPIS) are not used.
- One manifest in force (section 3): read from Google Drive for Desktop by its Drive id (or from a file named with
  --manifest), never from current23_manifest.csv; refused when absent from the register, not in_force, or when its
  SHA-256 differs from the register's. Each input file is checked against the SHA-256 of the manifest before it is
  read; a difference stops the run with the file's name.
- Editions run (section 4): those of page_scope.csv with one raw and one historical row in the manifest. The other
  editions of the manifest are listed as "not on the page"; editions of the page without a raw or historical row as
  "not read".
- Rounded as published (section 5): for a KPI whose index values are whole numbers in at least WHOLE_PUBLICATION_SHARE
  of its cells, a pair that is not already identical becomes identical when the index value is a whole number equal
  to the source figure rounded to the nearest whole number.
- source_carried_since (section 7, N1 variant A): page category C rows of compared indicators; from
  latest_year_at_source back while the previous year has the same figure at 15 significant digits.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, fields, replace
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path

import numpy as np
import pandas as pd

from utils import batch3_functions as b3
from utils import batch5_functions as b5
from utils import batch6_functions as b6
from utils import batch8_functions as b8
from utils import batch9_functions as b9
from utils.batch8_functions import _kpi
from utils.bound_rules import _on_bound

from ispar_architecture.core import ManifestRecord, SharedManifest, RuleRegistry, sha256_file   # noqa: E402
from ispar_architecture.rule_gate import ExecutableRuleSet                                        # noqa: E402
from ispar_architecture.factory import GovernedInputFactory                                       # noqa: E402

RULE = 'DQP Batch 10 release 1.0 (2026-12-14)'

MANIFEST_REGISTER_CSV = 'manifest_register.csv'
PAGE_SCOPE_CSV = 'page_scope.csv'
DECISIONS_CSV = 'decisions_register.csv'
SETTINGS_CSV = 'settings.csv'
CONFIG_FILES = (MANIFEST_REGISTER_CSV, PAGE_SCOPE_CSV, DECISIONS_CSV, SETTINGS_CSV, b8.FACTORS_CSV)
IN_FORCE = 'in_force'

NOT_COMPARED_KIND = 'not_compared'
ID_CORRESPONDENCE_KIND = 'id_correspondence'
WHOLE_SHARE_SETTING = 'WHOLE_PUBLICATION_SHARE'
N1_SETTING = 'N1_INCLUDE_NOT_COMPARED'

# Manifest rows the code reads; the other uce_output rows (scores, ranks, ...) are not inputs of the DQP
ROLES_READ = ('raw_input', 'historical_data', 'source_questions', b5.METADATA_ROLE, b6.SOURCE_ROLE,
              'latest_db_comparison')
METADATA_SHEET = 'indicators'
TRANSFORM_COL = 'transform'
_NUMBER = r'([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)'
_CAP = re.compile(rf'^min\(x,{_NUMBER}\)$')
_FLOOR = re.compile(rf'^max\(x,{_NUMBER}\)$')

METADATA_COLS_B10 = ['source_carried_since']


class ManifestRefused(Exception):
    """The manifest asked for is not the manifest in force: the run does not start."""


class InputHashMismatch(Exception):
    """An input file differs from the SHA-256 the manifest gives for it: the run stops."""


# ---------------------------------------------------------------------------
# 1. Data files of section 2
# ---------------------------------------------------------------------------
def _read(config_dir, name) -> pd.DataFrame:
    p = Path(config_dir) / name
    if not p.is_file():
        raise FileNotFoundError(f'Batch 10 file not found: {p} (copy it from Changes/Batch_10/.../config)')
    return pd.read_csv(p, dtype=str, keep_default_na=False).apply(lambda s: s.str.strip())


def check_config(config_dir) -> None:
    missing = [f for f in CONFIG_FILES if not (Path(config_dir) / f).is_file()]
    if missing:
        raise FileNotFoundError(f'Batch 10 files not found in {config_dir}: {missing}')
    read_settings(config_dir)


def read_settings(config_dir) -> dict:
    """{WHOLE_PUBLICATION_SHARE: float, N1_INCLUDE_NOT_COMPARED: bool}; a setting missing or unreadable stops."""
    s = dict(zip(*_read(config_dir, SETTINGS_CSV)[['setting', 'value']].T.values))
    try:
        share = float(s[WHOLE_SHARE_SETTING])
        n1 = {'yes': True, 'no': False}[s[N1_SETTING].lower()]
    except (KeyError, ValueError) as exc:
        raise ValueError(f'{SETTINGS_CSV}: {WHOLE_SHARE_SETTING} must be a number and {N1_SETTING} yes or no '
                         f'({type(exc).__name__}: {exc})') from None
    if not 0 < share <= 1:
        raise ValueError(f'{SETTINGS_CSV}: {WHOLE_SHARE_SETTING} = {share} is not a share between 0 and 1')
    return {WHOLE_SHARE_SETTING: share, N1_SETTING: n1}


def read_page_scope(config_dir) -> list[tuple[str, str]]:
    ps = _read(config_dir, PAGE_SCOPE_CSV)
    out = []
    for i, e in zip(ps['index_id'], ps['edition']):
        if (i, e) not in out:
            out.append((i, e))
    return out


def read_decisions(config_dir) -> pd.DataFrame:
    d = _read(config_dir, DECISIONS_CSV)
    unknown = sorted(set(d['kind']) - {NOT_COMPARED_KIND, ID_CORRESPONDENCE_KIND})
    if unknown:
        raise ValueError(f'{DECISIONS_CSV}: kind {unknown} is not one the code can apply '
                         f'({NOT_COMPARED_KIND}, {ID_CORRESPONDENCE_KIND})')
    return d


def not_compared(config_dir, index_id, edition) -> tuple:
    d = read_decisions(config_dir)
    d = d[(d['index_id'] == str(index_id)) & (d['edition'] == str(edition)) & (d['kind'] == NOT_COMPARED_KIND)]
    return tuple(sorted({_kpi(k) for k in d['KPI_ID']}))


def id_correspondences(config_dir, index_id, edition) -> dict:
    """{id of the historical file: id of the raw file and metadata} of the edition (kind id_correspondence)."""
    d = read_decisions(config_dir)
    d = d[(d['index_id'] == str(index_id)) & (d['edition'] == str(edition)) & (d['kind'] == ID_CORRESPONDENCE_KIND)]
    return {_kpi(k): _kpi(v) for k, v in zip(d['KPI_ID'], d['value'])}


# ---------------------------------------------------------------------------
# 2. One manifest in force (section 3)
# ---------------------------------------------------------------------------
def read_register(config_dir) -> pd.DataFrame:
    r = _read(config_dir, MANIFEST_REGISTER_CSV)
    need = ['file_name', 'drive_id', 'sha256', 'status']
    missing = [c for c in need if c not in r.columns]
    if missing:
        raise ValueError(f'{MANIFEST_REGISTER_CSV}: columns missing {missing}')
    return r


def _in_force_text(reg: pd.DataFrame) -> str:
    f = reg[reg['status'] == IN_FORCE]
    return ', '.join(f"{r.file_name} (Drive {r.drive_id or 'no id'})" for r in f.itertuples()) or 'none'


@dataclass
class ManifestInForce:
    file_name: str
    drive_id: str
    sha256: str
    path: Path
    decision: str = ''


def manifest_in_force(config_dir, wanted=None, drive_root='G:/') -> ManifestInForce:
    """The manifest to run on. wanted: None (the one in_force row of the register), a file name or Drive id of the
    register, or the path of a file (found in the register by its name). Raises ManifestRefused."""
    reg = read_register(config_dir)
    path = None
    if wanted is None:
        rows = reg[reg['status'] == IN_FORCE]
        if len(rows) != 1:
            raise ManifestRefused(f'{len(rows)} manifests in_force in {MANIFEST_REGISTER_CSV} '
                                  f'({_in_force_text(reg)}): name the one to use with --manifest')
    else:
        w = str(wanted).strip()
        if Path(w).is_file():
            path = Path(w)
            rows = reg[reg['file_name'] == path.name]
        else:
            rows = reg[(reg['file_name'] == w) | (reg['drive_id'] == w)]
        if rows.empty:
            raise ManifestRefused(f"manifest '{Path(w).name}' is not in {MANIFEST_REGISTER_CSV}: refused. "
                                  f"Manifest in force: {_in_force_text(reg)}")
        if len(rows) > 1:
            raise ManifestRefused(f"manifest '{w}' is in {MANIFEST_REGISTER_CSV} {len(rows)} times: refused")
    row = rows.iloc[0]
    if row['status'] != IN_FORCE:
        raise ManifestRefused(f"manifest '{row['file_name']}' is {row['status'] or 'without status'} in "
                              f"{MANIFEST_REGISTER_CSV}: refused. Manifest in force: {_in_force_text(reg)}")
    if path is None:
        if not row['drive_id']:
            raise ManifestRefused(f"manifest '{row['file_name']}' has no Drive id in {MANIFEST_REGISTER_CSV}: "
                                  f"give its path with --manifest")
        w = b3.drivefs_locate([row['drive_id']], drive_root)[row['drive_id']]
        if w['path'] is None:
            raise ManifestRefused(f"manifest '{row['file_name']}' (Drive {row['drive_id']}) cannot be read on "
                                  f"{drive_root}: {w['reason']}. {b3.view_url(row['drive_id'])}")
        path = Path(w['path'])
        if path.name != row['file_name']:
            print(f"⚠️ Batch 10: Drive {row['drive_id']} is '{path.name}', the register says '{row['file_name']}'")
    sha = sha256_file(path)
    if not row['sha256']:
        raise ManifestRefused(f"manifest '{row['file_name']}' has no SHA-256 in {MANIFEST_REGISTER_CSV}: refused")
    if sha != row['sha256'].lower():
        raise ManifestRefused(f"manifest '{row['file_name']}' ({path}) has SHA-256 {sha}, the register gives "
                              f"{row['sha256']}: refused")
    return ManifestInForce(row['file_name'], row['drive_id'], sha, path, row.get('decision', ''))


def read_manifest(path) -> tuple[list[ManifestRecord], dict, list[ManifestRecord]]:
    """(records read by the code, {Drive id: SHA-256 of the manifest}, every FILE record). The manifest file is read
    as it is; the rows of role uce_output other than the provenance file are not inputs of the DQP."""
    text = Path(path).read_text(encoding='utf-8-sig')
    names = {f.name for f in fields(ManifestRecord)}
    every, keep, sha = [], [], {}
    for row in csv.DictReader(io.StringIO(text, newline='')):
        row = {k: (v or '').strip() for k, v in row.items() if k is not None}
        rec = ManifestRecord(**{k: v for k, v in row.items() if k in names})
        every.append(rec)
        if row.get('sha256') and rec.source_id:
            old = sha.setdefault(rec.source_id, row['sha256'].lower())
            if old != row['sha256'].lower():
                raise ManifestRefused(f"manifest: Drive id {rec.source_id} has two SHA-256 ({old}, {row['sha256']})")
        title = rec.title.lower()
        if rec.role in ROLES_READ or (rec.role == b8.PROVENANCE_ROLE and title.startswith('provenance_')
                                      and title.endswith('.xlsx')):
            keep.append(rec)
    return keep, sha, every


def get_factory(config_dir, mif: ManifestInForce) -> GovernedInputFactory:
    """b3.get_factory on the manifest in force (its rows read by the code) with the compiled and executable rules of
    config_dir; factory.config_dir is config_dir (approved provisional ids, factors, gate reference)."""
    config_dir = Path(config_dir)
    keep, sha, every = read_manifest(mif.path)
    factory = GovernedInputFactory(SharedManifest(keep), RuleRegistry.from_csv(config_dir / b3.COMPILED_RULES_CSV),
                                   ExecutableRuleSet.from_csv(config_dir / b3.EXECUTABLE_RULES_CSV))
    factory.config_dir = str(config_dir)
    factory.manifest_in_force = mif
    factory.manifest_sha = sha
    factory.manifest_every = every
    return factory


class DriveLocator(b8.DriveLocator):
    """b8.DriveLocator that checks each file against the SHA-256 of the manifest before it is read (section 3).
    A file without a SHA-256 in the manifest is read and listed (unverified)."""

    def __init__(self, factory, drive_root: str = 'G:/'):
        super().__init__(factory, drive_root)
        self.sha = getattr(factory, 'manifest_sha', {}) or {}
        self.checked: dict = {}           # source_id -> 'verified' | 'no SHA-256 in the manifest'
        self.mismatches: list[str] = []

    def path(self, record) -> Path:
        p = super().path(record)
        sid = record.source_id
        if sid not in self.checked:
            want = self.sha.get(sid)
            if not want:
                self.checked[sid] = 'no SHA-256 in the manifest'
                print(f"⚠️ Batch 10: '{record.title}' ({record.index_id}/{record.edition} {record.role}) has no "
                      f"SHA-256 in the manifest; read unverified")
            else:
                got = sha256_file(p)
                if got != want:
                    msg = (f"'{record.title}' ({record.index_id}/{record.edition} {record.role}, Drive {sid}): "
                           f"SHA-256 {got} differs from the manifest's {want}")
                    self.mismatches.append(msg)
                    raise InputHashMismatch(msg)
                self.checked[sid] = 'verified'
        return p

    def unverified(self, records) -> list[str]:
        return [r.title for r in records if self.checked.get(r.source_id) == 'no SHA-256 in the manifest']


# ---------------------------------------------------------------------------
# 3. Editions to run (section 4)
# ---------------------------------------------------------------------------
def _pairs_with_inputs(records) -> list[tuple[str, str]]:
    roles = {}
    for r in records:
        if r.role in ('raw_input', 'historical_data') and r.authority_status in b3.AUTHORITATIVE:
            roles.setdefault((r.index_id, r.edition), set()).add(r.role)
    return [k for k, v in roles.items() if v == {'raw_input', 'historical_data'}]


def page_editions(factory, config_dir) -> tuple[list[dict], list[tuple], list[tuple]]:
    """(editions to run, in the order of page_scope.csv; not read; not on the page). Names: index_<id>, or
    index_<id>_<edition> when the page has several editions of the index; vintage codes as in Batch 9."""
    page = read_page_scope(config_dir)
    have = _pairs_with_inputs(factory.manifest.records)
    codes = {(r['index_id'], r['edition']): r['vintage_code'] for r in b9.index_editions(factory)}
    run = [p for p in page if p in have]
    not_read = [p for p in page if p not in have]
    not_on_page = [p for p in have if p not in page]
    n = pd.Series([i for i, _ in run]).value_counts().to_dict() if run else {}
    rows = [{'index_id': i, 'edition': e, 'vintage_code': codes.get((i, e), f'{i}_{e}'),
             'index_name': f'index_{i}' if n[i] == 1 else f'index_{i}_{e}'} for i, e in run]
    return rows, not_read, not_on_page


def select(rows, wanted=None) -> list[dict]:
    if not wanted:
        return rows
    out, unknown = [], []
    for w in wanted:
        w = str(w).strip()
        hit = [r for r in rows if w in (r['index_name'], r['index_id'], r['vintage_code'],
                                         f"{r['index_id']}/{r['edition']}", f"index_{r['index_id']}")]
        if not hit:
            unknown.append(w)
        out += [r for r in hit if r not in out]
    if unknown:
        raise KeyError(f"not on the page (or not read): {unknown}. "
                       f"Page editions: {', '.join(r['vintage_code'] for r in rows)}")
    return out


# ---------------------------------------------------------------------------
# 4. Floors and caps of the calculation metadata (section 6)
# ---------------------------------------------------------------------------
BOUND_COLS = ['KPI ID', 'uce_floor', 'uce_cap', 'uce_semantics', 'uce_a1_eligible']   # names of Snippet 2 kept


def empty_bounds() -> pd.DataFrame:
    return pd.DataFrame(columns=BOUND_COLS)


def read_bounds(metadata_path) -> tuple[pd.DataFrame, list[str]]:
    """(one row per KPI with a floor or cap, flags). Sheet 'indicators', column 'transform': min(x,c) -> cap c,
    max(x,c) -> floor c; other transforms are not bounds. A transform with min( or max( in another form, or two
    different bounds for one KPI, is flagged and not used."""
    if metadata_path is None:
        return empty_bounds(), []
    ind = pd.read_excel(metadata_path, sheet_name=METADATA_SHEET, dtype=object)
    if TRANSFORM_COL not in ind.columns:
        return empty_bounds(), [f"no column '{TRANSFORM_COL}' in sheet '{METADATA_SHEET}': no bound read"]
    kcol = 'KPI_ID' if 'KPI_ID' in ind.columns else 'KPI ID'
    flags, rows = [], {}
    for k, t in zip(ind[kcol], ind[TRANSFORM_COL]):
        if b8._empty(t) or b8._empty(k):
            continue
        kpi = _kpi(k)
        # a transform is one step or several separated by ';' (FII 2025: max(x,a); min(x,b); log(x+c))
        for s in (re.sub(r'\s+', '', p) for p in str(t).split(';')):
            if not s:
                continue
            kind = 'cap' if (m := _CAP.match(s)) else 'floor' if (m := _FLOOR.match(s)) else None
            if kind is None:
                if 'min(' in s or 'max(' in s:
                    flags.append(f'KPI {kpi}: step {s!r} of transform {t!r} not read as a bound')
                continue
            r = rows.setdefault(kpi, {'KPI ID': kpi, 'uce_floor': np.nan, 'uce_cap': np.nan, 'uce_semantics': []})
            col = 'uce_cap' if kind == 'cap' else 'uce_floor'
            v = float(m.group(1))
            if not np.isnan(r[col]) and r[col] != v:
                flags.append(f'KPI {kpi}: two {kind}s ({r[col]}, {v}); not used')
                r['_bad'] = True
            r[col] = v
            r['uce_semantics'].append(s)
    out = [dict(r, uce_semantics='; '.join(dict.fromkeys(r['uce_semantics'])), uce_a1_eligible=1)
           for r in rows.values() if not r.get('_bad')]
    df = pd.DataFrame(out, columns=BOUND_COLS) if out else empty_bounds()
    return df, flags


def _beyond(df: pd.DataFrame, hist_col: str) -> tuple[pd.Series, pd.Series]:
    """(above the cap, below the floor): beyond the bound and not on it. A bound of the metadata is often a figure of
    the data written with fewer digits (FII 2025, KPI 1145: floor 3.021628172, Afghanistan 3.02162817171687 at the
    source); a figure on the bound (same tolerance as an index value on the bound) is not beyond it."""
    hist = pd.to_numeric(df[hist_col], errors='coerce').astype(float)
    cap = pd.to_numeric(df['uce_cap'], errors='coerce').astype(float)
    floor = pd.to_numeric(df['uce_floor'], errors='coerce').astype(float)
    above = (hist > cap).fillna(False) & ~_on_bound(hist, cap)
    below = (hist < floor).fillna(False) & ~_on_bound(hist, floor)
    return above, below


def beyond_bound(df: pd.DataFrame, hist_col: str = 'most_recent_data') -> pd.Series:
    """1 where the most recent source figure is beyond a bound of the metadata (information only)."""
    above, below = _beyond(df, hist_col)
    return (above | below).astype(int)


def a1_mask(df: pd.DataFrame, report_col: str = 'data_report', hist_col: str = 'most_recent_data') -> pd.Series:
    """A1 of Batch 8 on the bounds of the metadata: the index value is on the cap (floor) and the most recent source
    figure is beyond it (above the cap, below the floor), not on it."""
    eligible = pd.to_numeric(df['uce_a1_eligible'], errors='coerce').fillna(0).eq(1)
    cap = pd.to_numeric(df['uce_cap'], errors='coerce').astype(float)
    floor = pd.to_numeric(df['uce_floor'], errors='coerce').astype(float)
    above, below = _beyond(df, hist_col)
    return (eligible & ((_on_bound(df[report_col], cap) & above) | (_on_bound(df[report_col], floor) & below))).fillna(False)


# ---------------------------------------------------------------------------
# 5. Rounded as published (section 5)
# ---------------------------------------------------------------------------
def whole_kpis(simulator_data: pd.DataFrame, share: float) -> set:
    """KPIs whose index values (cells with a value) are whole numbers in at least `share` of the cells; a number is
    read on 8 decimal places, as in Batch 8."""
    v = pd.to_numeric(simulator_data['data_report'], errors='coerce').astype(float)
    ok = v.notna()
    whole = pd.Series(False, index=v.index)
    whole[ok] = [b8._num(x)[1] == 0 for x in v[ok]]
    s = whole[ok].groupby(simulator_data.loc[ok, 'KPI ID'].map(_kpi)).mean()
    return set(s.index[s >= share])


def _rounded_whole(h) -> Decimal:
    return b8._num(h)[0].quantize(Decimal(1), rounding=ROUND_HALF_EVEN)  # ties to even, as the expected tables (520.5 -> 520, 124.5 -> 124)


def apply_rounded_as_published(match_data: pd.DataFrame, kpis: set) -> pd.DataFrame:
    """Pairs of the KPIs published as whole numbers that are not identical become identical when the index value is
    whole and equals the source figure (after the factor) rounded to a whole number. Column rounded_as_published."""
    md = match_data
    md['rounded_as_published'] = False
    if not kpis or md.empty:
        return md
    v = pd.to_numeric(md['data_report'], errors='coerce').astype(float).to_numpy()
    h = pd.to_numeric(md['value_compared'], errors='coerce').astype(float).to_numpy()
    cand = (md['KPI ID'].map(_kpi).isin(kpis).to_numpy() & ~np.isnan(v) & ~np.isnan(h)
            & (md['pair_match'] != b8.IDENTICAL).to_numpy())
    hit = np.zeros(len(md), bool)
    for i in np.flatnonzero(cand):
        dv, nv, _ = b8._num(v[i])
        if nv == 0 and _rounded_whole(h[i]) == dv:
            hit[i] = True
    if hit.any():
        pm = md['pair_match'].to_numpy(dtype=object)
        pm[hit] = b8.IDENTICAL
        md['pair_match'] = pm
        md['rounded_as_published'] = hit
        md['identical'] = md['pair_match'].isin([b8.IDENTICAL, b8.TRUNCATED]).to_numpy()
        md['close'] = (md['pair_match'] == b8.CLOSE).to_numpy()
        md['exact_match'] = md['identical']
    return md


def get_match_data(simulator_data, historical_kpi_data_long, kpi_country_summary_df, comparison_factors=None,
                   whole_share: float = 1.0):
    """b8.get_match_data with the rule of section 5. Returns (match_data, KPIs published as whole numbers)."""
    md = b8.get_match_data(simulator_data, historical_kpi_data_long, kpi_country_summary_df,
                           comparison_factors=comparison_factors)
    kpis = whole_kpis(simulator_data, whole_share)
    md = apply_rounded_as_published(md, kpis)
    n = int(md['rounded_as_published'].sum())
    print(f"Batch 10 rounded as published: {len(kpis)} KPIs with whole index values in >= {whole_share:.0%} of "
          f"their cells; {n} (index value, year) pairs become identical")
    return md, kpis


# ---------------------------------------------------------------------------
# 6. source_carried_since (section 7)
# ---------------------------------------------------------------------------
def add_source_carried_since(metadata_automated: pd.DataFrame, historical_kpi_data_long: pd.DataFrame,
                             comparison_factors=None, include_not_compared: bool = False) -> pd.DataFrame:
    """After b9.add_series_columns: source_carried_since on page category C rows (of compared indicators only unless
    include_not_compared), from most_recent_year (latest_year_at_source) back while the previous year holds the same
    figure at 15 significant digits; a missing year stops; empty when it is the latest year itself."""
    m = metadata_automated.copy()
    series = b9._series(historical_kpi_data_long, comparison_factors)
    sel = m['page_category'].eq('C')
    if not include_not_compared:
        sel &= ~(m['kpi_not_reconciled'].eq(b9.YES) | m['kpi_no_series'].eq(b9.YES))
    latest = pd.to_numeric(m['most_recent_year'], errors='coerce').astype(float)
    out = np.full(len(m), np.nan)
    for r in np.flatnonzero(sel.to_numpy() & latest.notna().to_numpy()):
        s = series.get((_kpi(m['KPI ID'].iat[r]), str(m['ISO'].iat[r]).strip().upper()))
        if s is None:
            continue
        d = dict(zip(s[0].tolist(), s[1].tolist()))
        y = int(latest.iat[r])
        if y in d:
            c = b9.carried_since(d, y)
            out[r] = np.nan if c is None else c
    m['source_carried_since'] = out
    return m


def print_summary(metadata_automated: pd.DataFrame) -> None:
    m = metadata_automated
    c = m['page_category'].eq('C')
    print(f"Batch 10 ({RULE}): source_carried_since on {int(m['source_carried_since'].notna().sum())} of "
          f"{int(c.sum())} rows of page category C")


# ---------------------------------------------------------------------------
# 7. Gate: the gate of Batch 9; KPIs not compared from the decisions register; bounds of the metadata
# ---------------------------------------------------------------------------
@dataclass
class GateResult(b9.GateResult):
    id_map: dict | None = None
    bounds: pd.DataFrame | None = None
    bound_flags: tuple = ()
    unverified: tuple = ()

    @classmethod
    def extend(cls, gr, **more) -> 'GateResult':
        return cls(**{f.name: getattr(gr, f.name) for f in fields(b9.GateResult)}, **more)


def run_gate(factory, locator, ie: dict, min_share: float, allowed: dict) -> GateResult:
    """b9.run_gate; the KPIs not compared are those of the decisions register (kpi_not_reconciled.csv is not used);
    identifier correspondences; floors and caps of the calculation metadata."""
    gr = GateResult.extend(b9.run_gate(factory, locator, ie, min_share, allowed))
    if not gr.runnable:
        return gr
    config_dir = Path(factory.config_dir)
    gr.not_reconciled = not_compared(config_dir, ie['index_id'], ie['edition'])
    gr.id_map = id_correspondences(config_dir, ie['index_id'], ie['edition'])
    try:
        bounds, flags = read_bounds(gr.metadata_path)
    except Exception as exc:
        return replace(gr, status=b6.GATE_ERROR,
                       error=f"metadata file '{gr.metadata_path.name}' (bounds): {type(exc).__name__}: {exc}")
    gr.bounds, gr.bound_flags = bounds, tuple(flags)
    recs = [r for r in (getattr(gr, 'metadata_record', None), getattr(gr, 'source_record', None),
                        gr.provenance_record) if r is not None]
    gr.unverified = tuple(locator.unverified(recs + [r for r in factory.manifest.rows(ie['index_id'], ie['edition'])
                                                     if r.role in ('raw_input', 'historical_data')]))
    return gr


def apply_id_correspondence(historical: pd.DataFrame, id_map: dict) -> pd.DataFrame:
    """KPI ids of the historical file replaced by those of the raw file (decisions register, id_correspondence)."""
    if not id_map:
        return historical
    h = historical.copy()
    k = h['KPI ID'].map(_kpi)
    hit = k.isin(id_map.keys())
    if hit.any():
        h.loc[hit, 'KPI ID'] = k[hit].map(id_map)
        print(f"Batch 10: identifier correspondence {id_map}: {int(hit.sum())} rows of the historical file")
    return h


def print_gate(gr: GateResult) -> None:
    b9.print_gate(gr)
    if gr.runnable:
        b = gr.bounds if gr.bounds is not None else empty_bounds()
        print(f"   Batch 10: not compared (decisions register) {' '.join(gr.not_reconciled) or 'none'}; "
              f"bounds of the metadata: {int(b['uce_cap'].notna().sum())} caps, {int(b['uce_floor'].notna().sum())} "
              f"floors" + (f"; identifier correspondence {gr.id_map}" if gr.id_map else ''))
        for f in gr.bound_flags:
            print(f'   ⚠️ Batch 10 bounds: {f}')
        if gr.unverified:
            print(f"   ⚠️ Batch 10: read without a SHA-256 in the manifest: {', '.join(gr.unverified)}")


def scope_info(gate: GateResult, min_share: float, mif: ManifestInForce, settings: dict) -> list:
    b = gate.bounds if gate.bounds is not None else empty_bounds()
    return b9.scope_info(gate, min_share) + [
        ('Batch 10 rule', RULE),
        ('Manifest in force', f'{mif.file_name} (Drive {mif.drive_id or "none"}, SHA-256 {mif.sha256})'),
        ('KPIs not compared (decisions register)', ' '.join(gate.not_reconciled) or 'none'),
        ('Identifier correspondences', ', '.join(f'{k} -> {v}' for k, v in (gate.id_map or {}).items()) or 'none'),
        ('Floors and caps (calculation metadata, column transform)',
         '; '.join(f"{r['KPI ID']}: {r['uce_semantics']}" for _, r in b.iterrows()) or 'none'),
        ('Bounds flagged', '; '.join(gate.bound_flags) or 'none'),
        (WHOLE_SHARE_SETTING, str(settings[WHOLE_SHARE_SETTING])),
        (N1_SETTING, 'yes' if settings[N1_SETTING] else 'no'),
        ('Inputs without a SHA-256 in the manifest', ', '.join(gate.unverified) or 'none')]


# ---------------------------------------------------------------------------
# 8. Batch loop (metadata_v1.10.py)
# ---------------------------------------------------------------------------
def _fix_gate_summary(path, mif: ManifestInForce, not_read, not_on_page) -> None:
    """Gate summary written by b6: the manifest in force in place of current23_manifest.csv; the editions not read
    and not on the page."""
    from openpyxl import load_workbook
    wb = load_workbook(path)
    if 'Run Info' in wb.sheetnames:
        ws = wb['Run Info']
        for row in ws.iter_rows(min_row=2):
            if row[0].value == 'Manifest':
                row[1].value = f'{mif.file_name} (Drive {mif.drive_id or "none"}, SHA-256 {mif.sha256}; {mif.path})'
        ws.append(['Batch 10 rule', RULE])
        ws.append(['Not read (page editions without a raw or historical row)',
                   ' '.join(f'{i}/{e}' for i, e in not_read) or 'none'])
        ws.append(['Not on the page (manifest editions not in page_scope.csv)',
                   ' '.join(f'{i}/{e}' for i, e in not_on_page) or 'none'])
    wb.save(path)


def run_manifest_batch(run_index, args, script_file, version: str, stamp_inputs=None, stamp_options=None,
                       on_out_of_scope=None) -> int:
    import time
    import traceback
    from datetime import datetime
    from utils.run_stamp import file_input, make_run_manifest
    from utils.runner import base_options

    config_dir = args.data_root / b3.CONFIG_DIRNAME
    try:
        check_config(config_dir)
        settings = read_settings(config_dir)
        mif = manifest_in_force(config_dir, getattr(args, 'manifest', None), args.drive_root)
    except ManifestRefused as exc:
        print(f'REFUSED: {exc}')
        return 4
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(exc)
        return 2
    print(f"Manifest in force: {mif.file_name}  SHA-256 {mif.sha256}\n                   {mif.path}")
    try:
        factory = get_factory(config_dir, mif)
        b6.check_config(config_dir)
        min_share = b5.read_min_share(config_dir)
        allowed = b6.read_allowed(config_dir)
        locator = DriveLocator(factory, args.drive_root)
        page, not_read, not_on_page = page_editions(factory, config_dir)
        todo = select(page, args.index)
    except ManifestRefused as exc:
        print(f'REFUSED: {exc}')
        return 4
    except (FileNotFoundError, KeyError, ValueError) as exc:
        print(exc)
        return 2

    if args.list:
        b3.print_file_status(locator)
        return 0

    run_time = datetime.now().astimezone().replace(microsecond=0)
    args.run_time = run_time
    args.min_share = min_share
    args.settings = settings
    args.manifest_in_force = mif
    outputs = [] if args.gate_only else [k for k, on in (('metadata', args.write_metadata), ('ispar', args.write_ispar),
                                                         ('profile', args.write_profile)) if on]
    for k in set(outputs) | {'metadata'}:
        args.out_dirs[k].mkdir(parents=True, exist_ok=True)

    print(f"Register:          {config_dir / MANIFEST_REGISTER_CSV}")
    print(f"Scope rule:        {b5.RULE}, min_share {min_share}")
    print(f"Source fields:     {b6.RULE}")
    print(f"Batch 8:           {b8.RULE}; {b8.FACTORS_CSV} in {config_dir}")
    print(f"Batch 9:           {b9.RULE}")
    print(f"Batch 10:          {RULE}; {', '.join(CONFIG_FILES[:4])}; "
          f"{WHOLE_SHARE_SETTING} {settings[WHOLE_SHARE_SETTING]}, {N1_SETTING} "
          f"{'yes' if settings[N1_SETTING] else 'no'}")
    print(f"Files read from:   {locator.drive_root} (Google Drive for Desktop), by Drive file ID; each checked "
          f"against the SHA-256 of the manifest")
    print(f"Version:           {version}")
    print(f"Run time:          {run_time.isoformat(sep=' ', timespec='seconds')}")
    print(f"Outputs:           {', '.join(outputs) or 'gate summary only'}")
    for k in outputs:
        print(f"  {k:<9} -> {args.out_dirs[k]}")
    print(f"Index-editions:    {len(todo)} of the page ({PAGE_SCOPE_CSV})")
    print(f"Not read:          {' '.join(f'{i}/{e}' for i, e in not_read) or 'none'} "
          f"(on the page, no raw or historical row in the manifest)")
    print(f"Not on the page:   {' '.join(f'{i}/{e}' for i, e in not_on_page) or 'none'} (in the manifest, not run)")

    gates, results, stop = [], [], None
    for n, ie in enumerate(todo, 1):
        name = ie['index_name']
        print('\n' + '#' * 70 + f"\n# {name}  {ie['vintage_code']}   ({n}/{len(todo)})\n" + '#' * 70)
        t0 = time.perf_counter()
        try:
            gr = run_gate(factory, locator, ie, min_share, allowed)
        except Exception as exc:
            traceback.print_exc()
            gr = GateResult(status=b6.GATE_ERROR, error=f'{type(exc).__name__}: {exc}', index_id=ie['index_id'],
                            edition=ie['edition'], vintage_code=ie['vintage_code'], index_name=name)
        gates.append(gr)
        print_gate(gr)
        if locator.mismatches:
            stop = locator.mismatches[0]
            results.append((name, ie['vintage_code'], 'STOPPED', stop))
            break
        if gr.status == b6.OUT_OF_SCOPE:
            detail = b6.scope_note(gr)
            if on_out_of_scope is not None and not args.gate_only:
                detail += ''.join(f'  {Path(w).name}' for w in (on_out_of_scope(gr, args) or []))
            results.append((name, ie['vintage_code'], 'OUT OF SCOPE', detail))
            continue
        if not gr.runnable:
            label = {b3.INPUT_NOT_FOUND: 'NOT FOUND', b6.GATE_ERROR: 'FAILED'}.get(gr.status, 'BLOCKED')
            detail = ('file cannot be read on G: (see --list)' if gr.status == b3.INPUT_NOT_FOUND
                      else gr.error or f'gate {gr.status}: ' + b3._open_findings_text(gr)[:100])
            results.append((name, ie['vintage_code'], label, detail))
            continue
        if args.gate_only:
            results.append((name, ie['vintage_code'], 'gate only',
                            f"gate {gr.status}, {gr.index_fields.get('scope_in_force', gr.scope)}"
                            + (f", {len(gr.not_covered)} countries not covered" if gr.not_covered else '')))
            continue
        inputs = [file_input('manifest', mif.path)]
        inputs += [file_input(b3.INPUT_ROLE_LABELS.get(role, role), p) for role, p in gr.paths.items()]
        for role, p in ((b5.METADATA_ROLE, gr.metadata_path), (b6.SOURCE_ROLE, gr.source_path),
                        ('provenance', gr.provenance_path)):
            if p is not None:
                inputs.append(file_input(role, p))
        inputs += [file_input(f, config_dir / f) for f in CONFIG_FILES]
        if args.write_profile:
            inputs.append(file_input('profile_template', args.template))
        inputs += list(stamp_inputs(args, name)) if stamp_inputs else []
        options = {**base_options(args), 'data_source': 'manifest',
                   **(stamp_options(args, name, ie['vintage_code']) if stamp_options else {})}
        m = make_run_manifest(index_id=name, edition=ie['vintage_code'], version=version,
                              script=Path(script_file).name, inputs=inputs, options=options, run_time=run_time)
        print(f"#   run: {m['run_id']}")
        try:
            written = run_index(name, None, None, args, m, gate=gr) or []
            results.append((name, ie['vintage_code'], 'ok', f'{time.perf_counter() - t0:.1f}s  ' +
                            ', '.join(Path(w).name for w in written)))
        except Exception as exc:
            traceback.print_exc()
            results.append((name, ie['vintage_code'], 'FAILED', f'{type(exc).__name__}: {exc}'))
            if args.stop_on_error:
                break

    print('\n' + '=' * 70 + '\nGATE SUMMARY\n' + '=' * 70)
    summary_path, table_path = b6.write_gate_summary(gates, locator, args.out_dirs['metadata'], run_time, min_share,
                                                     args.flat, factory=factory)
    _fix_gate_summary(summary_path, mif, not_read, not_on_page)
    print(f"Gate summary: {summary_path}")
    print(f"Source types: {table_path}")

    print('\n' + '=' * 70 + '\nBATCH SUMMARY\n' + '=' * 70)
    print(f"Manifest: {mif.file_name}  SHA-256 {mif.sha256}")
    for name, vc, status, detail in results:
        print(f'{name:<16} {vc:<11} {status:<12} {detail}')
    if not_read:
        print(f"{'':<16} {'':<11} {'not read':<12} {' '.join(f'{i}/{e}' for i, e in not_read)}")
    print(f"{'':<16} {'':<11} {'not on the page':<12} {' '.join(f'{i}/{e}' for i, e in not_on_page) or 'none'}")
    counts = pd.Series([s for _, _, s, _ in results]).value_counts().to_dict()
    print('\n' + ', '.join(f'{v} {k}' for k, v in counts.items()))
    if stop:
        print(f'\nSTOPPED: {stop}')
        return 3
    return 1 if counts.get('FAILED') else 0
