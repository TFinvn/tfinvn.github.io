"""Tính lại toàn bộ Sản xuất + BĐS (BCTC) bằng engine (cùng code với trang admin) từ thư mục file BCTC Vietcap.
Dùng: python3 scripts/production_engine_build.py <thư mục *.xlsx (tên file bắt đầu bằng mã)>"""
import sys, json, glob, os, pathlib, warnings, openpyxl
warnings.filterwarnings('ignore')
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts' / 'engine'))
from update import production_code
S = ROOT / 'data' / 'sectors'
M = json.load(open(ROOT / 'data' / 'engine' / 'production_model.json'))
X = json.load(open(S / 'production_charts.json')); R = json.load(open(S / 'realestate_bctc.json')); D = json.load(open(S / 'production.json'))
for k in ('rows',):
    for J in (X, R):
        for r in J['rows'].values(): r['y'] = {}
for lab in D['seriesY']: D['seriesY'][lab] = {}
for f in sorted(glob.glob(os.path.join(sys.argv[1], '*.xlsx'))):
    code = os.path.basename(f).split('_')[0].split('.')[0].upper()
    if code not in X['codes'] and code not in R['codes']: print('bỏ qua', code); continue
    vc = {ws.title: [list(r) for r in ws.iter_rows(values_only=True)] for ws in openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets}
    st = production_code(M, vc, code, X if code in X['codes'] else R, D if code in X['codes'] else None)
    if st['changed']: print(code, 'đổi', st['changed'], '/', st['cells'])
for J, n in ((X, 'production_charts.json'), (R, 'realestate_bctc.json'), (D, 'production.json')):
    json.dump(J, open(S / n, 'w'), ensure_ascii=False, separators=(',', ':'))
print('xong', len(X['codes']), len(R['codes']))
