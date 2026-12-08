"""Tính lại một 'sheet dữ liệu biểu đồ' của Excel cho TỪNG mã (ngân hàng/CTCK) — vì trong Excel sheet này chỉ tính
cho 1 mã đang chọn. Dịch công thức Excel của từng dòng sang Python rồi tính, dùng đúng công thức của file.
Hỗ trợ: INDEX('Dữ liệu Chung'...) theo nhãn + mã, Indexs(mã, dòng, cột) (hàm VBA = ô trên sheet của mã đó),
tham chiếu ô/dải ô cùng sheet, + - * /, SUM, IF, IFERROR, ISNUMBER, CHOOSE, MOD, COLUMN.
Giá trị lỗi (#DIV/0!, ô chữ…) trả về None — biểu đồ để trống như Excel."""
import re
from xleval import col2n as column_index_from_string, n2col as get_column_letter

class E(Exception): pass

def num(x):
    if x is None: return 0.0           # ô trống trong Excel = 0 khi tính
    if isinstance(x, bool): return float(x)
    if isinstance(x, (int, float)): return float(x)
    raise E()                          # chữ / lỗi → #VALUE!

class Book:
    def __init__(self, formulas, values_by_sheet, dlc_rows, codes, selector_ref, mode_ref, ent_sheet_name=lambda c: c):
        self.f = formulas            # {row: formula text of column B}
        self.labels = {}             # {row: text in column A}
        self.vals = values_by_sheet  # {sheet: rows list (values)}
        self.dlc = dlc_rows          # 'Dữ liệu Chung' rows (values)
        self.codes = codes           # thứ tự mã trong 'Công thức'!B (bỏ ô tiêu đề)
        self.sel, self.mode = selector_ref, mode_ref
        self.ent_sheet = ent_sheet_name
        self.dlc_index = {}
        for i, r in enumerate(dlc_rows):
            if r and r[0] is not None and r[0] not in self.dlc_index: self.dlc_index[str(r[0]).strip()] = i
        self.dlc_head = {str(v).strip(): j for j, v in enumerate(dlc_rows[0]) if v is not None}
        self.cache = {}
        self.code = None

    # ---- Python hoá công thức ----
    def compile(self, f):
        s = f.lstrip('=').replace('\r', ' ').replace('\n', ' ')
        q = lambda x: re.escape(x)
        # INDEX('Dữ liệu Chung'...) theo nhãn ở cột A của dòng $A{n}
        pat = re.compile(r"INDEX\('Dữ liệu Chung'!\$A:\$AZ,\s*MATCH\(\$A(\d+),'Dữ liệu Chung'!\$A:\$A,0\)\+(MATCH\('[^']+'!\$B\$1,'Công thức'!\$B:\$B,0\)(?:-1)?|COUNTA\('Công thức'!\$B:\$B\)),\s*IF\('[^']+'!\$B\$2=\"NAM\",\s*MATCH\([A-Z]+\$2,'Dữ liệu Chung'!\$1:\$1,0\),\s*MATCH\(\"([^\"]+)\",'Dữ liệu Chung'!\$1:\$1,0\)\+COLUMN\(\)-2\s*\)\s*\)", re.S)
        s = pat.sub(lambda m: f"DLC({m.group(1)},{1 if ('COUNTA' in m.group(2) or not m.group(2).endswith('-1')) else 0},'{m.group(3)}')", s)
        if "Dữ liệu Chung" in s: raise ValueError('INDEX lạ: ' + s[:200])
        s = re.sub(r"Indexs\('[^']+'!\$B\$1,", "INDEXS(", s)
        s = re.sub(r"'[^']+'!\$B\$2=\"NAM\"", "NAM", s)
        s = re.sub(r"\$?([A-Z]{1,2})\$?(\d+):\$?([A-Z]{1,2})\$?(\d+)", lambda m: f"RNG('{m.group(1)}',{m.group(2)},'{m.group(3)}',{m.group(4)})", s)
        s = re.sub(r"(?<![A-Za-z_'])\$?([A-Z]{1,2})\$?(\d+)(?![\d(])", lambda m: f"REF('{m.group(1)}',{m.group(2)})", s)
        s = s.replace('<>', '!=')
        for fn in ('SUM', 'IFERROR', 'ISNUMBER', 'CHOOSE', 'MOD', 'COLUMN', 'IF'):
            s = re.sub(rf"\b{fn}\(", f"{fn}_(", s)
        return lazy(s)

    # ---- tính ----
    def run(self, code, col, mode='QUY'):
        self.code, self.col, self.modev = code, col, mode
        return self

    def cell(self, row, col):
        key = (self.code, self.modev, row, col)
        if key in self.cache: return self.cache[key]
        if col == 1:
            v = self.labels.get(row)
        elif row not in self.f:
            v = None
        else:
            src = self.f[row]
            if not isinstance(src, str) or not src.startswith('='):
                v = src
            else:
                save = self.col; self.col = col
                try: v = eval(self.compiled(row), self.env())
                except (E, ZeroDivisionError, TypeError, IndexError, KeyError): v = None
                finally: self.col = save
        self.cache[key] = v
        return v

    def compiled(self, row):
        if not hasattr(self, '_comp'): self._comp = {}
        if row not in self._comp: self._comp[row] = compile(self.compile(self.f[row]), f'row{row}', 'eval')
        return self._comp[row]

    def env(self):
        b = self
        class L:  # lười: chỉ tính nhánh IF được chọn
            pass
        def REF(c, r):
            v = b.cell(r, b.col + column_index_from_string(c) - 2)  # công thức gốc viết cho cột B
            return v
        def RNG(c1, r1, c2, r2):
            off = b.col - 2
            return [b.cell(r, column_index_from_string(c) + off) for r in range(r1, r2 + 1) for c in [get_column_letter(x) for x in range(column_index_from_string(c1), column_index_from_string(c2) + 1)]]
        def DLC(labrow, tb, start):
            lab = str(b.labels[labrow]).strip()
            r0 = b.dlc_index[lab]
            r = r0 + (len(b.codes) + 1 if tb else b.codes.index(b.code) + 1)
            if b.modev == 'NAM':  # dlc dựng ở chế độ NAM (dlc_calc.build), cột theo năm ở dòng 2 của sheet biểu đồ
                j = b.dlc_head[str(b.years[b.col - 2])]
            else:
                j = b.dlc_head[start] + (b.col - 2)
            v = b.dlc[r][j] if j < len(b.dlc[r]) else None
            if isinstance(v, str): raise E()
            return v
        def INDEXS(r, c):
            rows = b.vals[b.ent_sheet(b.code)]
            v = rows[int(r) - 1][int(c) - 1] if int(c) - 1 < len(rows[int(r) - 1]) else None
            if isinstance(v, str): raise E()
            return 0.0 if v is None else v
        def SUM_(*a):
            t = 0.0
            for x in a:
                for y in (x if isinstance(x, list) else [x]):
                    if isinstance(y, (int, float)) and not isinstance(y, bool): t += y
                    elif y is None: pass
                    elif isinstance(y, str): pass
            return t
        def ISNUMBER_(x): return isinstance(x, (int, float)) and not isinstance(x, bool)
        def CHOOSE_(i, *a): return a[int(i) - 1]
        def MOD_(a, n): return a % n
        def COLUMN_(): return b.col
        return {'REF': REF, 'RNG': RNG, 'DLC': DLC, 'INDEXS': INDEXS, 'SUM_': SUM_, 'ISNUMBER_': ISNUMBER_, 'CHOOSE_': CHOOSE_,
                'MOD_': MOD_, 'COLUMN_': COLUMN_, 'NAM': b.modev == 'NAM', 'TRY': TRY}

