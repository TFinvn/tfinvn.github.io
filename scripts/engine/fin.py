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
        r = int(r)
        for key, fn, L in (('v', C['seriesQ'], len(C['quarters'])), ('y', C['seriesY'], len(C['years']))):
            d = {code: [r6(v) for v in fn(code, r)] for code in codes}
            if all(all(a[i] == d[codes[0]][i] for a in d.values()) for i in range(L)): d = {'*': d[codes[0]]}
            row[key] = d
    if model['kind'] == 'bank':
        for c in charts['nganh']:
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
    return charts, D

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
