"""Code-name consistency check (rule of 28 October 2026, Nathalie Grand).

Rule: data are processed on codes only. Countries are identified by their ISO code (ISPAR code XKX, XOE, XNC where ISO
has none), KPIs by their KeyID. Names are never used to join, match or convert anything.

Names are used for one thing: to confirm that a code designates the entity it should. For every code, the name written
next to it in the simulator, the historical file and the UCE metadata is compared with the names known for that code.
The result is a review list for Nathalie, Maria and Jeanette. Nothing is changed in the data.

Countries (names known for a code: Geographic Reference CANONICAL_ENTITIES, country_classification_2026, old names of
the same entity in CODE_HISTORY, PUBLISHER_ALIASES; table reference/COUNTRY_NAMES_snapshot_2026-10-28.csv):
  ok                     the name is a known name of the code, or shares its distinctive words with a known name
  name of another code   the name is a known name of another code, or matches another code better (e.g. 'Korea'
                         written above PRK when the simulator has the Republic of Korea, KOR)
  ambiguous name         the name fits the code and another code equally well (e.g. 'Korea', 'Congo'); the code
                         decides, but the two files must be read with that code by both sides
  not recognised         the name shares no distinctive word with any known name of the code
  same name, two codes   the same name stands next to one code in the simulator and another code in the historical
                         file (the strongest sign that a column was coded from its name)
KPIs (simulator KPI name, historical series name, UCE indicator_label for the same KeyID):
  completely different   no content word in common between two of the names (first to review)
  little in common       fewer than 3 in 10 content words in common (second to review; many are the same series
                         written short and long, some are another series)
  sex differs            one name says female and the other male
Deterministic: word comparison only, no model.
"""
import difflib
import re
import unicodedata
from pathlib import Path
import pandas as pd

REF = Path(__file__).resolve().parent.parent / 'reference' / 'COUNTRY_NAMES_snapshot_2026-10-28.csv'
CODE_HIST = Path(__file__).resolve().parent.parent / 'reference' / 'CODE_HISTORY_snapshot_2026-10-23.csv'

# words that describe the form of state; they do not say which country. Used in the first comparison only; when two
# codes fit equally, the comparison is repeated with these words (Democratic Republic of the Congo vs Republic of Congo)
GENERIC = {'republic', 'rep', 'democratic', 'dem', 'people', 'peoples', 'state', 'states', 'plurinational', 'bolivarian',
           'boliv', 'islamic', 'federated', 'federation', 'fed', 'united', 'kingdom', 'province', 'part', 'islands',
           'island', 'is', 'st', 'saint', 'great', 'britain', 'northern', 'ireland', 'america', 'arab', 'french', 'dutch',
           'pdr', 'dpr', 'dr', 'drc', 'sar', 'china', 'special', 'administrative', 'region', 'territory', 'territories',
           'occupied', 'de', 'la', 'du', 'des', 'el', 'mainland', 'u', 's', 'us', 'sts', 'gen', 'netherlands'}
STOP = {'the', 'of', 'and'}
EXPAND = {'dem': 'democratic', 'rep': 'republic', 'peoples': 'people', 'boliv': 'bolivarian', 'fed': 'federated',
          'st': 'saint', 'is': 'islands', 'island': 'islands', 'sts': 'states'}
AGGREGATE = re.compile(r'^(ZZ[A-Z]?\..*|WLD|ARB|EAP|ECA|LAC|MNA|SAS|SSA|SSF|HIC|LIC|LMC|UMC|OED)$')
STOP_KPI = {'the', 'of', 'and', 'in', 'on', 'for', 'to', 'a', 'an', 'by', 'per', 'with', 'or', 'at', 'from', 'as',
            'index', 'score', 'rate', 'value', 'total', 'share', 'percent', 'percentage', 'number', 'ratio', 'level',
            'pct', 'out', 'sub', 'pillar', 'indicator'}


def _repair(s):
    """Text read with the wrong encoding ('TÃ¼rkiye'): repaired for the comparison only."""
    s = str(s)
    if 'Ã' in s or 'â€' in s:
        try:
            return s.encode('cp1252').decode('utf-8'), True
        except (UnicodeEncodeError, UnicodeDecodeError):
            pass
    return s, False


def _norm(s):
    s = unicodedata.normalize('NFKD', _repair(s)[0]).encode('ascii', 'ignore').decode().lower()
    s = s.replace('&', ' and ').replace("'", '').replace('’', '')
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


MULTI = {'dr': 'democratic republic', 'drc': 'democratic republic', 'dpr': 'democratic people republic',
         'pdr': 'people democratic republic', 'uk': 'united kingdom', 'usa': 'united states america'}


def _tokens(s, full=False):
    t = _norm(s).split()
    if full:
        t = ' '.join(MULTI.get(w, EXPAND.get(w, w)) for w in t).split()
    if full:
        return {w for w in t if w not in STOP}
    core = {w for w in t if w not in GENERIC and w not in STOP and len(w) > 1}
    return core or {w for w in t if w not in STOP}       # 'China', 'Congo', 'United Kingdom': the name itself


