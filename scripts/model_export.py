"""Xuất 'mô hình tính' (công thức + nhãn, không kèm số liệu) từ file Excel mẫu -> data/engine/*.json
để trang admin tính lại trên trình duyệt. Dùng: python3 scripts/model_export.py production "File Sản xuất.xlsm" """
import sys, json, pathlib, warnings, openpyxl
warnings.filterwarnings('ignore')
OUT = pathlib.Path(__file__).resolve().parent.parent / 'data' / 'engine'
t = lambda v: getattr(v, 'text', v)

def production(src):
    wb = openpyxl.load_workbook(src)
    sheets = {}
    for sn in ['CDKT', 'KQKD', 'LCTT', 'Note']:
        ws = wb[sn]
        labels = {str(r): t(ws.cell(r, 1).value) for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value is not None and not (isinstance(t(ws.cell(r, 1).value), str) and t(ws.cell(r, 1).value).startswith('='))}
        f = {}
        for row in ws.iter_rows():
            for c in row:
                v = t(c.value)
                if isinstance(v, str) and v.startswith('=') and c.column >= 2: f[f'{c.row},{c.column}'] = v
        sheets[sn] = {'labels': labels, 'f': f, 'nrows': ws.max_row}
    ws = wb['Dữ liệu chỉ số']
    f = {}
    for row in ws.iter_rows():
        for c in row:
            v = t(c.value)
            if isinstance(v, str) and v.startswith('=') and c.column >= 2: f[f'{c.row},{c.column}'] = v.replace('\r', ' ').replace('\n', ' ')
    labels = {str(r): t(ws.cell(r, 1).value) for r in range(2, ws.max_row + 1) if ws.cell(r, 1).value is not None}
    head = [t(ws.cell(1, c).value) for c in range(2, ws.max_column + 1)]
    # Chỉ tiêu thêm cho nhóm BĐS (tab Tổng quan / Chi tiết / So sánh) — đối chiếu khớp File BĐS cũ
    from openpyxl.utils import get_column_letter as L
    M_ = lambda sh, r, X: f"INDEX({sh},{r},MATCH({X}$1,{sh}!$1:$1,0))"
    EXTRA = {
        'BĐS·Phải thu khách hàng': lambda X: M_('CDKT', 11, X),
        'BĐS·Tiền mặt/Nợ ngắn hạn': lambda X: f"{M_('CDKT', 3, X)}/{M_('CDKT', 69, X)}",
        'BĐS·Hàng tồn kho/TTS': lambda X: f"{M_('CDKT', 20, X)}/{M_('CDKT', 67, X)}",
        'BĐS·Tỷ trọng LN tài chính': lambda X: f"({M_('KQKD', 7, X)}+{M_('KQKD', 8, X)})/{M_('KQKD', 18, X)}",
        'BĐS·LNTT': lambda X: M_('KQKD', 18, X),
        'BĐS·CP tài chính': lambda X: M_('KQKD', 8, X),
        'BĐS·Book Value': lambda X: f"{M_('CDKT', 99, X)}-{M_('CDKT', 117, X)}",
        'BĐS·CP phát hành': lambda X: f"{M_('CDKT', 102, X)}*100000",
    }
    r0 = ws.max_row + 2
    for i, (lab, fx) in enumerate(EXTRA.items()):
        labels[str(r0 + i)] = lab
        for c in range(2, ws.max_column + 1): f[f'{r0 + i},{c}'] = '=' + fx(L(c))
    sheets['Dữ liệu chỉ số'] = {'labels': labels, 'f': f, 'head': head, 'ncols': ws.max_column}
    names = {dn.name: dn.attr_text for dn in wb.defined_names.values() if dn.name in ('CDKT', 'KQKD', 'LCTT', 'Note')} if hasattr(wb.defined_names, 'values') else {}
    if not names:
        names = {n: wb.defined_names[n].attr_text for n in ('CDKT', 'KQKD', 'LCTT', 'Note') if n in wb.defined_names}
    ws = wb['Dữ liệu biểu đồ']
    rowlabels = {str(r): str(t(ws.cell(r, 1).value)).strip() for r in range(1, ws.max_row + 1) if ws.cell(r, 1).value is not None}
    return {'kind': 'production', 'sheets': sheets, 'names': names, 'rowlabels': rowlabels}

