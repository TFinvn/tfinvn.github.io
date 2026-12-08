"""Thêm số THEO NĂM (chế độ NAM của file Excel) vào data/sectors/{bank,securities}.json: years + seriesY,
lấy từ 'Dữ liệu Chung' dựng lại bằng công thức 'Công thức theo năm' (dlc_calc). Bỏ 2018 như số quý (bắt đầu 2019)."""
import sys, json, pathlib, warnings, openpyxl
warnings.filterwarnings('ignore')
sys.path.insert(0, str(pathlib.Path(__file__).parent))
from dlc_calc import build
import yearly  # noqa (sửa lỗi chép công thức TOI dùng chung)
OUT = pathlib.Path(__file__).resolve().parent.parent / 'data' / 'sectors'
SRC = {'bank': '/mnt/user-data/uploads/6df7f95a-File_Ng_n_h_ng_Q3-2026_2.xlsm',
       'securities': '/mnt/user-data/uploads/87e15559-File_Ch_ng_kho_n_Q3-2026_6.xlsm'}
t = lambda v: getattr(v, 'text', v)
for key in sys.argv[1:] or SRC:
    f = SRC[key]
    wbf = openpyxl.load_workbook(f); wbv = openpyxl.load_workbook(f, read_only=True, data_only=True)
    c = wbf['Công thức']
    codes = [c.cell(r, 2).value for r in range(2, c.max_row + 1) if c.cell(r, 2).value]
    tables = [(c.cell(r, 8).value, t(c.cell(r, 9).value), t(c.cell(r, 10).value)) for r in range(2, c.max_row + 1) if c.cell(r, 8).value]
    tables = [(n, fN.replace('$A2,14,', '$A2,107,') if n == 'Tăng trưởng TOI YoY (%)' and isinstance(fN, str) and '107' in str(fQ) else fN, fQ) for n, fN, fQ in tables]
    vals = {k: [list(r) for r in wbv[k].iter_rows(values_only=True)] for k in codes}
    heads = [int(x) for x in list(wbv['Danh sách các mục'].iter_rows(min_row=1, max_row=1, values_only=True))[0][1:] if x not in (None, '')]
    dlc = build(vals, codes, tables, heads, 'NAM')
    s0 = heads.index(2019)
    D = json.load(open(OUT / f'{key}.json'))
    D['years'] = [str(y) for y in heads[s0:]]
    SY = {}
    i = 0
    while i < len(dlc):
        r = dlc[i]
        if r and r[0] is not None and (i == 0 or dlc[i - 1] == [None]):
            name, blk = str(r[0]).strip(), {}
            k = i + 1
            while k < len(dlc) and dlc[k] != [None]:
                code = dlc[k][0]
                blk['TB' if code == 'TB Nganh' else code] = [None if (v is None or v == 0) else float(f'{v:.6g}') for v in dlc[k][1 + s0:]]
                k += 1
            if name in D['series']: SY[name] = blk
            i = k
        i += 1
    D['seriesY'] = SY
    json.dump(D, open(OUT / f'{key}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
    print(key, 'years', D['years'], 'seriesY', len(SY), '/', len(D['series']), 'thiếu:', [n for n in D['series'] if n not in SY][:10])
