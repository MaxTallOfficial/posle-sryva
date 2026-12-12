// Окно производства в языке «Журнал»: один шаблон на верстак, лесопилку, плавильню, камнерезку, ткацкий станок.
// Макет — холст, ряд «Р3», артборд r3_bench (ПК); на телефоне тот же разворот плотнее.
// Слева крафт-лист: вкладки, рецепты, «Со склада». Справа бумага: карточка вещи, «Нужно», «Где взять?», «Сделать», очередь.
// Правила: design/Интерфейс — визуальный язык.md §6.2–6.3; Интерфейс и уведомления 3.2 (№15). Тексты черновые.
import './craft.css';
import {
  BUILDINGS, NODES, RECIPES, TOOLS, canEnqueue, entries, queueSize, schedule,
  type BuildingId, type NodeDef, type NodeId, type RecipeDef, type RecipeId, type ResourceId, type ToolId, type Yield,
} from '../sim/index.ts';
import { buildingIcon, iconUrl, type Stations } from '../stations';
import { itemArt } from './itemArt';
import { BUILDING_NAME, BUILDING_NOTE, HOW, ITEM_NAME, NODE_NAME, REASON, TAB_NAME, duration, levelNeed } from '../strings';

/** «Каркас I» → «каркас I»: строчная только первая буква */
const low = (t: string) => t.charAt(0).toLowerCase() + t.slice(1);
const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);

/** Миниатюра предмета; у плат значков пока нет — первая буква в лунке */
function pic(name: string, size: number) {
  const u = iconUrl(name) ?? itemArt(name);
  const label = ITEM_NAME[name as ResourceId] ?? name;
  return u
    ? `<img src="${u}" alt="" width="${size}" height="${size}">`
    : `<i class="cw-noicon" style="width:${size}px;height:${size}px">${esc(label.slice(0, 1))}</i>`;
}

const CHECK = '<svg class="cw-mark" width="14" height="14" viewBox="0 0 48 48" aria-hidden="true"><use href="#j-ready"/></svg>';
const LACK = '<svg class="cw-mark" width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><rect x="1" y="3" width="12" height="9" rx="1" fill="#C9A06A" stroke="#231C15" stroke-width="1.4"/><path d="M4 7.5H10" stroke="#231C15" stroke-width="2" stroke-linecap="round"/></svg>';
const LOCK = '<svg class="cw-lock" width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><rect x="3" y="7" width="10" height="7" rx="1.5" fill="#3B3328"/><path d="M5 7V5a3 3 0 0 1 6 0v2" fill="none" stroke="#3B3328" stroke-width="1.8"/></svg>';

/** Откуда берётся ресурс: точки двора и постройки, которые его делают */
function sources(res: ResourceId): string[] {
  const out: string[] = [];
  for (const [id, def] of Object.entries(NODES) as [NodeId, NodeDef][]) {
    const n = def.yield[res];
    if (!n || id === 'stump') continue;
    const how = def.mode === 'hand' ? HOW.hand : HOW[def.tool];
    out.push(`${NODE_NAME[id]} — ${how}, ${n}${def.mode === 'hand' && def.units > 1 ? ` за раз` : ''}`);
  }
  for (const r of Object.values(RECIPES) as RecipeDef[]) {
    if (!('items' in r.gives) || !r.gives.items[res]) continue;
    const from = entries(r.cost).map(([id, k]) => `${k} ${low(ITEM_NAME[id])}`).join(', ');
    out.push(`${BUILDING_NAME[r.building]} — из: ${from}`);
  }
  return out.slice(0, 3);
}

/** Строка под названием: что это за вещь */
function about(recipe: RecipeId): string[] {
  const g = RECIPES[recipe].gives;
  if ('tool' in g) {
    const t = TOOLS[g.tool as ToolId];
    const kind = { axe: 'топор', pickaxe: 'кирка', shovel: 'лопата' }[t.kind];
    const material = ['камень', 'железо', 'сталь'][t.tier];
    return [`${material ? `материал: ${material} · ` : ''}${kind}${t.power ? ` · сила удара ${t.power}` : ''}`, `прочность ${t.durability} ${t.kind === 'shovel' ? 'копок' : 'ударов'}`];
  }
  const out = entries(g.items).map(([id, n]) => `выход: ${n} ${low(ITEM_NAME[id])}`);
  return out;
}

