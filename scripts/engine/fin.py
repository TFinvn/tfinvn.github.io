"""Ngân hàng / Chứng khoán: tính lại toàn bộ số liệu web từ 'mô hình' (công thức file Excel) + sheet số liệu từng mã.
Dùng chung cho build trên máy và trang admin (Pyodide)."""
import re
from xlcalc import Book as RowBook
from dlc_calc import build
from xleval import Book as XBook, XErr, REF, col2n
import yearly
from vietcap_fill import fill

def r6(x):
    return None if x is None or isinstance(x, bool) or not isinstance(x, (int, float)) else float(f'{x:.6g}')

def num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v == v and abs(v) != float('inf') else None

def _q_after(q):
    k, y = int(q[1]), int(q[3:])
    return f'Q{k + 1} {y}' if k < 4 else f'Q1 {y + 1}'

def periods(model, sheets):
    """Kỳ có trong sheet các mã (tiêu đề dòng 2): năm ở cột B.., quý từ cột K (Q1 2018). Mở rộng nếu file mới có kỳ mới."""
    headsQ = list(model['headsQ']); headsY = list(model['headsY'])
    for rows in sheets.values():
        h = rows[1] if len(rows) > 1 else []
        qs = [x for x in h[10:] if isinstance(x, str) and x.startswith('Q')]
        while len(qs) > len(headsQ) and qs[len(headsQ)] == _q_after(headsQ[-1]): headsQ.append(qs[len(headsQ)])
        ys = [int(x) for x in h[1:10] if isinstance(x, (int, float)) and not isinstance(x, bool)]
        for y in ys:
            if y not in headsY and y == headsY[-1] + 1: headsY.append(y)
    return headsQ, headsY

def extend_sheet(rows, vc):
    """Thêm cột kỳ mới (quý sau Q cuối, năm sau năm cuối) vào tiêu đề sheet mã nếu file Vietcap có."""
    rows = [list(r) for r in rows]
    h = rows[1]
    vh = [x for x in vc['Balance Sheet'][10] if x is not None]
    vq = [x for x in vh if isinstance(x, str) and x.startswith('Q')]
    vy = [int(x) for x in vh if isinstance(x, (int, float)) and not isinstance(x, bool)]
    lastq = max((j for j, x in enumerate(h) if isinstance(x, str) and x.startswith('Q')), default=None)
    while lastq is not None and _q_after(h[lastq]) in vq:
        while len(h) <= lastq + 1: h.append(None)
        h[lastq + 1] = _q_after(h[lastq]); lastq += 1
    lasty = max((j for j, x in enumerate(h[:10]) if isinstance(x, (int, float)) and not isinstance(x, bool)), default=None)
    if lasty is not None and lasty + 1 < 10 and int(h[lasty]) + 1 in vy and h[lasty + 1] is None:
        h[lasty + 1] = int(h[lasty]) + 1
    return rows

def compute(model, sheets):
    codes = model['codes']; tables = model['tables']
    headsQ, headsY = periods(model, sheets)
    dq = build(sheets, codes, tables, headsQ, 'QUY')
    f = {int(k): v for k, v in model['d1']['f'].items()}; labels = {int(k): v for k, v in model['d1']['labels'].items()}
    bk = RowBook(f, sheets, dq, codes, None, None); bk.labels = labels
    s0 = headsQ.index(model['d1']['start']); nq = len(headsQ) - s0
    quarters = [f"{q.split()[0]}/{q.split()[1]}" for q in headsQ[s0:]]
    years = [y for y in headsY if y >= model['years'][0]]
    seriesQ = lambda code, row: [bk.run(code, c + 1).cell(row, c + 1) for c in range(1, nq + 1)]
    seriesY, dy = yearly.setup(tables, headsY, years, codes, sheets, f, labels)
    # Sheet tính bằng công thức (Tổng quan, Cơ cấu…)
    xs = {}
    for sn, d in model['xl'].items():
        xs[sn] = {'v': {tuple(map(int, k.split(','))): v for k, v in d['v'].items()}, 'f': {tuple(map(int, k.split(','))): v for k, v in d['f'].items()}}
    for code in codes:
        xs[code] = {'v': {(i + 1, j + 1): x for i, r in enumerate(sheets[code]) for j, x in enumerate(r) if x is not None}, 'f': {}}
    xs['Dữ liệu Chung'] = {'v': {(i + 1, j + 1): x for i, r in enumerate(dq) for j, x in enumerate(r) if x is not None}, 'f': {}}
    def Indexs(b, args, sh, r, c):
        s, rr, cc = args
        if isinstance(s, XErr): return s
        try: v = b.get(str(s), int(rr), int(cc))
        except Exception: return REF
        return 0.0 if v is None else v
    xb = XBook(xs, model['names'], {'INDEXS': Indexs})
    return {'codes': codes, 'dq': dq, 'dy': dy, 'quarters': quarters, 'years': years, 'headsQ': headsQ,
            'seriesQ': seriesQ, 'seriesY': seriesY, 'xb': xb}

