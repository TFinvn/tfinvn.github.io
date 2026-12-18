// Mục "Cập nhật BCTC": thả file *_BCTC_*.xlsx tải từ Vietcap -> tính lại trên trình duyệt (Pyodide + công thức file Excel)
// -> xem trước -> đẩy tất cả file dữ liệu lên GitHub trong 1 lần commit.
import { $, el } from './lib/dom.js?v=202612180941';

const ENGINE = ['xleval.py', 'xlcalc.py', 'dlc_calc.py', 'yearly.py', 'vietcap_fill.py', 'production.py', 'update.py', 'realestate.py', 'fin.py', 'admin_api.py'];
const DATA = ['data/engine/production_model.json', 'data/engine/bank_model.json', 'data/engine/securities_model.json',
  'data/sectors/production_charts.json', 'data/sectors/production.json', 'data/sectors/realestate_bctc.json', 'data/sectors/realestate.json',
  'data/sectors/bank_charts.json', 'data/sectors/bank.json', 'data/sectors/securities_charts.json', 'data/sectors/securities.json'];
// Bộ chạy Python trên trình duyệt (Pyodide, bản cố định)
const PYODIDE = 'https://cdn.jsdelivr.net/npm/pyodide@314.0.8/';
const SECTOR = { bank: 'Ngân hàng', securities: 'Chứng khoán', production: 'Sản xuất', realestate: 'Bất động sản' };

let ctx = null; // { api, toast, ghFetch }
let FILES = []; // [{ file, code, vc, sector?, name? }]
let RESULT = null; // { files: {path: text}, report: [...] }
let PY = null;

const codeOf = (name) => (name.match(/^([A-Za-z0-9]{3})(?=[_\s.-])/) || [])[1]?.toUpperCase() || null;

function readXlsx(file) {
  return file.arrayBuffer().then((buf) => {
    const wb = window.XLSX.read(buf, { type: 'array', cellText: false, cellHTML: false, cellFormula: false, cellStyles: false });
    const vc = {};
    for (const n of wb.SheetNames) {
      const ws = wb.Sheets[n];
      if (!ws['!ref']) { vc[n] = []; continue; }
      for (const k of Object.keys(ws)) if (k[0] !== '!' && ws[k].t === 'e') delete ws[k]; // ô lỗi (#DIV/0!…) -> trống
      const rg = window.XLSX.utils.decode_range(ws['!ref']);
      const rows = window.XLSX.utils.sheet_to_json(ws, { header: 1, raw: true, defval: null, blankrows: true });
      vc[n] = Array.from({ length: rg.s.r }, () => []).concat(rows.map((r) => Array(rg.s.c).fill(null).concat(r)));
    }
    return vc;
  });
}
const isBctc = (vc) => vc['Balance Sheet'] && vc['Income Statement'];

/* KPI riêng (số cửa hàng, doanh thu theo mảng…) — giống scripts/kpi_build.py.
   Đọc sheet 'Data' / 'Số liệu…' (nếu có). Kiểu A: hàng 1 năm (ô gộp), hàng 2 tháng/quý. Kiểu B: hàng 1 = kỳ 'Q1/2018', 'T1/2024' hoặc năm.
   Cột A = tên chỉ tiêu; dòng chỉ có tên = tiêu đề nhóm ('Nhóm · Chỉ tiêu'); dòng trống = hết nhóm. */
