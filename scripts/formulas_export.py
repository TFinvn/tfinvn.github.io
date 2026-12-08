"""Xuất 'File công thức' dễ đọc cho trang admin (data/engine/formulas.json) từ các mô hình tính (data/engine/*_model.json).
Mỗi chỉ tiêu: công thức gốc (như trong file Excel) + diễn giải (thay số dòng bằng tên dòng BCTC)."""
import json, re, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parent.parent
E = ROOT / 'data' / 'engine'
sys.path.insert(0, str(ROOT / 'scripts' / 'engine'))
from xleval import col2n
import realestate as RE
SH = {'CDKT': 'CĐKT', 'KQKD': 'KQKD', 'LCTT': 'LCTT', 'Note': 'Thuyết minh'}

def lag(dc, mode):
    if dc == 0: return ''
    if mode == 'Q' and dc == -4: return ' (cùng kỳ năm trước)'
    if dc == -1: return ' (kỳ trước)'
    return f' ({-dc} kỳ trước)' if dc < 0 else f' (+{dc} kỳ)'

def prod():
    M = json.load(open(E / 'production_model.json')); S = M['sheets']; D = S['Dữ liệu chỉ số']
    lab = lambda sh, r: str(S[sh]['labels'].get(str(r), f'dòng {r}')).strip()
    cur = 7  # đọc công thức ở cột G
    def read(f):
        x = f.lstrip('=')
        x = re.sub(r'INDEX\((CDKT|KQKD|LCTT|Note),(\d+),MATCH\([^()]*\)\)', lambda m: f'[{SH[m.group(1)]}: {lab(m.group(1), int(m.group(2)))}]', x)
        x = re.sub(r"INDEX\((\d+):\1,COLUMN\(\)\s*(-\s*\d+)?\)", lambda m: f'«{lab("Dữ liệu chỉ số", int(m.group(1)))}{lag(int(re.sub(chr(32), "", m.group(2) or "0")), "Q")}»', x)
        x = x.replace("'Dữ liệu chỉ số'!", '').replace("IF('Biểu đồ'!$B$2=\"NAM\",", 'IF(theo năm,').replace('ISNUMBER($B$1)', 'theo năm')
        x = re.sub(r"(CDKT|KQKD|LCTT|Note)!\$?([A-Z]{1,2})\$?(\d+)(?![\d:])", lambda m: f'[{SH[m.group(1)]}: {lab(m.group(1), int(m.group(3)))}{lag(col2n(m.group(2)) - cur, "Q")}]', x)
        x = re.sub(r"(?<![A-Za-z!$'\[])\$?([A-Z]{1,2})\$?(\d+)(?![\d:(])", lambda m: (f'«{lab("Dữ liệu chỉ số", int(m.group(2)))}{lag(col2n(m.group(1)) - cur, "Q")}»' if m.group(1) not in ('B',) or int(m.group(2)) > 1 else m.group(0)), x)
        return x.replace('<>', '≠')
    items = []
    for r, name in sorted(D['labels'].items(), key=lambda kv: int(kv[0])):
        f = D['f'].get(f'{r},{cur}')
        if not f: continue
        items.append({'name': str(name).strip(), 'f': f.replace('\n', ' '), 'read': read(f)})
    return items

def fin(kind):
    M = json.load(open(E / f'{kind}_model.json'))
    base = M['sheets'][M['codes'][0]]
    lab = lambda r: (str(base[r - 1][0]).strip() if r - 1 < len(base) and base[r - 1] and base[r - 1][0] else f'dòng {r}')
    def read(f, mode):
        if not isinstance(f, str): return ''
        def rep(m):
            r = int(m.group(1)); off = re.sub(r'\s', '', m.group(2) or '')
            k = sum(int(t) for t in re.findall(r'[+-]\d+', off)) - (9 if mode == 'Q' else 0)
            return f'[{lab(r)}{lag(k, mode)}]'
        x = re.sub(r'Indexs\(\$A\$?\d+,\s*(\d+)\s*,\s*COLUMN\(\)((?:\s*[+-]\s*\d+)*)\s*\)', rep, f.lstrip('='))
        x = re.sub(r'Indexs\(\$A\$?\d+,\s*(\d+)\s*,\s*COLUMN\(\)\s*\+\s*9\s*-\s*CHOOSE\(MOD\(COLUMN\(\),4\)\+1,3,4,1,2\)\)', lambda m: f'[{lab(int(m.group(1)))} (cuối năm trước)]', x)
        return x.replace('<>', '≠')
    import yearly
    fixed = {n: fN for n, fN, fQ in yearly.fix_tables(M['tables'])}
    out = []
    for n, fN, fQ in M['tables']:
        if not n: continue
        it = {'name': n, 'f': fQ, 'fY': fixed[n], 'read': read(fQ, 'Q'), 'readY': read(fixed[n], 'Y')}
        if fixed[n] != fN: it['fix'] = f'Đã sửa công thức theo năm của file Excel (bản gốc: {fN})'
        out.append(it)
    return out, M['codes']

