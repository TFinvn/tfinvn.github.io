// Mục SỐ LIỆU: /so-lieu/<ngành>/<tong-quan|chi-tiet|so-sanh>
import { $, el, segControl, kpiCard, getJSON } from '../lib/dom.js?v=202611302206';
import { fmt, withUnit, qLabel, pctChg, chgHtml } from '../lib/format.js?v=202611302206';
import { C, draw, dropCharts, chartCard, barDs, lineDs, axisOpts, xCat, yCat, tipLabel, seriesTable, legendItem } from '../lib/charts.js?v=202611302206';
import { SECTORS, sectorBySlug } from '../sectors/index.js?v=202611302206';
import { navigate, setUrl, link } from '../router.js?v=202611302206';

export const TABS = [['tong-quan', 'Tổng quan'], ['chi-tiet', 'Chi tiết'], ['so-sanh', 'So sánh']];
const cache = {}, ST = {};
let D, SC, st, CFG = null, VIEW = {};

const TEMPLATE = `
<div class="subbar"><div class="subbar-in">
  <h1 class="subbar-t" id="sb-title"></h1>
  <nav class="tabs" id="data-tabs"></nav>
</div></div>
<main>
  <section id="p-tong-quan">
    <div class="page-h"><div><h2 id="ov-title"></h2><p id="ov-sub"></p></div></div>
    <div class="grid g4" id="ov-kpis"></div>
    <div class="grid g2 ov-main">
      <div class="card" id="card-rank">
        <div class="card-h"><div><h3>Xếp hạng theo chỉ số</h3><div class="sub" id="rank-sub"></div></div>
          <select id="rank-metric" aria-label="Chọn chỉ số xếp hạng"></select></div>
        <div class="legend" id="rank-legend"></div>
        <div class="chart-box tall"><canvas id="rank-chart"></canvas></div>
      </div>
      <div class="card" id="card-ovc">
        <div class="card-h"><div><h3 id="ovc-title"></h3><div class="sub" id="ovc-sub"></div></div>
          <button class="linkbtn" data-table-for="ovc-chart">Xem bảng</button></div>
        <div class="chart-box tall"><canvas id="ovc-chart"></canvas></div>
        <div class="data-table hidden" id="ovc-chart-table"></div>
      </div>
    </div>
    <div id="ov-extras"></div>
    <div id="ov-table-block">
    <div class="section-t" id="ov-table-title"></div>
    <div class="filters" id="seg-row"><span class="flabel">Nhóm</span><div class="seg" id="seg-filter"></div></div>
    <p class="note" style="margin:-6px 0 10px">Bấm vào một dòng để xem chi tiết.</p>
    <div class="card tbl-wrap"><table id="ov-table"></table></div>
    </div>
  </section>
  <section id="p-chi-tiet" class="hidden">
    <div class="filters"><span class="flabel">Mã</span><div class="chips" id="ent-chips"></div></div>
    <div class="filters">
      <span class="flabel">Kỳ</span>
      <div class="seg" id="freq-seg"><button data-v="Q">Theo quý</button><button data-v="Y">Theo năm</button></div>
      <span class="flabel">Khoảng</span>
      <div class="seg" id="range-seg"><button data-v="3">3 năm</button><button data-v="5">5 năm</button><button data-v="99">Tất cả</button></div>
    </div>
    <div class="bank-h"><h2 id="ent-name"></h2></div>
    <div class="grid g6" id="ent-kpis"></div>
    <div class="filters" style="margin-top:20px"><span class="flabel">Nhóm chỉ số</span><div class="chips" id="cat-chips"></div></div>
    <div class="grid g3" id="ent-charts"></div>
    <div id="dt-extras"></div>
  </section>
  <section id="p-so-sanh" class="hidden">
    <div class="page-h"><div><h2 id="cmp-h"></h2><p>Chọn tối đa 3 mã và một chỉ số.</p></div></div>
    <div class="filters"><span class="flabel">Mã</span><div class="chips" id="cmp-chips"></div></div>
    <div class="filters">
      <span class="flabel">Chỉ số</span><select id="cmp-metric" aria-label="Chọn chỉ số so sánh"></select>
      <span class="flabel">Khoảng</span>
      <div class="seg" id="cmp-range"><button data-v="3">3 năm</button><button data-v="5">5 năm</button><button data-v="99">Tất cả</button></div>
    </div>
    <div class="card" id="card-cmp">
      <div class="card-h"><div><h3 id="cmp-title"></h3><div class="sub" id="cmp-sub"></div></div><button class="linkbtn" data-table-for="cmp-chart">Xem bảng</button></div>
      <div class="legend" id="cmp-legend"></div>
      <div class="chart-box tall"><canvas id="cmp-chart"></canvas></div>
      <div class="data-table hidden" id="cmp-chart-table"></div>
    </div>
    <div id="cmp-table-block"><div class="section-t">Chỉ số kỳ gần nhất</div>
    <div class="card tbl-wrap"><table id="cmp-table"></table></div></div>
  </section>
</main>`;