const num = (x) => (typeof x === 'number' && isFinite(x) ? x : null);
const tok = (x) => (num(x) != null ? String(Math.trunc(x)) : x != null ? String(x).trim() : '');
const PER = /^([QqTt])(\d{1,2})[/ ](\d{4})$/;
const isYr = (v) => num(v) != null && Number.isInteger(v) && v > 1990 && v < 2100;
// (r0, r1) là đầu khối? -> { cols: [[cột, kỳ]], n: số hàng tiêu đề }
function hdr(r0, r1) {
  if (!r0) return null; r1 = r1 || [];
  if (r0.slice(1).some((v) => PER.test(tok(v)))) {
    const cols = []; r0.forEach((v, j) => { if (!j) return; const m = tok(v).match(PER); if (m) cols.push([j, `${m[1].toUpperCase()}${+m[2]}/${m[3]}`]); });
    return { cols, n: 1 };
  }
  const nums = r0.slice(1).filter((v) => num(v) != null);
  if (!nums.length || !nums.every(isYr) || r0.slice(1).some((v) => typeof v === 'string' && v.trim())) return null;
  const toks = r1.slice(1).filter((v) => v != null && tok(v)).map(tok);
  const okA = toks.length >= 2 && toks.every((t) => /^([Qq]\d|[Tt]?\d{1,2})$/.test(t) && !(/^\d+$/.test(t) && !(+t >= 1 && +t <= 12)))
    && r1.slice(1).every((v) => num(v) == null || Number.isInteger(v));
  if (okA) {
    const cols = []; let y = null;
    for (let j = 1; j < Math.max(r0.length, r1.length); j++) {
      if (num(r0[j]) != null) y = Math.trunc(r0[j]);
      const mv = r1[j]; if (y == null || mv == null) continue;
      const t = tok(mv), q = t.match(/^[Qq](\d)$/), m = t.match(/^[Tt]?(\d{1,2})$/);
      if (q) cols.push([j, `Q${q[1]}/${y}`]); else if (m) cols.push([j, `T${+m[1]}/${y}`]);
    }
    if (cols.length) return { cols, n: 2 };
  }
  const yrs = []; r0.forEach((v, j) => { if (j && isYr(v)) yrs.push([j, String(v)]); });
  return yrs.length >= 2 && yrs.every((x, k) => !k || +x[1] === +yrs[k - 1][1] + 1) ? { cols: yrs, n: 1 } : null;
}
function parseRows(rows) {
  const periods = [], cells = {}; let cols = null, sec = null, i = 0;
  while (i < rows.length) {
    const r = rows[i] || [], h = hdr(r, rows[i + 1]);
    if (h) {
      cols = h.cols; cols.forEach(([, p]) => { if (!periods.includes(p)) periods.push(p); });
      sec = typeof r[0] === 'string' && r[0].trim() ? r[0].trim() : null; i += h.n; continue;
    }
    i++;
    if (!cols) continue;
    const lab = r[0] != null ? String(r[0]).trim() : '';
    const vals = cols.map(([j, p]) => [p, num(r[j])]);
    if (!lab) { if (vals.every(([, v]) => v == null)) sec = null; continue; }
    if (vals.every(([, v]) => v == null) && !r.slice(1).some((x) => x != null && x !== '')) { sec = lab; continue; } // dòng có ghi đơn vị vẫn là dòng số liệu dù chưa có số
    const key = sec ? `${sec} · ${lab}` : lab;
    if (!(key in cells)) cells[key] = Object.fromEntries(vals);
  }
  if (!periods.length) return null;
  const kind = /^\d+$/.test(periods[0]) ? 'Y' : periods[0][0] === 'T' ? 'M' : 'Q';
  const out = Object.fromEntries(Object.entries(cells).map(([k, d]) => [k, periods.map((p) => (d[p] == null ? null : +d[p].toPrecision(6)))]));
  let last = -1; periods.forEach((_, i) => { if (Object.values(out).some((a) => a[i] != null && a[i] !== 0)) last = i; });
  if (last < 0) return null;
  return { kind, periods: periods.slice(0, last + 1), rows: Object.fromEntries(Object.entries(out).map(([k, a]) => [k, a.slice(0, last + 1)])) };
}
function parseKpi(vc) {
  const all = Object.keys(vc), low = (n) => n.trim().toLowerCase();
  // ưu tiên sheet 'Theo tháng' / 'Theo quý'; rồi 'Data' / 'Số liệu…'; không có thì sheet đầu + sheet tên có 'năm'
  let pick = all.filter((n) => ['theo tháng', 'theo quý'].includes(low(n)));
  if (!pick.length) pick = all.filter((n) => low(n) === 'data' || low(n).startsWith('số liệu'));
  if (!pick.length) pick = all.filter((n, i) => !i || low(n).includes('năm'));
  const by = {};
  for (const n of pick) { const r = parseRows(vc[n] || []); if (r && !by[r.kind]) by[r.kind] = r; }
  const K = {};
  if (by.Q && by.M) { K.periods = by.Q.periods; K.rows = by.Q.rows; K.periodsM = by.M.periods; K.rowsM = by.M.rows; } // có cả tháng lẫn quý
  else if (by.Q || by.M) { const r = by.Q || by.M; K.periods = r.periods; K.rows = r.rows; }
  if (by.Y) { K.periodsY = by.Y.periods; K.rowsY = by.Y.rows; }
  if (!K.periods && !K.periodsY) return null;
  const P = K.periodsM || K.periods || K.periodsY, R = K.rows || K.rowsY;
  return { ...K, asOf: P[P.length - 1], n: Object.keys(R).length, np: (K.periods || K.periodsY).length };
}

