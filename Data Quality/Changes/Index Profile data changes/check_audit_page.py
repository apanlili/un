"""Check the Index Data Audit workbooks (Profile_Input_ISPAR_v2_<index>.xlsx, utils/audit_page.py).

1. Test cases of the package of 8 Dec 2026 (sheet Boxes): for each plan page found among the workbooks, the six box
   counts, the number of indicators and the count of line F4 (box-1 and box-2 indicators with later_at_source yes),
   computed from the sheet Cells as the page counts them; a score-only case must have page = score-only notice.
2. Columns: every column of every sheet is described in the sheet Columns, and the columns with a closed list of
   values (audit_page.ALLOWED: page, page_category, b_reason, flags, source_type ...) hold only those values.
3. With --release <folder of expected_<edition>.csv>: every column of the sheet Cells that the release cells file
   also has, row by row, for the countries of the workbook (numbers to 1e-9, text as text, empty = empty; short_series True/False of the release
   = yes/empty of the workbook).
4. Texts: for each plan page found among the workbooks, every text of the sheet Expected texts of the test cases
   (all the coded texts of the page, in English) must be a text of the page as the web team builds it: the cells of
   the workbook, plus what the page adds itself (as_shown): the fixed texts and table headers of the texts file, the
   templates filled from the sheets Countries and Edition, the tree counts (S1b) counted from the Tree rows, the
   label of each label_code.

Usage:  python check_audit_page.py <folder of the workbooks> [--cases <test cases xlsx>] [--release <folder>]
Exit code 0 when everything compared agrees.
"""
import argparse
import re
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))                     # Data Quality: utils.audit_page
from utils.audit_page import ALLOWED  # noqa: E402
from utils import audit_view as av  # noqa: E402
CASES = (HERE / 'Index_Data_Audit latest update' / 'Platform package - Index Data Audit page (2026-12-08)'
         / '2 Page plan and tests' / 'Index_Data_Audit_page_test_cases_2026-12-08.xlsx')
BOXES = ['A', 'B', 'C', 'F', 'D', 'G']
PAGE_SHEETS = ['Countries', 'Page texts', 'Tree', 'Box tables', 'Recent', 'Years', 'Pillars', 'Compare']
TABLE_HEADER = {'Recent': 'T6', 'Years': 'T7', 'Pillars': 'T8', 'Compare': 'T9'}
COUNT_OF = dict(zip(BOXES, ['n_accurate_timely', 'n_more_recent_data', 'n_check_figure', 'n_unused_figures',
                            'n_replace_estimates', 'n_produce_data']))


def text(v) -> str:
    return '' if v is None or (isinstance(v, float) and pd.isna(v)) or v is pd.NA else str(v).strip()


def load(folder: Path) -> dict:
    """{index_key: {'edition': row, 'cells': frame or None, 'file': path}} of the workbooks in folder."""
    out = {}
    for f in sorted(folder.glob('Profile_Input_ISPAR_v2_*.xlsx')):
        if f.name.startswith('~$'):
            continue
        sheets = pd.ExcelFile(f).sheet_names
        e = pd.read_excel(f, sheet_name='Edition', dtype=str, keep_default_na=False).iloc[0]
        cells = (pd.read_excel(f, sheet_name='Cells', dtype=str, keep_default_na=False) if 'Cells' in sheets else None)
        page = {s: pd.read_excel(f, sheet_name=s, dtype=str, keep_default_na=False) for s in PAGE_SHEETS if s in sheets}
        out[e['index_key']] = {'edition': e, 'cells': cells, 'page': page, 'file': f}
    return out


def check_cases(books: dict, cases_path: Path) -> bool:
    cases = pd.read_excel(cases_path, sheet_name='Boxes', dtype=object)
    ok, n = True, 0
    print(f'Test cases: {cases_path.name}')
    for r in cases.itertuples(index=False):
        case, page, kind = r[0], str(r[1]), str(r[2])
        iso, key = page.split('_', 1)
        if key not in books:
            print(f'  case {case} {page}: no workbook for {key}, not checked')
            continue
        n += 1
        b = books[key]
        if 'notice' in kind:
            got = b['edition']['page']
            good = got == 'score-only notice'
            print(f"  case {case} {page}: page = {got} -> {'OK' if good else 'DIFFERENT'}")
            ok &= good
            continue
        c = b['page'].get('Countries')                     # the counts the page reads
        c = c[(c['ISO'] == iso) & (c['lang'] == 'en')] if c is not None else c
        if c is None or c.empty:
            got = [0] * 8
        else:
            r0 = c.iloc[0]
            got = ([int(r0['n_in_boxes'])] + [int(r0[COUNT_OF[k]]) for k in BOXES]
                   + [int(r0['n_later_at_source'])])
        exp = [int(r[3])] + [int(r[4 + i]) for i in range(6)]
        exp.append(int(r[10]) if not pd.isna(r[10]) else 0)
        good = got == exp
        print(f"  case {case} {page}: N, A, B, C, F, D, G, F4 expected {exp}, workbook {got} -> "
              f"{'OK' if good else 'DIFFERENT'}")
        ok &= good
    print(f'  {n} cases checked')
    return ok


