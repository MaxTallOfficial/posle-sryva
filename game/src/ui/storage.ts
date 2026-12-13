// Окно «Склад», Интерфейс 2.0, вариант C: ui-lab/ui2 C_storage, _sort, _select и их _pc.
// Сверху название и разделы с сортировкой, слева сетка вещей, справа выбранная вещь и продажа; в режиме выбора — продажа пачкой.
// Показано только то, что есть в sim. Продажа — тем же действием, что у торговца (trade_sell).
import { loop, play } from '../audio';
import {
  ITEM_NAME, MAX_TRADE, RECIPES, RESOURCES, TOOLS, categoryOf, entries, isLocked, isRare, itemLinks, sellQuote, toolSellPrice, unitPrice, unseen,
  type Category, type Links, type ResourceId, type Shelter, type Tool, type ToolId,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { serverNow } from '../net';
import { device } from '../device';
import { onPrefs, prefs } from './prefs';
import { aimCraft } from './craft';
import { HT } from './hunger';
import { canEatItem } from './hungerRule';
import { itemArt, silhouette } from './itemArt';
import './theme.css';
import './storage.css';

// тексты черновые — вычитывает копирайтер (design/Голос игры.md)
export const ST = {
  title: 'Склад',
  back: 'Назад',
  close: 'Закрыть',
  search: 'Найти на складе',
  cr: 'кредитов',
  pcs: 'шт.',
  sortBy: 'Сортировка',
  sort: { chain: 'Сырьё и изделия', name: 'По названию', count: 'По количеству', fresh: 'Новые сверху' },
  chainHint: 'Сырьё рядом с тем, что из него делают',
  pickMany: 'Выбрать вещи',
  picked: 'Выбранное',
  cancel: 'Отмена',
  more: 'Подробнее',
  fold: 'Свернуть',
  to: 'Идёт на',
  price: 'Цена',
  each: 'за штуку',
  was: (p: number) => `было ${p}`,
  where: 'Где взять?',
  sell: 'Продать',
  sellFor: 'Продать за',
  less: 'Меньше. Удержи, чтобы убавлять по 5',
  plus: 'Больше. Удержи, чтобы добавлять по 5',
  noSale: 'Не продаётся',
  ask: (n: number, name: string) => `${name}${n > 1 ? `, ${n.toLocaleString('ru-RU')} шт.` : ''} — продать?`,
  askMany: 'Продать выбранное?',
  rare: 'Редкая вещь. Обратно не купить.',
  rareMany: 'Среди вещей есть редкие. Обратно не купить.',
  no: 'Оставить',
  sold: (n: number, name: string, cr: number) =>
    `Продано: ${name.charAt(0).toLowerCase()}${name.slice(1)} ×${n.toLocaleString('ru-RU')}, +${cr.toLocaleString('ru-RU')} кр.`,
  soldMany: (cr: number) => `Продано, +${cr.toLocaleString('ru-RU')} кр.`,
  durability: 'Прочность',
  power: 'Сила',
  hits: (n: number) => (n <= 5 ? `Хватит на ${n} ${n === 1 ? 'удар' : n > 0 && n < 5 ? 'удара' : 'ударов'}` : ''),
  empty: 'Склад пуст',
  notFound: 'Ничего не нашлось',
  dash: '—',
  lock: 'Не продавать',
  locked: 'Отмечено «Не продавать»',
  mending: 'Чинится',
  fresh: 'Новое',
  freshCount: (n: number) => `Новых с прошлого раза: ${n}`,
};

export interface StorageDeps {
  layer: HTMLElement;
  save: Opened;
  icon(id: string): string | undefined;
  /** «Где взять?»: закрыть окно и повести к источнику (станок, точка во дворе, торговец) */
  where(id: ResourceId | ToolId, links: Links): void;
  changed(): void;
  say(text: string): void;
}

export interface StorageWindow {
  open(id?: ResourceId | ToolId): void;
  close(): void;
  toggle(): void;
  readonly isOpen: boolean;
}

type Item = { key: string; id: ResourceId | ToolId; n: number; tool?: Tool };
export type Tab = 'all' | 'materials' | 'parts' | 'use' | 'tools' | 'harvest' | 'rare' | 'weapons' | 'gear';
export type Sort = keyof typeof ST.sort;

/** Разделы в порядке макета; оружие и снаряжение (их место в гардеробе) видны, только если лежат на складе. */
export const TABS: [Tab, string][] = [
  ['all', 'Всё'], ['materials', 'Материалы'], ['parts', 'Детали'], ['use', 'Расходники'], ['tools', 'Инструменты'],
  ['harvest', 'Урожай'], ['rare', 'Ценное'], ['weapons', 'Оружие'], ['gear', 'Снаряжение'],
];
const GROUPS = TABS.filter(([t]) => t !== 'all' && t !== 'rare');
const OF_CATEGORY: Record<Category, Tab> = { materials: 'materials', parts: 'parts', tools: 'tools', weapons: 'weapons', gear: 'gear', food: 'use', harvest: 'harvest' };

export const SORT_KEY = 'storage.sort';
export const loadSort = (): Sort => {
  try {
    const v = localStorage.getItem(SORT_KEY);
    return v && v in ST.sort ? (v as Sort) : 'chain';
  } catch {
    return 'chain';
  }
};

/** патроны — расходники (ТЗ склада 1.2), остальное — по разделу sim */
export const groupOf = (id: ResourceId | ToolId): Tab => (/(^|:)ammo_/.test(id) ? 'use' : OF_CATEGORY[categoryOf(id)]);

/** «Сырьё и изделия»: за вещью идёт то, что из неё делают (по первому материалу рецепта), в порядке таблиц. */
export function chainOrder(): Map<string, number> {
  const made = new Map<string, string[]>();
  const products = new Set<string>();
  for (const r of Object.values(RECIPES)) {
    const base = Object.keys(r.cost)[0];
    if (!base) continue;
    for (const g of 'items' in r.gives ? Object.keys(r.gives.items) : [r.gives.tool]) {
      if (g === base) continue;
      made.set(base, [...(made.get(base) ?? []), g]);
      products.add(g);
    }
  }
  const out = new Map<string, number>();
  const visit = (id: string) => {
    if (out.has(id)) return;
    out.set(id, out.size);
    for (const g of made.get(id) ?? []) visit(g);
  };
  const all = [...Object.keys(RESOURCES), ...Object.keys(TOOLS)];
  for (const id of all) if (!products.has(id)) visit(id);
  for (const id of all) visit(id);
  return out;
}

export const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
/** поиск без учёта регистра, «е» = «ё» (ТЗ 1.3) */
const norm = (t: string) => t.toLowerCase().replace(/ё/g, 'е');
export const num = (n: number) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
/** на ячейке: до 9 999 целиком, дальше «12,4 тыс.» */
export const short = (n: number) => (n < 10_000 ? String(n) : `${(Math.floor(n / 100) / 10).toLocaleString('ru-RU')} тыс.`);

const svg = (w: number, h: number, box: string, body: string) => `<svg width="${w}" height="${h}" viewBox="${box}" aria-hidden="true">${body}</svg>`;
export const ICON = {
  back: svg(20, 20, '0 0 32 32', '<path d="M14 6L4 16l10 10v-6.4h14v-7.2H14z" fill="#DCE4EC"/>'),
  close: svg(16, 16, '0 0 32 32', '<path d="M7 9.4L9.4 7 16 13.6 22.6 7 25 9.4 18.4 16l6.6 6.6-2.4 2.4-6.6-6.6L9.4 25 7 22.6l6.6-6.6z" fill="#DCE4EC"/>'),
  search: svg(18, 18, '0 0 32 32', '<circle cx="14" cy="14" r="8.4" fill="none" stroke="#DCE4EC" stroke-width="3.4"/><path d="M20 20l7 7" stroke="#DCE4EC" stroke-width="4" stroke-linecap="round"/>'),
  coin: (s: number) => svg(s, s, '0 0 32 32', '<ellipse cx="16" cy="18.4" rx="12" ry="10.6" fill="#A8661C"/><ellipse cx="16" cy="15.6" rx="12" ry="10.6" fill="#FFC24D"/><ellipse cx="16" cy="15.6" rx="8.4" ry="7.2" fill="none" stroke="#E0952B" stroke-width="1.6"/><path d="M11.6 17.6a4.4 4.4 0 0 1 8.8 0" stroke="#6E3F0E" stroke-width="2.4" fill="none" stroke-linecap="round"/>'),
  check: svg(16, 16, '0 0 32 32', '<path d="M4.6 16.6l3-3 5.4 5.4L24.4 7.6l3 3L13 25z" fill="currentColor"/>'),
  down: svg(12, 8, '0 0 12 8', '<path d="M1 1.5l5 5 5-5" fill="none" stroke="#DCE4EC" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'),
  tick: svg(16, 12, '0 0 16 12', '<path d="M1.5 6.5l4 4 9-9" fill="none" stroke="#EEF3F8" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'),
  nosell: (s: number) => svg(s, s, '0 0 32 32', '<circle cx="16" cy="16" r="11.5" fill="none" stroke="#DCE4EC" stroke-width="3"/><path d="M12.6 17.4a3.4 3.4 0 0 1 6.8 0" stroke="#DCE4EC" stroke-width="2.4" fill="none" stroke-linecap="round"/><path d="M6.6 25.4L25.4 6.6" stroke="#0A0E13" stroke-width="7" stroke-linecap="round"/><path d="M6.6 25.4L25.4 6.6" stroke="#DCE4EC" stroke-width="3" stroke-linecap="round"/>'),
  box: (on: boolean) => svg(20, 20, '0 0 20 20', `<rect x="2" y="2" width="16" height="16" fill="${on ? '#DCE4EC' : 'none'}" stroke="#DCE4EC" stroke-width="2"/>${on ? '<path d="M5 10.5l3.4 3.4L15 7" fill="none" stroke="#0A0E13" stroke-width="2.6"/>' : ''}`),
  empty: svg(56, 56, '0 0 48 48', '<path d="M6 18l18-9 18 9v20l-18 9-18-9z M6 18l18 9 18-9 M24 27v20" fill="none" stroke="#8291A5" stroke-width="2.5" stroke-linejoin="round"/>'),
};
const COIN_BADGE = `<span class="sw-coin">${ICON.coin(16)}</span>`;

export function createStorageWindow(d: StorageDeps): StorageWindow {
  const back = document.createElement('div');
  back.className = 'sw-back';
  back.hidden = true;
  const box = document.createElement('div');
  box.className = 'sw';
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-label', ST.title);
  back.append(box);
  d.layer.append(back);
  back.addEventListener('pointerdown', (e) => e.stopPropagation());

  let tab: Tab = 'all';
  let sort: Sort = loadSort();
  let query = '';
  let searching = false; // поле поиска на телефоне раскрывается по значку
  let picked: string | null = null;
  let count = 1;
  let asking = false;
  let details = false;
  let menu = false;
  let selecting = false;
  const marked = new Set<string>();
  const s = (): Shelter => d.save.shelter;

  // ---------- размер и устройство ----------
  const layout = () => {
    // мышь в низком окне (телефон с мышью, окно 844×390) — тоже тесная раскладка: в ПК-карточке режутся «Подробнее» и «Продать за»
    const pc = !device.touch && innerHeight >= 560;
    const [w, h] = pc ? [1280, 720] : [844, 390];
    // не меньше 1: цели не мельче 44 px даже в маленьком окне
    const scale = Math.max(1, Math.min(1.6, innerWidth / w, innerHeight / h) * (prefs.ui / 100));
    back.style.setProperty('--s', scale.toFixed(4));
    box.classList.toggle('pc', pc);
  };
  const relayout = () => {
    layout();
    if (!back.hidden) render();
  };
  addEventListener('resize', layout);
  device.onChange(relayout);
  onPrefs(layout);
  layout();

  // ---------- вещи ----------
  function items(): Item[] {
    const out: Item[] = [];
    for (const [id, n] of entries(s().storage.snapshot())) if (n > 0) out.push({ key: id, id, n });
    s().base.tools.forEach((t, i) => out.push({ key: `tool:${i}`, id: t.def, n: 1, tool: t }));
    return out;
  }
  const nameOf = (id: ResourceId | ToolId) => ITEM_NAME[id] ?? id;
  /** номер инструмента в мастерской: по нему его продают */
  const toolAt = (it: Item) => Number(it.key.slice(5));
  const mending = (it: Item) => {
    const job = s().repair;
    return !!it.tool && !!job && 'tool' in job && job.key === it.id;
  };
  /** у вещи есть цена продажи — тогда ей есть смысл ставить «Не продавать» */
  const priced = (it: Item) => (it.tool ? toolSellPrice(s(), toolAt(it)) !== null : !!RESOURCES[it.id as ResourceId]?.sell);
  const locked = (it: Item) => isLocked(s(), it.id);
  const sellable = (it: Item) => priced(it) && !locked(it) && !mending(it);
  /** дорогое продаётся с вопросом: редкие вещи и инструменты второго тира и выше */
  const precious = (it: Item) => (it.tool ? TOOLS[it.tool.def].tier >= 2 : isRare(it.id as ResourceId));
  const inTab = (it: Item, t: Tab) => t === 'all' || (t === 'rare' ? !it.tool && isRare(it.id as ResourceId) : groupOf(it.id) === t);
  const tierOf = (it: Item) => (it.tool ? Math.min(4, TOOLS[it.tool.def].tier) : 0);
  const pic = (id: ResourceId | ToolId) => {
    const u = d.icon(id) ?? itemArt(id);
    return u ? `<img src="${u}" alt="" draggable="false">` : silhouette(id, 50);
  };
  const wear = (t: Tool) => `<i class="sw-bar${t.left <= 5 ? ' worn' : ''}"><b style="width:${Math.round((t.left / TOOLS[t.def].durability) * 100)}%"></b></i>`;

  /** плашка вещи: рамка тира, точки тира, число */
  function plate(it: Item, inner = '') {
    const tier = tierOf(it);
    const n = it.tool ? '' : ` data-n="${short(it.n)}"`;
    return { attrs: `style="--q:var(--ui-tier-${tier});--d:${tier}"${n}`, html: `${pic(it.id)}${it.tool ? wear(it.tool) : ''}${inner}` };
  }

  function cell(it: Item) {
    const on = !selecting && it.key === picked;
    const mark = selecting && marked.has(it.key);
    const off = selecting && !sellable(it);
    const lock = locked(it);
    const fresh = unseen(s(), it.id);
    const p = plate(it, `${fresh ? `<b class="sw-new" title="${ST.freshCount(fresh)}"></b>` : ''}${lock ? `<span class="sw-lock" title="${ST.lock}">${ICON.nosell(18)}</span>` : ''}${on ? '<i class="sw-v"></i>' : ''}${mark ? `<span class="sw-mark">${ICON.check}</span>` : ''}`);
    const label = `${nameOf(it.id)}${it.tool ? `, прочность ${it.tool.left} из ${TOOLS[it.tool.def].durability}` : `, ${it.n}`}${fresh ? `, ${ST.fresh.toLowerCase()}` : ''}${lock ? `, ${ST.lock.toLowerCase()}` : off ? `, ${ST.noSale.toLowerCase()}` : ''}`;
    const state = selecting ? `role="checkbox" aria-checked="${mark}"${off ? ' aria-disabled="true"' : ''}` : `aria-pressed="${on}"`;
    return `<button type="button" class="sw-cell${on ? ' on' : ''}${mark ? ' mark' : ''}${off ? ' off' : ''}" data-key="${esc(it.key)}" ${state} aria-label="${esc(label)}" title="${esc(nameOf(it.id))}" ${p.attrs}>${p.html}</button>`;
  }

  const arrived = (it: Item) => s().got[it.id]?.at ?? 0;

  function ordered(list: Item[]): Item[] {
    const rank = chainOrder();
    const chain = (a: Item, b: Item) => (rank.get(a.id) ?? rank.size) - (rank.get(b.id) ?? rank.size);
    if (sort === 'name') return [...list].sort((a, b) => nameOf(a.id).localeCompare(nameOf(b.id), 'ru'));
    if (sort === 'count') return [...list].sort((a, b) => b.n - a.n || chain(a, b));
    if (sort === 'fresh') return [...list].sort((a, b) => arrived(b) - arrived(a) || chain(a, b));
    return [...list].sort(chain);
  }

  /** разделы сетки с вещами в том порядке, в котором они стоят на экране */
  function sections(list: Item[]) {
    const sorted = ordered(list);
    // «Ценное» идёт вперемешку по разделам, в остальных вкладках — разделы по порядку
    const groups = GROUPS.map(([g, name]) => [name, sorted.filter((it) => groupOf(it.id) === g)] as const).filter(([, l]) => l.length);
    // «Новые сверху»: выше тот раздел, куда пришло позже
    if (sort === 'fresh') groups.sort((a, b) => arrived(b[1][0]) - arrived(a[1][0]));
    return groups;
  }

  /** вещь рядом в том же разделе: на неё переходит выбор, когда эту продали */
  function neighbor(it: Item): Item | undefined {
    const row = sections(visible()).find(([, l]) => l.some((x) => x.key === it.key))?.[1] ?? [];
    const at = row.findIndex((x) => x.key === it.key);
    return row[at + 1] ?? row[at - 1];
  }

  function grid(list: Item[]) {
    if (!list.length) return `<div class="sw-empty">${ICON.empty}<b>${ST.notFound}</b></div>`;
    const groups = sections(list);
    const legend = list.some(locked) ? `<span class="sw-legend">${ICON.nosell(14)}${ST.lock}</span>` : '';
    return `<div class="sw-grid">${groups.map(([name, l], i) => `<div class="sw-label"><span>${name}</span><i></i>${i === 0 ? legend : ''}${i === 0 && !selecting && list.some(sellable) ? `<button type="button" data-act="select">${ST.pickMany}</button>` : ''}</div>${l.map(cell).join('')}`).join('')}</div>`;
  }

  // ---------- правая часть ----------
  const forSum = (sum: number) => `${ST.sellFor} <span class="m" data-sum>${num(sum)}</span> ${COIN_BADGE}`;
  const askBlock = (title: string, note: string, sum: number) =>
    `<div class="sw-ask" role="alertdialog"><b>${esc(title)}</b><span>${note}</span><div><button type="button" class="sw-no" data-act="no">${ST.no}</button><button type="button" class="sw-go" data-act="yes">${forSum(sum)}</button></div></div>`;

  function sumOf(): number {
    const now = serverNow();
    return items().filter((it) => marked.has(it.key))
      .reduce((a, it) => a + (it.tool ? toolSellPrice(s(), toolAt(it)) ?? 0 : sellQuote(s(), it.id as ResourceId, it.n, now)), 0);
  }

  function chosen() {
    const list = ordered(items().filter((it) => marked.has(it.key)));
    const thumbs = list.map((it) => {
      const p = plate(it);
      return `<span class="sw-plate" role="img" aria-label="${esc(`${nameOf(it.id)}, ${it.n}`)}" ${p.attrs}>${p.html}</span>`;
    }).join('');
    const rare = list.some(precious);
    const foot = asking
      ? askBlock(ST.askMany, rare ? ST.rareMany : '', sumOf())
      : `<div class="sw-foot"><button type="button" class="sw-no" data-act="cancel">${ST.cancel}</button><button type="button" class="sw-go" data-act="sellMany" ${list.length ? '' : 'disabled'}>${forSum(sumOf())}</button></div>`;
    return `<aside class="sw-side"><h2>${ST.picked}</h2><div class="sw-thumbs">${thumbs}</div>${foot}</aside>`;
  }

  const sumOne = (it: Item) => (it.tool ? toolSellPrice(s(), toolAt(it)) ?? 0 : sellQuote(s(), it.id as ResourceId, count, serverNow()));

  function info(it: Item) {
    const links = itemLinks(it.id);
    const line = (k: string, v: string) => `<div class="sw-line"><span>${k}</span><em>${v}</em></div>`;
    let rows = '';
    if (it.tool) rows += line(ST.power, String(TOOLS[it.tool.def].power));
    rows += line(ST.to, esc(links.to.slice(0, 4).join(', ') || ST.dash));
    if (!it.tool && priced(it)) {
      const p = unitPrice(s(), it.id as ResourceId, serverNow());
      rows += line(ST.price, `${num(p.price)} ${ICON.coin(14)} ${ST.each}${p.dropped ? ` <small>↓ ${ST.was(RESOURCES[it.id as ResourceId].sell!)}</small>` : ''}`);
    }
    return `<div class="sw-info">${rows}</div>`;
  }

  function card(it: Item | undefined) {
    if (!it) return '<aside class="sw-side"></aside>';
    const tier = tierOf(it);
    const eat = !it.tool && canEatItem(s(), it.id as ResourceId) ? `<button type="button" class="sw-no" data-act="eat">${HT.eatItem}</button>` : '';
    const title = `<h2>${esc(nameOf(it.id))}</h2>`;
    const head = `<div class="sw-head"><span class="sw-plate big" style="--q:var(--ui-tier-${tier});--d:${tier}">${pic(it.id)}</span>${eat ? `<div class="sw-name">${title}${eat}</div>` : title}</div>`;
    let state = '';
    if (it.tool) {
      const t = it.tool, max = TOOLS[t.def].durability, hits = ST.hits(t.left);
      state = `<div class="sw-wear"><span>${ST.durability}</span>${wear(t)}<span class="m">${t.left} / ${max}</span></div>${hits ? `<p class="sw-warn">${hits}</p>` : ''}`;
    }
    const toggle = `<button type="button" class="sw-link" data-act="details" aria-expanded="${details}">${details ? ST.fold : ST.more}</button>`;
    // «Где взять?» — в той же строке, чтобы всё помещалось в карточку телефона; замок в подробностях уступает ей место
    const where = details && itemLinks(it.id).from.length ? `<button type="button" class="sw-link" data-act="where">${ST.where}</button>` : '';
    const lock = !details && priced(it)
      ? `<button type="button" class="sw-keep" data-act="lock" aria-pressed="${locked(it)}">${ICON.box(locked(it))}${ST.lock}</button>` : '';
    const text = it.tool ? undefined : RESOURCES[it.id as ResourceId]?.desc;
    const desc = text ? `<p class="sw-desc">${esc(text)}</p>` : '';
    const dead = (label: string) => `<div class="sw-foot"><button type="button" class="sw-no sw-nosale" disabled>${label}</button></div>`;
    let foot: string;
    if (mending(it)) foot = dead(ST.mending);
    else if (!priced(it)) foot = dead(ST.noSale);
    else if (it.tool) {
      foot = asking
        ? askBlock(ST.ask(1, nameOf(it.id)), ST.rare, sumOne(it))
        : `<div class="sw-sell"><button type="button" class="sw-go" data-act="sell" ${locked(it) ? 'disabled' : ''}>${forSum(sumOne(it))}</button></div>`;
    } else {
      const max = Math.min(it.n, MAX_TRADE);
      count = Math.max(1, Math.min(count, max));
      const off = locked(it);
      foot = asking
        ? askBlock(ST.ask(count, nameOf(it.id)), ST.rare, sumOne(it))
        : `<div class="sw-sell">
          <button type="button" class="sw-step" data-step="-1" aria-label="${ST.less}" ${off || count <= 1 ? 'disabled' : ''}>−</button>
          <span class="sw-qty" role="spinbutton" aria-valuenow="${count}"><b class="m">${count}</b><small>${ST.pcs}</small></span>
          <button type="button" class="sw-step" data-step="1" aria-label="${ST.plus}" ${off || count >= max ? 'disabled' : ''}>+</button>
          <button type="button" class="sw-go" data-act="sell" ${off ? 'disabled' : ''}>${forSum(sumOne(it))}</button>
        </div>`;
    }
    return `<aside class="sw-side${details ? ' open' : ''}">${head}<div class="sw-body">${desc}${state}<div class="sw-links">${toggle}${where}${lock}</div>${details ? info(it) : ''}</div>${foot}</aside>`;
  }

  // ---------- отрисовка ----------
  function visible() {
    const all = items();
    const q = norm(query.trim());
    return all.filter((it) => inTab(it, tab) && (!q || norm(nameOf(it.id)).includes(q)));
  }

  function render() {
    const all = items();
    const tabs = TABS.filter(([t]) => t === 'all' || all.some((it) => inTab(it, t)));
    if (!tabs.some(([t]) => t === tab)) tab = 'all';
    const list = visible();
    // пустая строка — выбор снят нарочно, первую вещь не подставляем
    if (picked !== '' && (!picked || !list.some((it) => it.key === picked))) picked = ordered(list)[0]?.key ?? null;
    for (const k of marked) if (!all.some((it) => it.key === k && sellable(it))) marked.delete(k);
    const pc = box.classList.contains('pc');

    const old = box.querySelector<HTMLInputElement>('.sw-search input');
    const focused = old && document.activeElement === old;
    const caret = old?.selectionStart ?? query.length;
    const scroll = box.querySelector('.sw-list')?.scrollTop ?? 0;
    const tabScroll = box.querySelector('.sw-tabs')?.scrollLeft ?? 0;

    const field = `<label class="sw-search">${ICON.search}<input type="text" enterkeyhint="search" placeholder="${ST.search}" aria-label="${ST.search}" value="${esc(query)}">${pc ? '<kbd>/</kbd>' : ''}</label>`;
    const find = pc ? field
      : searching ? field : `<button type="button" class="sw-ico" data-act="search" aria-label="${ST.search}">${ICON.search}</button>`;
    const options = (Object.keys(ST.sort) as Sort[]).map((k) => `<button type="button" role="option" aria-selected="${k === sort}" data-sort="${k}"${k === 'chain' ? ` title="${ST.chainHint}"` : ''}>${ST.sort[k]}${k === sort ? ICON.tick : ''}</button>`).join('');

    box.innerHTML = `
      <header class="sw-top">
        <button type="button" class="sw-ico" data-act="back" aria-label="${ST.back}">${ICON.back}</button>
        <h1>${ST.title}</h1>
        <span class="sw-right">${find}
          <span class="sw-cr" role="img" aria-label="${s().credits} ${ST.cr}">${ICON.coin(18)}<b class="m">${num(s().credits)}</b></span>
          <button type="button" class="sw-ico" data-act="close" aria-label="${ST.close}">${ICON.close}</button></span>
      </header>
      ${all.length ? `<div class="sw-filters">
        <div class="sw-tabs" role="tablist">${tabs.map(([t, name]) => `<button type="button" role="tab" aria-selected="${t === tab}" data-tab="${t}" data-label="${name}">${name}</button>`).join('')}</div>
        <button type="button" class="sw-sort" data-act="menu" aria-haspopup="listbox" aria-expanded="${menu}" aria-label="${ST.sortBy}: ${ST.sort[sort]}"><span><small>${ST.sortBy}</small><b>${ST.sort[sort]}</b></span>${ICON.down}</button>
      </div>
      <div class="sw-main">
        <div class="sw-left"><div class="sw-list">${grid(list)}</div>${pc ? `<div class="sw-keys"><kbd>Esc</kbd> ${ST.back}</div>` : ''}</div>
        ${selecting ? chosen() : card(list.find((it) => it.key === picked))}
      </div>
      ${menu ? `<div class="sw-veil" data-act="menu"></div><div class="sw-menu" role="listbox" aria-label="${ST.sortBy}">${options}</div>` : ''}`
      : `<div class="sw-empty">${ICON.empty}<b>${ST.empty}</b></div>`}`;

    const listEl = box.querySelector('.sw-list');
    if (listEl) listEl.scrollTop = scroll;
    const tabsEl = box.querySelector('.sw-tabs');
    if (tabsEl) {
      tabsEl.scrollLeft = tabScroll;
      tabsEl.addEventListener('scroll', fadeTabs, { passive: true });
      fadeTabs();
    }
    if (focused) {
      const inp = box.querySelector<HTMLInputElement>('.sw-search input');
      inp?.focus();
      inp?.setSelectionRange(caret, caret);
    }
  }

  /** затухание с той стороны, где вкладки ещё есть: обрезанный ряд виден как прокрутка */
  function fadeTabs() {
    const el = box.querySelector<HTMLElement>('.sw-tabs');
    if (!el) return;
    el.classList.toggle('more-l', el.scrollLeft > 1);
    el.classList.toggle('more-r', el.scrollLeft + el.clientWidth < el.scrollWidth - 1);
  }
  addEventListener('resize', fadeTabs);

  // ---------- действия ----------
  /** счётчик меняется на месте: кнопку под пальцем нельзя перерисовывать, пока её держат */
  function step(delta: number) {
    const it = items().find((x) => x.key === picked);
    if (!it) return;
    const max = Math.min(it.n, MAX_TRADE);
    count = Math.max(1, Math.min(max, count + delta));
    const q = box.querySelector('.sw-qty');
    if (!q) return;
    q.setAttribute('aria-valuenow', String(count));
    q.querySelector('b')!.textContent = String(count);
    box.querySelector('[data-sum]')!.textContent = num(sumOne(it));
    box.querySelector<HTMLButtonElement>('[data-step="-1"]')!.disabled = count <= 1;
    box.querySelector<HTMLButtonElement>('[data-step="1"]')!.disabled = count >= max;
  }

  let wait = 0, repeat = 0, held = false;
  const release = () => {
    clearTimeout(wait);
    clearInterval(repeat);
    loop('ui_count', false);
  };
  box.addEventListener('pointerdown', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLElement>('[data-step]');
    held = false;
    release();
    if (!b || e.button !== 0) return;
    const dir = Number(b.dataset.step);
    wait = window.setTimeout(() => {
      held = true;
      loop('ui_count', true);
      step(dir * 5);
      repeat = window.setInterval(() => step(dir * 5), 200);
    }, 450);
  });
  addEventListener('pointerup', release);
  addEventListener('pointercancel', release);
  // долгое касание не должно открывать системное меню
  box.addEventListener('contextmenu', (e) => e.preventDefault());

  box.addEventListener('input', (e) => {
    const t = e.target as HTMLInputElement;
    if (!t.matches('.sw-search input')) return;
    query = t.value;
    asking = false;
    render();
  });

  /** шаг назад: вопрос → список сортировки → поиск → выбор вещей → подробности → закрыть */
  function goBack() {
    if (asking) asking = false;
    else if (menu) menu = false;
    else if (searching || query) {
      searching = false;
      query = '';
    } else if (selecting) {
      selecting = false;
      marked.clear();
    } else if (details) details = false;
    else return close();
    render();
  }

  box.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLElement>('button, .sw-veil');
    if (!b) return;
    const { tab: t, key, sort: so, step: st, act } = b.dataset;
    if (st) {
      // после удержания отпускание даёт ещё один click — его не считаем
      if (!held || e.detail === 0) step(Number(st));
      held = false;
      return;
    }
    if (t) {
      if (t !== tab) void play('ui_tab');
      tab = t as Tab;
      picked = null;
      asking = false;
      count = 1;
      render();
      box.querySelector('.sw-list')!.scrollTop = 0;
      return;
    }
    if (so) {
      sort = so as Sort;
      menu = false;
      try {
        localStorage.setItem(SORT_KEY, sort);
      } catch {
        /* без хранилища выбор живёт до перезагрузки */
      }
      return render();
    }
    if (key) {
      const it = items().find((x) => x.key === key);
      if (selecting) {
        if (it && locked(it)) return d.say(ST.locked);
        if (!it || !sellable(it)) return;
        if (!marked.delete(key)) marked.add(key);
      } else {
        if (picked !== key) {
          picked = key;
          count = 1;
        }
        if (it) seen([it.id]);
      }
      asking = false;
      return render();
    }
    if (act === 'close') return close();
    if (act === 'back') return goBack();
    if (act === 'menu') menu = !menu;
    else if (act === 'search') {
      searching = true;
      render();
      box.querySelector<HTMLInputElement>('.sw-search input')?.focus();
      return;
    } else if (act === 'select') {
      selecting = true;
      details = false;
      asking = false;
      marked.clear();
    } else if (act === 'cancel') {
      selecting = false;
      marked.clear();
    } else if (act === 'no') asking = false;
    else if (act === 'details') details = !details;
    else if (act === 'sellMany') {
      if (items().some((it) => marked.has(it.key) && precious(it))) asking = true;
      else return sellMany();
    } else if (act === 'yes' && selecting) return sellMany();
    else {
      const it = items().find((x) => x.key === picked);
      if (!it) return;
      if (act === 'where') {
        close();
        aimCraft(it.id);
        d.where(it.id, itemLinks(it.id));
        return aimCraft(null);
      }
      if (act === 'lock') {
        d.save.act({ t: 'lock', item: it.id, on: !locked(it) });
        d.save.save();
        asking = false;
        d.changed();
      } else if (act === 'eat') return eatItem(it);
      else if (act === 'sell' && precious(it)) asking = true;
      else if (act === 'sell' || act === 'yes') return sell(it);
    }
    render();
  });

  /** продать n штук пачками не больше MAX_TRADE; возвращает, сколько ушло и за сколько */
  function trade(id: ResourceId, n: number) {
    let sold = 0, credits = 0;
    while (sold < n) {
      const part = Math.min(n - sold, MAX_TRADE);
      const r = d.save.act({ t: 'trade_sell', item: id, count: part });
      if (r.t !== 'trade_sell' || !r.ok) break;
      sold += part;
      credits += r.credits;
    }
    return { sold, credits };
  }

  /** карточку открыли или окно закрыли — точка «новое» гаснет */
  function seen(ids: string[]) {
    const fresh = [...new Set(ids)].filter((id) => unseen(s(), id) > 0);
    if (!fresh.length) return;
    d.save.act({ t: 'seen', items: fresh });
    d.save.save();
    d.changed();
  }

  function done(text: string) {
    d.save.save();
    d.say(text);
    d.changed();
  }

  function eatItem(it: Item) {
    const near = neighbor(it);
    d.save.act({ t: 'home_eat', item: it.id as ResourceId });
    if (!items().some((x) => x.key === it.key)) picked = near?.key ?? '';
    d.save.save();
    d.changed();
    render();
  }

  function sellTool(it: Item) {
    const r = d.save.act({ t: 'sell_tool', tool: toolAt(it) });
    return r.t === 'sell_tool' && r.ok ? r.credits : 0;
  }

  function sell(it: Item) {
    asking = false;
    const near = neighbor(it);
    if (it.tool) {
      const credits = sellTool(it);
      if (credits) {
        // номера инструментов после проданного сдвигаются на один
        picked = !near ? '' : near.tool && toolAt(near) > toolAt(it) ? `tool:${toolAt(near) - 1}` : near.key;
        done(ST.sold(1, nameOf(it.id), credits));
      }
      return render();
    }
    const r = trade(it.id as ResourceId, Math.min(count, it.n));
    if (r.sold) {
      count = 1;
      if (!items().some((x) => x.key === it.key)) picked = near?.key ?? '';
      done(ST.sold(r.sold, nameOf(it.id), r.credits));
    }
    render();
  }

  function sellMany() {
    asking = false;
    let credits = 0;
    // с конца: после продажи инструмента номера следующих сдвигаются
    for (const it of items().reverse()) {
      if (!marked.has(it.key) || !sellable(it)) continue;
      credits += it.tool ? sellTool(it) : trade(it.id as ResourceId, it.n).credits;
    }
    if (picked?.startsWith('tool:') || !items().some((x) => x.key === picked)) picked = '';
    selecting = false;
    marked.clear();
    if (credits) done(ST.soldMany(credits));
    render();
  }

  window.addEventListener('keydown', (e) => {
    if (back.hidden) return;
    if (e.code === 'Escape') {
      e.stopImmediatePropagation();
      e.preventDefault();
      goBack();
    } else if (e.key === '/' && document.activeElement?.tagName !== 'INPUT') {
      e.preventDefault();
      searching = true;
      render();
      box.querySelector<HTMLInputElement>('.sw-search input')?.focus();
    }
  }, true);

  function open(id?: ResourceId | ToolId) {
    tab = 'all';
    sort = loadSort(); // порядок могли сменить в ящике
    query = '';
    searching = asking = details = menu = selecting = false;
    marked.clear();
    count = 1;
    picked = id ? items().find((it) => it.id === id)?.key ?? null : null;
    back.hidden = false;
    document.body.classList.add('cw-open');
    layout();
    box.innerHTML = '';
    render();
    if (box.querySelector('.sw-new')) void play('ui_new');
    // ширина вкладок меняется, когда догружается шрифт
    document.fonts.ready.then(fadeTabs);
    if (id && picked) seen([id]);
    if (id) box.querySelector('.sw-cell.on')?.scrollIntoView({ block: 'nearest' });
  }
  function close() {
    if (back.hidden) return;
    release();
    seen(items().map((it) => it.id));
    back.hidden = true;
    document.body.classList.remove('cw-open');
  }
  return {
    open,
    close,
    toggle: () => (back.hidden ? open() : close()),
    get isOpen() {
      return !back.hidden;
    },
  };
}
