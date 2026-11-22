"""Read the ISPAR input files directly into the long tables used by checks.run.

Simulator file (raw_<INDEX>_<YEAR>.xlsx, the layout read by the Data Quality Profile code):
  row 1: Country, ISO, [Region, Sub-region, Income Type, ...], then one column per KPI ID
  row 2: KPI names under the KPI ID columns
  rows 3+: one row per country
Historical file (historical data_index_<ID>_..., M&J layout):
  row 1: ISO codes above the country columns
  row 2: KeyID, Series name, year, then country names
  rows 3+: one row per KPI and year
UCE / Generator metadata (metadata_<INDEX>_<YEAR>.xlsx): sheets indicators, structure, country.
"""
import re
import pandas as pd

ID_COLS = {'country', 'iso', 'iso_num', 'region', 'sub-region', 'subregion', 'income type', 'income group', 'group', 'rank', 'score'}


def read_simulator(path, sheet=0):
    raw = pd.read_excel(path, sheet_name=sheet, header=None, dtype=object)
    head, names = raw.iloc[0].tolist(), raw.iloc[1].tolist()
    body = raw.iloc[2:].reset_index(drop=True)
    ci = next(i for i, h in enumerate(head) if str(h).strip().lower() == 'country')
    ii = next(i for i, h in enumerate(head) if str(h).strip().lower() == 'iso')
    rows = []
    for j, h in enumerate(head):
        if h is None or (isinstance(h, float) and pd.isna(h)) or str(h).strip().lower() in ID_COLS:
            continue
        for c, iso, v in zip(body[ci], body[ii], body[j]):
            if (isinstance(iso, float) and pd.isna(iso)) and (isinstance(c, float) and pd.isna(c)):
                continue
            rows.append({'ISO': iso, 'Country': c, 'KPI': h, 'KPI name': names[j], 'v': v})
    return pd.DataFrame(rows)


ISO3 = re.compile(r'^[A-Z]{3}$')


def _is_code(v):
    return isinstance(v, str) and bool(ISO3.match(v.strip()))


def normalise_historical_grid(raw):
    """Bring a historical file (read with header=None) to one layout: row 1 = ISO codes, row 2 = KeyID, Series name,
    year, country names; then one row per KPI and year. Returns (grid, notes). Each change is stated in notes:
      - rows 1 and 2 swapped when the codes are in row 2 (both layouts exist on Drive);
      - identifier columns other than KeyID, Series name and year (e.g. 'category') removed;
      - header spellings unified (KeyId, Year, 'year ');
      - sex from the category code only (8 Nov 2026, Nathalie Grand): category 2 = female, 3 = male, 4 = total. The KeyID
        is the number written in the KeyID column; _FEMALE or _MALE is set from the category (as in the UCE metadata).
        The series name is never used to build a KeyID. A stated suffix that disagrees with the category, or a KeyID
        that changes from row to row inside one series, is reported, not repaired.
    (The earlier rule, sex read from the series name, was retired on 8 Nov 2026.)"""
    g = raw.copy().reset_index(drop=True)
    notes = []
    lower = [str(h).strip().lower() for h in g.iloc[1].tolist()]
    ki = next(i for i, h in enumerate(lower) if h in ('keyid', 'kpi id', 'kpi_id'))
    ni = next((i for i, h in enumerate(lower) if h.startswith('series')), None)
    yi = next(i for i, h in enumerate(lower) if h == 'year')
    ci = next((i for i, h in enumerate(lower) if h == 'category'), None)
    if ci is not None:
        _apply_category(g, ki, ci, ni, yi, notes)
    idc = {ki, yi} | ({ni} if ni is not None else set())
    first = max(idc | ({ci} if ci is not None else set())) + 1
    extra = [j for j in range(first) if j not in idc]
    if extra:
        notes.append(f'identifier column(s) {", ".join(repr(g.iat[1, j]) for j in extra)} removed after use (the layout is KeyID, Series name, year)')
    cols = [ki] + ([ni] if ni is not None else []) + [yi] + list(range(first, g.shape[1]))
    g = g.iloc[:, cols].copy(); g.columns = range(g.shape[1])
    nid = 3 if ni is not None else 2
    r0 = g.iloc[0, nid:].tolist(); r1 = g.iloc[1, nid:].tolist()
    if sum(map(_is_code, r1)) > sum(map(_is_code, r0)):
        g.iloc[0, nid:], g.iloc[1, nid:] = r1, r0
        notes.append('ISO codes were in row 2 and country names in row 1; rows swapped (codes must be in row 1)')
    want = ['KeyID', 'Series name', 'year'] if ni is not None else ['KeyID', 'year']
    if [str(x).strip() for x in g.iloc[1, :nid]] != want:
        notes.append(f'header {[g.iat[1, j] for j in range(nid)]} written as {want}')
    for j, w in enumerate(want):
        g.iat[1, j] = w; g.iat[0, j] = None
    dup = {}
    for r in range(2, len(g)):
        dup.setdefault((str(g.iat[r, 0]).strip(), str(g.iat[r, nid - 1]).strip()), []).append(r + 1)
    dd = {k: v for k, v in dup.items() if len(v) > 1}
    if dd:
        notes.append(f'SCHEMA DEFECT: {len(dd)} KeyID-year pair(s) on more than one row (two series under one KeyID), '
                     f'e.g. KeyID {next(iter(dd))[0]} year {next(iter(dd))[1]} rows {next(iter(dd.values()))}; not split')
    return g, notes


