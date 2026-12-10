// HUD убежища в языке «Журнал»: корешок, рейка закладок, «Полигон», жетон цели, лента событий.
// Макеты: холст, ряд «Р3» — r3_hud (спокойно) и r3_hud_open (лента раскрыта).
// Правила: design/Интерфейс — визуальный язык.md, §6.1. Тексты черновые — финальные даст копирайтер.
import { onPrefs, prefs } from './prefs';
import './journal.css';
import { icon, iconSprite, type IconName } from './icons';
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
}

// Заглушки: окон ещё нет — пишем в консоль.
const stubs: HudHandlers = {
  collectAll: (ready) => console.log('[hud] Забрать всё:', ready.map((r) => r.id)),
  tab: (name) => console.log('[hud] закладка:', name),
  polygon: () => console.log('[hud] Полигон'),
  goal: () => console.log('[hud] цель → задания'),
  menu: () => console.log('[hud] меню'),
  hero: () => console.log('[hud] герой'),
  credits: () => console.log('[hud] кредиты → торговый терминал'),
  entry: (e) => console.log('[hud] запись ленты:', e.id),
};

// Закладки рейки (тексты черновые). Подпись на телефоне короче полного имени: «Работники» не влезает в 70 px.
const TABS: { icon: IconName; name: string; short?: string }[] = [
  { icon: 'tasks', name: 'Задания' },
  { icon: 'storage', name: 'Склад' },
  { icon: 'build', name: 'Строить' },
  { icon: 'workers', name: 'Работники', short: 'Рабочие' },
  { icon: 'friends', name: 'Друзья' },
];

const MOCK_H = 390;
// ширина макета: окно постройки 720 px + рейка слева. Планшет почти квадратный — масштаб по высоте вывел бы окна за край
const MOCK_W = 812;
const SCALE_MAX = 1.6; // на ПК крупнее, но не бесконечно
const SCALE_MIN = 0.9; // маленький телефон: касание всё ещё ≥ 40 px
const AUTO_COLLAPSE_MS = 8000;

/** Слегка рваный край бумаги (как в макете): clip-path по точкам, с зерном для повторяемости. */
export function torn(w: number, h: number, seed: number, amp = 1.6, step = 18): string {
  let s = seed * 9301 + 49297;
  const rnd = (a: number, b: number) => {
    s = (s * 9301 + 49297) % 233280;
    return a + (s / 233280) * (b - a);
  };
  const pts: string[] = [];
  for (let x = 0; x < w; x += rnd(step * 0.6, step * 1.3)) pts.push(`${x.toFixed(0)}px ${rnd(0, amp).toFixed(1)}px`);
  pts.push(`${w}px ${rnd(0, amp).toFixed(1)}px`, `${(w - rnd(0, amp)).toFixed(1)}px ${h}px`);
  for (let x = w; x > 0; x -= rnd(step * 0.6, step * 1.3)) pts.push(`${x.toFixed(0)}px ${(h - rnd(0, amp)).toFixed(1)}px`);
  pts.push(`0px ${(h - rnd(0, amp)).toFixed(1)}px`);
  return `polygon(${pts.join(',')})`;
}

function esc(t: string): string {
  return t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
}

function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls = '', html = ''): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (html) e.innerHTML = html;
  return e;
}

function paper(cls: string, w: number, h: number, seed: number): { wrap: HTMLDivElement; btn: HTMLButtonElement } {
  const wrap = el('div', `j-paper ${cls}`);
  const bg = el('i');
  bg.style.clipPath = torn(w, h, seed);
  const btn = el('button');
  btn.type = 'button';
  wrap.append(bg, btn);
  return { wrap, btn };
}

function rivet(x: number, y: number): HTMLElement {
  const r = el('span', 'j-rivet');
  r.style.left = `${x - 4}px`;
  r.style.top = `${y - 4}px`;
  return r;
}

