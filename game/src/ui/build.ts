// Режим «Строить», Интерфейс 2.0 (макеты ui-lab/ui2: C_s_build, _place, _place_no): каталог построек,
// потом «Поставить / Отмена» для новой. Правила — в sim/craft.ts и stations.ts. Тексты черновые.
import { BUILDINGS, CROPS, entries, type BuildingId } from '../sim/index.ts';
import type { BedScene } from '../bedScene';
import { buildingIcon, iconUrl, type Stations } from '../stations';
import { BUILDING_NAME, BUILDING_NOTE, ITEM_NAME, REASON, duration, levelNeed } from '../strings';
import { buildList } from './buildOrder.ts';
import { ui } from './hudIcons';
import './theme.css';
import './hud.css';

const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
const credits = (n: number) => {
  const d = n % 10, h = n % 100;
  return `${n.toLocaleString('ru-RU')} ${d === 1 && h !== 11 ? 'кредит' : d >= 2 && d <= 4 && (h < 12 || h > 14) ? 'кредита' : 'кредитов'}`;
};
/** что растёт на грядке — по реестру культур */
const cropList = () => Object.values(CROPS).flatMap((c) => Object.keys(c.yield)).map((k) => ITEM_NAME[k as keyof typeof ITEM_NAME].toLowerCase()).join(', ');
const art = (src: string | null | undefined) => (src ? `<img src="${src}" alt="">` : '<span class="bb-noimg"></span>');
const btn = (act: string, cls: string, html: string, key = '', off = false) =>
  `<button type="button" class="${cls}" data-act="${act}"${off ? ' aria-disabled="true"' : ''}>${html}${key ? `<kbd>${key}</kbd>` : ''}</button>`;

export interface BuildBar {
  show(on: boolean): void;
  refresh(): void;
}

/** плитка, на которую указала «Показать» (карточка «что делать дальше»): id постройки или 'bed' */
let pointed: string | null = null;
let repaint = () => {};
export function pointCard(id: string) {
  pointed = id;
  repaint();
}

