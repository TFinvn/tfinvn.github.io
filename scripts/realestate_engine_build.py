"""Dựng lại data/sectors/realestate.json (BĐS: Tổng quan / Chi tiết / So sánh) hoàn toàn từ BCTC Vietcap — bỏ phần chỉ có trong File BĐS
(dự án, danh mục dự án, nguồn cung, lãi suất). Dùng: python3 scripts/realestate_engine_build.py <thư mục *_BCTC_*.xlsx>"""
import sys, json, glob, os, pathlib, warnings, openpyxl
warnings.filterwarnings('ignore')
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts' / 'engine'))
from production import chiso
import realestate as RE
S = ROOT / 'data' / 'sectors'
M = json.load(open(ROOT / 'data' / 'engine' / 'production_model.json'))
R = json.load(open(S / 'realestate_bctc.json'))
D = json.load(open(S / 'realestate.json'))
for k in ('projects', 'portfolio', 'supply', 'rates'): D.pop(k, None)
D['entities'] = []; D['quarters'] = []; D['years'] = []
D['series'] = {m: {} for m in RE.REMAP}; D['seriesY'] = {m: {} for m in list(RE.REMAP) + list(RE.ONLY_Y)}
for code in R['codes']:
    f = sorted(glob.glob(os.path.join(sys.argv[1], f'{code}*.xlsx')))[-1]
    vc = {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets}
    hq, q = chiso(M, vc, code, 'Q', RE.WANT); hy, y = chiso(M, vc, code, 'Y', RE.WANT)
    RE.set_code(D, code, hq, q, [int(h) for h in hy], y, R['names'].get(code, code))
for m in list(RE.REMAP) + list(RE.ONLY_Y): D['meta'].setdefault(m, {'unit': 'tỷ'})
json.dump(D, open(S / 'realestate.json', 'w'), ensure_ascii=False, separators=(',', ':'))
print('BĐS', len(D['entities']), 'mã', D['quarters'][0], '→', D['quarters'][-1], '| an toàn:', D['safety']['rows'])