/* ---------- truy xuất dữ liệu ---------- */
export async function loadSector(key) {
  if (!cache[key]) cache[key] = await getJSON(`data/sectors/${key}.json`);
  return cache[key];
}
const ent = (code) => D.entities.find((e) => e.code === code) || { code, name: code, segment: '', focus: '' };
const LB = () => new Set(SC.lowerBetter || []);
const unitOf = (n) => (SC.unitOverride || {})[n] || (D.meta[n] || {}).unit || (n.includes('%') ? '%' : 'tỷ');
const short = (n) => n.replace(/ \(%\)$/, '');
const S = (n, code) => ((D.series[n] || {})[code]) || [];
const last = (n, code, back = 0) => { const a = S(n, code); return a[a.length - 1 - back] ?? null; };
const lastQ = () => qLabel(D.quarters[D.quarters.length - 1]);
export function sumEnt(data, n, back = 0) {
  let s = 0, k = 0;
  for (const b of data.entities) { const a = (data.series[n] || {})[b.code] || [], v = a[a.length - 1 - back]; if (v != null) { s += v; k++; } }
  return k ? s : null;
}
function aggOf(n) {
  const y = SC.yAgg || {};
  if ((y.sum || []).includes(n)) return 'sum';
  if ((y.last || []).includes(n)) return 'last';
  return SC.aggDefault ? SC.aggDefault(unitOf(n)) : 'last';
}
function view(n, code, freq, range) {
  const Y = D.seriesY || {};
  if ((freq === 'Y' && Y[n]) || (!D.series[n] && Y[n])) {
    const k = Math.min(D.years.length, range);
    return { labels: D.years.slice(-k), values: (Y[n][code] || []).slice(-k), yearly: true };
  }
  const arr = S(n, code), Q = D.quarters;
  if (freq === 'Q') { const k = Math.min(Q.length, range * 4); return { labels: Q.slice(-k).map(qLabel), values: arr.slice(-k) }; }
  const years = [...new Set(Q.map((q) => q.slice(-4)))], agg = aggOf(n), labels = [], values = [];
  for (const y of years) {
    const idx = Q.map((q, i) => (q.endsWith(y) ? i : -1)).filter((i) => i >= 0);
    const xs = idx.map((i) => arr[i]).filter((x) => x != null);
    let v = null;
    if (xs.length) v = agg === 'sum' ? xs.reduce((a, b) => a + b, 0) : agg === 'avg' ? xs.reduce((a, b) => a + b, 0) / xs.length : xs[xs.length - 1];
    labels.push(idx.length < 4 ? `${y} (${idx.length * 3}T)` : y); values.push(v);
  }
  const k = Math.min(years.length, range + (labels[labels.length - 1].includes('T') ? 1 : 0));
  return { labels: labels.slice(-k), values: values.slice(-k) };
}
function trim(labels, sets) {
  let s = 0;
  while (s < labels.length - 1 && sets.every((v) => v[s] == null)) s++;
  return { labels: labels.slice(s), sets: sets.map((v) => v.slice(s)) };
}
const path = (tab, q = '') => `/so-lieu/${SC.slug}/${tab}${q}`;

