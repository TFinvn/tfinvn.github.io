"""Bộ tính công thức Excel thu gọn (thuần Python, chạy được cả trên trình duyệt qua Pyodide).
Hỗ trợ: số, chuỗi, TRUE/FALSE, ô/dải ô (có/không tên sheet, $), dải cả dòng (1:1) / cả cột (A:AZ), tên vùng (named range),
toán tử + - * / ^ & = <> < > <= >=, dấu âm, hàm INDEX, MATCH, COLUMN, ROW, IF, IFERROR, ISNUMBER, ISBLANK, SUM, AND, OR,
ABS, MIN, MAX, AVERAGE, CHOOSE, MOD, LOOKUP(9^9,...), VLOOKUP(...,0), AGGREGATE(1,6,...).
Ô trống = None (tính toán coi là 0). Lỗi Excel là đối tượng XErr và lan truyền như Excel."""
import re

class XErr:
    __slots__ = ('code',)
    def __init__(self, code): self.code = code
    def __repr__(self): return self.code
NA, VALUE, DIV0, REF, NAME = XErr('#N/A'), XErr('#VALUE!'), XErr('#DIV/0!'), XErr('#REF!'), XErr('#NAME?')
ERRS = {'#N/A': NA, '#VALUE!': VALUE, '#DIV/0!': DIV0, '#REF!': REF, '#NAME?': NAME, '#NULL!': XErr('#NULL!'), '#NUM!': XErr('#NUM!')}

def col2n(s):
    n = 0
    for ch in s.upper(): n = n * 26 + ord(ch) - 64
    return n

def n2col(n):
    s = ''
    while n: n, r = divmod(n - 1, 26); s = chr(65 + r) + s
    return s

# ---------------- tokenizer + parser ----------------
TOK = re.compile(r"""\s*(?:
 (?P<str>"(?:[^"]|"")*")
|(?P<err>\#REF!|\#N/A|\#DIV/0!|\#VALUE!|\#NAME\?|\#NULL!|\#NUM!)
|(?P<ref>(?:(?:'(?:[^']|'')+'|[A-Za-z_][\w\.]*)!)?(?:\$?[A-Za-z]{1,3}\$?\d+(?::\$?[A-Za-z]{1,3}\$?\d+)?|\$?\d+:\$?\d+|\$?[A-Za-z]{1,3}:\$?[A-Za-z]{1,3})(?![\w(]))
|(?P<num>\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)
|(?P<func>[A-Za-z_][\w\.]*)\(
|(?P<name>[A-Za-z_][\w\.]*)
|(?P<op><=|>=|<>|[-+*/^&=<>(),%:])
)""", re.X)

def tokenize(f):
    out, i = [], 0
    f = f.strip()
    while i < len(f):
        m = TOK.match(f, i)
        if not m or m.end() == i:
            if f[i].isspace(): i += 1; continue
            raise SyntaxError('ký tự lạ: ' + f[i:i + 20])
        k = m.lastgroup; v = m.group(k); i = m.end()
        out.append((k, v))
    return out