export function createBuildBar(
  layer: HTMLElement, st: Stations, opts: { done(): void; rotate(): void; beds(): BedScene | null; credits(): number },
): BuildBar {
  const root = document.createElement('div');
  root.className = 'bb';
  root.hidden = true;
  root.addEventListener('pointerdown', (e) => e.stopPropagation());
  layer.append(root);
  let key = '';
  let say = '';

  function render() {
    if (root.hidden) return;
    const now = st.now();
    const p = st.placing;
    const beds = opts.beds();
    const bp = beds?.placing ?? null;
    const sel = beds?.selected ?? null;
    const offer = beds?.offer() ?? null;
    const busy = st.base.construction;
    const k = JSON.stringify([p, bp, sel, offer, opts.credits(), st.storage.snapshot(), Object.keys(st.base.buildings), busy, st.base.tutorial, say, busy ? Math.ceil((busy.endsAt - now) / 60000) : 0]);
    if (k === key) return;
    key = k;
    const top = (name: string, parts: string[], note: string) =>
      `<div class="bb-info"><b>${esc(name)}</b>${parts.join('')}</div>${note ? `<div class="bb-say" role="status">${ui('close', 14)}${esc(note)}</div>` : ''}`;
    const cancel = (act: string) => `<div class="bb-left">${btn(act, 'bb-btn bb-cancel', `${ui('close', 14)}Отмена`, 'Esc')}</div>`;
    if (bp && offer) {
      root.innerHTML = `${top('Грядка', [`<span>${credits(offer.price)}</span>`, '<span class="dim">одна копка лопатой</span>'],
        say || (bp.fits ? '' : 'Здесь не вскопать: клетка занята'))}
        ${cancel('bcancel')}
        <div class="bb-right">${btn('bok', 'bb-btn bb-ok', 'Вскопать', 'Enter', !bp.fits)}</div>`;
      return;
    }
    if (p) {
      const d = BUILDINGS[p.id][0];
      const parts = entries(d.cost).map(([res, n]) => `<span>${esc(ITEM_NAME[res])} ${n}</span>`);
      parts.push(`<span class="dim">${st.base.tutorial && d.tutorial ? 'сразу' : esc(duration(d.ms))}</span>`);
      root.innerHTML = `${top(BUILDING_NAME[p.id], parts,
        say || (p.loading ? 'Привозим материалы…' : p.fits ? '' : `${REASON.no_room}: клетки заняты или нет подхода спереди`))}
        ${cancel('cancel')}
        <div class="bb-right">${btn('rot', 'bb-btn bb-rot', `${ui('rotate', 20)}Повернуть`, 'R')}
        ${btn('ok', 'bb-btn bb-ok', 'Поставить', 'Enter', !p.fits)}</div>`;
      return;
    }
    const card = (attr: string, name: string, src: string | null | undefined, body: string, off: boolean, dim: boolean, title: string) =>
      `<button type="button" class="bb-card${dim ? ' dim' : ''}${pointed && attr.startsWith(pointed === 'bed' ? 'data-bed' : `data-id="${pointed}"`) ? ' tt-hl' : ''}" ${attr} title="${esc(title)}"${off ? ' aria-disabled="true"' : ''}>
        ${art(src)}<span class="bb-name">${esc(name)}</span>${body}</button>`;
    const status = (icon: 'check' | 'lock', text: string) => `<span class="bb-state">${ui(icon, 14)}<span>${esc(text)}</span></span>`;
    const cards = buildList().map((id) => {
      const def = BUILDINGS[id][0];
      const c = st.check(id);
      const time = st.base.tutorial && def.tutorial ? 'сразу' : duration(def.ms);
      const cost = () => entries(def.cost).map(([res, n]) => {
        const have = st.storage.count(res);
        return `<span class="bb-cost${have >= n ? '' : ' lack'}">${esc(ITEM_NAME[res])} ${n}${have >= n ? '' : `, есть ${have}`}</span>`;
      }).join('');
      let body: string;
      let dim = true;
      if (st.has(id)) body = status('check', st.base.construction?.building === id ? 'Строится' : 'Уже есть');
      else if (c.ok || c.reason === 'no_resources' || c.reason === 'max_level') {
        body = `${cost()}<span class="bb-time">${esc(time)}</span>`;
        dim = false;
      } else {
        let why: string = REASON[c.reason];
        // выше первого уровня называем и уровень: постройка может уже стоять («Нужен верстак ур. 2»)
        const req = c.reason === 'requires' ? def.requires : undefined;
        if (req) why = req.level > 1 ? levelNeed(req) : `${why} ${BUILDING_NAME[req.building].toLowerCase()}`;
        body = status('lock', why);
      }
      return card(`data-id="${id}"`, BUILDING_NAME[id], buildingIcon(id, 1), body, st.has(id) || !c.ok, dim, BUILDING_NOTE[id]);
    }).join('');
    const bedCard = offer ? card('data-bed="1"', 'Грядка', iconUrl('bed'), offer.why
      ? status('lock', offer.why)
      : `<span class="bb-cost${opts.credits() >= offer.price ? '' : ' lack'}">${credits(offer.price)}</span><span class="bb-time">сразу</span>`,
      !!offer.why, !!offer.why, `${cropList()}, где угодно`) : '';
    const scroll = root.querySelector('.bb-strip')?.scrollLeft ?? 0;
    root.innerHTML = `<div class="bb-title">${btn('done', 'bb-back', ui('back', 20))}<h2>Стройка</h2></div>
      <div class="bb-money">${ui('coin', 20)}<span>${opts.credits().toLocaleString('ru-RU')}</span></div>
      ${btn('done', 'bb-btn bb-done', 'Готово', 'G')}
      <div class="bb-above">${sel ? btn('sell', 'bb-btn', `Продать грядку: +${sel.price} кр.`) : ''}
      ${busy ? `<span class="bb-busy">Строится: ${esc(BUILDING_NAME[busy.building].toLowerCase())}, ${esc(duration(busy.endsAt - now))}</span>` : ''}
      ${say ? `<span class="bb-busy">${esc(say)}</span>` : ''}</div>
      <div class="bb-strip">${bedCard}${cards}</div>`;
    root.querySelector('.bb-back')?.setAttribute('aria-label', 'Назад');
    root.querySelector('.bb-strip')!.scrollLeft = scroll;
  }

  async function act(t: HTMLElement) {
    say = '';
    const beds = opts.beds();
    if (t.dataset.bed && !t.getAttribute('aria-disabled')) {
      st.cancelPlace();
      if (!beds?.place()) say = 'Нет свободного места рядом';
    } else if (t.getAttribute('aria-disabled')) return;
    else if (t.dataset.act === 'bok') {
      const r = beds?.confirmPlace();
      if (r && !r.ok) say = r.why;
    } else if (t.dataset.act === 'bcancel') beds?.cancelPlace();
    else if (t.dataset.act === 'sell') {
      const sel = beds?.selected;
      if (sel) beds!.sell(sel.id);
    } else if (t.dataset.id && !t.getAttribute('aria-disabled')) {
      beds?.cancelPlace();
      if (!(await st.place(t.dataset.id as BuildingId))) say = 'Нет свободного места рядом';
    } else if (t.dataset.act === 'ok') {
      const r = st.confirmPlace();
      if (!r.ok) say = r.reason === 'no_resources' ? 'Не хватает ресурсов' : REASON[r.reason];
      else pointed = null;
    } else if (t.dataset.act === 'cancel') st.cancelPlace();
    else if (t.dataset.act === 'rot') opts.rotate();
    else if (t.dataset.act === 'done') opts.done();
    key = '';
    render();
  }

  root.addEventListener('click', (e) => {
    const t = (e.target as HTMLElement).closest<HTMLElement>('[data-id],[data-act],[data-bed]');
    if (t) void act(t);
  });
  // на ПК колесо листает карточки
  root.addEventListener('wheel', (e) => {
    const strip = root.querySelector('.bb-strip');
    if (strip) strip.scrollLeft += e.deltaY;
  }, { passive: true });
  window.addEventListener('keydown', (e) => {
    const bedPlacing = !!opts.beds()?.placing;
    if (root.hidden || (!st.placing && !bedPlacing)) return;
    if (e.code === 'Enter') {
      const ok = document.createElement('i');
      ok.dataset.act = bedPlacing ? 'bok' : 'ok';
      void act(ok);
    }
    if (e.code === 'Escape') {
      e.stopImmediatePropagation();
      st.cancelPlace();
      opts.beds()?.cancelPlace();
      key = '';
      render();
    }
  }, true);
  window.setInterval(render, 250);
  repaint = () => {
    key = '';
    render();
    root.querySelector('.bb-card.tt-hl')?.scrollIntoView({ inline: 'center', block: 'nearest' });
  };

  return {
    show(on) {
      root.hidden = !on;
      document.body.classList.toggle('bb-open', on);
      if (!on) {
        pointed = null;
        st.cancelPlace();
        opts.beds()?.cancelPlace();
      }
      key = '';
      render();
    },
    refresh() {
      key = '';
      render();
    },
  };
}
