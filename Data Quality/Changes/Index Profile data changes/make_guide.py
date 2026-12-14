"""Developer guide of the Index Data Audit page: page_wiring.html (workbook cell -> page value).

The workbook Profile_Input_ISPAR_v2_<index>.xlsx (utils/audit_view.py) holds only what changes with the country, the
index or the figures. The guide shows, section by section, one example of each kind of row (English page) and the
page fragment it fills: an arrow from each cell that changes to its place; fixed texts drawn grey with their code;
templates of the texts file with only their values wired. It checks the English texts of the page as the web team
builds it (check_audit_page.as_shown) against the test case of 8 Dec (sheet Expected texts), else the reference page.

Example page: Lebanon, GII 2026 (default; all six boxes; reference page lebanon-gii.html of 30 Nov, no test case), or
any other with --iso, --case and --refpage zip, e.g. Somalia, EGDI 2024 (test case 1) -> page_wiring_egdi.html.
BTI 2026 for the score-only notice. A section the example page does not show keeps its title and why.
The same sections, arrows and open points are written to page_wiring.xlsx, a checklist.

Usage:  python make_guide.py [--audit <v2 workbook>] [--notice <v2 workbook of a score-only edition>] [--out <html>]
                             [--xlsx <checklist>] [--iso ISO --case ISO_INDEX_EDITION --refpage <html>|zip] [--title T]
"""
import argparse
import html
import io
import json
import re
import sys
import zipfile
from collections import Counter, defaultdict
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import column_index_from_string, get_column_letter

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))                     # Data Quality: utils.audit_view (texts file, forms)
from utils import audit_view as av  # noqa: E402
PKG = HERE / 'Index_Data_Audit latest update' / 'Platform package - Index Data Audit page (2026-12-08)'
TEXTS = PKG / '1 Texts and Arabic' / 'Index_Data_Audit_page_texts_for_the_platform_2026-12-08d.json'
REFIN = PKG / '1 Texts and Arabic' / 'Index_Data_Audit_page_reference_inputs_EN-AR_2026-12-08.xlsx'
CASES = PKG / '2 Page plan and tests' / 'Index_Data_Audit_page_test_cases_2026-12-08.xlsx'
REFPAGES = PKG / '2 Page plan and tests' / 'Index_Data_Audit_reference_pages_2026-12-08.zip'
ISPAR = Path('C:/Users/alfon/Desktop/UN/Data/Profile Input ISPAR')
DEV = HERE / 'Index_Data_Audit latest update' / 'IDAP_for_the_developer_2026-12-04b'
# The example page: set by --iso and --case (and --refpage when the page is not among the reference pages of 8 Dec).
ISO, CASE_PAGE, NOTICE_PAGE, NOTICE_ISO = 'LBN', 'LBN_GII_2026', 'SOM_BTI_2026', 'SOM'
REFPAGE = DEV / 'lebanon-gii.html'          # None: the page of the reference pages zip of 8 Dec
CHART_RULE = ('Y12: the rows of Chart with the KPI of the row (every country of the edition, counted by year_ref). '
              'One bar per year, from the first year (or the edition year minus five, if earlier) to the edition '
              'year; height = n_countries; the bar of the country\'s year_used dark when its box is 1 or 2; a dashed '
              'line at the edition year minus four; the first and last year under the axis; "year: count" on each '
              'bar. 120 x 26 px, no legend.')

BOXES = ['A', 'B', 'C', 'F', 'D', 'G']
BOX_CODE = dict(zip(BOXES, ['B1', 'B2', 'B3', 'B4', 'B5', 'B6']))
BOX_CLASS = dict(zip(BOXES, ['bx-a', 'bx-b', 'bx-c', 'bx-f', 'bx-d', 'bx-g']))
N_COL = dict(zip(BOXES, ['n_accurate_timely', 'n_more_recent_data', 'n_check_figure', 'n_unused_figures',
                         'n_replace_estimates', 'n_produce_data']))
PCT_COL = {k: v.replace('n_', 'pct_', 1) for k, v in N_COL.items()}
WORDS = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen '
         'seventeen eighteen nineteen twenty').split()
DASH = '—'
CHART_COLS = ['chart_from', 'chart_to', 'chart_dark', 'chart_line', 'chart_bars']
# References to the DQP data map of 8 Dec (Index_Data_Audit_page_data_map_2026-12-08e.xlsx): element ids D01-D24 of
# sheet Page elements, text codes of sheet Texts, field names of sheet Data sources. Not exhaustive: a wire without one
# carries a value the data map does not have (listed in the checklist, sheet "Not in the data map").
DM_PANEL = {'frame': 'F1, F6 · country_name; index_catalogue; release_date; source_organisations',
            'boxes': 'D01, D02, D03 · page_category; later_at_source', 'conclusion': 'C1-C10 · page_category',
            'box1': 'D04 · structure; page_category', 'box2': 'S2, D01 · page_category',
            'box3': 'S2, D01 · page_category', 'box4': 'S2, D01 · page_category', 'box5': 'S2, D01 · page_category',
            'box6': 'S2, D01 · page_category', 'recent': 'S3, D03 · later_at_source', 'years': 'S4, D18, D19',
            'pillars': 'D20', 'compare': 'D21 · groups_reference', 'notice': 'D22 · index_fields'}
DM_TABLE = {'T1': 'D05, D06, D07, D08, D09, D15, D16', 'T2': 'D05, D10, D11, D12, D13, D15, D16',
            'T3': 'D05, D09, D07, D08, D14, D15, D16', 'T4': 'D05, D10, D11, D14, D15, D16', 'T5': 'D05, D15, D16',
            'T6': 'D17', 'T7': 'D18', 'T8': 'D20', 'T9': 'D21'}
DM_TEXT_FIELDS = {'frame': 'release_date; source_organisations', 'conclusion': 'page_category; b_reason; source_type',
                  **{f'box{i}': 'source_type; kpi_no_series; kpi_not_reconciled' for i in range(1, 7)}}
DM_COL = {'country': '{country} · country_name',
          'country_in_text': '{country} · country_name; its form in a sentence is not in the data map',
          'index_full_name': '{index full name} · index_catalogue', 'index_name': '{index} · index_catalogue',
          'edition': '{edition} · index_catalogue', 'first_year_used': 'D19, Y10 · year_used',
          'last_year_used': 'D19, Y10 · year_used', 'n_later_at_source': 'D03, F4, S3 · later_at_source',
          'n_in_boxes': 'D01 {N} · page_category', 'page': 'D22 · index_fields', 'score_reason': 'D22 · index_fields',
          **{c: 'D01 · page_category' for c in ('n_accurate_timely', 'n_more_recent_data', 'n_check_figure',
                                                 'n_unused_figures', 'n_replace_estimates', 'n_produce_data')}}
# Values the workbook carries that the data map does not have, for the DQP (Nathalie, 14 Dec: list them, do not add).
NOT_IN_MAP = [
    ('Countries.country_in_text', 'The country inside a sentence and in the headers ("the Sudan"); the data map has '
     'country_name only ({country}). Open question 4.'),
    ('Tree.label_code, Box tables/Recent/Years.label_code', 'The code of the violet label (ST1, ST2, RM1), taken from '
     'source_type: the data map names the field, not the code.'),
    ('Tree.level_1, level_2, level_3, Tree.box', 'The tree as a table: one row per indicator with the names of the '
     'levels above it, and its box (from structure and page_category).'),
    ('Edition.score_scale', 'Carries the word "from" before the scale ("from 1 to 10 ..."): not in the texts file '
     '(open question 6).'),
    ('Edition.index_name_ar, Edition.score_scale_ar', 'Arabic of the index name and of the scale, from the reference '
     'inputs.'),
    ('Countries.n_* counts, Pillars, Compare, chart_*, ref_share (T1, T3), Edition.first_year_used and '
     'last_year_used', 'Computed by the page in the data map (D01, D03, D08, D16, D19, D20, D21); the workbook gives '
     'them computed. To confirm: keep them in the workbook, or leave them to the page.'),
    ('Page texts.text (conclusion, notes, score-only notice), Years.c4, Box tables.note', 'Texts the data map has the '
     'page build (C, ST, RM, SO, X, Y, N codes; D22 for the notice); the workbook gives them written in full, from the '
     'texts file by code.'),
]


# ---------------------------------------------------------------------------
# 1. Inputs
# ---------------------------------------------------------------------------
def blank(v):
    return v is None or (isinstance(v, str) and v.strip() == '')


def num(v):
    try:
        return None if blank(v) else float(v)
    except (TypeError, ValueError):
        return None


def year(v):
    x = num(v)
    return None if x is None else int(round(x))


class Book:
    """A workbook: per sheet, column letters by header and records with their Excel row number (_r)."""

    def __init__(self, path):
        self.path = Path(path)
        wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
        self.s = {}
        for ws in wb.worksheets:
            rows = list(ws.iter_rows(values_only=True))
            hdr = list(rows[0]) if rows else []
            cols = {h: get_column_letter(i + 1) for i, h in enumerate(hdr) if h is not None}
            recs = [dict(zip(hdr, r), _r=i + 2) for i, r in enumerate(rows[1:]) if any(not blank(x) for x in r)]
            self.s[ws.title] = (cols, recs)

    def rows(self, sheet, **eq):
        return [r for r in self.s[sheet][1] if all(str(r.get(k)) == str(v) for k, v in eq.items())]

    def one(self, sheet, **eq):
        rs = self.rows(sheet, **eq)
        assert len(rs) == 1, (sheet, eq, len(rs))
        return rs[0]

    def letter(self, sheet, col):
        return self.s[sheet][0][col]


def texts():
    rows = json.load(open(TEXTS, encoding='utf-8'))
    out = {}
    for r in rows:
        e = r['english']
        main = e.split('\n')[0].split(' // ')[0].strip()
        m = re.search(r'\[singular: “(.+?)”\]', e)
        out[r['code']] = {'main': main, 'one': m.group(1) if m and '…' not in m.group(1) else None, 'all': e,
                          'when': r['when_shown_and_placeholders']}
    return out


def reference_inputs():
    wb = openpyxl.load_workbook(REFIN, read_only=True, data_only=True)
    sheet = lambda n: [r for r in wb[n].iter_rows(values_only=True)][1:]
    return {'country': {r[0]: r[1] for r in sheet('Countries') if r[0]},
            'index': {r[0]: (r[1], r[2]) for r in sheet('Indices') if r[0]},
            'group': {r[0]: r[1] for r in sheet('Groups') if r[0]}}


def expected_texts(page):
    ws = openpyxl.load_workbook(CASES, read_only=True, data_only=True)['Expected texts']
    return [(r[2], str(r[3]), str(r[4])) for r in ws.iter_rows(values_only=True) if r[1] == page]


def reference_page_lines(page):
    t = (Path(REFPAGE).read_text(encoding='utf-8') if REFPAGE
         else zipfile.ZipFile(REFPAGES).read(f'reference_pages/{page}.html').decode('utf-8'))
    t = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', t, flags=re.S)
    t = re.sub(r'</tr>|</h\d>|</p>|</li>|<br\s*/?>', '\n', t)
    t = re.sub(r'</t[dh]>', ' | ', t)
    t = re.sub(r'<[^>]+>', ' ', t)
    return [re.sub(r'\s+', ' ', html.unescape(x)).strip() for x in t.splitlines() if x.strip()]