class P:
    def __init__(self, toks): self.t = toks; self.i = 0
    def peek(self): return self.t[self.i] if self.i < len(self.t) else (None, None)
    def take(self): x = self.t[self.i]; self.i += 1; return x
    def expect(self, v):
        k, x = self.take()
        if x != v: raise SyntaxError(f'cần {v}, gặp {x}')
    # độ ưu tiên: so sánh < & < +- < */ < ^ < dấu âm
    def expr(self): return self.cmp()
    def cmp(self):
        a = self.cat()
        while self.peek()[1] in ('=', '<>', '<', '>', '<=', '>='):
            op = self.take()[1]; a = ('bin', op, a, self.cat())
        return a
    def cat(self):
        a = self.add()
        while self.peek()[1] == '&':
            self.take(); a = ('bin', '&', a, self.add())
        return a
    def add(self):
        a = self.mul()
        while self.peek()[1] in ('+', '-'):
            op = self.take()[1]; a = ('bin', op, a, self.mul())
        return a
    def mul(self):
        a = self.pow()
        while self.peek()[1] in ('*', '/'):
            op = self.take()[1]; a = ('bin', op, a, self.pow())
        return a
    def pow(self):
        a = self.unary()
        while self.peek()[1] == '^':
            self.take(); a = ('bin', '^', a, self.unary())
        return a
    def unary(self):
        if self.peek()[1] in ('-', '+'):
            op = self.take()[1]; x = self.unary()
            return ('neg', x) if op == '-' else x
        return self.atom()
    def atom(self):
        k, v = self.take()
        if k == 'num': return ('num', float(v))
        if k == 'str': return ('str', v[1:-1].replace('""', '"'))
        if k == 'ref': return ('ref', v)
        if k == 'err': return ('err', v)
        if k == 'name':
            if v.upper() in ('TRUE', 'FALSE'): return ('bool', v.upper() == 'TRUE')
            return ('nm', v)
        if k == 'func':
            args = []
            if self.peek()[1] == ')': self.take(); return ('fn', v.upper().replace('_XLFN.', ''), args)
            while True:
                if self.peek()[1] in (',', ')'): args.append(('miss',))
                else: args.append(self.expr())
                k2, x = self.take()
                if x == ')': break
                if x != ',': raise SyntaxError('cần , hoặc )')
            return ('fn', v.upper().replace('_XLFN.', ''), args)
        if v == '(':
            e = self.expr(); self.expect(')'); return e
        raise SyntaxError(f'không hiểu {v}')

_cache = {}
def parse(f):
    if f not in _cache:
        s = f[1:] if f.startswith('=') else f
        p = P(tokenize(s)); e = p.expr()
        if p.i != len(p.t): raise SyntaxError('thừa: ' + str(p.t[p.i:p.i + 3]))
        _cache[f] = e
    return _cache[f]

# ---------------- workbook ----------------
class Rng:
    __slots__ = ('sh', 'r1', 'c1', 'r2', 'c2')
    def __init__(self, sh, r1, c1, r2, c2): self.sh, self.r1, self.c1, self.r2, self.c2 = sh, r1, c1, r2, c2