/* ---------- cấu hình hiển thị: config/display.json (chỉnh trên trang admin.html) ---------- */
const show = (tab, key) => ((VIEW[tab] || {})[key]) !== false;
const showInd = (cat, n) => ((((VIEW['Chi tiết'] || {})['Biểu đồ chỉ số'] || {})[cat] || {})[n]) !== false;
const visibleCats = () => D.categories.map((c) => ({ name: c.name, items: c.items.filter((n) => showInd(c.name, n)) })).filter((c) => c.items.length);
const visibleInd = (n) => D.categories.some((c) => c.items.includes(n) && showInd(c.name, n)) || !D.categories.some((c) => c.items.includes(n));
// Ẩn các khu vực phụ (thẻ hoặc cả nhóm) theo tên trong cấu hình
function applyHidden(box, tab) {
  const off = Object.entries(VIEW[tab] || {}).filter(([, v]) => v === false).map(([k]) => k);
  for (const k of off) {
    box.querySelectorAll('.section-t').forEach((h) => {
      if (!h.textContent.startsWith(k)) return;
      let n = h.nextElementSibling;
      while (n && !n.classList.contains('section-t')) { const nx = n.nextElementSibling; n.remove(); n = nx; }
      h.remove();
    });
    box.querySelectorAll('.card').forEach((c) => { const t = c.querySelector('h3'); if (t && t.textContent.startsWith(k)) c.remove(); });
  }
  box.querySelectorAll('.grid').forEach((g) => { if (!g.children.length) g.remove(); });
  box.querySelectorAll('.section-t').forEach((h) => { const n = h.nextElementSibling; if (!n || n.classList.contains('section-t')) h.remove(); });
}

/* ================= render chính ================= */
export async function render(root, { slug, tab, query }) {
  const sc = sectorBySlug(slug) || SECTORS[0];
  if (sc.comingSoon) return renderComingSoon(root, sc);
  if (!TABS.some((t) => t[0] === tab)) tab = 'tong-quan';
  root.innerHTML = TEMPLATE;
  SC = sc; D = await loadSector(sc.key);
  // thêm mốc thời gian theo phút để thấy ngay thay đổi từ trang quản trị (không bị bộ nhớ đệm giữ bản cũ)
  if (!CFG) CFG = await getJSON(`config/display.json?t=${Math.floor(Date.now() / 60000)}`).catch(() => ({}));
  VIEW = CFG[sc.slug] || {};
  if (!ST[sc.key]) {
    const c = sc.cmp.filter((x) => D.entities.some((e) => e.code === x));
    ST[sc.key] = { ent: sc.def, cat: D.categories[0].name, freq: 'Q', range: 3, seg: 'Tất cả', sortKey: sc.sortKey, sortDir: -1,
      rank: sc.rank, cmp: c, cmpColor: Object.fromEntries(c.map((x, i) => [x, i])), cmpMetric: sc.cmpMetric, cmpRange: 5 };
  }
  st = ST[sc.key];
  if (query.get('ma') && D.entities.some((e) => e.code === query.get('ma'))) st.ent = query.get('ma');
  $('sb-title').textContent = `Số liệu · ${sc.label}`;
  $('data-tabs').replaceChildren(...TABS.map(([t, label]) => {
    const a = el('a', { class: 'tab', href: link(path(t)), 'aria-selected': String(t === tab) }, label);
    return a;
  }));
  TABS.forEach(([t]) => $('p-' + t).classList.toggle('hidden', t !== tab));
  document.getElementById('foot-note').textContent = `Dữ liệu cập nhật đến ${qLabel(D.asOf)}. ${sc.note}`;
  document.title = `${sc.label} · ${TABS.find((t) => t[0] === tab)[1]} — TFin`;
  dropCharts();
  ({ 'tong-quan': renderOverview, 'chi-tiet': renderDetail, 'so-sanh': renderCompare })[tab]();
}