function render() {
  const box = $('bc-list'); box.replaceChildren();
  if (!FILES.length) { box.appendChild(el('p', { class: 'note' }, 'Chưa có file nào.')); }
  const rep = Object.fromEntries((RESULT?.report || []).map((r) => [r.code, r]));
  const t = el('table', { class: 'bc-tbl' });
  if (FILES.length) {
    const h = el('tr'); ['Mã', 'File', 'Ngành', 'Kết quả', ''].forEach((x) => h.appendChild(el('th', {}, x))); t.appendChild(h);
  }
  FILES.forEach((f, i) => {
    const r = rep[f.code], tr = el('tr');
    tr.appendChild(el('td', { class: 'b' }, f.code || '?'));
    tr.appendChild(el('td', { class: 'muted' }, f.file.name));
    const tdS = el('td');
    if (f.kpi) {
      tdS.textContent = 'KPI riêng';
      tr.appendChild(tdS);
      tr.appendChild(el('td', {}, `${f.kpi.n} chỉ tiêu · ${f.kpi.np} kỳ · đến ${f.kpi.asOf}${f.kpi.periodsY ? ` · có số năm (${f.kpi.periodsY.length} năm)` : ''}`));
      const x = el('button', { class: 'mini', type: 'button' }, 'Bỏ'); x.onclick = () => { FILES.splice(i, 1); RESULT = null; render(); };
      tr.appendChild(el('td', {}, '')).appendChild(x); t.appendChild(tr); return;
    }
    if (r?.status === 'new' || f.needInfo) {
      f.needInfo = true;
      const sel = el('select', {}); [['', '— chọn ngành —'], ['bank', 'Ngân hàng'], ['securities', 'Chứng khoán'], ['production', 'Sản xuất'], ['realestate', 'Bất động sản']].forEach(([v, n]) => {
        const o = el('option', { value: v }, n); if (v === (f.sector || '')) o.selected = true; sel.appendChild(o);
      });
      sel.onchange = () => { f.sector = sel.value || null; };
      const nm = el('input', { placeholder: 'Tên đầy đủ công ty (theo CafeF)', value: f.name || '' }); nm.oninput = () => { f.name = nm.value.trim(); };
      tdS.append(sel, nm);
    } else tdS.textContent = r?.sector ? SECTOR[r.sector] : '';
    tr.appendChild(tdS);
    const tdR = el('td');
    if (f.err) { tdR.className = 'bad'; tdR.textContent = f.err; }
    else if (r?.status === 'ok') tdR.textContent = `${r.lastQuarter} · ${r.changed ? r.changed + ' ô số liệu thay đổi' : 'không đổi'}${r.new ? ' · mã mới' : ''}`;
    else if (r?.status === 'error') { tdR.className = 'bad'; tdR.textContent = r.msg; }
    else if (r?.status === 'new') { tdR.className = 'warn'; tdR.textContent = r.msg; }
    tr.appendChild(tdR);
    const x = el('button', { class: 'mini', type: 'button' }, 'Bỏ'); x.onclick = () => { FILES.splice(i, 1); RESULT = null; render(); };
    tr.appendChild(el('td', {}, '')).appendChild(x);
    t.appendChild(tr);
  });
  if (FILES.length) box.appendChild(t);
  const nB = FILES.filter((f) => !f.err && f.vc).length, nK = FILES.filter((f) => !f.err && f.kpi).length;
  $('bc-calc').disabled = !nB;
  const okN = (RESULT?.report || []).filter((r) => r.status === 'ok').length;
  $('bc-push').disabled = !((RESULT && okN && Object.keys(RESULT.files).length) || (nK && !nB));
  $('bc-msg').textContent = RESULT ? `${okN} mã đã tính xong · ${Object.keys(RESULT.files).length} file dữ liệu sẽ cập nhật${nK ? ` · ${nK} file KPI riêng` : ''}`
    : (nK && !nB ? `${nK} file KPI riêng — bấm Cập nhật lên web` : '');
  renderCheck();
}

// ngày trong tên file Vietcap (MÃ_BCTC_8_12_2026.xlsx) — cùng 1 mã thì giữ file mới nhất
const dateOf = (name) => { const m = name.match(/_(\d{1,2})_(\d{1,2})_(\d{4})\.xlsx$/i); return m ? +m[3] * 10000 + +m[2] * 100 + +m[1] : 0; };

