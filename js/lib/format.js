// Định dạng số kiểu Việt Nam
export const nf0 = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 0 });
export const nf1 = new Intl.NumberFormat('vi-VN', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
export const nf2 = new Intl.NumberFormat('vi-VN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

export const qLabel = (q) => String(q).replace(/^Q(\d) (\d{4})$/, 'Q$1/$2');

export function fmt(v, unit) {
  if (v == null || !isFinite(v)) return '–';
  if (unit === '%') return nf2.format(v * 100) + '%';
  if (unit === 'x') return nf2.format(v) + ' lần';
  if (unit === 'đ') return nf0.format(v) + ' đ';
  return Math.abs(v) < 10 && !Number.isInteger(v) ? nf2.format(v) : nf0.format(v);
}
export const withUnit = (v, u) => fmt(v, u) + (u === 'tỷ' && v != null ? ' tỷ' : '');

const AX2 = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 });
export function fmtAxis(v, unit) {
  if (unit === '%') return nf1.format(v * 100) + '%';
  const a = Math.abs(v);
  return a >= 1e6 ? nf1.format(v / 1e6) + ' tr' : a >= 1e3 ? nf1.format(v / 1e3) + 'k' : a < 1 && !Number.isInteger(v) ? AX2.format(v) : a < 10 && !Number.isInteger(v) ? nf1.format(v) : nf0.format(v);
}

export const pctChg = (a, b) => (a == null || b == null || b === 0) ? null : a / Math.abs(b) - 1;

// Mũi tên tăng/giảm có màu; kind 'pp' = điểm %, '%' = phần trăm thay đổi
export function chgHtml(diff, kind, lowerBetter) {
  if (diff == null || !isFinite(diff)) return '<span>–</span>';
  const good = lowerBetter ? diff < 0 : diff > 0;
  const cls = diff === 0 ? '' : good ? 'up' : 'down';
  const sign = diff > 0 ? '+' : diff < 0 ? '−' : '';
  const txt = kind === 'pp' ? `${sign}${nf2.format(Math.abs(diff) * 100)} điểm %` : `${sign}${nf1.format(Math.abs(diff) * 100)}%`;
  return `<span class="${cls}">${diff > 0 ? '▲' : diff < 0 ? '▼' : ''} ${txt}</span>`;
}

export const fmtDate = (s) => {
  const d = new Date(s);
  return isNaN(d) ? s : d.toLocaleDateString('vi-VN', { day: '2-digit', month: '2-digit', year: 'numeric' });
};
