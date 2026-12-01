"""Cập nhật config/display.json theo bố cục mới (Ngân hàng: Ngành/Cơ cấu/Chi tiết/So sánh; Chứng khoán: Chi tiết theo Excel),
giữ nguyên các lựa chọn ẩn/hiện anh đã chỉnh trên bản đang chạy. Dùng: python3 scripts/update_display_from_live.py live.json"""
import json, sys, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
live = json.load(open(sys.argv[1], encoding='utf-8'))
def xl(key):
    return json.load(open(ROOT / 'data' / 'sectors' / f'{key}.json', encoding='utf-8'))
def detail_map(X, old):
    m = {}
    for c in X['detail']:
        m.setdefault(c['group'], {})[c['key']] = ((old.get(c['group']) or {}).get(c['key'], True))
    return m
# --- Ngân hàng ---
b, B = live['ngan-hang'], xl('bank_charts')
ct_old = b.get('Chi tiết', {})
inds = ct_old.get('Biểu đồ chỉ số', {}) if 'Chỉ số' not in b.get('So sánh', {}) else b['So sánh']['Chỉ số']
nb = {
    'Ngành': {c['key']: b.get('Ngành', {}).get(c['key'], True) for c in B['nganh']},
    'Cơ cấu': {c['key']: b.get('Cơ cấu', {}).get(c['key'], True) for c in B['cocau']},
    'Chi tiết': {'Ô số liệu': ct_old.get('Ô số liệu', True), 'Biểu đồ': detail_map(B, ct_old.get('Biểu đồ', {})),
                 'Cổ tức tiền mặt': ct_old.get('Cổ tức tiền mặt', True), 'LNTT: kế hoạch và thực hiện': ct_old.get('LNTT: kế hoạch và thực hiện', True)},
    'So sánh': {'Biểu đồ so sánh': b.get('So sánh', {}).get('Biểu đồ so sánh', True),
               'Bảng chỉ số kỳ gần nhất': b.get('So sánh', {}).get('Bảng chỉ số kỳ gần nhất', True), 'Chỉ số': inds},
}
live['ngan-hang'] = nb
# --- Chứng khoán: Chi tiết theo Excel, chỉ số (cho So sánh/Xếp hạng) chuyển sang So sánh › Chỉ số ---
s, S = live['chung-khoan'], xl('securities_charts')
ct_old = s.get('Chi tiết', {})
inds = ct_old.get('Biểu đồ chỉ số', {}) if 'Chỉ số' not in s.get('So sánh', {}) else s['So sánh']['Chỉ số']
nct = {k: v for k, v in ct_old.items() if k not in ('Biểu đồ chỉ số', 'Biểu đồ')}
nct['Biểu đồ'] = detail_map(S, ct_old.get('Biểu đồ', {}))
nct['Danh mục tự doanh'] = ct_old.get('Danh mục tự doanh', True)
ss = dict(s.get('So sánh', {})); ss['Chỉ số'] = inds
live['chung-khoan'] = {'Tổng quan': s.get('Tổng quan', {}), 'Chi tiết': nct, 'So sánh': ss}
json.dump(live, open(ROOT / 'config' / 'display.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('ok')
