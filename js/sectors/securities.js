// Cấu hình ngành Chứng khoán
import { el, tableCard } from '../lib/dom.js?v=202612021050';
import { fmt, nf0, nf2, qLabel } from '../lib/format.js?v=202612021050';
import { C, draw, chartCard, barDs, lineDs, axisOpts, xCat, yCat, tipLabel, seriesTable, legendItem } from '../lib/charts.js?v=202612021050';

export default {
  slug: 'chung-khoan', key: 'securities', label: 'Chứng khoán', title: 'Toàn cảnh ngành Chứng khoán', ent: 'công ty chứng khoán',
  refLabel: 'TB ngành', excelTB: true, xl: 'securities_charts', note: 'ROE, ROA, biên lợi nhuận tính theo từng quý (chưa quy năm).',
  def: 'SSI', cmp: ['SSI', 'VCK', 'KAI'], cmpMetric: 'Margin spread (%)', rank: 'ROE (%)', lowerBetter: [],
  combos: [{ bar: 'Dư nợ margin', line: 'Tỷ lệ margin ĐANG CHO VAY (%)', title: 'Dư nợ margin & tỷ lệ margin đang cho vay', lineLabel: 'Tỷ lệ margin đang cho vay' }],
  ovKpis: [], // bỏ ô số liệu toàn ngành (dữ liệu không đủ toàn ngành)
  // 19 chỉ số của sheet "Vị thế" (thứ tự như Excel) + các chỉ số đã có
  rankList: ['Tăng trưởng LNTT YoY (%)', 'Tỷ trọng DT môi giới (%)', 'Tăng trưởng tài sản tự doanh (%)', 'ROA (%)', 'ROE (%)',
    'Tăng trưởng doanh thu YoY (%)', 'Biên LN môi giới (%)', 'Tăng trưởng LNST YoY (%)', 'Dư nợ margin', 'Biên LNTT (%)',
    'Biên LN tự doanh (%)', 'Margin spread (%)', 'Tăng trưởng margin (%)', 'Biên LNST (%)', 'Biên lợi nhuận gộp (%)',
    'Tỷ lệ margin ĐANG CHO VAY (%)', 'LN môi giới', 'LN cho vay', 'LN tự doanh',
    'Margin rate (%)', 'Funding cost (%)', 'Take rate môi giới (%)', 'Tự doanh / VCSH', 'Tổng tài sản / VCSH (%)'],
  cols: [
    { k: 'TTS', h: 'Tổng TS (tỷ)', snap: 'TTS', u: 'tỷ' }, { k: 'VCSH', h: 'VCSH (tỷ)', snap: 'VCSH', u: 'tỷ' },
    { k: 'MARGIN', h: 'Dư nợ margin (tỷ)', snap: 'MARGIN', u: 'tỷ' }, { k: 'MARGIN_VCSH', h: 'Margin/VCSH', snap: 'MARGIN_VCSH', u: '%' },
    { k: 'DT', h: 'DT hoạt động quý', snap: 'DT', u: 'tỷ' }, { k: 'PBT', h: 'LNTT quý (tỷ)', snap: 'PBT', u: 'tỷ' },
    { k: 'PBT_YoY', h: 'LNTT YoY', snap: 'PBT_YoY', u: 'chg' }, { k: 'ROE (%)', h: 'ROE quý' },
    { k: 'Margin spread (%)', h: 'Margin spread' }, { k: 'Take rate môi giới (%)', h: 'Take rate MG' }],
  sortKey: 'MARGIN',
  kpis: ['ROE (%)', 'Biên LNTT (%)', 'Dư nợ margin', 'Margin spread (%)', 'Tỷ trọng DT môi giới (%)', 'Tự doanh / VCSH'],
  cmpKeys: ['ROE (%)', 'ROA (%)', 'Biên LNTT (%)', 'Dư nợ margin', 'Margin rate (%)', 'Funding cost (%)', 'Margin spread (%)',
    'Tỷ trọng DT môi giới (%)', 'Take rate môi giới (%)', 'Tài sản tự doanh', 'Tự doanh / VCSH', 'Tổng tài sản / VCSH (%)'],
  yAgg: {
    sum: ['ROE (%)', 'ROA (%)', 'LN cho vay', 'CP mảng cho vay', 'LN môi giới', 'DT tự doanh', 'LN tự doanh', 'EPS cơ bản'],
    last: ['Tổng tài sản / VCSH (%)', 'Nợ phải trả / VCSH (%)', 'Tự doanh / Tổng tài sản', 'Tự doanh / VCSH', 'Tỷ lệ margin ĐANG CHO VAY (%)',
      'Dư nợ margin', 'Tài sản tự doanh', 'FVTPL', 'HTM', 'AFS', 'VCSH thuộc về cổ đông công ty mẹ', 'BVPS'],
  },
  aggDefault: (unit) => (unit === '%' ? 'avg' : 'sum'),
  overviewExtras, detailExtras, groupExtras,
};