def TRY(a, b):
    try:
        v = a()
        return b() if v is None else v
    except (E, ZeroDivisionError, TypeError, IndexError, KeyError):
        return b()


def _split_args(s, i):
    """s[i] là '(' — trả (list đối số, vị trí sau ')')."""
    depth, args, cur, j, inq = 0, [], '', i, False
    while j < len(s):
        ch = s[j]
        if ch in "'\"" : inq = not inq
        if not inq and ch == '(':
            depth += 1
            if depth == 1: j += 1; continue
        elif not inq and ch == ')':
            depth -= 1
            if depth == 0: args.append(cur); return args, j + 1
        elif not inq and ch == ',' and depth == 1:
            args.append(cur); cur = ''; j += 1; continue
        cur += ch; j += 1
    raise ValueError('ngoặc không khớp')

def lazy(s):
    """IF_(a,b,c) → ((b) if (a) else (c)) ; IFERROR_(a,b) → TRY(lambda:(a), lambda:(b)) — chỉ tính nhánh cần."""
    out, i = '', 0
    while i < len(s):
        m = re.match(r'(IF|IFERROR)_\(', s[i:])
        if m and (i == 0 or not (s[i-1].isalnum() or s[i-1] == '_')):
            name = m.group(1)
            args, k = _split_args(s, i + len(name) + 1)
            args = [lazy(a) for a in args]
            if name == 'IF':
                c = args[2] if len(args) > 2 else 'False'
                out += f"(({args[1]}) if ({args[0]}) else ({c}))"
            else:
                out += f"TRY(lambda:({args[0]}), lambda:({args[1]}))"
            i = k
        else:
            out += s[i]; i += 1
    return out
