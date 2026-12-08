"""Chế độ THEO NĂM (Kiểu dữ liệu = NAM) cho Ngân hàng / Chứng khoán — như macro của file."""
import re
from xlcalc import Book
from dlc_calc import build

INV = re.compile(r"^=Indexs\(\$A2,(\d+),COLUMN\(\)-1\)/Indexs\(\$A2,\1,COLUMN\(\)\)-1\s*$")

def fix_tables(tables):
    """Sửa lỗi chép công thức 'theo năm' trong file Excel (công thức 'theo quý' đúng):
    - NH 'Tăng trưởng TOI YoY': lấy dòng 14 (dư nợ) thay vì 107 (TOI)
    - CK 'Tăng trưởng doanh thu / LNTT / LNST YoY': chia ngược (năm trước / năm nay − 1) -> năm nay / năm trước − 1"""
    out = []
    for n, fN, fQ in tables:
        if n == 'Tăng trưởng TOI YoY (%)' and isinstance(fN, str) and '107' in str(fQ): fN = fN.replace('$A2,14,', '$A2,107,')
        m = INV.match(fN) if isinstance(fN, str) else None
        if m: fN = f'=Indexs($A2,{m.group(1)},COLUMN())/Indexs($A2,{m.group(1)},COLUMN()-1)-1'
        out.append((n, fN, fQ))
    return out

def setup(tables, heads, years, codes, vals, formulas, labels):
    dlc = build(vals, codes, fix_tables(tables), heads, 'NAM')
    dlc[0] = [dlc[0][0]] + [str(h) for h in heads]
    bk = Book(formulas, vals, dlc, codes, None, None)
    bk.labels = labels; bk.years = years
    series = lambda code, row: [bk.run(code, j + 2, 'NAM').cell(row, j + 2) for j in range(len(years))]
    return series, dlc

def nganh_latest(dlc, table):
    """Như macro CapNhatData2: giá trị kỳ cuối của từng mã (sắp giảm dần) + TB ngành."""
    for i, r in enumerate(dlc):
        if r and r[0] is not None and str(r[0]).strip() == str(table).strip() and len(r) > 1 and (i == 0 or dlc[i - 1] == [None]):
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
