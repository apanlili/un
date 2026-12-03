"""
Index Data Audit page: the texts of the page that change with the country, the index or the figures, written in full,
so that the page shows these cells as they are. Static texts (box titles and lines, section titles, captions without a
country, links such as "Show the n indicators", column headers) are not written here: the page holds them (decision of
1 Dec 2026).

Used by the v2 cells ("Country Profile Input into ISPAR v2") of 'Metadata Automation v1.5.ipynb' and v1.6.

Wording: Changes/Index Profile data changes/email_11-24/Index_Data_Audit_page_texts_2026-11-23_v5.docx, column
"Validated text (20 Nov)". The text ID of the texts file is given beside each template (C1, E2, Y4 ...). Section 10 of
that file (X, ST, SO) is provisional until the DQP validates it. To change a word, change the template here and re-run.

Rules of the texts file applied here:
    numbers from one to twenty in words, above in figures; a sentence never starts with a figure
    UN short names; "the" before some names in running text (THE_ISO, to be confirmed by the DQP)
    a sentence shows only when its count is above zero

Outputs
    add_row_texts(tbl)            -> Older data table + ROW_TEXT_COLS (one text per indicator row)
    structure_texts(...)          -> sheet 'Structure texts' (country x node of the index structure: tree, pillar headers, T8)
    page_texts(...)               -> sheet 'Page texts' (one row per country: title, conclusion, section titles ...)
    group_texts(gc)               -> Group comparison + label and rounded shares as text
    index_names(...)              -> index_short, edition, index_full_name (Index info)
    v2_workbook(...)              -> the sheets of the v2 workbook: Read me, Country, Indicators, Structure, Groups,
                                     Index, Coverage (one sheet per level of detail, columns in page order)
"""
from __future__ import annotations

import datetime
import re
from pathlib import Path

import pandas as pd

CATS = ['A', 'B', 'C', 'F', 'D', 'G']
NOT_COMPARED = 'not_compared'
SCORE_ONLY_TYPE = 'published_score_only'
BOX_TITLE = {'A': 'Accurate and timely', 'B': 'Provide more recent data', 'C': 'Check the figure used',
             'F': 'Follow up on unused figures', 'D': 'Replace the estimates', 'G': 'Produce the data'}

# UN short names of the ESCWA members (M49); "the" in running text for THE_ISO (texts file: the Sudan, the Comoros,
# the Syrian Arab Republic, the United Arab Emirates). To be confirmed by the DQP (gap G2).
UN_SHORT_NAME = {
    'DZA': 'Algeria', 'BHR': 'Bahrain', 'COM': 'Comoros', 'DJI': 'Djibouti', 'EGY': 'Egypt', 'IRQ': 'Iraq',
    'JOR': 'Jordan', 'KWT': 'Kuwait', 'LBN': 'Lebanon', 'LBY': 'Libya', 'MRT': 'Mauritania', 'MAR': 'Morocco',
    'OMN': 'Oman', 'PSE': 'State of Palestine', 'QAT': 'Qatar', 'SAU': 'Saudi Arabia', 'SOM': 'Somalia',
    'SDN': 'Sudan', 'SYR': 'Syrian Arab Republic', 'TUN': 'Tunisia', 'ARE': 'United Arab Emirates', 'YEM': 'Yemen'}
THE_ISO = {'SDN', 'COM', 'SYR', 'ARE'}

ROW_TEXT_COLS = ['year_used_text', 'comparison_text', 'short_series_note', 'index_value_text', 'closest_figure_text',
                 'latest_figure_text', 'reference_years_text', 'reference_years_pct_text', 'year_bar_label',
                 'tree_label', 'source_type_tag']

_WORDS = ('zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen '
          'seventeen eighteen nineteen twenty').split()


# ---------------------------------------------------------------------------
# small helpers
# ---------------------------------------------------------------------------
def words(n: int) -> str:
    """One to twenty in words, above in figures."""
    n = int(n)
    return _WORDS[n] if 0 <= n <= 20 else str(n)


def cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def country_name(iso: str, fallback) -> str:
    """Name for titles and table cells."""
    return UN_SHORT_NAME.get(iso, str(fallback))


def country_in_text(iso: str, fallback) -> str:
    """Name in running text ('the Sudan')."""
    name = country_name(iso, fallback)
    return f'the {name}' if iso in THE_ISO else name