def load_names(path=REF, code_history=CODE_HIST):
    """exact: normalised name -> codes. toks: code -> list of (core words, all words). alias: old or publisher code ->
    current code (CODE_HISTORY, one successor only; PUBLISHER_ALIASES), so that the name is judged against the entity."""
    d = pd.read_csv(path)
    exact, toks = {}, {}
    for c, n in zip(d.code, d.name):
        exact.setdefault(_norm(n), set()).add(c)
        exact.setdefault('#' + _norm(n).replace(' ', ''), set()).add(c)      # Viet Nam / Vietnam
        toks.setdefault(c, []).append((_tokens(n), _tokens(n, True)))
    alias = {}
    if Path(code_history).exists():
        h = pd.read_csv(code_history)
        one = h.groupby('old_code').current_code.nunique()
        for o, cur in zip(h.old_code, h.current_code):
            if one.get(o) == 1 and o != cur:
                alias[o] = cur
    pa = Path(path).parent / 'PUBLISHER_ALIASES_snapshot_2026-10-23.csv'
    if pa.exists():
        p = pd.read_csv(pa, dtype=str)
        for o, cur in zip(p.get('simulator_identifier_observed', []), p.get('canonical_code', [])):
            if isinstance(o, str) and isinstance(cur, str) and o.strip() and cur.strip() and o != cur:
                alias.setdefault(o.strip(), cur.strip())
    return exact, toks, alias


def _same(w, x):
    if w == x:
        return True
    if min(len(w), len(x)) >= 4 and (w.startswith(x) or x.startswith(w)):         # Syria / Syrian
        return True
    return (min(len(w), len(x)) >= 6 and w[0] == x[0]
            and difflib.SequenceMatcher(None, w, x).ratio() >= 0.8)          # Equational / Equatorial, not Gambia / Zambia


def _jac(a, b):
    if not a or not b:
        return 0.0
    hit = sum(any(_same(w, x) for x in b) for w in a)
    return hit / (len(a) + len(b) - hit)


def _clean_code(code):
    return re.sub(r'[^A-Z0-9.]', '', str(code).upper())


def judge_country(code, name, exact, toks, alias=None):
    """Return (status, other_code, score). Statuses: see the module text."""
    alias = alias or {}
    raw_code = str(code).strip()
    code = _clean_code(raw_code)
    if AGGREGATE.match(code):
        return 'aggregate (not a country)', '', ''
    if not isinstance(name, str) or not name.strip():
        return 'no name', '', ''
    if not re.match(r'^[A-Z]{3}$', code) or not re.match(r'^[A-Za-z]{3}[^A-Za-z]*$', raw_code):
        return 'name or invalid code in the code row', '', ''
    if name.strip() == raw_code:
        return 'no name', '', ''
    own_codes = {code, alias.get(code, code)}
    repaired = _repair(name)[1]
    ok = 'ok (text encoding repaired)' if repaired else 'ok'
    n = _norm(name)
    hit = exact.get(n, set()) or exact.get('#' + n.replace(' ', ''), set())
    if hit & own_codes:
        return ok, '', 1.0
    if hit:
        return 'name of another code', '/'.join(sorted(hit)), 1.0
    if not own_codes & set(toks):
        return 'code not in reference', '', ''
    t, tf = _tokens(name), _tokens(name, True)
    score = {c: max(_jac(t, x) for x, _ in xs) for c, xs in toks.items()}
    own = max(score.get(c, 0.0) for c in own_codes)
    best = max(score.values())
    if own == 0:
        others = sorted(c for c, s in score.items() if s == best and best > 0)
        return ('name of another code' if best > 0 else 'not recognised'), '/'.join(others), 0.0
    rivals = [c for c, s in score.items() if c not in own_codes and alias.get(c, c) not in own_codes and s >= own]
    if rivals:                                   # tie or better: compare again with all words
        full = {c: max(_jac(tf, y) for _, y in toks[c]) for c in rivals + [c for c in own_codes if c in toks]}
        own_f = max(full.get(c, 0.0) for c in own_codes)
        better = sorted(c for c in rivals if full[c] > own_f)
        equal = sorted(c for c in rivals if full[c] == own_f)
        if better:
            return 'name of another code', '/'.join(better), round(own_f, 2)
        if equal:
            return 'ambiguous name', '/'.join(equal), round(own_f, 2)
    return ok, '', round(own, 2)


