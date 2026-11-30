"""Đổi mã phiên bản cho toàn bộ web — chạy trước mỗi lần đưa lên GitHub.
Gắn ?v=<mã> vào index.html, admin.html và MỌI lệnh import giữa các file JS,
để trình duyệt khách luôn tải bản mới, không dùng bản lưu tạm cũ.
Cách dùng:  python scripts/bump_version.py            (mã = ngày giờ hiện tại)
"""
import re, sys, time, pathlib
ROOT = pathlib.Path(__file__).resolve().parent.parent
v = sys.argv[1] if len(sys.argv) > 1 else time.strftime('%Y%m%d%H%M')
spec = re.compile(r"""((?:from|import)\s*\(?\s*['"])(\.{1,2}/[^'"?]+\.js)(?:\?v=[^'"]*)?(['"])""")
for f in ROOT.joinpath('js').rglob('*.js'):
    s = f.read_text(encoding='utf-8'); n = spec.sub(lambda m: f"{m[1]}{m[2]}?v={v}{m[3]}", s)
    if n != s: f.write_text(n, encoding='utf-8')
for name in ('index.html', 'admin.html'):
    f = ROOT / name; s = f.read_text(encoding='utf-8')
    s = re.sub(r'TFIN_VERSION\s*=\s*"[^"]*"', f'TFIN_VERSION = "{v}"', s)
    s = re.sub(r'(\.(?:js|css))\?v=[^"\']*', rf'\1?v={v}', s)
    f.write_text(s, encoding='utf-8')
print('version', v)
