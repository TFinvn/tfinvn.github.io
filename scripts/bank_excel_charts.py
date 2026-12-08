"""Ngân hàng: dựng dữ liệu cho các biểu đồ y như file Excel.
 - Chi tiết: tính lại sheet 'Dữ liệu Biểu đồ Ngân hàng' cho cả 16 NH (Excel chỉ tính NH đang chọn)
 - Ngành:   đọc 'Dữ liệu Biểu đồ Ngành' (so 16 NH ở quý mới nhất)
 - Cơ cấu:  đọc 'Dữ liệu biểu đồ không Macro'
Bỏ mọi biểu đồ cho vay theo ngành kinh tế (theo yêu cầu 01/12/2026)."""
import sys, json, re, warnings, pathlib
warnings.filterwarnings('ignore')
import openpyxl
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from xlcalc import Book
from xlcharts import read_charts
import yearly

SRC = sys.argv[1] if len(sys.argv) > 1 else '/mnt/user-data/uploads/6df7f95a-File_Ng_n_h_ng_Q3-2026_2.xlsm'
OUT = pathlib.Path(__file__).resolve().parent.parent / 'data' / 'sectors' / 'bank_charts.json'
CD = 'Dữ liệu Biểu đồ Ngân hàng'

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
# cột B..T = Q1 2022 .. Q3 2026 (theo tiêu đề sheet)
ncols = max(i for i, v in enumerate(cached[1]) if v) + 1
qlabels = []
y = None
for j in range(1, ncols):
    y = cached[0][j] or y; qlabels.append(f"{cached[1][j]}/{y}")

def series(code, row):
    return [bk.run(code, c + 1).cell(row, c + 1) for c in range(1, ncols)]

# ---- Kiểm tra: NH đang chọn trong Excel phải khớp số Excel đang hiện ----
bad = 0; checked = 0
for r in range(3, len(cached) + 1):
    if not isinstance(formulas.get(r), str) or not formulas[r].startswith('='): continue
    mine = series(sel, r)
    for j, v in enumerate(mine):
        ex = cached[r - 1][j + 1]
        if isinstance(ex, (int, float)):
            checked += 1
            if v is None or abs(v - ex) > 1e-6 * max(1, abs(ex)):
                bad += 1
                if bad <= 12: print('LỆCH', r, labels[r], qlabels[j], 'excel=', ex, 'tính=', v)
print(f'Đối chiếu {sel}: {checked} ô, lệch {bad}')

# ================== Xuất JSON cho web ==================
DROP = ('theo ngành', 'Cơ cấu ngành', 'Cho vay BĐS', 'Cho vay Sản xuất', 'Cho vay dịch vụ cá nhân', 'Cho vay Thương mại', 'Cho vay Xây dựng')
GROUPS = [
    ('Sinh lời', ['NIM', 'Biên lãi ròng', 'ROA', 'ROE', 'COF', 'CIR', 'CASA']),
    ('Tăng trưởng', ['Tăng trưởng']),
    ('Thu nhập & lợi nhuận', ['Thu nhập hoạt động', 'Cơ cấu thu nhập hoạt động', 'Thu nhập ngoài lãi', 'Lợi nhuận trước thuế']),
    ('Chất lượng tài sản', ['NPL', 'Nợ xấu - NPL', 'Tỷ lệ nợ xấu hình thành mới', 'Cơ cấu nợ', 'Tỷ trọng nợ', 'LLR', 'Các khoản dự phòng']),
    ('Cơ cấu cho vay', ['Cơ cấu cho vay theo thời hạn', 'Tỷ trọng cho vay theo thời gian', 'Tỷ trọng cho vay theo nhóm khách hàng', 'Chênh lệch Cho vay']),
]
def group_of(t):
    for g, keys in GROUPS:
        for k in keys:
            if (k == 'Tăng trưởng' and t.startswith('Tăng trưởng')) or t == k or (k in ('Chênh lệch Cho vay',) and t.startswith(k)):
                return g
    return 'An toàn vốn'

rowref = lambda ref: int(re.search(r'\$(\d+)(?::|$)', ref.split('!')[1]).group(1))
def r6(x):
    return None if x is None or not isinstance(x, (int, float)) else float(f'{x:.6g}')
def unit_of(name, vals):
    if '(%)' in (name or '') or '%' in (name or ''): return '%'
    xs = [abs(v) for v in vals if isinstance(v, (int, float))]
    return '%' if xs and max(xs) <= 3 else 'tỷ'

charts = read_charts(SRC, ['Chi tiết', 'Ngành', 'Cơ cấu'])
out = {'asOf': qlabels[-1], 'quarters': qlabels, 'codes': codes, 'detail': [], 'rows': {}, 'nganh': [], 'cocau': []}
need = set()
for c in charts:
    if c['sheet'] != 'Chi tiết' or any(d in c['title'] for d in DROP): continue
    title = re.sub(r'\s*\([A-Z]{3}\)$', '', c['title'])
    parts = []
    for p in c['parts']:
        sers = []
        for s in p['series']:
            r = rowref(s['val']); need.add(r)
            sers.append({'name': s['name'], 'row': r, 'tb': 'TB Ngành' in (s['name'] or '') or 'TB ngành' in (s['name'] or '')})
        parts.append({'kind': p['kind'].replace('Chart', ''), 'grouping': p['grouping'], 'sec': p['secondary'], 'series': sers})
    out['detail'].append({'title': title, 'group': group_of(title), 'parts': parts})