// mở file .zip (nhiều file BCTC) thành danh sách file .xlsx
async function unzip(file) {
  const z = window.XLSX.CFB.read(new Uint8Array(await file.arrayBuffer()), { type: 'array' });
  const out = [];
  z.FullPaths.forEach((p, i) => {
    const e = z.FileIndex[i], name = p.split('/').pop();
    if (e && e.type === 2 && e.content && /\.xlsx$/i.test(name) && !name.startsWith('~$')) out.push(new File([e.content], name));
  });
  return out;
}

async function addFiles(list) {
  RESULT = null;
  const all = [];
  for (const file of list) {
    if (/\.zip$/i.test(file.name)) {
      $('bc-msg').textContent = 'Đang mở file zip…';
      try { all.push(...await unzip(file)); } catch (e) { ctx.toast('Không mở được ' + file.name + ': ' + e.message); }
    } else if (/\.xlsx$/i.test(file.name)) all.push(file);
  }
  all.sort((a, b) => dateOf(a.name) - dateOf(b.name));
  let i = 0;
  for (const file of all) {
    if (++i % 10 === 0) { $('bc-msg').textContent = `Đang đọc file ${i}/${all.length}…`; await new Promise((r) => setTimeout(r, 0)); }
    const code = codeOf(file.name);
    const f = { file, code };
    try {
      const vc = await readXlsx(file);
      if (isBctc(vc)) f.vc = vc;
      else if ((f.kpi = parseKpi(vc))) { /* file KPI riêng */ }
      else f.err = 'Không phải file BCTC Vietcap, cũng không phải file KPI riêng (sheet Data: hàng 1 năm, hàng 2 tháng/quý)';
      if (!code) f.err = 'Không đọc được mã từ tên file (cần bắt đầu bằng mã, ví dụ MWG_….xlsx)';
    } catch (e) { f.err = e.message; }
    FILES = FILES.filter((x) => !(x.code === code && !!x.kpi === !!f.kpi)); FILES.push(f);
  }
  FILES.sort((a, b) => (a.code || '').localeCompare(b.code || ''));
  $('bc-msg').textContent = '';
  render();
}

async function loadEngine(status) {
  if (PY) return PY;
  status('Đang tải bộ tính (lần đầu khoảng 10–20 giây)…');
  if (!window.loadPyodide) await new Promise((ok, no) => { const s = document.createElement('script'); s.src = PYODIDE + 'pyodide.js'; s.onload = ok; s.onerror = () => no(new Error('Không tải được bộ tính — kiểm tra mạng rồi thử lại')); document.head.appendChild(s); });
  const py = await window.loadPyodide({ indexURL: PYODIDE });
  for (const f of ENGINE) py.FS.writeFile(f, await (await fetch(`scripts/engine/${f}?v=${window.TFIN_VERSION || ''}`, { cache: 'no-store' })).text());
  py.runPython('import sys; sys.path.insert(0, ".")');
  PY = py; return py;
}