def pillar_in_text(name: str) -> str:
    """'the {pillar} pillar'; a name ending in 'Index' -> 'the {name}'; 'SDGn - X' -> 'Goal n: X' (technical note 2.2)."""
    m = re.match(r'^SDG\s*(\d+)\s*-\s*(.+)$', str(name))
    name = f'Goal {m.group(1)}: {m.group(2)}' if m else str(name)
    return f'the {name}' if name.endswith('Index') else f'the {name} pillar'


def fmt_index_value(v) -> str:
    return '' if pd.isna(v) else f'{float(v):.2f}'


def fmt_source_value(v) -> str:
    """Source figure, at most two decimals, trailing zeros dropped (0.1 stays 0.1: the source has one decimal)."""
    if pd.isna(v):
        return ''
    s = f'{round(float(v), 2):.2f}'.rstrip('0').rstrip('.')
    return s if s not in ('-0', '') else '0'


def _year(v) -> str:
    return '' if pd.isna(v) else str(int(v))


def _ref_first(ref) -> int | None:
    m = re.match(r'\s*(\d{4})', str(ref)) if pd.notna(ref) else None
    return int(m.group(1)) if m else None


def _counted(rows: pd.DataFrame) -> pd.DataFrame:
    """Rows that enter the counts (same rule as the v2 code): one of the six categories. A published_score_only
    indicator is counted like the others (DQP Batch 6, rule BOX-COUNT-ALL-INDICATORS-2026-11-24). No effect on v1.5,
    where no indicator carries that source type."""
    return rows[rows['page_category'].isin(CATS)]


# ---------------------------------------------------------------------------
# index names
# ---------------------------------------------------------------------------
_FOLDER = re.compile(r'(?:^|[\\/])\d{4} ([^\\/]+?) - ([^\\/]+)(?:[\\/]|$)')


def index_names(index_edition: str, paths=()) -> dict:
    """index_short and edition from 'GII_2026'; index_full_name from the UCE folder name of any input path
    ('02 Indices/0007 GII - Global Innovation Index/...'). Empty full name when no path has it (gap G1)."""
    short, _, edition = str(index_edition).rpartition('_')
    if not short:
        short, edition = str(index_edition), ''
    full = ''
    for p in paths:
        m = _FOLDER.search(str(p)) if p else None
        if m:
            full = m.group(2).strip()
            break
    if not full:
        print(f"Page texts: no index full name found in the input paths -> page_title uses '{short}' (gap G1)")
    return {'index_short': short, 'edition': edition, 'index_full_name': full}


# ---------------------------------------------------------------------------
# indicator rows (Older data table)
# ---------------------------------------------------------------------------
def _comparison_text(r, country) -> str:
    """Column "Comparison with other countries" of the year table (Y1-Y8; Y3 never shows: no field for averages)."""
    cat = r['page_category']
    if cat == 'A':
        if bool(r['later_at_source']) and pd.notna(r['latest_year_at_source']):
            return f"Same year as most countries; {_year(r['latest_year_at_source'])} is also available from the international source"   # Y2
        return 'Same year as most countries'                                                                                      # Y1
    if cat == 'B':                                                                                                                # Y4
        first = _ref_first(r['reference_years'])
        if first is None or pd.isna(r['year_used']):
            return ''
        n = first - int(r['year_used'])
        return 'One year older than the year used for most countries' if n == 1 else \
            f'{cap(words(n))} years older than the year used for most countries'
    if cat == 'C':                                                                                                                # Y5
        return (f"The value used is not in the international source’s data for {country} (closest figure: "
                f"{fmt_source_value(r['closest_value_at_source'])} in {_year(r['closest_year_at_source'])})")
    if cat == 'D':                                                                                                                # Y6
        n = int(r['years_at_source']) if pd.notna(r['years_at_source']) else 0
        if n == 0 or pd.isna(r['latest_year_at_source']):
            return 'Probably estimated by the publisher; no figure is available from the international source'
        return (f"Probably estimated by the publisher; the international source’s latest figure is for "
                f"{_year(r['latest_year_at_source'])} ({words(n)} year{'' if n == 1 else 's'} of data)")
    if cat == 'F':                                                                                                                # Y7
        return f"The international source has a figure (latest year: {_year(r['latest_year_at_source'])}), but the index shows none"
    if cat == 'G':                                                                                                                # Y8
        return 'No figure in the index or from the international source'
    return ''


def _year_used_text(r) -> str:
    """Column "Year used for {country}" (Y9)."""
    return {'A': _year(r['year_used']), 'B': _year(r['year_used']), 'C': 'Not found', 'D': 'Estimate',
            'F': '—', 'G': '—'}.get(r['page_category'], '')


