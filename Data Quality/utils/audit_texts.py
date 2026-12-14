"""Index Data Audit page: the conclusion written in full (sheet Page texts of Profile_Input_ISPAR_v2_<index>.xlsx).

The page shows the conclusion as cells: the web team does not choose its texts or join them (14 Dec 2026).
- Every wording is read from the texts file of the package, by code; no sentence is typed here. This module chooses
  the codes by the rules of the data map (sheet Texts, column "When it is shown"; order of the note to the platform
  team), chooses the form (one, two, several) and fills the placeholders.
- Names come from the reference inputs EN-AR by key: country by ISO, index by index_key. Pillar names are those of
  the metadata (sheet Indicators); a flat index (no pillar) takes the index as its one pillar, as the plan does
  ("the GHI pillar").
- English: counts one to twenty in words, figures above (decision of 20 Nov 2026).
- Arabic: the form is chosen by its content, as the note asks (the forms of a cell are not always in the same order);
  numbers in figures until CSS settles them. The cell stays empty while a name in it has no Arabic in the reference
  inputs (the countries have none on 8 Dec; pillar names have no Arabic anywhere yet).
"""
from __future__ import annotations

import json
import re
import unicodedata
import warnings
from functools import lru_cache
from pathlib import Path

import openpyxl
import pandas as pd

_DQ = Path(__file__).resolve().parents[1]
TEXT_DIRS = [_DQ / 'Changes' / 'Index Profile data changes' / 'Index_Data_Audit latest update'
             / 'Platform package - Index Data Audit page (2026-12-08)' / '1 Texts and Arabic']
_TEXTS_FILE = re.compile(r'^Index_Data_Audit_page_texts_for_the_platform_(\d{4}-\d{2}-\d{2}[a-z]?)\.json$')
_REFIN_FILE = re.compile(r'^Index_Data_Audit_page_reference_inputs_EN-AR_(\d{4}-\d{2}-\d{2}[a-z]?)\.xlsx$')

PLACES = ['conclusion_title', 'conclusion_main', 'conclusion_violet', 'conclusion_body']
TEXT_COLS = ['ISO', 'place', 'codes', 'english', 'arabic']

WORDS = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen '
         'seventeen eighteen nineteen twenty').split()
# Country names written with "the" inside a sentence (United Nations short names; the plan: "the United Arab Emirates").
WITH_THE = {'ARE', 'SDN', 'SYR'}
# Violet sentences after the main one, in the order of the plan pages: source type of box-1 indicators -> code.
VIOLET = [('assessed_by_publisher', 'ST4'), ('survey_national_respondents', 'ST3'), ('research_model', 'RM2')]
BOX_CODES = [('C', 'C6'), ('D', 'C8'), ('F', 'C7'), ('G', 'C9')]      # in the order of the conclusion (C8 or X3)

# English forms the texts file gives only as edits (with ellipses): the edits, spelled out. Each `old` must be in the
# main text, so a change of wording in the texts file stops the run instead of writing a wrong sentence.
_C8_ONE = [('For {n} indicators', 'For {n} indicator'), ('estimated the values', 'estimated the value'),
           ('Producing these figures and sending them', 'Producing this figure and sending it'),
           ('use them instead of the estimates', 'use it instead of the estimate')]
EDITS = {
    ('C4', 'several'): [('For one of the indicators', 'For {n} of the indicators')],
    ('C5a', 'one'): [('More recent figures are already available', 'A more recent figure is already available')],
    ('C8', 'one'): _C8_ONE,
    ('X3', 'one'): _C8_ONE,
    ('C10', 'one'): [('{k} are in', '{k} is in')],
    ('C10a', 'one'): [('{k1} are in', '{k1} is in')],
    ('C10b', 'several'): [('Both indicators that need action are in', 'All {n} indicators that need action are in')],
}