// ── Kiểm tra số trước khi cập nhật lên web (Khoa 17/12) ─────────────────────────
// 1) mã vừa thả chưa có quý mới nhất của ngành; 2) số dư chính đổi bất thường so với quý trước (>±30%);
// 3) độ phủ quý mới nhất của từng ngành sau khi cập nhật (vd Q4/2026: 15/28 NH đã có số).
let OLD = null, CHECK = null;
const CHK_KEYS = { // số dư ổn định — biến động >30%/quý hiếm khi xảy ra nếu file đúng
  bank: ['VCSH thuộc về công ty mẹ'],
  securities: ['VCSH thuộc về cổ đông công ty mẹ'],
  realestate: ['Vốn chủ sở hữu', 'NỢ PHẢI TRẢ'],
  production: ['Tổng tài sản', 'VCSH'],
};
const SEC_NAME = { bank: 'Ngân hàng', securities: 'Chứng khoán', realestate: 'BĐS', production: 'Sản xuất' };
function checkResult(res, old) {
  const codes = new Set((res.report || []).filter((r) => r.status === 'ok').map((r) => r.code));
  const warn = [], cover = [];
  Object.keys(SEC_NAME).forEach((sec) => {
    const p = `data/sectors/${sec}.json`, txt = res.files[p] || old[p]; if (!txt) return;
    const D = JSON.parse(txt), Q = D.quarters, n = Q.length - 1, ents = D.entities.map((e) => e.code);
    const anyS = (k) => D.series[k] || {};
    const lastOf = (c) => { let j = -1; CHK_KEYS[sec].forEach((k) => { const a = anyS(k)[c] || []; for (let i = a.length - 1; i > j; i--) if (a[i] != null) { j = i; break; } }); return j; };
    const have = ents.filter((c) => lastOf(c) === n);
    cover.push({ sec, q: Q[n], have: have.length, total: ents.length, missing: ents.filter((c) => lastOf(c) !== n) });
    if (!res.files[p]) return;
    const OD = old[p] ? JSON.parse(old[p]) : null;
    ents.filter((c) => codes.has(c)).forEach((c) => {
      const j = lastOf(c);
      /* mã chưa có quý mới nhất: không cảnh báo từng mã (mùa báo cáo sẽ ra hàng trăm dòng) — đã gộp ở dòng độ phủ mỗi ngành */
      if (j < 1) return;
      CHK_KEYS[sec].forEach((k) => { const a = anyS(k)[c] || [], v = a[j], u = a[j - 1];
        if (v == null || u == null || Math.abs(u) < 1) return;
        const g = v / u - 1; if (Math.abs(g) > 0.3) warn.push({ lv: 'warn', code: c, msg: `${k}: ${Q[j - 1].replace(' ', '/')} ${Math.round(u).toLocaleString('vi-VN')} → ${Q[j].replace(' ', '/')} ${Math.round(v).toLocaleString('vi-VN')} tỷ (${g > 0 ? '+' : ''}${(g * 100).toFixed(0)}% so với quý trước) — biến động lớn, xem lại nếu không có lý do (tăng vốn, sáp nhập…)` }); });
      // số quý cũ bị đổi so với bản đang chạy trên web (Vietcap sửa số / file lỗi)
      if (OD) CHK_KEYS[sec].forEach((k) => { const a = anyS(k)[c] || [], b = ((OD.series[k] || {})[c]) || [];
        OD.quarters.forEach((q, i) => { const jn = Q.indexOf(q); if (jn < 0 || jn >= n) return; const v = a[jn], u = b[i];
          if (v != null && u != null && Math.abs(u) >= 1 && Math.abs(v / u - 1) > 0.1) warn.push({ lv: 'bad', code: c, msg: `${k} ${q.replace(' ', '/')} đổi từ ${Math.round(u).toLocaleString('vi-VN')} thành ${Math.round(v).toLocaleString('vi-VN')} tỷ so với số đang có trên web — kiểm tra lại file` }); }); });
    });
  });
  return { warn, cover };
}
function renderCheck() {
  let box = $('bc-check');
  if (!box) { box = el('div', { id: 'bc-check' }); $('bc-list').after(box); }
  box.replaceChildren();
  if (!CHECK || !RESULT) return;
  const { warn, cover } = CHECK;
  const h = el('div', { class: 'note', style: 'margin:10px 0 4px;font-weight:600;color:var(--text-primary)' }, warn.length ? `Kiểm tra trước khi cập nhật: ${warn.length} điểm cần xem` : 'Kiểm tra trước khi cập nhật: không thấy gì bất thường ✓');
  box.appendChild(h);
  warn.forEach((w) => box.appendChild(el('div', { class: w.lv === 'bad' ? 'bad' : 'warn', style: 'font-size:13px;margin:2px 0' }, `• ${w.code} — ${w.msg}`)));
  cover.filter((c) => c.have < c.total).forEach((c) => box.appendChild(el('div', { class: 'muted', style: 'font-size:13px;margin:2px 0' },
    `${SEC_NAME[c.sec]} ${c.q.replace(' ', '/')}: ${c.have}/${c.total} mã đã có số${c.missing.length <= 12 ? ` · chưa có: ${c.missing.join(', ')}` : ''} — số toàn ngành quý này sẽ thiếu các mã chưa báo cáo`)));
}