def rng_vals(xb, sheet, ref):
    m = re.match(r'\$?([A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+)', ref.replace("'", ''))
    c1, r1, c2, r2 = col2n(m.group(1)), int(m.group(2)), col2n(m.group(3)), int(m.group(4))
    out = []
    for r in range(r1, r2 + 1):
        for c in range(c1, c2 + 1):
            v = xb.get(sheet, r, c)
            out.append(None if isinstance(v, XErr) else v)
    return out

def assemble(model, C, charts, D):
    """Ghi kết quả vào charts (bank_charts / securities_charts) và D (bank.json / securities.json) — giữ nguyên phần tĩnh."""
    codes = C['codes']
    charts['codes'] = list(codes)
    names = {e['code']: e for e in D.get('entities', [])}
    D['entities'] = [e for e in D.get('entities', []) if e['code'] in codes] + \
        [{'code': c, 'name': (model.get('entnames') or {}).get(c, c)} for c in codes if c not in names]
    charts['quarters'] = C['quarters']; charts['asOf'] = C['quarters'][-1]; charts['years'] = C['years']
    for r, row in charts['rows'].items():
        if not str(r).isdigit(): continue  # dòng bổ sung (bank_extras) — tính riêng
        r = int(r)
        for key, fn, L in (('v', C['seriesQ'], len(C['quarters'])), ('y', C['seriesY'], len(C['years']))):
            d = {code: [r6(v) for v in fn(code, r)] for code in codes}
            if all(all(a[i] == d[codes[0]][i] for a in d.values()) for i in range(L)): d = {'*': d[codes[0]]}
            row[key] = d
    if model['kind'] == 'bank':
        for c in charts['nganh']:
            if c.get('extra'): continue
            for key, dl in (('q', C['dq']), ('y', C['dy'])):
                _, rows, tb = yearly.nganh_latest(dl, c['sub'])
                tgt = c if key == 'q' else c.setdefault('y', {})
                tgt['cats'] = [k for k, _ in rows]; tgt['v'] = [r6(v) for _, v in rows]
                tgt['tb'] = r6(tb) if isinstance(tb, (int, float)) else None
        charts['quarterNganh'] = C['headsQ'][-1]; charts['yearNganh'] = str(C['years'][-1])
        CC = 'Dữ liệu biểu đồ không Macro'
        for c, spec in zip(charts['cocau'], model['cocau']):
            cats = rng_vals(C['xb'], CC, spec['cat']); keep = [i for i, k in enumerate(cats) if k]
            c['cats'] = [cats[i] for i in keep]
            for s_, ref in zip(c['series'], spec['vals']):
                vals = rng_vals(C['xb'], CC, ref); s_['v'] = [r6(vals[i]) for i in keep]
            # mã thêm mới (không có cột trong sheet): tính bằng cột cuối, tạm đổi mã ở các dòng tiêu đề
            m = re.match(r'\$?([A-Z]+)\$?(\d+):\$?([A-Z]+)\$?(\d+)', spec['cat'])
            lastc, hdr = col2n(m.group(3)), int(m.group(2))
            hdrs = sorted({hdr, 48, 52})
            for code in codes:
                if code in c['cats']: continue
                rows_ = [int(re.match(r'\$?[A-Z]+\$?(\d+)', ref).group(1)) for ref in spec['vals']]
                v = virtual(C['xb'], CC, {(h, lastc): code for h in hdrs}, [(r, lastc) for r in rows_])
                c['cats'].append(code)
                for s_, x in zip(c['series'], v): s_['v'].append(r6(x))
    # ---- D: chuỗi theo quý / năm từ 'Dữ liệu Chung' ----
    def blocks(dl, mode):
        out = {}; i = 0
        while i < len(dl):
            r = dl[i]
            if r and r[0] is not None and (i == 0 or dl[i - 1] == [None]):
                name, blk = str(r[0]).strip(), {}; k = i + 1
                while k < len(dl) and dl[k] != [None]:
                    cd = dl[k][0]; blk['TB' if cd == 'TB Nganh' else cd] = dl[k][1:]; k += 1
                out[name] = (r[1:], blk); i = k
            i += 1
        return out
    BQ, BY = blocks(C['dq'], 'Q'), blocks(C['dy'], 'Y')
    hq = [str(x) for x in BQ[next(iter(BQ))][0]]; s0 = hq.index('Q1 2019')
    D['quarters'] = hq[s0:]; D['asOf'] = hq[-1]
    hy = [int(x) for x in BY[next(iter(BY))][0]]; y0 = hy.index(2019)
    D['years'] = [str(y) for y in hy[y0:]]
    zero = lambda v: None if v is None or v == 0 or not isinstance(v, (int, float)) else (v if model['kind'] == 'securities' else v)
    for name in D['series']:
        if name in BQ:
            D['series'][name] = {k: [zero(num(x)) for x in v[s0:]] for k, v in BQ[name][1].items()}
        if name in BY:
            D['seriesY'][name] = {k: [None if (x is None or x == 0 or not isinstance(x, (int, float))) else float(f'{x:.6g}') for x in v[y0:]] for k, v in BY[name][1].items()}
    # ---- snapshot (sheet Tổng quan) ----
    xb = C['xb']; TQ = 'Tổng quan'
    row = lambda r, n: [(lambda v: None if isinstance(v, XErr) else v)(xb.get(TQ, r, c)) for c in range(1, n + 1)]
    if model['kind'] == 'bank':
        snap = []; last = 2
        mk = lambda v: {'code': v[1], 'TTS': num(v[2]), 'CV': num(v[3]), 'TG': num(v[4]), 'VCSH': num(v[5]), 'VDL': num(v[6]),
                        'NII': num(v[7]), 'NoII': num(v[8]), 'TOI': num(v[9]), 'PBT': num(v[10]), 'PBT_YoY': num(v[11])}
        for r in range(2, 60):
            if xb.get(TQ, r, 2) not in codes: break
            snap.append(mk(row(r, 14))); last = r
        have = {x['code'] for x in snap}
        for code in codes:  # mã thêm mới: tính theo dòng mẫu cuối, tạm đổi mã
            if code not in have:
                snap.append(mk(virtual(xb, TQ, {(last, 2): code}, [(last, c) for c in range(1, 15)])))
        D['snapshot'] = snap
        D.pop('pbtYTD', None); D.pop('plan', None); D.pop('dividends', None)
    else:
        snap = {}
        for r in range(2, 18):
            v = row(r, 12)
            if not v[1]: continue
            snap[v[1]] = {'code': v[1], 'TTS': num(v[2]), 'VCSH': num(v[3]), 'MARGIN': num(v[4]), 'FVTPL': num(v[5]),
                          'HTM': num(v[6]), 'AFS': num(v[7]), 'DT': num(v[8]), 'PBT': num(v[9]), 'PBT_LY': num(v[10])}
        for r in range(20, 36):
            v = row(r, 12)
            if v[1] in snap:
                snap[v[1]].update({'DT_MG': num(v[4]), 'LN_MG': num(v[5]), 'DT_CV': num(v[6]), 'LN_CV': num(v[7]),
                                   'LN_FVTPL': num(v[8]), 'LN_HTM': num(v[9]), 'LN_AFS': num(v[10]), 'LN_KHAC': num(v[11])})
        for s in snap.values():
            for k in ('MARGIN', 'FVTPL', 'HTM', 'AFS'):
                if s.get(k) == 0: s[k] = None
            s['PBT_YoY'] = (s['PBT'] / abs(s['PBT_LY']) - 1) if s['PBT'] is not None and s['PBT_LY'] else None
            s['MARGIN_VCSH'] = (s['MARGIN'] / s['VCSH']) if s['MARGIN'] is not None and s['VCSH'] else None
        def lastv(name, c):
            v = D['series'].get(name, {}).get(c) or []
            return next((x for x in reversed(v) if x is not None), None)
        for c in codes:
            if c not in snap:
                m, e = lastv('Dư nợ margin', c), lastv('VCSH thuộc về cổ đông công ty mẹ', c)
                snap[c] = {'code': c, 'VCSH': e, 'MARGIN': m, 'MARGIN_VCSH': (m / e) if m and e else None,
                           'FVTPL': lastv('FVTPL', c), 'HTM': lastv('HTM', c), 'AFS': lastv('AFS', c)}
        D['snapshot'] = [snap[c] for c in codes if c in snap]
        D.pop('marketShare', None); charts.pop('portfolio', None); charts.pop('portfolioDate', None)
    if model['kind'] == 'bank': bank_extras(model, codes, charts, D); bank_weighted_tb(model, codes, charts, D)
    return charts, D

