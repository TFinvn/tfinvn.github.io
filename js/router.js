// Định tuyến phía trình duyệt bằng dấu # (chạy được trên GitHub Pages, không cần máy chủ)
// Địa chỉ dạng: index.html#/so-lieu/ngan-hang/chi-tiet?ma=MBB
const routes = [];
let notFound = null;
let onChange = () => {};

// pattern dạng '/so-lieu/:slug/:tab?'
export function route(pattern, handler) {
  const keys = [];
  const re = new RegExp('^' + pattern.replace(/\/:(\w+)(\?)?/g, (_, k, opt) => { keys.push(k); return opt ? '(?:/([^/]+))?' : '/([^/]+)'; }) + '/?$');
  routes.push({ re, keys, handler });
}
export const fallback = (h) => { notFound = h; };
export const afterChange = (fn) => { onChange = fn; };

const current = () => new URL(location.hash.slice(1) || '/', 'http://tfin.local');

export async function resolve() {
  const url = current();
  for (const r of routes) {
    const m = url.pathname.match(r.re);
    if (m) {
      const params = Object.fromEntries(r.keys.map((k, i) => [k, m[i + 1] && decodeURIComponent(m[i + 1])]));
      await r.handler({ ...params, query: url.searchParams, path: url.pathname });
      onChange(url.pathname);
      return;
    }
  }
  if (notFound) await notFound({ path: url.pathname });
  onChange(url.pathname);
}

// Liên kết nội bộ: dùng link('/bai-viet') -> '#/bai-viet'
export const link = (path) => '#' + path;

export function navigate(to, { replace = false } = {}) {
  if (replace) { history.replaceState(null, '', link(to)); resolve(); return; }
  if (location.hash === link(to)) { resolve(); return; }
  location.hash = to; // kích hoạt hashchange -> resolve
}
// Đổi địa chỉ mà không vẽ lại trang (vd chọn mã khác trong cùng trang)
export const setUrl = (to) => history.replaceState(null, '', link(to));

window.addEventListener('hashchange', () => { window.scrollTo({ top: 0 }); resolve(); });