// ---------- корешок и рейка ----------
function leftGroup(st: HudState, h: HudHandlers) {
  const g = el('div', 'jh-group jh-left');
  const spine = el('div', 'j-plate j-spine');
  spine.append(rivet(273, 11), rivet(273, 33));
  const arm = el('div', 'j-plate j-arm');

  const row = el('div', 'j-spine-row');
  const menu = el('button', 'j-sq j-menu', `<span>${icon('menu', 22)}</span>`);
  menu.setAttribute('aria-label', 'Меню');
  menu.onclick = () => h.menu();
  const lvl = el('button', 'j-sq j-lvl');
  lvl.onclick = () => h.hero();
  const coin = el('button', 'j-coin');
  coin.onclick = () => h.credits();
  const time = el('span', 'j-time');
  time.setAttribute('role', 'timer');
  row.append(menu, lvl, el('span', 'j-sep'), coin, el('span', 'j-sep'), time);

  const tabs = TABS.map((t, i) => {
    const b = el('button', `j-tab${i % 2 ? ' odd' : ''}`, `${icon(t.icon, 22)}<span>${esc(t.short ?? t.name)}</span>`);
    b.type = 'button';
    b.style.top = `${48 + i * 54}px`;
    b.setAttribute('aria-label', t.name);
    b.onclick = () => h.tab(t.name);
    return b;
  });
  const poly = el('button', 'j-polygon', `${icon('map', 26)}<b>Полигон</b>`);
  poly.type = 'button';
  poly.setAttribute('aria-label', 'Полигон, в вылазку');
  poly.onclick = () => h.polygon();

  g.append(arm, spine, row, ...tabs, poly);

  const render = (s: HudState) => {
    lvl.innerHTML = `<span><small>ур.</small><b>${s.level}</b></span>`;
    lvl.setAttribute('aria-label', `Герой, уровень ${s.level}`);
    coin.innerHTML = `${icon('coin', 22)}<b class="j-num">${s.credits}</b>`;
    coin.setAttribute('aria-label', `Кредиты: ${s.credits}`);
    // Подписи «до ночи» на телефоне нет (Rubik шире): значок заката и время, смысл — в aria-label.
    time.innerHTML = `${icon(s.night ? 'moon' : 'sun', 22)}<b class="j-num">${esc(s.timeLeft)}</b>`;
    time.setAttribute('aria-label', `${s.night ? 'До утра' : 'До ночи'} ${s.timeLeft}`);
  };
  render(st);
  return { g, render };
}

// ---------- жетон цели ----------
function goalGroup(st: HudState, h: HudHandlers) {
  const g = el('div', 'jh-group jh-goal');
  const { wrap, btn } = paper('j-goal', 224, 44, 3);
  btn.onclick = () => h.goal();
  g.append(wrap);
  const render = (s: HudState) => {
    g.hidden = !s.goal;
    if (!s.goal) return;
    const pct = Math.min(100, Math.round((s.goal.have / s.goal.need) * 100));
    btn.setAttribute('aria-label', s.goal.label);
    btn.innerHTML =
      `${icon(s.goal.icon, 22)}<span class="j-goal-col"><span class="j-goal-row">${esc(s.goal.title)}<span>${s.goal.have} / ${s.goal.need}</span></span>` +
      `<span class="j-goal-bar"><span style="width:${pct}%"></span></span></span>`;
  };
  render(st);
  return { g, render };
}

