"""Đổ dữ liệu file BCTC Vietcap (đã đọc thành {tên sheet: [dòng]}) vào sheet của 1 mã trong File Ngân hàng / Chứng khoán.
Sheet mã = 4 sheet Vietcap xếp chồng (tỷ đồng); tìm vị trí từng khối theo nhãn dòng, cột theo tiêu đề kỳ."""
lab = lambda x: str(x).strip().lower() if x is not None else None
def key(h):
    if isinstance(h, (int, float)) and not isinstance(h, bool): return str(int(h))
    return str(h).strip() if h is not None else None
SHEETS = ['Balance Sheet', 'Income Statement', 'Cash Flow', 'Note']
NO_SCALE = {'car'}  # dòng tỷ lệ: giữ nguyên, không chia 1e9

def fill(rows, vc):
    B = [list(r) for r in rows]
    bh = {key(h): j for j, h in enumerate(B[1]) if h is not None}
    blab = [lab(r[0]) if r else None for r in B]
    st = {'blocks': {}, 'cells': 0}
    for name in SHEETS:
        R = vc.get(name)
        if R is None: raise ValueError(f'thiếu sheet {name}')
        vh = {key(h): j for j, h in enumerate(R[10]) if h is not None}
        rows_ = [R[k] for k in range(11, len(R)) if R[k] and R[k][0] is not None]
        best = (0, None)
        for s in range(len(B)):
            m = sum(1 for i, r in enumerate(rows_[:15]) if s + i < len(B) and blab[s + i] == lab(r[0]))
            if m > best[0]: best = (m, s)
        if best[0] < 12: raise ValueError(f'không khớp khối {name}')
        s = best[1]; st['blocks'][name] = s + 1
        for i, r in enumerate(rows_):
            if s + i >= len(B) or blab[s + i] != lab(r[0]): continue
            for h, jv in vh.items():
                jb = bh.get(h)
                if jb is None: continue
                a = r[jv] if jv < len(r) else None
                while len(B[s + i]) <= jb: B[s + i].append(None)
                B[s + i][jb] = a / 1e9 if isinstance(a, (int, float)) and not isinstance(a, bool) and blab[s + i] not in NO_SCALE else a
                st['cells'] += 1
    return B, st
