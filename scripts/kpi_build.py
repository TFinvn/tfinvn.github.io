"""KPI riêng từng mã (số cửa hàng, doanh thu theo mảng…) từ file Excel của Khoa -> data/kpi/<MÃ>.json.
Bố cục sheet 'Data' (giống trang quản trị đọc): hàng 1 = năm (ô gộp), hàng 2 = tháng (1..12 / T1..) hoặc quý (Q1..),
cột A = tên chỉ tiêu; dòng chỉ có tên (không số) = tiêu đề nhóm -> tên dòng = 'Nhóm · Chỉ tiêu'; dòng trống = hết nhóm.
Dùng: python3 scripts/kpi_build.py MWG <file.xlsx>   (giữ nguyên phần 'charts' đã có trong JSON)"""
import json, sys, os, re, openpyxl

def num(x):
    return x if isinstance(x, (int, float)) and not isinstance(x, bool) else None

PER = re.compile(r'^([QqTt])(\d{1,2})[/ ](\d{4})$')

def _tok(x):
    return str(int(x)) if num(x) is not None else (str(x).strip() if x is not None else '')

def _hdr(r0, r1):
    """Nếu (r0, r1) là đầu khối kiểu A (hàng năm + hàng tháng/quý) hoặc r0 là hàng kỳ kiểu B: trả ([(cột, kỳ)], số hàng tiêu đề)."""
    if r0 is None: return None
    r1 = r1 or []
    if any(PER.match(_tok(v)) for v in r0[1:]):
        out = []
        for j, v in enumerate(r0[1:], 1):
            m = PER.match(_tok(v))
            if m: out.append((j, f'{m.group(1).upper()}{int(m.group(2))}/{m.group(3)}'))
        return out, 1
    nums = [v for v in r0[1:] if num(v) is not None]
    isyr = lambda v: num(v) is not None and float(v).is_integer() and 1990 < v < 2100
    if nums and all(isyr(v) for v in nums) and all(not isinstance(v, str) or not v.strip() for v in r0[1:]):
        out, y = [], None
        toks = [_tok(v) for v in r1[1:] if v is not None and _tok(v)]
        okA = len(toks) >= 2 and all(re.match(r'^([Qq]\d|[Tt]?\d{1,2})$', t) and not (t.isdigit() and not 1 <= int(t) <= 12) for t in toks) \
            and all(num(v) is None or float(v).is_integer() for v in r1[1:])
        for j in (range(1, max(len(r0), len(r1))) if okA else []):
            yv = r0[j] if j < len(r0) else None; mv = r1[j] if j < len(r1) else None
            if num(yv): y = int(yv)
            if y is None or mv is None: continue
            s = _tok(mv); q = re.match(r'^[Qq](\d)$', s); m = re.match(r'^[Tt]?(\d{1,2})$', s)
            if q: out.append((j, f'Q{q.group(1)}/{y}'))
            elif m and not (num(mv) and mv > 12): out.append((j, f'T{int(m.group(1))}/{y}'))
        if out: return out, 2
        yrs = [(j, str(int(v))) for j, v in enumerate(r0[1:], 1) if isyr(v)]
        ok = len(yrs) >= 2 and all(int(b[1]) == int(a[1]) + 1 for a, b in zip(yrs, yrs[1:]))  # hàng năm liên tiếp
        return (yrs, 1) if ok else None
    return None