def _short_series_note(r, country) -> str:
    """X1 / X2 (provisional): note under the indicator name when the source has a short series for the country."""
    if not bool(r['short_series']):
        return ''
    n = int(r['years_at_source'])
    if n == 1:
        return f"The international source has one figure for {country}, for {_year(r['first_year_at_source'])}."
    return f"The international source has figures for {country} for {words(n)} years, the first for {_year(r['first_year_at_source'])}."


def _bar_label(dist) -> str:
    """Label under the year bar: the first three years of year_distribution, rounded."""
    parts = re.findall(r'(\d{4}): ([\d.]+)%', str(dist)) if pd.notna(dist) else []
    return ', '.join(f'{y}: {int(float(p) + 0.5)}%' for y, p in parts[:3])


SOURCE_TYPE_TAG = {'survey_national_respondents': 'Survey of national respondents',        # ST1 (provisional)
                   'assessed_by_publisher': 'Assessed by the publisher'}                     # ST2 (provisional)


def add_row_texts(tbl: pd.DataFrame) -> pd.DataFrame:
    """Older data table + ROW_TEXT_COLS. Rows not compared get empty texts."""
    t = tbl.copy()
    rows = []
    for r in t.to_dict('records'):
        c = country_in_text(r['ISO'], r['Country'])
        compared = r['page_category'] in CATS
        pct = r['reference_years_pct']
        rows.append({
            'year_used_text': _year_used_text(r) if compared else '',
            'comparison_text': _comparison_text(r, c) if compared else '',
            'short_series_note': _short_series_note(r, c) if compared else '',
            'index_value_text': fmt_index_value(r['index_value']),
            'closest_figure_text': (f"{fmt_source_value(r['closest_value_at_source'])} ({_year(r['closest_year_at_source'])})"
                                    if pd.notna(r['closest_value_at_source']) else ('—' if r['page_category'] == 'D' else '')),
            'latest_figure_text': (f"{fmt_source_value(r['latest_value_at_source'])} ({_year(r['latest_year_at_source'])})"
                                   if pd.notna(r['latest_value_at_source']) else ''),
            'reference_years_text': str(r['reference_years']).replace('-', '–') if pd.notna(r['reference_years']) else '',
            'reference_years_pct_text': f'{int(float(pct) + 0.5)}%' if pd.notna(pct) else '',
            'year_bar_label': _bar_label(r['year_distribution']),
            'tree_label': BOX_TITLE[r['page_category']] if r['page_category'] in CATS and r['page_category'] != 'A' else '',
            'source_type_tag': SOURCE_TYPE_TAG.get(r['source_type'], ''),
        })
    return pd.concat([t.reset_index(drop=True), pd.DataFrame(rows, columns=ROW_TEXT_COLS)], axis=1)


# ---------------------------------------------------------------------------
# pillars named in the conclusion (C10 rule)
# ---------------------------------------------------------------------------
def qualifying_pillars(rows: pd.DataFrame) -> list[tuple]:
    """(k, pillar, p, pillar_ID) for at most two pillars, larger k first. Rule of text C10: a pillar qualifies when it
    holds at least 2 indicators outside box 1 and more than half of them, or when more than half of its own
    indicators are outside box 1. rows = counted rows of one country. Indicators with no pillar (placed directly under
    the index) count in the indicators that need action but belong to no pillar."""
    need = int((rows['page_category'] != 'A').sum())
    rows = rows.dropna(subset=['pillar'])
    out = []
    for (pid, name), g in rows.groupby(['pillar_ID', 'pillar']):
        k, p = int((g['page_category'] != 'A').sum()), len(g)
        if (k >= 2 and k > need / 2) or k > p / 2:
            out.append((k, name, p, pid))
    return sorted(out, key=lambda x: (-x[0], x[1]))[:2]


