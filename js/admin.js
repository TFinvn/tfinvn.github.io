// Trang quản trị TFin (bản GitHub Pages): bật/tắt biểu đồ, lưu thẳng config/display.json vào kho GitHub
import { $, el } from './lib/dom.js';

const SECTOR_LABEL = { 'ngan-hang': 'Ngân hàng', 'chung-khoan': 'Chứng khoán', 'bat-dong-san': 'Bất động sản', 'doanh-nghiep-khac': 'Các DN còn lại' };
const FILE = 'config/display.json';
const LS = 'tfin_admin_github';
const short = (n) => n.replace(/ \(%\)$/, '');

function toast(msg) {
  const t = $('toast'); t.textContent = msg; t.classList.remove('hidden');
  clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.add('hidden'), 3200);
}

/* ================= Kết nối GitHub ================= */
let GH = null; // { owner, repo, branch, token }
function loadGH() { try { GH = JSON.parse(localStorage.getItem(LS)); } catch { GH = null; } return GH; }
function guessRepo() { // đoán kho từ địa chỉ web: <owner>.github.io[/<repo>]
  const h = location.hostname;
  if (!h.endsWith('.github.io')) return {};
  const owner = h.replace('.github.io', ''), seg = location.pathname.split('/').filter(Boolean)[0];
  return { owner, repo: seg && seg !== 'admin.html' ? seg : h };
}
const b64decode = (s) => new TextDecoder().decode(Uint8Array.from(atob(s.replace(/\n/g, '')), (c) => c.charCodeAt(0)));
const b64encode = (s) => { const b = new TextEncoder().encode(s); let x = ''; b.forEach((c) => { x += String.fromCharCode(c); }); return btoa(x); };
async function gh(method, body) {
  const url = `https://api.github.com/repos/${encodeURIComponent(GH.owner)}/${encodeURIComponent(GH.repo)}/contents/${FILE}` + (method === 'GET' ? `?ref=${encodeURIComponent(GH.branch)}` : '');
  const r = await fetch(url, {
    method, cache: 'no-store',
    headers: { Authorization: `Bearer ${GH.token}`, Accept: 'application/vnd.github+json', 'X-GitHub-Api-Version': '2022-11-28' },
    body: body ? JSON.stringify(body) : undefined,
  });
  const j = await r.json().catch(() => ({}));
  if (r.status === 401) throw new Error('Token không hợp lệ hoặc đã hết hạn.');
  if (r.status === 403) throw new Error('Token chưa có quyền ghi (Contents: Read and write) cho kho này.');
  if (r.status === 404) throw new Error('Không tìm thấy kho hoặc file cấu hình — kiểm tra tên tài khoản, kho, nhánh.');
  if (r.status === 409) throw new Error('File vừa được sửa ở nơi khác — tải lại trang rồi chỉnh lại.');
  if (!r.ok) throw new Error(j.message || `GitHub báo lỗi ${r.status}`);
  return j;
}

function showSetup(msg) {
  $('pane-display').classList.add('hidden'); $('btn-disconnect').classList.add('hidden');
  $('gh-setup').classList.remove('hidden');
  const g = GH || guessRepo();
  $('gh-owner').value = g.owner || ''; $('gh-repo').value = g.repo || ''; $('gh-branch').value = g.branch || 'main';
  $('gh-err').textContent = msg || '';
}
$('gh-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  GH = { owner: $('gh-owner').value.trim(), repo: $('gh-repo').value.trim(), branch: $('gh-branch').value.trim() || 'main', token: $('gh-token').value.trim() };
  try { await load(); localStorage.setItem(LS, JSON.stringify(GH)); $('gh-token').value = ''; }
  catch (err) { $('gh-err').textContent = err.message; }
});
$('btn-disconnect').onclick = () => { localStorage.removeItem(LS); GH = null; showSetup('Đã ngắt kết nối. Token đã được xoá khỏi máy này.'); };

/* ================= Hiển thị biểu đồ ================= */
let CFG = {}, SAVED = '', SHA = null, curSector = null;

async function load() {
  const j = await gh('GET');
  SHA = j.sha; CFG = JSON.parse(b64decode(j.content)); SAVED = JSON.stringify(CFG);
  $('gh-setup').classList.add('hidden'); $('pane-display').classList.remove('hidden'); $('btn-disconnect').classList.remove('hidden');
  const sectors = Object.keys(CFG).filter((k) => !k.startsWith('_'));
  if (!sectors.includes(curSector)) curSector = sectors[0];
  $('disp-sector').replaceChildren(...sectors.map((s) => {
    const b = el('button', { 'data-v': s, 'aria-pressed': String(s === curSector) }, SECTOR_LABEL[s] || s);
    b.onclick = () => { curSector = s; $('disp-sector').querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b))); render(); };
    return b;
  }));
  render(); updateBar();
}

