"""Index Data Audit page: the data of the page (the sheets the web team reads, Profile_Input_ISPAR_v2_<index>.xlsx).

Only what changes with the country, the index or the figures (14 Dec 2026, later, the user: "if a column or header is the
same in each page view, then it's not a datapoint I need to provide").
- A text with no placeholder (box titles and lines, captions, links, legend, foot, table headers, labels) is the web
  team's, from the texts file by its code. Not written here.
- A template whose placeholders are a name, a count or a year (S1 to S6 titles and links, F1, F2, F4, E3, E4, X5, E6,
  S4a, Y10, the headers "Year used for {country}", S1b of the tree) is the web team's too; the values are here: sheet Countries (names
  and counts), sheet Edition (index names, years, date, notice fields).
- A text chosen or built by the rules of the data map (conclusion, F6, box 2 explanation, the notes, the table cells,
  the score-only notice SO2-SO15) is written here in full, from the texts file by code (no sentence is typed here;
  utils/audit_texts.py).
- The tree (sheet Tree) is one row per indicator with the levels above it in level_1, level_2 ...: depths differ by
  index and by branch.

Each sheet holds the rows of the English page (lang en) and of the Arabic page (lang ar). An Arabic cell stays empty
while a name in it has no Arabic in the reference inputs. Numbers: English words from one to twenty in sentences,
figures elsewhere; Arabic figures. The Arabic form (one, two, three to ten, eleven and more) is chosen by its content.
Tables have no header row; their columns are named (TABLE_FIELDS) in the order of the titles of the table's header
code (T1 to T9, fixed by the texts file), then the small chart (Y12).

Sheets: Countries, Page texts, Tree, Box tables, Recent, Years, Pillars, Compare.
"""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

import pandas as pd

from utils import audit_texts as at

LANGS = ['en', 'ar']
BOXES = ['A', 'B', 'C', 'F', 'D', 'G']
BOX_NO = {b: i for i, b in enumerate(BOXES, 1)}
BOX_COL = {'A': 'accurate_timely', 'B': 'more_recent_data', 'C': 'check_figure', 'F': 'unused_figures',
           'D': 'replace_estimates', 'G': 'produce_data'}
DASH = '—'
YES = 'yes'
SECTION_OF = {'B': 'box2', 'C': 'box3', 'F': 'box4', 'D': 'box5', 'G': 'box6'}
EXPLAIN = {'C': 'E3', 'F': 'E4', 'D': 'X5', 'G': 'E6'}
HEADER = {'B': 'T1', 'C': 'T2', 'F': 'T3', 'D': 'T4', 'G': 'T5'}
# Notes on the nature of the data per box, in the order of the plan pages (assessed, survey, model).
VIOLET = {'A': [('assessed_by_publisher', 'ST6'), ('survey_national_respondents', 'ST5'), ('research_model', 'RM3')],
          'B': [('assessed_by_publisher', 'ST8'), ('survey_national_respondents', 'ST7'), ('research_model', 'RM4')],
          'C': [('assessed_by_publisher', 'ST10'), ('survey_national_respondents', 'ST9'), ('research_model', 'RM5')],
          'F': [('assessed_by_publisher', 'ST12'), ('survey_national_respondents', 'ST11'), ('research_model', 'RM6')],
          'D': [('assessed_by_publisher', 'ST14'), ('survey_national_respondents', 'ST13'), ('research_model', 'RM7')],
          'G': [('assessed_by_publisher', 'ST16'), ('survey_national_respondents', 'ST15'), ('research_model', 'RM8')]}
LABEL = {'survey_national_respondents': 'ST1', 'assessed_by_publisher': 'ST2', 'research_model': 'RM1'}
NFOR_AR = {'one': 'مؤشر فرعي واحد', 'two': 'مؤشرَين فرعيَّين', 'few': '{n} مؤشرات فرعية', 'many': '{n} مؤشراً فرعياً'}
SO_PAIR = {'expert_assessment': ('SO4', 'SO5'), 'opinion_survey': ('SO6', 'SO7'), 'document_review': ('SO8', 'SO9'),
           'measurements_not_released': ('SO10', 'SO11'), 'research_model': ('SO12', 'SO13'),
           'government_questionnaire': ('SO14', 'SO15')}

TEXT_COLS = ['ISO', 'lang', 'order', 'section', 'place', 'codes', 'text']
CHART = ['chart_from', 'chart_to', 'chart_dark', 'chart_line', 'chart_bars']
COUNT_COLS = ['n_in_boxes', 'n_accurate_timely', 'n_more_recent_data', 'n_check_figure', 'n_unused_figures',
              'n_replace_estimates', 'n_produce_data', 'n_later_at_source']
COUNTRY_COLS = ['ISO', 'lang', 'country', 'country_in_text', *COUNT_COLS]
NAME_COLS = ['ISO', 'lang', 'country', 'country_in_text']
MIN_LEVELS = 3                                       # level_1-level_3 always; more when an index is deeper (GII: 3)