# ---------------------------------------------------------------------------
# conclusion (C1-C10)
# ---------------------------------------------------------------------------
def conclusion(rows: pd.DataFrame, iso, country, idx, edition) -> tuple[str, str]:
    """(title, body) of "What this means for {country}". body: the main sentence (C1/C2/C3), a blank line, then the
    sentences C4-C10 that apply, in that order. The page shows the first paragraph in large type."""
    c = country_in_text(iso, country)
    cnt = rows['page_category'].value_counts()
    a, N = int(cnt.get('A', 0)), len(rows)
    n = {k: int(cnt.get(k, 0)) for k in CATS}
    title = f'What this means for {c}'                                                                      # F2
    if a == N:
        main = f'The result of {c} in the {idx} {edition} uses accurate and timely data for all {words(N)} indicators.'   # C2
    elif a == 0:
        main = f'The result of {c} in the {idx} {edition} uses accurate and timely data for none of its {words(N)} indicators.'  # C3
    else:
        main = f'The result of {c} in the {idx} {edition} uses accurate and timely data for {words(a)} of its {words(N)} indicators.'  # C1
    s = []
    a_later = rows[(rows['page_category'] == 'A') & rows['later_at_source'].astype(bool)]
    if len(a_later):                                                                                        # C4
        y = _year(a_later['latest_year_at_source'].max())
        lead = 'For one of the indicators' if len(a_later) == 1 else f'For {words(len(a_later))} of the indicators'
        s.append(f'{lead} with accurate and timely data, the international source already has more recent figures, '
                 f'up to {y}, that can be used in the next edition.')
    if n['B']:                                                                                              # C5
        b = rows[rows['page_category'] == 'B']
        k = int(b['later_at_source'].astype(bool).sum())
        s.append(('For one indicator' if n['B'] == 1 else f"For {words(n['B'])} indicators")
                 + f', the figure used is for an older year than for most countries. This means {c} is compared using older data.')
        if k == n['B']:                                                                                     # C5a
            s.append('A more recent figure is already available from the international source and can be used in the next edition.'
                     if n['B'] == 1 else
                     'More recent figures are already available from the international source and can be used in the next edition.')
        elif k == 0:                                                                                        # C5b
            s.append('The international source has no more recent figure. The data need to be produced and sent.'
                     if n['B'] == 1 else
                     'The international source has no more recent figures. The data need to be produced and sent.')
        else:                                                                                               # C5c
            s.append(f'For {words(k)} of these indicators, the international source already has more recent figures; '
                     f"data for the other {words(n['B'] - k)} need to be produced and sent.")
    if n['C']:                                                                                              # C6
        s.append(('For one indicator' if n['C'] == 1 else f"For {words(n['C'])} indicators")
                 + ', the value used in the index differs from the figure published by the international source: '
                   'check which figure was sent and whether it has since been revised.')
    if n['F']:                                                                                              # C7
        y = _year(rows.loc[rows['page_category'] == 'F', 'latest_year_at_source'].max())
        s.append(f'For one indicator, the international source has a figure for {c} (latest year: {y}), but the index shows '
                 'no value. Ask the publisher why it was not used; it may have been too old for this edition.'
                 if n['F'] == 1 else
                 f"For {words(n['F'])} indicators, the international source has figures for {c} (latest year: {y}), but the "
                 'index shows no value. Ask the publisher why they were not used; they may have been too old for this edition.')
    if n['D']:                                                                                              # C8 / X3
        d = rows[rows['page_category'] == 'D']
        declared = d['estimate_basis'].astype(str).str.lower().str.startswith('declared').all() if 'estimate_basis' in d else False
        how = 'estimated the value{s}, as its method states' if declared else 'probably estimated the value{s}'
        if n['D'] == 1:
            s.append(f'For one indicator, the international source has little or no data for {c}, so the publisher '
                     f"{how.format(s='')}: this part of the assessment is outside the control of {c}. Producing this figure "
                     'and sending it to the international source could allow the publisher to use it instead of the estimate. '
                     "The score may rise or fall as a result, but would be based on the country's own data.")
        else:
            s.append(f"For {words(n['D'])} indicators, the international source has little or no data for {c}, so the publisher "
                     f"{how.format(s='s')}: this part of the assessment is outside the control of {c}. Producing these figures "
                     'and sending them to the international source could allow the publisher to use them instead of the '
                     "estimates. The score may rise or fall as a result, but would be based on the country's own data.")
    if n['G']:                                                                                              # C9
        s.append(('For one indicator' if n['G'] == 1 else f"For {words(n['G'])} indicators")
                 + f', neither the index nor the international source has a figure for {c}. '
                   'The data need to be produced and sent to the international source.')
    need = N - a                                                                                            # C10
    pillars_of_need = rows.loc[rows['page_category'] != 'A', 'pillar'].dropna().unique()
    q = qualifying_pillars(rows)
    if need >= 2 and len(pillars_of_need) == 1 and rows.loc[rows['page_category'] != 'A', 'pillar'].notna().all():
        k, name, p, _ = next((x for x in q if x[1] == pillars_of_need[0]),
                             (need, pillars_of_need[0], int((rows['pillar'] == pillars_of_need[0]).sum()), None))
        lead = 'Both indicators that need action are' if need == 2 else f'All {words(need)} indicators that need action are'
        s.append(f'{lead} in {pillar_in_text(name)} ({words(k)} of its {words(p)}).')                       # C10b
    elif q:
        def part(k, name, p, first):
            verb = ('is' if k == 1 else 'are') if first else ''
            return f"{words(k)}{' ' + verb if verb else ''} in {pillar_in_text(name)} ({words(k)} of its {words(p)})"
        k1, n1, p1, _ = q[0]
        if len(q) == 1:                                                                                     # C10
            s.append(f'Of the {words(need)} indicators that need action, {part(k1, n1, p1, True)}.')
        else:                                                                                               # C10a
            k2, n2, p2, _ = q[1]
            s.append(f'Of the {words(need)} indicators that need action, {part(k1, n1, p1, True)} and {part(k2, n2, p2, False)}.')
    return title, main + ('\n\n' + ' '.join(s) if s else '')


