// Tiện ích DOM nhỏ gọn
export const $ = (id) => document.getElementById(id);

export function el(tag, attrs = {}, text) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) if (v != null) e.setAttribute(k, v);
  if (text != null) e.textContent = text;
  return e;
}

// Nút bấm dạng "segmented": các <button data-v=...> trong box
export function segControl(box, value, onChange) {
  box.querySelectorAll('button').forEach((b) => {
    b.setAttribute('aria-pressed', String(b.dataset.v === String(value)));
    b.onclick = () => {
      box.querySelectorAll('button').forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
      onChange(b.dataset.v);
    };
  });
}

export function buildTable(head, rows) {
  const t = el('table'), thead = el('thead'), tr = el('tr');
  head.forEach((h, i) => tr.appendChild(el('th', i ? {} : { class: 'l' }, h)));
  thead.appendChild(tr); t.appendChild(thead);
  const tb = el('tbody');
  rows.forEach((r) => {
    const row = el('tr');
    r.forEach((c, i) => row.appendChild(el('td', i ? {} : { class: 'l' }, c)));
    tb.appendChild(row);
  });
  t.appendChild(tb);
  return t;
}

export function kpiCard(label, value, metaHtml) {
  const c = el('div', { class: 'card kpi' });
  c.appendChild(el('div', { class: 'lbl' }, label));
  c.appendChild(el('div', { class: 'val' }, value));
  const m = el('div', { class: 'meta' });
  m.innerHTML = metaHtml; // chỉ chứa số do app tạo, không có nội dung người dùng
  c.appendChild(m);
  return c;
}

export function tableCard(box, title, sub, head, rows, opts = {}) {
  const card = el('div', { class: 'card tbl-wrap' + (opts.cls ? ' ' + opts.cls : '') });
  const h = el('div', { class: 'card-h' }), hd = el('div');
  hd.appendChild(el('h3', {}, title));
  if (sub) hd.appendChild(el('div', { class: 'sub' }, sub));
  h.appendChild(hd); card.appendChild(h); card.appendChild(buildTable(head, rows));
  box.appendChild(card);
  return card;
}

export async function getJSON(url) {
  const v = window.TFIN_VERSION ? (url.includes('?') ? '&' : '?') + 'v=' + window.TFIN_VERSION : '';
  const r = await fetch(url + v);
  if (!r.ok) throw new Error(`${url}: ${r.status}`);
  return r.json();
}
