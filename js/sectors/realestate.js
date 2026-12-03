// Cấu hình ngành Bất động sản
import { el, tableCard } from '../lib/dom.js?v=202612031450';
import { fmt, nf0 } from '../lib/format.js?v=202612031450';
import { C, draw, chartCard, barDs, lineDs, axisOpts, xCat, tipLabel, seriesTable, legendItem } from '../lib/charts.js?v=202612031450';

const SAFE = (v) => (v > 0 ? '✓ Đạt' : v < 0 ? '✗ Chưa đạt' : '–');

export default {
  slug: 'bat-dong-san', key: 'realestate', label: 'Bất động sản', title: 'Toàn cảnh ngành Bất động sản', ent: 'doanh nghiệp',
  refLabel: 'Trung vị ngành',
  tabs: [['tong-quan', 'Tổng quan'], ['chi-tiet', 'Chi tiết'], ['bctc', 'Báo cáo tài chính'], ['so-sanh', 'So sánh']],
  bctc: 'realestate_bctc', // biểu đồ theo File Sản xuất cho 15 mã BĐS
  note: 'Đường so sánh là trung vị của các doanh nghiệp (tránh bị doanh nghiệp quy mô lớn kéo lệch). ROE, ROA chỉ có theo năm.',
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

function overviewExtras(box, D) {
  box.appendChild(el('div', { class: 'section-t' }, 'Bối cảnh thị trường'));
  const g = el('div', { class: 'grid g2' }); box.appendChild(g);
  if (D.rates?.length) {
    const L = D.rates.map((r) => r.label), sets = [lineDs('Lãi suất thấp', D.rates.map((r) => r.low), C.s[1]), lineDs('Lãi suất cao', D.rates.map((r) => r.high), C.s[0])];
    chartCard(g, 'ox-rate', 'Lãi suất cho vay mua nhà', 'Khoảng lãi suất thấp – cao', legendItem(C.s[0], 'Cao') + legendItem(C.s[1], 'Thấp'));
    draw('ox-rate', { type: 'line', data: { labels: L, datasets: sets },
      options: { interaction: { mode: 'index', intersect: false }, scales: { x: xCat, y: axisOpts('%') }, plugins: { tooltip: { callbacks: { label: tipLabel('%') } } } } },
    seriesTable(L, sets, '%'));
  }
  if (D.supply?.length) {
    const L = D.supply.map((r) => r.label), sets = [barDs('Mở bán', D.supply.map((r) => r.open), C.s[1]), barDs('Bán được', D.supply.map((r) => r.sold), C.s[0])];
    chartCard(g, 'ox-sup', 'Nguồn cung và lượng bán', 'Đơn vị: căn', legendItem(C.s[1], 'Mở bán', 'box') + legendItem(C.s[0], 'Bán được', 'box'));
    draw('ox-sup', { type: 'bar', data: { labels: L, datasets: sets },
      options: { interaction: { mode: 'index', intersect: false }, scales: { x: xCat, y: axisOpts('căn', { beginAtZero: true }) },
        plugins: { tooltip: { callbacks: { label: (c) => ` ${nf0.format(c.parsed.y)} căn   ${c.dataset.label}` } } } } },
    { head: ['Phân khúc', 'Mở bán', 'Bán được', 'Tỷ lệ hấp thụ'], rows: D.supply.map((r) => [r.label, nf0.format(r.open), nf0.format(r.sold), fmt(r.sold / r.open, '%')]) });
  }
  if (D.safety && Object.keys(D.safety.rows).length) {
    const cr = D.safety.criteria;
    const rows = Object.entries(D.safety.rows).sort((a, b) => (b[1][4] ?? -9) - (a[1][4] ?? -9))
      .map(([c, v]) => [c, ...v.slice(0, 4).map(SAFE), v[4] == null ? '–' : (v[4] > 0 ? '+' : '') + v[4]]);
    box.appendChild(el('div', { class: 'section-t' }, 'Độ an toàn tài chính'));
    tableCard(box, 'Chấm điểm theo 4 tiêu chí', 'Mỗi tiêu chí: đạt +1, chưa đạt −1 · tổng điểm cao hơn là an toàn hơn',
      ['Mã', ...cr.slice(0, 4).map((x) => x.split(',')[0]), 'Tổng điểm'], rows, { cls: 'wrap-text' });
  }
  if (D.projects?.length) {
    box.appendChild(el('div', { class: 'section-t' }, 'Dự án mở bán & bàn giao 2026 – 2028'));
    tableCard(box, `${D.projects.length} dự án đáng chú ý`, null, ['Chủ đầu tư', 'Dự án', 'Vị trí', 'Mở bán', 'Bàn giao dự kiến', 'Tiến độ'],
      D.projects.map((p) => [p.cdt, p.name, p.loc, p.open, p.handover, p.note]), { cls: 'wrap-text' });
  }
}

function detailExtras(box, code, D) {
  const sf = (D.safety?.rows || {})[code];
  const pf = (D.portfolio || {})[code], pj = (D.projects || []).filter((p) => p.cdt === code);
  if (sf || pf || pj.length) box.appendChild(el('div', { class: 'section-t' }, 'Dự án & độ an toàn tài chính'));
  if (sf) tableCard(box, 'Độ an toàn tài chính', `Tổng điểm: ${sf[4] > 0 ? '+' : ''}${sf[4]} (thang −4 đến +4)`, ['Tiêu chí', 'Kết quả'],
    D.safety.criteria.slice(0, 4).map((c, i) => [c, SAFE(sf[i])]), { cls: 'wrap-text' });
  if (pj.length) tableCard(box, 'Dự án mở bán & bàn giao 2026 – 2028', null, ['Dự án', 'Vị trí', 'Mở bán', 'Bàn giao dự kiến', 'Tiến độ'],
    pj.map((p) => [p.name, p.loc, p.open, p.handover, p.note]), { cls: 'wrap-text' });
  if (pf) tableCard(box, 'Danh mục dự án', 'Tồn kho và giá bán theo báo cáo gần nhất', ['Dự án', 'Vị trí', 'Loại', 'Diện tích', 'Tình trạng', 'Tồn kho', 'Giá bán'],
    pf.map((p) => [p.name, p.loc, p.type, p.area, p.status, p.inventory, p.price]), { cls: 'wrap-text' });
}