# ---------- Chỉ số bổ sung cho Ngân hàng (không có trong file Excel gốc) ----------
X_PBT_YOY, X_AIR, X_AIR_TTS, X_AIR_VCSH = 'Tăng trưởng LNTT YoY (%)', 'Lãi dự thu', 'Lãi dự thu / Tổng tài sản (%)', 'Lãi dự thu / VCSH (%)'

def _sheet_row(rows, label):
    lab = label.strip().lower()
    return next((i for i, r in enumerate(rows) if r and isinstance(r[0], str) and r[0].strip().lower() == lab), None)

def _tb(d, L):
    out = []
    for i in range(L):
        xs = [a[i] for a in d.values() if i < len(a) and isinstance(a[i], (int, float))]
        out.append(sum(xs) / len(xs) if xs else None)
    return out

def bank_extras(model, codes, charts, D):
    """Tăng trưởng LNTT YoY (kèm cột LNTT) và Lãi dự thu (số tuyệt đối, /Tổng tài sản, /VCSH): ghi vào D (So sánh, xếp hạng)
    và charts (Chi tiết, Ngành). TB ngành = trung bình các ngân hàng trong danh sách (như macro file Excel)."""
    qD, yD = D['quarters'], D['years']
    def yoy(ser, lag):
        return [(None if i < lag or ser[i] is None or not ser[i - lag] else r6(ser[i] / abs(ser[i - lag]) - 1)) for i in range(len(ser))]
    pq, py = D['series'].get('Lợi nhuận trước thuế (PBT)', {}), D['seriesY'].get('Lợi nhuận trước thuế (PBT)', {})
    S = {X_PBT_YOY: {}, X_AIR: {}, X_AIR_TTS: {}, X_AIR_VCSH: {}}; SY = {k: {} for k in S}
    for c in codes:
        S[X_PBT_YOY][c] = yoy(pq.get(c) or [None] * len(qD), 4); SY[X_PBT_YOY][c] = yoy(py.get(c) or [None] * len(yD), 1)
        rows = model['sheets'][c]; h = rows[1]
        col = {(str(int(x)) if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x).strip()): j for j, x in enumerate(h) if x is not None}
        ia, it, ie = _sheet_row(rows, 'Các khoản lãi và phí phải thu'), _sheet_row(rows, 'TỔNG TÀI SẢN'), _sheet_row(rows, 'VỐN CHỦ SỞ HỮU')
        def g(i, per):
            j = col.get(str(per))
            if i is None or j is None or j >= len(rows[i]): return None
            v = rows[i][j]; return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        for tgt, pers in ((S, qD), (SY, yD)):
            air = [g(ia, p) for p in pers]; tts = [g(it, p) for p in pers]; eq = [g(ie, p) for p in pers]
            tgt[X_AIR][c] = [r6(a) if a else None for a in air]
            tgt[X_AIR_TTS][c] = [r6(a / t) if a and t else None for a, t in zip(air, tts)]
            tgt[X_AIR_VCSH][c] = [r6(a / e) if a and e else None for a, e in zip(air, eq)]
    def agg_yoy(src, lag, L):  # tăng trưởng của tổng LNTT các ngân hàng (trung bình tỷ lệ bị ngân hàng nhỏ làm méo)
        out = []
        for i in range(L):
            pr = [(a[i], a[i - lag]) for a in src.values() if i >= lag and i < len(a) and a[i] is not None and a[i - lag] is not None]
            den = sum(b for _, b in pr)
            out.append(sum(a for a, _ in pr) / abs(den) - 1 if pr and den else None)
        return out
    for name in S:
        S[name]['TB'] = [r6(x) for x in _tb(S[name], len(qD))]; SY[name]['TB'] = [r6(x) for x in _tb(SY[name], len(yD))]
        if name == X_PBT_YOY:
            S[name]['TB'] = [r6(x) for x in agg_yoy({c: pq.get(c) or [] for c in codes}, 4, len(qD))]
            SY[name]['TB'] = [r6(x) for x in agg_yoy({c: py.get(c) or [] for c in codes}, 1, len(yD))]
        D['series'][name] = S[name]; D['seriesY'][name] = SY[name]
        D.setdefault('meta', {})[name] = {'unit': 'tỷ' if name == X_AIR else '%'}
    cat = {c['name']: c for c in D['categories']}
    for cname, items in (('Tăng trưởng', [X_PBT_YOY]), ('Chất lượng tài sản', [X_AIR, X_AIR_TTS, X_AIR_VCSH])):
        if cname in cat:
            for it in items:
                if it not in cat[cname]['items']: cat[cname]['items'].append(it)
    # ---- charts: dòng số liệu theo kỳ của biểu đồ (quý: Q1/2022.., năm) ----
    qX = [q.replace('/', ' ') for q in charts['quarters']]; yX = [str(y) for y in charts['years']]
    def align(src, srcp, dstp):
        pos = {p: i for i, p in enumerate(srcp)}
        return [src[pos[p]] if p in pos and pos[p] < len(src) else None for p in dstp]
    RID = {X_PBT_YOY: 'x1', X_AIR: 'x2', X_AIR_TTS: 'x3', X_AIR_VCSH: 'x4'}
    for name, rid in RID.items():
        u = 'tỷ' if name == X_AIR else '%'
        charts['rows'][rid] = {'unit': u, 'v': {c: align(S[name][c], qD, qX) for c in codes}, 'y': {c: align(SY[name][c], yD, yX) for c in codes}}
        charts['rows'][rid + 'tb'] = {'unit': u, 'v': {'*': align(S[name]['TB'], qD, qX)}, 'y': {'*': align(SY[name]['TB'], yD, yX)}}
    PBT_ROW = next((r for r, row in charts['rows'].items() if str(r).isdigit() and any(
        x['name'] == 'Lợi nhuận trước thuế (PBT)' for d in charts['detail'] for p in d['parts'] for x in p['series'] if str(x['row']) == str(r))), None)
    DET = [
        {'key': 'Tăng trưởng LNTT', 'title': 'Lợi nhuận trước thuế và tăng trưởng YoY', 'group': 'Thu nhập & lợi nhuận', 'after': 'Lợi nhuận trước thuế',
         'parts': [{'kind': 'bar', 'grouping': 'clustered', 'sec': True, 'series': [{'name': 'Lợi nhuận trước thuế (PBT)', 'row': PBT_ROW, 'tb': False}]},
                   {'kind': 'line', 'grouping': 'standard', 'sec': False, 'series': [{'name': X_PBT_YOY, 'row': 'x1', 'tb': False}, {'name': X_PBT_YOY + ' TB Ngành', 'row': 'x1tb', 'tb': True}]}]},
        {'key': 'Lãi dự thu', 'title': 'Lãi dự thu', 'group': 'Chất lượng tài sản', 'after': None,
         'parts': [{'kind': 'bar', 'grouping': 'clustered', 'sec': True, 'series': [{'name': 'Lãi dự thu', 'row': 'x2', 'tb': False}]},
                   {'kind': 'line', 'grouping': 'standard', 'sec': False, 'series': [{'name': X_AIR_TTS, 'row': 'x3', 'tb': False}, {'name': X_AIR_TTS + ' TB Ngành', 'row': 'x3tb', 'tb': True}, {'name': X_AIR_VCSH, 'row': 'x4', 'tb': False}]}]},
    ]
    charts['detail'] = [d for d in charts['detail'] if not d.get('extra')]
    for d in DET:
        if d['key'] == 'Tăng trưởng LNTT' and PBT_ROW is None: continue
        d = {**{k: v for k, v in d.items() if k != 'after'}, 'extra': True}
        idx = next((i for i, x in enumerate(charts['detail']) if x['key'] == (DET[0]['after'] if d['key'] == 'Tăng trưởng LNTT' else '__')), None)
        if idx is None: idx = max((i for i, x in enumerate(charts['detail']) if x['group'] == d['group']), default=len(charts['detail']) - 1)
        charts['detail'].insert(idx + 1, d)
    # ---- Ngành: xếp hạng kỳ gần nhất ----
    charts['nganh'] = [c for c in charts['nganh'] if not c.get('extra')]
    def rank(ser, i):
        rows = [(c, ser[c][i]) for c in codes if i < len(ser[c]) and isinstance(ser[c][i], (int, float))]
        rows.sort(key=lambda x: -x[1]); return [c for c, _ in rows], [v for _, v in rows], (r6(sum(v for _, v in rows) / len(rows)) if rows else None)
    for name in (X_PBT_YOY, X_AIR_TTS):
        iq = len(qD) - 1; iy = len(yD) - 1
        cq, vq, tq = rank({c: S[name][c] for c in codes}, iq); cy, vy, ty = rank({c: SY[name][c] for c in codes}, iy)
        tq, ty = S[name]['TB'][iq], SY[name]['TB'][iy]
        charts['nganh'].append({'title': name, 'sub': name, 'unit': '%', 'key': name, 'extra': True, 'cats': cq, 'v': vq, 'tb': tq,
                                'y': {'cats': cy, 'v': vy, 'tb': ty}})