def tree_cols(n_levels: int) -> list[str]:
    return ['ISO', 'lang', 'order', *[f'level_{i}' for i in range(1, max(MIN_LEVELS, n_levels) + 1)], 'KPI',
            'indicator', 'box', 'label_code', *CHART]
# Columns of each table, in the order of the titles of its header code in the texts file (T1-T9; the order is fixed
# by the texts file), then the small chart (Y12) where the table has it. The page reads the titles from the texts file.
BOX_NAMES = ['accurate_timely', 'more_recent_data', 'check_figure', 'unused_figures', 'replace_estimates',
             'produce_data']
TABLE_FIELDS = {
    'T1': ['indicator', 'year_used', 'ref_years', 'ref_share', 'latest_year_at_source', 'international_source'],
    'T2': ['indicator', 'value_used', 'closest_figure', 'latest_figure', 'check_note', 'international_source'],
    'T3': ['indicator', 'latest_year_at_source', 'ref_years', 'ref_share', 'years_with_data', 'international_source'],
    'T4': ['indicator', 'value_used', 'closest_figure', 'years_with_data', 'international_source'],
    'T5': ['indicator', 'international_source'],
    'T6': ['indicator', 'year_used', 'ref_years', 'ref_share', 'latest_year_at_source'],
    'T7': ['indicator', 'pillar', 'year_used', 'comparison'],
    'T8': ['pillar', 'n_indicators', *BOX_NAMES],
    'T9': ['name', *BOX_NAMES],
}
CHART_TABLES = {'T1', 'T2', 'T3', 'T4', 'T5', 'T7'}
BOX_FIELDS = ['indicator', 'year_used', 'value_used', 'closest_figure', 'latest_figure', 'check_note',
              'latest_year_at_source', 'ref_years', 'ref_share', 'years_with_data', 'international_source']
TABLE_COLS = {'Box tables': ['ISO', 'lang', 'box', 'order', 'pillar', 'pillar_text', 'indicator', 'label_code', 'note',
                             *BOX_FIELDS[1:], *CHART],
              'Recent': ['ISO', 'lang', 'order', 'indicator', 'label_code', 'note', *TABLE_FIELDS['T6'][1:]],
              'Years': ['ISO', 'lang', 'order', 'indicator', 'label_code', *TABLE_FIELDS['T7'][1:], *CHART],
              'Pillars': ['ISO', 'lang', 'order', 'bold', *TABLE_FIELDS['T8']],
              'Compare': ['ISO', 'lang', 'order', 'kind', *TABLE_FIELDS['T9']]}
TABLE_CODE = {'Recent': 'T6', 'Years': 'T7', 'Pillars': 'T8', 'Compare': 'T9'}
PLACES = ['main', 'violet', 'body', 'meta', 'explanation', 'note_violet', 'note_grey']
SECTIONS = ['frame', 'conclusion', 'box1', 'box2', 'box3', 'box4', 'box5', 'box6', 'notice']
KINDS = ['country', 'group']
LABEL_CODES = ['ST1', 'ST2', 'RM1']


# ---------------------------------------------------------------------------
# 1. Texts: forms and filling
# ---------------------------------------------------------------------------
def ncls(n: int) -> str:
    return 'one' if n == 1 else 'two' if n == 2 else 'few' if 3 <= n <= 10 else 'many'


def _raw(code, lang):
    return at.texts()[code]['en_raw' if lang == 'en' else 'ar_raw'] or ''


def _strip(s):
    return re.sub('[ً-ْٰ]', '', s)


def _ar_class(f: str) -> str:
    t = _strip(f)
    if re.search(r'مؤشرين|مؤشران|فرعيين|فرعيان|قيمتيهما|هذان|التقديرين|سنتين|سنتان|الرقمين|الدرجتين', t):
        return 'two'
    if re.search(r'(?<!\S)[لب]?أحد(?!\S)|واحد', t):
        return 'one'
    if re.search(r'\{[nNk]\}\s*(سنة|مؤشرا)', t):
        return 'many'
    if re.search(r'\{[nNk]\}', t) or 'أرقام' in t:
        return 'few'
    return 'one'


_PREF = {'one': ['one', 'few', 'many', 'two'], 'two': ['two', 'few', 'many', 'one'],
         'few': ['few', 'many', 'two', 'one'], 'many': ['many', 'few', 'two', 'one']}


