"""Chế độ xem THEO NĂM (Kiểu dữ liệu = NAM) cho file Ngân hàng / Chứng khoán — làm như macro của file:
'Dữ liệu Chung' dùng công thức cột I ('Công thức theo năm'), sheet biểu đồ lấy tiêu đề năm ở 'Công thức'!P1 trở đi."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from xlcalc import Book
from dlc_calc import build

def setup(wbf, wbv, codes, vals, formulas, labels):
    t = lambda v: getattr(v, 'text', v)
    c = wbf['Công thức']
    tables = [(c.cell(r, 8).value, t(c.cell(r, 9).value), t(c.cell(r, 10).value)) for r in range(2, c.max_row + 1) if c.cell(r, 8).value]
    # Lỗi chép công thức trong file: 'Tăng trưởng TOI YoY' theo năm đang lấy dòng 14 (dư nợ) thay vì dòng 107 (TOI) như công thức theo quý
    tables = [(n, fN.replace('$A2,14,', '$A2,107,') if n == 'Tăng trưởng TOI YoY (%)' and isinstance(fN, str) and '107' in str(fQ) else fN, fQ)
              for n, fN, fQ in tables]
    F1 = list(wbv['Danh sách các mục'].iter_rows(min_row=1, max_row=1, values_only=True))[0]
    heads = [int(x) for x in F1[1:] if x not in (None, '')]
    years = [int(c.cell(1, j).value) for j in range(16, 40) if isinstance(c.cell(1, j).value, (int, float)) or (isinstance(c.cell(1, j).value, str) and c.cell(1, j).value.isdigit())]
    dlc = build(vals, codes, tables, heads, 'NAM')
    dlc[0] = [dlc[0][0]] + [str(h) for h in heads]  # dòng tiêu đề đầu để Book tra cột theo năm
    bk = Book(formulas, vals, dlc, codes, None, None)
    bk.labels = labels; bk.years = years
    series = lambda code, row: [bk.run(code, j + 2, 'NAM').cell(row, j + 2) for j in range(len(years))]
    return years, series, dlc

def nganh_latest(dlc, table):
    """Như macro CapNhatData2 ở chế độ NAM: giá trị năm cuối của từng mã (sắp giảm dần) + TB ngành."""
    for i, r in enumerate(dlc):
        if r and r[0] is not None and str(r[0]).strip() == str(table).strip() and len(r) > 1 and (k0 := dlc.index(r)) == i and (i == 0 or dlc[i - 1] == [None]):
            j = len(r) - 1
            rows = []
            k = i + 1
            while k < len(dlc) and dlc[k][0] not in (None, 'TB Nganh'):
                rows.append((dlc[k][0], dlc[k][j])); k += 1
            tb = dlc[k][j] if k < len(dlc) and dlc[k][0] == 'TB Nganh' else None
            rows = [(a, (b if isinstance(b, (int, float)) else 0.0)) for a, b in rows]
            rows.sort(key=lambda x: -x[1])
            return r[j], rows, tb
    return None, [], None
