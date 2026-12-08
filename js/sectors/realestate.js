// Cấu hình ngành Bất động sản
import { el, tableCard } from '../lib/dom.js?v=202612082208';

const SAFE = (v) => (v > 0 ? '✓ Đạt' : v < 0 ? '✗ Chưa đạt' : '–');

export default {
  slug: 'bat-dong-san', key: 'realestate', label: 'Bất động sản', title: 'Toàn cảnh ngành Bất động sản', ent: 'doanh nghiệp',
  refLabel: 'Trung vị ngành',
  tabs: [['tong-quan', 'Tổng quan'], ['chi-tiet', 'Chi tiết'], ['bctc', 'Báo cáo tài chính'], ['so-sanh', 'So sánh']],
  bctc: 'realestate_bctc', // biểu đồ theo File Sản xuất cho 15 mã BĐS
  note: 'Đường so sánh là trung vị của các doanh nghiệp (tránh bị doanh nghiệp quy mô lớn kéo lệch). ROE, ROA chỉ có theo năm. Số liệu tính từ BCTC.',
  def: 'NLG', cmp: ['NLG', 'KDH', 'DXG'], cmpMetric: 'Tổng nợ vay/VCSH', rank: 'Người mua trả tiền trước',
  lowerBetter: ['Tổng nợ vay/VCSH', 'Nợ phải trả/TTS', '(Phải thu ngắn + dài)/Tổng tài sản'],
  ovKpis: [], // tạm để trống — chờ chốt nội dung (dữ liệu chỉ gồm 13 DN, không đại diện toàn ngành)
  rankList: ['Người mua trả tiền trước', 'Tăng trưởng người mua trả tiền trước (QoQ)', 'Doanh thu thuần', 'Lợi nhuận sau thuế',
    'Hàng tồn kho', 'Hàng tồn kho/Tổng tài sản', 'Tiền mặt/Nợ ngắn hạn', 'Tổng nợ vay/VCSH', 'Nợ phải trả/TTS'],
  cols: [
    { k: 'name', h: 'Tên', l: true, get: (c, D) => (D.entities.find((e) => e.code === c) || {}).name },
    { k: 'Doanh thu thuần', h: 'Doanh thu quý (tỷ)' }, { k: 'Lợi nhuận sau thuế', h: 'LNST quý (tỷ)' },
    { k: 'Người mua trả tiền trước', h: 'Người mua trả trước' }, { k: 'Hàng tồn kho', h: 'Hàng tồn kho' },
    { k: 'Tiền mặt/Nợ ngắn hạn', h: 'Tiền/Nợ NH' }, { k: 'Tổng nợ vay/VCSH', h: 'Nợ vay/VCSH' },
    { k: 'Nợ phải trả/TTS', h: 'Nợ phải trả/TTS' },
    { k: 'safe', h: 'Điểm an toàn', u: 'n', get: (c, D) => (D.safety.rows[c] || [])[4] ?? null }],
  sortKey: 'Người mua trả tiền trước',
  kpis: ['Người mua trả tiền trước', 'Hàng tồn kho', 'Doanh thu thuần', 'Lợi nhuận sau thuế', 'Tổng nợ vay/VCSH', 'Tiền mặt/Nợ ngắn hạn'],
  unitOverride: { 'Tiền mặt/Nợ ngắn hạn': 'x' },
  cmpKeys: ['Doanh thu thuần', 'Lợi nhuận sau thuế', 'Người mua trả tiền trước', 'Hàng tồn kho', 'Hàng tồn kho/Tổng tài sản',
    'Tiền mặt/Nợ ngắn hạn', 'Tổng nợ vay/VCSH', 'Nợ phải trả/TTS', '(Tiền mặt + đầu tư ngắn hạn)/Tổng tài sản'],
  yAgg: { sum: ['Doanh thu thuần', 'Lợi nhuận gộp', 'Lợi nhuận từ HĐKD', 'Lợi nhuận sau thuế'] },
  aggDefault: () => 'last',
  overviewExtras, detailExtras,
};

function overviewExtras(box, D, show = () => true) {
  if (!D.safety || !Object.keys(D.safety.rows).length) return;
  const cr = D.safety.criteria;
  const rows = Object.entries(D.safety.rows).filter(([c]) => show(c)).sort((a, b) => (b[1][4] ?? -9) - (a[1][4] ?? -9))
    .map(([c, v]) => [c, ...v.slice(0, 4).map(SAFE), v[4] == null ? '–' : (v[4] > 0 ? '+' : '') + v[4]]);
  box.appendChild(el('div', { class: 'section-t' }, 'Độ an toàn tài chính'));
  tableCard(box, `Chấm điểm theo 4 tiêu chí — ${D.safety.quarter ? D.safety.quarter.replace(' ', '/') : ''}`, 'Mỗi tiêu chí: đạt +1, chưa đạt −1 · tổng điểm cao hơn là an toàn hơn · quỹ đất: hàng tồn kho/tổng tài sản cao hơn trung bình các DN quý trước',
    ['Mã', ...cr.slice(0, 4), 'Tổng điểm'], rows, { cls: 'wrap-text' });
}

function detailExtras(box, code, D) {
  const sf = (D.safety?.rows || {})[code];
  if (!sf) return;
  box.appendChild(el('div', { class: 'section-t' }, 'Độ an toàn tài chính'));
  tableCard(box, 'Độ an toàn tài chính', `Tổng điểm: ${sf[4] > 0 ? '+' : ''}${sf[4]} (thang −4 đến +4)`, ['Tiêu chí', 'Kết quả'],
    D.safety.criteria.slice(0, 4).map((c, i) => [c, SAFE(sf[i])]), { cls: 'wrap-text' });
}
