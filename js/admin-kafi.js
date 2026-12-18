// Trang quản trị › KAFI: sửa bảng sản phẩm, thứ tự, liên hệ, tuyển dụng — lưu thẳng content/kafi.json
const FILE = 'content/kafi.json';
const $ = (id) => document.getElementById(id);
let ctx = null, K = null, SHA = null, SAVED = '';

const el = (tag, attrs = {}, ...kids) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) { if (v == null) continue; if (k === 'class') e.className = v; else e.setAttribute(k, v); }
  kids.forEach((k) => e.append(k)); return e;
};
const lines = (s) => s.split('\n').map((x) => x.trim()).filter(Boolean);

// ô nhập: 1 dòng hoặc nhiều dòng (mảng = mỗi dòng 1 ý)
function field(label, obj, key, opt = {}) {
  const isArr = Array.isArray(obj[key]) || opt.arr;
  const inp = opt.multi || isArr ? el('textarea', { rows: String(opt.rows || 3) }) : el('input', { type: 'text' });
  inp.value = isArr ? (obj[key] || []).join('\n') : (obj[key] ?? '');
  if (opt.ph) inp.placeholder = opt.ph;
  inp.oninput = () => {
    if (isArr) obj[key] = lines(inp.value);
    else if (opt.optional && !inp.value.trim()) delete obj[key];
    else obj[key] = inp.value;
    dirty();
  };
  const lab = el('label', { class: opt.wide ? 'kf-wide' : null }, label + (isArr ? ' (mỗi dòng 1 ý)' : ''), inp);
  return lab;
}

function move(arr, i, d) { const j = i + d; if (j < 0 || j >= arr.length) return; [arr[i], arr[j]] = [arr[j], arr[i]]; render(); dirty(); }

function productCard(p, i) {
  const n = K.products.length;
  const card = el('div', { class: 'card kf-prod' });
  const up = el('button', { class: 'mini', type: 'button', title: 'Lên trên' }, '▲ Lên');
  const down = el('button', { class: 'mini', type: 'button', title: 'Xuống dưới' }, '▼ Xuống');
  const del = el('button', { class: 'mini kf-del', type: 'button' }, 'Xoá gói');
  up.disabled = i === 0; down.disabled = i === n - 1;
  up.onclick = () => move(K.products, i, -1); down.onclick = () => move(K.products, i, 1);
  del.onclick = () => { if (confirmDel(p.name)) { K.products.splice(i, 1); render(); dirty(); } };
  card.append(el('div', { class: 'kf-h' }, el('b', {}, `${i + 1}. ${p.name || '(chưa đặt tên)'}`), el('span', {}, up, down, del)));
  const g = el('div', { class: 'kf-grid' });
  g.append(field('Tên gói', p, 'name'), field('Lãi suất (cột Lãi suất)', p, 'rate'),
    field('Phù hợp với — dòng đầu hiện ở bảng', p, 'fit', { arr: true, wide: true }),
    field('Chi tiết sản phẩm', p, 'details', { arr: true, wide: true, rows: 4 }),
    field('Link quy định trên kafi.vn (bỏ trống nếu không có)', p, 'link', { optional: true, wide: true }));
  card.append(g);
  // danh mục mã (vd. Plus 1, Plus 2)
  const lb = el('div', { class: 'kf-lists' });
  (p.lists || []).forEach((l, k) => {
    const rm = el('button', { class: 'mini kf-del', type: 'button' }, 'Xoá danh mục');
    rm.onclick = () => { p.lists.splice(k, 1); if (!p.lists.length) delete p.lists; render(); dirty(); };
    lb.append(el('div', { class: 'kf-grid kf-list' }, field('Tên danh mục', l, 'name'), field('Các mã (cách nhau dấu phẩy)', l, 'codes', { multi: true, wide: true, rows: 2 }), el('div', {}, rm)));
  });
  const addL = el('button', { class: 'mini', type: 'button' }, '+ Thêm danh mục mã');
  addL.onclick = () => { (p.lists = p.lists || []).push({ name: '', codes: '' }); render(); dirty(); };
  lb.append(addL); card.append(lb);
  return card;
}

const confirmDel = (name) => window.confirm(`Xoá gói "${name}" khỏi bảng?`);