def fin(src, kind):
    """Ngân hàng / Chứng khoán: công thức các sheet cần tính + sheet số liệu từng mã (đầu vào, được thay khi tải file mới)."""
    import re
    sys.path.insert(0, str(pathlib.Path(__file__).parent))
    from xlcharts import read_charts
    wbf = openpyxl.load_workbook(src); wbv = openpyxl.load_workbook(src, read_only=True, data_only=True)
    c = wbf['Công thức']
    codes = [c.cell(r, 2).value for r in range(2, c.max_row + 1) if c.cell(r, 2).value]
    tables = [[c.cell(r, 8).value, t(c.cell(r, 9).value), t(c.cell(r, 10).value)] for r in range(2, c.max_row + 1) if c.cell(r, 8).value]
    years = [int(c.cell(1, j).value) for j in range(16, 40) if isinstance(c.cell(1, j).value, (int, float))]
    dsm = list(wbv['Danh sách các mục'].iter_rows(min_row=1, max_row=2, values_only=True))
    headsY = [int(x) for x in dsm[0][1:] if x not in (None, '')]
    headsQ = [x for x in dsm[1][1:] if x]
    CD = {'bank': 'Dữ liệu Biểu đồ Ngân hàng', 'securities': 'Dữ liệu Biểu đồ Chi tiết'}[kind]
    ws = wbf[CD]; d1f, d1l = {}, {}
    for row in ws.iter_rows(min_row=1, max_row=ws.max_row, max_col=2):
        a, b = row; d1l[str(a.row)] = t(a.value); d1f[str(a.row)] = t(b.value)
    cached = list(wbv[CD].iter_rows(min_row=1, max_row=2, values_only=True))
    d1n = max(i for i, v in enumerate(cached[1]) if v) + 1 - 1   # số cột kỳ
    m = re.search(r'MATCH\("([^"]+)"', ''.join(str(v) for v in d1f.values() if isinstance(v, str)))
    d1start = m.group(1) if m else 'Q1 2022'
    DEPS = {'bank': ['Tổng quan', 'Dữ liệu biểu đồ không Macro', 'Danh sách các mục', 'Mục trong BCTC', 'Chỉ số', 'Chi tiết', 'Công thức'],
            'securities': ['Tổng quan', 'Dữ liệu biểu đồ không Macro', 'Danh sách các mục', 'Mục BCTC', 'Chỉ số', 'Chi tiết', 'Công thức']}[kind]
    xl = {}
    for sn in DEPS:
        w = wbf[sn]; v, f = {}, {}
        for row in w.iter_rows():
            for cell in row:
                x = t(cell.value)
                if x is None: continue
                if isinstance(x, str) and x.startswith('='): f[f'{cell.row},{cell.column}'] = x.replace('\r', ' ').replace('\n', ' ')
                elif sn != 'Danh sách các mục' or cell.column == 1 or cell.row <= 2: v[f'{cell.row},{cell.column}'] = x
        xl[sn] = {'v': v, 'f': f}
    names = {d: wbf.defined_names[d].attr_text for d in wbf.defined_names}
    names = {k: v for k, v in names.items() if not v.startswith('OFFSET') and '[' not in v}
    sheets = {}
    for code in codes:
        sheets[code] = [[x for x in r] for r in wbv[code].iter_rows(values_only=True)]
        while sheets[code] and all(x is None for x in sheets[code][-1]): sheets[code].pop()
    cocau = []
    if kind == 'bank':
        rgx = lambda ref: ref.split('!')[1]
        for ch in read_charts(src, ['Cơ cấu']):
            if 'theo ngành' in ch['title']: continue
            p = ch['parts'][0]
            cocau.append({'title': ch['title'], 'cat': rgx(p['series'][0]['cat']), 'vals': [rgx(s['val']) for s in p['series']]})
    return {'kind': kind, 'codes': codes, 'tables': tables, 'years': years, 'headsY': headsY, 'headsQ': headsQ,
            'd1': {'name': CD, 'f': d1f, 'labels': d1l, 'n': d1n, 'start': d1start}, 'xl': xl, 'names': names,
            'sheets': sheets, 'cocau': cocau}

if __name__ == '__main__':
    kind, src = sys.argv[1], sys.argv[2]
    OUT.mkdir(parents=True, exist_ok=True)
    m = production(src) if kind == 'production' else fin(src, kind)
    p = OUT / f'{kind}_model.json'
    p.write_text(json.dumps(m, ensure_ascii=False, separators=(',', ':'), default=lambda o: None), encoding='utf-8')
    print(p, p.stat().st_size // 1024, 'KB')