# ---------------------------------------------------------------------------
# 1. Inputs
# ---------------------------------------------------------------------------
def _newest(pattern: re.Pattern, what: str) -> Path:
    for d in TEXT_DIRS:
        try:
            found = sorted((m.group(1), f) for f in Path(d).iterdir() if (m := pattern.match(f.name)))
        except OSError:
            continue
        if found:
            return found[-1][1]
    raise FileNotFoundError(f'No {what} in: ' + '; '.join(str(d) for d in TEXT_DIRS))


def _strip_marks(s: str) -> str:
    """Without the short vowels and shadda (U+064B-U+0652, U+0670); hamza letters (أ ؤ) stay whole."""
    return re.sub('[ً-ْٰ]', '', unicodedata.normalize('NFC', s))


def _arabic_form(s: str) -> str:
    """one, two or several, read from the content of an Arabic form."""
    t = _strip_marks(s)
    if '{n}' in t or '{N}' in t:
        return 'several'
    if re.search(r'مؤشرين|مؤشران|فرعيين|فرعيان|قيمتيهما|هذان|التقديرين', t):
        return 'two'
    if re.search(r'(?<!\S)ل?أحد(?!\S)|واحد', t):           # أحد as a word (not أحدث, "more recent")
        return 'one'
    return 'several' if 'أرقام' in t else 'one'


@lru_cache(maxsize=None)
def texts() -> dict:
    """{code: {'en': {form: text}, 'ar': {form: text}}} from the newest texts file."""
    path = _newest(_TEXTS_FILE, 'texts file')
    out = {}
    for r in json.loads(path.read_text(encoding='utf-8')):
        e = r['english']
        main = re.split(r'\s*\[', e.split('\n')[0])[0].strip()
        en = {'main': main}
        m = re.search(r'\[singular:\s*[“"](.+?)[”"]\]', e)
        if m and '…' not in m.group(1):
            en['one'] = m.group(1).strip()
        ar = {}
        for f in (x.strip() for x in (r.get('arabic_as_returned_by_css') or '').split('/')):
            if f:
                ar.setdefault(_arabic_form(f), f)
        out[r['code']] = {'en': en, 'ar': ar, 'en_raw': e, 'ar_raw': r.get('arabic_as_returned_by_css') or ''}
    out['_file'] = path.name
    return out


@lru_cache(maxsize=None)
def names() -> dict:
    """Names of the reference inputs: country {ISO: (English, Arabic)}, index {key: (short label, Arabic)}."""
    path = _newest(_REFIN_FILE, 'reference inputs')
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = lambda n: [r for r in wb[n].iter_rows(values_only=True)][1:]
    return {'country': {r[0]: (r[1], r[2]) for r in rows('Countries') if r[0]},
            'index': {r[0]: (r[1], r[3]) for r in rows('Indices') if r[0]},
            'index_full': {r[0]: (r[2], r[3]) for r in rows('Indices') if r[0]},
            'group': {r[0]: (r[1], r[2]) for r in rows('Groups') if r[0]},
            'scale_ar': {r[0]: r[4] for r in rows('Index fields') if r[0]},
            '_file': path.name}


# ---------------------------------------------------------------------------
# 2. Forms and filling
# ---------------------------------------------------------------------------
def words(n: int) -> str:
    return WORDS[n] if 0 <= n <= 20 else str(n)


def _form(n: int) -> str:
    return 'one' if n == 1 else 'two' if n == 2 else 'several'


def english(code: str, form: str) -> str:
    t = texts()[code]['en']
    if form == 'one' and 'one' in t:
        return t['one']
    out = t['main']
    for old, new in EDITS.get((code, form), []):
        if old not in out:
            raise ValueError(f'Texts file, {code}: "{old}" not found; the edit for the {form} form needs a review.')
        out = out.replace(old, new)
    return out


def arabic(code: str, form: str) -> str:
    t = texts()[code]['ar']
    for f in ([form] + (['several'] if form == 'two' else []) + ['several', 'one', 'two']):
        if f in t:
            return t[f]
    return ''


