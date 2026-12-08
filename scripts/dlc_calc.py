"""Dựng lại sheet 'Dữ liệu Chung' (Ngân hàng / Chứng khoán) như macro CapNhatDataChung của file Excel,
cho cả chế độ QUY (công thức cột J của 'Công thức') và NAM (cột I). Indexs(mã, dòng, cột) = ô trên sheet của mã đó.
Kết quả cùng bố cục sheet: dòng tiêu đề bảng (tên chỉ số + kỳ), mỗi mã 1 dòng, dòng 'TB Nganh' = AGGREGATE(1,6) (TB bỏ lỗi)."""
import re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from xlcalc import E, TRY, lazy

def compile_f(f):
    s = f.lstrip('=').replace('\r', ' ').replace('\n', ' ').strip()
    s = re.sub(r"Indexs\(\$A\$?\d+,", "INDEXS(", s)
    s = s.replace('COLUMN()', 'COL').replace('^', '**').replace('<>', '!=')
    for fn in ('IFERROR', 'ISNUMBER', 'IF', 'CHOOSE', 'MOD', 'ABS', 'SUM'):
        s = re.sub(rf"\b{fn}\(", f"{fn}_(", s)
    if re.search(r"[A-Za-z]+\(", re.sub(r"\b(INDEXS|IF_|IFERROR_|ISNUMBER_|CHOOSE_|MOD_|ABS_|SUM_)\(", "", s)): raise ValueError('hàm lạ: ' + s[:120])
    return compile(lazy(s), 'f', 'eval')

def build(vals, codes, tables, heads, mode):
    """vals: {mã: rows}; tables: [(tên, công thức NAM, công thức QUY)]; heads: tiêu đề kỳ (cột B..)."""
    out = []
    for name, fN, fQ in tables:
        f = fN if mode == 'NAM' else fQ
        out.append([name] + list(heads))
        code_ = compile_f(f) if isinstance(f, str) and f.startswith('=') else None
        block = []
        for code in codes:
            rows = vals[code]
            def INDEXS(r, c):
                r, c = int(r), int(c)
                if c < 1 or r < 1: raise E()
                v = rows[r - 1][c - 1] if r - 1 < len(rows) and c - 1 < len(rows[r - 1]) else None
                if isinstance(v, str):
                    try: return float(v)
                    except ValueError: raise E()
                return 0.0 if v is None else v
            line = [code]
            for j in range(len(heads)):
                v = None
                if code_ is not None:
                    try:
                        v = eval(code_, {'INDEXS': INDEXS, 'COL': j + 2, 'TRY': TRY,
                                         'ISNUMBER_': lambda x: isinstance(x, (int, float)) and not isinstance(x, bool),
                                         'CHOOSE_': lambda i, *a: a[int(i) - 1], 'MOD_': lambda a, n: a % n, 'ABS_': abs, 'SUM_': lambda *a: sum(a)})
                    except (E, ZeroDivisionError, TypeError, IndexError, OverflowError): v = None
                line.append(v if isinstance(v, (int, float)) else None)
            block.append(line); out.append(line)
        tb = ['TB Nganh']
        for j in range(len(heads)):
            xs = [l[j + 1] for l in block if isinstance(l[j + 1], (int, float))]
            tb.append(sum(xs) / len(xs) if xs else None)
        out.append(tb); out.append([None])
    return out