type Tab = keyof typeof TAB_NAME;
const tabOf = (r: RecipeId): Tab => r.slice(0, r.indexOf('_')) as Tab;

export interface CraftWindow {
  open(id: BuildingId): void;
  close(): void;
  readonly current: BuildingId | null;
  /** состояние поменялось снаружи (сбор, стройка) */
  refresh(): void;
}

export function createCraftWindow(layer: HTMLElement, st: Stations, opts: { onClose?: () => void; onUpgrade?: () => void } = {}): CraftWindow {
  const root = document.createElement('div');
  root.className = 'cw';
  root.hidden = true;
  root.setAttribute('role', 'dialog');
  layer.append(root);
  // касания окна не доходят до мира
  root.addEventListener('pointerdown', (e) => e.stopPropagation());

  let id: BuildingId | null = null;
  let tab: Tab = 'tool';
  let pick: RecipeId | 'upgrade' | null = null;
  let count = 1;
  let shownKey = '';
  let timer = 0;

  const recipesOf = (b: BuildingId) => (Object.keys(RECIPES) as RecipeId[]).filter((r) => RECIPES[r].building === b);

  function render(force = false) {
    if (!id) return;
    const bid: BuildingId = id;
    const now = st.now();
    const base = st.base;
    const storage = st.storage;
    const b = base.buildings[id];
    const level = b?.level ?? 0;
    const all = recipesOf(id);
    const tabs = [...new Set(all.map(tabOf))];
    if (!tabs.includes(tab)) tab = tabs[0];
    const list = all.filter((r) => tabOf(r) === tab);
    const broken = !b; // верстак до починки, постройка до конца стройки
    if (pick === null || (pick !== 'upgrade' && !all.includes(pick))) pick = broken ? 'upgrade' : list[0] ?? 'upgrade';
    const slots = schedule(base, id, now);
    const size = queueSize(base, id);
    const ready = Object.entries(b?.ready ?? {}) as [RecipeId, number][];
    const up = st.check(id);
    const building = base.construction?.building === id ? base.construction : null;

    // перерисовка только при перемене; таймеры очереди — каждую секунду
    const key = JSON.stringify([id, tab, pick, count, storage.snapshot(), b, base.construction, base.tutorial, slots.map((s) => Math.ceil((s.endsAt - now) / 1000))]);
    if (!force && key === shownKey) return;
    shownKey = key;

    const status = (r: RecipeId) => {
      const c = canEnqueue(base, storage, r, 1, now);
      if (c.ok) return `${CHECK}можно сделать`;
      if (c.reason === 'no_resources') {
        const lack = entries(RECIPES[r].cost).find(([res, n]) => storage.count(res) < n)!;
        return `${LACK}нет: ${esc(low(ITEM_NAME[lack[0]]))}`;
      }
      return `${LACK}${esc(c.reason === 'low_level' ? levelNeed(RECIPES[r]) : REASON[c.reason])}`;
    };

    // ---- левый лист ----
    const upgradeRow = (() => {
      const next = level + 1;
      if (!BUILDINGS[id][next - 1]) return '';
      const title = broken && !building ? (id === 'workbench' ? 'Починить верстак' : `Построить: ${BUILDING_NAME[id]}`) : `Улучшить до ур. ${next}`;
      const sub = building ? `стройка: ${duration(building.endsAt - now)}` : up.ok ? 'можно' : up.reason === 'no_resources' ? 'не хватает' : REASON[up.reason];
      return `<button type="button" class="cw-row up${pick === 'upgrade' ? ' on' : ''}" data-pick="upgrade">
        <span class="cw-cell">${building ? '<b class="cw-hammer"></b>' : '<svg width="28" height="28" viewBox="0 0 48 48"><use href="#j-build"/></svg>'}</span>
        <span class="cw-row-col"><b>${esc(title)}</b><span>${up.ok && !building ? CHECK : LACK}${esc(sub)}</span></span></button>`;
    })();
    const rows = list.map((r, i) => `<button type="button" class="cw-row${pick === r ? ' on' : ''}${broken ? ' off' : ''}" data-pick="${r}">
        <span class="cw-cell">${pic(r, 36)}</span>
        <span class="cw-row-col"><b>${esc(ITEM_NAME[r])}</b><span>${broken ? `${LACK}${esc(id === 'workbench' ? REASON.not_built : 'идёт стройка')}` : status(r)}</span></span>
        <span class="cw-row-end"><span class="cw-time">${esc(duration(base.tutorial ? 1000 : RECIPES[r].ms / (BUILDINGS[bid][Math.max(level, 1) - 1].speed)))}</span><kbd>${i + 1}</kbd></span>
      </button>`).join('');
    // со склада — то, что идёт в рецепты этой постройки
    const used = new Set(all.flatMap((r) => entries(RECIPES[r].cost).map(([res]) => res)));
    const stock = [...used].map((res) => `<span class="cw-stock" title="${esc(ITEM_NAME[res])}">${pic(res, 28)}<i class="cw-badge">${storage.count(res)}</i></span>`).join('');

    // постройка без рецептов (склад, кухня, станок, кузница): что она такое и уровни
    const info = all.length ? '' : `<p class="cw-note">${esc(BUILDING_NOTE[id])}</p>`;
    const left = `<div class="cw-sheet cw-left">
      ${tabs.length > 1 ? `<div class="cw-tabs"><kbd>Q</kbd>${tabs.map((t) => `<button type="button" class="cw-tab${t === tab ? ' on' : ''}" data-tab="${t}">${esc(TAB_NAME[t])}</button>`).join('')}<kbd>E</kbd></div>` : ''}
      <h2>${esc(BUILDING_NAME[id])} <small>${level ? `ур. ${level}` : building ? 'стройка' : 'сломан'}</small></h2>
      <div class="cw-list">${info}${rows}${upgradeRow}</div>
      ${stock ? `<div class="cw-stock-row"><b>Со склада</b>${stock}</div>` : ''}
    </div>`;

    // ---- правый лист ----
    let right = '';
    const last = !BUILDINGS[id][level];
    if (!all.length && b && (pick !== 'upgrade' || last)) {
      // склад показывает всё, что лежит; остальные — что умеют сейчас
      const items = entries(storage.snapshot());
      right = card(`@${id}`, `${BUILDING_NAME[id]}, ур. ${level}`, [BUILDING_NOTE[id], last ? 'последний уровень' : ''].filter(Boolean)) +
        (id === 'storage'
          ? `<div class="cw-need-head"><b>На складе</b><span>${items.length ? `${items.reduce((n, [, k]) => n + k, 0)} шт.` : 'пусто'}</span></div>
             <div class="cw-all">${items.map(([res, n]) => `<span class="cw-stock" title="${esc(ITEM_NAME[res])}">${pic(res, 28)}<i class="cw-badge">${n}</i></span>`).join('')}</div>`
          : `<p class="cw-note">Рецепты этой постройки появятся на следующем этапе прототипа.</p>`);
    } else if (pick === 'upgrade') {
      const next = level + 1;
      const def = BUILDINGS[id][next - 1];
      const title = broken ? (id === 'workbench' ? 'Починить верстак' : BUILDING_NAME[id]) : `${BUILDING_NAME[id]}, ур. ${next}`;
      const lines = !def ? ['последний уровень'] : [
        base.tutorial && def.tutorial ? 'сразу, пока идёт обучение' : `стройка ${duration(def.ms)}`,
        def.queue ? `очередь ${def.queue}${def.speed !== 1 ? `, скорость ×${def.speed}` : ''}` : '',
      ].filter(Boolean);
      right = card(`@${id}@${next}`, title, lines) +
        (def ? need(def.cost, 1) : '') +
        action(up.ok && !building, building ? `Стройка: ${duration(building.endsAt - now)}` : up.ok ? '' : up.reason === 'no_resources' ? lackOf(def!.cost, 1) : REASON[up.reason] + (up.reason === 'requires' && def?.requires ? `: ${low(BUILDING_NAME[def.requires.building])}` : ''),
          broken ? (id === 'workbench' ? 'Починить' : 'Строить') : 'Улучшить', false, up.ok || !def ? null : def.cost);
    } else if (pick) {
      const r = RECIPES[pick];
      const c = canEnqueue(base, storage, pick, count, now);
      const one = canEnqueue(base, storage, pick, 1, now);
      const why = c.ok ? '' : c.reason === 'no_resources' ? lackOf(r.cost, count) : c.reason === 'low_level' ? levelNeed(r) : REASON[c.reason];
      right = card(pick, ITEM_NAME[pick], [...about(pick), `время ${duration(base.tutorial ? 1000 : r.ms)}`]) +
        need(r.cost, count) +
        action(c.ok, why, 'Сделать', size > 1 && one.ok, c.ok ? null : r.cost);
    }
    const queue = size === 0 ? '' : `<div class="cw-queue">
      <div class="cw-q-head"><b>Очередь</b><span>занято ${slots.length} из ${size}</span></div>
      ${ready.length ? `<div class="cw-ready">${ready.map(([r, n]) => `<span class="cw-stock">${pic(r, 28)}<i class="cw-badge">${n}</i></span>`).join('')}<span>${CHECK}готово</span>
        <button type="button" class="j-btn amber cw-take" data-act="take"><b>Забрать</b></button></div>` : ''}
      ${slots.slice(0, 6).map((s, i) => {
        const k = i === 0 ? Math.min(1, Math.max(0, (now - s.startsAt) / Math.max(1, s.endsAt - s.startsAt))) : 0;
        return `<div class="cw-q">${pic(s.recipe, 22)}<b>${esc(ITEM_NAME[s.recipe])}</b><span class="cw-bar"><i style="width:${(k * 100).toFixed(1)}%"></i></span><span class="cw-time">${esc(duration(s.endsAt - now))}</span></div>`;
      }).join('')}
      ${slots.length > 6 ? `<div class="cw-q more">ещё ${slots.length - 6}</div>` : ''}
      ${slots.length < size && slots.length <= 6 ? '<div class="cw-q free">свободное место</div>' : ''}
    </div>`;

    root.innerHTML = `<div class="cw-cover">
      ${left}
      <div class="cw-rings" aria-hidden="true">${'<i></i>'.repeat(6)}</div>
      <div class="cw-sheet cw-right">${right}${queue}</div>
      <button type="button" class="j-btn dark cw-close" data-act="close" aria-label="Закрыть"><svg width="16" height="16" viewBox="0 0 16 16"><path d="M3 3L13 13M13 3L3 13" stroke="#EFE4CC" stroke-width="2.6" stroke-linecap="round"/></svg><kbd>Esc</kbd></button>
    </div>`;
    root.setAttribute('aria-label', `${BUILDING_NAME[id]}, окно`);
  }

  function card(iconName: string, title: string, lines: string[]) {
    // «@постройка@уровень» — значок постройки нужного уровня
    let face = '';
    if (iconName.startsWith('@')) {
      const [, bId, lv] = iconName.split('@');
      const u = buildingIcon(bId as BuildingId, Number(lv) || st.base.buildings[bId as BuildingId]?.level || 1);
      face = u ? `<img src="${u}" alt="" width="52" height="52">` : pic(bId, 52);
    } else face = pic(iconName, 52);
    return `<div class="cw-card"><span class="cw-cell big">${face}</span><div><h3>${esc(title)}</h3>${lines.map((l) => `<p>${esc(l)}</p>`).join('')}</div></div>`;
  }

  function need(cost: Yield, n: number) {
    const storage = st.storage;
    const cells = entries(cost).map(([res, k]) => {
      const have = storage.count(res), want = k * n;
      const ok = have >= want;
      return `<div class="cw-need${ok ? '' : ' lack'}"><span class="cw-cell">${pic(res, 36)}</span><b>${esc(ITEM_NAME[res])}</b><span>${ok ? CHECK : LACK}нужно ${want} · есть ${have}</span></div>`;
    }).join('');
    return `<div class="cw-need-head"><b>Нужно</b></div><div class="cw-needs">${cells}</div>`;
  }

  function lackOf(cost: Yield, n: number) {
    const lack = entries(cost).filter(([res, k]) => st.storage.count(res) < k * n).map(([res]) => low(ITEM_NAME[res]));
    return `Нет: ${lack.join(', ')}`;
  }

  /** Строка действия: причина слева, количество, кнопка; нет ресурса — записка «Где взять?» */
  // главный янтарь один: «Забрать», если есть готовое, иначе «Сделать», иначе «Показать путь»
  function action(ok: boolean, why: string, label: string, stepper: boolean, cost: Yield | null) {
    const hasReady = !!id && Object.keys(st.base.buildings[id]?.ready ?? {}).length > 0;
    let where = '';
    if (cost) {
      const lack = entries(cost).find(([res, k]) => st.storage.count(res) < k * count);
      if (lack) {
        const res = lack[0];
        const src = sources(res);
        where = `<div class="cw-where"><div class="cw-where-head"><b>Где взять: ${esc(low(ITEM_NAME[res]))}</b>
          <button type="button" class="j-btn ${hasReady ? 'dark' : 'amber'} cw-go" data-act="go" data-res="${res}"><b>Показать путь</b><kbd>R</kbd></button></div>
          ${src.map((s) => `<p>${esc(s)}</p>`).join('') || '<p>Во дворе этого нет</p>'}</div>`;
      }
    }
    const amber = ok && !hasReady;
    return `${where}<div class="cw-act">
      <span class="cw-why">${why ? `${LACK}${esc(why)}` : ''}</span>
      ${stepper ? `<span class="cw-step"><button type="button" class="j-btn dark" data-act="less" aria-label="Меньше">−</button><b>${count}</b><button type="button" class="j-btn dark" data-act="more" aria-label="Больше">+</button></span>` : ''}
      <button type="button" class="j-btn ${ok ? (amber ? 'amber' : 'dark') : 'off'} cw-do" data-act="do" ${ok ? '' : 'aria-disabled="true"'}>${ok ? '' : LOCK}<b>${esc(label)}</b><kbd>Enter</kbd></button>
    </div>`;
  }

  function doIt() {
    if (!id || !pick) return;
    if (pick === 'upgrade') {
      const r = st.upgrade(id);
      if (r.ok) opts.onUpgrade?.();
    } else {
      const r = st.enqueue(pick, count);
      if (r.ok) count = 1;
    }
    render(true);
  }

  root.addEventListener('click', (e) => {
    const t = (e.target as HTMLElement).closest<HTMLElement>('[data-pick],[data-tab],[data-act]');
    if (!t || !id) return;
    if (t.dataset.pick) {
      pick = t.dataset.pick as RecipeId | 'upgrade';
      count = 1;
    } else if (t.dataset.tab) {
      tab = t.dataset.tab as Tab;
      pick = null;
      count = 1;
    } else if (t.dataset.act === 'close') return api.close();
    else if (t.dataset.act === 'do') {
      if (t.getAttribute('aria-disabled')) return;
      return doIt();
    } else if (t.dataset.act === 'take') st.collect(id);
    else if (t.dataset.act === 'more') count = Math.min(count + 1, queueSize(st.base, id) - (st.base.buildings[id]?.queue.length ?? 0) || 1);
    else if (t.dataset.act === 'less') count = Math.max(1, count - 1);
    else if (t.dataset.act === 'go') {
      const res = t.dataset.res as ResourceId;
      api.close();
      if (!st.fetch(res)) console.log('[craft] во дворе нет', res);
      return;
    }
    render(true);
  });

  window.addEventListener('keydown', (e) => {
    if (!id || root.hidden) return;
    if (e.code === 'Escape') {
      e.stopImmediatePropagation();
      api.close();
      return;
    }
    const recipes = recipesOf(id).filter((r) => tabOf(r) === tab);
    const n = Number(e.key);
    if (n >= 1 && n <= recipes.length) pick = recipes[n - 1];
    else if (e.code === 'Enter') return doIt();
    else if (e.code === 'KeyQ' || e.code === 'KeyE') {
      const tabs = [...new Set(recipesOf(id).map(tabOf))];
      tab = tabs[(tabs.indexOf(tab) + (e.code === 'KeyE' ? 1 : tabs.length - 1)) % tabs.length];
      pick = null;
    } else if (e.code === 'KeyR') {
      root.querySelector<HTMLElement>('[data-act="go"]')?.click();
      return;
    } else return;
    e.stopPropagation();
    count = 1;
    render(true);
  }, true);

  const api: CraftWindow = {
    open(next) {
      if (id !== next) {
        pick = null;
        count = 1;
      }
      id = next;
      root.hidden = false;
      document.body.classList.add('cw-open');
      render(true);
      clearInterval(timer);
      timer = window.setInterval(() => render(), 250);
    },
    close() {
      if (!id) return;
      id = null;
      root.hidden = true;
      document.body.classList.remove('cw-open');
      clearInterval(timer);
      opts.onClose?.();
    },
    get current() {
      return id;
    },
    refresh() {
      render();
    },
  };
  return api;
}