# ---------- TB ngành = bình quân CÓ TRỌNG SỐ (Khoa 18/12, B95) ----------
# File Excel gốc lấy trung bình cộng đơn giản các NH (NH nhỏ như SGB kéo lệch). Thay bằng bình quân có trọng số theo đúng mẫu số
# của từng chỉ số (= tổng tử số / tổng mẫu số toàn nhóm). Dòng sheet theo số thứ tự Indexs của công thức (1 = dòng đầu).
def bank_weighted_tb(model, codes, charts, D):
    qD, yD = D['quarters'], D['years']
    def mk(c):
        rows = model['sheets'][c]; h = rows[1]
        col = {(str(int(x)) if isinstance(x, (int, float)) and not isinstance(x, bool) else str(x).strip()): j for j, x in enumerate(h) if x is not None}
        it, ie = _sheet_row(rows, 'TỔNG TÀI SẢN'), _sheet_row(rows, 'VỐN CHỦ SỞ HỮU')
        def g(i, per):  # i: số dòng Indexs (1-based) hoặc ('lab', idx0)
            j = col.get(str(per)); i0 = i[1] if isinstance(i, tuple) else i - 1
            if i0 is None or j is None or i0 >= len(rows) or j >= len(rows[i0]): return None
            v = rows[i0][j]; return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
        return g, ('x', it), ('x', ie)
    def shift(pers, i, k, Y):
        if Y: return str(int(pers[i]) - k)
        q, y = int(pers[i][1]), int(pers[i][3:]); n = y * 4 + q - 1 - k; return f'Q{n % 4 + 1} {n // 4}'
    def q4prev(pers, i, Y): return str(int(pers[i]) - 1) if Y else f'Q4 {int(pers[i][3:]) - 1}'
    S = lambda g, rs, per: (None if any(g(r, per) is None for r in rs) else sum(g(r, per) for r in rs))
    A = lambda a, b: (None if a is None or b is None else (a + b) / 2)
    LOAN, NPLR = [15], [190, 191, 192]
    def W(name, g, TTS, EQ, pers, i, Y):
        p, p1 = pers[i], shift(pers, i, 1, Y)
        if name in ('NIM (%)', 'YOEA (%)'): return A(S(g, [6, 9, 15, 20], p), S(g, [6, 9, 15, 20], p1))
        if name == 'COF (%)': return A(S(g, [53, 54, 57, 60], p), S(g, [53, 54, 57, 60], p1))
        if name == 'CASA (%)': return g(57, p)
        if name in ('CIR (%)', 'Chi phí dự phòng / TOI (%)'): return g(107, p)
        if name in ('ROE (%)', 'ROA (%)'):
            r = EQ if name == 'ROE (%)' else TTS; return A(g(r, p), g(r, shift(pers, i, 1 if Y else 4, Y)))
        if name == 'LDR (%)': return S(g, [55, 57, 60], p)
        if name in ('NPL (%)', 'Nợ nhóm 2 (%)', 'Nợ dưới tiêu chuẩn (%)', 'Nợ nghi ngờ (%)', 'Nợ có khả năng mất vốn (%)', 'Dự phòng / Cho vay (%)') or name.startswith('Cho vay '): return g(15, p)
        if name in ('Trích lập/Cho vay (%)', 'Nợ xấu hình thành mới (%)'): return A(g(15, p), g(15, p1))
        if name == 'LLR (%)': return S(g, NPLR, p)
        if name == 'Tăng trưởng tín dụng YTD (%)': return g(15, q4prev(pers, i, Y))
        if name == 'Tăng trưởng tiền gửi YTD (%)': return g(57, q4prev(pers, i, Y))
        lag = shift(pers, i, 1 if Y else 4, Y)
        if name == 'Tăng trưởng TOI YoY (%)': return g(107, lag)
        if name == 'Tăng trưởng NII YoY (%)': return g(94, lag)
        if name == 'Tăng trưởng NonII YoY (%)': t, n = g(107, lag), g(94, lag); return None if t is None or n is None else t - n
        if name == 'Lãi dự thu / Tổng tài sản (%)': return g(TTS, p)
        return 'skip'
    G = {c: mk(c) for c in codes}
    def wtb(ser, pers, name, Y):
        out = []
        for i in range(len(pers)):
            num = den = 0.0; ok = False
            for c in codes:
                a = ser.get(c) or []; v = a[i] if i < len(a) else None
                if not isinstance(v, (int, float)): continue
                g, TTS, EQ = G[c]; w = W(name, g, TTS, EQ, pers, i, Y)
                if w == 'skip': return None
                if w is None or w <= 0: continue
                num += v * w; den += w; ok = True
            out.append(r6(num / den) if ok and den else None)
        return out
    done = {}
    for key, pers, Y in (('series', qD, False), ('seriesY', yD, True)):
        for name, ser in D[key].items():
            if 'TB' not in ser: continue
            tb = wtb(ser, pers, name, Y)
            if tb is not None: ser['TB'] = tb; done.setdefault(name, {})[key] = tb
    # dòng TB của biểu đồ Chi tiết + số TB ở bảng xếp hạng Ngành
    qX = [q.replace('/', ' ') for q in charts['quarters']]; yX = [str(y) for y in charts['years']]
    def align(src, srcp, dstp):
        pos = {p: i for i, p in enumerate(srcp)}
        return [src[pos[p]] if p in pos and pos[p] < len(src) else None for p in dstp]
    alias = {'TT Tín dụng - TB Ngành (%)': 'Tăng trưởng tín dụng YTD (%)', 'TT Tiền gửi - TB Ngành (%)': 'Tăng trưởng tiền gửi YTD (%)'}
    for d in charts['detail']:
        for p in d['parts']:
            for x in p['series']:
                if not x.get('tb'): continue
                name = alias.get(x['name'], x['name'].replace(' TB Ngành', '').strip())
                if name not in done or str(x['row']) not in charts['rows']: continue
                r = charts['rows'][str(x['row'])]
                if 'series' in done[name]: r['v'] = {'*': align(done[name]['series'], qD, qX)}
                if 'seriesY' in done[name]: r['y'] = {'*': align(done[name]['seriesY'], yD, yX)}
    for c in charts['nganh']:
        name = c.get('sub')
        if name in done:
            if 'series' in done[name]: c['tb'] = done[name]['series'][-1]
            if 'seriesY' in done[name] and isinstance(c.get('y'), dict): c['y']['tb'] = done[name]['seriesY'][-1]

