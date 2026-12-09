"""Tính 'Dữ liệu chỉ số' của File Sản xuất cho 1 mã từ file BCTC Vietcap — thay cho sx_fill.py + LibreOffice.
model: xuất bởi scripts/model_export.py (công thức + nhãn của file mẫu). vc: {tên sheet Vietcap: [dòng]}."""
from xleval import Book

MAP = [('CDKT', 'Balance Sheet'), ('KQKD', 'Income Statement'), ('LCTT', 'Cash Flow'), ('Note', 'Note')]

def _isnum(h): return isinstance(h, (int, float)) and not isinstance(h, bool)

def build_book(model, vc, code, mode='Q'):
    sheets = {}
    for dst, src in MAP:
        m = model['sheets'][dst]
        v = {(int(r), 1): lab for r, lab in m['labels'].items()}
        f = {}
        if dst != 'Note':
            for k, fx in m['f'].items():
                r, c = map(int, k.split(',')); f[(r, c)] = fx
        B = vc[src]
        hdr = B[10]
        if mode == 'Y': cols = [j for j, h in enumerate(hdr) if _isnum(h)]
        else: cols = [j for j, h in enumerate(hdr) if isinstance(h, str) and h.startswith('Q')]
        nrows = m['nrows']
        for k, j in enumerate(cols):
            h = hdr[j]
            v[(1, 2 + k)] = int(h) if (mode == 'Y' and _isnum(h)) else h
            for r in range(2, nrows + 1):
                if r + 10 > len(B): break
                if (r, 1) not in v and (len(B[r + 9]) == 0 or B[r + 9][0] is None): continue
                if (r, 2 + k) in f: continue
                x = B[r + 9][j] if j < len(B[r + 9]) else None
                v[(r, 2 + k)] = x / 1e9 if _isnum(x) else x
        if dst != 'Note':
            for (r, c) in list(f):
                if c >= 2: pass
        sheets[dst] = {'v': v, 'f': f}
    # Biểu đồ: B1 = mã, B2 = QUY/NAM
    sheets['Biểu đồ'] = {'v': {(1, 2): code, (2, 2): 'NAM' if mode == 'Y' else 'QUY'}, 'f': {}}
    # Dữ liệu chỉ số
    m = model['sheets']['Dữ liệu chỉ số']
    v = {(int(r), 1): lab for r, lab in m['labels'].items()}
    f = {}
    for k, fx in m['f'].items():
        r, c = map(int, k.split(',')); f[(r, c)] = fx
    if mode == 'Y':
        yrs = [int(h) for h in vc['Balance Sheet'][10] if _isnum(h)]
        for c in range(2, m['ncols'] + 1): v[(1, c)] = yrs[c - 2] if c - 2 < len(yrs) else None
    else:
        for c, h in enumerate(m['head'], start=2): v[(1, c)] = h
    sheets['Dữ liệu chỉ số'] = {'v': v, 'f': f}
    return Book(sheets, model['names'])

# Chỉ số bổ sung (không có trong file Excel gốc)
SGA = 'CP bán hàng & QLDN / Doanh thu'
SGA_PARTS = ('Chi phí bán hàng', 'Chi phí quản lý doanh nghiệp', 'Doanh thu thuần')
# File Excel tính số ngày theo quý bằng ×365 trên doanh thu/giá vốn CỦA 1 QUÝ → gấp ~4 lần thực tế. Theo quý dùng 365/4 ngày.
DAYS = ('Số ngày phải thu (DSO)', 'Số ngày phải trả (DPO)', 'Số ngày tồn kho (DIO)', 'Kỳ lưu chuyển tiền mặt (CCC)')

def chiso(model, vc, code, mode='Q', want=None):
    """Trả (tiêu đề cột, {tên chỉ số: [giá trị]}) giống đọc sheet 'Dữ liệu chỉ số' sau khi Excel tính
    (+ chỉ số bổ sung SGA; số ngày theo quý đã quy về 1 quý)."""
    head, out = _chiso(model, vc, code, mode, None if want is None else set(want) | set(SGA_PARTS))
    if mode == 'Q':
        for k in DAYS:
            if k in out: out[k] = [clean(x / 4) if x is not None else None for x in out[k]]
    # File Excel: DPO bị âm (dấu trừ thừa) nên CCC = DSO − DPO + DIO thành cộng thêm DPO. Sửa: DPO dương, CCC = DSO + DIO − DPO
    dso, dpo, dio, ccc = DAYS
    if dpo in out:
        out[dpo] = [clean(abs(x)) if x is not None else None for x in out[dpo]]
        if ccc in out and dso in out and dio in out:
            out[ccc] = [clean(a + c - b) if None not in (a, b, c) else None for a, b, c in zip(out[dso], out[dpo], out[dio])]
    if want is None or SGA in want:
        a, b, d = (out.get(k) or [] for k in SGA_PARTS)
        out[SGA] = [clean((abs(x or 0) + abs(y or 0)) / z) if z and (x is not None or y is not None) else None
                    for x, y, z in zip(a, b, d)]
    if want is not None: out = {k: v for k, v in out.items() if k in want}
    return head, out

def _chiso(model, vc, code, mode='Q', want=None):
    bk = build_book(model, vc, code, mode)
    m = model['sheets']['Dữ liệu chỉ số']
    head = [bk.get('Dữ liệu chỉ số', 1, c) for c in range(2, m['ncols'] + 1)]
    n = max([i for i, h in enumerate(head) if h is not None], default=-1) + 1
    head = head[:n]
    out = {}
    for r, lab in m['labels'].items():
        name = str(lab).strip()
        if want is not None and name not in want: continue
        if name in out: continue
        out[name] = [clean(bk.get('Dữ liệu chỉ số', int(r), c)) for c in range(2, 2 + n)]
    return head, out

def clean(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)): return None
    return float(f'{x:.6g}')
