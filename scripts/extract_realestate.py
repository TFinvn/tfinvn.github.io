"""Trích dữ liệu ngành Bất động sản -> data/sectors/realestate.json
Dùng: python3 -I scripts/extract_realestate.py "File Bất động sản Q?-20??.xlsx" data/sectors/realestate.json
"""
import sys, json, os, statistics
sys.path.insert(0, os.path.dirname(__file__))
import openpyxl
from common import num, blocks

SRC, OUT = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)

NAMES = {'DIG': 'Tổng Công ty DIC', 'NLG': 'BĐS Nam Long', 'NVL': 'Novaland', 'KDH': 'Nhà Khang Điền',
         'PDR': 'BĐS Phát Đạt', 'DXG': 'Tập đoàn Đất Xanh', 'HDC': 'PT Nhà Bà Rịa - Vũng Tàu',
         'HDG': 'Tập đoàn Hà Đô', 'NTL': 'PT Đô thị Từ Liêm', 'CEO': 'Tập đoàn C.E.O',
         'IDJ': 'Đầu tư IDJ Việt Nam', 'VHM': 'Vinhomes', 'TCH': 'Tài chính Hoàng Huy'}

def qkey(p):  # 'Q4 2024' giữ nguyên
    return str(p).strip()

# --- Chuỗi dài từ sheet BDS (Người mua trả tiền trước, Hàng tồn kho; Q1/2022 trở đi) ---
long = {}
bd = list(wb['BDS'].iter_rows(values_only=True))
for i, r in enumerate(bd[:-1]):
    nxt = bd[i + 1]
    if r[0] and nxt and nxt[1] == 'Q1':
        years, y = [], None
        for k in range(1, len(r)):
            if r[k] is not None and str(r[k]).strip(): y = str(r[k]).strip()
            if nxt[k] in ('Q1', 'Q2', 'Q3', 'Q4'): years.append((k, f'{nxt[k]} {y}'))
        blk = {}
        for j in range(i + 2, len(bd)):
            code = bd[j][0]
            if not code: break
            blk[str(code).strip()] = {q: num(bd[j][k]) for k, q in years}
        long[str(r[0]).strip()] = blk

# --- Dữ liệu Quý & Năm (khối 13 doanh nghiệp) ---
def read_blocks(sheet, first):
    rows = [tuple(list(r)[:9]) for r in wb[sheet].iter_rows(values_only=True)]
    return blocks(rows, first)

BQ = read_blocks('Dữ liệu Quý', 'Q4 2024')
BY = read_blocks('Dữ liệu Năm', 2018)
codes = [c for c in next(iter(BQ.values()))['rows'] if c in NAMES]

# Trục quý chung
all_q = set()
for blk in long.values():
    for d in blk.values(): all_q.update(d)
for b in BQ.values(): all_q.update(map(qkey, b['periods']))
qsort = lambda q: (int(q[-4:]), int(q[1]))
quarters = sorted(all_q, key=qsort)

RENAME = {'Tăng tưởng người mua trả tiền trước (QoQ)': 'Tăng trưởng người mua trả tiền trước (QoQ)',
          'Lợi nhuận ròng': 'Lợi nhuận sau thuế'}
PCT = lambda n: '/' in n or n.startswith('Tăng trưởng') or n in ('ROE', 'ROA', 'Tỷ trọng lợi nhuận mảng tài chính')

def build(B, periods_out, keyf):
    ser = {}
    for name, b in B.items():
        if name in NAMES or name not in b and not b['rows']: continue
        nm = RENAME.get(name, name)
        idx = {keyf(p): k for k, p in enumerate(b['periods'])}
        data = {}
        for c in codes:
            vals = b['rows'].get(c)
            if not vals: continue
            data[c] = [vals[idx[p]] if p in idx and idx[p] < len(vals) else None for p in periods_out]
        if sum(1 for v in data.values() for x in v if x is not None) < 10: continue
        ser[nm] = data
    return ser

seriesQ = build(BQ, quarters, qkey)
years = [str(y) for y in BY[next(iter(BY))]['periods']]
seriesY = build(BY, years, lambda p: str(int(float(p))) if str(p).replace('.0', '').isdigit() else str(p))

# Ghép chuỗi dài cho 2 chỉ số có ở sheet BDS
for src, nm in (('Người mua trả tiền trước', 'Người mua trả tiền trước'), ('Hàng tồn kho', 'Hàng tồn kho')):
    blk = next((v for k, v in long.items() if k.startswith(src[:10])), None)
    if blk:
        seriesQ[nm] = {c: [blk.get(c, {}).get(q) for q in quarters] for c in codes}

# "TB ngành" = trung vị (tránh bị VHM kéo lệch)
def add_median(ser):
    for nm, data in ser.items():
        n = len(next(iter(data.values())))
        med = []
        for k in range(n):
            xs = [v[k] for v in data.values() if v[k] is not None]
            med.append(statistics.median(xs) if len(xs) >= 3 else None)
        data['TB'] = med
add_median(seriesQ); add_median(seriesY)

meta = {}
for nm in set(seriesQ) | set(seriesY):
    meta[nm] = {'unit': '%' if PCT(nm) else 'tỷ'}

