// KAFI: giới thiệu các gói sản phẩm — nội dung ở content/kafi.json (sửa file này là đổi nội dung, không cần sửa code)
import { el, getJSON } from '../lib/dom.js?v=202612021905';

// tạo phần tử có con (chuỗi hoặc phần tử)
const h = (tag, attrs, ...kids) => { const e = el(tag, attrs); kids.forEach((k) => e.append(k)); return e; };

export async function render(root) {
  document.title = 'KAFI — TFin';
  document.getElementById('foot-note').textContent = '';
  const K = await getJSON(`content/kafi.json?t=${Math.floor(Date.now() / 60000)}`);
  root.innerHTML = '<main><div class="page-h"><div><h1></h1><p></p></div></div><div class="grid g3 kafi-grid" id="kafi-cards"></div>'
    + '<div class="section-t">So sánh nhanh</div><div class="card"><div class="tbl-wrap"><table class="tbl" id="kafi-cmp"></table></div></div>'
    + '<p class="note kafi-src"></p></main>';
  root.querySelector('h1').textContent = K.title;
  root.querySelector('.page-h p').textContent = K.intro;
  root.querySelector('.kafi-src').textContent = K.source;

  const box = root.querySelector('#kafi-cards');
  K.products.forEach((p) => {
    const c = h('article', { class: 'card kafi-card' });
    c.append(
      h('div', { class: 'kafi-head' }, h('h3', {}, p.name), h('span', { class: 'kafi-rate' }, p.rate)),
      h('p', { class: 'kafi-tag' }, p.tagline),
      h('div', { class: 'kafi-lbl' }, 'Phù hợp với'),
      h('ul', { class: 'kafi-ul' }, ...p.fit.map((x) => h('li', {}, x))),
      h('div', { class: 'kafi-lbl' }, 'Chi tiết sản phẩm'),
      h('ul', { class: 'kafi-ul' }, ...p.details.map((x) => h('li', {}, x))),
    );
    (p.lists || []).forEach((l) => c.append(h('details', { class: 'kafi-list' }, h('summary', {}, `Danh mục ${l.name}`), h('p', {}, l.codes))));
    if (p.link) c.append(h('a', { class: 'kafi-link', href: p.link, target: '_blank', rel: 'noopener' }, 'Xem quy định gói trên kafi.vn →'));
    box.appendChild(c);
  });

  const t = root.querySelector('#kafi-cmp');
  t.append(
    h('thead', {}, h('tr', {}, h('th', {}, 'Gói'), h('th', { class: 'l' }, 'Lãi suất'), h('th', { class: 'l' }, 'Phù hợp với'))),
    h('tbody', {}, ...K.products.map((p) => h('tr', {}, h('td', {}, h('b', {}, p.name)), h('td', { class: 'l' }, p.rate), h('td', { class: 'l' }, p.fit[0])))),
  );
}