async function calc() {
  const status = (m) => { $('bc-msg').textContent = m; };
  $('bc-calc').disabled = true; $('bc-push').disabled = true;
  try {
    const py = await loadEngine(status);
    status('Đang lấy dữ liệu hiện tại từ GitHub…');
    const data = {};
    await Promise.all(DATA.map(async (p) => { const g = await ctx.api.get(p); if (!g) throw new Error('Thiếu file ' + p); data[p] = g.text; }));
    status('Đang tính lại…');
    const jobs = FILES.filter((f) => !f.err && f.vc).map((f) => ({ code: f.code, vc: f.vc, sector: f.sector || null, name: f.name || null }));
    py.globals.set('JOBS', JSON.stringify(jobs)); py.globals.set('DATA', JSON.stringify(data));
    const out = py.runPython(`
import json, admin_api
_d = json.loads(DATA)
json.dumps(admin_api.run(json.loads(JOBS), lambda p: _d[p]), ensure_ascii=False)`);
    RESULT = JSON.parse(out); OLD = data;
    try { CHECK = checkResult(RESULT, OLD); } catch (e) { CHECK = null; console.error(e); }
    FILES.forEach((f) => { const r = RESULT.report.find((x) => x.code === f.code); if (r && r.status !== 'new') f.needInfo = false; });
  } catch (e) { RESULT = null; ctx.toast(e.message); console.error(e); }
  render();
}

// file KPI riêng -> data/kpi/<MÃ>.json (giữ phần biểu đồ đã dựng) + data/kpi/index.json
async function kpiFiles(list = FILES) {
  const K = list.filter((f) => !f.err && f.kpi); if (!K.length) return {};
  const out = {}, g = await ctx.api.get('data/kpi/index.json'), idx = g ? JSON.parse(g.text) : { codes: [] };
  for (const f of K) {
    const p = `data/kpi/${f.code}.json`, old = await ctx.api.get(p), o = old ? JSON.parse(old.text) : {};
    const { n, np, ...data } = f.kpi;
    out[p] = JSON.stringify({ code: f.code, ...data, charts: o.charts || [] });
    if (!idx.codes.includes(f.code)) { idx.codes.push(f.code); idx.codes.sort(); }
    f.noCharts = !(o.charts || []).length;
  }
  out['data/kpi/index.json'] = JSON.stringify(idx);
  return out;
}

/* File KPI gốc (.xlsx) cất trong data/source/kpi/<MÃ>.xlsx + data/source/index.json để lần sau tải về điền tiếp.
   Mỗi mã giữ 1 bản mới nhất. */
const SRC = 'data/source/index.json';
const toB64 = async (file) => { const b = new Uint8Array(await file.arrayBuffer()); let x = ''; for (let i = 0; i < b.length; i += 0x8000) x += String.fromCharCode(...b.subarray(i, i + 0x8000)); return btoa(x); };
async function sourceFiles(list = FILES) {
  const K = list.filter((f) => !f.err && f.kpi); if (!K.length) return [];
  const g = await ctx.api.get(SRC), idx = g ? JSON.parse(g.text) : { files: [] }, now = new Date().toISOString().slice(0, 10), out = [];
  for (const f of K) {
    const path = `data/source/kpi/${f.code}.xlsx`;
    out.push({ path, b64: await toB64(f.file) });
    idx.files = idx.files.filter((x) => x.code !== f.code);
    idx.files.push({ code: f.code, kind: 'KPI riêng', path, name: f.file.name, updated: now, asOf: f.kpi.asOf });
  }
  idx.files.sort((a, b) => a.code.localeCompare(b.code));
  out.push({ path: SRC, text: JSON.stringify(idx, null, 1) });
  return out;
}
/* Thẻ "File KPI riêng" (Khoa 17/12): ô tải lên + nút Cập nhật lên web RIÊNG, tách khỏi phần BCTC Vietcap ở trên.
   File KPI không cần bộ tính — đọc file, lưu số + file gốc, xong. */
