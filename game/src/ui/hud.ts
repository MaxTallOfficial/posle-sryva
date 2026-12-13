// HUD убежища, Интерфейс 2.0 (вариант C). Макеты ui-lab/ui2: C_hud_home, C_home_ready, C_home_feed, C_hub.
// Шапка-островок, колокольчик со «Сводкой», кнопка-«планшет» с хабом разделов, «Забрать».
// Уровня героя, счётчиков на плитках, событий и пометки «Новое» в sim нет — не показываем.
import { play } from '../audio';
import './goalsCard';
import { createActionButton } from './actionButton';
import { actionIcon } from './actionIcons';
import { DAY_MS, NIGHT_MS, type BuildingId } from '../sim/index.ts';
import { device } from '../device';
import { BUILDING_NAME } from '../strings';
import { onPrefs, prefs } from './prefs';
import './theme.css';
import './hud.css';
import { ui } from './hudIcons';
import { hudState, type FeedEntry, type HudState } from './state';

export interface HudHandlers {
  collectAll(ready: FeedEntry[]): void;
  tab(name: string): void;
  polygon(): void;
  goal(): void;
  menu(): void;
  hero(): void;
  credits(): void;
  entry(e: FeedEntry): void;
  /** «Подарок за заход»; без него плитки в планшете нет */
}

// Заглушки: окон ещё нет — пишем в консоль.
const stubs: HudHandlers = {
  collectAll: (ready) => console.log('[hud] Забрать всё:', ready.map((r) => r.id)),
  tab: (name) => console.log('[hud] раздел:', name),
  polygon: () => console.log('[hud] Полигон'),
  goal: () => console.log('[hud] цель → задания'),
  menu: () => console.log('[hud] меню'),
  hero: () => console.log('[hud] герой'),
  credits: () => console.log('[hud] кредиты → торговый терминал'),
  entry: (e) => console.log('[hud] запись сводки:', e.id),
};

const HUD = {
  menu: 'Меню', credits: 'Кредиты', toNight: 'До ночи', toDay: 'До утра', goals: 'Цели',
  feed: 'Сводка', news: 'новых', empty: 'Новостей нет', close: 'Закрыть', back: 'Назад',
  tablet: 'Планшет', take: 'Забрать', takeAll: 'Забрать всё', show: 'Показать на дворе',
  polygon: 'Полигон',
};

// Картинки плиток — значки построек и героев из art/export/icons
const ART = import.meta.glob<string>(
  '../../../art/export/icons/{storage,construction_scaffold,worker_post,parcel,hero_female,hero_male}_128.png',
  { eager: true, query: '?url', import: 'default' },
);
const tileArt = (name: string) => ART[`../../../art/export/icons/${name}_128.png`] ?? '';

// Плитки хаба. Имена — те же, что раньше у закладок: по ним обучение подсвечивает и прячет разделы.
const TILES: { name: string; art: string[] }[] = [
  { name: 'Склад', art: ['storage'] },
  { name: 'Строить', art: ['construction_scaffold'] },
  { name: 'Работники', art: ['worker_post'] },
  { name: 'Задания', art: ['parcel'] },
  { name: 'Друзья', art: ['hero_female', 'hero_male'] },
];

// Карта на плитке «Полигон» — из C_hub (без значка события: событий в игре нет).
const MAP = `<svg class="hh-map" viewBox="0 0 256 298" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
  <defs><pattern id="hh-fl" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(28)"><path d="M0 3h6" stroke="#28352B" stroke-width="1.3"/></pattern>
  <path id="hh-rd" d="M128 214V196C118 164 128 132 146 104S174 36 168 -4M128 198C160 192 192 176 216 150"/></defs>
  <rect width="256" height="298" fill="#1E2722"/><rect width="256" height="298" fill="url(#hh-fl)"/>
  <g fill="none" stroke-linecap="round"><use href="#hh-rd" stroke="#0C110E" stroke-width="9"/><use href="#hh-rd" stroke="#6B6551" stroke-width="5"/></g>
  <svg x="104" y="192" width="48" height="48" viewBox="0 0 28 28"><path d="M.7.7h26.6v26.6H.7z" fill="#E8F23C" stroke="#06090D" stroke-width="1.4"/><path d="M5 16l9-8 9 8v8H5z" fill="#0A0E13"/><path d="M12 18h4v6h-4z" fill="#E8F23C"/></svg>
</svg>`;