def _norm(t: str) -> str:
    t = t.replace('\u2019', "'").replace('\u2018', "'").replace('\u201c', '"').replace('\u201d', '"')
    return ' '.join(t.split())


def as_shown(page: dict, edition: pd.Series, iso: str, lang: str = 'en') -> dict:
    """The page sheets of one country with what the web team adds: the header row of each table, the label texts,
    the S3a after the year of Recent, the tree counts and box titles, and the fixed and template texts as rows of
    Page texts. This is the web team's part, done here to check that the workbook gives it all it needs."""
    T = av.text
    out = {k: v[(v['ISO'] == iso) & (v['lang'] == lang)].copy() for k, v in page.items()}
    cty = out['Countries'].iloc[0]
    c_in, c_start = cty['country_in_text'], cty['country']
    ed = edition['edition']
    b = {'country': c_in, 'index': edition['index_name'], 'edition': ed,
         'index full name': edition['index_full_name']}
    rows = []

    def add(place, t_):
        if t_:
            rows.append({'ISO': iso, 'lang': lang, 'section': 'web', 'place': place, 'text': t_})
    add('title', av.fill(T('F1', lang), {**b, 'country': c_start}, lang))
    add('selector_note', T('X7', lang))
    add('heading', av.fill(T('F2', lang), b, lang))
    add('foot', T('F7', lang))
    if edition['page'] == 'score-only notice':          # the notice: F1, F2 (templates), its texts as written, F7
        pt = out.get('Page texts', pd.DataFrame())
        return {'Countries': out['Countries'], 'Page texts': pd.concat([pt, pd.DataFrame(rows)], ignore_index=True)
                .fillna('')}
    n = {k: int(cty[COUNT_OF[k]]) for k in BOXES}
    N, later = int(cty['n_in_boxes']), int(cty['n_later_at_source'])
    for k in ('Box tables', 'Recent', 'Years', 'Tree'):
        if 'label_code' in out[k]:
            out[k]['label'] = out[k]['label_code'].map(lambda c: T(c, lang) if c else '')
    if not out['Recent'].empty:
        out['Recent']['latest_year_at_source'] = out['Recent']['latest_year_at_source'] + ' ' + T('S3a', lang)
    heads = []
    for name, code in TABLE_HEADER.items():
        if not out[name].empty:
            hs = av.header_titles(code, lang, c_in, 4 if name == 'Years' else None)
            heads.append(hs + ([T('Y12', lang)] if name == 'Years' else []))
    for box in ['B', 'C', 'F', 'D', 'G']:
        if n[box]:
            heads.append(av.header_titles(av.HEADER[box], lang, c_in) + [T('Y12', lang)])
    hdr = pd.DataFrame([{'ISO': iso, 'lang': lang, 'kind': 'header', **{f'c{i}': h for i, h in enumerate(hs, 1)}}
                        for hs in heads]).fillna('')
    out['Headers'] = hdr
    t = out['Tree'].reset_index(drop=True)                 # S1b: group the rows by their levels
    t['box_title'] = t['box'].map(lambda x: '' if x == '1' else av.box_title(BOXES[int(x) - 1], lang))
    levels = [c for c in t.columns if c.startswith('level_')]
    counts = {}
    for _, r in t.iterrows():
        path = [r[c] for c in levels if r[c]]
        for i in range(1, len(path) + 1):
            c = counts.setdefault(tuple(path[:i]), [0, 0])
            c[0] += 1
            c[1] += r['box'] == '1'
    out['Tree nodes'] = pd.DataFrame(
        [{'ISO': iso, 'lang': lang, 'node': f"{k[-1]} " + av.fill(T('S1b', lang, a), {'k': str(a), 'n': str(n_)}, lang)}
         for k, (n_, a) in counts.items()], columns=['ISO', 'lang', 'node'])
    out['Tree'] = t
    add('legend', T('F3', lang))
    for box in BOXES:                                    # the six boxes: title and line are fixed
        add('box_title', av.box_title(box, lang))
        add('box_line', av.box_title(box, lang, part=1))
    if later:
        add('later_line', av.fill(T('F4', lang), {'n': str(later)}, lang))
        add('title', av.fill(T('S3', lang), {'n': str(later)}, lang))
    f6 = T('F6', lang).split(' | ')
    add('meta_link', f6[1] if len(f6) > 1 else '')
    add('button', T('F5', lang))
    add('heading', T('S0', lang))
    add('title', av.fill(T('S1', lang), {'a': str(n['A']), 'N': str(N)}, lang))
    add('caption', T('S1a', lang))
    add('link', T('S1a', lang, part=1))
    for box in ['B', 'C', 'F', 'D', 'G']:
        if not n[box]:
            continue
        add('title', av.fill(T('S2', lang), {'box title': av.box_title(box, lang), 'n': str(n[box])}, lang))
        add('link', av.fill(T('S2', lang, n[box], part=1), {'n': str(n[box])}, lang))
        if box in av.EXPLAIN:
            add('explanation', av.fill(T(av.EXPLAIN[box], lang), b, lang))
    add('title', av.fill(T('S4', lang), {'N': str(N)}, lang))
    add('caption', av.fill(T('S4a', lang), b, lang))
    add('link', av.fill(T('S4a', lang, part=1), {'N': str(N)}, lang))
    add('years_line', av.fill(T('Y10', lang), {'first_year': edition['first_year_used'],
                                               'last_year': edition['last_year_used']}, lang))
    if not out['Pillars'].empty:
        add('title', T('S5', lang))
        add('link', T('S5a', lang))
    add('title', av.fill(T('S6', lang), b, lang))
    add('caption', T('S6a', lang))
    pt = out['Page texts']
    out['Page texts'] = pd.concat([pt, pd.DataFrame(rows)], ignore_index=True).fillna('')
    return out


