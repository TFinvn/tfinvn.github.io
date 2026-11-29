"""Tạo / cập nhật file cấu hình hiển thị public/config/display.json.
- Liệt kê MỌI biểu đồ và khu vực của từng ngành, mặc định true (hiện).
- Chạy lại sau khi thêm ngành / chỉ số mới: chỉ BỔ SUNG mục mới, giữ nguyên các mục anh đã chỉnh.
Dùng: python3 -I scripts/make_display_config.py
"""
import json, os

ROOT = os.path.join(os.path.dirname(__file__), '..')
OUT = os.path.join(ROOT, 'config', 'display.json')

SECTORS = {  # slug -> (file dữ liệu, các khu vực Tổng quan, các khu vực Chi tiết)
    'ngan-hang': ('bank', [], ['Cổ tức tiền mặt', 'LNTT: kế hoạch và thực hiện']),
    'chung-khoan': ('securities', ['Thị phần môi giới HOSE'], ['Lợi nhuận theo mảng', 'Quy mô quý gần nhất']),
    'bat-dong-san': ('realestate', ['Lãi suất cho vay mua nhà', 'Nguồn cung và lượng bán', 'Độ an toàn tài chính', 'Dự án mở bán & bàn giao'],
                     ['Độ an toàn tài chính', 'Dự án mở bán & bàn giao', 'Danh mục dự án']),
}

def merge(old, new):
    """Giữ giá trị cũ, thêm khóa mới."""
    if not isinstance(old, dict) or not isinstance(new, dict):
        return old if isinstance(old, bool) else new
    out = {}
    for k, v in new.items():
        out[k] = merge(old[k], v) if k in old else v
    for k, v in old.items():  # khóa cũ không còn dùng vẫn giữ để không mất cấu hình
        out.setdefault(k, v)
    return out

cfg = {'_huong_dan': 'true = hiện, false = ẩn. Chỉ số ẩn ở "Chi tiết" cũng tự ẩn ở "So sánh". Sửa xong lưu file rồi tải lại trang.'}
for slug, (key, ov_extra, dt_extra) in SECTORS.items():
    D = json.load(open(os.path.join(ROOT, 'data', 'sectors', f'{key}.json'), encoding='utf-8'))
    ov = {'Ô số liệu': True, 'Xếp hạng theo chỉ số': True, 'Biểu đồ tổng theo quý': True}
    ov.update({k: True for k in ov_extra})
    ov['Bảng chỉ số'] = True
    dt = {'Ô số liệu': True, 'Biểu đồ chỉ số': {c['name']: {n: True for n in c['items']} for c in D['categories']}}
    dt.update({k: True for k in dt_extra})
    cfg[slug] = {'Tổng quan': ov, 'Chi tiết': dt, 'So sánh': {'Biểu đồ so sánh': True, 'Bảng chỉ số kỳ gần nhất': True}}

os.makedirs(os.path.dirname(OUT), exist_ok=True)
if os.path.exists(OUT):
    cfg = merge(json.load(open(OUT, encoding='utf-8')), cfg)
with open(OUT, 'w', encoding='utf-8') as f:
    json.dump(cfg, f, ensure_ascii=False, indent=2)
print('ok', OUT)