const savedVal = (path) => path.reduce((o, k) => (o == null ? o : o[k]), JSON.parse(SAVED));
function chk(label, obj, key, path) {
  const lab = el('label', { class: 'chk' });
  const inp = el('input', { type: 'checkbox' }); inp.checked = obj[key] !== false;
  const sync = () => { lab.classList.toggle('off', !inp.checked); lab.classList.toggle('changed', (savedVal(path) !== false) !== inp.checked); };
  inp.onchange = () => { obj[key] = inp.checked; sync(); updateBar(); };
  sync(); lab.append(inp, el('span', {}, label)); return lab;
}
function setAll(box, on) { box.querySelectorAll('input[type=checkbox]').forEach((i) => { if (i.checked !== on) { i.checked = on; i.onchange(); } }); }

function render() {
  const body = $('disp-body'); body.replaceChildren();
  const sec = CFG[curSector] || {};
  for (const [tab, items] of Object.entries(sec)) {
    const card = el('div', { class: 'card disp-tab' });
    card.appendChild(el('h3', {}, tab));
    const plain = el('div', { class: 'chk-grid' });
    for (const [k, v] of Object.entries(items)) if (typeof v === 'boolean') plain.appendChild(chk(k, items, k, [curSector, tab, k]));
    if (plain.children.length) card.appendChild(plain);
    for (const [k, v] of Object.entries(items)) {
      if (typeof v !== 'object' || v === null) continue; // nhóm lồng: "Biểu đồ chỉ số"
      for (const [cat, inds] of Object.entries(v)) {
        const box = el('div', { class: 'cat' }), ch = el('div', { class: 'cat-h' });
        ch.appendChild(el('span', {}, `${k} · ${cat}`));
        const acts = el('span'), on = el('button', { class: 'mini', type: 'button' }, 'Hiện hết'), off = el('button', { class: 'mini', type: 'button' }, 'Ẩn hết');
        acts.append(on, off); ch.appendChild(acts); box.appendChild(ch);
        const g = el('div', { class: 'chk-grid' });
        Object.keys(inds).forEach((n) => g.appendChild(chk(short(n), inds, n, [curSector, tab, k, cat, n])));
        on.onclick = () => setAll(g, true); off.onclick = () => setAll(g, false);
        box.appendChild(g); card.appendChild(box);
      }
    }
    body.appendChild(card);
  }
}
function countChanges() {
  let n = 0;
  const walk = (a, b) => { for (const k of Object.keys(a)) { if (typeof a[k] === 'object' && a[k]) walk(a[k], (b || {})[k] || {}); else if (typeof a[k] === 'boolean' && a[k] !== ((b || {})[k] !== false)) n++; } };
  walk(CFG, JSON.parse(SAVED)); return n;
}
function countOff(o) { let n = 0; for (const v of Object.values(o || {})) { if (v === false) n++; else if (typeof v === 'object' && v) n += countOff(v); } return n; }
function updateBar() {
  const n = countChanges();
  $('save-msg').textContent = n ? `${n} thay đổi chưa lưu` : `Đã lưu · ${countOff(CFG[curSector])} mục đang ẩn ở ngành này`;
  $('save-msg').classList.toggle('dirty', !!n);
  $('btn-save').disabled = !n;
}
$('btn-save').onclick = async () => {
  $('btn-save').disabled = true; $('save-msg').textContent = 'Đang lưu lên GitHub…';
  try {
    const text = JSON.stringify(CFG, null, 2) + '\n';
    const j = await gh('PUT', { message: 'TFin: cập nhật hiển thị biểu đồ', content: b64encode(text), sha: SHA, branch: GH.branch });
    SHA = j.content.sha; SAVED = JSON.stringify(CFG); render(); updateBar();
    toast('Đã lưu — web cập nhật sau khoảng 1–3 phút');
  } catch (e) { toast(e.message); updateBar(); }
};
$('btn-reset').onclick = () => {
  const walk = (o) => { for (const k of Object.keys(o)) { if (o[k] === false) o[k] = true; else if (typeof o[k] === 'object' && o[k]) walk(o[k]); } };
  walk(CFG[curSector] || {}); render(); updateBar();
};
window.addEventListener('beforeunload', (e) => { if (SAVED && countChanges()) { e.preventDefault(); e.returnValue = ''; } });

/* ================= Khởi động ================= */
if (loadGH()) load().catch((e) => showSetup(e.message)); else showSetup();