class Book:
    """sheets: {tên: {'v': {(r,c): giá trị}, 'f': {(r,c): công thức}}}; names: {tên: 'Sheet!$A:$AZ'}; udf: {TÊN: hàm(book, *args)}"""
    MAXR, MAXC = 1048576, 16384
    def __init__(self, sheets, names=None, udf=None):
        self.s = sheets; self.names = {k.upper(): v for k, v in (names or {}).items()}; self.udf = udf or {}
        self.memo = {}; self.dim = {}
        for n, sh in sheets.items():
            ks = list(sh.get('v', {})) + list(sh.get('f', {}))
            self.dim[n] = (max((k[0] for k in ks), default=1), max((k[1] for k in ks), default=1))

    def reset(self): self.memo = {}

    def get(self, sh, r, c):
        k = (sh, r, c)
        if k in self.memo:
            v = self.memo[k]
            if v is _BUSY: return REF  # vòng lặp
            return v
        S = self.s.get(sh)
        if S is None: return REF
        f = S.get('f', {}).get((r, c))
        if f is None:
            v = S.get('v', {}).get((r, c))
        else:
            self.memo[k] = _BUSY
            try: v = self.ev(parse(f), sh, r, c)
            except RecursionError: v = REF
            if isinstance(v, Rng): v = self.get(v.sh, v.r1, v.c1)
        self.memo[k] = v
        return v

    # tham chiếu chữ -> Rng
    def ref(self, txt, sh):
        if '!' in txt:
            s, a = txt.rsplit('!', 1)
            sh = s[1:-1].replace("''", "'") if s.startswith("'") else s
        else: a = txt
        a = a.replace('$', '')
        if ':' in a:
            x, y = a.split(':')
            if x.isdigit(): return Rng(sh, int(x), 1, int(y), self.dim.get(sh, (1, 1))[1])
            if x.isalpha(): return Rng(sh, 1, col2n(x), self.dim.get(sh, (1, 1))[0], col2n(y))
            m1, m2 = re.match(r'([A-Za-z]+)(\d+)', x), re.match(r'([A-Za-z]+)(\d+)', y)
            return Rng(sh, int(m1.group(2)), col2n(m1.group(1)), int(m2.group(2)), col2n(m2.group(1)))
        m = re.match(r'([A-Za-z]+)(\d+)', a)
        c, r = col2n(m.group(1)), int(m.group(2))
        return Rng(sh, r, c, r, c)

    def val(self, x):
        """giá trị đơn từ kết quả (Rng 1 ô -> giá trị)."""
        if isinstance(x, Rng):
            if x.r1 == x.r2 and x.c1 == x.c2: return self.get(x.sh, x.r1, x.c1)
            return VALUE
        return x

    def cells(self, x):
        if isinstance(x, Rng):
            return [self.get(x.sh, r, c) for r in range(x.r1, x.r2 + 1) for c in range(x.c1, x.c2 + 1)]
        return [x]

    def ev(self, e, sh, r, c):
        if e[0] == 'err': return ERRS.get(e[1], REF)
        t = e[0]
        if t == 'num' or t == 'str' or t == 'bool': return e[1]
        if t == 'miss': return None
        if t == 'ref': return self.ref(e[1], sh)
        if t == 'nm':
            n = self.names.get(e[1].upper())
            return self.ref(n, sh) if n else NAME
        if t == 'neg':
            v = num(self.val(self.ev(e[1], sh, r, c)))
            return v if isinstance(v, XErr) else -v
        if t == 'bin':
            op = e[1]
            a = self.val(self.ev(e[2], sh, r, c)); b = self.val(self.ev(e[3], sh, r, c))
            if isinstance(a, XErr): return a
            if isinstance(b, XErr): return b
            if op == '&': return txt(a) + txt(b)
            if op in ('=', '<>', '<', '>', '<=', '>='): return compare(op, a, b)
            a, b = num(a), num(b)
            if isinstance(a, XErr): return a
            if isinstance(b, XErr): return b
            if op == '+': return a + b
            if op == '-': return a - b
            if op == '*': return a * b
            if op == '/': return DIV0 if b == 0 else a / b
            if op == '^':
                try: return float(a) ** b
                except (ZeroDivisionError, OverflowError, ValueError): return VALUE
        if t == 'fn':
            return self.fn(e[1], e[2], sh, r, c)
        raise ValueError(t)

    def fn(self, name, args, sh, r, c):
        E = lambda i: self.ev(args[i], sh, r, c)
        V = lambda i: self.val(E(i))
        if name == 'IF':
            cnd = V(0)
            if isinstance(cnd, XErr): return cnd
            if truthy(cnd): return E(1) if len(args) > 1 else True
            return E(2) if len(args) > 2 else False
        if name == 'IFERROR':
            v = V(0)
            return V(1) if isinstance(v, XErr) else v
        if name == 'ISNUMBER':
            v = V(0); return isinstance(v, (int, float)) and not isinstance(v, bool)
        if name == 'ISBLANK': return V(0) is None
        if name == 'COLUMN':
            if not args: return c
            x = E(0); return x.c1 if isinstance(x, Rng) else VALUE
        if name == 'ROW':
            if not args: return r
            x = E(0); return x.r1 if isinstance(x, Rng) else VALUE
        if name == 'INDEX':
            rg = E(0)
            if not isinstance(rg, Rng): return rg if isinstance(rg, XErr) else VALUE
            ri = num(V(1)) if len(args) > 1 and args[1][0] != 'miss' else 0
            ci = num(V(2)) if len(args) > 2 and args[2][0] != 'miss' else 0
            if isinstance(ri, XErr): return ri
            if isinstance(ci, XErr): return ci
            ri, ci = int(ri), int(ci)
            if rg.r1 == rg.r2 and len(args) == 2: ri, ci = 1, ri  # INDEX(1 dòng, n)
            if ri == 0 and ci == 0: return rg
            if ri < 0 or ci < 0 or rg.r1 + ri - 1 > rg.r2 or rg.c1 + ci - 1 > rg.c2: return REF
            if ri == 0: return Rng(rg.sh, rg.r1, rg.c1 + ci - 1, rg.r2, rg.c1 + ci - 1)
            if ci == 0: return Rng(rg.sh, rg.r1 + ri - 1, rg.c1, rg.r1 + ri - 1, rg.c2) if rg.c1 != rg.c2 else Rng(rg.sh, rg.r1 + ri - 1, rg.c1, rg.r1 + ri - 1, rg.c1)
            return Rng(rg.sh, rg.r1 + ri - 1, rg.c1 + ci - 1, rg.r1 + ri - 1, rg.c1 + ci - 1)
        if name == 'MATCH':
            x = V(0)
            if isinstance(x, XErr): return x
            rg = E(1)
            mt = num(V(2)) if len(args) > 2 else 1
            vals = self.cells(rg)
            if mt == 0:
                for i, y in enumerate(vals):
                    if eq(x, y): return i + 1
                return NA
            best = None  # khớp gần đúng (dãy tăng dần)
            for i, y in enumerate(vals):
                if y is None or isinstance(y, XErr) or type_rank(y) != type_rank(x): continue
                if lt_eq(y, x): best = i + 1
                else: break
            return best if best else NA
        if name == 'LOOKUP':  # chỉ dạng LOOKUP(9^9, dải) = số cuối cùng
            x = V(0); vals = self.cells(E(1))
            res = [y for y in vals if isinstance(y, (int, float)) and not isinstance(y, bool) and y <= x]
            last = None
            for y in vals:
                if isinstance(y, (int, float)) and not isinstance(y, bool): last = y
            return last if last is not None else NA
        if name == 'VLOOKUP':
            x = V(0); rg = E(1); ci = int(num(V(2)))
            for rr in range(rg.r1, rg.r2 + 1):
                if eq(x, self.get(rg.sh, rr, rg.c1)): return self.get(rg.sh, rr, rg.c1 + ci - 1)
            return NA
        if name in ('SUM', 'MIN', 'MAX', 'AVERAGE', 'AND', 'OR'):
            xs = []
            for i in range(len(args)):
                x = E(i)
                if isinstance(x, Rng):
                    for y in self.cells(x):
                        if isinstance(y, XErr): return y
                        if isinstance(y, (int, float)) and not isinstance(y, bool): xs.append(y)
                        elif isinstance(y, bool) and name in ('AND', 'OR'): xs.append(y)
                else:
                    if isinstance(x, XErr): return x
                    y = num(x) if name not in ('AND', 'OR') else x
                    if isinstance(y, XErr): return y
                    if y is not None: xs.append(y)
            if name == 'SUM': return float(sum(xs))
            if name == 'MIN': return min(xs) if xs else 0.0
            if name == 'MAX': return max(xs) if xs else 0.0
            if name == 'AVERAGE': return sum(xs) / len(xs) if xs else DIV0
            if name == 'AND': return all(truthy(y) for y in xs)
            if name == 'OR': return any(truthy(y) for y in xs)
        if name in ('COUNTA', 'COUNT'):
            n = 0
            for i in range(len(args)):
                for y in self.cells(E(i)):
                    if name == 'COUNTA' and y is not None and y != '': n += 1
                    elif name == 'COUNT' and isinstance(y, (int, float)) and not isinstance(y, bool): n += 1
            return n
        if name == 'N':  # N(x): số giữ nguyên, TRUE=1, còn lại 0
            v = V(0)
            if isinstance(v, XErr): return v
            return (1 if v else 0) if isinstance(v, bool) else v if isinstance(v, (int, float)) else 0
        if name == 'SUMIF':  # SUMIF(dải, điều kiện, [dải cộng]) — điều kiện: giá trị, "x", ">5", "<>x"
            rg = E(0); cr = V(1); sr = E(2) if len(args) > 2 else rg
            if isinstance(cr, XErr): return cr
            a, b = self.cells(rg), self.cells(sr)
            op, tv = '=', cr
            if isinstance(cr, str):
                m = re.match(r'^(<=|>=|<>|<|>|=)?(.*)$', cr, re.S); op, tv = m.group(1) or '=', m.group(2)
                try: tv = float(tv)
                except ValueError: pass
            wild = isinstance(tv, str) and op in ('=', '<>') and any(ch in tv for ch in '*?')
            if wild: rx = re.compile('^' + ''.join('.*' if ch == '*' else '.' if ch == '?' else re.escape(ch) for ch in tv) + '$', re.I | re.S)
            def ok(x):
                if wild:
                    xs_ = '' if x is None else (str(int(x)) if isinstance(x, float) and x.is_integer() else txt(x))
                    return bool(rx.match(xs_)) == (op == '=')
                if isinstance(tv, float) and not isinstance(x, (int, float)): return op == '<>'
                if isinstance(tv, str): x2, t2 = txt(x).lower() if x is not None else '', tv.lower()
                else: x2, t2 = x, tv
                return {'=': x2 == t2, '<>': x2 != t2, '<': x2 < t2, '>': x2 > t2, '<=': x2 <= t2, '>=': x2 >= t2}[op]
            return float(sum(y for x, y in zip(a, b) if ok(x) and isinstance(y, (int, float)) and not isinstance(y, bool)))
        if name == 'AGGREGATE':  # AGGREGATE(1,6,dải): trung bình bỏ lỗi
            xs = [y for y in self.cells(E(2)) if isinstance(y, (int, float)) and not isinstance(y, bool)]
            return sum(xs) / len(xs) if xs else DIV0
        if name in ('RIGHT', 'LEFT'):
            x = V(0)
            if isinstance(x, XErr): return x
            n = int(num(V(1))) if len(args) > 1 else 1
            x = txt(x); return (x[-n:] if n else '') if name == 'RIGHT' else x[:n]
        if name == 'LEN':
            x = V(0); return x if isinstance(x, XErr) else len(txt(x))
        if name == 'ABS':
            v = num(V(0)); return v if isinstance(v, XErr) else abs(v)
        if name == 'MOD':
            a, b = num(V(0)), num(V(1)); return DIV0 if b == 0 else a % b
        if name == 'CHOOSE':
            i = int(num(V(0))); return E(i) if 1 <= i < len(args) else VALUE
        if name in self.udf:
            return self.udf[name](self, [self.val(E(i)) for i in range(len(args))], sh, r, c)
        return NAME