def add_code(model, code, vc):
    """Thêm 1 mã mới (ngân hàng / CTCK) chưa có trong file Excel: dựng sheet theo khung sheet của mã đầu danh sách
    (các sheet mã cùng cấu trúc), rồi đổ số Vietcap. TB ngành, xếp hạng… tự tính lại trên danh sách mới."""
    if code in model['codes']: return update_code(model, code, vc)
    base = model['sheets'][model['codes'][0]]
    tpl = [list(r) if i < 2 else ([r[0]] if r else []) for i, r in enumerate(base)]
    rows = extend_sheet(tpl, vc)
    new, st = fill(rows, vc)
    model['sheets'][code] = _prune(model, new); model['codes'].append(code)
    st['new'] = True
    return st

def remove_code(model, code):
    if code in model['codes']:
        model['codes'].remove(code); model['sheets'].pop(code, None)

def virtual(xb, sheet, setv, cells):
    """Tính các ô 'cells' khi tạm đặt giá trị 'setv' {(r,c): v} (như đổi mã ở 1 dòng/cột mẫu trong Excel)."""
    S = xb.s[sheet]['v']; old = {k: S.get(k) for k in setv}
    S.update(setv); xb.reset()
    try: return [(lambda v: None if isinstance(v, XErr) else v)(xb.get(sheet, r, c)) for r, c in cells]
    finally:
        for k, v in old.items():
            if v is None: S.pop(k, None)
            else: S[k] = v
        xb.reset()

def _prune(model, rows):
    """Chỉ giữ số ở các dòng công thức có dùng (model['keep']) để file mô hình gọn; dòng khác chỉ giữ nhãn."""
    keep = set(model.get('keep') or [])
    if not keep: return rows
    return [r if (i < 2 or i in keep) else ([r[0]] if r else []) for i, r in enumerate(rows)]

def update_code(model, code, vc):
    """Thay sheet số liệu của 1 mã bằng file Vietcap mới (trong model). Trả thống kê."""
    if code not in model['codes']: raise ValueError(f'{code} không có trong danh sách {model["kind"]}')
    rows = extend_sheet(model['sheets'][code], vc)
    new, st = fill(rows, vc)
    model['sheets'][code] = _prune(model, new)
    return st
