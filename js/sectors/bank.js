// Cấu hình ngành Ngân hàng
import { el } from '../lib/dom.js?v=202612021050';
import { nf0 } from '../lib/format.js?v=202612021050';
import { C, draw, chartCard, barDs, axisOpts, xCat, tipLabel, seriesTable, legendItem } from '../lib/charts.js?v=202612021050';

export default {
  slug: 'ngan-hang', key: 'bank', label: 'Ngân hàng', title: 'Toàn cảnh ngành Ngân hàng', ent: 'ngân hàng',
  refLabel: 'TB ngành', note: 'Các tỷ lệ (NIM, ROE, ROA, CIR…) tính theo 4 quý gần nhất.',
  tabs: [['nganh', 'Ngành'], ['co-cau', 'Cơ cấu'], ['chi-tiet', 'Chi tiết'], ['so-sanh', 'So sánh']], // bỏ Tổng quan, dựng theo các sheet Excel
  xl: 'bank_charts', excelTB: true, cmpAll: true,
  def: 'MBB', cmp: ['MBB', 'TCB', 'VPB'], cmpMetric: 'ROE (%)', rank: 'ROE (%)',
  lowerBetter: ['NPL (%)', 'CIR (%)', 'COF (%)', 'Nợ nhóm 2 (%)', 'Nợ xấu hình thành mới (%)', 'Chi phí dự phòng / TOI (%)',
    'Nợ dưới tiêu chuẩn (%)', 'Nợ nghi ngờ (%)', 'Nợ có khả năng mất vốn (%)'],
  ovKpis: [], // bỏ ô số liệu toàn ngành (dữ liệu không đủ toàn ngành)
  rankList: ['ROE (%)', 'NIM (%)', 'CASA (%)', 'Lợi nhuận trước thuế (PBT)', 'Tăng trưởng tín dụng YTD (%)', 'Tăng trưởng tiền gửi YTD (%)', 'NPL (%)', 'Nợ nhóm 2 (%)', 'CIR (%)', 'COF (%)', 'LLR (%)'],
  cols: [
    { k: 'TTS', h: 'Tổng TS (tỷ)', snap: 'TTS', u: 'tỷ' }, { k: 'CV', h: 'Cho vay KH (tỷ)', snap: 'CV', u: 'tỷ' },
    { k: 'PBT', h: 'LNTT quý (tỷ)', snap: 'PBT', u: 'tỷ' }, { k: 'PBT_YoY', h: 'LNTT YoY', snap: 'PBT_YoY', u: 'chg' },
    { k: 'NIM (%)', h: 'NIM' }, { k: 'CASA (%)', h: 'CASA' }, { k: 'ROE (%)', h: 'ROE' }, { k: 'NPL (%)', h: 'NPL' },
    { k: 'CIR (%)', h: 'CIR' }, { k: 'Tăng trưởng tín dụng YTD (%)', h: 'Tín dụng YTD' }],
  sortKey: 'PBT',
  kpis: ['ROE (%)', 'NIM (%)', 'CASA (%)', 'NPL (%)', 'CIR (%)', 'Lợi nhuận trước thuế (PBT)'],
  kpiLabels: { 'Lợi nhuận trước thuế (PBT)': 'LNTT' },
  cmpKeys: ['ROE (%)', 'ROA (%)', 'NIM (%)', 'CASA (%)', 'COF (%)', 'CIR (%)', 'NPL (%)', 'Nợ nhóm 2 (%)', 'LLR (%)', 'Tăng trưởng tín dụng YTD (%)', 'LDR (%)', 'Lợi nhuận trước thuế (PBT)'],
  aggDefault: (unit) => (unit === '%' ? 'last' : 'sum'),
  detailExtras,
};

function detailExtras(box, code, D) {
  box.appendChild(el('div', { class: 'section-t' }, 'Cổ tức & kế hoạch'));
  const g = el('div', { class: 'grid g2' }); box.appendChild(g);
  chartCard(g, 'dx-div', 'Cổ tức tiền mặt', 'đồng / cổ phiếu, theo năm');
  const planCard = chartCard(g, 'dx-plan', 'LNTT: kế hoạch và thực hiện', 'tỷ đồng, theo năm', ' ');

  const dv = (D.dividends || {})[code] || {};
  const ys = Object.keys(dv).map(Number).filter((y) => y >= 2015);
  const yrs = ys.length ? Array.from({ length: Math.max(...ys) - Math.min(...ys) + 1 }, (_, i) => String(Math.min(...ys) + i)) : [];
  draw('dx-div', {
    type: 'bar', data: { labels: yrs, datasets: [barDs('Cổ tức tiền mặt', yrs.map((y) => dv[y] ?? null), C.s[0])] },
    options: { scales: { x: xCat, y: axisOpts('đ', { beginAtZero: true }) }, plugins: { tooltip: { callbacks: { label: (c) => ` ${nf0.format(c.parsed.y)} đ/cp` } } } },
  }, { head: ['Năm', 'Cổ tức (đ/cp)'], rows: yrs.map((y) => [y, dv[y] ? nf0.format(dv[y]) : 'Không chia tiền mặt']) });

  const pl = (D.plan || {})[code] || {}, py = Object.keys(pl).sort();
  const labels = [...py], act = py.map((y) => pl[y].actual), plan = py.map((y) => pl[y].plan);
  if ((D.pbtYTD || {})[code] != null) {
    const yr = D.asOf.slice(-4), nq = D.quarters.filter((q) => q.endsWith(yr)).length;
    labels.push(`${yr} (${nq * 3}T)`); act.push(D.pbtYTD[code]); plan.push(null);
  }
  const hasPlan = plan.some((x) => x != null);
  const sets = [barDs('Thực hiện', act, C.s[0])]; if (hasPlan) sets.unshift(barDs('Kế hoạch', plan, C.s[1]));
  planCard.querySelector('.legend').innerHTML = (hasPlan ? legendItem(C.s[1], 'Kế hoạch', 'box') : '') + legendItem(C.s[0], 'Thực hiện', 'box') +
    (hasPlan ? '' : '<span class="note">Chưa có số liệu kế hoạch</span>');
  draw('dx-plan', {
    type: 'bar', data: { labels, datasets: sets },
    options: { interaction: { mode: 'index', intersect: false }, scales: { x: xCat, y: axisOpts('tỷ', { beginAtZero: true }) }, plugins: { tooltip: { callbacks: { label: tipLabel('tỷ') } } } },
  }, seriesTable(labels, sets, 'tỷ'));
}