const SCALE_MIN = 0.9; // маленький телефон: касание всё ещё ≥ 40 px
const SCALE_MAX = 1.6; // на ПК крупнее, но не бесконечно

const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
const lower = (t: string) => t.charAt(0).toLowerCase() + t.slice(1);
const upper = (t: string) => t.charAt(0).toUpperCase() + t.slice(1);
const money = (n: number) => n.toLocaleString('ru-RU');

function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', html = ''): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (html) e.innerHTML = html;
  return e;
}

function button(cls: string, html: string, onclick: () => void, label = ''): HTMLButtonElement {
  const b = el('button', cls, html);
  b.type = 'button';
  if (label) b.setAttribute('aria-label', label);
  b.onclick = onclick;
  return b;
}

/** Дуга суток: солнце идёт слева направо, справа луна. */
function sky(night: boolean, timeLeft: string): string {
  const total = (night ? NIGHT_MS : DAY_MS) / 60000;
  const f = Math.min(1, Math.max(0, 1 - (parseInt(timeLeft, 10) || 0) / total));
  const x = (22 - 17 * Math.cos(Math.PI * f)).toFixed(2);
  const y = (22 - 17 * Math.sin(Math.PI * f)).toFixed(2);
  return `<svg width="52" height="28" viewBox="0 0 52 28" aria-hidden="true">
    <path d="M1 22.5h50" stroke="#374657" stroke-width="1"/>
    <path d="M5 22A17 17 0 0 1 34.02 9.98" stroke="#F4D35E" stroke-width="3" fill="none"/>
    <path d="M34.02 9.98A17 17 0 0 1 39 22" stroke="#FF9040" stroke-width="3" fill="none"/>
    <circle cx="${x}" cy="${y}" r="5" fill="${night ? '#8FA2FF' : '#FFE27A'}" stroke="#0D1219" stroke-width="2"/>
    <path d="M46 15.6a5 5 0 1 0 4 8 4 4 0 0 1-4-8z" fill="#8FA2FF"/></svg>`;
}

/** Строка сводки: кто и что. */
function line(e: FeedEntry): string {
  // «готово» не пишем: рядом кнопка «Забрать», а у идущей работы вместо неё время
  if (e.ready && e.building) return `${BUILDING_NAME[e.building as BuildingId]}: ${lower(e.title)}`;
  if (e.id === 'build' && e.sub === 'стройка') return `${e.title} строится`;
  if (e.id.endsWith('.work')) return `${upper(e.sub)}: ${lower(e.title)}`;
  return `${e.title}: ${e.sub}`;
}

export interface Hud {
  root: HTMLElement;
  set(patch: Partial<HudState>): void;
  /** Открыть «Сводку» (для снимков и обучения) */
  open(hold?: boolean): void;
  close(): void;
  readonly state: HudState;
}

