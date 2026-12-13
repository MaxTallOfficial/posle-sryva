// Окно станка, Интерфейс 2.0: макеты ui2 C_craft, C_craft_pc, C_s_queue_full, C_s_repair, C_s_where,
// C_s_build_menu, C_s_build_progress. Постройка с рецептами — на весь экран; без рецептов, сломанная
// или строящаяся — панель справа, двор виден. Цифры — из реестра и sim, здесь только разметка.
import { play } from '../audio';
import './theme.css';
import './craft.css';
import {
  BUILDINGS, MASTER_QUEUE, NODES, RECIPES, RESOURCES, TOOLS, WORKERS, canEnqueue, categoryOf, entries, gearStats, itemLinks, maxDurability,
  queueSize, repairQuote, schedule, slotDurability, wearShare, WORN_SHARE,
  type BuildingId, type Category, type GearSlot, type NodeDef, type NodeId, type RecipeId, type RepairTarget,
  type ResourceId, type ToolId, type Yield,
} from '../sim/index.ts';
import { device } from '../device';
import type { Opened } from '../saveStore';
import { buildingIcon, iconUrl, type Stations } from '../stations';
import { ui } from './hudIcons';
import { counted } from './gain';
import { itemArt, silhouette } from './itemArt';
import { BUILDING_NAME, BUILDING_NOTE, DRY_MASTER, HOW, ITEM_NAME, NODE_NAME, NO_MASTER, REASON, duration, levelNeed } from '../strings';

const low = (t: string) => t.charAt(0).toLowerCase() + t.slice(1);
const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
const num = (n: number) => n.toLocaleString('ru-RU');

const itemName = (id: string) => (ITEM_NAME as Record<string, string>)[id] ?? id;
const tierOf = (id: string) => Math.min(4, TOOLS[id as ToolId]?.tier ?? gearStats(id)?.tier ?? 0);
// у самодельных (тир 0) точка тоже есть — пустая (data-t0)
const tier = (id: string) => `style="--q:var(--ui-tier-${tierOf(id)});--d:${tierOf(id)}"${tierOf(id) ? '' : ' data-t0'}`;

function pic(id: string, size: number) {
  const u = iconUrl(id) ?? itemArt(id);
  return u
    ? `<img src="${u}" alt="" width="${size}" height="${size}" draggable="false">`
    : `<i class="cw-shape" style="width:${size}px;height:${size}px">${silhouette(id, Math.round(size * 0.8))}</i>`;
}

/** Первое, что даёт рецепт, и сколько */
function made(r: RecipeId): { id: string; n: number } {
  const g = RECIPES[r].gives;
  if ('tool' in g) return { id: g.tool, n: 1 };
  const [id, n] = entries(g.items)[0];
  return { id, n: n! };
}

/** Подписи costAny — «любые вещи с таким началом ключа» */
const ANY: Record<string, string> = { crop_: 'Любые культуры' };
const anyName = (prefix: string) => ANY[prefix] ?? 'Любые';
const anyOfRecipe = (r: RecipeId) => Object.entries(RECIPES[r].costAny ?? {});

type Tab = Category | 'repair';
const TAB_ORDER: Tab[] = ['weapons', 'gear', 'tools', 'parts', 'materials', 'food', 'harvest', 'repair'];
const TAB: Record<Tab, string> = {
  weapons: 'Оружие', gear: 'Броня', tools: 'Инструменты', parts: 'Детали', materials: 'Материалы',
  food: 'Расходники', harvest: 'Урожай', repair: 'Ремонт',
};
const tabOf = (r: RecipeId): Tab => categoryOf(made(r).id as ResourceId);

type Stat = [label: string, value: number];
/** Свойства вещи для сравнения «Сейчас / Будет» */
function stats(id: string): Stat[] {
  const t = TOOLS[id as ToolId];
  if (t) return ([['Сила удара', t.power], ['Прочность', t.durability]] as Stat[]).filter(([, v]) => v);
  const g = gearStats(id);
  if (!g) return [];
  return ([
    ['Урон', g.dmg], ['Магазин', g.mag], [g.mag ? 'Выстрелов в секунду' : 'Ударов в секунду', g.rate], ['Дальность, м', g.range],
    ['Защита', g.armor], ['Скорость', g.speed], ['Ячейки', g.slots], ['Прочность', g.durability],
  ] as [string, number | undefined][]).filter((x): x is Stat => x[1] !== undefined && x[1] !== 0);
}

// «Где взять?» склада и гардероба: main.ts открывает окно только по постройке, а какую вещь искали — говорит окно, откуда пришли
let aimed: string | null = null;
/** Выбрать рецепт этой вещи, когда окно станка откроют следующим; null — снять. */
export function aimCraft(item: string | null): void {
  aimed = item;
}

export interface CraftWindow {
  open(id: BuildingId): void;
  close(): void;
  readonly current: BuildingId | null;
  /** состояние поменялось снаружи (сбор, стройка) */
  refresh(): void;
}