function render() {
  const box = $('kf-body'); box.replaceChildren();
  // đầu trang
  const head = el('div', { class: 'card' }, el('h3', {}, 'Đầu trang'));
  const g = el('div', { class: 'kf-grid' });
  K.signup = K.signup || { text: '', url: '' };
  g.append(field('Tiêu đề', K, 'title'), field('Nút mở tài khoản — chữ', K.signup, 'text'),
    field('Giới thiệu', K, 'intro', { wide: true }), field('Nút mở tài khoản — link', K.signup, 'url', { wide: true }),
    field('Ghi chú nguồn (dưới bảng)', K, 'source', { wide: true, multi: true, rows: 2 }));
  head.append(g); box.append(head);
  // sản phẩm
  box.append(el('div', { class: 'section-t kf-sec' }, `Các gói sản phẩm (${K.products.length}) — thứ tự ở đây là thứ tự trên web`));
  K.products.forEach((p, i) => box.append(productCard(p, i)));
  const add = el('button', { class: 'btn ghost', type: 'button' }, '+ Thêm gói');
  add.onclick = () => { K.products.push({ name: 'Gói mới', rate: '', fit: [''], details: [] }); render(); dirty(); };
  box.append(el('div', { class: 'kf-add' }, add));
  // tuyển dụng
  if (K.recruit) {
    const r = el('div', { class: 'card' }, el('h3', {}, 'Tuyển dụng'));
    const rg = el('div', { class: 'kf-grid' }); rg.append(field('Tiêu đề mục', K.recruit, 'title', { wide: true }));
    K.recruit.blocks.forEach((b, i) => {
      const up = el('button', { class: 'mini', type: 'button' }, '▲'), dn = el('button', { class: 'mini', type: 'button' }, '▼');
      up.onclick = () => move(K.recruit.blocks, i, -1); dn.onclick = () => move(K.recruit.blocks, i, 1);
      rg.append(el('div', { class: 'kf-wide kf-block' }, el('div', { class: 'kf-h' }, el('b', {}, b.name || 'Khối'), el('span', {}, up, dn)),
        field('Tên khối', b, 'name'), field('Nội dung', b, 'items', { arr: true, rows: 4 })));
    });
    r.append(rg); box.append(r);
  }
  // liên hệ
  if (K.contact) {
    const c = el('div', { class: 'card' }, el('h3', {}, 'Dòng liên hệ cuối trang'));
    const cg = el('div', { class: 'kf-grid' });
    cg.append(field('Tên', K.contact, 'name'), field('Chức danh', K.contact, 'title'), field('Số điện thoại (để gọi)', K.contact, 'phone'),
      field('Số điện thoại (hiển thị)', K.contact, 'phoneText'), field('Link Zalo', K.contact, 'zalo'), field('Chữ trên nút Zalo', K.contact, 'button'));
    c.append(cg); box.append(c);
  }
}

function dirty() {
  const d = JSON.stringify(K) !== SAVED;
  $('kf-save').disabled = !d;
  $('kf-msg').textContent = d ? 'Có thay đổi chưa lưu' : 'Đã lưu';
  $('kf-msg').classList.toggle('dirty', d);
}
export const kafiDirty = () => K != null && JSON.stringify(K) !== SAVED;

export async function loadKafi() {
  $('kf-msg').textContent = 'Đang tải…';
  const g = await ctx.api.get(FILE);
  K = JSON.parse(g.text); SHA = g.sha; SAVED = JSON.stringify(K);
  render(); dirty();
}

async function save() {
  $('kf-save').disabled = true; $('kf-msg').textContent = 'Đang lưu lên GitHub…';
  try {
    K.products.forEach((p) => { p.fit = (p.fit || []).filter(Boolean); if (!p.fit.length) p.fit = ['']; });
    const j = await ctx.api.putText(FILE, JSON.stringify(K, null, 2) + '\n', SHA, 'Thủy Trần Invest: cập nhật trang KAFI');
    SHA = j.content.sha; SAVED = JSON.stringify(K); dirty();
    ctx.toast('Đã lưu — trang KAFI cập nhật sau khoảng 1–3 phút');
  } catch (e) { ctx.toast(e.message); dirty(); }
}

export function initKafi(c) {
  ctx = c;
  $('kf-save').onclick = save;
  $('kf-undo').onclick = () => { if (!kafiDirty() || window.confirm('Bỏ các thay đổi chưa lưu?')) { K = JSON.parse(SAVED); render(); dirty(); } };
}
