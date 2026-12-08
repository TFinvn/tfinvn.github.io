"""Dựng dữ liệu nhóm Sản xuất + Bất động sản (BCTC) từ File Sản xuất (đã tính lại cho từng mã bằng sx_fill.py + LibreOffice).
Ra: data/sectors/production.json, production_charts.json, realestate_bctc.json"""
import sys, json, re, glob, warnings, pathlib, openpyxl
warnings.filterwarnings('ignore')
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from xlcharts import read_charts
import os
TEMPLATE = os.environ.get('SX_TEMPLATE', '/tmp/tf2/sx.xlsm'); WORK = os.environ.get('SX_WORK', '/tmp/tf2/w')
OUT = pathlib.Path(__file__).resolve().parent.parent / 'data' / 'sectors'
RE = 'VHM TCH PDR NVL NTL NLG KDH KBC IDJ IDC HDG HDC DXG DIG CEO'.split()
NAMES = json.load(open(pathlib.Path(__file__).parent / 'production_names.json'))  # tên đầy đủ lấy từ CafeF

tpl = openpyxl.load_workbook(TEMPLATE)
ws = tpl['Dữ liệu biểu đồ']
labels = {r: ws.cell(r, 1).value for r in range(1, ws.max_row + 1)}
fmts = {r: ws.cell(r, 2).number_format for r in range(1, ws.max_row + 1)}
def unit_of(r):
    l, f = str(labels[r] or ''), fmts[r] or ''
    if '%' in f: return '%'
    if 'Số ngày' in l or 'Kỳ lưu chuyển' in l: return 'ngày'
    if 'Vòng quay' in l or 'Khả năng thanh toán' in l or 'D/E' in l or '/VCSH' in l: return 'x'
    return 'tỷ'
codes = sorted(pathlib.Path(p).stem for p in glob.glob(f'{WORK}/*.done'))
WORKY = os.environ.get('SX_WORKY', '/tmp/tf2/wy')  # cùng mã, chạy ở chế độ NAM (sx_fill.py ... Y)
num = lambda x: float(f'{x:.6g}') if isinstance(x, (int, float)) and not isinstance(x, bool) else None
def chiso(f):  # sheet 'Dữ liệu chỉ số' đã tính: {tên chỉ số: [giá trị theo cột]}, tiêu đề cột
    R = [list(r) for r in openpyxl.load_workbook(f, read_only=True, data_only=True)['Dữ liệu chỉ số'].iter_rows(values_only=True)]
    n = max(j for j, h in enumerate(R[0]) if h is not None) + 1
    return R[0][1:n], {str(r[0]).strip(): [num(x) for x in r[1:n]] for r in R[1:] if r[0] is not None}
vq, vy = {}, {}
for c in codes:
    quarters, vq[c] = chiso(f'{WORK}/{c}.xlsx')
    years, vy[c] = chiso(f'{WORKY}/{c}.xlsx')
quarters = list(quarters); years = [int(y) for y in years]
def series(c, r): return vq[c].get(str(labels[r]).strip())
def seriesY(c, r): return vy[c].get(str(labels[r]).strip())

