"""Index Data Audit page: the data workbook for the platform team (Profile_Input_ISPAR_v2_<index>.xlsx).

Package of 8 Dec 2026 (Changes/Index Profile data changes/Index_Data_Audit latest update): the platform builds the
page from the DQP release files (cells file expected_<edition>.csv, indicator file expected_kpi_review.csv), the
Clean calculation metadata, the texts file (read by code) and the reference inputs. This module writes, one workbook
per index edition, the values the page reads, and nothing else:

- nothing is recomputed: page_category and the other cell values are the columns of Metadata_automated (the ones
  check_outputs.py of the DQP releases compares, same names), the reference years are the sheet KPI_review;
- only what changes with the country, the index or the figures is written (utils/audit_view.py, 14 Dec 2026, later): the
  texts the rules choose or build (conclusion, F6, box 2 explanation, notes), the table cells, the tree, and the
  names and counts the page's templates take. Fixed texts and templates are the platform's (texts file, by code);
- comparison groups come from the maintained country groups reference (country_groups_<version>.csv of the UCE),
  which also gives the ESCWA member States (21).

Written sheets: Read me, Columns, Edition, Countries, Page texts, Tree, Box tables, Recent, Years, Pillars, Compare,
Cells (for the checks). Score-only editions (score_only yes, OUT_OF_SCOPE): Read me, Columns, Edition, Countries
(names for the title and heading) and Page texts (the notice written in full).
"""
from __future__ import annotations

import hashlib
import re
import warnings
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd

from utils import audit_texts as at
from utils import audit_view as av

# ---------------------------------------------------------------------------
# 1. Config
# ---------------------------------------------------------------------------
FILE_PREFIX = 'Profile_Input_ISPAR_v2_'
PAGE_CATEGORIES = ['A', 'B', 'C', 'F', 'D', 'G']          # box order on the page
BOX = {'A': 'accurate_timely', 'B': 'more_recent_data', 'C': 'check_figure', 'F': 'unused_figures',
       'D': 'replace_estimates', 'G': 'produce_data'}
YES = 'yes'

# Country groups reference: the newest approved country_groups_<version>.csv of the first folder that has one.
# 1. the UCE inputs folder on Drive (shared by the DQP; updated at each release of its sources);
# 2. the copy filed with the package in this repository.
_DQ = Path(__file__).resolve().parents[1]
GROUPS_DIRS = [Path('G:/.shortcut-targets-by-id/1MX4cxAxSzgB8KI7g1hD89D77sRMGSbNz/inputs'),
               _DQ / 'Changes' / 'Index Profile data changes' / 'Index_Data_Audit latest update'
               / 'Country groups reference (2026-12-08b)']
_GROUPS_FILE = re.compile(r'^country_groups_(\d{4}-\d{2}-\d{2}[a-z]?)\.csv$')
ESCWA, WORLD = 'ESCWA', 'WORLD'
SUBREGIONS = ['GCC', 'MASHREQ', 'MAGHREB', 'ARAB_LDC']    # each ESCWA member is in one of them

# The columns the page reads, and no other (the release has more; the page needs these). Cells: same names as the
# release cells file; source_type and the two KPI flags are in Indicators (one value per indicator).
CELL_COLS = ['ISO', 'KPI', 'page_category', 'b_reason', 'index_value', 'declared', 'year_used', 'years_behind',
             'latest_year_at_source', 'latest_value_at_source', 'closest_value_at_source', 'closest_year_at_source',
             'first_year_at_source', 'years_at_source', 'short_series', 'later_at_source', 'carried_since',
             'source_carried_since']
RENAME = {'data_report': 'index_value', 'year_inferred': 'year_used', 'most_recent_year': 'latest_year_at_source',
          'KPI ID': 'KPI'}
YEAR_COLS = ['year_used', 'year_ref', 'latest_year_at_source', 'closest_year_at_source', 'first_year_at_source',
             'carried_since', 'source_carried_since']
REVIEW_COLS = ['y1', 'y1_pct', 'y2', 'y2_pct']                # from KPI_review
INDICATOR_COLS = ['KPI', 'indicator_label', 'pillar_ID', 'pillar', 'pillar_order', 'kpi_order', 'source_type',
                  'international_source', 'kpi_no_series', 'kpi_not_reconciled', 'y1', 'ref_years', 'ref_share']
STRUCTURE_COLS = ['ID', 'name', 'level', 'parent_structure_ID']
COUNT_COLS = ['n_in_boxes'] + [f'n_{BOX[c]}' for c in PAGE_CATEGORIES] + ['n_later_at_source']
PCT_COLS = [f'pct_{BOX[c]}' for c in PAGE_CATEGORIES]
COUNTRY_COLS = ['ISO', 'subregion', 'in_edition', *COUNT_COLS, *PCT_COLS]
SHARE_COLS = ['group_id', 'n_countries', *PCT_COLS]
TREE_COLS = ['ISO', 'ID', 'n_indicators', 'n_in_boxes'] + [f'n_{BOX[c]}' for c in PAGE_CATEGORIES]
CHART_COLS = ['KPI', 'year', 'n_countries']
EDITION_COLS = ['index_key', 'index_name', 'index_full_name', 'index_name_ar', 'edition', 'page', 'profile_date',
                'profile_date_text', 'score_reason', 'score_scale', 'score_scale_ar', 'n_score', 'n_indicators',
                'first_year_used', 'last_year_used']

# Values a column may hold ('' = empty), checked by Changes/Index Profile data changes/check_audit_page.py.
SCORE_REASONS = ['expert_assessment', 'opinion_survey', 'document_review', 'measurements_not_released',
                 'research_model', 'government_questionnaire']
SOURCE_TYPES = ['survey_national_respondents', 'assessed_by_publisher', 'research_model', 'published_score_only',
                'hard_data']