CATS = [
    ('Kết quả kinh doanh', ['Doanh thu thuần', 'Lợi nhuận gộp', 'Lợi nhuận từ HĐKD', 'Lợi nhuận sau thuế',
                            'LNTT', 'ROE', 'ROA']),
    ('Bán hàng & tồn kho', ['Người mua trả tiền trước', 'Tăng trưởng người mua trả tiền trước (QoQ)', 'Hàng tồn kho',
                            'Hàng tồn kho/Tổng tài sản', 'DT chưa thực hiện ngắn hạn', 'DT chưa thực hiện dài hạn']),
    ('Sức khỏe tài chính', ['Tiền mặt/Nợ ngắn hạn', 'Tổng nợ vay/VCSH', 'Nợ phải trả/TTS',
                            '(Tiền mặt + đầu tư ngắn hạn)/Tổng tài sản', '(Phải thu ngắn + dài)/Tổng tài sản']),
    ('Bảng cân đối', ['Tiền và tương đương tiền', 'Các khoản phải thu', 'Phải thu ngắn hạn', 'Phải thu dài hạn',
                      'Tài sản cố định', 'NỢ PHẢI TRẢ', 'Vốn chủ sở hữu', 'Nợ ngắn hạn', 'Nợ dài hạn',
                      'Vay ngắn hạn', 'Vay dài hạn']),
]
categories = []
for c, items in CATS:
    ok = [n for n in items if n in seriesQ or n in seriesY]
    if ok: categories.append({'name': c, 'items': ok})

# --- Bảng phụ ---
safety = {'criteria': [], 'rows': {}}
sr = list(wb['Độ an toàn tài chính'].iter_rows(values_only=True))
safety['criteria'] = [str(x) for x in sr[0][1:6] if x]
for r in sr[1:]:
    if r[0] in NAMES:
        safety['rows'][r[0]] = [num(x) for x in r[1:6]]

projects, cdt = [], None
for r in list(wb['Các dự án bàn giao 2026 - 2028'].iter_rows(values_only=True))[1:]:
    if not r[1]: continue
    if r[0]: cdt = r[0]
    projects.append({'cdt': cdt, 'name': r[1], 'loc': r[2], 'open': str(r[3]) if r[3] else '',
                     'handover': str(r[4]) if r[4] else '', 'note': r[5] or ''})

# Danh mục dự án theo doanh nghiệp (sheet riêng từng mã)
portfolio = {}
for c in codes:
    if c not in wb.sheetnames: continue
    rows = list(wb[c].iter_rows(values_only=True))
    h = next((i for i, r in enumerate(rows) if r and r[0] == 'TÊN DỰ ÁN'), None)
    if h is None: continue
    items = []
    for r in rows[h + 1:]:
        if not r or not r[0]: break
        items.append({'name': r[0], 'loc': r[1] or '', 'type': r[2] or '', 'area': r[4] or '',
                      'status': r[5] or '', 'inventory': r[6] or '', 'price': r[7] or ''})
    if items: portfolio[c] = items

# Bối cảnh ngành: nguồn cung & lãi suất vay mua nhà
ng = list(wb['Ngành'].iter_rows(values_only=True))
supply = [{'label': r[0], 'open': num(r[1]), 'sold': num(r[2])} for r in ng[5:8] if r[0]]
rates = [{'label': r[0], 'low': num(r[1]), 'high': num(r[2])} for r in ng[14:] if r[0]]

# Tên đầy đủ theo CafeF (29/11/2026)
FULL_NAMES = {"DIG": "Tổng Công ty Cổ phần Đầu tư Phát triển Xây dựng", "NLG": "Công ty Cổ phần Đầu tư Nam Long", "NVL": "Công ty Cổ phần Tập đoàn Đầu tư Địa ốc No Va", "KDH": "Công ty Cổ phần Đầu tư và Kinh doanh nhà Khang Điền", "PDR": "Công ty Cổ phần Phát triển Bất động sản Phát Đạt", "DXG": "Công ty Cổ phần BLUEMARQ GROUP", "HDC": "Công ty Cổ phần Phát triển nhà Bà Rịa-Vũng Tàu", "HDG": "Công ty Cổ phần Tập đoàn Hà Đô", "NTL": "Công ty Cổ phần Phát triển Đô thị Từ Liêm", "CEO": "Công ty Cổ phần Tập đoàn C.E.O", "IDJ": "Công ty Cổ phần Đầu tư IDJ Việt Nam", "VHM": "Công ty Cổ phần Vinhomes", "TCH": "Công ty Cổ phần Đầu tư Dịch vụ Tài chính Hoàng Huy"}
entities = [{'code': c, 'name': FULL_NAMES.get(c, NAMES[c]), 'segment': '', 'focus': ''} for c in codes]
out = {'sector': 'realestate', 'asOf': quarters[-1], 'entities': entities, 'quarters': quarters,
       'years': years, 'categories': categories, 'meta': meta, 'series': seriesQ, 'seriesY': seriesY,
       'safety': safety, 'projects': projects, 'portfolio': portfolio, 'supply': supply, 'rates': rates}
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print('ok', len(seriesQ), 'chỉ số quý;', len(seriesY), 'chỉ số năm;', len(quarters), 'quý;', len(entities), 'DN;',
      len(projects), 'dự án;', len(portfolio), 'DN có danh mục')
