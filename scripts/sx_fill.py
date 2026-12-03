"""Điền BCTC từng mã (file *_BCTC_*.xlsx, dạng Vietcap) vào bản sao File Sản xuất để LibreOffice tính lại.
Hàng sheet CDKT/KQKD/LCTT/Note trong file = hàng (r+10) của sheet tương ứng trong file BCTC; số chia 1e9 (tỷ đồng)."""
import sys, warnings, openpyxl
warnings.filterwarnings('ignore')
TEMPLATE, BCTC, OUT, CODE = sys.argv[1:5]
MAP = [('CDKT', 'Balance Sheet'), ('KQKD', 'Income Statement'), ('LCTT', 'Cash Flow'), ('Note', 'Note')]
wb = openpyxl.load_workbook(TEMPLATE, keep_vba=False)
src = openpyxl.load_workbook(BCTC, read_only=True, data_only=True)
for dst, s in MAP:
    ws = wb[dst]; B = [list(r) for r in src[s].iter_rows(values_only=True)]
    hdr = B[10]; qcols = [j for j, h in enumerate(hdr) if isinstance(h, str) and h.startswith('Q')]
    nrows = ws.max_row
    # xoá số cũ (giữ cột A và các ô công thức)
    for r in range(1, nrows + 1):
        for c in range(2, ws.max_column + 1):
            v = ws.cell(r, c).value
            if dst == 'Note' or not (isinstance(v, str) and v.startswith('=')): ws.cell(r, c).value = None  # Note: thay công thức bằng số
    for k, j in enumerate(qcols):
        ws.cell(1, 2 + k).value = hdr[j]
        for r in range(2, nrows + 1):
            if r + 10 > len(B): break
            if ws.cell(r, 1).value is None and B[r + 9][0] is None: continue
            v = ws.cell(r, 2 + k).value
            if dst != 'Note' and isinstance(v, str) and v.startswith('='): continue
            x = B[r + 9][j]
            ws.cell(r, 2 + k).value = x / 1e9 if isinstance(x, (int, float)) else x
wb['Biểu đồ']['B1'] = CODE
wb.save(OUT)