function overviewExtras(box, D) {
  const ms = D.marketShare; if (!ms || !ms.periods.length) return;
  box.appendChild(el('div', { class: 'section-t' }, 'Thị phần môi giới HOSE'));
  const g = el('div', { class: 'grid g2' }); box.appendChild(g);
  const L = ms.periods.length - 1;
  const rows = Object.entries(ms.rows).map(([k, v]) => ({ k, v: v[L], p: v[L - 1] })).filter((r) => r.v != null).sort((a, b) => b.v - a.v);
  chartCard(g, 'ox-share', `Thị phần môi giới HOSE ${ms.periods[L]}`, 'Top 10 công ty chứng khoán', null, true);
  draw('ox-share', {
    type: 'bar', data: { labels: rows.map((r) => r.k), datasets: [{ ...barDs('Thị phần', rows.map((r) => r.v), C.s[0]), maxBarThickness: 18 }] },
    options: { indexAxis: 'y', scales: { y: yCat, x: axisOpts('%', { beginAtZero: true }) }, plugins: { tooltip: { callbacks: { label: (c) => ` ${fmt(c.parsed.x, '%')} thị phần` } } } },
  }, { head: ['Công ty', ms.periods[L], ms.periods[L - 1], 'Thay đổi'],
    rows: rows.map((r) => [r.k, fmt(r.v, '%'), fmt(r.p, '%'), r.p == null ? '–' : (r.v - r.p >= 0 ? '+' : '−') + nf2.format(Math.abs(r.v - r.p) * 100) + ' điểm %']) });
  // Diễn biến thị phần: chọn công ty để so (mặc định top 3, có thể chọn tất cả)
  const all = Object.keys(ms.rows).filter((k) => !/^Q\d\/\d{4}$/.test(k) && ms.rows[k].some((x) => x != null))
    .sort((a, b) => (ms.rows[b][L] ?? -1) - (ms.rows[a][L] ?? -1));
  let pick = all.slice(0, 3);
  const PAL = [...C.s, '#5B6B82', '#D4A017', '#2E7D5B', '#B03A6F', '#6C8EBF', '#8C6D46', '#3B3F8F', '#7FA36B'];
  const col = (k) => PAL[all.indexOf(k) % PAL.length]; // màu cố định theo công ty
  const card = chartCard(g, 'ox-share-t', 'Diễn biến thị phần', 'Theo quý · bấm tên công ty để thêm/bớt', ' ', true);
  const lg = card.querySelector('.legend'), chips = el('div', { class: 'chips share-chips' });
  card.insertBefore(chips, lg);
  const render = () => {
    const allOn = pick.length === all.length;
    const bAll = el('button', { class: 'chip chip-all', type: 'button', 'aria-pressed': String(allOn) }, allOn ? 'Chỉ top 3' : 'Chọn tất cả');
    bAll.onclick = () => { pick = allOn ? all.slice(0, 3) : all.slice(); render(); };
    chips.replaceChildren(bAll, ...all.map((k) => {
      const b = el('button', { class: 'chip', type: 'button', 'aria-pressed': String(pick.includes(k)) }, k);
      b.onclick = () => {
        if (pick.includes(k)) { if (pick.length > 1) pick = pick.filter((x) => x !== k); }
        else pick = all.filter((x) => pick.includes(x) || x === k);
        render();
      };
      return b;
    }));
    lg.innerHTML = pick.map((k) => legendItem(col(k), k)).join('');
    const sets = pick.map((k) => lineDs(k, ms.rows[k], col(k)));
    draw('ox-share-t', {
      type: 'line', data: { labels: ms.periods, datasets: sets },
      options: { interaction: { mode: 'index', intersect: false }, scales: { x: xCat, y: axisOpts('%') }, plugins: { tooltip: { callbacks: { label: tipLabel('%') } } } },
    }, seriesTable(ms.periods, sets, '%'));
  };
  render();
}