// ---------- лента событий ----------
function feedGroup(st: HudState, h: HudHandlers, onToggle: (open: boolean) => void) {
  const g = el('div', 'jh-group jh-feed');
  const { wrap: slip, btn: slipBtn } = paper('j-slip', 128, 50, 5);
  slipBtn.onclick = () => onToggle(true);

  const takeWrap = el('div', 'j-take');
  const take = el('button', 'j-btn amber', '<b>Забрать</b>');
  take.type = 'button';
  take.style.cssText = 'width:88px;height:44px';
  takeWrap.append(take);

  const strip = el('div', 'j-strip');
  const list = el('div', 'j-list');
  const bottom = el('div', 'j-feed-bottom');
  const bottomRow = el('div');
  const collapse = el('button', 'j-btn dark j-collapse',
    '<svg width="18" height="18" viewBox="0 0 18 18" aria-hidden="true"><path d="M5 3L12 9L5 15" fill="none" stroke="#EFE4CC" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>');
  collapse.type = 'button';
  collapse.setAttribute('aria-label', 'Свернуть ленту');
  collapse.onclick = () => onToggle(false);
  const takeAll = el('button', 'j-btn amber j-take-all');
  takeAll.type = 'button';
  bottomRow.append(collapse, takeAll);
  bottom.append(bottomRow);

  g.append(strip, list, bottom, slip, takeWrap);

  let current = st;
  const collect = () => h.collectAll(current.feed.filter((e) => e.ready));
  take.onclick = collect;
  takeAll.onclick = collect;

  const render = (s: HudState) => {
    current = s;
    const ready = s.feed.filter((e) => e.ready);
    const rest = s.feed.length - ready.length;
    const head = ready[ready.length - 1] ?? s.feed[0]; // значок последнего готового, как в макете
    slipBtn.setAttribute('aria-label', `Записи: готово ${ready.length}, ещё ${rest}. Раскрыть ленту`);
    const headPic = head?.img ? `<img class="j-pic" src="${head.img}" alt="" width="28" height="28">` : head ? icon(head.icon, 28) : '';
    slipBtn.innerHTML = `${headPic}<span class="j-slip-txt"><b>Готово ${ready.length}</b><span>ещё ${rest} ▴</span></span>`;
    take.setAttribute('aria-label', `Забрать всё готовое: ${ready.length}`);
    take.disabled = ready.length === 0;
    takeAll.innerHTML = `${icon('collect', 24)}<b>Забрать всё</b><span class="j-count">${ready.length}</span>`;
    takeAll.setAttribute('aria-label', `Забрать всё готовое: ${ready.length}`);
    takeAll.disabled = ready.length === 0;

    list.replaceChildren(
      ...s.feed.map((e, i) => {
        const { wrap, btn } = paper(`j-rec${i === 0 ? ' fresh' : ''}`, 260, 52, 11 + i);
        wrap.style.animationDelay = `${i * 0.06}s`;
        const sub = `${e.ready ? icon('ready', 14, false) : ''}${esc(e.sub)}`;
        const right = !e.right ? '' : e.right.kind === 'hand'
          ? `<span class="j-hand">${esc(e.right.text)}</span>`
          : `<span class="j-timer">${icon('clock', 16, false)}${esc(e.right.text)}</span>`;
        const pic = e.img ? `<img class="j-pic" src="${e.img}" alt="" width="28" height="28">` : icon(e.icon, 28);
        btn.innerHTML = `${pic}<span class="j-rec-col"><b>${esc(e.title)}</b><span>${sub}</span></span>${right}`;
        btn.setAttribute('aria-label', `${e.label}. Показать на дворе`);
        btn.onclick = () => h.entry(e);
        return wrap;
      }),
    );
  };
  render(st);
  return { g, render };
}

export interface Hud {
  root: HTMLElement;
  set(patch: Partial<HudState>): void;
  /** hold — не сворачивать само через 8 с (для снимков и обучения) */
  open(hold?: boolean): void;
  close(): void;
  readonly state: HudState;
}

/** Собирает HUD поверх canvas. Мир-тап сворачивает ленту: передай canvas игры. */
export function createHud(canvas: HTMLCanvasElement, handlers: Partial<HudHandlers> = {}, state: HudState = hudState): Hud {
  const h: HudHandlers = { ...stubs, ...handlers };
  const root = el('div', 'jh');
  root.append(iconSprite());

  let st = state;
  let timer = 0;
  const setOpen = (open: boolean, hold = false) => {
    root.classList.toggle('j-feed-open', open);
    clearTimeout(timer);
    if (open && !hold) timer = window.setTimeout(() => setOpen(false), AUTO_COLLAPSE_MS);
  };

  const left = leftGroup(st, h);
  const goal = goalGroup(st, h);
  const feed = feedGroup(st, h, (open) => setOpen(open));
  root.append(left.g, goal.g, feed.g);
  document.body.append(root);

  // любое касание ленты продлевает её жизнь ещё на 8 с
  feed.g.addEventListener('pointerdown', () => {
    if (root.classList.contains('j-feed-open')) setOpen(true);
  });
  canvas.addEventListener('pointerdown', () => {
    if (root.classList.contains('j-feed-open')) setOpen(false);
  });

  // Масштаб от высоты экрана (макет 390 px = 1), но не шире макета 812 px. Рейка тянется на всю высоту.
  const fit = () => {
    const vh = root.clientHeight || window.innerHeight;
    const vw = root.clientWidth || window.innerWidth;
    // настройка «Размер интерфейса» умножает масштаб (80–120 %)
    const s = Math.max(SCALE_MIN, Math.min(SCALE_MAX, vh / MOCK_H, vw / MOCK_W)) * (prefs.ui / 100);
    root.style.setProperty('--s', s.toFixed(4));
    left.g.style.height = `${vh / s}px`;
  };
  onPrefs(fit);
  window.addEventListener('resize', fit);

  return {
    root,
    get state() {
      return st;
    },
    set(patch) {
      st = { ...st, ...patch };
      left.render(st);
      goal.render(st);
      feed.render(st);
    },
    open: (hold = false) => setOpen(true, hold),
    close: () => setOpen(false),
  };
}