let KFILES = []; // [{ file, code, kpi?, err? }]
let SAVED = { files: [] };
async function addKpi(list) {
  for (const file of list) {
    if (!/\.xlsx$/i.test(file.name)) { KFILES.push({ file, code: codeOf(file.name), err: 'Chỉ nhận file .xlsx' }); continue; }
    const code = codeOf(file.name), f = { file, code };
    try {
      const vc = await readXlsx(file);
      if (isBctc(vc)) f.err = 'Đây là file BCTC Vietcap — thả ở ô "Cập nhật BCTC" phía trên';
      else if (!(f.kpi = parseKpi(vc))) f.err = 'Không đọc được số liệu — cần sheet Data: hàng 1 năm, hàng 2 tháng/quý, cột A tên chỉ tiêu';
      if (!code) f.err = 'Tên file phải bắt đầu bằng mã, ví dụ MWG_so_luong_cua_hang.xlsx';
    } catch (e) { f.err = e.message; }
    KFILES = KFILES.filter((x) => x.code !== code); KFILES.push(f);
  }
  KFILES.sort((a, b) => (a.code || '').localeCompare(b.code || ''));
  drawSaved();
}
async function pushKpi() {
  const ok = KFILES.filter((f) => !f.err && f.kpi); if (!ok.length) return;
  const btn = $('kp-push'), msg = $('kp-msg'); btn.disabled = true; msg.textContent = 'Đang đẩy lên GitHub…';
  try {
    const kf = await kpiFiles(ok), src = await sourceFiles(ok);
    await ctx.commitFiles(Object.keys(kf).map((p) => ({ path: p, text: kf[p] })).concat(src), `Thủy Trần Invest: cập nhật KPI ${ok.map((f) => f.code).join(', ')}`);
    const noCh = ok.filter((f) => f.noCharts).map((f) => f.code);
    ctx.toast(noCh.length ? `Đã lưu số liệu ${noCh.join(', ')} — mã này chưa có biểu đồ KPI, nhờ dựng biểu đồ để hiện lên web` : 'Đã cập nhật — web đổi số sau khoảng 1–3 phút');
    const done = ok.map((f) => f.code).join(', ');
    KFILES = []; await renderSaved(); $('kp-msg').textContent = `Đã cập nhật ${done} — web đổi số sau khoảng 1–3 phút.`;
  } catch (e) { ctx.toast(e.message); btn.disabled = false; msg.textContent = ''; }
}
export async function renderSaved() {
  const box = $('bc-saved'); if (!box) return;
  try { const g = await ctx.api.get(SRC); SAVED = g ? JSON.parse(g.text) : { files: [] }; } catch (e) { SAVED = { files: [] }; }
  drawSaved();
}
function drawSaved() {
  const box = $('bc-saved'); if (!box) return;
  const idx = SAVED;
  // ô tải lên riêng
  const inp = el('input', { type: 'file', accept: '.xlsx', multiple: '', hidden: '' });
  inp.onchange = () => { addKpi([...inp.files]); inp.value = ''; };
  const dz = el('div', { class: 'bc-drop kp-drop', tabindex: '0', role: 'button', 'aria-label': 'Tải lên file KPI riêng' });
  dz.append(el('b', {}, 'Tải lên file KPI riêng'), el('span', {}, 'kéo-thả hoặc bấm để chọn file .xlsx (MÃ_….xlsx) — file mới tự thay bản cũ cùng mã'), inp);
  dz.onclick = (e) => { if (e.target !== inp) inp.click(); };
  dz.addEventListener('dragover', (e) => { e.preventDefault(); dz.classList.add('over'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('over'));
  dz.addEventListener('drop', (e) => { e.preventDefault(); dz.classList.remove('over'); addKpi([...e.dataTransfer.files]); });
  // file chờ cập nhật
  const pend = el('div', {});
  if (KFILES.length) {
    const pt = el('table', { class: 'bc-tbl' }), ph = el('tr');
    ['Mã', 'File chờ cập nhật', 'Số liệu', ''].forEach((x) => ph.appendChild(el('th', {}, x))); pt.appendChild(ph);
    KFILES.forEach((f, i) => {
      const tr = el('tr'), old = idx.files.find((x) => x.code === f.code);
      tr.append(el('td', { class: 'b' }, f.code || '?'), el('td', { class: 'muted' }, f.file.name));
      tr.appendChild(f.err ? el('td', { class: 'bad' }, f.err)
        : el('td', {}, `${f.kpi.n} chỉ tiêu · đến ${f.kpi.asOf}${old ? ` (bản đang lưu: đến ${old.asOf || '?'})` : ' · mã mới'}`));
      const x = el('button', { class: 'mini', type: 'button' }, 'Bỏ'); x.onclick = () => { KFILES.splice(i, 1); drawSaved(); };
      tr.appendChild(el('td', {})).appendChild(x); pt.appendChild(tr);
    });
    pend.appendChild(pt);
  }
  const ok = KFILES.filter((f) => !f.err && f.kpi).length;
  const pushBtn = el('button', { class: 'btn', id: 'kp-push', type: 'button' }, ok ? `Cập nhật ${ok} file lên web` : 'Cập nhật lên web');
  pushBtn.disabled = !ok; pushBtn.onclick = pushKpi;
  const bar = el('div', { class: 'kp-bar' }); bar.append(el('span', { id: 'kp-msg', class: 'muted' }, ''), pushBtn);
  // bảng file đã lưu
  const t = el('table', { class: 'bc-tbl' }), h = el('tr');
  ['Mã', 'File', 'Số liệu đến', 'Cập nhật', ''].forEach((x) => h.appendChild(el('th', {}, x))); t.appendChild(h);
  idx.files.forEach((x) => {
    const tr = el('tr');
    tr.append(el('td', { class: 'b' }, x.code), el('td', { class: 'muted' }, x.name), el('td', {}, x.asOf || ''), el('td', {}, x.updated.split('-').reverse().join('/')));
    const a = el('a', { class: 'mini', href: `${x.path}?t=${Date.now()}`, download: x.name }, 'Tải về');
    tr.appendChild(el('td', {})).appendChild(a); t.appendChild(tr);
  });
  box.replaceChildren(el('h3', {}, 'File KPI riêng'),
    el('p', { class: 'note' }, 'Số liệu riêng từng mã (sản lượng, số cửa hàng…). Tải về bản đang lưu → điền thêm số trong sheet Data (giữ nguyên tên chỉ tiêu cột A) → tải lên lại ở ô dưới → bấm Cập nhật lên web. Không cần Tính lại.'),
    dz, pend, bar, el('h3', { style: 'margin-top:16px' }, 'File đã lưu'));
  box.appendChild(idx.files.length ? t : el('p', { class: 'note' }, 'Chưa có file nào được lưu.'));
}

async function push() {
  const files = { ...(RESULT?.files || {}) };
  const codes = (RESULT?.report || []).filter((r) => r.status === 'ok').map((r) => r.code);
  $('bc-push').disabled = true; $('bc-msg').textContent = 'Đang đẩy lên GitHub…';
  try {
    const kf = await kpiFiles(); Object.assign(files, kf);
    const src = await sourceFiles(); // file Excel gốc để lần sau tải về
    const kc = FILES.filter((f) => !f.err && f.kpi).map((f) => f.code), noCh = FILES.filter((f) => f.kpi && f.noCharts).map((f) => f.code);
    if (noCh.length) ctx.toast(`Đã lưu số liệu ${noCh.join(', ')} — mã này chưa có biểu đồ KPI, nhờ dựng biểu đồ để hiện lên web`);
    // B76: mã mới → thêm vào danh sách của nút "Tải BCTC TTI" (tools/vietcap-codes.js)
    try {
      const CF = 'tools/vietcap-codes.js', g = await ctx.api.get(CF);
      const cur = g ? JSON.parse((g.text.match(/=\s*(\[[^\]]*\])/) || [])[1] || '[]') : [];
      const add = codes.filter((c) => !cur.includes(c));
      if (add.length) files[CF] = '/* Danh sách mã cho nút "Tải BCTC TTI" — Admin tự cập nhật khi thêm mã mới. */\nwindow.__TTI_CODES = ' + JSON.stringify(cur.concat(add)) + ';\n';
    } catch (e) { /* không chặn việc cập nhật số */ }
    const paths = Object.keys(files);
    const label = [codes.length ? 'BCTC ' + codes.join(', ') : '', kc.length ? 'KPI ' + kc.join(', ') : ''].filter(Boolean).join(' · ');
    await ctx.commitFiles(paths.map((p) => ({ path: p, text: files[p] })).concat(src), `Thủy Trần Invest: cập nhật ${label}`);
    codes.push(...kc);
    ctx.toast('Đã cập nhật — web đổi số sau khoảng 1–3 phút');
    $('bc-msg').textContent = `Đã cập nhật ${codes.length} mã lên web.`;
    FILES = []; RESULT = null; render(); $('bc-msg').textContent = `Đã cập nhật ${codes.join(', ')} — web đổi số sau khoảng 1–3 phút.`;
    if (src.length) setTimeout(renderSaved, 1500);
  } catch (e) { ctx.toast(e.message); render(); }
}

export function initBctc(c) {
  ctx = c;
  const dz = $('bc-drop'), inp = $('bc-file');
  dz.onclick = () => inp.click();
  inp.onchange = () => { addFiles([...inp.files]); inp.value = ''; };
  dz.addEventListener('dragover', (e) => { e.preventDefault(); dz.classList.add('over'); });
  dz.addEventListener('dragleave', () => dz.classList.remove('over'));
  dz.addEventListener('drop', (e) => { e.preventDefault(); dz.classList.remove('over'); addFiles([...e.dataTransfer.files]); });
  $('bc-calc').onclick = calc; $('bc-push').onclick = push;
  render();
}