for r in sorted(need):
    data = {code: [r6(v) for v in series(code, r)] for code in codes}
    allv = [v for a in data.values() for v in a]
    tb = labels[r] and 'TB' in str(labels[r])
    if all(all(a[i] == data[codes[0]][i] for a in data.values()) for i in range(len(qlabels))):
        data = {'*': data[codes[0]]}  # giống nhau cho mọi NH (dòng TB ngành)
    out['rows'][str(r)] = {'unit': unit_of(None, allv), 'v': data}
# ---- Theo năm (chế độ NAM của file) ----
years, seriesY, dlcY = yearly.setup(wbf, wbv, codes, vals, formulas, labels)
out['years'] = years
for r in sorted(need):
    d = {code: [r6(v) for v in seriesY(code, r)] for code in codes}
    if all(all(a[i] == d[codes[0]][i] for a in d.values()) for i in range(len(years))): d = {'*': d[codes[0]]}
    out['rows'][str(r)]['y'] = d
# unit theo tên chuỗi (ưu tiên)
for c in out['detail']:
    for p in c['parts']:
        for s in p['series']:
            if '(%)' in (s['name'] or ''): out['rows'][str(s['row'])]['unit'] = '%'

def cached_sheet(name):
    ws = wbv[name]; return [list(r) for r in ws.iter_rows(values_only=True)]
def rng(sheet, ref):
    m = re.search(r'\$([A-Z]+)\$(\d+):\$([A-Z]+)\$(\d+)', ref)
    from openpyxl.utils import column_index_from_string as ci
    c1, r1, c2, r2 = ci(m.group(1)), int(m.group(2)), ci(m.group(3)), int(m.group(4))
    return [sheet[r - 1][c - 1] if r - 1 < len(sheet) and c - 1 < len(sheet[r - 1]) else None for r in range(r1, r2 + 1) for c in range(c1, c2 + 1)]

NG = cached_sheet('Dữ liệu Biểu đồ Ngành'); seen = set(); mism = []; nganhY = []
for c in charts:
    if c['sheet'] != 'Ngành': continue
    s = c['parts'][0]['series'][0]; r = rowref(s['val'])
    name = s['name']; t0 = c['title'].rsplit(' - ', 1)[0]
    if any(d in t0 for d in DROP) or any(d in name for d in ('Bất động sản', 'Sản xuất', 'Thương mại', 'Xây dựng', 'Dịch vụ cộng đồng')): continue
    if r in seen: mism.append((t0, name, 'trùng')); continue
    seen.add(r)
    if t0.lower().replace(' ', '') not in name.lower().replace(' ', ''): mism.append((t0, name, ''))
    cats = rng(NG, s['cat']); vals = rng(NG, s['val'])
    tb = rng(NG, c['parts'][1]['series'][0]['val'])[0] if len(c['parts']) > 1 else None
    pairs = [(k, r6(v)) for k, v in zip(cats, vals) if k]
    BAD = ('Tăng trưởng thu nhập ngoài lãi', 'Tỷ suất sinh lợi trên Tài sản Có sinh lãi', 'Tiền gửi của TCTD khác / Nợ phải trả', 'Cấu phần nợ cấp 1')
    title = re.sub(r'\s*\(%\)$', '', name) if t0 in BAD else t0  # tiêu đề Excel lệch dữ liệu -> lấy theo tên dòng dữ liệu
    yl, yrows, ytb = yearly.nganh_latest(dlcY, name)
    nganhY.append({'cats': [k for k, _ in yrows], 'v': [r6(v) for _, v in yrows], 'tb': r6(ytb) if isinstance(ytb, (int, float)) else None})
    out['nganh'].append({'title': title, 'sub': name, 'unit': unit_of(name, [v for _, v in pairs]),
                         'cats': [k for k, _ in pairs], 'v': [v for _, v in pairs], 'tb': r6(tb) if isinstance(tb, (int, float)) else None})
out['quarterNganh'] = c['title'].rsplit(' - ', 1)[-1] if charts else ''
for a, b in zip(out['nganh'], nganhY): a['y'] = b
out['yearNganh'] = str(years[-1])
print('Ngành theo năm thiếu:', [a['title'] for a in out['nganh'] if not a['y']['cats']])

CC = cached_sheet('Dữ liệu biểu đồ không Macro')
for c in charts:
    if c['sheet'] != 'Cơ cấu' or 'theo ngành' in c['title']: continue
    p = c['parts'][0]
    cats = rng(CC, p['series'][0]['cat'])
    keep = [i for i, k in enumerate(cats) if k]
    sers = [{'name': s['name'], 'v': [r6(x) for i, x in enumerate(rng(CC, s['val'])) if i in keep]} for s in p['series']]
    out['cocau'].append({'title': c['title'], 'grouping': p['grouping'], 'unit': unit_of(p['series'][0]['name'], [v for s in sers for v in s['v']]),
                         'cats': [cats[i] for i in keep], 'series': sers})

def uniq(lst):
    seen = {}
    for c in lst:
        k = c['title']; seen[k] = seen.get(k, 0) + 1
        c['key'] = k if seen[k] == 1 else f'{k} ({seen[k]})'
for k in ('detail', 'nganh', 'cocau'): uniq(out[k])
OUT.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print('ghi', OUT, OUT.stat().st_size // 1024, 'KB |', len(out['detail']), 'Chi tiết,', len(out['nganh']), 'Ngành,', len(out['cocau']), 'Cơ cấu')
print('Tiêu đề Excel khác dữ liệu (Ngành):'); [print('  ', m) for m in mism]
