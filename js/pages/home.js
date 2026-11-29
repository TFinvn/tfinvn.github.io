// TRANG CHỦ: tổng hợp nhanh các ngành + lối vào Bài viết, Đầu tư
import { el, getJSON } from '../lib/dom.js';
import { fmt, withUnit, qLabel, pctChg, chgHtml, fmtDate } from '../lib/format.js';
import { SECTORS } from '../sectors/index.js';
import { loadSector, sumEnt } from './data.js';

export async function render(root) {
  document.title = 'TFin — Dữ liệu & phân tích đầu tư';
  document.getElementById('foot-note').textContent = '';
  root.innerHTML = `
  <main class="home">
    <section class="hero">
      <div>
        <h1>Dữ liệu ngành, nhìn là hiểu</h1>
        <p>Số liệu tài chính các ngành niêm yết được tổng hợp mỗi quý, trình bày bằng biểu đồ trực quan, so sánh được giữa các doanh nghiệp.</p>
        <div class="hero-cta"><a class="btn" href="#/so-lieu/ngan-hang">Xem số liệu</a><a class="btn ghost" href="#/bai-viet">Đọc bài viết</a></div>
      </div>
    </section>
    <div class="section-t">Số liệu ngành</div>
    <div class="grid g4" id="home-sectors"></div>
    <div class="grid g2" style="margin-top:28px">
      <div><div class="section-t" style="margin-top:0">Bài viết mới</div><div id="home-posts"></div></div>
      <div><div class="section-t" style="margin-top:0">Đầu tư</div><div id="home-invest"></div></div>
    </div>
  </main>`;

  const box = root.querySelector('#home-sectors');
  for (const sc of SECTORS) {
    const card = el('a', { class: 'card sector-card' + (sc.comingSoon ? ' muted' : ''), href: `#/so-lieu/${sc.slug}` });
    card.appendChild(el('div', { class: 'sc-label' }, sc.label));
    box.appendChild(card);
    if (sc.comingSoon) { card.appendChild(el('div', { class: 'sc-val' }, 'Sắp có')); card.appendChild(el('div', { class: 'sc-meta' }, 'Đang chờ dữ liệu tổng hợp')); continue; }
    loadSector(sc.key).then((D) => {
      const k = sc.ovKpis.find((x) => x.sum);
      if (!k) { card.appendChild(el('div', { class: 'sc-meta' }, `Dữ liệu ${qLabel(D.asOf)}`)); card.appendChild(el('div', { class: 'sc-foot' }, `${D.entities.length} ${sc.ent} · Xem chi tiết →`)); return; }
      const v = sumEnt(D, k.sum), v4 = sumEnt(D, k.sum, 4);
      card.appendChild(el('div', { class: 'sc-val' }, withUnit(v, 'tỷ')));
      const m = el('div', { class: 'sc-meta' });
      m.innerHTML = `${k.label} ${qLabel(D.asOf)}<br>${chgHtml(pctChg(v, v4), '%')} so với cùng kỳ`;
      card.appendChild(m);
      card.appendChild(el('div', { class: 'sc-foot' }, `${D.entities.length} ${sc.ent} · Xem chi tiết →`));
    }).catch(() => card.appendChild(el('div', { class: 'sc-meta' }, 'Không tải được dữ liệu')));
  }

  const posts = await getJSON('content/posts/index.json').catch(() => []);
  const pb = root.querySelector('#home-posts');
  if (!posts.length) pb.appendChild(el('div', { class: 'card empty-sm' }, 'Chưa có bài viết.'));
  posts.slice(0, 3).forEach((p) => pb.appendChild(postItem(p)));

  const inv = await getJSON('content/invest/index.json').catch(() => ({ items: [] }));
  const ib = root.querySelector('#home-invest');
  if (!inv.items?.length) ib.appendChild(el('div', { class: 'card empty-sm' }, 'Mục Đầu tư đang được xây dựng.'));
  (inv.items || []).slice(0, 3).forEach((p) => ib.appendChild(postItem(p, '#/dau-tu/')));
}

export function postItem(p, base = '#/bai-viet/') {
  const a = el('a', { class: 'card post-item', href: base + p.slug });
  const meta = [p.date && fmtDate(p.date), p.category].filter(Boolean).join(' · ');
  if (meta) a.appendChild(el('div', { class: 'post-meta' }, meta));
  a.appendChild(el('h3', {}, p.title));
  if (p.summary) a.appendChild(el('p', {}, p.summary));
  return a;
}
