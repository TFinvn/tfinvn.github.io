// Nền tảng biểu đồ dùng chung: màu, plugin (crosshair, đường TB, watermark), thẻ biểu đồ, xem bảng
import { el, $, buildTable } from './dom.js?v=202612022004';
import { fmt, fmtAxis } from './format.js?v=202612022004';

const css = (v) => getComputedStyle(document.documentElement).getPropertyValue(v).trim();
export const C = {
  s: [1, 2, 3, 4, 5, 6].map((i) => css('--series-' + i)),
  ref: css('--ref'), grid: css('--grid'), text2: css('--text-secondary'), text: css('--text-primary'), surface: css('--surface-1'),
};

const Chart = window.Chart;
Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
Chart.defaults.font.size = 12;
Chart.defaults.color = C.text2;
Chart.defaults.animation = false;
Chart.defaults.maintainAspectRatio = false;
Chart.defaults.plugins.legend.display = false;
Object.assign(Chart.defaults.plugins.tooltip, {
  backgroundColor: '#ffffff', titleColor: C.text2, bodyColor: C.text, borderColor: '#d9dee5', borderWidth: 1,
  padding: 10, boxWidth: 14, boxHeight: 2, titleFont: { weight: '600' }, bodyFont: { weight: '600' },
});

export const charts = {};
const tables = {};

const crosshair = {
  id: 'crosshair',
  afterDatasetsDraw(chart) {
    const a = chart.tooltip?.getActiveElements?.();
    if (!a || !a.length || chart.config.type !== 'line') return;
    const x = a[0].element.x, { top, bottom } = chart.chartArea, ctx = chart.ctx;
    ctx.save(); ctx.strokeStyle = '#b8c0ca'; ctx.lineWidth = 1;
    ctx.beginPath(); ctx.moveTo(x, top); ctx.lineTo(x, bottom); ctx.stroke(); ctx.restore();
  },
};
const refLine = {
  id: 'refLine',
  afterDatasetsDraw(chart, _, opts) {
    if (opts.value == null) return;
    const { top, bottom } = chart.chartArea, ctx = chart.ctx, x = chart.scales.x.getPixelForValue(opts.value);
    ctx.save(); ctx.setLineDash([5, 4]); ctx.strokeStyle = C.ref; ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.moveTo(x, top); ctx.lineTo(x, bottom); ctx.stroke(); ctx.setLineDash([]);
    ctx.fillStyle = C.text2; ctx.font = '600 11px ' + Chart.defaults.font.family;
    ctx.textAlign = x > chart.chartArea.right - 130 ? 'right' : 'left';
    ctx.fillText(opts.label, x + (ctx.textAlign === 'left' ? 4 : -4), top - 6); ctx.restore();
  },
};
// Logo TFin mờ chìm dưới mọi biểu đồ — vẽ trước dữ liệu nên không che số liệu
const WM = new Image();
WM.src = 'assets/img/tfin-logo.png';
WM.onload = () => Object.values(charts).forEach((c) => c.draw());
const watermark = {
  id: 'watermark',
  beforeDatasetsDraw(chart, _, opts) {
    if (!WM.complete || !WM.naturalWidth) return;
    const { left, top, width, height } = chart.chartArea;
    const w = Math.min(width * 0.5, 320), h = w * WM.naturalHeight / WM.naturalWidth;
    if (h > height * 0.6) return;
    const ctx = chart.ctx; ctx.save(); ctx.globalAlpha = opts.opacity ?? 0.08;
    ctx.drawImage(WM, left + (width - w) / 2, top + (height - h) / 2, w, h); ctx.restore();
  },
};
Chart.register(crosshair, refLine, watermark);

export function draw(id, cfg, tableData) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart($(id), cfg);
  if (tableData) { tables[id] = tableData; renderTable(id); }
}
export function dropCharts(prefix = '') {
  Object.keys(charts).filter((k) => k.startsWith(prefix)).forEach((k) => { charts[k].destroy(); delete charts[k]; });
}

export const axisOpts = (unit, extra = {}) => ({
  grid: { color: C.grid, drawTicks: false }, border: { display: false },
  ticks: { padding: 6, callback: (v) => fmtAxis(v, unit), maxTicksLimit: 6 }, ...extra,
});
export const xCat = { grid: { display: false }, border: { color: '#d5dbe3' }, ticks: { maxRotation: 0, autoSkip: true, autoSkipPadding: 10 } };
export const yCat = { grid: { display: false }, border: { display: false }, ticks: { color: C.text, font: { weight: '600' } } };

export const lineDs = (label, data, color, dashed) => ({
  type: 'line', label, data, borderColor: color, backgroundColor: color, borderWidth: 2, pointRadius: 0,
  pointHoverRadius: 4, pointHoverBorderWidth: 2, pointHoverBorderColor: C.surface, tension: 0.25, spanGaps: true,
  borderDash: dashed ? [5, 4] : [],
  order: dashed ? -1 : 0, // đường TB ngành (nét đứt) luôn vẽ đè lên cột
});
export const barDs = (label, data, color) => ({
  type: 'bar', label, data, backgroundColor: color, hoverBackgroundColor: color + 'cc', borderRadius: 4,
  borderSkipped: 'start', borderWidth: 0, maxBarThickness: 28, categoryPercentage: 0.8, barPercentage: 0.9,
});
export const tipLabel = (unit) => (ctx) => ` ${fmt(ctx.parsed.y ?? ctx.parsed.x, unit)}   ${ctx.dataset.label}`;
export const seriesTable = (labels, sets, unit) => ({
  head: ['Kỳ', ...sets.map((s) => s.label)], rows: labels.map((l, i) => [l, ...sets.map((s) => fmt(s.data[i], unit))]),
});
export const legendItem = (color, text, kind = 'line') =>
  `<span><i class="${kind === 'box' ? 'box' : kind === 'dash' ? 'dash' : ''}" style="${kind === 'box' ? 'background' : 'border-color'}:${color}"></i>${text}</span>`;

function renderTable(id) {
  const box = $(id + '-table');
  if (box && tables[id]) box.replaceChildren(buildTable(tables[id].head, tables[id].rows));
}
// Nút "Xem bảng" bật/tắt bảng số liệu dưới biểu đồ
document.addEventListener('click', (e) => {
  const b = e.target.closest('[data-table-for]'); if (!b) return;
  const box = $(b.dataset.tableFor + '-table'); box.classList.toggle('hidden');
  b.textContent = box.classList.contains('hidden') ? 'Xem bảng' : 'Ẩn bảng';
});

// Thẻ biểu đồ dựng động
export function chartCard(box, id, title, sub, legendHtml, tall) {
  const card = el('div', { class: 'card' }), h = el('div', { class: 'card-h' }), hd = el('div');
  hd.appendChild(el('h3', {}, title)); if (sub) hd.appendChild(el('div', { class: 'sub' }, sub));
  h.appendChild(hd); h.appendChild(el('button', { class: 'linkbtn', 'data-table-for': id }, 'Xem bảng'));
  card.appendChild(h);
  if (legendHtml) { const lg = el('div', { class: 'legend' }); lg.innerHTML = legendHtml; card.appendChild(lg); }
  const cb = el('div', { class: 'chart-box' + (tall ? ' tall' : '') }); cb.appendChild(el('canvas', { id })); card.appendChild(cb);
  card.appendChild(el('div', { class: 'data-table hidden', id: id + '-table' }));
  box.appendChild(card);
  return card;
}