function renderComingSoon(root, sc) {
  root.innerHTML = `<main><div class="empty card"><h2></h2><p>Phần này đang chờ bộ dữ liệu tổng hợp. Khi có file, số liệu sẽ được cập nhật tại đây.</p><a class="btn" href="#/so-lieu/ngan-hang">Xem ngành Ngân hàng</a></div></main>`;
  root.querySelector('h2').textContent = `${sc.label} — sắp có`;
  document.getElementById('foot-note').textContent = '';
}

/* ================= TỔNG QUAN ================= */
function renderOverview() {
  $('ov-title').textContent = SC.title;
  $('ov-sub').textContent = `${D.entities.length} ${SC.ent} · dữ liệu ${lastQ()}`;
  $('rank-legend').innerHTML = legendItem(C.s[0], SC.ent[0].toUpperCase() + SC.ent.slice(1), 'box'); // bỏ TB ngành: dữ liệu không đủ toàn ngành
  const lb = LB();
  $('ov-kpis').classList.toggle('hidden', !SC.ovKpis.length || !show('Tổng quan', 'Ô số liệu'));
  $('card-rank').classList.toggle('hidden', !show('Tổng quan', 'Xếp hạng theo chỉ số'));
  $('card-ovc').classList.toggle('hidden', !SC.ovChart || !show('Tổng quan', 'Biểu đồ tổng theo quý')); // bỏ biểu đồ cộng toàn ngành: dữ liệu không đại diện ngành
  document.querySelector('.ov-main').classList.toggle('g2', !$('card-ovc').classList.contains('hidden'));
  $('ov-table-block').classList.toggle('hidden', !show('Tổng quan', 'Bảng chỉ số'));
  document.querySelector('.ov-main').classList.toggle('hidden', $('card-rank').classList.contains('hidden') && $('card-ovc').classList.contains('hidden'));
  $('ov-kpis').replaceChildren(...SC.ovKpis.map((k) => {
    if (k.sum) {
      const v = sumEnt(D, k.sum), v4 = sumEnt(D, k.sum, 4);
      return kpiCard(`${k.label} ${lastQ()}`, withUnit(v, 'tỷ'), `${chgHtml(pctChg(v, v4), '%')} so với cùng kỳ`);
    }
    if (k.snapSum) {
      const sum = (f) => D.snapshot.reduce((a, s) => a + (s[f] || 0), 0);
      return kpiCard(`${k.label} ${lastQ()}`, withUnit(sum(k.snapSum), 'tỷ'), `${chgHtml(pctChg(sum(k.snapSum), sum(k.prev)), '%')} so với cùng kỳ`);
    }
    const n = k.tb, u = unitOf(n), v = last(n, 'TB'), v4 = last(n, 'TB', 4);
    const d = v4 == null || v == null ? null : u === '%' ? v - v4 : pctChg(v, v4);
    return kpiCard(k.label || `${short(n)} ${SC.refLabel === 'TB ngành' ? 'trung bình ngành' : 'trung vị ngành'}`, fmt(v, u),
      `${chgHtml(d, u === '%' ? 'pp' : '%', lb.has(n))} so với cùng kỳ`);
  }));

  const sel = $('rank-metric');
  const rl = SC.rankList.filter((n) => D.series[n] && visibleInd(n));
  sel.replaceChildren(...rl.map((n) => el('option', { value: n }, short(n))));
  if (!rl.includes(st.rank)) st.rank = rl[0];
  sel.value = st.rank; sel.onchange = () => { st.rank = sel.value; renderRank(); };
  renderRank();

  const oc = SC.ovChart;
  if (oc) {
  const n = Math.min(oc.n || 12, D.quarters.length), Q = D.quarters.slice(-n);
  const tr = trim(Q.map(qLabel), [Q.map((_, i) => sumEnt(D, oc.name, n - 1 - i))]);
  $('ovc-title').textContent = oc.title; $('ovc-sub').textContent = oc.sub;
  draw('ovc-chart', {
    type: 'bar', data: { labels: tr.labels, datasets: [barDs(oc.title, tr.sets[0], C.s[0])] },
    options: { scales: { x: xCat, y: axisOpts('tỷ') }, plugins: { tooltip: { callbacks: { label: (c) => ` ${fmt(c.parsed.y, 'tỷ')} tỷ` } } } },
  }, seriesTable(tr.labels, [{ label: 'Tỷ đồng', data: tr.sets[0] }], 'tỷ'));
  }

  if (SC.overviewExtras) { SC.overviewExtras($('ov-extras'), D); applyHidden($('ov-extras'), 'Tổng quan'); }

  $('ov-table-title').textContent = `Bảng chỉ số ${D.entities.length} ${SC.ent}`;
  const segs = [...new Set(D.entities.map((b) => b.segment).filter(Boolean))];
  $('seg-row').classList.toggle('hidden', !segs.length);
  if (!['Tất cả', ...segs].includes(st.seg)) st.seg = 'Tất cả';
  $('seg-filter').replaceChildren(...['Tất cả', ...segs].map((s) => el('button', { 'data-v': s }, s)));
  segControl($('seg-filter'), st.seg, (v) => { st.seg = v; renderOvTable(); });
  renderOvTable();
}