def _fill(template: str, values: dict, numbers_in_words: bool) -> str | None:
    """Placeholders filled; numbers in words (English) or figures; a capital at the start of a sentence.
    None when a value is missing (a name without Arabic)."""
    out = []
    for i, piece in enumerate(re.split(r'\{([^}]+)\}', template)):
        if i % 2 == 0:
            out.append(piece)
            continue
        v = values[piece]
        if v is None or v == '':
            return None
        if isinstance(v, int):
            v = words(v) if numbers_in_words else str(v)
            before = ''.join(out).rstrip()
            if numbers_in_words and (not before or before.endswith('.')):
                v = v[:1].upper() + v[1:]
        out.append(str(v))
    return ''.join(out)


def _sentence(code: str, n: int, values: dict, *, en_form: str | None = None) -> tuple[str, str | None]:
    form = en_form or _form(n)
    en = _fill(english(code, form), values['en'], True)
    ar = _fill(arabic(code, _form(n)), values['ar'], False)
    return en, ar


# ---------------------------------------------------------------------------
# 3. The conclusion of a country
# ---------------------------------------------------------------------------
def _pillar_rule(rows: pd.DataFrame) -> tuple[str, int, list[tuple[str, int, int]]]:
    """C10 rule on the country's rows in the six boxes (column pillar): ('C10b' | 'C10' | 'C10a' | '', n, pillars).
    A pillar qualifies when it holds at least 2 indicators outside box 1 and more than half of them, or when more
    than half of its own indicators are outside box 1; at most two, by count then pillar order."""
    out = rows[rows['page_category'] != 'A']
    n = len(out)
    if n < 2:                                        # one indicator: no form of C10-C10b reads right (open point)
        return '', n, []
    per = [(p, int((g['page_category'] != 'A').sum()), len(g), g['pillar_order'].iloc[0])
           for p, g in rows.groupby('pillar', sort=False)]
    if out['pillar'].nunique() == 1:
        p, k, size, _ = next(x for x in per if x[0] == out['pillar'].iloc[0])
        return 'C10b', n, [(p, k, size)]
    q = sorted((x for x in per if (x[1] >= 2 and x[1] > n / 2) or x[1] > x[2] / 2), key=lambda x: (-x[1], x[3]))[:2]
    return {0: '', 1: 'C10', 2: 'C10a'}[len(q)], n, [(p, k, size) for p, k, size, _ in q]