/** Собирает HUD поверх canvas. */
export function createHud(canvas: HTMLCanvasElement, handlers: Partial<HudHandlers> = {}, state: HudState = hudState): Hud {
  const h: HudHandlers = { ...stubs, ...handlers };
  const root = el('div', 'jh');
  let st = state;

  // ---------- двор ----------
  const hh = el('div', 'hh');
  const menu = button('hh-menu j-menu', ui('menu', 22), () => h.menu(), HUD.menu);
  const top = el('div', 'hh-top');
  const coin = button('hh-credits', '', () => h.credits());
  const time = el('span', 'hh-time');
  time.setAttribute('role', 'timer');
  const goalSep = el('i');
  const goal = button('hh-goal', `${ui('goal', 20)}<span>${HUD.goals}</span>`, () => h.goal());
  top.append(coin, el('i'), time, goalSep, goal);
  const bell = button('hh-bell', `${ui('bell', 24)}<i class="hh-dot"></i>`, () => show('feed'));
  const stick = el('div', 'hh-stick');
  const tablet = button('hh-tablet', `${ui('tablet', 28)}<span>${HUD.tablet}</span>`, () => show('hub'), HUD.tablet);
  const ready = () => st.feed.filter((e) => e.ready);
  const collect = () => h.collectAll(ready());
  // на ПК — ладонь и слово внутри; на телефоне — значок «Забрать» из набора кнопки действия и плашка над кругом (hud.css)
  const take = button('hh-take', `${ui('hand', 30)}<b class="hh-take-ico">${actionIcon('take')}</b><span>${HUD.take}<i> всё</i></span>`, collect);
  hh.append(menu, top, bell, stick, tablet, take);

  // ---------- «Сводка» ----------
  const feed = el('div', 'hh-over hh-feed');
  feed.hidden = true;
  const panel = el('aside', 'hh-panel');
  const head = el('header', '', `<h2>${HUD.feed}</h2>`);
  head.append(button('hh-x', ui('close', 16), () => show(null), HUD.close));
  const list = el('div', 'hh-rows');
  const takeAll = button('hh-take-all', '', () => {
    collect();
    show(null);
  });
  panel.append(head, list, takeAll);
  feed.append(panel);
  feed.addEventListener('click', (e) => {
    if (e.target === feed) show(null);
  });

  // ---------- хаб разделов ----------
  const hub = el('div', 'hh-over hh-hub');
  hub.hidden = true;
  const bar = el('header');
  const hubCoin = el('span', 'hh-hub-coin');
  bar.append(
    button('hh-x', ui('back', 20), () => show(null), HUD.back),
    el('h2', '', HUD.tablet),
    hubCoin,
    button('hh-x', ui('close', 16), () => show(null), HUD.close),
  );
  const range = button('hh-range', `${MAP}<span>${HUD.polygon}</span>`, () => {
    show(null);
    h.polygon();
  }, 'Полигон, в вылазку');
  const grid = el('div', 'hh-grid');
  const tiles = TILES.map((t) => {
    const art = t.art.map((a) => `<img src="${tileArt(a)}" alt="">`).join('');
    // j-tab и aria-label — крючки обучения (highlightTab, showFriends в main.ts)
    const b = button(`j-tab hh-tile${t.art.length > 1 ? ' pair' : ''}`, `<span class="hh-art">${art}</span><span class="hh-name">${t.name}</span>`, () => {
      show(null);
      h.tab(t.name);
    }, t.name);
    return b;
  });
  grid.append(...tiles);
  hub.append(bar, range, grid);

  root.append(hh, feed, hub);
  document.body.append(root);
  createActionButton(); // живёт вне root: в вылазке двор прячет свои дети, а кнопка действия нужна и там

  // ---------- состояние ----------
  const seen = new Set<string>(); // готовое, уже показанное в «Сводке»
  let fresh = new Set<string>(); // что было новым в момент открытия

  const renderBell = () => {
    const n = ready().filter((e) => !seen.has(e.id)).length;
    bell.classList.toggle('on', n > 0);
    bell.setAttribute('aria-label', n ? `${HUD.feed}: ${HUD.news} ${n}` : HUD.feed);
  };

  const renderFeed = () => {
    const done = ready();
    const rows = [...done, ...st.feed.filter((e) => !e.ready)].map((e) => {
      const row = el('div', `hh-row${fresh.has(e.id) ? ' new' : ''}`);
      row.append(el('i'), el('p', '', esc(line(e))));
      if (e.right) row.append(el('span', 'hh-when', esc(e.right.text)));
      if (e.building) {
        const pin = '<svg width="20" height="20" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a7.5 7.5 0 0 0-7.5 7.5C4.5 15 12 22 12 22s7.5-7 7.5-12.5A7.5 7.5 0 0 0 12 2z" fill="#35E3D0"/><circle cx="12" cy="9.5" r="2.8" fill="#17202B"/></svg>';
        row.append(button('hh-pin', pin, () => {
          show(null);
          h.entry(e);
        }, `${e.label}. ${HUD.show}`));
      }
      return row;
    });
    list.replaceChildren(...(rows.length ? rows : [el('p', 'hh-empty', HUD.empty)]));
    takeAll.hidden = done.length === 0;
    takeAll.textContent = done.length > 1 ? HUD.takeAll : HUD.take;
  };

  const render = () => {
    coin.innerHTML = `${ui('coin', 20)}<span>${money(st.credits)}</span>`;
    coin.setAttribute('aria-label', `${HUD.credits}: ${st.credits}`);
    const to = st.night ? HUD.toDay : HUD.toNight;
    time.innerHTML = `${sky(st.night, st.timeLeft)}<span>${to}</span><b>${esc(st.timeLeft)}</b>`;
    time.setAttribute('aria-label', `${to} ${st.timeLeft}`);
    goal.hidden = goalSep.hidden = !st.goal;
    if (st.goal) goal.setAttribute('aria-label', st.goal.label);
    const n = ready().length;
    take.hidden = n === 0;
    // на телефоне кнопка маленькая и стоит над кнопкой действия: «всё» отличает её от «Забрать» под пальцем
    take.dataset.n = n > 1 ? 'many' : String(n);
    take.setAttribute('aria-label', `${n > 1 ? HUD.takeAll : HUD.take}: ${n}`);
    // «Задания» — после обучения (C_s_locked), метка «Забрать N» (C_hub)
    const tasks = tiles[TILES.findIndex((t) => t.name === 'Задания')];
    const locked = !st.tasks?.open;
    const claim = st.tasks?.claim ?? 0;
    tasks.classList.toggle('soon', locked);
    tasks.classList.toggle('locked', locked);
    tasks.disabled = locked;
    tasks.setAttribute('aria-label', locked ? 'Задания: закрыто, откроется после обучения' : claim ? `Задания: забрать ${claim}` : 'Задания');
    tasks.querySelectorAll('.wk-badge, .hh-lock').forEach((e) => e.remove());
    if (locked) tasks.insertAdjacentHTML('beforeend', `<span class="hh-lock">${ui('lock', 14)}После обучения</span>`);
    else if (claim) tasks.insertAdjacentHTML('beforeend', `<span class="wk-badge hh-claim">Забрать ${claim}</span>`);
    // «Работники» — после постройки станка; метка «Стоит 1» / «Стоят 2»
    const staff = tiles[TILES.findIndex((t) => t.name === 'Работники')];
    staff.classList.toggle('soon', !st.workers?.open);
    staff.querySelector('.wk-badge')?.remove();
    const idle = st.workers?.stopped;
    if (idle) staff.insertAdjacentHTML('beforeend', `<span class="wk-badge">${idle === 1 ? 'Стоит' : 'Стоят'} ${idle}</span>`);
    hubCoin.innerHTML = `${ui('coin', 18)}<span>${money(st.credits)}</span>`;
    for (const id of seen) if (!st.feed.some((e) => e.ready && e.id === id)) seen.delete(id);
    if (!feed.hidden) {
      for (const e of ready()) seen.add(e.id);
      renderFeed();
    }
    renderBell();
  };

  function show(what: 'feed' | 'hub' | null): void {
    if (what === 'feed') {
      fresh = new Set(ready().filter((e) => !seen.has(e.id)).map((e) => e.id));
      for (const id of fresh) seen.add(id);
      renderFeed();
      renderBell();
    }
    const was = !feed.hidden || !hub.hidden;
    feed.hidden = what !== 'feed';
    hub.hidden = what !== 'hub';
    // «Планшет» и «Сводка» не ставят body.cw-open (soundscape.ts) — их открытие озвучиваем здесь
    if (!was && what) void play('ui_open');
    // из «Планшета» открыли окно — озвучит оно, «закрылось» тут лишнее
    else if (was && !what) queueMicrotask(() => { if (!document.body.classList.contains('cw-open')) void play('ui_close'); });
  }

  // Esc закрывает «Сводку» и хаб раньше, чем main.ts откроет меню
  window.addEventListener('keydown', (e) => {
    if (e.code !== 'Escape' || (feed.hidden && hub.hidden)) return;
    e.stopImmediatePropagation();
    show(null);
  }, true);
  canvas.addEventListener('pointerdown', () => show(null));
  for (const over of [feed, hub]) over.addEventListener('pointerdown', (e) => e.stopPropagation());

  // --s — масштаб старых окон (craft, visit, жетоны); --hs — HUD 2.0, как у окна «Склад»
  const fit = () => {
    const vh = root.clientHeight || window.innerHeight;
    const vw = root.clientWidth || window.innerWidth;
    const ui100 = prefs.ui / 100; // настройка «Размер интерфейса» (80–120 %)
    const s = Math.max(SCALE_MIN, Math.min(SCALE_MAX, vh / 390, vw / 812)) * ui100;
    const [w, hgt] = device.touch ? [844, 390] : [1280, 720];
    const hs = Math.max(1, Math.min(SCALE_MAX, vw / w, vh / hgt)) * ui100;
    root.style.setProperty('--s', s.toFixed(4));
    root.style.setProperty('--hs', hs.toFixed(4));
  };
  onPrefs(fit);
  device.onChange(fit);
  window.addEventListener('resize', fit);
  render();

  return {
    root,
    get state() {
      return st;
    },
    set(patch) {
      st = { ...st, ...patch };
      render();
    },
    open: () => show('feed'),
    close: () => show(null),
  };
}
