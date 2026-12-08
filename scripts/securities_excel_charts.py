"""Chứng khoán: dữ liệu cho 40 biểu đồ sheet 'Chi tiết' (tính lại cho từng CTCK) + bảng Danh mục tự doanh.
Ghi data/sectors/securities_charts.json"""
import sys, json, re, warnings, pathlib
warnings.filterwarnings('ignore')
import openpyxl
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from xlcalc import Book
from xlcharts import read_charts
import yearly

SRC = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/uploads/87e15559-File_Ch_ng_kho_n_Q3-2026_6.xlsm'
OUT = pathlib.Path(__file__).resolve().parent.parent / 'data' / 'sectors' / 'securities_charts.json'
CD = 'Dữ liệu Biểu đồ Chi tiết'

wbv = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
codes = [r[0] for r in wbv['Công thức'].iter_rows(min_row=2, min_col=2, max_col=2, values_only=True) if r[0]]
vals = {c: [list(r) for r in wbv[c].iter_rows(values_only=True)] for c in codes}
dlc = [list(r) for r in wbv['Dữ liệu Chung'].iter_rows(values_only=True)]
cached = [list(r) for r in wbv[CD].iter_rows(values_only=True)]
sel = list(wbv['Chi tiết'].iter_rows(min_row=1, max_row=1, values_only=True))[0][1]

wbf = openpyxl.load_workbook(SRC, read_only=False, keep_vba=False)
ws = wbf[CD]
formulas, labels = {}, {}
for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=2):
    a, b = row[0], row[1]
    labels[a.row] = a.value
    v = b.value
    formulas[a.row] = v.text if hasattr(v, 'text') else v
bk = Book(formulas, vals, dlc, codes, None, None)
bk.labels = labels
ncols = max(i for i, v in enumerate(cached[1]) if v) + 1
qlabels, y = [], None
for j in range(1, ncols):
    y = cached[0][j] or y; qlabels.append(f"{cached[1][j]}/{y}")
series = lambda code, row: [bk.run(code, c + 1).cell(row, c + 1) for c in range(1, ncols)]

charts = [c for c in read_charts(SRC, ['Chi tiết'])]
rowref = lambda ref: int(re.search(r'\$(\d+)(?::|$)', ref.split('!')[1]).group(1))
need = sorted({rowref(s['val']) for c in charts for p in c['parts'] for s in p['series']})
tbrows = {rowref(s['val']) for c in charts for p in c['parts'] for s in p['series'] if (s['name'] or '').startswith('TBN')}

# ---- Đối chiếu với số Excel đang hiện (mã đang chọn) — trừ dòng TBN (file lấy nhầm dòng kế tiếp; dùng TB ngành) ----
bad = checked = 0
for r in need:
    mine = series(sel, r)
    for j, v in enumerate(mine):
        ex = cached[r - 1][j + 1]
        if isinstance(ex, (int, float)):
            checked += 1
            if v is None or abs(v - ex) > 1e-6 * max(1, abs(ex)):
                bad += 1
                if bad <= 10: print('LỆCH', r, labels[r], qlabels[j], ex, v)
print(f'Đối chiếu {sel}: {checked} ô, lệch {bad}')

GROUPS = [
    ('Sinh lời', ['Doanh thu từng mảng', 'Tỷ trọng doanh thu từng mảng', 'Lợi nhuận từng mảng', 'Tỷ trọng Lợi nhuận từng mảng',
                  'Lợi nhuận trước thuế', 'Doanh thu', 'Biên lợi nhuận gộp', 'Biên LNTT', 'Biên LNST', 'Biên lợi nhuận từng mảng', 'ROA', 'ROE']),
    ('Tăng trưởng', ['Tăng trưởng từng mảng']),
    ('Cho vay margin', ['Tỷ lệ Margin', 'Tăng trưởng số tiền Margin cho vay', 'Lợi suất cho vay Margin', 'Chi phí lãi vay', 'Cho vay ký quỹ', 'Mảng cho vay']),
    ('Môi giới', ['Mảng Môi giới', 'BLN Môi giới', 'Mảng IB']),
    ('Cơ cấu vốn', ['BVPS', 'Cấu trúc phân bổ tài sản']),
]
def group_of(t):
    for g, ks in GROUPS:
        if t in ks: return g
    return 'Tự doanh'