ALLOWED = {
    'page': ['audit', 'score-only notice'], 'score_reason': [*SCORE_REASONS, ''],
    'page_category': [*PAGE_CATEGORIES, 'NA'], 'b_reason': ['behind', 'common_old', ''],
    'declared': ['estimate', 'calculation_value', 'not_applicable', ''], 'source_type': [*SOURCE_TYPES, ''],
    'short_series': [YES, ''], 'later_at_source': [YES, ''], 'kpi_no_series': [YES, ''],
    'kpi_not_reconciled': [YES, ''], 'subregion': [*SUBREGIONS, ''], 'in_edition': [YES, 'no'],
    'group_id': [ESCWA, *SUBREGIONS, WORLD], 'place': av.PLACES, 'lang': av.LANGS, 'section': av.SECTIONS,
    'kind': av.KINDS, 'bold': [YES, ''], 'box': ['1', '2', '3', '4', '5', '6', ''], 'label_code': [*av.LABEL_CODES, ''],
}


# ---------------------------------------------------------------------------
# 2. Country groups reference
# ---------------------------------------------------------------------------
def groups_file(path=None) -> Path:
    """The groups file: `path` when given, else the newest country_groups_<version>.csv of the first folder of
    GROUPS_DIRS that holds one (versions sort as text: 2026-12-08b after 2026-12-08a)."""
    if path is not None:
        p = Path(path)
        if not p.is_file():
            raise FileNotFoundError(f'Country groups file not found: {p}')
        return p
    for d in GROUPS_DIRS:
        try:
            found = sorted((m.group(1), f) for f in Path(d).glob('country_groups_*.csv')
                           if (m := _GROUPS_FILE.match(f.name)))
        except OSError:
            continue
        if found:
            return found[-1][1]
    raise FileNotFoundError('No country_groups_<version>.csv in: ' + '; '.join(str(d) for d in GROUPS_DIRS))


def _end_date(v: str) -> str:
    """valid_to as a day (a year or a month is read as its last day)."""
    v = v.strip()
    if re.fullmatch(r'\d{4}', v):
        return f'{v}-12-31'
    if re.fullmatch(r'\d{4}-\d{2}', v):
        return f'{v}-31'
    return v