def parse_rows(rows):
    """Đọc 1 sheet KPI. Trả (loại kỳ 'M'|'Q'|'Y', [kỳ], {tên dòng: [giá trị]}).
    Mỗi khối bắt đầu bằng hàng tiêu đề kỳ: kiểu A (hàng năm + hàng tháng/quý) hoặc kiểu B (hàng 'Q1/2018', 'T1/2024' hoặc năm).
    Chữ ở cột A của hàng tiêu đề (nếu có) = tên khối -> tên dòng 'Khối · Chỉ tiêu'. Dòng chỉ có tên = tiêu đề nhóm; dòng trống = hết nhóm."""
    rows = [list(r) if r is not None else [] for r in rows]
    periods, cells, cols, sec, i = [], {}, None, None, 0
    while i < len(rows):
        r = rows[i]; h = _hdr(r, rows[i + 1] if i + 1 < len(rows) else None)
        if h:
            cols = []
            for j, p in h[0]:
                if p not in periods: periods.append(p)
                cols.append((j, p))
            t = r[0] if r else None
            sec = str(t).strip() if isinstance(t, str) and t.strip() else None
            i += h[1]; continue
        i += 1
        if cols is None: continue
        lab = r[0] if r else None
        vals = [(p, num(r[j]) if j < len(r) else None) for j, p in cols]
        if lab is None or str(lab).strip() == '':
            if all(v is None for _, v in vals): sec = None
            continue
        lab = str(lab).strip()
        # dòng chỉ có tên (không số, không đơn vị…) = tiêu đề nhóm; dòng có ghi đơn vị ở cột khác vẫn là dòng số liệu dù chưa có số
        if all(v is None for _, v in vals) and not any(x not in (None, '') for x in r[1:]): sec = lab; continue
        key = f'{sec} · {lab}' if sec else lab
        if key in cells: continue
        cells[key] = {p: v for p, v in vals}
    if not periods: return None, [], {}
    kind = 'Y' if periods[0].isdigit() else ('M' if periods[0][0] == 'T' else 'Q')
    out = {k: [None if d.get(p) is None else float(f'{d[p]:.6g}') for p in periods] for k, d in cells.items()}
    last = max((i for i in range(len(periods)) if any(v[i] is not None and v[i] != 0 for v in out.values())), default=-1)
    return kind, periods[:last + 1], {k: v[:last + 1] for k, v in out.items()}

def parse_book(sheets):
    """sheets: {tên sheet: hàng}. Đọc sheet 'Theo tháng'/'Theo quý' nếu có, không thì 'Data' / 'Số liệu…',
    không nữa thì sheet đầu + sheet tên có 'năm'. Có cả tháng lẫn quý: periods = quý, periodsM = tháng.
    Trả {periods, rows, periodsM?, rowsM?, periodsY?, rowsY?}."""
    low = {n: n.strip().lower() for n in sheets}
    names = [n for n in sheets if low[n] in ('theo tháng', 'theo quý')] \
        or [n for n in sheets if low[n] == 'data' or low[n].startswith('số liệu')] \
        or [n for i, n in enumerate(sheets) if i == 0 or 'năm' in low[n]]  # không có sheet Data/Số liệu: sheet đầu + sheet tên có 'năm'
    by = {}
    for n in names:
        kind, per, rows = parse_rows(sheets[n])
        if per and kind not in by: by[kind] = (per, rows)
    K = {}
    if 'Q' in by and 'M' in by:
        K['periods'], K['rows'] = by['Q']; K['periodsM'], K['rowsM'] = by['M']
    elif 'Q' in by or 'M' in by:
        K['periods'], K['rows'] = by.get('Q') or by['M']
    if 'Y' in by: K['periodsY'], K['rowsY'] = by['Y']
    return K

def build(code, path, root):
    wb = openpyxl.load_workbook(path, data_only=True)
    P = parse_book({ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets})
    fp = os.path.join(root, 'data/kpi', code + '.json')
    old = json.load(open(fp)) if os.path.exists(fp) else {}
    per = P.get('periodsM') or P.get('periods') or P.get('periodsY') or []
    K = {'code': code, 'asOf': per[-1] if per else None, **P, 'charts': old.get('charts', [])}
    open(fp, 'w').write(json.dumps(K, ensure_ascii=False, separators=(',', ':')))
    ip = os.path.join(root, 'data/kpi/index.json')
    idx = json.load(open(ip)) if os.path.exists(ip) else {'codes': []}
    if code not in idx['codes']: idx['codes'].append(code); idx['codes'].sort()
    open(ip, 'w').write(json.dumps(idx, ensure_ascii=False))
    return K

if __name__ == '__main__':
    K = build(sys.argv[1].upper(), sys.argv[2], os.path.join(os.path.dirname(__file__), '..'))
    print(K['asOf'], len(K.get('periods', [])), len(K.get('periodsY', [])), list(K.get('rows', {}))[:12], list(K.get('rowsY', {}))[:12])