def text(code: str, lang: str, n: int | None = None, part: int = 0) -> str:
    """The wording of a code in a language: part 0 the text (1: its second line, a box line or a link), in the form
    for the count n (None: the main form)."""
    raw = _raw(code, lang)
    if lang == 'en':
        lines = raw.split('\n')
        if part >= len(lines):
            return ''
        line = re.sub(r'^Link under the (caption|explanation):\s*', '', lines[part])
        main = re.split(r'\s*(?:/\s*)?\[', line)[0].strip()
        if n == 1:
            rest = line + ('\n' + '\n'.join(x for x in lines[1:] if x.lstrip().startswith('[')) if part == 0 else '')
            m = re.search(r'\[singular:\s*[“"](.+?)[”"]\]', rest)
            if m and '…' not in m.group(1):
                return m.group(1).strip()
        return main
    raw = re.sub(r'/\s*\n', '/ ', raw)
    lines = raw.split('\n')
    if part >= len(lines):
        return ''
    line = re.sub(r'^الرابط تحت الشرح:\s*', '', lines[part].strip())
    line = re.sub(r'\[[^\]]*\]', '', line)
    forms = {}
    for f in (x.strip() for x in line.split('/')):
        if f:
            forms.setdefault(_ar_class(f), f)
    if not forms:
        return ''
    if n is None:
        return forms.get('few') or forms.get('many') or next(iter(forms.values()))
    return next(forms[c] for c in _PREF[ncls(n)] + list(forms) if c in forms)


def words(n: int) -> str:
    return at.words(n)


def fill(template: str, values: dict, lang: str) -> str:
    """Placeholders filled. int: words up to twenty (en) or figures (ar); str: as it is; None or '': the text is
    empty (a name without Arabic). A capital at the start."""
    if not template:
        return ''
    out = []
    for i, piece in enumerate(re.split(r'\{([^}]+)\}', template)):
        if i % 2 == 0:
            out.append(piece)
            continue
        v = values.get(piece)
        if v is None or (isinstance(v, str) and v == ''):
            return ''
        if isinstance(v, int) and not isinstance(v, bool):
            v = words(v) if lang == 'en' else str(v)
        out.append(str(v))
    s = ''.join(out).strip()
    return s[:1].upper() + s[1:] if s else s


def nfor(n: int, lang: str) -> str:
    return (('one indicator' if n == 1 else f'{words(n)} indicators') if lang == 'en'
            else NFOR_AR[ncls(n)].replace('{n}', str(n)))


def join(*parts: str) -> str:
    """Sentences of one cell: '. ' after a part without a full stop."""
    out = ''
    for p in (x for x in parts if x):
        out = p if not out else (out + (' ' if out.rstrip().endswith(('.', '؟', '!')) else '. ') + p)
    return out


def box_title(box: str, lang: str, part: int = 0) -> str:
    """Title of a box (part 1: the line under it). Fixed: the page's own; used by the checks and the guide."""
    if box == 'D' and part == 1:
        return text('X4', lang)
    return text(f'B{BOX_NO[box]}', lang, part=part)


def header_titles(code: str, lang: str, country_in_text: str, n: int | None = None) -> list[str]:
    """Column titles of a table (T1-T9) with {country} filled: the page's own; used by the checks and the guide."""
    out = []
    for h in text(code, lang).split(' | ')[:n]:
        if '{one column per box}' in h:
            out += [box_title(b, lang) for b in BOXES]
        else:
            out.append(fill(h, {'country': country_in_text}, lang))
    return out


def quoted(code: str, lang: str) -> list[str]:
    """The quoted words of a text (Y9: “Not found”, “Estimate”)."""
    return re.findall(r'“([^”]+)”' if lang == 'en' else r'«([^»]+)»', _raw(code, lang))


# ---------------------------------------------------------------------------
# 2. Numbers
# ---------------------------------------------------------------------------
def _num(v):
    try:
        return None if v is None or v is pd.NA or (isinstance(v, float) and pd.isna(v)) or v == '' else float(v)
    except (TypeError, ValueError):
        return None


def _year(v):
    x = _num(v)
    return None if x is None else int(round(x))


def fmt_index(v) -> str:
    """D10: two decimals at most."""
    x = _num(v)
    return DASH if x is None else f'{round(x, 2):.2f}'.rstrip('0').rstrip('.')


def fmt_source(v) -> str:
    """A source figure: two decimals at most, rounded half up (reference pages: 53.958 -> 53.96)."""
    x = _num(v)
    if x is None:
        return DASH
    return f'{Decimal(str(x)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP).normalize():f}'


def _decimals(x) -> int:
    s = fmt_source(x)
    return len(s.split('.')[1]) if '.' in s else 0


def fig_year(v, y) -> str:
    return DASH if _num(v) is None else f'{fmt_source(v)} ({_year(y)})'


