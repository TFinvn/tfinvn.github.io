"""Trích dữ liệu ngành Chứng khoán -> data/sectors/securities.json
Dùng: python3 -I scripts/extract_securities.py "File Chứng khoán Q?-20??.xlsm" data/sectors/securities.json
"""
import sys, json, os
sys.path.insert(0, os.path.dirname(__file__))
import openpyxl
from common import num, blocks

SRC, OUT = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)

# Tên công ty
names = {}
for r in wb['Công thức'].iter_rows(min_row=2, max_col=4, values_only=True):
    if r[1]:
        names[r[1]] = r[2]
names.setdefault('LPS', 'Chứng khoán LPBank')
names.setdefault('KAI', 'Chứng khoán KAFI')
names['LPS'] = names['LPS'] or 'Chứng khoán LPBank'
names['KAI'] = names['KAI'] or 'Chứng khoán KAFI'

# Tổng quan: nhóm + số liệu quý gần nhất
ov = list(wb['Tổng quan'].iter_rows(values_only=True))
seg, snap, cur = {}, {}, None
SEGNAME = {'Cho vay Margin': 'Thiên về cho vay margin', 'Tự doanh': 'Thiên về tự doanh'}
for r in ov[1:17]:
    if not r[1]: continue
    if r[0]: cur = SEGNAME.get(r[0], r[0])
    seg[r[1]] = cur
    snap[r[1]] = {'code': r[1], 'TTS': num(r[2]), 'VCSH': num(r[3]), 'MARGIN': num(r[4]), 'FVTPL': num(r[5]),
                  'HTM': num(r[6]), 'AFS': num(r[7]), 'DT': num(r[8]), 'PBT': num(r[9]), 'PBT_LY': num(r[10])}
for r in ov[19:35]:  # cơ cấu lợi nhuận quý gần nhất
    if r[1] in snap:
        snap[r[1]].update({'DT_MG': num(r[4]), 'LN_MG': num(r[5]), 'DT_CV': num(r[6]), 'LN_CV': num(r[7]),
                           'LN_FVTPL': num(r[8]), 'LN_HTM': num(r[9]), 'LN_AFS': num(r[10]), 'LN_KHAC': num(r[11])})
for s in snap.values():
    for k in ('MARGIN', 'FVTPL', 'HTM', 'AFS'):
        if s.get(k) == 0: s[k] = None   # 0 = không có số liệu
for s in snap.values():
    s['PBT_YoY'] = (s['PBT'] / abs(s['PBT_LY']) - 1) if s['PBT'] is not None and s['PBT_LY'] else None
    s['MARGIN_VCSH'] = (s['MARGIN'] / s['VCSH']) if s['MARGIN'] is not None and s['VCSH'] else None

rows = list(wb['Dữ liệu Chung'].iter_rows(values_only=True))
B = blocks(rows, 'Q1 2018')
quarters = B[next(iter(B))]['periods']
START = quarters.index('Q1 2019')
quarters_out = quarters[START:]
codes = [k for k in B[next(iter(B))]['rows'] if k != 'TB Nganh']

PCT_EXTRA = {'Yield margin', 'Tự doanh / Tổng tài sản', 'Tự doanh / VCSH'}
UNIT_D = {'BVPS', 'EPS cơ bản', 'EPS pha loãng'}
SKIP = {'Cổ phiếu đang lưu hành', 'SLCP lưu hành', 'EPS pha loãng'}
series, meta = {}, {}
for name, blk in B.items():
    if name in SKIP: continue
    data = {}
    for code, vals in blk['rows'].items():
        key = 'TB' if code == 'TB Nganh' else code
        v = vals[START:]
        data[key] = [None if x is None or x == 0 else x for x in v]
    if sum(1 for k, v in data.items() if k != 'TB' for x in v if x is not None) < 20:
        continue
    series[name] = data
    meta[name] = {'unit': '%' if ('%' in name or name in PCT_EXTRA) else ('đ' if name in UNIT_D else 'tỷ')}