interface Mend {
  target: RepairTarget;
  id: string;
  left: number;
  max: number;
  /** идёт прямо сейчас: сколько осталось */
  until: number | null;
}

const LOCK = '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><rect x="2" y="6" width="10" height="7" fill="currentColor"/><path d="M4 6V4a3 3 0 0 1 6 0v2" fill="none" stroke="currentColor" stroke-width="1.8"/></svg>';

export function createCraftWindow(
  layer: HTMLElement,
  st: Stations,
  // save нужен для вкладки «Ремонт», кредитов в шапке и сравнения с надетым
  // master — «Нужен кузнец/медик»: открыть станок сборки на этой роли
  opts: { onClose?: () => void; onUpgrade?: () => void; save?: Opened; master?: (building: BuildingId) => void } = {},
): CraftWindow {
  const root = document.createElement('div');
  root.className = 'cw';
  root.hidden = true;
  root.setAttribute('role', 'dialog');
  layer.append(root);
  // касания окна не доходят до мира; пока палец на кнопке, перерисовка по таймеру ждёт
  let held = false;
  root.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    held = true;
  });
  for (const type of ['pointerup', 'pointercancel']) window.addEventListener(type, () => (held = false), true);

  let id: BuildingId | null = null;
  let tab: Tab | null = null;
  let pick: RecipeId | 'upgrade' | null = null;
  let fix = 0;
  let count = 1;
  let where: ResourceId | null = null;
  let shownKey = '';
  let shownTab: Tab | null = null;
  let shownPick: RecipeId | 'upgrade' | null = null;
  let timer = 0;

  const recipesOf = (b: BuildingId) => (Object.keys(RECIPES) as RecipeId[]).filter((r) => RECIPES[r].building === b);
  const levelOf = (b: BuildingId) => st.base.buildings[b]?.level ?? 0;
  const needLevel = (r: RecipeId) => Math.min(RECIPES[r].level ?? 1, BUILDINGS[RECIPES[r].building].length);
  const timeOf = (r: RecipeId) => duration(st.base.tutorial ? 1000 : RECIPES[r].ms / BUILDINGS[id!][Math.max(levelOf(id!), 1) - 1].speed);
  const nextDef = () => BUILDINGS[id!][levelOf(id!)];

  function mends(): Mend[] {
    const s = opts.save?.shelter;
    if (!s || !id) return [];
    const now = st.now();
    const here = (item: string) => Object.hasOwn(RECIPES, item) && RECIPES[item as RecipeId].building === id;
    const job = s.repair;
    const until = (t: RepairTarget) => {
      if (!job || job.endsAt <= now) return null;
      const same = 'tool' in t ? 'tool' in job && job.tool === t.tool : 'slot' in t ? 'slot' in job && job.slot === t.slot : 'item' in job && job.item === t.item;
      return same ? job.endsAt - now : null;
    };
    const out: Mend[] = [];
    const add = (target: RepairTarget, item: string, left: number, max: number) => {
      // срок вышел: вещь уже целая, sim запишет это при следующем действии
      const done = job && job.endsAt <= now && job.key === item;
      if (!done && left < max && here(item)) out.push({ target, id: item, left: Math.floor(left), max, until: until(target) });
    };
    for (const slot of Object.keys(s.wardrobe.equipped) as GearSlot[]) {
      const d = slotDurability(s, slot);
      if (d) add({ slot }, s.wardrobe.equipped[slot]!, d.left, d.max);
    }
    for (const item of Object.keys(s.wardrobe.worn)) {
      const max = maxDurability(item);
      if (max !== undefined) add({ item }, item, wearShare(s, item) * max, max);
    }
    s.base.tools.forEach((t, i) => add({ tool: i }, t.def, t.left, TOOLS[t.def].durability));
    return out;
  }

  /** Что сейчас у героя того же вида: надетое, а из инструментов — лучший */
  function current(item: string): string | null {
    const t = TOOLS[item as ToolId];
    if (t) {
      const same = st.base.tools.filter((x) => TOOLS[x.def].kind === t.kind);
      return same.sort((a, b) => TOOLS[b.def].tier - TOOLS[a.def].tier)[0]?.def ?? null;
    }
    const eq = opts.save?.shelter.wardrobe.equipped;
    if (!eq) return null;
    const arm = /^ar_[a-z]+_(helm|body|boots)$/.exec(item);
    if (arm) return eq[arm[1] as 'helm' | 'body' | 'boots'] ?? null;
    if (/^bp_/.test(item)) return eq.pack ?? null;
    if (/^(wpn_|gun_)/.test(item)) return eq.weapon1 ?? null;
    return null;
  }

  // ---------- куски разметки ----------
  const closeButton = (act: string, label: string) => `<button type="button" class="cw-ico" data-act="${act}" aria-label="${label}">${ui('close', 16)}</button>`;

  /** costAny рецепта: сколько нужно и сколько таких вещей всего на складе */
  function anyCost(r: RecipeId, n: number) {
    return anyOfRecipe(r).map(([prefix, k]) => {
      const ids = (Object.keys(RESOURCES) as ResourceId[]).filter((x) => x.startsWith(prefix));
      return { prefix, id: ids[0], want: k * n, have: ids.reduce((sum, x) => sum + st.storage.count(x), 0) };
    });
  }

  function table(cost: Yield, n: number, recipe?: RecipeId) {
    const rows = entries(cost).map(([res, k]) => {
      const have = st.storage.count(res), want = k! * n, lack = have < want;
      return `<div class="cw-tr mat${lack ? ' lack' : ''}"><span>${pic(res, 22)}<span class="cw-what"><em>${esc(ITEM_NAME[res])}</em>${lack ? `<button type="button" class="cw-link" data-act="where" data-res="${res}" data-want="${want}">Где взять?</button>` : ''}</span></span><span class="m">${num(want)}</span><b class="m">${num(have)}</b></div>`;
    }).join('');
    const any = (recipe ? anyCost(recipe, n) : []).map((a) => `<div class="cw-tr mat${a.have < a.want ? ' lack' : ''}"><span>${pic(a.id, 22)}<span class="cw-what"><em>${esc(anyName(a.prefix))}</em></span></span><span class="m">${num(a.want)}</span><b class="m">${num(a.have)}</b></div>`).join('');
    return `<div class="cw-table"><div class="cw-tr mat head"><span>Материалы</span><span>Нужно</span><span>Есть</span></div>${rows}${any}</div>`;
  }

  function statsTable(item: string) {
    const will = stats(item);
    if (!will.length) return '';
    const cur = current(item);
    const now = cur ? new Map(stats(cur)) : null;
    const rows = will.map(([label, v]) => {
      const was = now?.get(label);
      const tone = was === undefined ? '' : v > was ? ' up' : v < was ? ' down' : ' same';
      return `<div class="cw-tr stat${now ? '' : ' one'}"><span>${label}</span>${now ? `<span class="m">${was === undefined ? '—' : num(was)}</span>` : ''}<b class="m${tone}">${num(v)}</b></div>`;
    }).join('');
    return `<div class="cw-table"><div class="cw-tr stat head${now ? '' : ' one'}"><span>Свойства</span>${now ? '<span>Сейчас</span><span>Будет</span>' : '<span></span>'}</div>${rows}</div>`;
  }

  function goButton(act: string, label: string, ok: boolean) {
    return `<button type="button" class="cw-go" data-act="${act}"${ok ? '' : ' disabled'}>${label}</button>`;
  }

  /** Стройка, починка, улучшение: общее тело боковой панели и правой колонки */
  function upgradeBody() {
    const bid = id!;
    const base = st.base;
    const c = base.construction;
    const now = st.now();
    if (c?.building === bid) {
      const k = Math.min(1, Math.max(0, (now - c.startedAt) / Math.max(1, c.endsAt - c.startedAt)));
      return `<div class="cw-scroll"><p class="cw-h3">Строится</p><div class="cw-left-row"><span>Осталось</span><b>${duration(c.endsAt - now)}</b></div>
        <div class="cw-bar big"><i style="width:${(k * 100).toFixed(1)}%"></i></div></div>`;
    }
    const level = levelOf(bid);
    const def = nextDef();
    const note = recipesOf(bid).length ? '' : `<p class="cw-note">${esc(BUILDING_NOTE[bid])}</p>`;
    if (!def) return `<div class="cw-scroll">${note}<p class="cw-h3">Последний уровень</p></div>`;
    const up = st.check(bid);
    const broken = !level;
    const label = !broken ? 'Улучшить' : bid === 'workbench' ? 'Починить' : 'Построить';
    let status = '';
    if (!up.ok) {
      if (up.reason === 'builder_busy' && c) status = `Строитель занят, ещё ${duration(c.endsAt - now)}`;
      else if (up.reason === 'requires' && def.requires) status = `Нужен ${low(BUILDING_NAME[def.requires.building])} ур. ${def.requires.level}`;
      else if (up.reason !== 'no_resources') status = REASON[up.reason];
    }
    return `<div class="cw-scroll">${note}
        <div class="cw-up-head"><p class="cw-h3">${broken ? label : `До ур. ${level + 1}`}</p><span>Время: ${base.tutorial && def.tutorial ? 'сразу' : duration(def.ms)}</span></div>
        ${table(def.cost, 1)}
      </div>
      <div class="cw-act">${goButton('build', label, up.ok)}</div>
      ${status ? `<p class="cw-status">${esc(status)}</p>` : ''}`;
  }

  function sidePanel() {
    const bid = id!;
    const level = levelOf(bid);
    return `<section class="cw-panel">
      <header class="cw-p-head"><h2>${esc(BUILDING_NAME[bid])}</h2>${level ? `<span>ур. ${level}</span>` : ''}${closeButton('close', 'Закрыть')}</header>
      ${upgradeBody()}
    </section>`;
  }

  function wherePanel(res: ResourceId, want: number) {
    const srcs = itemLinks(res).from;
    const nodes = srcs.filter((s) => s.kind === 'node' && s.node !== 'stump').map((s) => {
      const def = (NODES as Record<NodeId, NodeDef>)[(s as { node: NodeId }).node];
      return `${NODE_NAME[(s as { node: NodeId }).node]} — ${def.mode === 'hand' ? HOW.hand : HOW[def.tool]}`;
    });
    const row = (title: string, sub: string, end = '', off = false) => `<div class="cw-src${off ? ' off' : ''}"><div><b>${esc(title)}</b><span>${esc(sub)}</span></div>${end}</div>`;
    const rows = nodes.length ? [row('Во дворе', nodes.join(', '), `<button type="button" class="cw-btn" data-act="go" data-res="${res}">Показать путь</button>`)] : [];
    for (const s of srcs) {
      if (s.kind === 'recipe') {
        const built = !!st.base.buildings[s.building];
        const cost = [...entries(RECIPES[s.recipe].cost).map(([r, k]) => counted(r, k!)),
          ...anyOfRecipe(s.recipe).map(([prefix, k]) => `${low(anyName(prefix))} ×${num(k)}`)].join(', ');
        rows.push(row(s.name, `Из: ${cost}`,
          built ? `<button type="button" class="cw-btn" data-act="make" data-recipe="${s.recipe}">Открыть</button>` : `<span class="cw-locked">${ui('lock', 16)}Не построено</span>`, !built));
      } else if (s.kind === 'crop') rows.push(row(s.name, 'Урожай с грядки'));
      else if (s.kind === 'trade') rows.push(row(s.name, 'Можно купить'));
    }
    return `<div class="cw-veil" data-act="unwhere"></div>
      <section class="cw-panel where" aria-label="Где взять: ${esc(low(ITEM_NAME[res]))}">
        <header class="cw-w-head">${pic(res, 44)}<div><h2>${esc(ITEM_NAME[res])}</h2><span>Нужно ${num(want)} · есть ${num(st.storage.count(res))}</span></div>${closeButton('unwhere', 'Закрыть')}</header>
        <div class="cw-scroll" data-scroll="where">${rows.join('') || '<p class="cw-note">Во дворе этого нет</p>'}</div>
      </section>`;
  }

  let whereWant = 0;

  function fullWindow() {
    const bid = id!;
    const pc = !device.touch;
    const now = st.now();
    const base = st.base;
    const level = levelOf(bid);
    const all = recipesOf(bid);
    const broken = mends();
    const tabs = [...new Set<Tab>([...all.map(tabOf), ...(broken.length ? ['repair' as const] : [])])]
      .sort((a, b) => TAB_ORDER.indexOf(a) - TAB_ORDER.indexOf(b));
    if (!tab || !tabs.includes(tab)) tab = all.length ? tabOf(all[0]) : tabs[0];
    const list = all.filter((r) => tabOf(r) === tab);
    const open = list.filter((r) => needLevel(r) <= level);
    if (pick === null || (pick !== 'upgrade' && !list.includes(pick))) pick = open[0] ?? list[0] ?? 'upgrade';
    // у мастерской очередь задаёт мастер, а не уровень постройки
    const shop = Object.values(WORKERS).some((w) => w.workshop === bid);
    const size = shop && queueSize(base, bid) ? MASTER_QUEUE : queueSize(base, bid);
    const slots = schedule(base, bid, now);
    const ready = Object.entries(base.buildings[bid]?.ready ?? {}) as [RecipeId, number][];
    const next = nextDef();
    const c = base.construction?.building === bid ? base.construction : null;

    // --- готовое и очередь ---
    const readyRow = (r: RecipeId, n: number, more: number) => `<div class="cw-ready">${pic(made(r).id, 32)}<div><span>Готово</span><b>${esc(itemName(made(r).id))}${n * made(r).n > 1 ? ` ×${num(n * made(r).n)}` : ''}${more ? ` и ещё ${more}` : ''}</b></div><button type="button" class="cw-take" data-act="take">Забрать</button></div>`;
    const bar = (k: number) => `<div class="cw-bar"><i style="width:${(k * 100).toFixed(1)}%"></i></div>`;
    const progress = slots[0] ? Math.min(1, Math.max(0, (now - slots[0].startsAt) / Math.max(1, slots[0].endsAt - slots[0].startsAt))) : 0;
    const left = slots[0] ? duration(slots[0].endsAt - now) : '';
    // счётчик — только незаконченное; готовое идёт отдельной строкой «Готово»
    const counter = `Очередь ${slots.length} из ${size}`;
    const queueLine = size ? `<p class="cw-qn cw-qline">${counter}</p>` : '';
    const queueRow = () => {
      if (!slots.length) return queueLine;
      const shown = slots.slice(0, slots.length > 5 ? 4 : 5);
      return `<div class="cw-queue"><span class="cw-q-head"><span>Очередь</span><b>${slots.length} из ${size}</b><span>ещё ${left}</span></span>${shown.map((s, i) => `<span class="cw-slot"><button type="button" data-pick="${s.recipe}" data-k="q${i}" class="${i === 0 ? 'on' : ''}" aria-label="${esc(itemName(made(s.recipe).id))}">${pic(made(s.recipe).id, 34)}</button>${i === 0 ? bar(progress) : ''}</span>`).join('')}${slots.length > shown.length ? `<em>+${slots.length - shown.length}</em>` : ''}</div>`;
    };
    const pcQueue = () => {
      const done = ready.map(([r, n]) => `<div class="cw-qr">${pic(made(r).id, 36)}<div><small>Готово</small><span>${esc(itemName(made(r).id))}${n * made(r).n > 1 ? ` ×${num(n * made(r).n)}` : ''}</span></div><button type="button" class="cw-take light" data-act="take">Забрать</button></div>`).join('');
      const wait = slots.slice(0, 6).map((s, i) => `<div class="cw-qr">${pic(made(s.recipe).id, 36)}<div><span>${esc(itemName(made(s.recipe).id))}</span>${i === 0 ? bar(progress) : ''}</div><em>ещё ${duration(s.endsAt - now)}</em></div>`).join('');
      return `${done}${size ? `<p class="cw-qn">${counter}</p>` : ''}${wait}${slots.length > 6 ? `<p class="cw-qn">и ещё ${slots.length - 6}</p>` : ''}`;
    };

    // --- рецепты ---
    const cell = (r: RecipeId) => {
      const closed = needLevel(r) > level;
      const lack = !closed && (entries(RECIPES[r].cost).some(([res, k]) => st.storage.count(res) < k!) || anyCost(r, 1).some((a) => a.have < a.want));
      return `<button type="button" class="cw-cell${pick === r ? ' on' : ''}${lack ? ' lack' : ''}${closed ? ' closed' : ''}" data-pick="${r}" data-k="${r}" aria-label="${esc(itemName(made(r).id))}" aria-pressed="${pick === r}" ${tier(made(r).id)}>${pic(made(r).id, 44)}${closed ? ui('lock', 14) : ''}</button>`;
    };
    const tile = (title: string, sub: string, icon: 'lock' | null) => `<button type="button" class="cw-tile${pick === 'upgrade' ? ' on' : ''}" data-pick="upgrade" data-k="upgrade">${icon ? ui(icon, 14) : ''}<span>${esc(title)}<br>${esc(sub)}</span></button>`;
    const closedLevels = [...new Set(list.filter((r) => needLevel(r) > level).map(needLevel))].sort();
    const lockTitle = (lv: number) => {
      const t = levelNeed({ building: bid, level: lv });
      const i = t.indexOf(' ');
      return [t.slice(0, i), t.slice(i + 1)] as const;
    };
    const upTile = next && !closedLevels.includes(level + 1) ? tile(c ? 'Строится' : 'Улучшить', c ? duration(c.endsAt - now) : `до ур. ${level + 1}`, null) : '';
    let recipes: string;
    if (pc) {
      const levels = [...new Set(list.map(needLevel))].sort();
      recipes = levels.map((lv) => {
        const head = lv > level ? `${ui('lock', 14)}${esc(levelNeed({ building: bid, level: lv }))}` : `Ур. ${lv}`;
        return `<div class="cw-group"><p>${head}</p><div>${list.filter((r) => needLevel(r) === lv).map(cell).join('')}</div></div>`;
      }).join('') + (next ? `<div class="cw-group"><p>&nbsp;</p><div>${tile(c ? 'Строится' : 'Улучшить', c ? duration(c.endsAt - now) : `до ур. ${level + 1}`, null)}</div></div>` : '');
      recipes = `<div class="cw-groups" data-scroll="list">${recipes}</div>`;
    } else {
      // ближайшая плитка уровня — вне прокрутки, край экрана её не режет
      const [pinned = '', ...rest] = [...closedLevels.map((lv) => tile(...lockTitle(lv), 'lock')), upTile].filter(Boolean);
      recipes = `<div class="cw-ribrow"><div class="cw-ribbon" data-scroll="list">${open.map(cell).join('')}${rest.join('')}</div>${pinned}</div>`;
    }

    // --- крупный вид ---
    let view = '';
    let title = '';
    let info = '';
    let body = '';
    if (tab === 'repair') {
      fix = Math.min(fix, broken.length - 1);
    } else if (pick === 'upgrade') {
      const lv = next ? level + 1 : level;
      const u = buildingIcon(bid, lv);
      view = u ? `<img src="${u}" alt="">` : '';
      title = BUILDING_NAME[bid];
    } else {
      const m = made(pick);
      view = pic(m.id, pc ? 280 : 120);
      title = itemName(m.id);
    }
    const viewer = `<div class="cw-view" ${pick === 'upgrade' ? '' : tier(made(pick!).id)}>${view}</div>`;

    let side = '';
    if (tab === 'repair') side = '';
    else if (pick === 'upgrade') side = `<h2>${esc(title)}</h2>${upgradeBody()}`;
    else {
      const r = RECIPES[pick];
      const m = made(pick);
      const got = canEnqueue(base, st.storage, pick, count, now);
      const room = Math.max(1, size - (base.buildings[bid]?.queue.length ?? 0));
      const meta = `<div class="cw-meta"><i class="cw-dots" ${tier(m.id)}></i>${pc ? '' : `<span>Время: ${timeOf(pick)}</span>`}</div>`;
      const out = m.n > 1 ? `<p class="cw-note">Получится: ${num(m.n * count)}</p>` : '';
      const stepper = size > 1
        ? `<div class="cw-step"><button type="button" data-act="less" data-k="less" aria-label="Меньше"${count > 1 ? '' : ' disabled'}>−</button><b class="m">${count}</b><button type="button" data-act="more" data-k="more" aria-label="Больше"${count < room ? '' : ' disabled'}>+</button></div>`
        : '';
      // «Нужен кузнец» — кнопка к станку, а не строка (макет C_s_forge_nomaster)
      const need = got.ok ? undefined : got.reason === 'no_master' ? NO_MASTER[r.building] : got.reason === 'no_charge' ? DRY_MASTER[r.building] : undefined;
      const hire = need && opts.master
        ? `<button type="button" class="cw-hire" data-act="master" data-k="master">${!got.ok && got.reason === 'no_charge' ? '' : LOCK}${need}</button>` : '';
      let note = '';
      if (!got.ok && !hire) {
        if (got.reason === 'queue_full') note = slots.length && !ready.length ? `<b>Очередь полна.</b> Место через ${left}` : `<b>${REASON.queue_full}.</b>${left ? ` Место через ${left}` : ''}`;
        else if (got.reason === 'low_level') note = esc(levelNeed(r));
        else if (got.reason !== 'no_resources') note = got.reason === 'no_master' ? NO_MASTER[r.building] ?? REASON.no_master : REASON[got.reason];
      }
      const noteHtml = note ? `<p class="cw-status">${note}</p>` : '';
      if (pc) {
        info = `<div class="cw-info"><h2>${esc(title)}</h2>${meta}<div class="cw-tierline" ${tier(m.id)}></div>${statsTable(m.id)}${out}</div>`;
        body = `${table(r.cost, count, pick)}<div class="cw-time"><span>Время: ${timeOf(pick)}</span>${stepper}</div><div class="cw-act">${hire}${goButton('do', 'Сделать', got.ok)}</div>${noteHtml}
          ${pcQueue()}`;
        side = `<div class="cw-scroll" data-scroll="side">${body}</div>`;
      } else {
        side = `<div class="cw-scroll" data-scroll="side"><h2>${esc(title)}</h2>${meta}${statsTable(m.id)}${out}${table(r.cost, count, pick)}</div>
          <div class="cw-act">${hire || stepper}${goButton('do', 'Сделать', got.ok)}</div>${noteHtml}`;
      }
    }

    // --- ремонт ---
    let mid: string;
    if (tab === 'repair') {
      const rows = broken.map((m, i) => {
        const worn = m.left / m.max < WORN_SHARE;
        return `<button type="button" class="cw-mend${i === fix ? ' on' : ''}${worn ? ' worn' : ''}" data-fix="${i}" data-k="fix${i}" aria-pressed="${i === fix}">
          <span class="cw-cell" ${tier(m.id)}>${pic(m.id, 40)}</span>
          <span><b>${esc(itemName(m.id))}</b><span>Прочность ${num(m.left)} из ${num(m.max)}</span><span class="cw-dur"><i style="width:${((m.left / m.max) * 100).toFixed(1)}%"></i></span></span>
          ${m.until !== null ? `<em>Чинится, ещё ${duration(m.until)}</em>` : worn ? '<em class="warn">На износе</em>' : ''}</button>`;
      }).join('');
      mid = `<div class="cw-mends" data-scroll="list">${rows}</div>${pc ? '' : queueLine}`;
      const m = broken[fix];
      const s = opts.save!.shelter;
      const q = repairQuote(s, m.target);
      const busy = !!s.repair && s.repair.endsAt > now;
      let status = '';
      if (m.until !== null) status = `Чинится, ещё ${duration(m.until)}`;
      else if (busy) status = `Чинится другая вещь, ещё ${duration(s.repair!.endsAt - now)}`;
      else if (!q.ok && q.reason === 'no_station') status = levelNeed(RECIPES[m.id as RecipeId]);
      // цену показываем и когда чинить пока нельзя
      const quote = q.ok ? q : repairQuote({ ...s, repair: null }, m.target);
      const ok = !busy && q.ok && entries(q.cost).every(([res, k]) => st.storage.count(res) >= k!);
      side = `<div class="cw-scroll" data-scroll="side"><h2>${esc(itemName(m.id))}</h2>
          <p class="cw-h3">Прочность <s>${num(m.left)}</s> → <ins>${num(m.max)}</ins></p>
          <div class="cw-dur big"><i style="width:${((m.left / m.max) * 100).toFixed(1)}%"></i></div>
          ${quote.ok ? `${table(quote.cost, 1)}<p class="cw-dim">Время: ${duration(quote.ms)}</p>` : ''}</div>
        <div class="cw-act">${goButton('mend', 'Починить', ok)}</div>${status ? `<p class="cw-status">${esc(status)}</p>` : ''}`;
    } else if (pc) {
      mid = `${viewer}${recipes}`;
    } else {
      const strip = (ready.length ? readyRow(ready[0][0], ready[0][1], ready.length - 1) : '') + queueRow();
      mid = `${viewer}${strip}${recipes}`;
    }

    // --- шапка ---
    const credits = opts.save ? `<span class="cw-cr">${ui('coin', 18)}<b class="m">${num(opts.save.shelter.credits)}</b></span>` : '';
    const nav = tabs.length > 1
      ? `<div class="cw-tabwrap"><nav class="cw-tabs" role="tablist" data-scroll="tabs">${pc ? '<kbd>Q</kbd>' : ''}${tabs.map((t) => {
          const label = t === 'gear' && all.some((r) => tabOf(r) === 'gear' && !made(r).id.startsWith('ar_')) ? 'Снаряжение' : TAB[t];
          return `<button type="button" role="tab" data-tab="${t}" data-k="tab-${t}" data-label="${label}" aria-selected="${t === tab}">${label}</button>`;
        }).join('')}${pc ? '<kbd>E</kbd>' : ''}</nav></div>`
      : '';
    const keys = pc
      ? `<footer class="cw-keys"><span><kbd>Esc</kbd> Назад</span>${tabs.length > 1 ? '<span><kbd>Q</kbd><kbd>E</kbd> Вкладки</span>' : ''}<span><kbd>←</kbd><kbd>→</kbd> Выбрать</span><span><kbd>Enter</kbd> ${tab === 'repair' ? 'Починить' : 'Сделать'}</span></footer>`
      : '';

    return `<header class="cw-top">
        <button type="button" class="cw-ico cw-back" data-act="close" aria-label="Назад">${ui('back', 18)}</button>
        <div class="cw-title"><h1>${esc(BUILDING_NAME[bid])}</h1><span>ур. ${level}</span></div>
        ${nav}
        <div class="cw-right">${credits}${closeButton('close', 'Закрыть')}</div>
      </header>
      <div class="cw-main${tab === 'repair' ? ' mending' : ''}">
        <div class="cw-mid">${mid}</div>
        ${info}
        <aside class="cw-side">${side}</aside>
      </div>${keys}`;
  }

  function render(force = false) {
    if (!id) return;
    if (!force && held) return;
    const bid: BuildingId = id;
    const now = st.now();
    const base = st.base;
    const full = !!base.buildings[bid] && recipesOf(bid).length > 0;
    const s = opts.save?.shelter;

    // перерисовка только при перемене; таймеры — каждую секунду
    const sec = (ms: number) => Math.ceil(ms / 1000);
    const key = JSON.stringify([
      bid, tab, pick, fix, count, where, device.touch, st.storage.snapshot(), base.buildings[bid], base.construction, base.tutorial, base.tools,
      s && [s.credits, s.wardrobe.equipped, s.wardrobe.left, s.repair && sec(s.repair.endsAt - now)],
      schedule(base, bid, now).map((x) => sec(x.endsAt - now)), base.construction && sec(base.construction.endsAt - now),
    ]);
    if (!force && key === shownKey) return;
    shownKey = key;

    const scroll = new Map([...root.querySelectorAll<HTMLElement>('[data-scroll]')].map((el) => [el.dataset.scroll!, [el.scrollLeft, el.scrollTop]]));
    const focus = root.contains(document.activeElement) ? (document.activeElement as HTMLElement).dataset.k : undefined;

    root.classList.toggle('pc', !device.touch);
    root.classList.toggle('side', !full);
    root.innerHTML = (full ? fullWindow() : sidePanel()) + (where ? wherePanel(where, whereWant) : '');
    root.setAttribute('aria-label', BUILDING_NAME[bid]);

    for (const el of root.querySelectorAll<HTMLElement>('[data-scroll]')) {
      const at = scroll.get(el.dataset.scroll!);
      if (at) [el.scrollLeft, el.scrollTop] = at;
    }
    // выбранные вкладка и ячейка ленты всегда видны; у обрезанного ряда края гаснут
    const seen = { block: 'nearest', inline: 'nearest' } as const;
    if (tab !== shownTab) root.querySelector('[aria-selected="true"]')?.scrollIntoView(seen);
    if (pick !== shownPick || tab !== shownTab) root.querySelector('.cw-ribbon .on')?.scrollIntoView(seen);
    shownTab = tab;
    shownPick = pick;
    root.querySelectorAll<HTMLElement>('.cw-tabs, .cw-ribbon').forEach(fade);
    if (focus) root.querySelector<HTMLElement>(`[data-k="${focus}"]`)?.focus({ preventScroll: true });
  }

  function choose(next: RecipeId | 'upgrade') {
    pick = next;
    count = 1;
    if (next !== 'upgrade') tab = tabOf(next);
  }

  function act(el: HTMLElement) {
    if (!id) return;
    const what = el.dataset.act;
    if (what === 'close') return api.close();
    if (what === 'master') {
      const building = id;
      api.close();
      return opts.master?.(building);
    }
    if (what === 'do' && pick && pick !== 'upgrade') {
      if (st.enqueue(pick, count).ok) count = 1;
    } else if (what === 'build') {
      if (st.upgrade(id).ok) opts.onUpgrade?.();
    } else if (what === 'mend') {
      const m = mends()[fix];
      if (m) opts.save!.act({ t: 'repair', target: m.target });
    } else if (what === 'take') st.collect(id);
    else if (what === 'more') count++;
    else if (what === 'less') count = Math.max(1, count - 1);
    else if (what === 'where') {
      where = el.dataset.res as ResourceId;
      whereWant = Number(el.dataset.want);
    } else if (what === 'unwhere') where = null;
    else if (what === 'make') {
      const r = el.dataset.recipe as RecipeId;
      api.open(RECIPES[r].building);
      choose(r);
    } else if (what === 'go') {
      // нет точки во дворе — панель остаётся
      if (st.fetch(el.dataset.res as ResourceId)) return api.close();
      el.textContent = 'Во дворе нет';
      return;
    }
    render(true);
  }

  root.addEventListener('click', (e) => {
    const t = (e.target as HTMLElement).closest<HTMLElement>('[data-pick],[data-tab],[data-fix],[data-act]');
    if (!t || !id || (t as HTMLButtonElement).disabled) return;
    if (t.dataset.act) return act(t);
    if (t.dataset.pick) choose(t.dataset.pick as RecipeId | 'upgrade');
    else if (t.dataset.fix) fix = Number(t.dataset.fix);
    else if (t.dataset.tab) {
      if (t.dataset.tab !== tab) void play('ui_tab');
      tab = t.dataset.tab as Tab;
      pick = null;
      count = 1;
      fix = 0;
    }
    render(true);
  });
  const fade = (el: HTMLElement) => {
    el.classList.toggle('more-l', el.scrollLeft > 2);
    el.classList.toggle('more-r', el.scrollLeft + el.clientWidth < el.scrollWidth - 2);
  };
  root.addEventListener('scroll', (e) => {
    const el = e.target as HTMLElement;
    if (el.matches('.cw-tabs, .cw-ribbon')) fade(el);
  }, true);

  window.addEventListener('keydown', (e) => {
    if (!id || root.hidden) return;
    const click = (sel: string) => root.querySelector<HTMLButtonElement>(sel)?.click();
    if (e.code === 'Escape') {
      e.stopImmediatePropagation();
      if (where) {
        where = null;
        render(true);
      } else api.close();
      return;
    }
    if (where) return;
    if (e.code === 'Enter') click('.cw-go');
    else if (e.code === 'KeyR') click('[data-act="where"]');
    else if (e.code === 'KeyQ' || e.code === 'KeyE') {
      const tabs = [...root.querySelectorAll<HTMLElement>('[data-tab]')];
      const at = tabs.findIndex((x) => x.dataset.tab === tab);
      tabs[(at + (e.code === 'KeyE' ? 1 : tabs.length - 1)) % tabs.length]?.click();
    } else {
      const list = [...root.querySelectorAll<HTMLElement>(tab === 'repair' ? '[data-fix]' : '.cw-cell[data-pick]')];
      const at = list.findIndex((x) => x.classList.contains('on'));
      const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.code];
      const n = Number(e.key);
      if (step) list[(Math.max(at, 0) + step + list.length) % list.length]?.click();
      else if (n >= 1 && n <= list.length) list[n - 1].click();
      else return;
    }
    e.preventDefault();
    e.stopPropagation();
  }, true);

  device.onChange(() => render(true));

  const api: CraftWindow = {
    open(next) {
      if (id !== next) {
        tab = null;
        pick = null;
        count = 1;
        fix = 0;
      }
      where = null;
      id = next;
      root.hidden = false;
      document.body.classList.add('cw-open');
      const sought = aimed && recipesOf(next).find((r) => {
        const gives = RECIPES[r].gives;
        return 'items' in gives ? aimed! in gives.items : gives.tool === aimed;
      });
      if (sought) {
        choose(sought);
        shownPick = shownTab = null; // и докрутить до него, даже если он уже был выбран
      }
      render(true);
      clearInterval(timer);
      timer = window.setInterval(() => render(), 250);
    },
    close() {
      if (!id) return;
      id = null;
      where = null;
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