function detailExtras(box, code, D) {
  const s = (D.snapshot || []).find((x) => x.code === code);
  if (!s || s.LN_MG == null) return;
  box.appendChild(el('div', { class: 'section-t' }, `Cơ cấu lợi nhuận ${qLabel(D.asOf)}`));
  const g = el('div', { class: 'grid g2' }); box.appendChild(g);
  const parts = [['Môi giới', s.LN_MG], ['Cho vay margin', s.LN_CV], ['Tự doanh FVTPL', s.LN_FVTPL], ['Tự doanh HTM', s.LN_HTM], ['Tự doanh AFS', s.LN_AFS], ['Khác', s.LN_KHAC]];
  chartCard(g, 'dx-mix', 'Lợi nhuận theo mảng', 'tỷ đồng, có thể âm');
  draw('dx-mix', {
    type: 'bar', data: { labels: parts.map((p) => p[0]), datasets: [{ ...barDs('Lợi nhuận', parts.map((p) => p[1]), C.s[0]), borderSkipped: false }] },
    options: { indexAxis: 'y', scales: { y: { ...yCat, ticks: { color: C.text } }, x: axisOpts('tỷ') }, plugins: { tooltip: { callbacks: { label: (c) => ` ${fmt(c.parsed.x, 'tỷ')} tỷ` } } } },
  }, { head: ['Mảng', 'Lợi nhuận (tỷ)'], rows: parts.map((p) => [p[0], fmt(p[1], 'tỷ')]) });
  tableCard(g, 'Quy mô quý gần nhất', 'tỷ đồng', ['Chỉ tiêu', code], [
    ['Tổng tài sản', fmt(s.TTS, 'tỷ')], ['Vốn chủ sở hữu', fmt(s.VCSH, 'tỷ')], ['Dư nợ margin', fmt(s.MARGIN, 'tỷ')],
    ['Margin / VCSH', fmt(s.MARGIN_VCSH, '%')], ['FVTPL', fmt(s.FVTPL, 'tỷ')], ['HTM', fmt(s.HTM, 'tỷ')], ['AFS', fmt(s.AFS, 'tỷ')],
    ['Doanh thu hoạt động', fmt(s.DT, 'tỷ')], ['LNTT', fmt(s.PBT, 'tỷ')]]);
}

// Danh mục tự doanh (sheet "Danh mục tự doanh"), hiện trong nhóm Tự doanh
function groupExtras(box, code, group, XL) {
  if (group !== 'Tự doanh') return;
  const rows = (XL.portfolio || {})[code];
  const n0 = (v) => (v == null ? '–' : nf0.format(v));
  box.appendChild(el('div', { class: 'section-t' }, 'Danh mục tự doanh'));
  if (!rows || !rows.length) { box.appendChild(el('p', { class: 'note' }, `Chưa có số liệu danh mục tự doanh của ${code}.`)); return; }
  tableCard(box, `Danh mục tự doanh ${code}`, `Giá thị trường ngày ${XL.portfolioDate} · giá trị: tỷ đồng`,
    ['Hạng mục', 'Mã', 'Khối lượng', 'Giá vốn', 'Giá TT', 'Giá trị vốn', 'Giá trị TT', 'Lãi/Lỗ tạm tính', `% Lãi/Lỗ`],
    rows.map((r) => [r.cat || '', r.ma, n0(r.kl), n0(r.gv), n0(r.gtt), fmtB(r.vgv), fmtB(r.vtt), fmtB(r.ll), r.pct == null ? '–' : fmt(r.pct, '%')]));
}
const fmtB = (v) => (v == null ? '–' : nf2.format(v / 1e9));