r6 = lambda x: None if x is None or not isinstance(x, (int, float)) else float(f'{x:.6g}')
PCT_NAMES = ('(%)', ' / ', 'Tỷ lệ', 'Tăng trưởng', 'Lợi suất', 'BLN', 'Hiệu suất', 'Lãi gộp FVTPL/', 'Chi phí lãi vay /', 'Margin / VCSH', 'BLNTT')
def unit_of(name, allv):
    xs = [abs(v) for v in allv if isinstance(v, (int, float))]
    if name and any(k in name for k in PCT_NAMES): return '%'
    if name in ('BVPS', 'TBN BVPS'): return 'đ'
    return 'tỷ'

out = {'asOf': qlabels[-1], 'quarters': qlabels, 'codes': codes, 'detail': [], 'rows': {}}
for c in charts:
    t = re.sub(r'\s*\([A-Z]{3}\)$', '', c['title'])
    parts = [{'kind': p['kind'].replace('Chart', ''), 'grouping': p['grouping'], 'sec': p['secondary'],
              'series': [{'name': s['name'], 'row': rowref(s['val']), 'tb': (s['name'] or '').startswith('TBN')} for s in p['series']]} for p in c['parts']]
    out['detail'].append({'title': t, 'group': group_of(t), 'parts': parts})
names = {}
for c in out['detail']:
    for p in c['parts']:
        for s in p['series']: names.setdefault(s['row'], s['name'])
for r in need:
    data = {code: [r6(v) for v in series(code, r)] for code in codes}
    if all(data[k] == data[codes[0]] for k in codes): data = {'*': data[codes[0]]}
    allv = [v for a in data.values() for v in a]
    out['rows'][str(r)] = {'unit': unit_of(names[r], allv), 'v': data}
years, seriesY, dlcY = yearly.setup(wbf, wbv, codes, vals, formulas, labels)
out['years'] = years
for r in need:
    d = {code: [r6(v) for v in seriesY(code, r)] for code in codes}
    if all(all(a[i] == d[codes[0]][i] for a in d.values()) for i in range(len(years))): d = {'*': d[codes[0]]}
    out['rows'][str(r)]['y'] = d
seen = {}
for c in out['detail']:
    k = c['title']; seen[k] = seen.get(k, 0) + 1; c['key'] = k if seen[k] == 1 else f'{k} ({seen[k]})'

# ---- Danh mục tự doanh ----
dm = [list(r) for r in wbv['Danh mục tự doanh'].iter_rows(min_row=1, max_col=10, values_only=True)]
m = re.search(r'\((\d+)/(\d+)/(\d+)\)', str(dm[0][9]))
out['portfolioDate'] = f'{m.group(1)}/{m.group(2)}/20{m.group(3)}' if m else ''
pf, cur = {}, None
def numv(x):
    try: return float(x) if x not in (None, '') else None
    except (TypeError, ValueError): return None
for r in dm[1:]:
    if not any(r[:9]): continue
    if r[0]: cur = str(r[0]).strip()
    if not cur or not r[2]: continue
    pf.setdefault(cur, []).append({'cat': r[1], 'ma': r[2], 'kl': numv(r[3]), 'gv': numv(r[4]), 'gtt': numv(r[5]),
                                   'vgv': numv(r[6]), 'vtt': numv(r[7]), 'll': numv(r[8]), 'pct': numv(r[9])})
out['portfolio'] = pf
OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
from collections import Counter
print('ghi', OUT.name, OUT.stat().st_size // 1024, 'KB |', len(out['detail']), 'biểu đồ', Counter(c['group'] for c in out['detail']), '| danh mục', len(pf), 'CTCK, ngày giá', out['portfolioDate'])
print({k: v['unit'] for k, v in out['rows'].items()})