def conclusion(iso: str, rows: pd.DataFrame, *, index_key: str, edition) -> list[dict]:
    """Rows of Page texts for one country. rows: the country's Cells rows in the six boxes, with the columns
    pillar, pillar_order and source_type of Indicators."""
    nm = names()
    c_en, c_ar = nm['country'].get(iso, (None, None))
    if not c_en:
        raise ValueError(f'Reference inputs: no country {iso}')
    c_en = ('the ' if iso in WITH_THE else '') + c_en
    i_en, i_ar = nm['index'].get(index_key, (None, None))
    if not i_en:
        i_en = index_key.rsplit('_', 1)[0]
    base = {'en': {'country': c_en, 'index': i_en, 'edition': str(edition)},
            'ar': {'country': c_ar, 'index': i_ar, 'edition': str(edition)}}
    box = rows['page_category']
    count = lambda c: int((box == c).sum())
    a, N = count('A'), len(rows)

    def vals(**kw):
        return {lang: {**base[lang], **{k: (v[lang] if isinstance(v, dict) else v) for k, v in kw.items()}}
                for lang in ('en', 'ar')}

    out = []

    def add(place, parts):
        if parts:
            ar = [p[2] for p in parts]
            out.append({'ISO': iso, 'place': place, 'codes': ' '.join(p[0] for p in parts),
                        'english': ' '.join(p[1] for p in parts),
                        'arabic': ' '.join(ar) if all(ar) else ''})

    def s(code, n, en_form=None, **kw):
        return (code, *_sentence(code, n, vals(n=n, **kw), en_form=en_form))

    add('conclusion_title', [s('F2', 0)])
    main = 'C3' if a == 0 else 'C2' if a == N else 'C1'
    add('conclusion_main', [s(main, a, en_form='main', a=a, N=N)])

    box1 = rows[box == 'A']
    add('conclusion_violet', [s(code, int((box1['source_type'] == st).sum()), N=int((box1['source_type'] == st).sum()),
                                m=a) for st, code in VIOLET if (box1['source_type'] == st).any()])

    body = []
    later1 = box1[box1['later_at_source'] == 'yes']
    if len(later1):
        n = len(later1)
        body.append(s('C4', n, en_form='main' if n == 1 else 'several',
                      year=int(pd.to_numeric(later1['latest_year_at_source']).max())))
    behind = rows[(box == 'B') & (rows['b_reason'] == 'behind')]
    if len(behind):
        n, k = len(behind), int((behind['later_at_source'] == 'yes').sum())
        body.append(s('C5', n))
        if k == n:
            body.append(s('C5a', n))
        elif k == 0:
            body.append(s('C5b', n))
        else:
            body.append(s('C5c', n, en_form='main', k=k, m=n - k))
    common = rows[(box == 'B') & (rows['b_reason'] == 'common_old')]
    if len(common):
        body.append(s('C5d', len(common)))
    for b, code in BOX_CODES:
        n = count(b)
        if n:
            if code == 'C8' and (rows.loc[box == 'D', 'declared'] == 'estimate').all():
                code = 'X3'
            body.append(s(code, n))
    rule, n, q = _pillar_rule(rows)
    if rule == 'C10b':
        p, k, size = q[0]
        en_form = 'main' if n == 2 else 'several'
        code, en, ar = s('C10b', n, en_form=en_form, k=k, p=size, pillar={'en': p, 'ar': None})
        if p.endswith('Index'):                        # data map: "the {name}" without "pillar"
            en = en.replace(f'the {p} pillar', f'the {p}')
        body.append((code, en, ar))
    elif rule == 'C10':
        p, k, size = q[0]
        body.append(s('C10', n, en_form='one' if k == 1 else 'main', k=k, p=size, pillar={'en': p, 'ar': None}))
    elif rule == 'C10a':
        (p1, k1, s1), (p2, k2, s2) = q
        body.append(s('C10a', n, en_form='one' if k1 == 1 else 'main', k1=k1, p1=s1, k2=k2, p2=s2,
                      pillar1={'en': p1, 'ar': None}, pillar2={'en': p2, 'ar': None}))
    add('conclusion_body', body)
    return out


def page_texts(cells: pd.DataFrame, indicators: pd.DataFrame, countries: pd.DataFrame, *, index_key: str,
               edition) -> pd.DataFrame:
    """Sheet Page texts: the conclusion of every country the edition covers."""
    ind = indicators.set_index('KPI')
    rows = cells[cells['page_category'].isin(['A', 'B', 'C', 'F', 'D', 'G'])].copy()
    rows['source_type'] = rows['KPI'].map(ind['source_type']).fillna('')
    rows['pillar'] = rows['KPI'].map(ind['pillar'])
    flat = rows['pillar'].isna() | (rows['pillar'].astype(str).str.strip() == '')
    if flat.any():                                   # flat index: the index is its one pillar
        short = names()['index'].get(index_key, (None,))[0] or index_key.rsplit('_', 1)[0]
        rows.loc[flat, 'pillar'] = short
    rows['pillar_order'] = pd.to_numeric(rows['KPI'].map(ind['pillar_order']), errors='coerce').fillna(0)
    if index_key not in names()['index']:
        warnings.warn(f'Page texts: {index_key} is not in the reference inputs (sheet Indices); '
                      f'{{index}} is written "{index_key.rsplit("_", 1)[0]}".')
    out = []
    for iso in countries.loc[countries['in_edition'] == 'yes', 'ISO']:
        out += conclusion(iso, rows[rows['ISO'] == iso], index_key=index_key, edition=edition)
    return pd.DataFrame(out, columns=TEXT_COLS)


def made_by() -> str:
    return f"texts {texts()['_file']}; names {names()['_file']}"