def country_names_from_files(sim_path, hist_path):
    """(file, code, name) as written in the files, read by position, without any conversion."""
    from .readers import normalise_historical_grid
    out = []
    raw = pd.read_excel(sim_path, header=None, dtype=object)
    head = [str(h).strip().lower() for h in raw.iloc[0]]
    if 'country' in head and 'iso' in head:
        ci, ii = head.index('country'), head.index('iso')
        for c, i in zip(raw.iloc[2:, ci], raw.iloc[2:, ii]):
            if isinstance(i, str) and i.strip():
                out.append(('simulator', i.strip(), c))
    g, _ = normalise_historical_grid(pd.read_excel(hist_path, header=None, dtype=object))
    nid = 3 if str(g.iat[1, 1]).strip() == 'Series name' else 2
    for j in range(nid, g.shape[1]):
        i, c = g.iat[0, j], g.iat[1, j]
        if isinstance(i, str) and i.strip():
            out.append(('historical', i.strip(), c))
        elif isinstance(c, str) and c.strip():
            out.append(('historical', c.strip(), c))          # no code above the name: reported, never converted
    return pd.DataFrame(out, columns=['file', 'code', 'name'])


def check_countries(names, exact=None, toks=None, alias=None):
    if exact is None:
        exact, toks, alias = load_names()
    d = names.drop_duplicates(['file', 'code', 'name']).copy()
    r = [judge_country(c, n, exact, toks, alias) for c, n in zip(d.code, d.name)]
    d['status'] = [x[0] for x in r]; d['other_code'] = [x[1] for x in r]; d['score'] = [x[2] for x in r]
    # the same name next to two different entities in the two files (old and publisher codes taken to the current code)
    cur = lambda c: (alias or {}).get(_clean_code(c), _clean_code(c))
    k = d[~d.status.str.startswith('aggregate')].assign(n=d.name.map(_norm), e=d.code.map(cur))
    s, h = k[k.file == 'simulator'], k[k.file == 'historical']
    m = s.merge(h, on='n', suffixes=('_sim', '_hist'))
    m = m[m.e_sim != m.e_hist]
    extra = [{'file': 'simulator vs historical', 'code': f'{a} (simulator) / {b} (historical)', 'name': nm,
              'status': 'same name, two codes', 'other_code': b, 'score': ''}
             for a, b, nm in zip(m.code_sim, m.code_hist, m.name_sim)]
    d = pd.concat([d, pd.DataFrame(extra)], ignore_index=True) if extra else d
    return d


LOW = 0.3      # word overlap below which two KPI names are listed as having little in common


def _kt(s):
    return {w for w in _norm(s).split() if w not in STOP_KPI and not w.isdigit()}


def _kw(w, x):
    """Same word in a KPI name: equal, an abbreviation ('POL.' for Political), or a spelling variant."""
    if w == x or (min(len(w), len(x)) >= 3 and (w.startswith(x) or x.startswith(w))):
        return True
    return min(len(w), len(x)) >= 6 and w[0] == x[0] and difflib.SequenceMatcher(None, w, x).ratio() >= 0.8


def _sex(s):
    n = ' ' + _norm(s) + ' '
    f = any(w in n for w in (' female ', ' women ', ' woman ', ' girls ', ' f '))
    m = any(w in n for w in (' male ', ' men ', ' man ', ' boys ', ' m '))
    return 'female' if f and not m else 'male' if m and not f else ''


def check_kpis(sim, hist, uce_ind=None):
    """sim/hist: long tables with KPI and 'KPI name' (readers output); uce_ind: UCE indicators sheet (KeyID,
    indicator_label). One row per KeyID with the names and the verdict."""
    from .checks import clean_kpi_id
    nm = {}
    for src, df, kc, nc in [('simulator', sim, 'KPI', 'KPI name'), ('historical', hist, 'KPI', 'KPI name'),
                            ('UCE', uce_ind, 'KeyID', 'indicator_label')]:
        if df is None or kc not in df or nc not in df:
            continue
        for k, n in df[[kc, nc]].drop_duplicates().itertuples(index=False):
            if isinstance(n, str) and n.strip():
                nm.setdefault(clean_kpi_id(k), {}).setdefault(src, n.strip())
    rows = []
    for k, d in nm.items():
        status = 'ok'
        pairs = [(a, b) for i, a in enumerate(d) for b in list(d)[i + 1:]]
        worst = 1.0
        for a, b in pairs:
            ta, tb = _kt(d[a]), _kt(d[b])
            if ta and tb:
                hit = sum(any(_kw(w, x) for x in tb) for w in ta)
                j = hit / (len(ta) + len(tb) - hit)
                worst = min(worst, j)
                if not hit:
                    status = f'completely different ({a} vs {b})'
            sa, sb = _sex(d[a]), _sex(d[b])
            if sa and sb and sa != sb and status == 'ok':
                status = f'sex differs ({a} vs {b})'
        if status == 'ok' and pairs and worst < LOW:
            status = 'little in common'
        rows.append({'KeyID': k, 'simulator name': d.get('simulator', ''), 'historical name': d.get('historical', ''),
                     'UCE label': d.get('UCE', ''), 'lowest word overlap': round(worst, 2) if pairs else '',
                     'status': status if pairs else 'one name only'})
    return pd.DataFrame(rows)