# ---------------------------------------------------------------------------
# 3. The view of an edition
# ---------------------------------------------------------------------------
class View:
    def __init__(self, sheets: dict, *, index_key: str, edition):
        self.s = sheets
        self.key, self.edition = index_key, int(edition)
        self.nm = at.names()
        self.ind = sheets['Indicators'].set_index('KPI')
        self.cty = sheets['Countries'].set_index('ISO')
        cells = sheets['Cells']
        self.cells = cells[cells['page_category'].isin(BOXES)].copy()
        i = self.ind
        self.cells['label'] = self.cells['KPI'].map(i['indicator_label']).fillna('').astype(str).str.strip()
        self.cells['source_type'] = self.cells['KPI'].map(i['source_type']).fillna('')
        short = self.nm['index'].get(index_key, (None,))[0] or index_key.rsplit('_', 1)[0]
        pil = self.cells['KPI'].map(i['pillar'])
        self.flat = pil.isna().all() or (pil.astype(str).str.strip() == '').all()
        self.cells['pillar'] = pil.where(pil.notna() & (pil.astype(str).str.strip() != ''), short)
        self.cells['pillar_order'] = pd.to_numeric(self.cells['KPI'].map(i['pillar_order']), errors='coerce').fillna(0)
        self.cells['kpi_order'] = pd.to_numeric(self.cells['KPI'].map(i['kpi_order']), errors='coerce').fillna(0)
        ch = sheets['Chart']
        self.chart = {k: dict(zip(g['year'].astype(int), g['n_countries'].astype(int))) for k, g in ch.groupby('KPI')}
        self.groups = sheets['Group shares'].set_index('group_id')
        self.ed = sheets['Edition'].iloc[0]

    # names -------------------------------------------------------------------------------------------------------
    def country(self, iso, lang):
        en, ar = self.nm['country'].get(iso, (None, None))
        if lang == 'en':
            return ('the ' if iso in at.WITH_THE else '') + en
        return ar

    def index(self, lang, full=False):
        en, ar = self.nm['index_full' if full else 'index'].get(self.key, (None, None))
        if lang == 'en':
            return en or self.key.rsplit('_', 1)[0]
        return ar

    def base(self, iso, lang):
        return {'country': self.country(iso, lang), 'index': self.index(lang), 'edition': str(self.edition),
                'index full name': self.index(lang, full=True)}

    # pieces ------------------------------------------------------------------------------------------------------
    def chart_cells(self, kpi, box, year_used):
        c = {y: n for y, n in self.chart.get(kpi, {}).items() if y <= self.edition}
        if not c:
            return dict.fromkeys(CHART, '')
        dark = _year(year_used) if box in ('A', 'B') else None
        return {'chart_from': min(min(c), self.edition - 5), 'chart_to': self.edition,
                'chart_dark': dark if dark is not None else '', 'chart_line': self.edition - 4,
                'chart_bars': ', '.join(f'{y}:{n}' for y, n in sorted(c.items()))}

    @staticmethod
    def label_code(r):
        """The code of the violet label beside the name (ST1, ST2, RM1), or empty."""
        return LABEL.get(r['source_type'], '')

    def short_note(self, r, iso, lang):
        """X1 / X2 when the source has a short series."""
        if r['short_series'] != YES:
            return ''
        n = int(_num(r['years_at_source']) or 0)
        if n == 1:
            return fill(text('X2', lang), {'country': self.country(iso, lang),
                                           'year': str(_year(r['first_year_at_source']))}, lang)
        return fill(text('X1', lang, n), {'country': self.country(iso, lang), 'n': n,
                                          'first year': str(_year(r['first_year_at_source']))}, lang)

    def ref(self, kpi):
        i = self.ind.loc[kpi]
        ry = i['ref_years'] if isinstance(i['ref_years'], str) and i['ref_years'] else DASH
        rs = f"{int(i['ref_share'])}%" if _num(i['ref_share']) is not None else DASH
        return ry, rs

    def check_note(self, r, lang):
        # N1 (DQP Batch 10): the source repeats its latest figure since source_carried_since (box 3 rows only)
        since, ly = _year(r.get('source_carried_since')), _year(r['latest_year_at_source'])
        if since and ly and since < ly:
            return fill(text('N1', lang), {'year1': str(since), 'year2': str(ly)}, lang)
        iv, cv, lv = _num(r['index_value']), _num(r['closest_value_at_source']), _num(r['latest_value_at_source'])
        if iv is not None and cv is not None and _decimals(cv) < _decimals(fmt_index(iv)) \
                and round(iv, _decimals(cv)) == cv:
            return fill(text('N2', lang), {'value': fmt_source(cv)}, lang)
        if iv is not None and any(x not in (None, 0) and abs(iv - x) / abs(x) <= 0.05 for x in (cv, lv)):
            return text('N3', lang)
        return text('N4', lang)

    # page texts --------------------------------------------------------------------------------------------------
    def page_texts(self, iso, lang, conclusion):
        """The texts outside the tables that the rules choose or build: conclusion, F6 line, box 2 explanation,
        notes. The other texts are the web team's (fixed, or a template filled from Countries and Edition)."""
        rows = self.cells[self.cells['ISO'] == iso]
        out = []

        def add(section, place, codes, t):
            if t:
                out.append({'ISO': iso, 'lang': lang, 'order': len(out) + 1, 'section': section, 'place': place,
                            'codes': codes, 'text': t})
        b = self.base(iso, lang)
        n_box = {x: int((rows['page_category'] == x).sum()) for x in BOXES}
        for r in conclusion:
            if r['place'] == 'conclusion_title':                 # F2 "What this means for {country}": a template
                continue
            add('conclusion', {'conclusion_main': 'main', 'conclusion_violet': 'violet',
                               'conclusion_body': 'body'}[r['place']], r['codes'],
                r['english'] if lang == 'en' else r['arabic'])
        orgs = self.ind.loc[self.ind.index.isin(rows['KPI']), 'international_source'].dropna().astype(str).str.strip()
        orgs = orgs[orgs != '']
        srcs = ', '.join(orgs.value_counts().sort_index().sort_values(ascending=False, kind='stable').index)
        f6 = text('F6', lang).split(' | ')
        meta = f6[0] if srcs else re.sub(r'\s*\(\{sources\}\)', '', f6[0])
        date = self.ed['profile_date_text'] if lang == 'en' else None      # Arabic date form: reference inputs, Date
        add('frame', 'meta', 'F6', fill(meta, {**b, 'date': date, 'sources': srcs if lang == 'en' else None}, lang))
        # box 1
        a = n_box['A']
        box1 = rows[rows['page_category'] == 'A']
        for st, code in VIOLET['A']:
            k = int((box1['source_type'] == st).sum())
            if k:
                add('box1', 'note_violet', code, fill(text(code, lang, k), {**b, 'N': k, 'm': a, 'n': k}, lang))
        # boxes 2-6
        for box in ['B', 'C', 'F', 'D', 'G']:
            rs = rows[rows['page_category'] == box]
            n = len(rs)
            if not n:
                continue
            sec = SECTION_OF[box]
            if box == 'B':
                reasons = set(rs['b_reason'])
                if 'behind' in reasons:
                    e = fill(text('E2', lang), b, lang)
                    if 'common_old' in reasons:
                        add(sec, 'explanation', 'E2 E2b', join(e, text('E2b', lang)) if e else '')
                    else:
                        add(sec, 'explanation', 'E2', e)
                else:
                    add(sec, 'explanation', 'E2b', self.e2b_alone(lang))
            base_rows = rs[rs['b_reason'] == 'behind'] if box == 'B' else rs
            for st, code in VIOLET[box]:
                k = int((base_rows['source_type'] == st).sum())
                if k:
                    add(sec, 'note_violet', code, fill(text(code, lang, k), {**b, 'nfor': nfor(k, lang)}, lang))
            k = int((rs['source_type'] == 'published_score_only').sum())
            if k:
                add(sec, 'note_violet', 'SO1', fill(text('SO1', lang, k), {'nfor': nfor(k, lang)}, lang))
            ns = int((rs['KPI'].map(self.ind['kpi_no_series']) == YES).sum())
            if ns and box in ('C', 'G'):
                code = 'X6a' if box == 'C' else 'X6b'
                add(sec, 'note_grey', code, fill(text(code, lang, ns), {'nfor': nfor(ns, lang)}, lang))
            nr = int((rs['KPI'].map(self.ind['kpi_not_reconciled']) == YES).sum())
            if nr:
                add(sec, 'note_grey', 'X6c', fill(text('X6c', lang, nr), {'nfor': nfor(nr, lang)}, lang))
        return out

    def e2b_alone(self, lang):
        raw = _raw('E2b', lang)
        if lang == 'en':
            m = re.search(r'“(.+?)”', raw)
            return m.group(1) if m else ''
        forms = [x.strip() for x in re.sub(r'/\s*\n', '/ ', raw).split('/') if x.strip()]
        return forms[-1] if len(forms) > 1 else ''

    # countries ---------------------------------------------------------------------------------------------------
    def countries(self, iso, lang):
        """Names for the templates, and the counts: the boxes, {N}, F4 and S3."""
        rows = self.cells[self.cells['ISO'] == iso]
        later = int((rows['page_category'].isin(['A', 'B']) & (rows['later_at_source'] == YES)).sum())
        return [{**country_names(iso, lang), 'n_in_boxes': len(rows),
                 **{c: int((rows['page_category'] == b).sum()) for c, b in zip(COUNT_COLS[1:7], BOXES)},
                 'n_later_at_source': later}]

    # tree --------------------------------------------------------------------------------------------------------
    def tree(self, iso, lang):
        """The structure as on the simulator pages: one row per indicator of the country, in simulator order, with the
        names of the levels above it (level_1 the top; the index itself is not a level). Depths differ by index and
        by branch: a shorter branch leaves its deeper levels empty; a flat index has none. "{k} of {n}" of a level
        (S1b) is the count of the rows under it: n all, k those of box 1."""
        rows = self.cells[self.cells['ISO'] == iso].set_index('KPI')
        st = self.s['Structure']
        nodes = st[st['level'] != 'indicator']
        links = st[st['level'] == 'indicator']
        kids, leaves = {}, {}
        for _, n in nodes.iterrows():
            kids.setdefault(str(n['parent_structure_ID']), []).append(n)
        for _, l in links.iterrows():
            leaves.setdefault(str(l['parent_structure_ID']), []).append(str(l['ID']))
        out = []

        def leaf(kpi, path):
            if kpi not in rows.index:
                return
            r = rows.loc[kpi]
            r = r.iloc[0] if isinstance(r, pd.DataFrame) else r
            box = r['page_category']
            out.append({'ISO': iso, 'lang': lang, 'order': len(out) + 1,
                        **{f'level_{i}': (name if lang == 'en' else '') for i, name in enumerate(path, 1)},
                        'KPI': str(kpi), 'indicator': r['label'] if lang == 'en' else '', 'box': BOX_NO[box],
                        'label_code': self.label_code(r), **self.chart_cells(kpi, box, r['year_used'])})

        def walk(node_id, path):
            for n in kids.get(node_id, []):
                nid = str(n['ID'])
                walk(nid, path + [n['name']])
                for kpi in leaves.get(nid, []):
                    leaf(kpi, path + [n['name']])
        roots = [str(n['ID']) for _, n in nodes.iterrows() if not str(n['parent_structure_ID'] or '').strip()
                 or str(n['parent_structure_ID']) == 'nan']
        if roots:                                        # the node of the index is not shown: its children are the top
            walk(roots[0], [])
            for kpi in leaves.get(roots[0], []):
                leaf(kpi, [])
        else:                                            # no structure: the indicators, in publisher order
            for kpi in rows.sort_values(['pillar_order', 'kpi_order']).index:
                leaf(kpi, [])
        return out

    # box tables --------------------------------------------------------------------------------------------------
    def box_tables(self, iso, lang):
        rows = self.cells[self.cells['ISO'] == iso]
        out = []
        for box in ['B', 'C', 'F', 'D', 'G']:
            rs = rows[rows['page_category'] == box].sort_values(['pillar_order', 'kpi_order', 'label'])
            if rs.empty:
                continue
            for pil, g in rs.groupby('pillar', sort=False):
                p = int((rows['pillar'] == pil).sum())         # a flat index: the index is its one pillar
                head = fill(text('S2a', lang), {'pillar': pil if lang == 'en' else None, 'k': len(g), 'p': p}, lang)
                for _, r in g.iterrows():
                    ry, rsh = self.ref(r['KPI'])
                    note = self.short_note(r, iso, lang)
                    if box == 'B' and r['b_reason'] == 'common_old':
                        note = join(note, fill(text('Y11', lang), {'year': str(_year(self.ind.loc[r['KPI'], 'y1']))},
                                                 lang))
                    src = self.ind.loc[r['KPI'], 'international_source']
                    src = src if isinstance(src, str) and src.strip() else DASH
                    ly = _year(r['latest_year_at_source'])
                    cells = {
                        'B': [str(_year(r['year_used'])), ry, rsh, str(ly) if ly else DASH, src],
                        'C': [fmt_index(r['index_value']), fig_year(r['closest_value_at_source'], r['closest_year_at_source']),
                              fig_year(r['latest_value_at_source'], r['latest_year_at_source']), self.check_note(r, lang), src],
                        'F': [str(ly) if ly else DASH, ry, rsh, str(int(_num(r['years_at_source']) or 0)), src],
                        'D': [fmt_index(r['index_value']), fig_year(r['closest_value_at_source'], r['closest_year_at_source']),
                              str(int(_num(r['years_at_source']) or 0)), src],
                        'G': [src]}[box]
                    out.append({'ISO': iso, 'lang': lang, 'box': BOX_NO[box], 'order': len(out) + 1,
                                'pillar': pil if lang == 'en' else '', 'pillar_text': head,
                                'indicator': r['label'] if lang == 'en' else '', 'label_code': self.label_code(r),
                                'note': note, **dict(zip(TABLE_FIELDS[HEADER[box]][1:], cells)),
                                **self.chart_cells(r['KPI'], box, r['year_used'])})
        return out

    # recent ------------------------------------------------------------------------------------------------------
    def recent(self, iso, lang):
        rows = self.cells[self.cells['ISO'] == iso]
        rs = rows[rows['page_category'].isin(['A', 'B']) & (rows['later_at_source'] == YES)]
        if rs.empty:
            return []
        out = []
        for _, r in rs.sort_values(['pillar_order', 'kpi_order', 'label']).iterrows():
            ry, rsh = self.ref(r['KPI'])
            out.append({'ISO': iso, 'lang': lang, 'order': len(out) + 1,
                        'indicator': r['label'] if lang == 'en' else '', 'label_code': self.label_code(r),
                        'note': self.short_note(r, iso, lang), 'year_used': str(_year(r['year_used'])),
                        'ref_years': ry, 'ref_share': rsh,
                        'latest_year_at_source': str(_year(r['latest_year_at_source']))})   # the page adds S3a
        return out

    # year of the data --------------------------------------------------------------------------------------------
    def comparison(self, r, iso, lang):
        box = r['page_category']
        c = {'country': self.country(iso, lang)}
        ly = _year(r['latest_year_at_source'])
        if box == 'A':
            s = (fill(text('Y2', lang), {'year': str(ly)}, lang) if r['later_at_source'] == YES else text('Y1', lang))
        elif box == 'B':
            if r['b_reason'] == 'common_old':
                s = fill(text('Y11', lang), {'year': str(_year(self.ind.loc[r['KPI'], 'y1']))}, lang)
            else:
                n = int(_num(r['years_behind']) or 0)
                s = fill(text('Y4', lang, n), {'n': n}, lang)
            if r['later_at_source'] == YES and s:
                tail = text('Y2', lang).split('; ' if lang == 'en' else '؛', 1)
                if len(tail) > 1:
                    s += ('; ' if lang == 'en' else '؛ ') + fill(tail[1].strip(), {'year': str(ly)}, lang).lstrip()
        elif box == 'C':
            s = fill(text('Y5', lang), {**c, 'value': fmt_source(r['closest_value_at_source']),
                                         'year': str(_year(r['closest_year_at_source']))}, lang)
        elif box == 'F':
            s = fill(text('Y7', lang), {'year': str(ly)}, lang)
        elif box == 'D':
            n = int(_num(r['years_at_source']) or 0)
            if n == 0:
                q = re.search(r'\[or: “(.+?)”\]' if lang == 'en' else r'\[أو: «(.+?)»\]', _raw('Y6', lang))
                s = q.group(1) if q else ''
            else:
                t = text('Y6', lang, n)
                if lang == 'en' and n == 1:
                    t = t.replace('years of data', 'year of data')
                s = fill(t, {'year': str(ly), 'n': n}, lang)
        else:
            s = text('Y8', lang)
        # Y13 ("The source reports the same figure since {carried_since}") is not shown: the DQP (14 Dec 2026) found
        # that the Batch 9 definition of carried_since selects the wrong rows; the corrected one comes with Batch 10.
        return join(s, self.short_note(r, iso, lang))

    def years(self, iso, lang):
        rows = self.cells[self.cells['ISO'] == iso].copy()
        order = {b: i for i, b in enumerate(['B', 'C', 'F', 'D', 'G', 'A'])}
        rows['_b'] = rows['page_category'].map(order)
        rows['_p'] = rows['pillar'].astype(str).str.lower()
        rows['_l'] = rows['label'].str.lower()
        y9 = quoted('Y9', lang)
        out = []
        for _, r in rows.sort_values(['_b', '_p', '_l']).iterrows():
            box = r['page_category']
            yr = (str(_year(r['year_used'])) if box in ('A', 'B') else
                  {'C': y9[0] if y9 else '', 'D': y9[1] if len(y9) > 1 else ''}.get(box, DASH))
            out.append({'ISO': iso, 'lang': lang, 'order': len(out) + 1,
                        'indicator': r['label'] if lang == 'en' else '', 'label_code': self.label_code(r),
                        'pillar': r['pillar'] if lang == 'en' else '', 'year_used': yr,
                        'comparison': self.comparison(r, iso, lang), **self.chart_cells(r['KPI'], box, r['year_used'])})
        return out

    # pillars -----------------------------------------------------------------------------------------------------
    def pillars(self, iso, lang):
        rows = self.cells[self.cells['ISO'] == iso]
        rule, _, q = at._pillar_rule(rows)
        if not rule:
            return []
        named = {p for p, _, _ in q}
        out = []
        for pil, g in sorted(rows.groupby('pillar'), key=lambda x: str(x[0]).lower()):
            out.append({'ISO': iso, 'lang': lang, 'order': len(out) + 1,
                        'bold': YES if pil in named else '', 'pillar': pil if lang == 'en' else '',
                        'n_indicators': str(len(g)),
                        **{nm: str(int((g['page_category'] == b).sum())) for nm, b in zip(BOX_NAMES, BOXES)}})
        return out

    # compare -----------------------------------------------------------------------------------------------------
    def compare(self, iso, lang):
        rows = self.cells[self.cells['ISO'] == iso]
        N = len(rows)
        c = self.cty.loc[iso]
        out = []
        vals = []
        for b in BOXES:
            n, pct = int((rows['page_category'] == b).sum()), c[f'pct_{BOX_COL[b]}']
            pct = '' if _num(pct) is None else str(int(pct))
            vals.append(f'{pct} ({n} of {N})' if b == 'A' and lang == 'en' else
                        f'{pct} ({n} من {N})' if b == 'A' else f'{pct} ({n})' if n else pct)
        name = self.country(iso, lang)
        out.append({'ISO': iso, 'lang': lang, 'order': 1, 'kind': 'country',
                    'name': (name[:1].upper() + name[1:]) if name else '', **dict(zip(BOX_NAMES, vals))})
        for gid in (c['subregion'], 'ESCWA', 'WORLD'):
            if not isinstance(gid, str) or gid not in self.groups.index:
                continue
            g = self.groups.loc[gid]
            gname = self.nm['group'].get(gid, (gid, None))[0 if lang == 'en' else 1]
            out.append({'ISO': iso, 'lang': lang, 'order': len(out) + 1, 'kind': 'group',
                        'name': f'{gname} ({int(g["n_countries"])})' if gname else '',
                        **{nm: str(int(g[f'pct_{BOX_COL[b]}'])) for nm, b in zip(BOX_NAMES, BOXES)}})
        return out