out = {'generated': __import__('datetime').date.today().isoformat(), 'sectors': []}
p = prod()
out['sectors'].append({'key': 'production', 'name': 'Sản xuất',
    'note': 'Tính từ 4 sheet BCTC Vietcap (CĐKT, KQKD, LCTT, Thuyết minh) theo File Sản xuất. Đơn vị tỷ đồng. '
            'Công thức đọc ở 1 kỳ; [Sheet: dòng] = số của dòng đó cùng kỳ, «chỉ tiêu» = chỉ tiêu khác trong danh sách này. '
            'Xem theo năm dùng cùng công thức trên số năm.', 'items': [x for x in p if not x['name'].startswith('BĐS·')]})
re_items = [{'name': m, 'f': '', 'read': f'= «{src}» (nhóm Sản xuất)' + (' — chỉ có theo năm' if m in RE.ONLY_Y else '')}
            for m, src in list(RE.REMAP.items()) + list(RE.ONLY_Y.items())]
extra = {x['name']: x for x in p if x['name'].startswith('BĐS·')}
for it in re_items:
    src = it['read'].split('«')[1].split('»')[0]
    if src in extra: it['f'] = extra[src]['f']; it['read'] = extra[src]['read'] + (' — chỉ có theo năm' if it['name'] in RE.ONLY_Y else '')
re_items += [{'name': 'Độ an toàn tài chính (4 tiêu chí, quý mới nhất)', 'f': '',
              'read': 'Nợ vay/VCSH > 50% → −1, ngược lại +1 · (Phải thu ngắn + dài)/TTS > 25% → −1 · (Tiền + đầu tư ngắn hạn)/TTS < 10% → −1 · '
                      'Hàng tồn kho/TTS > trung bình các DN ở quý trước → +1, ngược lại −1 · Tổng điểm = cộng 4 tiêu chí'}]
out['sectors'].append({'key': 'realestate', 'name': 'Bất động sản', 'note': 'Dùng chung bộ tính của nhóm Sản xuất + vài chỉ tiêu riêng (đã đối chiếu khớp File BĐS cũ).', 'items': re_items})
for kind, name, tb in (('bank', 'Ngân hàng', 'TB ngành = AGGREGATE(1,6, các mã) — trung bình các ngân hàng trong danh sách, bỏ ô lỗi.'),
                       ('securities', 'Chứng khoán', 'Nhóm Chứng khoán không hiện trung bình ngành.')):
    items, codes = fin(kind)
    out['sectors'].append({'key': kind, 'name': name, 'note': f'Tính từ sheet số liệu từng mã (4 bảng BCTC Vietcap xếp chồng, tỷ đồng) theo sheet "Công thức" của File {name}. '
                           f'Theo quý dùng cột "Công thức theo quý", theo năm dùng "Công thức theo năm". {tb} Danh sách mã: {", ".join(codes)}.', 'items': items})
p = E / 'formulas.json'
p.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print(p, p.stat().st_size // 1024, 'KB', [(s['name'], len(s['items'])) for s in out['sectors']])
for s in out['sectors']:
    for it in s['items'][:2] + s['items'][40:41]: print(' ', s['name'], '|', it['name'], '|', it['read'][:160], '|', it.get('readY', '')[:80])