function renderRank() {
  const n = st.rank, unit = unitOf(n), lb = LB().has(n);
  const rows = D.entities.map((b) => ({ code: b.code, v: last(n, b.code) })).filter((r) => r.v != null).sort((a, b) => (lb ? a.v - b.v : b.v - a.v));
  const tb = last(n, 'TB');
  $('rank-sub').textContent = `${lastQ()} · ${lb ? 'thấp hơn là tốt hơn, xếp từ tốt nhất' : 'xếp từ cao xuống thấp'}`;
  draw('rank-chart', {
    type: 'bar', data: { labels: rows.map((r) => r.code), datasets: [{ ...barDs(short(n), rows.map((r) => r.v), C.s[0]), maxBarThickness: 18 }] },
    options: {
      indexAxis: 'y', layout: { padding: { top: 18 } }, scales: { y: yCat, x: axisOpts(unit) },
      plugins: { tooltip: { callbacks: { label: (c) => ` ${fmt(c.parsed.x, unit)}   ${short(n)}` } } },
      onClick: (_, els) => { if (els.length) openEnt(rows[els[0].index].code); },
    },
  });
}

function renderOvTable() {
  const cols = [{ k: 'code', h: 'Mã', l: true }, ...(D.entities.some((e) => e.segment) ? [{ k: 'seg', h: 'Nhóm', l: true }] : []), ...SC.cols];
  const snap = Object.fromEntries((D.snapshot || []).map((s) => [s.code, s]));
  const rows = D.entities.map((e) => {
    const r = { code: e.code, seg: e.segment };
    cols.forEach((c) => {
      if (c.get) r[c.k] = c.get(e.code, D);
      else if (c.snap) r[c.k] = (snap[e.code] || {})[c.snap] ?? null;
      else if (c.k !== 'code' && c.k !== 'seg') r[c.k] = last(c.k, e.code);
    });
    return r;
  }).filter((r) => st.seg === 'Tất cả' || r.seg === st.seg);
  const k = st.sortKey, dir = st.sortDir;
  rows.sort((a, b) => (typeof a[k] === 'string' ? a[k].localeCompare(b[k]) : ((a[k] ?? -1e18) - (b[k] ?? -1e18))) * dir);
  const thead = el('thead'), tr = el('tr');
  cols.forEach((c) => {
    const th = el('th', { class: 'sortable' + (c.l ? ' l' : '') }, c.h + (k === c.k ? (dir < 0 ? ' ▼' : ' ▲') : ''));
    th.onclick = () => { if (st.sortKey === c.k) st.sortDir *= -1; else { st.sortKey = c.k; st.sortDir = c.l ? 1 : -1; } renderOvTable(); };
    tr.appendChild(th);
  });
  thead.appendChild(tr);
  const tb = el('tbody');
  rows.forEach((r) => {
    const row = el('tr'); row.onclick = () => openEnt(r.code);
    cols.forEach((c) => {
      const td = el('td', { class: (c.l ? 'l' : '') + (c.k === 'code' ? ' code' : '') });
      const u = c.u || (c.snap || c.get || c.l ? null : unitOf(c.k));
      if (u === 'chg') td.innerHTML = chgHtml(r[c.k], '%');
      else if (c.k === 'seg') { if (r.seg) td.appendChild(el('span', { class: 'tag' }, r.seg)); }
      else if (u === 'n') td.textContent = r[c.k] == null ? '–' : (r[c.k] > 0 ? '+' : '') + r[c.k];
      else td.textContent = u ? fmt(r[c.k], u) : (r[c.k] ?? '–');
      row.appendChild(td);
    });
    tb.appendChild(row);
  });
  $('ov-table').replaceChildren(thead, tb);
}