def read_groups(path=None, on: str | None = None) -> pd.DataFrame:
    """Rows of the groups reference that are approved and in force on `on` (default: the date of the file's version):
    valid_to empty or later than that date. Columns group_id, group_name, ISO, country (+ the others of the file).
    attrs: file, version, sha256."""
    p = groups_file(path)
    g = pd.read_csv(p, dtype=str, keep_default_na=False)
    m = _GROUPS_FILE.match(p.name)
    version = m.group(1) if m else ''
    on = on or (version[:10] if version else date.today().isoformat())
    g = g[g['approval_status'].str.startswith('approved')]
    g = g[(g['valid_to'] == '') | (g['valid_to'].map(_end_date) > on)]
    g = g.rename(columns={'iso3': 'ISO'}).reset_index(drop=True)
    g.attrs.update(file=str(p), version=version, sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    return g


def escwa_members(groups: pd.DataFrame | None = None) -> list[str]:
    """ISO codes of the ESCWA member States in force (21 in version 2026-12-08b), in the order of the file."""
    g = read_groups() if groups is None else groups
    isos = g.loc[g['group_id'] == ESCWA, 'ISO'].tolist()
    if not isos:
        raise ValueError(f"No {ESCWA} group in {g.attrs.get('file', 'the country groups file')}")
    return isos


def subregions(groups: pd.DataFrame) -> dict[str, tuple[str, str]]:
    """{ISO: (group_id, group_name)} of the subregion of each ESCWA member (GCC, Mashreq, Maghreb or Arab LDC)."""
    members = set(escwa_members(groups))
    sub = groups[groups['group_id'].isin(SUBREGIONS) & groups['ISO'].isin(members)]
    twice = sorted(sub.loc[sub['ISO'].duplicated(), 'ISO'])
    if twice:
        warnings.warn(f'ESCWA members in two subregions (first one used): {twice}')
    out = {r.ISO: (r.group_id, r.group_name) for r in sub.drop_duplicates('ISO').itertuples()}
    missing = sorted(members - set(out))
    if missing:
        warnings.warn(f'ESCWA members in no subregion: {missing}')
    return out


# ---------------------------------------------------------------------------
# 3. Clean calculation metadata (labels, structure) and UCE source metadata (organisations)
# ---------------------------------------------------------------------------
def _id(v):
    """Identifier as text: 57.0 -> '57'; missing -> ''."""
    if v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NA:
        return ''
    if isinstance(v, (int, float, np.integer, np.floating)) and float(v).is_integer():
        return str(int(v))
    return str(v).strip()


def read_structure(path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sheets `structure` and `indicators` of the Clean calculation metadata. Row order = publisher order.
    nodes: ID, name, level, parent_structure_ID, order.
    links: KPI, indicator_label, parent_structure_ID, order (a KPI under two parents has two rows)."""
    s = pd.read_excel(path, sheet_name='structure', dtype=object)
    i = pd.read_excel(path, sheet_name='indicators', dtype=object)
    nodes = pd.DataFrame({'ID': s['structure_ID'].map(_id), 'name': s['name'],
                          'level': s['level'].map(lambda v: _id(v).lower()),
                          'parent_structure_ID': s['parent_structure_ID'].map(_id)})
    nodes = nodes[nodes['ID'] != ''].reset_index(drop=True)
    nodes['order'] = range(1, len(nodes) + 1)
    links = pd.DataFrame({'KPI': i['KPI_ID'].map(_id), 'indicator_label': i['indicator_label'],
                          'parent_structure_ID': i['parent_structure_ID'].map(_id)})
    links = links[links['KPI'] != ''].reset_index(drop=True)
    links['order'] = range(1, len(links) + 1)
    return nodes, links


def kpi_pillars(nodes: pd.DataFrame, links: pd.DataFrame) -> pd.DataFrame:
    """Per KPI (first parent when it has two): parent, its pillar (the ancestor of level 'pillar'; without one, the
    ancestor just below the index), the pillar's order and the KPI's order."""
    parent = dict(zip(nodes['ID'], nodes['parent_structure_ID']))
    level = dict(zip(nodes['ID'], nodes['level']))
    name, order = dict(zip(nodes['ID'], nodes['name'])), dict(zip(nodes['ID'], nodes['order']))

    def pillar_of(node):
        chain = []
        while node and node in parent and len(chain) <= len(parent):
            chain.append(node)
            node = parent[node]
        for n in chain:
            if level[n] == 'pillar':
                return n
        below = [n for n in chain if level[n] != 'index']
        return below[-1] if below else ''

    k = links.drop_duplicates('KPI').copy()
    k['pillar_ID'] = k['parent_structure_ID'].map(pillar_of)
    k['pillar'] = k['pillar_ID'].map(name)
    k['pillar_order'] = k['pillar_ID'].map(order).astype('Int64')
    return k.rename(columns={'order': 'kpi_order'})[
        ['KPI', 'indicator_label', 'parent_structure_ID', 'pillar_ID', 'pillar', 'pillar_order', 'kpi_order']]


def read_source_organisations(path) -> dict[str, str]:
    """{KPI: organisation} from the column 'Source' of the first sheet of the UCE source metadata file, as written
    there (the display names and their Arabic are the reference inputs' sheet 'Source organisations')."""
    t = pd.read_excel(path, sheet_name=0, dtype=object)
    t.columns = [str(c).strip() for c in t.columns]
    if 'KPI ID' not in t.columns or 'Source' not in t.columns:
        return {}
    out = {}
    for k, s in zip(t['KPI ID'].map(_id), t['Source']):
        if k and not pd.isna(s) and str(s).strip():
            out.setdefault(k, ' '.join(str(s).split()))
    return out


# ---------------------------------------------------------------------------
# 4. Sheets
# ---------------------------------------------------------------------------
def _kpi(s: pd.Series) -> pd.Series:
    return s.map(_id)


def _text(s: pd.Series) -> pd.Series:
    return s.map(lambda v: '' if v is None or (isinstance(v, float) and np.isnan(v)) or v is pd.NA else v)


def _flag(v) -> str:
    """yes or '' (the release writes short_series True/False)."""
    return YES if str(v).strip().lower() in ('true', 'yes', '1') else ''


def _pct(n: int, total: int):
    """Whole per cent, rounded half up (12.5 -> 13), exact on counts; empty when total is 0."""
    return (200 * n + total) // (2 * total) if total else pd.NA


def _half_up(x):
    from decimal import ROUND_HALF_UP, Decimal
    return int(Decimal(str(x)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def _reference(r) -> tuple[list[int], object]:
    """Reference years of an indicator (y1, and y2 when next to it) and the share of countries using them, whole per
    cent rounded half up."""
    if pd.isna(r['y1']):
        return [], pd.NA
    ys, share = [int(r['y1'])], float(r['y1_pct'])
    if not pd.isna(r['y2']) and abs(int(r['y2']) - int(r['y1'])) == 1:
        ys.append(int(r['y2']))
        share += float(r['y2_pct'])
    return sorted(ys), _half_up(share)


def _cells(metadata_automated: pd.DataFrame) -> pd.DataFrame:
    """Metadata_automated under the release names, every country and KPI of the edition, by ISO then KPI."""
    m = metadata_automated.rename(columns=RENAME)
    m['KPI'] = _kpi(m['KPI'])
    if 'source_carried_since' not in m.columns:       # Batch 10 column: empty for workbooks of v1.9 and older
        m['source_carried_since'] = pd.NA
    for c in YEAR_COLS:
        m[c] = pd.to_numeric(m[c], errors='coerce').round().astype('Int64')
    m['years_at_source'] = pd.to_numeric(m['years_at_source'], errors='coerce').astype('Int64')
    for c in ['declared', 'page_category', 'b_reason', 'later_at_source', 'kpi_no_series', 'kpi_not_reconciled']:
        m[c] = _text(m[c])
    m['short_series'] = m['short_series'].map(_flag)
    return m.sort_values(['ISO', 'KPI'], key=lambda s: s.str.zfill(12) if s.name == 'KPI' else s,
                         kind='stable').reset_index(drop=True)


def indicators_sheet(cells: pd.DataFrame, kpi_review: pd.DataFrame | None, pillars: pd.DataFrame | None,
                     series_names: dict, organisations: dict, source_types: dict | None) -> pd.DataFrame:
    """One row per KPI (KPIs of the data, then those only in the metadata): label and pillar (Clean metadata; the
    series name when the edition has no Clean metadata), source type and organisation (UCE source metadata), flags
    and reference years (KPI_review)."""
    from utils import batch6_functions as b6
    kpis = list(dict.fromkeys(cells['KPI'].tolist() + ([] if pillars is None else pillars['KPI'].tolist())))
    t = pd.DataFrame({'KPI': kpis})
    if pillars is not None:
        t = t.merge(pillars, how='left', on='KPI')
    else:
        for c in ['indicator_label', 'pillar_ID', 'pillar', 'pillar_order', 'kpi_order']:
            t[c] = pd.NA
    t['indicator_label'] = t['indicator_label'].fillna(t['KPI'].map(series_names))
    st = source_types or {}
    t['source_type'] = t['KPI'].map(lambda k: st.get(b6.norm_id(k), ''))
    t['international_source'] = t['KPI'].map(organisations).fillna('')
    flags = cells.groupby('KPI')[['kpi_no_series', 'kpi_not_reconciled']].agg(lambda s: YES if (s == YES).any() else '')
    t = t.merge(flags, how='left', left_on='KPI', right_index=True)
    if kpi_review is not None and len(kpi_review):
        r = kpi_review.assign(KPI=_kpi(kpi_review['KPI']))[['KPI', *REVIEW_COLS]]
        t = t.merge(r.drop_duplicates('KPI'), how='left', on='KPI')
        for c in ('y1', 'y2'):
            t[c] = pd.to_numeric(t[c], errors='coerce').round().astype('Int64')
        for c in ('y1_pct', 'y2_pct'):
            t[c] = pd.to_numeric(t[c], errors='coerce')
    else:
        for c in REVIEW_COLS:
            t[c] = pd.NA
    ref = t.apply(_reference, axis=1)
    t['ref_years'] = ref.map(lambda x: '–'.join(str(y) for y in x[0]))
    t['ref_share'] = ref.map(lambda x: x[1]).astype('Int64')
    for c in ('kpi_no_series', 'kpi_not_reconciled'):
        t[c] = t[c].fillna('')
    return t[INDICATOR_COLS]


def structure_sheet(nodes: pd.DataFrame | None, links: pd.DataFrame | None) -> pd.DataFrame:
    """The tree of the index, in publisher order: its nodes, then one row per link of a KPI to its parent (level
    indicator; a KPI under two parents has two rows)."""
    if nodes is None:
        return pd.DataFrame(columns=STRUCTURE_COLS)
    k = links.rename(columns={'KPI': 'ID', 'indicator_label': 'name'}).assign(level='indicator')
    return pd.concat([nodes, k], ignore_index=True)[STRUCTURE_COLS]


def _counts(rows: pd.DataFrame) -> dict:
    """Six-box counts of a set of cells (NA and any other value are not counted), and the F4 count."""
    pc = rows['page_category']
    out = {f'n_{BOX[c]}': int((pc == c).sum()) for c in PAGE_CATEGORIES}
    out['n_in_boxes'] = int(pc.isin(PAGE_CATEGORIES).sum())
    out['n_later_at_source'] = int((pc.isin(['A', 'B']) & (rows['later_at_source'] == YES)).sum())
    return out


def countries_sheet(cells: pd.DataFrame, coverage: pd.DataFrame | None, groups: pd.DataFrame) -> pd.DataFrame:
    """One row per ESCWA member State (and per other requested country of the coverage table): subregion, whether
    the edition covers it, and its box counts (D01, F4; equal to what the page would count in Cells)."""
    sub = subregions(groups)
    cov = coverage if coverage is not None else pd.DataFrame(columns=['ISO'])
    members = escwa_members(groups)
    isos = members + [i for i in dict.fromkeys(cov['ISO']) if i not in members]
    in_data = set(cells['ISO'])
    rows = []
    for iso in isos:
        k = _counts(cells[cells['ISO'] == iso])
        rows.append({'ISO': iso, 'subregion': sub.get(iso, ('', ''))[0], 'in_edition': YES if iso in in_data else 'no',
                     **k, **{f'pct_{BOX[c]}': _pct(k[f'n_{BOX[c]}'], k['n_in_boxes']) for c in PAGE_CATEGORIES}})
    out = pd.DataFrame(rows, columns=COUNTRY_COLS)
    out[PCT_COLS] = out[PCT_COLS].astype('Int64')
    return out


def _comparison_groups(groups: pd.DataFrame, cells: pd.DataFrame) -> list[tuple[str, list[str]]]:
    """(group_id, ISO list) of the groups the page compares with: the ESCWA region, the four subregions, and World
    (every country of the edition)."""
    out = [(gid, groups.loc[groups['group_id'] == gid, 'ISO'].tolist()) for gid in [ESCWA, *SUBREGIONS]]
    return [g for g in out if g[1]] + [(WORLD, sorted(cells['ISO'].unique()))]


def group_shares_sheet(groups: pd.DataFrame, cells: pd.DataFrame) -> pd.DataFrame:
    """Per comparison group: its countries in the edition and the share (%) of each box over all indicators of those
    countries (table "How {country} compares"; the page rounds half up)."""
    rows = []
    for gid, isos in _comparison_groups(groups, cells):
        c = cells[cells['ISO'].isin(isos)]
        k = _counts(c)
        r = {'group_id': gid, 'n_countries': int(c['ISO'].nunique())}
        r.update({f'pct_{BOX[cat]}': _pct(k[f'n_{BOX[cat]}'], k['n_in_boxes']) for cat in PAGE_CATEGORIES})
        rows.append(r)
    out = pd.DataFrame(rows, columns=SHARE_COLS)
    out[PCT_COLS] = out[PCT_COLS].astype('Int64')
    return out


def years_behind(cells: pd.DataFrame, indicators: pd.DataFrame) -> pd.Series:
    """{n} of Y4 on rows of box 2 with b_reason behind: the earliest reference year minus year_used."""
    first = {k: int(y.split('–')[0]) for k, y in zip(indicators['KPI'], indicators['ref_years']) if y}
    n = cells['KPI'].map(first) - cells['year_used']
    return n.where((cells['page_category'] == 'B') & (cells['b_reason'] == 'behind')).astype('Int64')


def tree_sheet(cells: pd.DataFrame, nodes: pd.DataFrame | None, links: pd.DataFrame | None,
               isos: list[str]) -> pd.DataFrame:
    """Per country and node of the tree: the indicators under the node (S1b {n}), and the country's rows under it in
    the six boxes, in total and per box (S1b {k}, S2a, T8, C10)."""
    if nodes is None:
        return pd.DataFrame(columns=TREE_COLS)
    parent = dict(zip(nodes['ID'], nodes['parent_structure_ID']))
    under = {n: set() for n in nodes['ID']}
    for kpi, par in zip(links['KPI'], links['parent_structure_ID']):
        seen = set()
        while par in under and par not in seen:
            under[par].add(kpi)
            seen.add(par)
            par = parent.get(par, '')
    box = {iso: dict(zip(g['KPI'], g['page_category'])) for iso, g in cells.groupby('ISO')}
    rows = []
    for iso in isos:
        b = box.get(iso, {})
        for n, ks in under.items():
            rows.append({'ISO': iso, 'ID': n, 'n_indicators': len(ks),
                         **_counts(pd.DataFrame({'page_category': [b.get(k, '') for k in ks],
                                                 'later_at_source': ''}))})
    return pd.DataFrame(rows, columns=TREE_COLS)


def chart_sheet(full: pd.DataFrame) -> pd.DataFrame:
    """Y12: per indicator and year, the countries of the edition whose year_ref is that year."""
    c = full.dropna(subset=['year_ref']).groupby(['KPI', 'year_ref']).size().reset_index(name='n_countries')
    c = c.rename(columns={'year_ref': 'year'})
    c = c.sort_values(['KPI', 'year'], key=lambda s: s.str.zfill(12) if s.name == 'KPI' else s, kind='stable')
    return c[CHART_COLS].reset_index(drop=True)


def _date_text(d: date) -> str:
    return f'{d.day} {d:%B %Y}'


def edition_sheet(*, edition, index_key, index_fields: dict | None, run_time: datetime,
                  cells: pd.DataFrame | None = None) -> pd.DataFrame:
    """One row: the edition, the page kind, the date of the data profile, the fields of the notice, the Y10 years."""
    x = index_fields or {}
    d = run_time.date()
    nm = at.names()
    short, ar = nm['index'].get(index_key, (None, None))
    scale = x.get('score_scale', '')
    row = {'index_key': index_key, 'index_name': short or index_key.rsplit('_', 1)[0],
           'index_full_name': nm['index_full'].get(index_key, (None,))[0] or '', 'index_name_ar': ar or '',
           'edition': str(edition), 'page': 'score-only notice' if x.get('score_only') == YES else 'audit',
           'profile_date': d.isoformat(), 'profile_date_text': _date_text(d),
           'score_reason': x.get('score_reason', ''),
           'score_scale': f'from {scale}' if isinstance(scale, str) and scale else '',   # SO3: "a score {score_scale}"
           'score_scale_ar': (nm['scale_ar'].get(index_key) or '') if scale else '',
           **{c: x.get(c, '') for c in ('n_score', 'n_indicators')}}
    if cells is not None:
        ab = cells[cells['page_category'].isin(['A', 'B'])]['year_used'].dropna()
        row.update(first_year_used=int(ab.min()) if len(ab) else pd.NA,
                   last_year_used=int(ab.max()) if len(ab) else pd.NA)
    return pd.DataFrame([row], columns=EDITION_COLS)


# ---------------------------------------------------------------------------
# 5. Read me and Columns
# ---------------------------------------------------------------------------
_SHEETS = [
    ('Columns', 'Every column of every sheet: what it means and the values it holds.'),
    ('Edition', 'One row: the edition, its names, the page kind (audit, or score-only notice), the date, the years '
                'of Y10 and the fields of the notice.'),
    ('Countries', 'Per country: its name for the templates and its counts (the six boxes, {N}, F4 and S3).'),
    ('Page texts', 'The texts the rules choose or build, outside the tables: the conclusion, the line F6, the box 2 '
                   'explanation and the notes of each box.'),
    ('Tree', 'Section "Accurate and timely data": one row per indicator, with the names of the levels above it '
             '(level_1 the top) and its box.'),
    ('Box tables', 'The tables of the sections of boxes 2 to 6: one row per indicator, with its pillar; the page '
                   'shows pillar_text as a header row where the pillar changes.'),
    ('Recent', 'The table "More recent figures already available".'),
    ('Years', 'The table "Year of the data for each indicator".'),
    ('Pillars', 'The table "Distribution of data problems by pillar" (only when the conclusion names a pillar).'),
    ('Compare', 'The table "How {country} compares": the country, then its subregion, the ESCWA region and World.'),
    ('Cells', 'Not read by the page: the release values of each country and indicator, kept for the checks.'),
]
_HOW = [
    ('What is here', 'Only what changes with the country, the index or the figures. Fixed texts (box titles and '
                     'lines, captions, links, legend, foot, table headers, labels) are the page\'s own, from the '
                     'texts file by code. Templates such as "How {country} compares" or "Show the {n} indicators" '
                     'are the page\'s too: fill them from Countries and Edition.'),
    ('How to show it', 'Filter each sheet by ISO and lang (en for the English page, ar for the Arabic page), sort by '
                       'order, and show each cell as it is.'),
    ('Tables', 'No header row: the column titles are the texts file\'s, in the fixed order of the table\'s header '
               'code (Box tables: T1 to T5 by box; Recent T6; Years T7; Pillars T8; Compare T9), then the small chart '
               '(Y12). The columns are named after them (sheet Columns says which title each one takes); a box '
               'table uses the columns of its header code, the others stay empty. label_code = the code of the '
               'violet label beside the indicator name; note = the line under the name.'),
    ('Small chart', 'One bar per year from chart_from to chart_to; chart_bars lists "year:countries"; the bar of '
                    'chart_dark is dark; a dashed line at chart_line. 120 x 26 px, no legend, "year: countries" on '
                    'each bar.'),
    ('Empty', 'A section with no row for the country is not shown; a box section, when its count is 0. An Arabic '
              'cell is empty while a name in it has no Arabic in the reference inputs.'),
    ('Read as text', 'Read every cell as text (pandas: dtype=str, keep_default_na=False).'),
]
_COLUMNS = {
    # page sheets
    'lang': 'en = the English page; ar = the Arabic page.',
    'order': 'Order on the page, within the country and language.',
    'section': 'Section of the page: frame, conclusion, boxes, details, box1 to box6, recent, years, pillars, compare, '
               'notice.',
    'text': 'The text as the page shows it.',
    'box': 'Box number, 1 to 6 in page order (1 accurate and timely ... 6 produce the data). Tree: the box of the '
           'indicator (a check mark when 1, else the title of its box, B2-B6).',
    'depth': 'Level in the tree, 1 = the top (the index itself is not shown).',
    'kind': 'Kind of row: pillar (a pillar header across the table), indicator, node (tree), country, group (Compare).',
    'name': 'Name of the node or of the indicator.',
    **{f'level_{i}': f'Name of the level {i} above the indicator ({"the top" if i == 1 else f"under level_{i - 1}"}); '
                       'empty when the branch is shorter (depths differ by index and by branch). S1b of a level: {n} = '
                       'the rows with that name in this column (and the same levels above), {k} = those with box 1.'
       for i in range(1, 9)},
    'indicator': 'Name of the indicator.',
    'label_code': 'Code of the violet label beside the indicator name (ST1, ST2, RM1 of the texts file), or empty.',
    'country': '{country} where it starts a text (F1, the Compare row): "The Sudan".',
    'country_in_text': '{country} inside a sentence and in the headers T1, T6, T7: "the Sudan".',
    'index_name': '{index}: short name of the index (C1, F6; in SO2 and SO3 {index} is "{index_name} {edition}").',
    'index_full_name': '{index full name} of F1.',
    'index_name_ar': '{index} and {index full name} in Arabic.',
    'score_scale_ar': '{score_scale} of SO3 in Arabic.',
    'note': 'The line under the indicator name (X1, X2, Y11), or empty.',
    'pillar': 'Name of the pillar.',
    'pillar_text': 'Box tables: the header row of the pillar (S2a), written in full ("Human Capital and Research — one '
                   'of its twelve indicators"); shown once, above the first row of the pillar in the box.',
    'bold': 'yes when the row is in bold (a pillar named in the conclusion).',
    'chart_from': 'Small chart: first year of the axis.', 'chart_to': 'Small chart: last year of the axis.',
    'chart_dark': 'Small chart: the year whose bar is dark (the country\'s year, boxes 1 and 2), or empty.',
    'chart_line': 'Small chart: the year of the dashed line (edition year minus four).',
    'chart_bars': 'Small chart: "year:countries" for each year, in order.',
    # Page texts
    'place': 'Where the text goes in its section: title, heading, main (bold), violet, body, caption, explanation, '
             'note_violet, note_grey, link, legend, later_line, meta, meta_link, button, selector_note, years_line, '
             'foot.',
    'codes': 'The codes of the texts file the text is made of, in order (to trace it; the page does not read it).',
    # Edition
    'index_key': 'Index and edition: the key of the reference inputs (sheets Indices and Index fields).',
    'edition': 'Edition year ({edition}).',
    'page': 'audit, or score-only notice (the page shows only the notice SO2-SO15).',
    'profile_date': 'Date of the data profile, for {date} in Arabic (reference inputs, sheet Date).',
    'profile_date_text': '{date} of F6 in English.',
    'score_reason': 'Chooses the two paragraphs of the notice after SO3: expert_assessment SO4-SO5, opinion_survey '
                    'SO6-SO7, document_review SO8-SO9, measurements_not_released SO10-SO11, research_model '
                    'SO12-SO13, government_questionnaire SO14-SO15.',
    'score_scale': '{score_scale} of SO3 in English, with its "from".',
    'n_score': '{n_score} of SO3.', 'n_indicators': '{n_indicators} of SO3.',
    'first_year_used': '{first_year} of Y10: oldest year_used of boxes 1 and 2, every country.',
    'last_year_used': '{last_year} of Y10: most recent year_used of boxes 1 and 2, every country.',
    # Countries
    'ISO': 'ISO 3166 alpha-3 code of the country.',
    'subregion': 'Its subregion: the group row after the country in "How {country} compares".',
    'in_edition': 'yes when the edition covers the country (it has a page); no otherwise.',
    'n_in_boxes': '{N}: indicators in the six boxes.', 'n_accurate_timely': 'Box 1 count ({a}).',
    'n_more_recent_data': 'Box 2 count.', 'n_check_figure': 'Box 3 count.', 'n_unused_figures': 'Box 4 count.',
    'n_replace_estimates': 'Box 5 count.', 'n_produce_data': 'Box 6 count.',
    'n_later_at_source': '{n} of F4 and S3: box-1 and box-2 indicators with later_at_source yes.',
    # Indicators
    'KPI': 'Indicator ID.',
    'indicator_label': 'Name of the indicator (Clean calculation metadata; the series name when there is none).',
    'pillar_ID': 'ID of its pillar: a node of Structure and of Tree counts.', 'pillar': 'Its pillar ({pillar}).', 'pillar_order': 'Order of the pillar.',
    'kpi_order': 'Order of the indicator.',
    'source_type': 'Nature of the data (ST, RM, SO1 texts).',
    'international_source': 'Organisation that publishes the series, as the UCE source metadata writes it (F6, '
                            'column "International source").',
    'kpi_no_series': 'yes: no series to compare with, for any country (X6a, X6b).',
    'kpi_not_reconciled': 'yes: the series does not match the indicator of the index (X6c).',
    'y1': 'Most frequent year_used, every country ({year} of Y11).',
    'ref_years': 'Reference year(s), as shown: y1, or "y1–y2" when the second most frequent year is next to it.',
    'ref_share': 'Countries using the reference year(s), whole per cent rounded half up.',
    'n_indicators': 'S1b {n}: indicators under the node.',
    'year': 'A year of the chart.',
    'years_behind': 'Y4 {n} (box 2, b_reason behind): the earliest reference year minus year_used.',
    # Structure
    'ID': 'ID of a node, or the KPI of an indicator.', 'name': 'Name of the node, or of the indicator.',
    'level': 'Level of the node as the metadata writes it (index, pillar ...), or indicator.',
    'parent_structure_ID': 'ID of the parent node; empty for the node of the index.',
    # Cells
    'page_category': 'Box: A box 1, B box 2, C box 3, F box 4, D box 5, G box 6; NA in no box.',
    'b_reason': 'Box 2 only: behind or common_old.', 'index_value': 'Value used by the index.',
    'declared': 'estimate: the publisher declares the value an estimate (X3).',
    'year_used': 'Year of the source figure that matches the index value.',
    'latest_year_at_source': 'Latest year with a figure at the international source.',
    'latest_value_at_source': 'Figure of that year.',
    'closest_value_at_source': 'Figure of the source closest to the index value.',
    'closest_year_at_source': 'Year of that figure.',
    'first_year_at_source': 'First year with a figure at the source.',
    'years_at_source': 'Number of years with a figure at the source.',
    'short_series': 'yes: the source series of the country is short (X1, X2).',
    'later_at_source': 'yes: the source has a figure after the year used.',
    'carried_since': 'Year since which the source repeats the same figure (Y13).',
    'source_carried_since': 'Box 3: year since which the source repeats its latest figure (N1, DQP Batch 10).',
    # Group shares
    'group_id': 'Group: ESCWA, a subregion, or WORLD (every country of the edition).',
    'n_countries': 'Countries (Group shares: of the group in the edition; Chart: with that year).',
    **{f'pct_{BOX[c]}': f'Share of box {i}, whole per cent rounded half up (Countries: of the country\'s '
                        f'indicators; Group shares: of all indicators of the group).'
       for i, c in enumerate(PAGE_CATEGORIES, 1)},
}
_YEAR = 'Whole number (a year), or empty.'
_VALUES = {
    'index_key': 'Text, e.g. "LNOB_2026".', 'edition': 'Text, a year.', 'profile_date': 'Text, YYYY-MM-DD.',
    'profile_date_text': 'Text, e.g. "11 December 2026".', 'score_scale': 'Text, or empty.',
    'n_score': 'Whole number, or empty.', 'n_indicators': 'Whole number, or empty.', 'index_name': 'Text.',
    'index_full_name': 'Text, or empty.', 'index_name_ar': 'Text, or empty (no Arabic yet).',
    'score_scale_ar': 'Text, or empty.', 'country': 'Text, or empty (no Arabic yet).',
    'country_in_text': 'Text, or empty (no Arabic yet).', **{f'level_{i}': 'Text, or empty.' for i in range(1, 9)},
    'indicator': 'Text, or empty (no Arabic yet).',
    'first_year_used': _YEAR, 'last_year_used': _YEAR, 'ISO': 'Text, three capital letters.',
    'KPI': 'Text of digits, e.g. "57".', 'indicator_label': 'Text.', 'pillar': 'Text, or empty.',
    'pillar_order': 'Whole number from 1, or empty.', 'kpi_order': 'Whole number from 1, or empty.',
    'international_source': 'Text, or empty (no source metadata).', 'y1': _YEAR, 'y2': _YEAR,
    'ref_years': 'Text, e.g. "2022" or "2022–2023", or empty.', 'ref_share': 'Whole number, or empty.',
    'years_behind': 'Whole number, or empty.', 'n_indicators': 'Whole number.', 'year': 'Whole number (a year).',
    'ID': 'Text.', 'pillar_ID': 'Text, or empty.',
    'name': 'Text.', 'level': 'Text.', 'parent_structure_ID': 'Text, or empty.',
    'index_value': 'Number, or empty.', 'latest_value_at_source': 'Number, or empty.',
    'closest_value_at_source': 'Number, or empty.', 'years_at_source': 'Whole number, 0 or more.',
    'n_countries': 'Whole number.',
    'order': 'Whole number from 1.', 'text': 'Text.', 'depth': 'Whole number from 1.', 'name': 'Text, or empty.',
    'note': 'Text, or empty.', 'pillar': 'Text, or empty.', 'chart_from': _YEAR, 'chart_to': _YEAR,
    'chart_dark': _YEAR, 'chart_line': _YEAR, 'chart_bars': 'Text, e.g. "2021:3, 2022:17", or empty.',
    'pillar_text': 'Text, or empty (no Arabic yet).', 'comparison': 'Text.', 'check_note': 'Text, or empty.',
    'codes': 'Text: the codes of the texts file, in the order of the text, separated by spaces.',
    **{c: _YEAR for c in YEAR_COLS},
    **{c: 'Whole number, 0 or more.' for c in COUNT_COLS},
    **{c: 'Whole number, 0-100.' for c in PCT_COLS},
}

_TITLE = {  # column -> title in the texts file (T codes), for the sheet Columns of the page tables
    'indicator': 'Indicator', 'year_used': 'Year used for {country}', 'ref_years': 'Reference year(s)',
    'ref_share': 'Countries using the reference year(s)', 'latest_year_at_source': 'Latest year at the international '
    'source', 'international_source': 'International source', 'value_used': 'Value used by the index',
    'closest_figure': 'Closest figure in the international source (year)', 'latest_figure': 'Latest figure in the '
    'international source (year)', 'check_note': 'Note', 'years_with_data': 'Years with data at the international '
    'source', 'comparison': 'Comparison with other countries', 'n_indicators': 'Number of indicators',
    'name': 'Countries', **dict(zip(av.BOX_NAMES, ['Accurate and timely', 'Provide more recent data',
                                                    'Check the figure used', 'Follow up on unused figures',
                                                    'Replace the estimates', 'Produce the data']))}


def _codes_of(sheet: str, col: str) -> str:
    codes = [c for c, f in av.TABLE_FIELDS.items() if col in f and (sheet != 'Box tables' or c in av.HEADER.values())
             and (sheet == 'Box tables' or av.TABLE_CODE.get(sheet) == c)]
    return ', '.join(codes)


_PAGE_TABLES = ['Box tables', 'Recent', 'Years', 'Pillars', 'Compare']
_BY_SHEET = {
    **{(sh, col): f'Column "{_TITLE[col]}" ({_codes_of(sh, col)}), as shown.'
       for sh in _PAGE_TABLES for col in _TITLE if _codes_of(sh, col)},
    ('Recent', 'latest_year_at_source'): 'Column "Latest year at the international source" (T6): the year; the page '
                                         'adds S3a after it ("2025 available for the next edition").',
    ('Years', 'pillar'): 'Column "Pillar" (T7), as shown.',
    ('Box tables', 'pillar'): 'Name of the pillar of the indicator (a flat index: the index).',
    ('Pillars', 'pillar'): 'Column "Pillar" (T8), as shown.',
    ('Pillars', 'n_indicators'): 'Column "Number of indicators" (T8), as shown.',
    ('Tree counts', 'ID'): 'ID of a node of the sheet Structure.',
    ('Tree counts', 'n_in_boxes'): "The country's indicators under the node in the six boxes (S2a {p}, T8).",
    ('Tree counts', 'n_accurate_timely'): 'Of them, in box 1 (S1b {k}).',
    **{('Tree counts', f'n_{BOX[c]}'): f'Of them, in box {i} (S2a {{k}}, T8).'
       for i, c in enumerate(PAGE_CATEGORIES, 1) if c != 'A'},
    ('Chart', 'KPI'): 'Indicator ID.',
    ('Tree', 'KPI'): 'Indicator ID.',
    ('Page texts', 'text'): 'The text as the page shows it; a notice body has one paragraph per line.',
    ('Countries', 'n_in_boxes'): '{N}: the indicators of the country in the six boxes (S1, S4, S4a link).',
    ('Countries', 'n_later_at_source'): '{n} of F4 and S3 (0: neither is shown).',
    **{('Countries', f'n_{BOX[c]}'): f'Box {i} count (S2 {{n}}; S1 {{a}} for box 1).'
       for i, c in enumerate(PAGE_CATEGORIES, 1)},
}


def _allowed(col: str) -> str:
    vals = [v for v in ALLOWED[col] if v != '']
    return 'One of: ' + ', '.join(vals) + (', or empty.' if '' in ALLOWED[col] else '.')


def columns_sheet(sheets: dict) -> pd.DataFrame:
    """One row per column of every sheet: Sheet, Column, Meaning, Values."""
    shown = {f for fs in av.TABLE_FIELDS.values() for f in fs}       # cells of the page tables: text as shown
    rows = [{'Sheet': s, 'Column': c, 'Meaning': _BY_SHEET.get((s, c), _COLUMNS.get(c, '')),
             'Values': _allowed(c) if c in ALLOWED else
             'Text as shown, or empty.' if s in _PAGE_TABLES and c in shown else _VALUES.get(c, '')}
            for s, df in sheets.items() for c in df.columns]
    return pd.DataFrame(rows, columns=['Sheet', 'Column', 'Meaning', 'Values'])


def read_me_sheet(edition_row: pd.DataFrame, sheets: dict, made_by: str) -> pd.DataFrame:
    e = edition_row.iloc[0]
    rows = [('Index Data Audit page: data for the platform', ''),
            ('Edition', f"{e['index_key']}, page: {e['page']}"),
            ('Date of the data profile', e['profile_date_text']),
            ('Made by', made_by),
            ('', ''), ('How to read it', '')] + _HOW
    rows += [('', ''), ('Sheet', 'What it holds')] + [(s, d) for s, d in _SHEETS if s in sheets or s == 'Columns']
    return pd.DataFrame(rows, columns=['Item', 'What it says'])


# ---------------------------------------------------------------------------
# 6. Workbooks
# ---------------------------------------------------------------------------
def _manifest(path) -> str:
    """The manifest the run read: its name and sha256 (DQP, 14 Dec 2026: record it in each output)."""
    if not path or not Path(path).is_file():
        return ''
    return f'; manifest {Path(path).name} (sha256 {hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]})'


def _made_by(version, run_id, groups=None, manifest_file=None) -> str:
    out = f'Metadata Automation v{version}' + (f', run {run_id}' if run_id else '') + _manifest(manifest_file)
    if groups is not None:
        out += (f"; country groups {Path(groups.attrs.get('file', '')).name} "
                f"(sha256 {groups.attrs.get('sha256', '')[:12]})")
    return out


def audit_workbook(metadata_automated: pd.DataFrame, kpi_review: pd.DataFrame | None,
                   coverage: pd.DataFrame | None, *, index_id, edition, index_key: str, index_name: str,
                   run_time: datetime, version: str, run_id: str = '', source_types: dict | None = None,
                   index_fields: dict | None = None, metadata_path=None, source_path=None,
                   groups: pd.DataFrame | None = None, manifest_file=None) -> dict[str, pd.DataFrame]:
    """The sheets of the workbook of an edition that runs. metadata_path: Clean calculation metadata (None: no
    labels or structure); source_path: UCE source metadata (None: no organisations). index_id and index_name name
    the run; they are not written (the file name carries index_name)."""
    groups = read_groups() if groups is None else groups
    nodes = links = pillars = None
    if metadata_path is not None:
        nodes, links = read_structure(metadata_path)
        pillars = kpi_pillars(nodes, links)
    organisations = read_source_organisations(source_path) if source_path is not None else {}
    full = _cells(metadata_automated)                # every country: Y10, Y12 and the group shares count them all
    series_names = dict(zip(_kpi(metadata_automated['KPI ID']), metadata_automated['Series Name']))
    indicators = indicators_sheet(full, kpi_review, pillars, series_names, organisations, source_types)
    full['years_behind'] = years_behind(full, indicators)
    countries = countries_sheet(full, coverage, groups)
    cells = full.loc[full['ISO'].isin(countries['ISO']), CELL_COLS].reset_index(drop=True)
    sheets = {
        'Edition': edition_sheet(edition=edition, index_key=index_key, index_fields=index_fields, run_time=run_time,
                                 cells=full),
        'Countries': countries,
        'Indicators': indicators,
        'Structure': structure_sheet(nodes, links),
        'Tree counts': tree_sheet(cells, nodes, links, countries['ISO'].tolist()),
        'Cells': cells,
        'Chart': chart_sheet(full),
        'Group shares': group_shares_sheet(groups, full),
    }
    page = {'Edition': sheets['Edition'], **av.view_sheets(sheets, index_key=index_key, edition=edition),
            'Cells': cells}
    made_by = f'{_made_by(version, run_id, groups, manifest_file)}; {at.made_by()}'
    return {'Read me': read_me_sheet(page['Edition'], page, made_by), 'Columns': columns_sheet(page), **page}


def notice_workbook(*, index_id, edition, index_key: str, index_name: str, run_time: datetime, version: str,
                    index_fields: dict | None, metadata_path=None, run_id: str = '',
                    groups: pd.DataFrame | None = None, manifest_file=None) -> dict[str, pd.DataFrame]:
    """The sheets of the workbook of a score-only edition: the page shows the notice, its title and heading
    (templates F1, F2, filled from Edition and Countries) and its texts written in full (Page texts: SO2; SO3 and
    the two paragraphs score_reason chooses). index_id,
    index_name, metadata_path and groups are accepted for the callers and not used."""
    groups = read_groups() if groups is None else groups
    ed = edition_sheet(edition=edition, index_key=index_key, index_fields=index_fields, run_time=run_time)
    isos = escwa_members(groups)
    sheets = {'Edition': ed, 'Countries': av.notice_countries(isos), 'Page texts': av.notice_texts(ed.iloc[0], isos)}
    made_by = f'{_made_by(version, run_id, manifest_file=manifest_file)}; {at.made_by()}'
    return {'Read me': read_me_sheet(sheets['Edition'], sheets, made_by),
            'Columns': columns_sheet(sheets), **sheets}


def write_workbook(sheets: dict, out_dir, index_name: str, run_time: datetime, suffix: str = '') -> Path:
    """Profile_Input_ISPAR_v2_<index>.xlsx in out_dir: fixed name, replaced on each run (as the v1 ISPAR input)."""
    from utils.excel_functions import write_dataframes_to_excel
    from utils.run_stamp import output_path as output_path_for
    path = output_path_for(Path(out_dir), f'{FILE_PREFIX}{index_name}{suffix}', run_time, flat=True)
    write_dataframes_to_excel(sheets, output_path=path, freeze_header=True, autofit_columns=True, header_bold=True,
                              add_borders=True, add_autofilter=True, index=False)
    return Path(path)


def print_summary(sheets: dict) -> None:
    e = sheets['Edition'].iloc[0]
    print(f"Index Data Audit data: {e['index_key']} ({e['page']}), profile of {e['profile_date_text']}")
    if 'Cells' in sheets:
        c, cells = sheets['Countries'], sheets['Cells']
        cov = c[c['lang'] == 'en']
        print(f"  {len(cells)} cells, {cells['KPI'].nunique()} indicators; ESCWA members with a page: {len(cov)}")
        print('  ' + cov[['ISO', *COUNT_COLS[:7]]].to_string(index=False).replace('\n', '\n  '))