# ---------------------------------------------------------------------------
# sheet 'Page texts' (one row per country)
# ---------------------------------------------------------------------------
EXPLANATION = {   # E2-E6 (validated 20 Nov)
    'B': 'For these indicators, the figure used is for an older year than for most countries, so the comparison may not '
         'reflect the current reality in {c}. The international source may not yet have newer data. Check with the relevant '
         'data producer whether a newer figure is available and, if so, send it to the international source.',
    'C': 'For these indicators, the value used by the index does not match a figure in the international source’s data for '
         '{c}. The publisher may have used an earlier release, or the source may have revised the figure since. Check with '
         'the relevant data producer or publisher which figure was sent and whether it has since been revised.',
    'F': 'The international source has a figure for {c} on these indicators, but the index shows no value. The publisher may '
         'have considered the figure too old or may not have had it when it collected the data. Ask the publisher why it was '
         'not used, and check whether a newer figure is available to send.',
    'D': 'For these indicators, the international source has little or no data for {c}, so the publisher probably estimated '
         'the value. Producing and sending the figures to the international source could allow the publisher to use them '
         'instead; as a result, the score may rise or fall.',
    'G': 'Neither the index nor the international source has a figure for {c} on these indicators. They count as missing in '
         'the index. Producing the data and sending it to the international source is the only way for {c} to be assessed on them.',
}
PAGE_TEXT_COLS = (
    ['Index_ID', 'Country', 'ISO', 'page_title', 'conclusion_title', 'conclusion_body', 'more_recent_line',
     'not_compared_line', 'score_only_line', 'meta_line']
    + [f'section_{k}_explanation' for k in CATS[1:]]
    + ['year_section_caption', 'pillar_section_shown', 'pillars_named', 'compare_title', 'compare_header',
       'compare_country_label'] + [f'compare_country_{k}' for k in CATS])


def sources_text(tbl: pd.DataFrame) -> tuple[str, str]:
    """({sources} of F6, full list): the three organisations with the most KPIs, then 'and {m} others'."""
    s = tbl.dropna(subset=['international_source'])
    s = s[s['international_source'].astype(str).str.strip() != '']
    if s.empty:
        return '', ''
    by = s.drop_duplicates('KPI ID').groupby('international_source')['KPI ID'].count().sort_values(ascending=False, kind='stable')
    top, rest = list(by.index[:3]), len(by) - 3
    txt = ', '.join(top) + (f' and {words(rest)} other{"" if rest == 1 else "s"}' if rest > 0 else '')
    return txt, ', '.join(sorted(by.index))