/* ================= CHI TIẾT ================= */
function openEnt(code) { st.ent = code; navigate(path('chi-tiet', `?ma=${code}`)); }

function renderDetail() {
  const b = ent(st.ent), code = b.code, lb = LB();
  $('ent-chips').replaceChildren(...D.entities.map((x) => {
    const c = el('button', { class: 'chip', 'aria-pressed': String(x.code === code) }, x.code);
    c.onclick = () => { st.ent = x.code; setUrl(path('chi-tiet', `?ma=${x.code}`)); renderDetail(); };
    return c;
  }));
  segControl($('freq-seg'), st.freq, (v) => { st.freq = v; renderDetail(); });
  segControl($('range-seg'), st.range, (v) => { st.range = +v; renderDetail(); });
  $('ent-name').textContent = `${b.code} · ${b.name}`;

  $('ent-kpis').classList.toggle('hidden', !show('Chi tiết', 'Ô số liệu'));
  $('ent-kpis').replaceChildren(...SC.kpis.filter((n) => D.series[n]).map((n) => {
    const u = unitOf(n), v = last(n, code), v4 = last(n, code, 4), tb = last(n, 'TB');
    const chg = u === '%' ? chgHtml(v4 == null || v == null ? null : v - v4, 'pp', lb.has(n)) : chgHtml(pctChg(v, v4), '%', lb.has(n));
    const lbl = (SC.kpiLabels || {})[n] || short(n);
    return kpiCard(u === 'tỷ' ? `${lbl} ${lastQ()}` : lbl, withUnit(v, u), `YoY ${chg}`);
  }));

  const cats = visibleCats();
  if (!cats.some((c) => c.name === st.cat)) st.cat = cats[0]?.name;
  $('cat-chips').replaceChildren(...cats.map((c) => {
    const x = el('button', { class: 'chip', 'aria-pressed': String(c.name === st.cat) }, c.name);
    x.onclick = () => { st.cat = c.name; renderDetail(); }; return x;
  }));

  dropCharts('bc-');
  const grid = $('ent-charts'); grid.replaceChildren();
  const combos = SC.combos || [], comboLines = new Set(combos.map((c) => c.line));
  (cats.find((c) => c.name === st.cat) || { items: [] }).items.forEach((n, i) => {
    const id = 'bc-' + i, unit = unitOf(n);
    const cb = combos.find((c) => c.bar === n);
    if (comboLines.has(n) && combos.some((c) => c.line === n && D.series[c.bar] && visibleInd(c.bar))) return; // đã vẽ chung với cột
    if (cb && D.series[cb.line]) { drawCombo(grid, id, code, cb); return; }
    const v = view(n, code, st.freq, st.range), t = view(n, 'TB', st.freq, st.range);
    const tr = trim(v.labels, [v.values, t.values]);
    if (tr.sets[0].every((x) => x == null)) return;
    const isLine = unit !== 'tỷ';
    const sub = ({ 'tỷ': 'tỷ đồng', 'đ': 'đồng', x: 'lần' }[unit] || 'tỷ lệ') + (v.yearly && st.freq === 'Q' ? ' · số liệu theo năm' : '') + (lb.has(n) ? ' · thấp hơn là tốt hơn' : '');
    chartCard(grid, id, short(n), sub, legendItem(C.s[0], code, isLine ? 'line' : 'box'));
    const main = isLine ? lineDs(code, tr.sets[0], C.s[0]) : barDs(code, tr.sets[0], C.s[0]);
    draw(id, {
      type: isLine ? 'line' : 'bar', data: { labels: tr.labels, datasets: [main] },
      options: { interaction: { mode: 'index', intersect: false }, scales: { x: xCat, y: axisOpts(unit) }, plugins: { tooltip: { callbacks: { label: tipLabel(unit) } } } },
    }, seriesTable(tr.labels, [main], unit));
  });

  dropCharts('dx-'); const ex = $('dt-extras'); ex.replaceChildren();
  if (SC.detailExtras) { SC.detailExtras(ex, code, D); applyHidden(ex, 'Chi tiết'); }
}

