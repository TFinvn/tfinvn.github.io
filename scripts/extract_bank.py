"""Trích dữ liệu từ file Excel ngân hàng ra public/data.json.
Dùng: python3 -I scripts/extract_bank.py <file.xlsm> data/sectors/bank.json
Mỗi quý chỉ cần chạy lại với file mới.
"""
import sys, json, math, re
import openpyxl

SRC, OUT = sys.argv[1], sys.argv[2]
wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)

def num(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
        return v
    return None

# ---- Danh sách ngân hàng, nhóm ----
names, focus = {}, {}
for r in wb['Công thức'].iter_rows(min_row=2, max_col=4, values_only=True):
    if r[1]:
        names[r[1]] = r[2]; focus[r[1]] = r[3]
    else:
        break

seg, snapshot, cur = {}, [], None
ov = list(wb['Tổng quan'].iter_rows(values_only=True))
hdr1 = ov[0]
for r in ov[1:17]:
    if r[0]: cur = r[0]
    seg[r[1]] = {'SOBs': 'Quốc doanh', 'NHTM lớn': 'NHTM lớn', 'NHTM vừa': 'NHTM vừa'}.get(cur, cur)
    snapshot.append({'code': r[1], 'TTS': num(r[2]), 'CV': num(r[3]), 'TG': num(r[4]), 'VCSH': num(r[5]),
                     'VDL': num(r[6]), 'NII': num(r[7]), 'NoII': num(r[8]), 'TOI': num(r[9]),
                     'PBT': num(r[10]), 'PBT_YoY': num(r[11])})

# Tên đầy đủ theo CafeF (29/11/2026)
FULL_NAMES = {"VCB": "Ngân hàng Thương mại Cổ phần Ngoại thương Việt Nam", "BID": "Ngân hàng Thương mại Cổ phần Đầu tư và Phát triển Việt Nam", "CTG": "Ngân hàng Thương mại Cổ phần Công thương Việt Nam", "TCB": "Ngân hàng TMCP Kỹ Thương Việt Nam (Techcombank)", "VPB": "Ngân hàng Thương mại Cổ phần Việt Nam Thịnh Vượng", "MBB": "Ngân hàng Thương mại Cổ phần Quân đội", "ACB": "Ngân hàng Thương mại Cổ phần Á Châu", "HDB": "Ngân hàng TMCP Phát triển T.P Hồ Chí Minh", "STB": "Ngân hàng Thương mại Cổ phần Sài Gòn Tài Lộc", "SHB": "Ngân hàng Thương mại Cổ phần Sài Gòn - Hà Nội", "LPB": "Ngân hàng Thương mại Cổ phần Lộc Phát Việt Nam", "VIB": "Ngân hàng Thương mại Cổ phần Quốc tế Việt Nam", "TPB": "Ngân hàng Thương mại Cổ phần Tiên Phong", "EIB": "Ngân hàng Thương mại Cổ phần Xuất nhập khẩu Việt Nam", "MSB": "Ngân hàng Thương mại Cổ phần Hàng hải Việt Nam", "OCB": "Ngân hàng Thương mại Cổ phần Phương Đông"}

banks = [{'code': c, 'name': FULL_NAMES.get(c, names.get(c, c)), 'segment': seg.get(c, ''), 'focus': focus.get(c, '')}
         for c in [s['code'] for s in snapshot]]
codes = [b['code'] for b in banks]

# ---- Chuỗi chỉ số theo quý (Dữ liệu Chung) ----
rows = list(wb['Dữ liệu Chung'].iter_rows(values_only=True))
quarters = [q for q in rows[0][1:] if q]
START = quarters.index('Q1 2019')  # 2018 thiếu dữ liệu 4 quý trượt -> bỏ
quarters_out = quarters[START:]

CATS = [
    ('Sinh lời', ['NIM (%)', 'YOEA (%)', 'COF (%)', 'CASA (%)', 'CIR (%)', 'ROA (%)', 'ROE (%)']),
    ('Tăng trưởng', ['Tăng trưởng tín dụng YTD (%)', 'Tăng trưởng tiền gửi YTD (%)', 'LDR (%)',
                     'Tăng trưởng NII YoY (%)', 'Tăng trưởng NonII YoY (%)', 'Tăng trưởng TOI YoY (%)']),
    ('Thu nhập & lợi nhuận', ['Thu nhập lãi thuần (NII)', 'Thu nhập ngoài lãi (NonII)', 'Thu nhập phí thuần (NFI)',
                              'Tổng thu nhập hoạt động (TOI)', 'Lợi nhuận trước thuế (PBT)', 'Lợi nhuận sau thuế (PAT)']),
    ('Chất lượng tài sản', ['NPL (%)', 'Nợ nhóm 2 (%)', 'Nợ xấu hình thành mới (%)', 'LLR (%)',
                            'Chi phí dự phòng / TOI (%)', 'Trích lập/Cho vay (%)', 'Dự phòng / Cho vay (%)',
                            'Nợ dưới tiêu chuẩn (%)', 'Nợ nghi ngờ (%)', 'Nợ có khả năng mất vốn (%)']),
    ('Cơ cấu cho vay', ['Cho vay KHCN (%)', 'Cho vay KHDN (%)', 'Cho vay Bất động sản và tư vấn (%)',
                        'Cho vay Xây dựng (%)', 'Cho vay Sản xuất (%)', 'Cho vay Thương mại (%)',
                        'Cho vay Dịch vụ cộng đồng và cá nhân (%)', 'Cho vay Ngắn hạn (%)',
                        'Cho vay Trung hạn (%)', 'Cho vay Dài hạn (%)']),
    ('An toàn vốn', ['CAR (%)', 'SMLR (%)']),
]

series, meta = {}, {}
for i, r in enumerate(rows):
    name = r[0]
    if not name or r[1] != 'Q1 2018':
        continue
    block = {}
    for j in range(i + 1, min(i + 19, len(rows))):
        code = rows[j][0]
        if not code: break
        key = 'TB' if code == 'TB Nganh' else code
        vals = [num(v) for v in rows[j][1 + START:1 + len(quarters)]]
        vals = [None if (v is None or v == 0) else v for v in vals]  # 0 = chưa có số liệu
        block[key] = vals
    nonnull = sum(1 for k, v in block.items() if k != 'TB' for x in v if x is not None)
    if nonnull < 20:
        continue  # chỉ số gần như trống (vd CAR) -> bỏ
    series[name] = block
    meta[name] = {'unit': '%' if '%' in name else 'tỷ'}

categories = []
for cat, items in CATS:
    ok = [n for n in items if n in series]
    if ok: categories.append({'name': cat, 'items': ok})

# ---- Cổ tức tiền mặt (đ/cp) ----
dividends = {}
ws = wb['Cổ tức']
drows = list(ws.iter_rows(values_only=True))
dh = drows[0]
for r in drows[1:]:
    if not isinstance(r[0], (int, str)) or not str(r[0]).isdigit():
        break  # hết bảng cổ tức tiền mặt (phía dưới là bảng YIELD)
    y = str(r[0])
    for k, c in enumerate(dh[1:], start=1):
        if c in codes and num(r[k]):
            dividends.setdefault(c, {})[y] = r[k]

# ---- Kế hoạch LNTT 2026 vs thực hiện ----
plan = {}
kr = list(wb['Kế hoạch kinh doanh'].iter_rows(values_only=True))
years = kr[0]
col26 = [k for k, v in enumerate(years) if v == 2026]
for r in kr[2:]:
    if r[0] in codes and r[0] not in plan:  # chỉ lấy bảng đầu tiên
        hist = {}
        for k, v in enumerate(years):
            if isinstance(v, int) and 2000 < v < 2100 and k + 1 < len(r):
                if num(r[k]) or num(r[k + 1]):
                    hist[str(v)] = {'plan': num(r[k]), 'actual': num(r[k + 1])}
        plan[r[0]] = hist

# LNTT luỹ kế 9T 2026 từ chuỗi quý
pbt = series.get('Lợi nhuận trước thuế (PBT)', {})
ytd = {}
for c in codes:
    v = pbt.get(c, [])
    s = [v[quarters_out.index(q)] for q in quarters_out if q.endswith('2026') and v and v[quarters_out.index(q)] is not None]
    ytd[c] = sum(s) if s else None

out = {
    'asOf': quarters_out[-1],
    'sector': 'bank', 'entities': banks, 'quarters': quarters_out,
    'categories': categories, 'meta': meta, 'series': series,
    'snapshot': snapshot, 'dividends': dividends, 'plan': plan, 'pbtYTD': ytd,
}
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
print('ok', len(series), 'chỉ số;', len(quarters_out), 'quý;', len(banks), 'NH')