_BUSY = object()

def num(x):
    if x is None: return 0.0
    if isinstance(x, bool): return 1.0 if x else 0.0
    if isinstance(x, (int, float)): return x
    if isinstance(x, XErr): return x
    try: return float(x)
    except (TypeError, ValueError): return VALUE

def txt(x):
    if x is None: return ''
    if isinstance(x, bool): return 'TRUE' if x else 'FALSE'
    if isinstance(x, float) and x.is_integer(): return str(int(x))
    return str(x)

def truthy(x):
    if isinstance(x, str): return x.upper() == 'TRUE'
    return bool(x)

def type_rank(x):
    if isinstance(x, XErr): return 3
    if isinstance(x, bool): return 2
    if isinstance(x, (int, float)): return 0
    return 1

def eq(a, b):
    if a is None: a = 0 if isinstance(b, (int, float)) else ''
    if b is None: return False
    if type_rank(a) != type_rank(b): return False
    if isinstance(a, str): return a.strip().lower() == b.strip().lower()
    return a == b

def lt_eq(a, b):
    if isinstance(a, str): return a.lower() <= b.lower()
    return a <= b

def compare(op, a, b):
    if a is None: a = 0 if isinstance(b, (int, float)) and not isinstance(b, bool) else ('' if isinstance(b, str) else a)
    if b is None: b = 0 if isinstance(a, (int, float)) and not isinstance(a, bool) else ('' if isinstance(a, str) else b)
    ra, rb = type_rank(a), type_rank(b)
    if ra != rb:
        res = ra - rb
    else:
        if isinstance(a, str): a, b = a.lower(), b.lower()
        res = (a > b) - (a < b)
    return {'=': res == 0, '<>': res != 0, '<': res < 0, '>': res > 0, '<=': res <= 0, '>=': res >= 0}[op]