/* ================= SO SÁNH ================= */
function renderCompare() {
  $('cmp-h').textContent = `So sánh ${SC.ent}`;
  $('cmp-chips').replaceChildren(...D.entities.map((x) => {
    const on = st.cmp.includes(x.code);
    const c = el('button', { class: 'chip', 'aria-pressed': String(on) });
    if (on) { const d = el('span', { class: 'dot' }); d.style.background = C.s[st.cmpColor[x.code]]; c.appendChild(d); }
    c.appendChild(document.createTextNode(x.code));
    c.onclick = () => {
      const i = st.cmp.indexOf(x.code);
      if (i >= 0) { st.cmp.splice(i, 1); delete st.cmpColor[x.code]; }
      else {
        if (st.cmp.length >= 3) { const out = st.cmp.shift(); delete st.cmpColor[out]; }
        const used = new Set(Object.values(st.cmpColor));
        st.cmpColor[x.code] = [0, 1, 2].find((k) => !used.has(k)); st.cmp.push(x.code);
      }
      renderCompare();
    };
    return c;
  }));
  $('card-cmp').classList.toggle('hidden', !show('So sánh', 'Biểu đồ so sánh'));
  $('cmp-table-block').classList.toggle('hidden', !show('So sánh', 'Bảng chỉ số kỳ gần nhất'));
  const cats = visibleCats();
  if (!cats.some((c) => c.items.includes(st.cmpMetric))) st.cmpMetric = cats[0]?.items.find((n) => D.series[n]);
  const sel = $('cmp-metric'); sel.replaceChildren();
  for (const c of cats) {
    const g = el('optgroup', { label: c.name });
    c.items.filter((n) => D.series[n]).forEach((n) => { const o = el('option', { value: n }, short(n)); if (n === st.cmpMetric) o.selected = true; g.appendChild(o); });
    if (g.children.length) sel.appendChild(g);
  }
  sel.onchange = () => { st.cmpMetric = sel.value; renderCompare(); };
  segControl($('cmp-range'), st.cmpRange, (v) => { st.cmpRange = +v; renderCompare(); });

  const n = st.cmpMetric, unit = unitOf(n);
  $('cmp-title').textContent = short(n);
  $('cmp-sub').textContent = (unit === '%' ? 'Tỷ lệ theo quý' : unit === 'x' ? 'Số lần, theo quý' : 'Tỷ đồng theo quý') + (LB().has(n) ? ' · thấp hơn là tốt hơn' : '');
  const t = view(n, 'TB', 'Q', st.cmpRange);
  const tr = trim(t.labels, [...st.cmp.map((code) => view(n, code, 'Q', st.cmpRange).values), t.values]);
  const sets = st.cmp.map((code, i) => lineDs(code, tr.sets[i], C.s[st.cmpColor[code]]));
  $('cmp-legend').innerHTML = st.cmp.map((c) => legendItem(C.s[st.cmpColor[c]], c)).join('');
  draw('cmp-chart', {
    type: 'line', data: { labels: tr.labels, datasets: sets },
    options: { interaction: { mode: 'index', intersect: false }, scales: { x: xCat, y: axisOpts(unit) }, plugins: { tooltip: { callbacks: { label: tipLabel(unit) } } } },
  }, seriesTable(tr.labels, sets, unit));

  const cols = [...st.cmp], thead = el('thead'), trh = el('tr');
  trh.appendChild(el('th', { class: 'l' }, `Chỉ số (${lastQ()})`));
  cols.forEach((c) => trh.appendChild(el('th', {}, c === 'TB' ? SC.refLabel : c)));
  thead.appendChild(trh);
  const tb = el('tbody');
  SC.cmpKeys.filter((k) => D.series[k] && visibleInd(k)).forEach((k) => {
    const row = el('tr'); row.style.cursor = 'pointer';
    row.onclick = () => { st.cmpMetric = k; renderCompare(); window.scrollTo({ top: 0, behavior: 'smooth' }); };
    row.appendChild(el('td', { class: 'l' }, short(k) + (LB().has(k) ? ' ↓' : '')));
    cols.forEach((c) => row.appendChild(el('td', {}, fmt(last(k, c), unitOf(k)))));
    tb.appendChild(row);
  });
  $('cmp-table').replaceChildren(thead, tb);
}