def page_texts(tbl: pd.DataFrame, names: dict, audit_date: str) -> pd.DataFrame:
    """One row per country of tbl (the ESCWA Older data table, with pillar columns)."""
    idx, ed, full = names['index_short'], names['edition'], names['index_full_name'] or names['index_short']
    d = datetime.date.fromisoformat(str(audit_date)[:10])
    date_txt = f'{d.day} {d:%B %Y}'
    src, _ = sources_text(tbl)
    out = []
    for iso, g in tbl.groupby('ISO', sort=True):
        country = g['Country'].iloc[0]
        c, name = country_in_text(iso, country), country_name(iso, country)
        rows = _counted(g)
        cnt = rows['page_category'].value_counts()
        n = {k: int(cnt.get(k, 0)) for k in CATS}
        N = len(rows)
        title, body = conclusion(rows, iso, country, idx, ed)
        n_later = int(((rows['page_category'] == 'A') & rows['later_at_source'].astype(bool)).sum())
        n_nc = int((g['page_category'] == NOT_COMPARED).sum())
        n_so = int(((g['source_type'] == SCORE_ONLY_TYPE) & g['page_category'].isin(CATS)).sum())
        q = qualifying_pillars(rows)
        r = {'Index_ID': g['Index_ID'].iloc[0], 'Country': name, 'ISO': iso,
             'page_title': f'{name} · {full} {ed}',                                                          # F1
             'conclusion_title': title, 'conclusion_body': body,                                             # F2, C1-C10
             'more_recent_line': (f'Indicators with more recent figures already available from the international source: '
                                  f'{words(n_later)}' if n_later else ''),                                   # F4
             'not_compared_line': (f"For {'one indicator' if n_nc == 1 else words(n_nc) + ' indicators'}, this audit had no "
                                   'series to compare with, for any country.' if n_nc else ''),              # X6 (provisional)
             'score_only_line': (f"For {'one indicator' if n_so == 1 else words(n_so) + ' indicators'}, the index publishes only "
                                 'a score, not the value behind it; this audit cannot check them.' if n_so else ''),  # SO1 (provisional)
             'meta_line': (f'Audit of {date_txt} compares the figures used in the {idx} {ed} with the series of the international '
                           f"sources that publish national data{f' ({src})' if src else ''}"),       # F6 (link text: static)
             'year_section_caption': ('For each indicator, the bar shows the share of countries using data from each year. '
                                      'The darkest segment marks the year (or years) used by most countries. Compare this '
                                      f'with the year shown for {c} to see whether its figure is older, and by how much.'),  # S4a
             'pillar_section_shown': bool(q),                                                                # S5
             'pillars_named': '; '.join(x[1] for x in q),
             'compare_title': f'How {c} compares',                                                           # S6
             'compare_header': f'Share of the {N} {idx} indicators in each category (%)',                    # T9
             'compare_country_label': name}
        for k in CATS[1:]:                                                                                   # E2-E6
            r[f'section_{k}_explanation'] = EXPLANATION[k].format(c=c) if n[k] else ''
        for k in CATS:                                                                                       # T9 country row
            pct = int(100 * n[k] / N + 0.5) if N else 0
            r[f'compare_country_{k}'] = f"{pct} ({n[k]} of {N})" if k == 'A' else (f'{pct} ({n[k]})' if n[k] else '0')
        out.append(r)
    return pd.DataFrame(out, columns=PAGE_TEXT_COLS)


# ---------------------------------------------------------------------------
# sheet 'Structure texts' (country x node)
# ---------------------------------------------------------------------------
STRUCT_TEXT_COLS = (['Index_ID', 'ISO', 'ID', 'name', 'level', 'parent_structure_ID', 'order', 'n_compared']
                    + [f'n_{k}' for k in CATS] + ['tree_count_text'] + [f'pillar_header_{k}' for k in CATS[1:]]
                    + ['named_in_conclusion'])


def structure_texts(tbl: pd.DataFrame, nodes: pd.DataFrame | None, kpi_parents: pd.DataFrame | None, index_id) -> pd.DataFrame:
    """Per country and node of the index structure (not the index itself): counts of compared rows under the node
    (all levels below), the tree text (S1b), the pillar headers of the box tables (S2a, pillar nodes only) and the
    T8 counts. Works for any depth: an index with no level between the index and its indicators (e.g. GHI 2025) has
    no node row, and indicators placed directly under the index are counted in no node. An indicator under two
    parents counts under both. Empty without a structure."""
    if nodes is None or kpi_parents is None:
        return pd.DataFrame(columns=STRUCT_TEXT_COLS)
    parent = dict(zip(nodes['structure_ID'], nodes['parent_structure_ID']))
    kp = {}
    for k, par in zip(kpi_parents['KPI ID'], kpi_parents['parent_structure_ID']):
        kp.setdefault(k, []).append(par)

    def ancestors(kpi):
        out = set()
        for node in kp.get(kpi, []):
            while pd.notna(node) and node in parent and node not in out:
                out.add(node)
                node = parent[node]
        return out

    anc = {k: ancestors(k) for k in kp}
    pillar_ids = set(tbl['pillar_ID'].dropna().astype(str))
    rows_out = []
    for iso, g in tbl.groupby('ISO', sort=True):
        rows = _counted(g)
        q_ids = {str(x[3]) for x in qualifying_pillars(rows)}
        for nd in nodes.itertuples(index=False):
            if str(nd.level).strip().lower() == 'index':
                continue
            under = rows[rows['KPI ID'].map(lambda k: nd.structure_ID in anc.get(k, set()))]
            cnt = under['page_category'].value_counts()
            n = {k: int(cnt.get(k, 0)) for k in CATS}
            tot = len(under)
            if tot == 0:
                tree = ''
            elif n['A'] == 1:
                tree = f'One of {words(tot)} indicators has accurate and timely data'
            elif n['A'] == 0:
                tree = f'None of {words(tot)} indicators has accurate and timely data'
            else:
                tree = f"{cap(words(n['A']))} of {words(tot)} indicators have accurate and timely data"
            r = {'Index_ID': index_id, 'ISO': iso, 'ID': nd.structure_ID, 'name': nd.name, 'level': nd.level,
                 'parent_structure_ID': nd.parent_structure_ID, 'order': nd.order, 'n_compared': tot,
                 **{f'n_{k}': n[k] for k in CATS}, 'tree_count_text': tree,
                 'named_in_conclusion': str(nd.structure_ID) in q_ids}
            for k in CATS[1:]:
                r[f'pillar_header_{k}'] = (f"{nd.name} — {words(n[k])} of its {words(tot)} indicator{'' if tot == 1 else 's'}"
                                           if str(nd.structure_ID) in pillar_ids and n[k] else '')
            rows_out.append(r)
    return pd.DataFrame(rows_out, columns=STRUCT_TEXT_COLS)