# ---------------------------------------------------------------------------
# 2. Formatting (data map, sheets Placeholders and Page elements)
# ---------------------------------------------------------------------------
def words(n, cap=False):
    s = WORDS[n] if 0 <= n <= 20 else str(n)
    return s[0].upper() + s[1:] if cap else s


def half_up(x):
    return int(Decimal(str(x)).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def fmt_index(v):
    """D10: two decimals at most."""
    x = num(v)
    return DASH if x is None else f'{round(x, 2):.2f}'.rstrip('0').rstrip('.')


def fmt_source(v):
    """A source figure: two decimals at most, rounded half up, no trailing zeros (reference pages: 53.958 -> 53.96)."""
    x = num(v)
    if x is None:
        return DASH
    d = Decimal(str(x)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP).normalize()
    return f'{d:f}'


def fmt_cell(v):
    """A cell as Excel shows it (shortened for the snippet)."""
    if blank(v):
        return ''
    if isinstance(v, float):
        s = str(int(v)) if v == int(v) else repr(v)
    else:
        s = str(v)
    return s


def esc(s):
    return html.escape(str(s), quote=True)


def dec_places(x):
    s = fmt_source(x)
    return len(s.split('.')[1]) if '.' in s else 0


# ---------------------------------------------------------------------------
# 3. Panels: wires, workbook snippets, page fragments, wiring lists
# ---------------------------------------------------------------------------
KIND_LABEL = {'copy': 'Copied', 'calc': 'Worked out', 'lookup': 'Looked up', 'missing': 'No data yet'}


class Panel:
    def __init__(self, book, pid, num, title, codes, intro):
        self.book, self.pid, self.num, self.title, self.codes, self.intro = book, pid, num, title, codes, intro
        self.wires, self.ctx, self.page = [], defaultdict(lambda: {'rows': set(), 'cols': []}), ''
        self.subtitles = {}
        self.shown_codes = []            # text codes on the page fragment, in order (filled by Guide.build)
        self.cache = {}                  # (sheet, column) -> its arrow, made once per section
        self.dm = ''                     # data map reference of the section (Nathalie's data map of 8 Dec, 08e)
        self.short = re.sub(r'^Section |"', '', title)

    def show(self, sheet, rows=(), cols=(), subtitle=None):
        c = self.ctx[sheet]
        c['rows'] |= {r['_r'] if isinstance(r, dict) else r for r in rows}
        c['cols'] += [x for x in cols if x not in c['cols']]
        if subtitle:
            self.subtitles[sheet] = subtitle

    def wire(self, kind, cells, rule, zipped=False, one=False, dm=None):
        """cells: (sheet, record or 1 for the header, column). one: a single arrow, from the first cell to the first
        place (a table row: its cells go to the columns in order)."""
        cs = []
        for sheet, rec, col in cells:
            row = 1 if rec == 1 else rec['_r']
            val = col if row == 1 else (rec.get(col) if isinstance(rec, dict) else '')
            cs.append((sheet, row, col, val))
            self.show(sheet, [row] if row != 1 else [], [col])
        w = {'n': len(self.wires) + 1, 'kind': kind, 'cells': cs, 'rule': rule, 'dsts': [], 'zip': zipped, 'one': one,
             'dm': self.dm if dm is None else dm}
        self.wires.append(w)
        return w

    def v(self, w, text, raw=False, cls='v'):
        if w is None:                    # wired in an earlier section
            return text if raw else esc(text)
        i = f"{w['n']}.{len(w['dsts'])}"
        w['dsts'].append(i)
        if 'shown' not in w:             # what the page shows, for the checklist
            w['shown'] = ('(small chart)' if raw and '<svg' in text else
                          html.unescape(re.sub(r'<[^>]+>', '', text)) if raw else str(text))
        body = text if raw else esc(text)
        return f'<span class="{cls} k-{w["kind"]}" data-dst="{i}">{body}<b class="bd">{w["n"]}</b></span>'

    def addr(self, sheet, row, col):
        return f'{sheet}!{self.book.letter(sheet, col)}{row}'

    # -- rendering ------------------------------------------------------------
    def snippet(self, sheet):
        c = self.ctx[sheet]
        marks = defaultdict(list)
        for w in self.wires:
            for s, row, col, _ in w['cells']:
                if s == sheet:
                    marks[(row, col)].append(w)
        cols = sorted(set(c['cols']), key=lambda x: column_index_from_string(self.book.letter(sheet, x)))
        rows = sorted(c['rows'] - {1})
        recs = {r['_r']: r for r in self.book.s[sheet][1]}
        letters = [self.book.letter(sheet, x) for x in cols]
        head, prev = ['<th class="corner"></th>'], None
        for L in letters:
            i = column_index_from_string(L)
            if prev is not None and i != prev + 1:
                head.append('<th class="gap">…</th>')
            head.append(f'<th>{L}</th>')
            prev = i

        def line(rnum, values):
            cells, prev = [f'<th>{rnum}</th>'], None
            for col, L in zip(cols, letters):
                i = column_index_from_string(L)
                if prev is not None and i != prev + 1:
                    cells.append('<td class="gap"></td>')
                prev = i
                val = values(col)
                ws = marks.get((rnum, col), [])
                shown = val if len(val) <= 46 else val[:44] + '…'
                cls = ('hdr ' if rnum == 1 else '') + ('empty ' if val == '' and rnum != 1 else '')
                if ws:
                    badges = ''.join(f'<b class="bd bd-{w["kind"]}">{w["n"]}</b>' for w in ws)
                    cells.append(f'<td class="{cls}src" title="{esc(val)}" data-cell="{esc(self.addr(sheet, rnum, col))}" '
                                 f'data-w="{" ".join(str(w["n"]) for w in ws)}">{badges}{esc(shown) or "empty"}</td>')
                else:
                    cells.append(f'<td class="{cls.strip()}" title="{esc(val)}">{esc(shown)}</td>')
            return '<tr>' + ''.join(cells) + '</tr>'

        gap = '<tr class="gaprow"><th>…</th>' + '<td></td>' * (len(head) - 1) + '</tr>'
        body = [line(1, lambda col: col)]
        last = 1
        for r in rows:
            if r != last + 1:
                body.append(gap)
            body.append(line(r, lambda col, r=r: fmt_cell(recs[r].get(col))))
            last = r
        title = sheet + (f' ({self.subtitles[sheet]})' if sheet in self.subtitles else '')
        return (f'<div class="xl"><div class="xl-tab"><span class="xl-ico">▦</span>{esc(title)}</div><div class="xl-scroll">'
                f'<table class="xl-grid"><tr>{"".join(head)}</tr>{"".join(body)}</table></div></div>')

    def html(self):
        if not self.wires:               # a section the example page does not show: its title and why
            return (f'<section class="panel panel-empty" id="{self.pid}">\n<header class="ph-head"><span class="pnum">'
                    f'{self.num:02d}</span><div><h2>{esc(self.title)}</h2><p class="ids">Sheets: {esc(self.codes)}'
                    f'</p></div></header>\n<p class="intro">{self.intro}</p>\n</section>')
        sheets = ''.join(self.snippet(s) for s in self.ctx)
        rows = []
        for w in self.wires:
            cells = '<br>'.join(f'<span class="colname">{esc(s)}.{esc(c)}</span> <span class="ex-addr">'
                                + ('every row' if r == 1 else esc(self.addr(s, r, c))) + '</span>'
                                for s, r, c, _ in w['cells'])
            short = lambda t: t if len(t) <= 120 else t[:117] + '…'
            vals = '<br>'.join(esc('' if r == 1 else short(fmt_cell(v))) for s, r, c, v in w['cells'])
            rows.append(f'<tr data-w="{w["n"]}"><td><span class="bd bd-{w["kind"]}">{w["n"]}</span></td><td class="mono">{cells}</td>'
                        f'<td>{vals}</td><td><span class="kind k-{w["kind"]}">{KIND_LABEL[w["kind"]]}</span></td>'
                        f'<td class="mono dm">{esc(w["dm"]) or "<span class=nodm>not in the data map</span>"}</td><td>{w["rule"]}</td></tr>')
        # a value repeated in a section (the country name in every sentence) keeps its number everywhere; arrows are
        # drawn to its first two places only, so the board stays readable
        data = [{'n': w['n'], 'src': [self.addr(s, r, c) for s, r, c, _ in w['cells']][:1 if w['one'] else None],
                 'dst': w['dsts'][:1] if w['one'] else w['dsts'] if w['zip'] else w['dsts'][:2], 'kind': w['kind'],
                 'zip': w['zip'] and not w['one']}
                for w in self.wires if w['dsts']]
        return (f'<section class="panel" id="{self.pid}">\n<header class="ph-head"><span class="pnum">{self.num:02d}</span><div>'
                f'<h2>{esc(self.title)}</h2><p class="ids">Sheets: {esc(self.codes)}</p></div></header>\n'
                f'<p class="intro">{self.intro}</p>\n<div class="board"><svg class="wires" aria-hidden="true"></svg>\n'
                f'<div class="side xl-side"><div class="side-lbl">Workbook</div>{sheets}</div>\n'
                f'<div class="side pg-side"><div class="side-lbl">Page</div><div class="pg">{self.page}</div></div></div>\n'
                f'<details class="wl" open><summary>Wiring list</summary><div class="tbl-wrap"><table class="wtab"><tr><th>#</th>'
                f'<th>Sheet.column <span class="ex-addr">cell in this example</span></th><th>Value in this example</th>'
                f'<th>Kind</th><th>Data map</th><th>Rule</th></tr>{"".join(rows)}</table></div></details>\n'
                f'<script type="application/json" class="wdata">{json.dumps(data)}</script>\n</section>')


def code(c):
    return f'<span class="tcode" title="Text code in the texts file">{esc(c)}</span>'


def fill(panel, template, parts):
    """Template with {placeholders}; parts: name -> (wire or None, text). Returns (html, plain)."""
    out, plain = [], []
    for i, piece in enumerate(re.split(r'\{([^}]+)\}', template)):
        if i % 2 == 0:
            out.append(esc(piece))
            plain.append(piece)
        else:
            w, txt = parts[piece]
            out.append(panel.v(w, txt) if w is not None else esc(txt))
            plain.append(txt)
    return ''.join(out), ''.join(plain)


# ---------------------------------------------------------------------------
# 4. The guide
# ---------------------------------------------------------------------------
class Guide:
    """The page section by section: one example of each kind of row of its sheet (English page), the page fragment it
    fills, and an arrow from each cell that changes to its place. Fixed texts are drawn grey with their code."""

    def __init__(self, audit: Path, notice: Path):
        self.b, self.nb = Book(audit), Book(notice)
        self.panels, self.checks = [], []
        self.ed = self.b.one('Edition')
        self.cty = self.b.one('Countries', ISO=ISO, lang='en')
        self.country = str(self.cty['country'])
        self.title = f"{self.country} · {self.ed['index_full_name']} {self.ed['edition']}"
        self.n = {k: int(num(self.cty[N_COL[k]]) or 0) for k in BOXES}
        self.N = int(num(self.cty['n_in_boxes']) or 0)

    # -- rows ---------------------------------------------------------------------------------------------------------
    def rows(self, sheet, book=None, iso=None, **eq):
        b = book or self.b
        if sheet not in b.s:
            return []
        rs = b.rows(sheet, ISO=iso or ISO, lang='en', **eq)
        return sorted(rs, key=lambda r: int(num(r.get('order')) or 0))

    def texts(self, section=None):
        return self.rows('Page texts', **({'section': section} if section else {}))

    # -- pieces -------------------------------------------------------------------------------------------------------
    @staticmethod
    def fixed(code_, text_):
        """A fixed text: the page's own, from the texts file."""
        return f'<span class="fx" title="Fixed text: texts file, code {esc(code_)}">{esc(text_)}</span> {code(code_)}'

    @staticmethod
    def once(p, sheet, rec, col, rule):
        """The arrow of one cell, made once per section (a value used in several places keeps its number)."""
        if (sheet, col) not in p.cache:
            p.cache[(sheet, col)] = p.wire('copy', [(sheet, rec, col)], rule, dm=DM_COL.get(col, p.dm))
        return p.cache[(sheet, col)]

    def cw(self, p, col, rule=None):
        return self.once(p, 'Countries', self.cty, col, rule or f'{col}: fills its placeholder in the templates.')

    def ew(self, p, col, rule=None):
        return self.once(p, 'Edition', self.ed, col, rule or f'{col}: fills its placeholder in the templates.')

    def tmpl(self, p, code_, parts, n=None, part=0, cls=''):
        """A template of the texts file, its placeholders wired: parts name -> (wire, text)."""
        t = av.text(code_, 'en', n, part)
        h, _ = fill(p, t, parts)
        return f'<span class="tp {cls}" title="Template: texts file, code {esc(code_)}">{h}</span> {code(code_)}'

    def country_parts(self, p, start=False):
        col = 'country' if start else 'country_in_text'
        return {'country': (self.cw(p, col), str(self.cty[col]))}

    def text_rows(self, p, rows):
        """Rows of Page texts, written in full by the workbook: one arrow, styled by place."""
        rows = [r for r in rows if not blank(r.get('text'))]
        if not rows:
            return []
        codes = ' '.join(dict.fromkeys(c for r in rows for c in str(r.get('codes') or '').split()))
        w = p.wire('copy', [('Page texts', r, 'text') for r in rows], 'Page texts.text: the rows of the section, in '
                   'order (column place says where). Show each as it is.', zipped=True,
                   dm=f'{codes} (Texts)' + (' · ' + DM_TEXT_FIELDS.get(p.pid, '') if DM_TEXT_FIELDS.get(p.pid) else ''))
        p.show('Page texts', rows, ['ISO', 'lang', 'order', 'section', 'place', 'codes', 'text'],
               subtitle=f'rows of {ISO}, en')
        cls = {'main': 'hl', 'violet': 'violet', 'note_violet': 'violet', 'note_grey': 'grey', 'explanation': 'ex',
               'meta': 'pg-meta'}
        return [f'<p class="{cls.get(r["place"], "")}">{p.v(w, str(r["text"]))} {code_tags(r["codes"])}</p>'
                for r in rows]

    @staticmethod
    def svg(r):
        """Y12 drawn from the chart cells of a row."""
        if blank(r.get('chart_bars')):
            return DASH
        lo, hi = int(num(r['chart_from'])), int(num(r['chart_to']))
        dark, line = year(r.get('chart_dark')), int(num(r['chart_line']))
        bars = dict((int(y), int(n)) for y, n in (b.split(':') for b in str(r['chart_bars']).split(', ')))
        top, W, H = max(bars.values()), 120, 26
        bw = W / (hi - lo + 1)
        rects = ''.join(f'<rect x="{(y - lo) * bw:.1f}" y="{H - max(H * n / top, 1.5):.1f}" width="{max(bw - 1, 1):.1f}" '
                        f'height="{max(H * n / top, 1.5):.1f}" fill="{"#1d2b3a" if y == dark else "#9aa3b2"}">'
                        f'<title>{y}: {n}</title></rect>' for y, n in sorted(bars.items()) if lo <= y <= hi)
        x = (line - lo + 0.5) * bw
        return (f'<svg class="y12" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{rects}<line x1="{x:.1f}" x2="{x:.1f}" '
                f'y1="0" y2="{H}" stroke="#b5652a" stroke-dasharray="3 2"/></svg>'
                f'<span class="ylab"><span>{lo}</span><span>{hi}</span></span>')

    def chart_wire(self, p, sheet, r):
        if r is None or blank(r.get('chart_bars')):
            return None
        return p.wire('copy', [(sheet, r, c) for c in ('chart_from', 'chart_to', 'chart_dark', 'chart_line', 'chart_bars')],
                      'Small chart (Y12): one bar per year from chart_from to chart_to, heights from chart_bars '
                      '("year:countries"), the bar of chart_dark dark, a dashed line at chart_line.', one=True,
                      dm='D16 · year_ref')

    def label_wire(self, p, sheet, r):
        if blank(r.get('label_code')):
            return None
        return p.wire('lookup', [(sheet, r, 'label_code')], 'label_code: the code of the violet label beside the name; '
                      'show its text from the texts file (ST1, ST2, RM1).', dm='ST1, ST2, RM1 · source_type')

    def table(self, p, sheet, rows, header_code, n_head=None, note=''):
        """A table: the header from the texts file (fixed; {country} filled), then the example rows, one arrow per
        column. rows: the example rows (one of each kind)."""
        heads = av.text(header_code, 'en').split(' | ')[:n_head]
        hs = []
        for h in heads:
            if '{one column per box}' in h:
                hs += [f'<span class="fx">{esc(av.box_title(b, "en"))}</span>' for b in BOXES]
            elif '{country}' in h:
                hs.append(f'<span class="tp">{fill(p, h, self.country_parts(p))[0]}</span>')
            else:
                hs.append(f'<span class="fx">{esc(h)}</span>')
        chart = 'chart_bars' in self.b.s[sheet][0]
        if chart:
            hs.append(f'<span class="fx">{esc(av.text("Y12", "en"))}</span>')
        cols = av.TABLE_FIELDS[header_code]
        titles = [html.unescape(re.sub('<[^>]+>', '', re.sub(r'<b class="bd">\d+</b>', '', h))) for h in hs]
        p.show(sheet, rows, ['ISO', 'lang', 'order'] + (['kind'] if 'kind' in self.b.s[sheet][0] else []),
               subtitle=f'rows of {ISO}, en')
        trs, last = [], None
        for r in rows:
            if not blank(r.get('pillar_text')) and r.get('pillar') != last:     # Box tables: a pillar starts
                wp = p.wire('copy', [(sheet, r, 'pillar_text')], 'pillar_text: a header row across the table where '
                            'the pillar changes (S2a, written in full).', dm='S2a · structure; page_category')
                trs.append(f'<tr class="ph"><td colspan="{len(hs)}">{p.v(wp, str(r["pillar_text"]))}</td></tr>')
            last = r.get('pillar')
            wl = self.label_wire(p, sheet, r)
            src = [c for c in cols if not blank(r.get(c))] + (['note'] if not blank(r.get('note')) else [])
            src += [c for c in CHART_COLS if chart and not blank(r.get(c))]
            w = p.wire('copy', [(sheet, r, c) for c in src],
                       'A row: ' + ', '.join(cols) + ' fill the columns in this order ('
                       + '; '.join(f'{c} = "{t}"' for c, t in zip(cols, titles)) + ')'
                       + ('; note under the name' if 'note' in src else '')
                       + ('; chart_from, chart_to, chart_dark, chart_line, chart_bars the small chart (Y12): one bar '
                          'per year, heights from chart_bars ("year:countries"), the bar of chart_dark dark, a dashed '
                          'line at chart_line' if chart else '') + '. Every row the same way.', one=True,
                       dm=DM_TABLE.get(header_code, p.dm))
            tds = []
            for c in cols:
                v = '' if blank(r.get(c)) else p.v(w, str(r[c]))
                if c == cols[0]:
                    if wl:
                        v += f' <span class="stl">{p.v(wl, av.text(str(r["label_code"]), "en"))}</span>'
                    if not blank(r.get('note')):
                        v += f'<span class="subnote">{p.v(w, str(r["note"]))}</span>'
                if sheet == 'Recent' and c == 'latest_year_at_source':
                    v += ' ' + self.fixed('S3a', av.text('S3a', 'en'))
                tds.append(f'<td{" style=font-weight:700" if r.get("bold") == "yes" else ""}>{v}</td>')
            if chart:
                tds.append(f'<td>{p.v(w, self.svg(r), raw=True) if not blank(r.get("chart_bars")) else DASH}</td>')
            trs.append('<tr>' + ''.join(tds) + '</tr>')
        tag = code(header_code) + (' ' + code('Y12') if chart else '')
        return (f'<div class="tbl-wrap"><table class="pg-tbl"><tr>{"".join(f"<th>{h}</th>" for h in hs)}</tr>'
                f'{"".join(trs)}</table></div><p class="subnote">Headers: {tag}. {esc(note)}</p>')

    def panel(self, pid, title, sheets, intro):
        p = Panel(self.b, pid, len(self.panels) + 1, title, sheets, intro)
        p.dm = DM_PANEL.get(pid, '')
        self.panels.append(p)
        return p

    def empty(self, pid, title, sheets, what):
        p = self.panel(pid, title, sheets, f'Not on the page of {self.country}: {what}, so the page does not show it. '
                       'The other guide shows its wiring.')
        p.page = ''

    # -- sections -----------------------------------------------------------------------------------------------------
    def frame(self):
        p = self.panel('frame', 'Page frame: title, meta line, button, dated paragraph', 'Countries, Edition, Page texts',
                       'The title is template F1. The meta line (F6) is written in full in Page texts; its link, the '
                       'button, the selector note and the foot are fixed.')
        title = self.tmpl(p, 'F1', {**self.country_parts(p, start=True),
                                    'index full name': (self.ew(p, 'index_full_name'), str(self.ed['index_full_name'])),
                                    'edition': (self.ew(p, 'edition'), str(self.ed['edition']))})
        f6 = av.text('F6', 'en').split(' | ')
        meta = self.text_rows(p, self.texts('frame'))
        p.page = (f'<h3 class="pg-title">{title}</h3><p class="pg-meta">{self.fixed("X7", av.text("X7", "en"))}</p>'
                  + ''.join(meta) + f'<p class="pg-meta"><u>{self.fixed("F6", f6[1] if len(f6) > 1 else "")}</u></p>'
                  f'<p class="pg-meta"><b>⬇ {self.fixed("F5", av.text("F5", "en"))}</b></p>'
                  f'<p class="pg-meta"><i>{self.fixed("F7", av.text("F7", "en"))}</i></p>')

    def boxes(self):
        p = self.panel('boxes', 'The six boxes', 'Countries',
                       'Titles and lines are fixed (B1-B6; X4 under box 5). Each count is a column of Countries; a box '
                       'is coloured when its count is above 0. Box 1 shows "of" n_in_boxes. F4 shows when '
                       'n_later_at_source is above 0.')
        cards = []
        w = p.wire('copy', [('Countries', self.cty, c) for c in N_COL.values()],
                   'n_accurate_timely to n_produce_data: the counts of the six boxes, in box order; a box is coloured '
                   'when its count is above 0.', zipped=True, dm='D01, D02 · page_category')
        wN = p.wire('copy', [('Countries', self.cty, 'n_in_boxes')], 'n_in_boxes: "of {N}" under box 1.',
                    dm='D01 {N} · page_category')
        counts = {k: p.v(w, str(self.n[k])) for k in BOXES}        # the places of the arrows, in box order
        for i, k in enumerate(BOXES, 1):
            of = f' <small>of {p.v(wN, str(self.N))}</small>' if k == 'A' else ''
            cards.append(f'<div class="box {BOX_CLASS[k] if self.n[k] else ""}">'
                         f'<div class="bt">{self.fixed(BOX_CODE[k], av.box_title(k, "en"))}</div>'
                         f'<div class="bn">{counts[k]}{of}</div>'
                         f'<div class="bl fxl">{esc(av.box_title(k, "en", part=1))}</div></div>')
        later = int(num(self.cty['n_later_at_source']) or 0)
        f4 = (self.tmpl(p, 'F4', {'n': (self.cw(p, 'n_later_at_source', rule='n_later_at_source: {n} of F4 and S3; '
                                                 '0: neither is shown.'), str(later))}) if later else '')
        p.page = (f'<div class="pg-boxes">{"".join(cards)}</div><p class="pg-meta">{self.fixed("F3", av.text("F3", "en"))}'
                  f'</p>' + (f'<p class="pg-meta">{f4}</p>' if f4 else ''))

    def conclusion(self):
        p = self.panel('conclusion', f'Conclusion: "What this means for {self.country}"', 'Countries, Page texts',
                       'The heading is template F2. The rest is written in full: main sentence (bold), violet '
                       'sentences, then the body as one paragraph.')
        head = self.tmpl(p, 'F2', self.country_parts(p))
        p.page = (f'<div class="pg-concl"><div class="lbl">{head}</div>'
                  + ''.join(self.text_rows(p, self.texts('conclusion'))) + '</div>')

    def tree(self):
        p = self.panel('box1', 'Section "Accurate and timely data" and its structure tree', 'Countries, Page texts, Tree',
                       'The tree is one row per indicator, in simulator order, with the names of the levels above it '
                       'in level_1, level_2 ... (depths differ by index and by branch: a shorter branch leaves the '
                       'deeper levels empty; a flat index has none). Going down the rows, draw a level where its name '
                       'differs from the row above, then the indicator under it. A level shows S1b, counted by the '
                       'page: {n} = the rows under it, {k} = those with box 1. An indicator shows ✓ in box 1, else the '
                       'title of its box. Shown here: two rows.')
        t = self.rows('Tree')
        levels = [c for c in self.b.s['Tree'][0] if str(c).startswith('level_')]
        names = lambda r: [str(r[c]) for c in levels if not blank(r.get(c))]
        first = next((r for r in t if str(r['box']) != '1' and not blank(r.get('label_code'))), None) \
            or next((r for r in t if str(r['box']) != '1'), None) or t[0]
        i0 = t.index(first)
        # the second row: same top level, another branch below it (shows a level drawn once), else the next row
        second = next((r for r in t[i0 + 1:] if names(r)[:1] == names(first)[:1] and names(r) != names(first)), None) \
            or (t[i0 + 1] if i0 + 1 < len(t) else None)
        ex = [first] + ([second] if second else [])
        counts = defaultdict(lambda: [0, 0])          # S1b per level: rows under it, and those in box 1
        for r in t:
            nm = names(r)
            for i in range(1, len(nm) + 1):
                counts[tuple(nm[:i])][0] += 1
                counts[tuple(nm[:i])][1] += str(r['box']) == '1'
        wn = p.wire('copy', [('Tree', r, c) for r in ex for c in levels + ['indicator'] if not blank(r.get(c))],
                    'level_1, level_2 ... and indicator: the path of the row, top down; a level is drawn where its '
                    'name differs from the row above. Every row the same way.', one=True,
                    dm='D04 · structure; indicator_label')
        has_levels = any(names(r) for r in ex)
        wc = p.wire('calc', [('Tree', r, c) for r in ex for c in levels if not blank(r.get(c))]
                    + [('Tree', r, 'box') for r in ex],
                    'S1b of a level: {n} = the rows with the same names in the level columns down to it, {k} = those '
                    'with box = 1. Text from S1b ("One of {n} indicators has…" when {k} is 1; Arabic forms in the '
                    'texts file).', one=True, dm='D04, S1b · structure; page_category') if has_levels else None
        wb = p.wire('calc', [('Tree', r, 'box') for r in ex], 'box: ✓ when 1, else the title of the box (B2-B6, '
                    'fixed).', zipped=True, dm='D04, B2-B6 · page_category')
        wl, wch = self.label_wire(p, 'Tree', first), self.chart_wire(p, 'Tree', first)
        p.show('Tree', ex, ['ISO', 'lang', 'order', *levels, 'KPI'], subtitle=f'rows of {ISO}, en')
        lines, drawn = [], []
        for r in ex:
            nm = names(r)
            same = 0
            while same < min(len(nm), len(drawn)) and nm[same] == drawn[same]:
                same += 1
            for i in range(same, len(nm)):
                n_, k_ = counts[tuple(nm[:i + 1])]
                txt = av.fill(av.text('S1b', 'en', k_), {'k': str(k_), 'n': str(n_)}, 'en')
                lines.append(f'<div class="tn node" style="margin-left:{i * 18}px">▾ {p.v(wn, nm[i])} <span class="tc">'
                             f'{p.v(wc, txt)} {code("S1b")}</span></div>')
            drawn = nm
            bx = int(num(r['box']))
            lab = av.text(str(r['label_code']), 'en') if not blank(r.get('label_code')) else ''
            extra = (f' <span class="stl">{p.v(wl, lab) if r is first and wl else esc(lab)}</span>' if lab else '')
            extra += f' <span class="tc">{p.v(wb, "✓" if bx == 1 else av.box_title(BOXES[bx - 1], "en"))}</span>'
            ch = p.v(wch, self.svg(r), raw=True) if (r is first and wch) else self.svg(r)
            lines.append(f'<div class="tn off" style="margin-left:{len(nm) * 18}px">{p.v(wn, str(r["indicator"]))}'
                         f'{extra} <span class="tch">{ch}</span></div>')
        a = self.n['A']
        s1 = self.tmpl(p, 'S1', {'a': (self.cw(p, 'n_accurate_timely'), str(a)), 'N': (self.cw(p, 'n_in_boxes'), str(self.N))})
        notes = self.text_rows(p, self.texts('box1'))
        p.page = (f'<div class="pg-sec">▸ {s1}</div><p class="ex">{self.fixed("S1a", av.text("S1a", "en"))}</p>'
                  + ''.join(notes) + f'<div class="pg-tree">{"".join(lines)}</div>'
                  f'<p class="subnote">Two of the {len(t)} rows. The levels the second row shares with the first are '
                  f'not drawn again. Every row the same way.</p><p class="pg-meta"><span class="lnk">'
                  f'{self.fixed("S1a", av.text("S1a", "en", part=1))}</span></p>')

    def box_sections(self):
        names = {2: 'Provide more recent data', 3: 'Check the figure used', 4: 'Follow up on unused figures',
                 5: 'Replace the estimates', 6: 'Produce the data'}
        for i, k in zip(range(2, 7), BOXES[1:]):
            rows = self.rows('Box tables', box=str(i))
            title = f'Section "{names[i]}" (box {i})'
            if not rows:
                self.empty(f'box{i}', title, 'Countries, Page texts, Box tables', f'no indicator in box {i} '
                           f'({N_COL[k]} = 0)')
                continue
            p = self.panel(f'box{i}', title, 'Countries, Page texts, Box tables',
                           f'Shown when {N_COL[k]} is above 0. Title and link are template S2; the explanation is '
                           + ('written in full (one of three, chosen by the data)' if k == 'B' else
                              f'template {av.EXPLAIN[k]}') + '; the notes are written in full. Then the table: rows of '
                           f'Box tables with box = {i}; a pillar row is a header across the table.')
            n = self.n[k]
            wn = self.cw(p, N_COL[k], rule=f'{N_COL[k]}: {{n}} of S2 (title and link).')
            s2 = self.tmpl(p, 'S2', {'box title': (None, av.box_title(k, 'en')), 'n': (wn, str(n))})
            link = self.tmpl(p, 'S2', {'n': (wn, str(n))}, n=n, part=1)
            out = [f'<div class="pg-sec">▸ {s2}</div>']
            if k != 'B':
                out.append(f'<p class="ex">{self.tmpl(p, av.EXPLAIN[k], self.country_parts(p))}</p>')
            out += self.text_rows(p, self.texts(f'box{i}'))
            ind = next((r for r in rows if not blank(r.get('note'))), rows[0])
            p.page = (''.join(out) + self.table(p, 'Box tables', [ind], av.HEADER[k],
                                                note=f'One of the {len(rows)} rows, under its pillar header; every row '
                                                     'the same way.')
                      + f'<p class="pg-meta"><span class="lnk">{link}</span></p>')

    def recent(self):
        rows = self.rows('Recent')
        title = 'Section "More recent figures already available from the international source"'
        if not rows:
            return self.empty('recent', title, 'Countries, Recent', 'no indicator with a more recent figure '
                              '(n_later_at_source = 0)')
        p = self.panel('recent', title, 'Countries, Recent', 'Shown when n_later_at_source is above 0. Title: template '
                       'S3. Table: the sheet Recent; after the year of c5 the page adds S3a.')
        s3 = self.tmpl(p, 'S3', {'n': (self.cw(p, 'n_later_at_source'), str(self.cty['n_later_at_source']))})
        p.page = f'<div class="pg-sec">▸ {s3}</div>' + self.table(p, 'Recent', rows[:1], 'T6',
                                                                 note=f'One of the {len(rows)} rows.')

    def years(self):
        p = self.panel('years', 'Section "Year of the data for each indicator"', 'Countries, Edition, Years',
                       'Title S4, caption S4a, line Y10 and link: templates. Then the table: every indicator in the '
                       'order of the sheet; the comparison cell (c4) holds the whole sentence with its notes.')
        rows = self.rows('Years')
        wN = self.cw(p, 'n_in_boxes', rule='n_in_boxes: {N} of S4 and of the link.')
        s4 = self.tmpl(p, 'S4', {'N': (wN, str(self.N))})
        cap = self.tmpl(p, 'S4a', self.country_parts(p))
        y10 = self.tmpl(p, 'Y10', {'first_year': (self.ew(p, 'first_year_used'), str(self.ed['first_year_used'])),
                                   'last_year': (self.ew(p, 'last_year_used'), str(self.ed['last_year_used']))})
        link = self.tmpl(p, 'S4a', {'N': (wN, str(self.N))}, part=1)
        ex = next((r for r in rows if not blank(r.get('label_code'))), rows[0])
        p.page = (f'<div class="pg-sec">▸ {s4}</div><p class="ex">{cap}</p><p class="pg-meta">{y10}</p>'
                  + self.table(p, 'Years', [ex], 'T7', n_head=4, note=f'One of the {len(rows)} rows.')
                  + f'<p class="pg-meta"><span class="lnk">{link}</span></p>')

    def pillars(self):
        rows = self.rows('Pillars')
        title = 'Section "Distribution of data problems by pillar"'
        if not rows:
            return self.empty('pillars', title, 'Pillars', 'the conclusion names no pillar (no row in Pillars)')
        p = self.panel('pillars', title, 'Pillars', 'Shown when the sheet has rows for the country. Title S5 and link S5a '
                       'are fixed; a row with bold = yes is in bold.')
        ex = next((r for r in rows if r.get('bold') == 'yes'), rows[0])
        p.page = (f'<div class="pg-sec">▸ {self.fixed("S5", av.text("S5", "en"))}</div>'
                  + self.table(p, 'Pillars', [ex], 'T8', note=f'One of the {len(rows)} pillar rows.')
                  + f'<p class="pg-meta"><span class="lnk">{self.fixed("S5a", av.text("S5a", "en"))}</span></p>')

    def compare(self):
        p = self.panel('compare', f'Section "How {self.country} compares"', 'Countries, Compare',
                       'Title: template S6. The table: the country row, then its subregion, the ESCWA region and World '
                       '(kind group), the same columns. Caption S6a fixed.')
        rows = self.rows('Compare')
        s6 = self.tmpl(p, 'S6', self.country_parts(p))
        p.page = (f'<div class="pg-sec">▸ {s6}</div>'
                  + self.table(p, 'Compare', rows[:1], 'T9', note=f'The country row; the {len(rows) - 1} group rows '
                                                                  'below it the same way.')
                  + f'<p class="ex">{self.fixed("S6a", av.text("S6a", "en"))}</p>')

    def notice(self):
        p = Panel(self.nb, 'notice', len(self.panels) + 1, 'Score-only notice (an index that publishes only scores)',
                  'Edition, Countries, Page texts', 'When Edition.page = score-only notice, the page shows only the '
                  'notice: title F1 and heading F2 (templates, filled from Edition and Countries), then the two rows '
                  'of Page texts: main (SO2, bold) and body (SO3 and the two paragraphs score_reason chose, one '
                  'paragraph per line), and F7. Example: Somalia, BTI 2026.')
        p.dm = DM_PANEL['notice']
        self.panels.append(p)
        ed = self.nb.one('Edition')
        cty = self.nb.one('Countries', ISO=NOTICE_ISO, lang='en')
        wc = lambda col, rule: self.once(p, 'Countries', cty, col, rule)
        we = lambda col, rule: self.once(p, 'Edition', ed, col, rule)
        wpage = we('page', 'page: audit, or score-only notice (then only this section).')
        c_in = (wc('country_in_text', 'country_in_text: {country} of F2.'), str(cty['country_in_text']))
        c_st = (wc('country', 'country: {country} at the start of the title.'), str(cty['country']))
        wf = p.wire('copy', [('Edition', ed, c) for c in ('index_full_name', 'edition')],
                    '{index full name} and {edition} of F1.', one=True, dm='F1 · index_catalogue')
        f1 = fill(p, av.text('F1', 'en'), {'country': c_st, 'index full name': (wf, str(ed['index_full_name'])),
                                           'edition': (wf, str(ed['edition']))})[0]
        f2 = fill(p, av.text('F2', 'en'), {'country': c_in})[0]
        rows = self.rows('Page texts', self.nb, NOTICE_ISO)
        wt = p.wire('copy', [('Page texts', r, 'text') for r in rows], 'Page texts.text: main (SO2, bold), then body '
                    '(one paragraph per line). Show each as it is.', zipped=True,
                    dm='D22, SO2-SO15 (Texts) · index_fields; index_catalogue; country_name')
        p.show('Page texts', rows, ['ISO', 'lang', 'order', 'section', 'place', 'codes', 'text'],
               subtitle=f'rows of {NOTICE_ISO}, en')
        body = []
        for r in rows:
            paras = str(r['text']).split('\n')
            tag = code_tags(r['codes'])
            if r['place'] == 'main':
                body.append(f'<p class="hl">{p.v(wt, paras[0])} {tag}</p>')
            else:
                body.append('<p>' + '</p><p>'.join(esc(x) for x in paras[:-1]) + ('</p><p>' if len(paras) > 1 else '')
                            + f'{p.v(wt, paras[-1])} {tag}</p>')
        p.page = (f'<p class="pg-meta">Page: {p.v(wpage, str(ed["page"]))}</p>'
                  f'<h3 class="pg-title"><span class="tp">{f1}</span> {code("F1")}</h3>'
                  f'<div class="pg-concl"><div class="lbl"><span class="tp">{f2}</span> {code("F2")}</div>'
                  + ''.join(body) + '</div>'
                  f'<p class="pg-meta"><i>{self.fixed("F7", av.text("F7", "en"))}</i></p>')

    # -- checks -------------------------------------------------------------------------------------------------------
    def check(self):
        """The English texts of the example page, as the web team builds it (check_audit_page.as_shown), against the
        test case of 8 Dec, else the reference page."""
        import check_audit_page as CK
        page = {s: pd.read_excel(self.b.path, sheet_name=s, dtype=str, keep_default_na=False)
                for s in CK.PAGE_SHEETS if s in self.b.s}
        edition = pd.read_excel(self.b.path, sheet_name='Edition', dtype=str, keep_default_na=False).iloc[0]
        shown = CK.as_shown(page, edition, ISO)
        date = str(self.ed.get('profile_date_text'))
        exp = expected_texts(CASE_PAGE)                  # (order, codes, text)
        if exp:
            cand = CK._candidates(shown, ISO, date)
            for _, codes, t in exp:
                self.checks.append((codes, t, 'equal' if CK._norm(t) in cand else 'DIFFERENT'))
            return f'the test case {CASE_PAGE} of 8 December (sheet Expected texts: every coded text of the page)'
        lines = [CK._norm(x) for x in reference_page_lines(CASE_PAGE)]
        for _, r in shown['Page texts'].iterrows():
            if r['codes'] == 'F7' or (r.get('section') == 'web' and r['place'] == 'foot'):
                continue
            t = CK._norm(str(r['text']).replace(date, '30 November 2026'))
            self.checks.append((r.get('codes') or r['place'], t,
                                'equal' if any(t in x or x in t for x in lines) else 'DIFFERENT'))
        return (f'the reference page {Path(REFPAGE).name} of 30 November (the texts outside the tables; no test case '
                'of 8 December)')

    # -- page ---------------------------------------------------------------------------------------------------------
    def build(self):
        for f in (self.frame, self.boxes, self.conclusion, self.tree, self.box_sections, self.recent, self.years,
                  self.pillars, self.compare, self.notice):
            f()
        against = self.check()
        n_w = sum(len(p.wires) for p in self.panels)
        kinds = Counter(w['kind'] for p in self.panels for w in p.wires)
        n_copy, n_calc, n_look = kinds['copy'], kinds['calc'], kinds['lookup']
        ok = sum(1 for c in self.checks if c[2] != 'DIFFERENT')
        nav = ''.join(f'<a href="#{p.pid}">{p.num:02d} {esc(p.short)}</a>' for p in self.panels)
        chk = ''.join(f'<tr><td class="mono">{esc(c)}</td><td>{esc(t[:220])}{"…" if len(t) > 220 else ""}</td>'
                      f'<td><span class="kind {"k-copy" if r == "equal" else "k-missing"}">{r}</span></td></tr>'
                      for c, t, r in self.checks if r != 'equal')
        start = ''.join(f'<li>{x}</li>' for x in START)
        chart = ''.join(f'<li><b>{esc(a)}</b>: {esc(b)}</li>' for a, b in STYLES)
        opens = ''.join(f'<li><b>{esc(a)}</b>. {esc(b)}</li>' for a, b in OPEN_POINTS)
        head = f'''<div class="wrap">
<header class="top">
  <div class="eyebrow">Index Data Audit page · guide for the developer</div>
  <h1>From workbook cell to page value</h1>
  <p class="lead">The workbook <span class="mono">Profile_Input_ISPAR_v2_&lt;index&gt;.xlsx</span> holds only what changes with the country, the index or the figures. <span class="fx">Grey text</span> is fixed: take it from the texts file by its code. <span class="tp">Underlined text</span> is a template of the texts file: fill its placeholders from the cells the arrows start from. One example of each kind of row is shown; every row works the same way. Example: {esc(self.title)}.</p>
  <div class="facts"><span>File <b class="mono">{esc(self.b.path.name)}</b></span><span><b>{n_w}</b> arrows ({n_copy} copied, {n_calc} worked out, {n_look} looked up)</span><span>Texts equal to the plan: <b>{ok} of {len(self.checks)}</b></span></div>
  <div class="cards">
    <section class="card" id="start"><h2>Reading the workbook</h2><ol>{start}</ol></section>
    <section class="card" id="numbers"><h2>Styles and the small chart</h2><ul>{chart}</ul></section>
  </div>
  <details class="card open" id="open"><summary><b>Open points waiting on the DQP ({len(OPEN_POINTS)})</b></summary><ol>{opens}</ol></details>
  <nav class="nav" aria-label="Sections">{nav}</nav>
</header>'''
        checks = (f'<details class="panel" id="checks"><summary><b>How this guide was checked</b> ({ok} of '
                  f'{len(self.checks)} texts equal)</summary><p class="intro">The English texts of the workbook were '
                  f'compared with {esc(against)}. The texts that differ:</p><div class="tbl-wrap"><table class="wtab">'
                  f'<tr><th>Codes</th><th>Text of the plan</th><th></th></tr>{chk}</table></div></details>')
        body = head + '\n'.join(p.html() for p in self.panels) + checks + '\n</div>'
        return (f'<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n<meta name="viewport" content="width=device-width, initial-scale=1">\n'
                f'<title>{esc(TITLE)}</title>\n'
                f'<meta name="claude:search" content="A wiring guide for the developer of the Index Data Audit page: each '
                f'section of the page is one sheet of the data workbook, with arrows from its cells to the page values they '
                f'fill. It works like an annotated data map or a cell-to-screen specification.">\n'
                f'<meta name="claude:viewport-fit-sides" content="cover">\n'
                f'<link rel="preconnect" href="https://fonts.googleapis.com">\n'
                f'<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600;700&display=swap">\n'
                f'<style>{CSS}{CSS_ADD}</style>\n</head>\n<body>\n{body}\n<script>\n{JS}</script>\n</body>\n</html>\n')

    def write_xlsx(self, path):
        """page_wiring.xlsx: the sections and their sheets, the arrows, the open points, with a column Done."""
        wb = openpyxl.Workbook()
        wb.remove(wb.active)
        bold, fill_ = Font(bold=True), PatternFill('solid', fgColor='EEF1EC')
        wrap = Alignment(wrap_text=True, vertical='top')

        def sheet(title, header, rows, widths):
            ws = wb.create_sheet(title)
            ws.append(header)
            for r in rows:
                ws.append(list(r))
            for i, w in enumerate(widths, 1):
                ws.column_dimensions[get_column_letter(i)].width = w
            for c in ws[1]:
                c.font, c.fill = bold, fill_
            for row in ws.iter_rows(min_row=2):
                for c in row:
                    c.alignment = wrap
            ws.freeze_panes = 'A2'
            ws.auto_filter.ref = ws.dimensions

        sheet('Sections', ['#', 'Section of the page', 'Sheets', 'How', 'Done'],
              [(f'{p.num:02d}', p.short, p.codes, re.sub(r'<[^>]+>', '', p.intro), '') for p in self.panels],
              [5, 40, 24, 90, 7])
        sheet('Values', ['Section', '#', 'Sheet.column', 'Data map', 'Rule', 'Example', 'Done'],
              [(f'{p.num:02d} {p.short}', w['n'], '\n'.join(dict.fromkeys(f'{s}.{c}' for s, r, c, _ in w['cells'])),
                w['dm'] or 'not in the data map', re.sub(r'<[^>]+>', '', w['rule']), w.get('shown', ''), '')
               for p in self.panels for w in p.wires], [30, 5, 26, 28, 80, 30, 7])
        sheet('Not in the data map', ['Workbook column', 'What it is'], NOT_IN_MAP, [44, 110])
        sheet('Styles', ['Item', 'How'], STYLES, [26, 100])
        sheet('Open points', ['#', 'Point', 'Meanwhile'], [(i, a, b) for i, (a, b) in enumerate(OPEN_POINTS, 1)],
              [5, 26, 100])
        wb.save(path)


def code_tags(codes):
    return ' '.join(code(c) for c in str(codes or '').split())


START = [
    'One workbook per edition. <span class="k">Edition.page</span>: <i>audit</i> (sections 01-13) or '
    '<i>score-only notice</i> (the last section only).',
    'Filter each sheet by <span class="k">ISO</span> and <span class="k">lang</span> (en, ar), sort by '
    '<span class="k">order</span>, and show each cell as it is.',
    'The workbook has only what changes. Fixed texts (box titles and lines, captions, links, legend, button, foot, '
    'table headers, labels) are yours, from the texts file by code.',
    'Templates (titles with a count, "How {country} compares", "Show the {n} indicators", F1, F2, F4, E3-E6, S4a, '
    'Y10, the notice): fill them from <span class="k">Countries</span> (names, counts) and <span class="k">Edition'
    '</span> (index names, years, notice fields). Where the texts file gives a singular or an Arabic dual form, choose '
    'it by the count.',
    '<span class="k">country</span> starts a text ("The Sudan"); <span class="k">country_in_text</span> goes inside '
    'a sentence and in the headers ("the Sudan").',
    'Tables have no header row. Their column titles come from the texts file (T1-T9), in a fixed order, and each '
    'workbook column is named after its title (<span class="k">indicator</span>, <span class="k">year_used</span>, '
    '<span class="k">ref_years</span> ...; sheet Columns says which). The small chart (Y12) is the last column. '
    '<span class="k">label_code</span> goes beside the indicator name, <span class="k">note</span> under it. In Box '
    'tables, <span class="k">pillar_text</span> is a header row where the pillar changes.',
    'A section with no row is not shown; a box section, when its count is 0. An Arabic cell is empty while a name in '
    'it has no Arabic yet.',
    'Read every cell as text (pandas: <span class="k">dtype=str, keep_default_na=False</span>). The sheet Columns '
    'describes every column; the sheet Cells is not for the page.',
    'Column <i>Data map</i> of each wiring list cites the DQP data map of 8 December (Index_Data_Audit_page_data_map_'
    '2026-12-08e.xlsx): element ids D01-D24, text codes, data fields. A value it does not have says so; the '
    'checklist lists them in its sheet "Not in the data map".',
]
STYLES = [
    ('Small chart (Y12)', 'one bar per year from chart_from to chart_to; heights from chart_bars ("year:countries"); '
                          'the bar of chart_dark #1d2b3a, the others #9aa3b2; a dashed line #b5652a at chart_line; '
                          'chart_from and chart_to under the axis; "year: countries" on each bar; 120 x 26 px.'),
    ('Boxes', 'count above 0: the colour of the box; else grey.'),
    ('Page texts place', 'main bold; violet and note_violet violet; note_grey grey; meta small.'),
    ('Tables', 'kind pillar: one cell across the table; bold = yes: the row in bold.'),
    ('Arabic page', 'right to left, the platform\'s rule; the same sheets, lang = ar.'),
]
OPEN_POINTS = [
    ('Arabic names', 'Arabic cells stay empty while the reference inputs have no Arabic for the country, the index, '
     'the groups or the pillars. Meanwhile: to agree with the DQP (the English, or nothing).'),
    ('Notices in the selector', 'Countries of a notice workbook are the 21 ESCWA members. Which countries list a '
     'score-only index is to be confirmed.'),
    ('T9 first header', 'The texts file says "Countries"; the plan page shows "Share of the {N} {index} indicators in '
     'each category (%)". Follow the texts file until the DQP sends one wording.'),
    ('Scale in SO3', 'The plan page writes "from 1 to 10"; Edition.score_scale gives the full scale "from 1 to 10 '
     '(10 best, 1 worst)".'),
    ('Pillar names', 'Written as in the Clean metadata ("SDG16- Peace, ..."); the plan pages show "Goal 16: ...".'),
    ('Y3, N1', 'Not shown: no field in the release yet.'),
]


CSS_ADD = '''
.fx{color:var(--muted)}.dm{white-space:normal}.wtab td:nth-child(3){min-width:200px}.nodm{color:var(--missing);font-style:italic}.fxl{color:var(--muted)}
.tp{text-decoration:underline;text-decoration-style:dotted;text-decoration-color:var(--copy);text-underline-offset:3px}
.pg p.violet,.pg .violet{color:#6b3fa0}.pg p.grey{color:#6b7280}.stl{color:#6b3fa0;font-size:11px}.tch{display:inline-block;vertical-align:middle;margin-left:8px}
:root{--lookup:#7b4fb0;--lookup-bg:#f1eafa}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--lookup:#b893f0;--lookup-bg:#2a2140}}
:root[data-theme="dark"]{--lookup:#b893f0;--lookup-bg:#2a2140}
.legend .lg-lookup{stroke:var(--lookup)}.legend .lgm-lookup{fill:var(--lookup)}
.v.k-lookup{background:var(--lookup-bg);box-shadow:inset 0 -2px 0 var(--lookup)}
.k-lookup>.bd,.bd-lookup{background:var(--lookup)}
.kind.k-lookup{color:var(--lookup)}
.w-lookup{stroke:var(--lookup);stroke-dasharray:10 3 2 3}.mk-lookup{fill:var(--lookup)}.sdot-lookup{fill:var(--lookup)}
.tcode{display:inline-block;font:500 10.5px/1.5 var(--f-mono);color:var(--muted);border:1px solid var(--rule);border-radius:4px;padding:0 4px;margin-left:2px;vertical-align:1px;background:var(--surface);font-style:normal;font-weight:500}
.pg-concl p .tcode,.pg-concl .hl .tcode{font-size:10px}
.pg-concl .violet{color:#6b3fa0}
svg.y12{display:block}.y12 .bar{fill:var(--seg)}.y12 .bar-own{fill:var(--seg-ref)}.y12-line{stroke:var(--muted);stroke-dasharray:3 2;stroke-width:1}
.box:not(.bx-a):not(.bx-b):not(.bx-c):not(.bx-f):not(.bx-d):not(.bx-g){background:var(--surface)}
.colname{font-family:var(--f-mono);font-size:12px;font-weight:500;color:var(--fg)}
.ex-addr{font-family:var(--f-mono);font-size:11px;color:var(--muted);font-weight:400}
.card{background:var(--surface);border:1px solid var(--rule);border-radius:8px;padding:16px 20px}
.card h2{font-size:16px;margin:0 0 10px}
.card ol,.card ul{margin:0;padding-left:20px;display:grid;gap:7px;font-size:14px;max-width:110ch}
.card li b{font-weight:600}
.card .k{font-family:var(--f-mono);font-size:12.5px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px}
.open li{max-width:none}
.rtab{border-collapse:collapse;width:100%;font-size:13px;table-layout:fixed;min-width:860px}
.rtab th{text-align:left;font-weight:600;color:var(--muted);padding:6px 10px;border-top:1px solid var(--rule);background:var(--pg-soft)}
.rtab td{padding:7px 10px;border-top:1px solid var(--rule);vertical-align:top}
.rtab td.txt{color:var(--muted)}
.rtab td{overflow-wrap:anywhere}
.rtab tr.off td{background:var(--pg-soft)}
.rtab a{color:var(--copy)}
.rtab tr.area td{font-weight:600;background:var(--pg-soft);color:var(--fg)}
details.card summary,details.panel>summary{cursor:pointer}
details.card ol{margin-top:10px}
details.area summary{cursor:pointer;padding:10px 14px;font-weight:600;font-size:14px}
details.area summary span{font-weight:400;color:var(--muted)}
'''

CSS = r'''
/* Layout: two-column "wiring boards" per page section, workbook snippets left, page fragment right, SVG arrows between. */
:root{
  --bg:#f4f5f2; --surface:#ffffff; --fg:#1d2230; --muted:#5d6475; --rule:#dde1e6;
  --xl-head:#eef1ec; --xl-grid:#d3d9d0; --xl-accent:#1e7145; --xl-sel:#e3f1e8;
  --navy:#22243a; --pg-soft:#f5f6fa; --concl:#dde7f6;
  --copy:#2f6fb3; --calc:#b7791f; --missing:#c0392b;
  --copy-bg:#e6effa; --calc-bg:#fdf3e1; --missing-bg:#fbe9e7;
  --bx-a:#e6effa; --bx-a-b:#bcd3ee; --bx-a-t:#2f6fb3;
  --bx-b:#fdf2e7; --bx-b-b:#f5d9bd; --bx-b-t:#c27a33;
  --bx-c:#fbe6d6; --bx-c-b:#f0c4a3; --bx-c-t:#b5652a;
  --bx-f:#f8d9c6; --bx-f-b:#eab092; --bx-f-t:#a45222;
  --bx-d:#f3c6ae; --bx-d-b:#e0977a; --bx-d-t:#8f3e1a;
  --bx-g:#eaa98d; --bx-g-b:#d27a5c; --bx-g-t:#742a10;
  --seg:#c3d5ec; --seg-ref:#2f6fb3;
  --f-sans:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",Arial,sans-serif;
  --f-mono:"IBM Plex Mono",ui-monospace,Consolas,"Courier New",monospace;
}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){
  --bg:#13151a; --surface:#1b1e25; --fg:#e4e7ee; --muted:#9aa1b2; --rule:#2e333d;
  --xl-head:#20261f; --xl-grid:#343b33; --xl-accent:#5cc28a; --xl-sel:#1f3327;
  --navy:#cdd3ea; --pg-soft:#20232c; --concl:#1f2a3c;
  --copy:#6ea8e8; --calc:#e3a94b; --missing:#f07a6d;
  --copy-bg:#1c2a3d; --calc-bg:#33281a; --missing-bg:#3a201d;
  --bx-a:#1c2a3d; --bx-a-b:#2f4d73; --bx-a-t:#8dbdf0;
  --bx-b:#2e2419; --bx-b-b:#5c4127; --bx-b-t:#e5a565;
  --bx-c:#30221a; --bx-c-b:#674128; --bx-c-t:#e59a68;
  --bx-f:#33201a; --bx-f-b:#6e3d27; --bx-f-t:#ee9566;
  --bx-d:#36201a; --bx-d-b:#7a3c27; --bx-d-t:#f2906a;
  --bx-g:#3e1f16; --bx-g-b:#8a3a22; --bx-g-t:#f6a184;
  --seg:#2f4258; --seg-ref:#6ea8e8; color-scheme:dark}}
:root[data-theme="dark"]{
  --bg:#13151a; --surface:#1b1e25; --fg:#e4e7ee; --muted:#9aa1b2; --rule:#2e333d;
  --xl-head:#20261f; --xl-grid:#343b33; --xl-accent:#5cc28a; --xl-sel:#1f3327;
  --navy:#cdd3ea; --pg-soft:#20232c; --concl:#1f2a3c;
  --copy:#6ea8e8; --calc:#e3a94b; --missing:#f07a6d;
  --copy-bg:#1c2a3d; --calc-bg:#33281a; --missing-bg:#3a201d;
  --bx-a:#1c2a3d; --bx-a-b:#2f4d73; --bx-a-t:#8dbdf0;
  --bx-b:#2e2419; --bx-b-b:#5c4127; --bx-b-t:#e5a565;
  --bx-c:#30221a; --bx-c-b:#674128; --bx-c-t:#e59a68;
  --bx-f:#33201a; --bx-f-b:#6e3d27; --bx-f-t:#ee9566;
  --bx-d:#36201a; --bx-d-b:#7a3c27; --bx-d-t:#f2906a;
  --bx-g:#3e1f16; --bx-g-b:#8a3a22; --bx-g-t:#f6a184;
  --seg:#2f4258; --seg-ref:#6ea8e8; color-scheme:dark}
*{box-sizing:border-box}
body{background:var(--bg);color:var(--fg);font-family:var(--f-sans);font-size:15px;line-height:1.5}
.wrap{max-width:1320px;margin:0 auto;padding-block:32px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px));display:grid;gap:40px}
h1,h2,h3{text-wrap:balance;margin:0}
.top{display:grid;gap:16px}
.eyebrow{font-family:var(--f-mono);font-size:12px;letter-spacing:.08em;text-transform:uppercase;color:var(--xl-accent)}
h1{font-size:clamp(26px,3.4vw,38px);font-weight:700;line-height:1.15}
.lead{color:var(--muted);max-width:68ch;margin:0}
.facts{display:flex;flex-wrap:wrap;gap:8px 20px;font-size:13px;color:var(--muted)}
.facts b{color:var(--fg);font-weight:600}
.mono{font-family:var(--f-mono);font-size:12.5px}
.legend{display:flex;flex-wrap:wrap;gap:12px 28px;padding:14px 16px;background:var(--surface);border:1px solid var(--rule);border-radius:8px}
.legend div{display:flex;align-items:center;gap:10px;font-size:13.5px}
.legend svg{flex:none}
.legend .lg-copy{stroke:var(--copy)}.legend .lg-calc{stroke:var(--calc)}.legend .lg-missing{stroke:var(--missing)}
.legend .lgm-copy{fill:var(--copy)}.legend .lgm-calc{fill:var(--calc)}.legend .lgm-missing{fill:var(--missing)}
.nav{display:flex;flex-wrap:wrap;gap:6px}
.nav a{font-size:12.5px;color:var(--fg);text-decoration:none;border:1px solid var(--rule);background:var(--surface);border-radius:999px;padding:4px 11px}
.nav a:hover,.nav a:focus-visible{border-color:var(--copy);outline:none}

.panel{display:grid;gap:14px;scroll-margin-top:16px}
.ph-head{display:flex;gap:14px;align-items:baseline}
.pnum{font-family:var(--f-mono);font-size:13px;color:var(--xl-accent);font-weight:500}
.ph-head h2{font-size:21px;font-weight:600}
.ids{margin:2px 0 0;font-family:var(--f-mono);font-size:12px;color:var(--muted)}
.intro{margin:0;color:var(--muted);max-width:80ch;font-size:14px}

.board{position:relative;display:grid;grid-template-columns:minmax(0,1fr);row-gap:var(--lanes,96px);align-items:start;
  background:var(--surface);border:1px solid var(--rule);border-radius:10px;padding:22px}
/* wires run under the workbook snippets (they reappear in the gaps) and over the page fragment */
svg.wires{position:absolute;inset:0;pointer-events:none;overflow:visible;z-index:1}
.side{display:grid;gap:14px;min-width:0;position:relative}
.xl-side{z-index:2;display:flex;flex-wrap:wrap;gap:14px 18px;align-items:flex-start}
.xl-side .side-lbl{flex-basis:100%}
.pg-side{z-index:0}
.side-lbl{font-family:var(--f-mono);font-size:11px;letter-spacing:.1em;text-transform:uppercase;color:var(--muted)}

/* workbook */
.xl{border:1px solid var(--xl-grid);border-radius:6px;overflow:hidden;background:var(--surface);min-width:0;flex:0 1 auto;max-width:100%}
.xl-tab{display:flex;align-items:center;gap:8px;font-size:12.5px;font-weight:600;padding:6px 10px;background:var(--xl-head);border-bottom:2px solid var(--xl-accent);color:var(--fg)}
.xl-ico{color:var(--xl-accent);font-size:14px}
.xl-scroll{overflow-x:auto}
.xl-grid{border-collapse:collapse;font-family:var(--f-mono);font-size:12px;font-variant-numeric:tabular-nums}
.xl-grid th{background:var(--xl-head);color:var(--muted);font-weight:500;padding:3px 8px;border:1px solid var(--xl-grid);text-align:center;min-width:28px}
.xl-grid td{border:1px solid var(--xl-grid);padding:4px 8px;white-space:nowrap;max-width:190px;overflow:hidden;text-overflow:ellipsis;color:var(--fg)}
.xl-grid td.hdr{font-weight:500;background:var(--xl-head);white-space:normal;overflow-wrap:anywhere;max-width:122px;vertical-align:bottom}
.xl-grid td .bd{margin:0 5px 0 0;vertical-align:1px}
.xl-grid td.empty{color:var(--muted);font-style:italic;opacity:.7}
.xl-grid .gap{min-width:18px;width:18px;padding:0 4px;color:var(--muted);background:transparent}
.xl-grid tr.gaprow th{font-size:10px;padding:0 8px}.xl-grid tr.gaprow td{padding:0;height:10px;border-style:dotted}
.xl-grid td.src{background:var(--xl-sel);cursor:default}
.xl-grid td.ghost{border:1.5px dashed var(--missing);color:var(--missing);background:var(--missing-bg);font-style:italic}
.xl-grid th.ghost-h{color:var(--missing)}
.xl-grid td.on{outline:2px solid var(--copy);outline-offset:-2px}

/* page fragment */
.pg{border:1px solid var(--rule);border-radius:8px;padding:18px;background:var(--surface);display:grid;gap:12px;min-width:0}
.pg-crumb{font-size:13px;color:var(--muted)}
.pg-title{font-size:24px;font-weight:700;color:var(--navy)}
.pg-meta{font-size:13px;color:var(--muted);margin:0;line-height:1.8}
.pg-boxes{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));gap:10px}
.box{border-radius:8px;padding:10px 11px;border:1px solid var(--rule);min-height:92px}
.box .bt{font-size:13px;font-weight:600;line-height:1.25}
.box .bn{font-size:26px;font-weight:700;margin-top:6px}.box .bn small{font-size:12px;font-weight:400;color:var(--muted)}
.bx-a{background:var(--bx-a);border-color:var(--bx-a-b)}.bx-a .bn{color:var(--bx-a-t)}
.bx-b{background:var(--bx-b);border-color:var(--bx-b-b)}.bx-b .bn{color:var(--bx-b-t)}
.bx-c{background:var(--bx-c);border-color:var(--bx-c-b)}.bx-c .bn{color:var(--bx-c-t)}
.bx-f{background:var(--bx-f);border-color:var(--bx-f-b)}.bx-f .bn{color:var(--bx-f-t)}
.bx-d{background:var(--bx-d);border-color:var(--bx-d-b)}.bx-d .bn{color:var(--bx-d-t)}
.bx-g{background:var(--bx-g);border-color:var(--bx-g-b)}.bx-g .bn{color:var(--bx-g-t)}
.pg-concl{background:var(--concl);border-left:6px solid var(--navy);border-radius:4px;padding:12px 16px}
.pg-concl .lbl{font-size:11.5px;letter-spacing:.06em;text-transform:uppercase;color:var(--muted)}
.pg-concl p{margin:6px 0 0;font-size:13.5px;line-height:1.9}
.pg-concl .hl{font-size:17px;font-weight:700;color:var(--navy);line-height:1.6}
.pg-tree{font-size:13.5px}
.tn{display:flex;flex-wrap:wrap;gap:6px 10px;align-items:center;padding:6px 0;border-bottom:1px solid var(--rule)}
.tn.node{font-weight:600}.tn.sub{padding-left:18px}
.kids .tn{padding-left:44px}
.tn .mk{width:14px;color:#2e7d4f;font-weight:700}
.tn.off{color:var(--muted)}
.tc{margin-left:auto;color:var(--muted);font-weight:400;font-size:12.5px}
.pg-sec{display:flex;align-items:center;gap:8px;font-weight:600;font-size:15px}
.dot{width:11px;height:11px;border-radius:3px;display:inline-block}
.dot-b{background:var(--bx-b-t)}.dot-c{background:var(--bx-c-t)}.dot-f{background:var(--bx-f-t)}.dot-d{background:var(--bx-d-t)}.dot-g{background:var(--bx-g-t)}
.tbl-wrap{overflow-x:auto;min-width:0}
.pg-tbl{border-collapse:collapse;width:100%;font-size:12.5px}
.pg-tbl th{background:var(--pg-soft);text-align:left;font-weight:600;color:var(--muted);padding:6px 8px;border-bottom:1px solid var(--rule);vertical-align:bottom}
.pg-tbl td{padding:7px 8px;border-bottom:1px solid var(--rule);vertical-align:top}
.pg-tbl tr.ph td{background:var(--pg-soft);font-weight:600}
.pg-tbl .c{text-align:center}.pg-tbl .muted{color:var(--muted)}
.ybar{display:inline-flex !important;width:140px;height:12px;border-radius:3px;overflow:visible;background:var(--pg-soft);padding:0 !important}
.ybar span{display:block;height:100%}.ybar .seg{background:var(--seg)}.ybar .seg-ref{background:var(--seg-ref)}
.ylab{font-size:10.5px;color:var(--muted);margin-top:2px;width:120px;display:flex;justify-content:space-between}

/* wired values */
.v{position:relative;border-radius:3px;padding:0 2px;box-decoration-break:clone;-webkit-box-decoration-break:clone;cursor:default}
.v.k-copy{background:var(--copy-bg);box-shadow:inset 0 -2px 0 var(--copy)}
.v.k-calc{background:var(--calc-bg);box-shadow:inset 0 -2px 0 var(--calc)}
.v.k-missing{background:var(--missing-bg);box-shadow:inset 0 0 0 1.5px var(--missing);border-radius:4px;color:var(--missing);font-style:italic}
.vb{position:relative;border-radius:5px;padding:6px 10px;margin:2px 0}
.vb.k-copy{box-shadow:inset 0 0 0 1.5px var(--copy);background:color-mix(in srgb,var(--copy-bg) 55%,transparent)}
.vb.k-calc{box-shadow:inset 0 0 0 1.5px var(--calc)}
.vb.k-missing{box-shadow:inset 0 0 0 1.5px var(--missing);color:var(--missing)}
.vb>.bd{position:absolute;top:-9px;right:-6px}
.ex{font-size:13px;line-height:1.55;background:var(--pg-soft);border-left:5px solid var(--rule);border-radius:4px;padding:8px 12px}
.lnk{color:var(--copy);font-weight:600;font-size:13px}
.subnote{display:block;font-size:11.5px;color:var(--muted);margin-top:3px}
.st{color:var(--muted);border-bottom:1px dotted var(--muted)}
.bl{font-size:11.5px;color:var(--muted);line-height:1.35;margin-top:4px}
.bd{display:inline-flex;align-items:center;justify-content:center;min-width:17px;height:17px;padding:0 4px;margin-left:3px;border-radius:9px;
  font:600 10.5px/1 var(--f-mono);color:var(--surface);vertical-align:2px;font-style:normal}
.k-copy>.bd,.bd-copy{background:var(--copy)}.k-calc>.bd,.bd-calc{background:var(--calc)}.k-missing>.bd,.bd-missing{background:var(--missing)}
.ybar>.bd{position:absolute;right:-24px;top:-3px}

/* arrows */
.wire{fill:none;stroke-width:1.6;opacity:.85;transition:opacity .15s}
.w-copy{stroke:var(--copy)}.w-calc{stroke:var(--calc);stroke-dasharray:6 4}.w-missing{stroke:var(--missing);stroke-dasharray:2 4;stroke-width:1.9}
.mk-copy{fill:var(--copy)}.mk-calc{fill:var(--calc)}.mk-missing{fill:var(--missing)}
.sdot-copy{fill:var(--copy)}.sdot-calc{fill:var(--calc)}.sdot-missing{fill:var(--missing)}
.board.hl .wire,.board.hl circle{opacity:.08}
.board.hl .wire.on,.board.hl circle.on{opacity:1;stroke-width:2.4}
.board.hl .v{opacity:.45}.board.hl .v.on{opacity:1}
@media (prefers-reduced-motion: reduce){.wire{transition:none}}

/* wiring list */
details.wl{background:var(--surface);border:1px solid var(--rule);border-radius:8px}
details.wl summary{cursor:pointer;padding:10px 14px;font-weight:600;font-size:14px}
details.wl summary:focus-visible{outline:2px solid var(--copy);outline-offset:2px}
.wtab{border-collapse:collapse;width:100%;font-size:13px}
.wtab th{text-align:left;font-weight:600;color:var(--muted);padding:6px 12px;border-top:1px solid var(--rule);background:var(--pg-soft)}
.wtab td{padding:7px 12px;border-top:1px solid var(--rule);vertical-align:top}
.wtab td:nth-child(3){font-family:var(--f-mono);font-size:12px;max-width:220px;overflow-wrap:anywhere}
.wtab tr.on td{background:var(--xl-sel)}
.kind{font-size:12px;font-weight:600;white-space:nowrap}
.kind.k-copy{color:var(--copy)}.kind.k-calc{color:var(--calc)}.kind.k-missing{color:var(--missing)}
.foot{font-size:13px;color:var(--muted);max-width:80ch}

@media (max-width:980px){.pg-boxes{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media (max-width:560px){.board{padding:14px}.pg-boxes{grid-template-columns:repeat(2,minmax(0,1fr))}}
'''

JS = r'''(function(){
  const sections=[...document.querySelectorAll('section.panel:not(.panel-empty)')];
  function pts(el){const r=el.getClientRects();return r.length?r[0]:el.getBoundingClientRect();}
  // Orthogonal routing: straight down from the cell, along a lane in the gap, straight down onto the value.
  function draw(sec){
    const board=sec.querySelector('.board'), svg=board.querySelector('svg.wires');
    const data=JSON.parse(sec.querySelector('.wdata').textContent);
    const items=[];
    for(const w of data){
      const pairs=w.zip?w.src.map((s,i)=>[s,w.dst[i]]):w.src.flatMap(s=>w.dst.map(d=>[s,d]));
      for(const [s,d] of pairs) items.push({w,s,d});
    }
    // room for one lane per arrow (4px apart) in the gap between workbook and page
    board.style.setProperty('--lanes',Math.max(72,Math.min(150,items.length*4+40))+'px');
    const B=board.getBoundingClientRect();
    svg.setAttribute('viewBox',`0 0 ${B.width} ${B.height}`);svg.setAttribute('width',B.width);svg.setAttribute('height',B.height);
    const xs=board.querySelector('.xl-side').getBoundingClientRect(), ps=board.querySelector('.pg-side').getBoundingClientRect();
    const laneTop=xs.bottom-B.top+14, laneBot=ps.top-B.top-14;
    const segs=[];
    for(const it of items){
      const se=sec.querySelector(`[data-cell="${it.s}"]`), de=sec.querySelector(`[data-dst="${it.d}"]`);
      if(!se||!de) continue;
      const clip=se.closest('.xl-scroll').getBoundingClientRect(), sr=se.getBoundingClientRect(), dr=pts(de);
      const x1=Math.min(Math.max(sr.left+sr.width/2,clip.left+6),clip.right-6)-B.left, y1=sr.bottom-B.top;
      const x2=dr.left+Math.min(dr.width/2,22)-B.left, y2=dr.top-B.top-2;
      segs.push({w:it.w,x1,y1,x2,y2});
    }
    // lanes: arrows heading right take the upper lanes from the left, arrows heading left the lower ones, so verticals cross less
    segs.sort((a,b)=>(a.x2>=a.x1?0:1)-(b.x2>=b.x1?0:1) || (a.x2>=a.x1 ? a.x1-b.x1 : b.x1-a.x1));
    const step=segs.length>1?Math.min(6,Math.max(0,laneBot-laneTop)/(segs.length-1)):0;
    let out='<defs>'+['copy','calc','lookup','missing'].map(k=>`<marker id="m-${sec.id}-${k}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" class="mk-${k}"/></marker>`).join('')+'</defs>';
    segs.forEach((g,i)=>{
      const ly=laneTop+i*step, dx=g.x2-g.x1, dir=dx>=0?1:-1;
      const r=Math.max(0,Math.min(7,Math.abs(dx)/2,ly-g.y1,g.y2-ly));
      const d=Math.abs(dx)<1.5?`M${g.x1},${g.y1} V${g.y2}`:
        `M${g.x1},${g.y1} V${ly-r} Q${g.x1},${ly} ${g.x1+dir*r},${ly} H${g.x2-dir*r} Q${g.x2},${ly} ${g.x2},${ly+r} V${g.y2}`;
      out+=`<path class="wire w-${g.w.kind}" data-w="${g.w.n}" d="${d}" marker-end="url(#m-${sec.id}-${g.w.kind})"/><circle class="sdot-${g.w.kind}" data-w="${g.w.n}" cx="${g.x2}" cy="${ly}" r="0"/>`;
    });
    svg.innerHTML=out;
  }
  function drawAll(){sections.forEach(draw);}
  let raf=0; const later=()=>{cancelAnimationFrame(raf);raf=requestAnimationFrame(drawAll);};
  sections.forEach(sec=>{
    const board=sec.querySelector('.board');
    if(window.ResizeObserver) new ResizeObserver(later).observe(board);
    sec.querySelectorAll('.xl-scroll,.tbl-wrap').forEach(el=>el.addEventListener('scroll',later,{passive:true}));
    sec.querySelectorAll('.v').forEach(v=>v.dataset.w=v.dataset.dst.split('.')[0]);
    function hl(ns){
      board.classList.toggle('hl',!!ns);
      sec.querySelectorAll('[data-w]').forEach(el=>{
        const on=!!ns&&el.dataset.w.split(' ').some(n=>ns.includes(n));
        el.classList.toggle('on',on);
      });
    }
    sec.addEventListener('mouseover',e=>{const t=e.target.closest('[data-w]');hl(t?t.dataset.w.split(' '):null);});
    sec.addEventListener('mouseleave',()=>hl(null));
    sec.addEventListener('focusin',e=>{const t=e.target.closest('[data-w]');hl(t?t.dataset.w.split(' '):null);});
  });
  window.addEventListener('resize',later);
  if(document.fonts&&document.fonts.ready) document.fonts.ready.then(later);
  drawAll(); setTimeout(drawAll,300);
})();
'''


def main(argv=None):
    global ISO, CASE_PAGE, REFPAGE, TITLE
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument('--audit', type=Path, default=ISPAR / 'Profile_Input_ISPAR_v2_index_7.xlsx')
    a.add_argument('--notice', type=Path, default=ISPAR / 'Profile_Input_ISPAR_v2_index_1053.xlsx')
    a.add_argument('--iso', default=ISO, help='country of the example page')
    a.add_argument('--case', default=CASE_PAGE, help='page of the test cases, ISO_INDEX_EDITION')
    a.add_argument('--refpage', default=str(REFPAGE), help='reference page html; "zip" for the reference pages of 8 Dec')
    a.add_argument('--title', default='Audit Page Data Wiring')
    a.add_argument('--out', type=Path, default=HERE / 'page_wiring.html')
    a.add_argument('--xlsx', type=Path, default=HERE / 'page_wiring.xlsx')
    args = a.parse_args(argv)
    ISO, CASE_PAGE, TITLE = args.iso, args.case, args.title
    REFPAGE = None if args.refpage == 'zip' else Path(args.refpage)
    g = Guide(args.audit, args.notice)
    args.out.write_text(g.build(), encoding='utf-8')
    g.write_xlsx(args.xlsx)
    bad = [c for c in g.checks if c[2] == 'DIFFERENT']
    print(f'{args.out}: {len(g.panels)} sections, {sum(len(p.wires) for p in g.panels)} arrows; texts '
          f'{len(g.checks) - len(bad)} of {len(g.checks)} equal')
    for c, t, _ in bad:
        print(f'  DIFFERENT  {c}: {t[:160]}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
