"""Hàm dùng chung cho các bộ đọc dữ liệu ngành."""
import math

def num(v):
    if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
        return v
    return None

def blocks(rows, first_label):
    """Đọc sheet dạng khối: dòng tiêu đề = [tên chỉ số, kỳ1, kỳ2...], theo sau là các dòng mã.
    first_label: giá trị ô thứ 2 của dòng tiêu đề (vd 'Q1 2018') để nhận diện khối."""
    out = {}
    for i, r in enumerate(rows):
        if not r or not r[0] or r[1] != first_label:
            continue
        periods = [p for p in r[1:] if p is not None and str(p).strip()]
        blk = {}
        for j in range(i + 1, len(rows)):
            code = rows[j][0] if rows[j] else None
            if not code or (len(rows[j]) > 1 and rows[j][1] == first_label):
                break
            blk[str(code).strip()] = [num(v) for v in rows[j][1:1 + len(periods)]]
        out[str(r[0]).strip()] = {'periods': [str(p) for p in periods], 'rows': blk}
    return out