# ---------------------------------------------------------------------------
# group comparison
# ---------------------------------------------------------------------------
def group_texts(gc: pd.DataFrame) -> pd.DataFrame:
    """Group comparison + 'label' ("ESCWA region (13)") and the shares rounded to whole numbers, as text (T9)."""
    g = gc.copy()
    g['label'] = [f'{a} ({b})' for a, b in zip(g['group'], g['n_countries'])]
    for col in [c for c in gc.columns if c.startswith('pct_')]:
        g[col + '_text'] = g[col].map(lambda v: '' if pd.isna(v) else str(int(float(v) + 0.5)))
    return g


# ---------------------------------------------------------------------------
# the v2 workbook: one sheet per level of detail, columns in page order
# ---------------------------------------------------------------------------
COUNT_COLS = ['n_accurate_timely', 'n_more_recent_data', 'n_check_figure', 'n_unused_figures', 'n_replace_estimates',
              'n_produce_data', 'n_indicators_compared', 'n_not_compared', 'n_score_only']
COUNTRY_COLS = (['Index_ID', 'ISO', 'Country', 'page_title', 'conclusion_title', 'conclusion_body'] + COUNT_COLS
                + ['more_recent_line', 'not_compared_line', 'score_only_line', 'meta_line']
                + [f'section_{k}_explanation' for k in CATS[1:]]
                + ['year_section_caption', 'pillar_section_shown', 'pillars_named', 'compare_title', 'compare_header']
                + [f'compare_country_{k}' for k in CATS])
INDICATOR_COLS = (
    ['Index_ID', 'ISO', 'Country', 'KPI ID', 'Series Name', 'pillar', 'pillar_ID', 'pillar_order', 'parent_structure_ID',
     'kpi_order', 'page_category', 'tree_label', 'source_type', 'source_type_tag']
    # cells of the box tables (T1-T5), as shown
    + ['year_used_text', 'reference_years_text', 'reference_years_pct_text', 'latest_year_at_source', 'years_at_source',
       'index_value_text', 'closest_figure_text', 'latest_figure_text', 'international_source', 'Note']
    # year table (T7) and notes
    + ['comparison_text', 'short_series_note', 'year_distribution', 'reference_years', 'year_bar_label']
    # flags
    + ['later_at_source', 'short_series', 'estimate_basis', 'a1_cap_adjusted']
    # values behind the texts
    + ['index_value', 'year_used', 'reference_years_pct', 'latest_value_at_source', 'closest_year_at_source',
       'closest_value_at_source', 'first_year_at_source'])
GROUP_COLS = ['Index_ID', 'group', 'label', 'n_countries']
INDEX_COLS = ['Index_ID', 'index_edition', 'index_short', 'edition', 'index_full_name', 'audit_date', 'score_only',
              'score_reason', 'score_scale', 'n_score', 'n_indicators']