def _fields(sheet: str, r) -> list[str]:
    """The columns of a table row in the order of its header code (c1, c2 ... for the header rows built here)."""
    if sheet == 'Box tables':
        return av.TABLE_FIELDS[av.HEADER[BOXES[int(r['box']) - 1]]]
    if sheet in av.TABLE_CODE:
        return av.TABLE_FIELDS[av.TABLE_CODE[sheet]]
    return [f'c{i}' for i in range(1, 9)]


def _candidates(page: dict, iso: str, date: str) -> set[str]:
    """Every English text of the country's page as the plan writes it: each cell, a table row joined by " | ", a
    name with its label, a tree node with its count, the main sentence with its violet sentences, the meta line."""
    out = set()
    for name, df in page.items():
        d = df[(df['ISO'] == iso) & (df['lang'] == 'en')]
        for _, r in d.iterrows():
            cells = [v for k, v in r.items() if k not in ('ISO', 'lang', 'order', 'kind', 'box', 'depth', 'codes',
                                                         'section', 'place', 'bold', 'KPI', 'label_code')
                     and not k.startswith('chart_') and v]
            out |= set(cells)
            cells = cells + [x for v in cells for x in str(v).split('\n')]  # a notice body: a paragraph per line
            out |= set(cells)
            for v in cells:                          # a cell of two sentences the plan lists apart; Y13 is new (8 Dec)
                out |= set(re.split(r'(?<=\.) ', v))
                out.add(re.sub(r'\.? ?The source reports the same figure since \d{4}\.', '', v).strip())
                out.add(re.sub(r'(\. )?The international source has (one figure|figures) for [^.]*\.', '', v).strip())
            cs = [r[c] for c in _fields(name, r) if c in r and r[c]]
            if cs:
                out.add(' | '.join(cs))
            if 'indicator' in r and r.get('label') and name != 'Tree':
                out.add(r['indicator'] + r['label'])
            if name == 'Tree' and r.get('label'):
                out.add(r['indicator'] + r['label'])
        if name == 'Page texts':
            t = d.set_index('place')['text'] if not d.empty else {}
            conc = d[d['section'] == 'conclusion'].set_index('place')['text']
            out.add(' '.join(x for x in (conc.get('main', ''), conc.get('violet', '')) if x))
            fr = d[d['section'] == 'frame'].set_index('place')['text']
            link = d[d['place'] == 'meta_link']['text']
            meta = fr.get('meta', '').replace(date, '30 November 2026')
            for m in (meta, re.sub(r'(publish national data) \(.*\)$', r'\1', meta)):
                out.add(f"{m} | {link.iloc[0] if len(link) else ''}")
    return {_norm(x) for x in out}


