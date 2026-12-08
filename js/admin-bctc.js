// Mục "Cập nhật BCTC": thả file *_BCTC_*.xlsx tải từ Vietcap -> tính lại trên trình duyệt (Pyodide + công thức file Excel)
// -> xem trước -> đẩy tất cả file dữ liệu lên GitHub trong 1 lần commit.
import { $, el } from './lib/dom.js?v=202612082208';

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
      const rg = window.XLSX.utils.decode_range(ws['!ref']);
      const rows = window.XLSX.utils.sheet_to_json(ws, { header: 1, raw: true, defval: null, blankrows: true });
      vc[n] = Array.from({ length: rg.s.r }, () => []).concat(rows.map((r) => Array(rg.s.c).fill(null).concat(r)));
    }
    if (!vc['Balance Sheet'] || !vc['Income Statement']) throw new Error('Không phải file BCTC xuất từ Vietcap (thiếu sheet Balance Sheet / Income Statement)');
    return vc;
  });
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
  $('bc-calc').disabled = !FILES.some((f) => !f.err);
  const okN = (RESULT?.report || []).filter((r) => r.status === 'ok').length;
  $('bc-push').disabled = !(RESULT && okN && Object.keys(RESULT.files).length);
  $('bc-msg').textContent = RESULT ? `${okN} mã đã tính xong · ${Object.keys(RESULT.files).length} file dữ liệu sẽ cập nhật` : '';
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
    FILES = FILES.filter((x) => x.code !== code); FILES.push(f);
    try { f.vc = await readXlsx(file); if (!code) f.err = 'Không đọc được mã từ tên file (cần dạng MÃ_BCTC_….xlsx)'; }
    catch (e) { f.err = e.message; }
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
    RESULT = JSON.parse(out);
    FILES.forEach((f) => { const r = RESULT.report.find((x) => x.code === f.code); if (r && r.status !== 'new') f.needInfo = false; });
  } catch (e) { RESULT = null; ctx.toast(e.message); console.error(e); }
  render();
}

async function push() {
  const paths = Object.keys(RESULT.files);
  const codes = RESULT.report.filter((r) => r.status === 'ok').map((r) => r.code);
  $('bc-push').disabled = true; $('bc-msg').textContent = 'Đang đẩy lên GitHub…';
  try {
    await ctx.commitFiles(paths.map((p) => ({ path: p, text: RESULT.files[p] })), `TFin: cập nhật BCTC ${codes.join(', ')}`);
    ctx.toast('Đã cập nhật — web đổi số sau khoảng 1–3 phút');
    $('bc-msg').textContent = `Đã cập nhật ${codes.length} mã lên web.`;
    FILES = []; RESULT = null; render(); $('bc-msg').textContent = `Đã cập nhật ${codes.join(', ')} — web đổi số sau khoảng 1–3 phút.`;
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
