"""Bỏ khỏi config/display.json các mục đã gỡ khỏi web (phần chỉ có trong file Excel, không cập nhật từ BCTC Vietcap)."""
import json, pathlib
P = pathlib.Path(__file__).resolve().parent.parent / 'config' / 'display.json'
DROP = {'Thị phần môi giới HOSE', 'Danh mục tự doanh', 'Lãi suất cho vay mua nhà', 'Nguồn cung và lượng bán',
        'Dự án mở bán & bàn giao', 'Danh mục dự án', 'Kế hoạch', 'LNTT: kế hoạch và thực hiện', 'Bối cảnh thị trường'}
def walk(o):
    if isinstance(o, dict):
        for k in list(o):
            if k in DROP: del o[k]
            else: walk(o[k])
cfg = json.loads(P.read_text(encoding='utf-8')); walk(cfg)
P.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + '\n', encoding='utf-8'); print('ok')