CATS = [
    ('Sinh lời', ['ROE (%)', 'ROA (%)', 'Biên LNTT (%)', 'Biên LNST (%)', 'Biên lợi nhuận gộp (%)']),
    ('Tăng trưởng', ['Tăng trưởng doanh thu YoY (%)', 'Tăng trưởng LNTT YoY (%)', 'Tăng trưởng LNST YoY (%)',
                     'Tăng trưởng margin (%)', 'Tăng trưởng tài sản tự doanh (%)']),
    ('Cho vay margin', ['Dư nợ margin', 'Margin rate (%)', 'Funding cost (%)', 'Margin spread (%)', 'Yield margin',
                        'Tỷ lệ margin ĐANG CHO VAY (%)', 'LN cho vay', 'CP mảng cho vay']),
    ('Môi giới', ['Tỷ trọng DT môi giới (%)', 'Biên LN môi giới (%)', 'Take rate môi giới (%)',
                  'Take rate cổ phiếu (%)', 'LN môi giới']),
    ('Tự doanh', ['Tài sản tự doanh', 'FVTPL', 'HTM', 'AFS', 'Tự doanh / Tổng tài sản', 'Tự doanh / VCSH',
                  'DT tự doanh', 'LN tự doanh', 'Tỷ trọng DT tự doanh (%)', 'Tỷ trọng LN tự doanh (%)',
                  'Biên LN tự doanh (%)']),
    ('Cơ cấu vốn', ['Tổng tài sản / VCSH (%)', 'Nợ phải trả / VCSH (%)', 'VCSH thuộc về cổ đông công ty mẹ',
                    'BVPS', 'EPS cơ bản']),
]
categories = [{'name': c, 'items': [n for n in items if n in series]} for c, items in CATS]
categories = [c for c in categories if c['items']]

# Thị phần môi giới HOSE (theo quý)
share = {'periods': [], 'rows': {}}
tp = list(wb['Thị phần'].iter_rows(values_only=True))
hdr = tp[0]
qcols = [k for k, v in enumerate(hdr) if isinstance(v, str) and v.startswith('Q') and '/' in v]
share['periods'] = [hdr[k].replace('/', '/') for k in qcols]
for r in tp[1:]:
    name = r[9] if len(r) > 9 else None
    if not name or not isinstance(name, str) or name.startswith('Tổng'):
        if r[0] and str(r[0]).startswith('Tổng'):
            share['total'] = [num(r[k]) for k in qcols]
        continue
    share['rows'][name] = [num(r[k]) for k in qcols]

# Công ty chưa có trong sheet Tổng quan (vd LPS, KAI): lấy từ chuỗi quý gần nhất
def lastv(name, c):
    v = series.get(name, {}).get(c) or []
    return next((x for x in reversed(v) if x is not None), None)
for c in codes:
    if c not in snap:
        m, e = lastv('Dư nợ margin', c), lastv('VCSH thuộc về cổ đông công ty mẹ', c)
        snap[c] = {'code': c, 'VCSH': e, 'MARGIN': m, 'MARGIN_VCSH': (m / e) if m and e else None,
                   'FVTPL': lastv('FVTPL', c), 'HTM': lastv('HTM', c), 'AFS': lastv('AFS', c)}

# Tên đầy đủ theo CafeF (29/11/2026)
FULL_NAMES = {"SSI": "Công ty Cổ phần Chứng khoán SSI", "VND": "Công ty Cổ phần Chứng khoán VNDIRECT", "HCM": "Công ty Cổ phần Chứng khoán Thành phố Hồ Chí Minh", "VCI": "Công ty Cổ phần Chứng khoán VIETCAP", "VIX": "Công ty Cổ phần Chứng khoán VIX", "MBS": "Công ty Cổ phần Chứng khoán MB", "FTS": "Công ty Cổ phần Chứng khoán FPT", "SHS": "Công ty Cổ phần Chứng khoán Sài Gòn - Hà Nội", "BSI": "Công ty Cổ phần Chứng khoán BIDV", "DSE": "Công ty Cổ phần Chứng khoán DNSE", "CTS": "Công ty Cổ phần Chứng khoán VietinBank", "VDS": "Công ty Cổ phần Chứng khoán Rồng Việt", "ORS": "Công ty Cổ phần Chứng khoán Tiên Phong", "VCK": "Công ty Cổ phần Chứng khoán VPS", "VPX": "Công ty Cổ phần Chứng khoán VPBANK", "TCX": "Công ty Cổ phần Chứng khoán Kỹ Thương", "LPS": "Công ty Cổ phần Chứng khoán LPS", "KAI": "Công ty Cổ phần Chứng khoán KAFI"}
entities = [{'code': c, 'name': FULL_NAMES.get(c, names.get(c, c)), 'segment': seg.get(c, ''), 'focus': ''} for c in codes]
out = {'sector': 'securities', 'asOf': quarters_out[-1], 'entities': entities, 'quarters': quarters_out,
       'categories': categories, 'meta': meta, 'series': series,
       'snapshot': [snap[c] for c in codes if c in snap], 'marketShare': share}
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print('ok', len(series), 'chỉ số;', len(quarters_out), 'quý;', len(entities), 'CTCK; thị phần', len(share['rows']))