// Biểu đồ kết hợp: cột (tỷ đồng, trục trái) + đường tỷ lệ (%, trục phải)
function drawCombo(grid, id, code, cb) {
  const ub = unitOf(cb.bar), ul = unitOf(cb.line);
  const b = view(cb.bar, code, st.freq, st.range), l = view(cb.line, code, st.freq, st.range);
  const tr = trim(b.labels, [b.values, l.values]);
  if (tr.sets[0].every((x) => x == null) && tr.sets[1].every((x) => x == null)) return;
  const nb = cb.barLabel || short(cb.bar), nl = cb.lineLabel || short(cb.line);
  chartCard(grid, id, cb.title, `cột: ${nb} (tỷ đồng, trục trái) · đường: ${nl} (%, trục phải)`,
    legendItem(C.s[0], nb, 'box') + legendItem(C.s[2], nl, 'line'));
  const bar = { ...barDs(nb, tr.sets[0], C.s[0]), yAxisID: 'y', order: 1 };
  const line = { ...lineDs(nl, tr.sets[1], C.s[2]), yAxisID: 'y1', order: 0 };
  draw(id, {
    type: 'bar', data: { labels: tr.labels, datasets: [bar, { ...line, type: 'line' }] },
    options: {
      interaction: { mode: 'index', intersect: false },
      scales: { x: xCat, y: axisOpts(ub), y1: { ...axisOpts(ul), position: 'right', grid: { drawOnChartArea: false } } },
      plugins: { tooltip: { callbacks: { label: (c) => tipLabel(c.dataset.yAxisID === 'y1' ? ul : ub)(c) } } },
    },
  }, { head: ['Kỳ', nb + ' (tỷ)', nl], rows: tr.labels.map((x, i) => [x, fmt(tr.sets[0][i], ub), fmt(tr.sets[1][i], ul)]) });
}
