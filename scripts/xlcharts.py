"""Đọc định nghĩa biểu đồ trong file Excel (.xlsx/.xlsm): sheet nào, tên, loại, các chuỗi số liệu và ô tham chiếu.
Dùng chung cho các ngành. Trả về list dict theo thứ tự vị trí trên sheet (trên→dưới, trái→phải)."""
import zipfile, re, posixpath, html

def _rels(z, path):
    d, f = path.rsplit('/', 1); rp = f'{d}/_rels/{f}.rels'
    if rp not in z.namelist(): return {}
    x = z.read(rp).decode()
    out = {}
    for m in re.finditer(r'<Relationship [^>]*>', x):
        t = m.group(0)
        out[re.search(r'Id="([^"]+)"', t).group(1)] = re.search(r'Target="([^"]+)"', t).group(1)
    return out

def _txt(s): return html.unescape(''.join(re.findall(r'<a:t>([^<]*)</a:t>', s)))

def read_charts(path, sheets=None):
    z = zipfile.ZipFile(path)
    wbx = z.read('xl/workbook.xml').decode()
    wbrels = _rels(z, 'xl/workbook.xml')
    res = []
    for name, rid in re.findall(r'<sheet [^>]*name="([^"]+)"[^>]*r:id="([^"]+)"', wbx):
        name = html.unescape(name)
        if sheets and name not in sheets: continue
        sp = posixpath.normpath(posixpath.join('xl', wbrels[rid]))
        for _, t in _rels(z, sp).items():
            if 'drawing' not in t: continue
            dp = posixpath.normpath(posixpath.join(posixpath.dirname(sp), t))
            drels = _rels(z, dp)
            dx = z.read(dp).decode()
            # vị trí từng chart (anchor from row/col) để giữ thứ tự như trên sheet
            for anc in re.findall(r'<xdr:(?:twoCellAnchor|oneCellAnchor)[^>]*>.*?</xdr:(?:twoCellAnchor|oneCellAnchor)>', dx, re.S):
                cid = re.search(r'<c:chart [^>]*r:id="([^"]+)"', anc)
                if not cid: continue
                fr = re.search(r'<xdr:from><xdr:col>(\d+)</xdr:col>.*?<xdr:row>(\d+)</xdr:row>', anc, re.S)
                cp = posixpath.normpath(posixpath.join(posixpath.dirname(dp), drels[cid.group(1)]))
                x = z.read(cp).decode()
                tt = re.search(r'<c:title>.*?</c:title>', x, re.S)
                title = _txt(tt.group(0)) if tt else ''
                # trục phụ: valAx có crosses/axPos="r"
                right_axes = set(re.findall(r'<c:valAx>\s*<c:axId val="(\d+)"/>.*?<c:axPos val="r"/>', x, re.S))
                parts = []
                for kind in ('barChart', 'bar3DChart', 'lineChart', 'areaChart', 'pieChart', 'doughnutChart', 'scatterChart'):
                    for blk in re.findall(rf'<c:{kind}>.*?</c:{kind}>', x, re.S):
                        grp = re.search(r'<c:grouping val="(\w+)"', blk)
                        bdir = re.search(r'<c:barDir val="(\w+)"', blk)
                        axids = re.findall(r'<c:axId val="(\d+)"/>', blk)
                        secondary = any(a in right_axes for a in axids)
                        sers = []
                        for s in re.findall(r'<c:ser>.*?</c:ser>', blk, re.S):
                            tx = re.search(r'<c:tx>(.*?)</c:tx>', s, re.S)
                            nref = re.search(r'<c:f>([^<]*)</c:f>', tx.group(1)).group(1) if tx and '<c:f>' in tx.group(1) else None
                            ncache = re.search(r'<c:v>([^<]*)</c:v>', tx.group(1)).group(1) if tx and '<c:v>' in tx.group(1) else None
                            val = re.search(r'<c:val>.*?<c:f>([^<]*)</c:f>', s, re.S)
                            cat = re.search(r'<c:cat>.*?<c:f>([^<]*)</c:f>', s, re.S)
                            sers.append({'nameRef': html.unescape(nref) if nref else None, 'name': html.unescape(ncache) if ncache else None,
                                         'val': html.unescape(val.group(1)) if val else None, 'cat': html.unescape(cat.group(1)) if cat else None})
                        parts.append({'kind': kind.replace('3D', ''), 'grouping': grp.group(1) if grp else None,
                                      'barDir': bdir.group(1) if bdir else None, 'secondary': secondary, 'series': sers})
                res.append({'sheet': name, 'title': title, 'row': int(fr.group(2)) if fr else 0, 'col': int(fr.group(1)) if fr else 0, 'parts': parts})
    res.sort(key=lambda c: (c['sheet'], c['row'], c['col']))
    return res

if __name__ == '__main__':
    import sys, json
    for c in read_charts(sys.argv[1], sys.argv[2:] or None):
        print(json.dumps(c, ensure_ascii=False)[:600])