SEX = {2: '_FEMALE', 3: '_MALE', 4: ''}


def _apply_category(g, ki, ci, ni, yi, notes):
    """KeyID suffix from the category code (2 female, 3 male, 4 total). Codes only; defects are reported."""
    fixed, clash, unknown = 0, [], []
    for r in range(2, len(g)):
        k = str(g.iat[r, ki]).strip()
        k = k[:-2] if k.endswith('.0') else k
        m = re.match(r'^(\d+)(?:_(female|male))?$', k, re.I)
        cat = pd.to_numeric(g.iat[r, ci], errors='coerce')
        if not m or cat not in SEX:
            unknown.append(r + 1); continue
        want = m.group(1) + SEX[int(cat)]
        said = ('_' + m.group(2).upper()) if m.group(2) else ''
        if said and said != SEX[int(cat)]:
            clash.append(r + 1); continue          # v1.5: a stated suffix is never rewritten; reported only
        if k != want:
            g.iat[r, ki] = want; fixed += 1
    if fixed:
        notes.append(f'{fixed} rows: KeyID suffix set from the category code (2 = _FEMALE, 3 = _MALE, 4 = none)')
    if clash:
        notes.append(f'SCHEMA DEFECT: {len(clash)} rows where the KeyID suffix and the category code disagree '
                     f'(KeyID left as written), rows {clash[:10]}')
    if unknown:
        notes.append(f'SCHEMA DEFECT: {len(unknown)} rows with a KeyID or category that is not a code, rows {unknown[:10]}')
    # a KeyID that steps by one from row to row inside one series (drag-filled column)
    if ni is not None:
        run, drift = [], []
        def close(run):
            ids = [int(re.match(r'\d+', x).group()) for _, x in run]
            if len(run) >= 3 and len(set(ids)) >= 3 and all(b - a == 1 for a, b in zip(ids, ids[1:]) if a != b):
                drift.append((run[0][0], run[-1][0], ids[0], ids[-1]))
        prev = None
        for r in range(2, len(g)):
            key = (str(g.iat[r, ni]).strip(), pd.to_numeric(g.iat[r, ci], errors='coerce'))
            if key != prev and run:
                close(run); run = []
            run.append((r + 1, str(g.iat[r, ki]))); prev = key
        if run:
            close(run)
        for a, b, i0, i1 in drift:
            notes.append(f'SCHEMA DEFECT: rows {a}-{b} are one series but the KeyID runs {i0}, {i0 + 1}, ... {i1} '
                         f'(drag-filled KeyID column); rows kept under their stated KeyIDs, to be fixed in the source file')


def read_historical(path, sheet=0, notes=None):
    raw = pd.read_excel(path, sheet_name=sheet, header=None, dtype=object)
    g, nt = normalise_historical_grid(raw)
    if notes is not None:
        notes.extend(nt)
    isos = g.iloc[0].tolist()
    nid = 3 if str(g.iat[1, 1]).strip() == 'Series name' else 2
    body = g.iloc[2:].reset_index(drop=True)
    rows = []
    for j in range(nid, g.shape[1]):
        iso = isos[j]
        if iso is None or (isinstance(iso, float) and pd.isna(iso)):
            iso = g.iat[1, j]                  # no code above: the name stands in the code row
        names = body[1] if nid == 3 else [None] * len(body)
        for k, nm, y, h in zip(body[0], names, body[nid - 1], body[j]):
            if h is None or (isinstance(h, float) and pd.isna(h)) or str(h).strip() == '':
                continue
            rows.append({'ISO': iso, 'KPI': k, 'KPI name': nm, 'year': pd.to_numeric(y, errors='coerce'), 'h': h})
    return pd.DataFrame(rows)


def write_historical_layout(path, out):
    """Write a copy of a historical file in the single layout (for code that reads row 1 as ISO codes)."""
    raw = pd.read_excel(path, header=None, dtype=object)
    g, notes = normalise_historical_grid(raw)
    g.to_excel(out, header=False, index=False)
    return notes


def read_uce_metadata(path):
    x = pd.ExcelFile(path)
    out = {}
    if 'indicators' in x.sheet_names:
        out['indicators'] = pd.read_excel(x, 'indicators')
    if 'country' in x.sheet_names:
        c = pd.read_excel(x, 'country')
        col = next((k for k in c.columns if str(k).strip().upper() == 'ISO'), None)
        out['country'] = c[col].dropna().astype(str).tolist() if col else None
    return out


def edition_from_name(name):
    m = re.findall(r'(20\d\d)', re.sub(r'^\d{8}_', '', str(name)))
    return int(m[-1]) if m else None
