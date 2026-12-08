"""Nhóm Bất động sản (tab Tổng quan / Chi tiết / So sánh): chỉ tiêu tính từ BCTC Vietcap qua File Sản xuất
(công thức đã đối chiếu khớp File BĐS cũ) + chấm điểm độ an toàn tài chính như sheet BDS."""
REMAP = {
    'Tiền và tương đương tiền': 'Tiền và tương đương tiền', 'Các khoản phải thu': 'Phải thu ngắn hạn', 'Hàng tồn kho': 'Hàng tồn kho',
    'Phải thu dài hạn': 'Phải thu dài hạn', 'Tài sản cố định': 'Tài sản cố định', 'NỢ PHẢI TRẢ': 'NỢ PHẢI TRẢ', 'Vốn chủ sở hữu': 'VCSH',
    'Nợ ngắn hạn': 'Nợ ngắn hạn', 'Nợ dài hạn': 'Nợ dài hạn', 'Người mua trả tiền trước': 'Người mua trả tiền trước',
    'Phải thu ngắn hạn': 'BĐS·Phải thu khách hàng', 'DT chưa thực hiện ngắn hạn': 'DT chưa thực hiện ngắn hạn',
    'DT chưa thực hiện dài hạn': 'DT chưa thực hiện dài hạn', 'Vay ngắn hạn': 'Vay ngắn hạn', 'Vay dài hạn': 'Vay dài hạn',
    'Doanh thu thuần': 'Doanh thu thuần', 'Lợi nhuận gộp': 'Lợi nhuận gộp', 'Lợi nhuận sau thuế': 'Lợi nhuận ròng',
    'Lợi nhuận từ HĐKD': 'Lợi nhuận từ HĐKD', 'Tăng trưởng người mua trả tiền trước (QoQ)': 'Tăng trưởng người mua trả tiền trước (QoQ)',
    'Tiền mặt/Nợ ngắn hạn': 'BĐS·Tiền mặt/Nợ ngắn hạn', 'Tổng nợ vay/VCSH': '(Vay NH + DH)/VCSH', 'Nợ phải trả/TTS': 'Nợ/TTS',
    '(Phải thu ngắn + dài)/Tổng tài sản': '(Phải thu ngắn hạn + dài hạn)/TTS',
    '(Tiền mặt + đầu tư ngắn hạn)/Tổng tài sản': 'Tiền, tương đương tiền, đầu tư ngắn hạn/TTS',
    'Hàng tồn kho/Tổng tài sản': 'BĐS·Hàng tồn kho/TTS',
}
ONLY_Y = {'ROE': 'ROE', 'ROA': 'ROA', 'Tỷ trọng lợi nhuận mảng tài chính': 'BĐS·Tỷ trọng LN tài chính', 'LNG': 'Lợi nhuận gộp',
          'LNTT': 'BĐS·LNTT', 'LNST': 'Lợi nhuận ròng', 'LN mảng tài chính': 'Lợi nhuận tài chính', 'DT tài chính': 'Doanh thu tài chính',
          'CP tài chính': 'BĐS·CP tài chính', 'Book Value': 'BĐS·Book Value', 'CP phát hành': 'BĐS·CP phát hành'}
WANT = set(REMAP.values()) | set(ONLY_Y.values())
CRITERIA = ['Nợ vay/VCSH < 50%', 'Phải thu < 25% tổng tài sản', 'Tiền mặt + đầu tư ngắn hạn > 10% tổng tài sản',
            'Quỹ đất lớn hơn ngành', 'Tổng điểm']

def _align(head, vals, target):
    pos = {str(h): i for i, h in enumerate(head)}
    return [vals[pos[str(t)]] if str(t) in pos and pos[str(t)] < len(vals) else None for t in target]

def _qord(q): q = str(q).replace('/', ' '); return (int(q[3:]), int(q[1]))

def _merge(D, key, skey, new, order):
    old = list(D[key]); allp = sorted(set(old) | {str(x) for x in new}, key=order)
    if allp == old: return
    pos = {p: i for i, p in enumerate(old)}
    for m in D.get(skey, {}):
        for c, arr in D[skey][m].items():
            D[skey][m][c] = [(arr[pos[p]] if p in pos and pos[p] < len(arr or []) else None) for p in allp]
    D[key] = allp

def set_code(D, code, hq, q, hy, y, name=None):
    _merge(D, 'quarters', 'series', hq, _qord)
    _merge(D, 'years', 'seriesY', hy, int)
    for m, lab in REMAP.items():
        D['series'].setdefault(m, {})[code] = _align(hq, q.get(lab, []), D['quarters'])
        D['seriesY'].setdefault(m, {})[code] = _align(hy, y.get(lab, []), D['years'])
    for m, lab in ONLY_Y.items():
        D['seriesY'].setdefault(m, {})[code] = _align(hy, y.get(lab, []), D['years'])
    if not any(e['code'] == code for e in D['entities']):
        D['entities'].append({'code': code, 'name': name or code}); D['entities'].sort(key=lambda e: e['code'])
    elif name:
        for e in D['entities']:
            if e['code'] == code: e['name'] = name
    D['asOf'] = D['quarters'][-1]
    safety(D)

def safety(D):
    """Như sheet BDS: so ở quý mới nhất; tiêu chí 4 so với trung bình các DN ở quý liền trước."""
    codes = [e['code'] for e in D['entities']]; j = len(D['quarters']) - 1
    v = lambda m, c, k: ((D['series'].get(m, {}).get(c) or [None] * (k + 1))[k] or 0)
    prev = [v('Hàng tồn kho/Tổng tài sản', c, j - 1) for c in codes if (D['series']['Hàng tồn kho/Tổng tài sản'].get(c) or [None] * j)[j - 1] is not None]
    avg = sum(prev) / len(prev) if prev else 0
    rows = {}
    for c in codes:
        a = -1 if v('Tổng nợ vay/VCSH', c, j) > 0.5 else 1
        b = -1 if v('(Phải thu ngắn + dài)/Tổng tài sản', c, j) > 0.25 else 1
        d = -1 if v('(Tiền mặt + đầu tư ngắn hạn)/Tổng tài sản', c, j) < 0.1 else 1
        e = 1 if v('Hàng tồn kho/Tổng tài sản', c, j) > avg else -1
        rows[c] = [a, b, d, e, a + b + d + e]
    D['safety'] = {'criteria': CRITERIA, 'rows': rows, 'quarter': D['quarters'][j]}