def _frame(rows, cols):
    return pd.DataFrame(rows, columns=cols).fillna('')


def country_names(iso: str, lang: str) -> dict:
    """{country} as it starts a text (F1, the Compare row) and inside a sentence ("the Sudan"). Arabic: one form;
    empty while the reference inputs have no Arabic name."""
    en, ar = at.names()['country'].get(iso, (None, None))
    if lang == 'ar':
        return {'ISO': iso, 'lang': lang, 'country': ar or '', 'country_in_text': ar or ''}
    inner = ('the ' if iso in at.WITH_THE else '') + (en or '')
    return {'ISO': iso, 'lang': lang, 'country': inner[:1].upper() + inner[1:], 'country_in_text': inner}


def view_sheets(sheets: dict, *, index_key: str, edition) -> dict[str, pd.DataFrame]:
    """The sheets of the page of an audit edition, from the data sheets of audit_page (not written)."""
    v = View(sheets, index_key=index_key, edition=edition)
    isos = sheets['Countries'].loc[sheets['Countries']['in_edition'] == YES, 'ISO'].tolist()
    acc = {k: [] for k in ['Countries', 'Page texts', 'Tree', 'Box tables', 'Recent', 'Years', 'Pillars', 'Compare']}
    for iso in isos:
        concl = at.conclusion(iso, v.cells[v.cells['ISO'] == iso], index_key=index_key, edition=edition)
        for lang in LANGS:
            acc['Countries'] += v.countries(iso, lang)
            acc['Page texts'] += v.page_texts(iso, lang, concl)
            acc['Tree'] += v.tree(iso, lang)
            acc['Box tables'] += v.box_tables(iso, lang)
            acc['Recent'] += v.recent(iso, lang)
            acc['Years'] += v.years(iso, lang)
            acc['Pillars'] += v.pillars(iso, lang)
            acc['Compare'] += v.compare(iso, lang)
    depth = max((int(k[6:]) for r in acc['Tree'] for k in r if k.startswith('level_')), default=0)
    cols = {'Countries': COUNTRY_COLS, 'Page texts': TEXT_COLS, 'Tree': tree_cols(depth), **TABLE_COLS}
    return {k: _frame(r, cols[k]) for k, r in acc.items()}