GROUPS = [
    ('Kết quả kinh doanh', ['Biểu đồ doanh thu và lợi nhuận', 'Biểu đồ doanh thu và lợi nhuận gộp', 'Biểu đồ doanh thu và lợi nhuận ròng', 'Doanh thu',
        'Lợi nhuận gộp', 'Lợi nhuận sau thuế', 'Biên lợi nhuận', 'Cấu trúc lợi nhuận trước thuế', 'Cấu trúc chi phí',
        'Chi phí sản xuất kinh doanh theo yếu tố', 'Lợi nhuận Tài chính']),
    ('Hiệu quả & dòng tiền', ['Hiệu quả sử dụng vốn', 'Biểu đồ lưu chuyển dòng tiền', 'Khả năng thanh toán lãi vay',
        'Tương quan dòng tiền HĐKD và nghĩa vụ lãi tích luỹ', 'Nghĩa vụ lãi tích luỹ']),
    ('Vốn lưu động', ['Hàng tồn kho', 'Vòng quay hàng tồn kho', 'Phải thu ngắn hạn', 'Phải thu dài hạn', 'Tỷ trọng khoản phải thu',
        'Người mua trả tiền trước', 'Doanh thu chưa thực hiện', 'Năng lực quản trị vốn lưu động']),
    ('Tài sản & nguồn vốn', ['Cơ cấu tài sản ngắn hạn', 'Cơ cấu tài sản dài hạn', 'Tài sản cố định', 'Diễn biến hoạt động kinh doanh vốn',
        'Đầu tư tài chính ngắn hạn và dài hạn', 'Tỷ lệ nợ/VCSH', 'Cơ cấu nguồn nợ vay']),
]
ORDER = [t for _, ts in GROUPS for t in ts]
gof = {t: g for g, ts in GROUPS for t in ts}
rowref = lambda ref: int(re.search(r'\$(\d+)(?::|$)', ref.split('!')[1]).group(1))
detail = []
for ch in read_charts(TEMPLATE, ['Biểu đồ']):
    t = re.sub(r'\s*\([A-Z]{3}\)$', '', ch['title'])
    detail.append({'title': t, 'key': t, 'group': gof.get(t, 'Kết quả kinh doanh'),
                   'parts': [{'kind': p['kind'].replace('Chart', ''), 'grouping': p['grouping'], 'sec': p['secondary'],
                              'series': [{'name': s['name'], 'row': rowref(s['val']), 'tb': False} for s in p['series']]} for p in ch['parts']]})
detail.sort(key=lambda c: ORDER.index(c['title']) if c['title'] in ORDER else 99)
need = sorted({s['row'] for c in detail for p in c['parts'] for s in p['series']})

def xl(sel):
    return {'asOf': quarters[-1], 'names': {c: NAMES.get(c, c) for c in sel}, 'quarters': [q.replace(' ', '/') for q in quarters], 'years': years, 'codes': sel, 'detail': detail,
            'rows': {str(r): {'unit': unit_of(r), 'v': {c: series(c, r) for c in sel}, 'y': {c: seriesY(c, r) for c in sel}} for r in need}}
prod = [c for c in codes if c not in RE]; re_ = [c for c in codes if c in RE]
json.dump(xl(prod), open(OUT / 'production_charts.json', 'w'), ensure_ascii=False, separators=(',', ':'))
json.dump(xl(re_), open(OUT / 'realestate_bctc.json', 'w'), ensure_ascii=False, separators=(',', ':'))

# Dữ liệu dạng chỉ số (cho ô số liệu, So sánh) — mỗi dòng của "Dữ liệu biểu đồ"
cats = []
used = set()
for g, ts in GROUPS:
    items = []
    for c in detail:
        if c['group'] != g: continue
        for p in c['parts']:
            for s in p['series']:
                n = labels[s['row']]
                if n not in used: used.add(n); items.append(n)
    cats.append({'name': g, 'items': items})
rowof = {labels[r]: r for r in need}
D = {'sector': 'production', 'asOf': quarters[-1], 'quarters': quarters, 'years': years,
     'entities': [{'code': c, 'name': NAMES.get(c, c)} for c in prod], 'categories': cats,
     'meta': {n: {'unit': unit_of(r)} for n, r in rowof.items()},
     'series': {n: {c: series(c, r) for c in prod} for n, r in rowof.items()},
     'seriesY': {n: {c: seriesY(c, r) for c in prod} for n, r in rowof.items()}}
json.dump(D, open(OUT / 'production.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('Sản xuất:', prod, '| BĐS:', re_, '| biểu đồ', len(detail), '| chỉ số', len(rowof))
print({labels[r]: unit_of(r) for r in need})