READ_ME = [  # (page section, text IDs, sheet, columns, how)
    ('Page title', 'F1', 'Country', 'page_title', 'Shown as is.'),
    ('Conclusion', 'F2, C1-C10', 'Country', 'conclusion_title, conclusion_body',
     'conclusion_body: the main sentence, a blank line, then the other sentences. First paragraph in large type.'),
    ('Six boxes', 'B1-B6', 'Country', 'n_accurate_timely ... n_produce_data, n_indicators_compared',
     'Counts. Box titles and lines are static (page).'),
    ('Lines under the boxes', 'F4, X6, SO1', 'Country', 'more_recent_line, not_compared_line, score_only_line',
     'Shown when not empty.'),
    ('Meta line', 'F6', 'Country', 'meta_line', 'The link "How this audit was prepared" is static (page).'),
    ('Accurate and timely data: tree', 'S1b', 'Structure + Indicators',
     'Structure: name, level, parent_structure_ID, order, tree_count_text. Indicators: Series Name, parent_structure_ID, kpi_order, tree_label',
     'Nodes nest by parent_structure_ID; indicators sit under the node of their parent_structure_ID (two IDs separated by ";" '
     'when under two parents); an indicator whose parent is the index has no node. tree_label empty = accurate (check mark). '
     'Section title, caption and link are static.'),
    ('Box sections B, C, F, D, G', 'E2-E6, S2a, T1-T5', 'Country + Structure + Indicators',
     'Country: section_{B,C,F,D,G}_explanation. Structure: pillar_header_{B,C,F,D,G}. Indicators: rows with that page_category, '
     'grouped by pillar_ID (pillar_order), sorted by kpi_order',
     'Explanation empty = section hidden. Table cells: Series Name, year_used_text, reference_years_text, reference_years_pct_text, '
     'latest_year_at_source, years_at_source, index_value_text, closest_figure_text, latest_figure_text, international_source, Note '
     '(columns per table: see the wiring page). Rows with no pillar have no header. Titles, links and column headers are static.'),
    ('Year of the data', 'S4a, T7, Y1-Y9, X1-X2', 'Country + Indicators',
     'Country: year_section_caption. Indicators: Series Name, short_series_note, pillar, year_used_text, comparison_text, '
     'year_distribution, reference_years, year_bar_label',
     'All compared rows (page_category not "not_compared"). Bar: one segment per year of year_distribution, darker for reference_years.'),
    ('Distribution by pillar', 'S5, T8', 'Country + Structure',
     'Country: pillar_section_shown. Structure (level = pillar): name, n_compared, n_A ... n_G, named_in_conclusion',
     'Shown when pillar_section_shown is TRUE; named_in_conclusion TRUE = bold.'),
    ('How {country} compares', 'S6, T9', 'Country + Groups',
     'Country: compare_title, compare_header, Country, compare_country_A ... _G. Groups: label, pct_*_text',
     'Subregion row: not yet available.'),
    ('Index selector', 'X7', 'Index + Coverage', 'Index: index_short, edition, score_only. Coverage: profile_status', ''),
    ('Score-only notice', 'SO2-SO11', 'Index', 'score_only, score_reason, score_scale, n_score, n_indicators',
     'When score_only = yes: notice instead of the audit.'),
    ('Rules', '', 'all', '',
     'Empty text = the element is not shown. Static texts (box titles and lines, section titles, links, column headers, '
     'captions without a country) are written by the page. Rows with page_category "not_compared" are in no box.'),
]


def v2_workbook(page: pd.DataFrame, counts: pd.DataFrame, tbl: pd.DataFrame, struct: pd.DataFrame,
                kpi_parents: pd.DataFrame | None, groups: pd.DataFrame, info: pd.DataFrame,
                coverage: pd.DataFrame) -> dict:
    """The sheets of Profile_Input_ISPAR_v2_<index>.xlsx: Read me, Country, Indicators, Structure, Groups, Index, Coverage."""
    country = page.merge(counts[['ISO'] + COUNT_COLS], how='left', on='ISO', validate='1:1')
    country = country[COUNTRY_COLS]
    ind = tbl.copy()
    ind['Country'] = [country_name(i, c) for i, c in zip(ind['ISO'], ind['Country'])]
    if kpi_parents is not None:
        parents = kpi_parents.groupby('KPI ID')['parent_structure_ID'].agg(lambda s: ';'.join(str(x) for x in s.dropna()))
        ind['parent_structure_ID'] = ind['KPI ID'].map(parents).where(lambda s: s.notna() & (s != ''), ind['parent_structure_ID'])
    ind = ind[INDICATOR_COLS]
    pct = [c for c in groups.columns if c.startswith('pct_') and not c.endswith('_text')]
    grp = groups[GROUP_COLS + [c + '_text' for c in pct] + pct]
    cov = coverage.copy()
    if 'Country' in cov.columns:
        cov['Country'] = [country_name(i, c) for i, c in zip(cov['ISO'], cov['Country'])]
    read_me = pd.DataFrame(READ_ME, columns=['Page section', 'Text IDs', 'Sheet', 'Columns', 'How'])
    return {'Read me': read_me, 'Country': country, 'Indicators': ind, 'Structure': struct, 'Groups': grp,
            'Index': info[INDEX_COLS], 'Coverage': cov}