def notice_countries(isos: list[str]) -> pd.DataFrame:
    """Countries of a score-only edition: the names of the title and heading templates (F1, F2)."""
    return _frame([country_names(iso, lang) for iso in isos for lang in LANGS], NAME_COLS)


def notice_texts(edition_row: pd.Series, isos: list[str]) -> pd.DataFrame:
    """Page texts of a score-only edition, written in full: main = SO2 (the bold headline); body = SO3 and the two
    paragraphs score_reason chooses, one paragraph per line. A text stays empty while a name in it has no Arabic."""
    nm = at.names()
    key = edition_row['index_key']
    out = []
    for iso in isos:
        for lang in LANGS:
            cty = country_names(iso, lang)['country_in_text'] or None
            short = nm['index'].get(key, (None, None))
            idx = (short[0] or key.rsplit('_', 1)[0]) if lang == 'en' else short[1]
            ed = str(edition_row['edition'])
            scale = edition_row['score_scale'] if lang == 'en' else edition_row.get('score_scale_ar')
            n_score, n_ind = _num(edition_row['n_score']), _num(edition_row['n_indicators'])
            b = {'country': cty, 'index': f'{idx} {ed}' if idx else None}      # {index} of SO2, SO3: "BTI 2026"
            so3 = fill(text('SO3', lang), {**b, 'n_score': int(n_score) if n_score is not None else None,
                                            'n_indicators': int(n_ind) if n_ind is not None else None,
                                            'score_scale': scale or None}, lang)
            pair = SO_PAIR.get(edition_row['score_reason'], ())
            paras = [so3] + [fill(text(c, lang), b, lang) for c in pair]
            body = '\n'.join(paras) if all(paras) else ''
            for place, codes, t in (('main', 'SO2', fill(text('SO2', lang), b, lang)),
                                    ('body', ' '.join(('SO3', *pair)), body)):
                if t:
                    out.append({'ISO': iso, 'lang': lang, 'order': len(out) + 1, 'section': 'notice',
                                'place': place, 'codes': codes, 'text': t})
    return _frame(out, TEXT_COLS)