def check_texts(books: dict, cases_path: Path) -> bool:
    """Every text of the test cases (sheet Expected texts) is a text of the workbook, as the page shows it."""
    exp = pd.read_excel(cases_path, sheet_name='Expected texts', dtype=str, keep_default_na=False)
    ok, total, same = True, 0, 0
    print('Texts (every text of the test cases, against the page sheets):')
    for page, rows in exp.groupby(exp.columns[1], sort=False):
        iso, key = page.split('_', 1)
        b = books.get(key)
        if not b or not b['page']:
            continue
        if 'Countries' not in b['page'] or b['page']['Countries'].query('ISO == @iso').empty:
            print(f'  {page}: no row for {iso}')
            ok = False
            continue
        shown = as_shown(b['page'], b['edition'], iso)
        cand = _candidates(shown, iso, str(b['edition'].get('profile_date_text', '')))
        miss = [(c, t) for c, t in zip(rows.iloc[:, 3], rows.iloc[:, 4]) if _norm(t) not in cand]
        total += len(rows)
        same += len(rows) - len(miss)
        ok &= not miss
        print(f'  {page}: {len(rows) - len(miss)} of {len(rows)} equal')
        for c, t in miss[:12]:
            print(f'    {c}: {t[:150]}')
        if len(miss) > 12:
            print(f'    ... and {len(miss) - 12} more')
    print(f'  {same} of {total} texts equal')
    return ok


def check_columns(books: dict) -> bool:
    ok, bad = True, []
    for key, b in books.items():
        x = pd.ExcelFile(b['file'])
        cols = pd.read_excel(x, 'Columns', dtype=str, keep_default_na=False)
        described = set(zip(cols['Sheet'], cols['Column']))
        for s in x.sheet_names:
            if s in ('Read me', 'Columns'):
                continue
            df = pd.read_excel(x, s, dtype=str, keep_default_na=False)
            for c in df.columns:
                if (s, c) not in described:
                    bad.append(f'{key} {s}.{c}: not in the sheet Columns')
                if c in ALLOWED:
                    extra = sorted(set(df[c]) - set(ALLOWED[c]))
                    if extra:
                        bad.append(f'{key} {s}.{c}: values not allowed {extra[:5]}')
        empty = cols[(cols['Meaning'] == '') | (cols['Values'] == '')]
        bad += [f'{key} Columns: {r.Sheet}.{r.Column} has an empty cell' for r in empty.itertuples()]
    print(f"Columns: {len(books)} workbooks, {'every column described, values allowed' if not bad else 'PROBLEMS'}")
    for m in bad[:20]:
        print('  ' + m)
    return not bad


def check_release(books: dict, folder: Path) -> bool:
    ok = True
    for key, b in books.items():
        f = folder / f'expected_{key}.csv'
        if b['cells'] is None or not f.is_file():
            continue
        exp = pd.read_csv(f, dtype=str, keep_default_na=False)
        if 'short_series' in exp.columns:
            exp['short_series'] = exp['short_series'].map(lambda v: 'yes' if v.strip().lower() == 'true' else '')
        cells = b['cells']
        exp = exp[exp['ISO'].isin(set(cells['ISO']))]          # the workbook keeps the countries of its pages
        j = exp.merge(cells, on=['ISO', 'KPI'], how='outer', suffixes=('', '_wb'), indicator=True)
        both = j[j['_merge'] == 'both']
        print(f"Release {f.name}: rows expected {len(exp)}, workbook {len(cells)}, in both {len(both)}")
        ok &= len(both) == len(exp) == len(cells)
        for c in [c for c in exp.columns if c in cells.columns and c not in ('ISO', 'KPI')]:
            e, o = both[c].map(text), both[c + '_wb'].map(text)
            en, on = pd.to_numeric(e, errors='coerce'), pd.to_numeric(o, errors='coerce')
            same = (e == o) | ((en - on).abs() <= 1e-9 * en.abs().clip(lower=1))
            same |= e.str.lower().isin(['true', 'false']) & (e.str.lower() == o.str.lower())
            if not same.all():
                ok = False
                d = both.loc[~same, ['ISO', 'KPI', c, c + '_wb']]
                print(f'  {c}: {len(d)} differ; first: {d.head(5).values.tolist()}')
    return ok


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('folder', type=Path)
    p.add_argument('--cases', type=Path, default=CASES)
    p.add_argument('--release', type=Path)
    a = p.parse_args(argv)
    books = load(a.folder)
    print(f"Workbooks: {len(books)} in {a.folder} ({', '.join(books)})")
    ok = check_cases(books, a.cases)
    ok &= check_texts(books, a.cases)
    ok &= check_columns(books)
    if a.release:
        ok &= check_release(books, a.release)
    print('\nRESULT:', 'PASS' if ok else 'DIFFERENCES')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
