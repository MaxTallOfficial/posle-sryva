// Окно «Склад» (ТЗ «Склад и настройки», раздел 1; макет A2 «Кассетница»).
// Слева закладки разделов, в середине лоток с ячейками, справа карточка выбранной вещи: откуда, на что идёт, цена, продажа.
// Продажа — тем же действием sim, что у торговца (trade_sell). На ПК окно по центру экрана.
import {
  CATEGORIES, ITEM_NAME, MAX_TRADE, RESOURCES, TOOLS, categoryOf, entries, isRare, itemLinks, sellQuote, unitPrice,
  type Category, type Links, type ResourceId, type Shelter, type Tool, type ToolId,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { serverNow } from '../net';
import { STORE_ICONS } from './storeIcons';
import './storage.css';

// тексты черновые — вычитывает копирайтер (design/Голос игры.md)
export const ST = {
  title: 'Склад',
  search: 'Поиск',
  close: 'Закрыть',
  cr: 'кр.',
  pcs: (n: number) => `${n.toLocaleString('ru-RU')} шт.`,
  from: 'Откуда',
  to: 'Идёт на',
  price: 'Цена',
  each: (p: number) => `${p.toLocaleString('ru-RU')} кр. за штуку`,
  was: (p: number) => `было ${p}`,
  where: 'Где взять?',
  sell: 'Продать',
  all: 'Всё',
  less: 'Меньше',
  more: 'Больше',
  noSale: 'Не продаётся',
  ask: (n: number, name: string) => `${name}${n > 1 ? `, ${n.toLocaleString('ru-RU')} шт.` : ''} — продать?`,
  rare: 'Редкая вещь. Обратно не купить.',
  no: 'Оставить',
  sold: (n: number, name: string, cr: number) =>
    `Продано: ${name.charAt(0).toLowerCase()}${name.slice(1)} ×${n.toLocaleString('ru-RU')}, +${cr.toLocaleString('ru-RU')} кр.`,
  durability: 'Прочность',
  power: 'Сила',
  hits: (n: number) => (n <= 5 ? `Хватит на ${n} ${n === 1 ? 'удар' : n < 5 ? 'удара' : 'ударов'}` : ''),
  empty: 'Склад пуст',
  emptyHint: 'Всё, что добудешь, ляжет сюда',
  notFound: 'Ничего не нашлось',
  dash: '—',
  cat: {
    all: 'Все', materials: 'Материалы', parts: 'Детали', tools: 'Инструменты', weapons: 'Оружие', gear: 'Снаряжение', food: 'Припасы', harvest: 'Огород',
  } as Record<'all' | Category, string>,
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

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
/** поиск без учёта регистра, «е» = «ё» (ТЗ 1.3) */
const norm = (t: string) => t.toLowerCase().replace(/ё/g, 'е');
const num = (n: number) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const SVG = {
  search: '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24"><circle cx="10" cy="10" r="6" fill="none" stroke="#231C15" stroke-width="2.6"/><path d="M14.5 14.5L20 20" stroke="#231C15" stroke-width="3" stroke-linecap="round"/></svg>',
  close: '<svg aria-hidden="true" width="22" height="22" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" stroke="#EFE4CC" stroke-width="3" stroke-linecap="round"/></svg>',
  minus: '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24"><path d="M5 12h14" stroke="#231C15" stroke-width="3" stroke-linecap="round"/></svg>',
  plus: '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24"><path d="M5 12h14M12 5v14" stroke="#231C15" stroke-width="3" stroke-linecap="round"/></svg>',
  coin: '<svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5" fill="#E8B14A" stroke="#231C15" stroke-width="2"/><circle cx="12" cy="12" r="4.2" fill="none" stroke="#9A6A2C" stroke-width="1.8"/></svg>',
  lock: '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24"><rect x="5" y="10.5" width="14" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="2.2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5" fill="none" stroke="currentColor" stroke-width="2.2"/></svg>',
  crack: '<svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24"><path d="M12 3l9.5 17h-19z" fill="#F3E8CC" stroke="#231C15" stroke-width="2" stroke-linejoin="round"/><path d="M12 9v5M12 17v.5" stroke="#231C15" stroke-width="2.4" stroke-linecap="round"/></svg>',
  empty: '<svg aria-hidden="true" width="56" height="56" viewBox="0 0 48 48"><path d="M6 18l18-9 18 9v20l-18 9-18-9z" fill="#3A473D" stroke="#111512" stroke-width="2.5" stroke-linejoin="round"/><path d="M6 18l18 9 18-9M24 27v20" fill="none" stroke="#111512" stroke-width="2.5" stroke-linejoin="round"/><path d="M15 13.5l18 9" stroke="#BDB39C" stroke-width="2" stroke-dasharray="3 3"/></svg>',
};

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
  back.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    if (e.target === back) close();
  });

  let tab: 'all' | Category = 'all';
  let query = '';
  let picked: string | null = null;
  let count = 1;
  let asking = false;
  let cols = 6; // ячеек в ряду лотка: по ширине окна, мерится после отрисовки
  const s = (): Shelter => d.save.shelter;

  function items(): Item[] {
    const out: Item[] = [];
    for (const [id, n] of entries(s().storage.snapshot())) if (n > 0) out.push({ key: id, id, n });
    s().base.tools.forEach((t, i) => out.push({ key: `tool:${i}`, id: t.def, n: 1, tool: t }));
    return out;
  }

  const nameOf = (id: ResourceId | ToolId) => ITEM_NAME[id] ?? id;
  const pic = (id: string, size = 48) => {
    const u = d.icon(id);
    return u ? `<img src="${u}" alt="" width="${size}" height="${size}">` : `<span class="sw-noicon">${esc(nameOf(id as ResourceId)[0] ?? '?')}</span>`;
  };

  function cell(it: Item, sel: boolean) {
    const t = it.tool;
    const bar = t ? `<i class="sw-bar"><b style="width:${Math.round((t.left / TOOLS[t.def].durability) * 100)}%"></b></i>` : '';
    const badge = t ? '' : `<em>${num(it.n)}</em>`;
    return `<button type="button" class="sw-cell${sel ? ' on' : ''}${t && t.left <= 5 ? ' worn' : ''}" data-key="${esc(it.key)}" aria-label="${esc(nameOf(it.id))}${t ? '' : `, ${it.n}`}" aria-pressed="${sel}">${pic(it.id)}${badge}${bar}</button>`;
  }

  function toolRow(it: Item, sel: boolean) {
    const t = it.tool!;
    const max = TOOLS[t.def].durability;
    return `<button type="button" class="sw-row${sel ? ' on' : ''}${t.left <= 5 ? ' worn' : ''}" data-key="${esc(it.key)}" aria-pressed="${sel}">
      <span class="sw-rowpic">${pic(it.id, 40)}</span>
      <span class="sw-rowmid"><b>${esc(nameOf(it.id))}</b><i class="sw-bar"><b style="width:${Math.round((t.left / max) * 100)}%"></b></i></span>
      <span class="sw-rowdur">${t.left <= 5 ? SVG.crack : ''}<b>${t.left}</b>&nbsp;/ ${max}</span></button>`;
  }

  function tray(list: Item[]) {
    const sel = picked;
    if (!list.length) {
      const all = items().length === 0;
      return `<div class="sw-empty">${SVG.empty}<b>${all ? ST.empty : ST.notFound}</b>${all ? `<span>${ST.emptyHint}</span>` : ''}</div>`;
    }
    if (tab === 'tools') return `<div class="sw-rows">${list.map((it) => toolRow(it, it.key === sel)).join('')}</div>`;
    const groups = CATEGORIES.map((c) => [c, list.filter((it) => categoryOf(it.id) === c)] as const).filter(([, l]) => l.length);
    return groups.map(([c, l]) => {
      // пустые гнёзда добивают ряд, чтобы лоток выглядел кассетницей
      const pad = (cols - (l.length % cols)) % cols;
      return `<div class="sw-group"><span class="sw-label">${ST.cat[c]}&nbsp;· ${l.length}</span><div class="sw-grid">${l.map((it) => cell(it, it.key === sel)).join('')}${'<span class="sw-hole"></span>'.repeat(pad)}</div></div>`;
    }).join('');
  }

  function card(it: Item | undefined) {
    if (!it) return '<div class="sw-card sw-card-empty"></div>';
    const links = itemLinks(it.id);
    const from = links.from.map((x) => x.name).slice(0, 3).join(', ') || ST.dash;
    const to = links.to.slice(0, 4).join(', ') || ST.dash;
    const head = (sub: string) => `<div class="sw-head"><span class="sw-bigpic">${pic(it.id)}</span><span class="sw-title"><b>${esc(nameOf(it.id))}</b><span>${sub}</span></span></div>`;
    const where = links.from.length ? `<button type="button" class="sw-where" data-act="where">${ST.where}</button>` : '';
    const rowsLinks = `<div class="sw-line"><span>${ST.from}</span><em>${esc(from)}</em>${where}</div><div class="sw-line"><span>${ST.to}</span><em>${esc(to)}</em></div>`;
    if (it.tool) {
      const t = it.tool, max = TOOLS[t.def].durability, hits = ST.hits(t.left);
      return `<div class="sw-card">${head(hits ? `${SVG.crack}${hits}` : ST.pcs(1))}
        <div class="sw-line"><span>${ST.durability}</span><i class="sw-bar wide"><b style="width:${Math.round((t.left / max) * 100)}%"></b></i><em class="r"><b>${t.left}</b>&nbsp;/ ${max}</em></div>
        <div class="sw-line"><span>${ST.power}</span><em>${TOOLS[t.def].power}</em></div>
        <hr>${rowsLinks}
        <button type="button" class="sw-nosale" disabled>${SVG.lock}${ST.noSale}</button></div>`;
    }
    const id = it.id as ResourceId;
    const base = RESOURCES[id]?.sell;
    if (!base) return `<div class="sw-card">${head(ST.pcs(it.n))}${rowsLinks}<hr><button type="button" class="sw-nosale" disabled>${SVG.lock}${ST.noSale}</button></div>`;
    const now = serverNow();
    const p = unitPrice(s(), id, now);
    count = Math.max(1, Math.min(count, it.n, MAX_TRADE));
    const sum = sellQuote(s(), id, count, now);
    const price = `${ST.each(p.price)}${p.dropped ? ` <small class="down">↓ ${ST.was(base)}</small>` : ''}`;
    const confirm = asking
      ? `<div class="sw-ask" role="alertdialog"><b>${esc(ST.ask(count, nameOf(id)))}</b><span>${ST.rare}</span><div><button type="button" class="j-btn dark" data-act="no"><b>${ST.no}</b></button><button type="button" class="j-btn amber" data-act="yes"><b>${ST.sell}</b></button></div></div>`
      : '';
    return `<div class="sw-card">${head(ST.pcs(it.n))}${rowsLinks}<hr>
      <div class="sw-line"><span>${ST.price}</span><em>${price}</em></div>
      <div class="sw-sell">
        <span class="sw-step"><button type="button" data-act="less" aria-label="${ST.less}" ${count <= 1 ? 'disabled' : ''}>${SVG.minus}</button><b role="spinbutton" aria-valuenow="${count}">${count}</b><button type="button" data-act="more" aria-label="${ST.more}" ${count >= Math.min(it.n, MAX_TRADE) ? 'disabled' : ''}>${SVG.plus}</button></span>
        <button type="button" class="sw-all" data-act="all">${ST.all}</button>
        <b class="sw-sum">${num(sum)}&nbsp;${ST.cr}</b>
      </div>
      <button type="button" class="sw-go" data-act="sell">${ST.sell}</button>${confirm}</div>`;
  }

  function render(keepSearch = false) {
    const all = items();
    const has = new Set(all.map((it) => categoryOf(it.id)));
    if (tab !== 'all' && !has.has(tab)) tab = 'all';
    const q = norm(query.trim());
    const list = all.filter((it) => (tab === 'all' || categoryOf(it.id) === tab) && (!q || norm(nameOf(it.id)).includes(q)));
    if (!picked || !list.some((it) => it.key === picked)) picked = list[0]?.key ?? null;
    const sel = list.find((it) => it.key === picked);
    const tabs = (['all', ...CATEGORIES] as const).filter((c) => c === 'all' || has.has(c));
    const searchEl = box.querySelector<HTMLInputElement>('.sw-search input');
    const focused = keepSearch && document.activeElement === searchEl;
    const caret = searchEl?.selectionStart ?? query.length;
    box.innerHTML = `
      <header class="sw-top">
        <b class="sw-name">${ST.title}</b>
        <label class="sw-search">${SVG.search}<input type="search" placeholder="${ST.search}" value="${esc(query)}" aria-label="${ST.search}"></label>
        <span class="sw-cr">${SVG.coin}<b>${num(s().credits)}</b><small>${ST.cr}</small></span>
        <button type="button" class="sw-x" data-act="close" aria-label="${ST.close}">${SVG.close}</button>
      </header>
      <nav class="sw-tabs" role="tablist">${tabs.map((c) => `<button type="button" role="tab" aria-selected="${c === tab}" data-tab="${c}">${STORE_ICONS[c] ?? ''}<span>${ST.cat[c]}</span></button>`).join('')}</nav>
      <div class="sw-tray">${tray(list)}</div>
      ${card(sel)}`;
    const grid = box.querySelector<HTMLElement>('.sw-grid');
    const n = grid ? getComputedStyle(grid).gridTemplateColumns.split(' ').length : cols;
    if (n !== cols && n > 0) {
      cols = n;
      box.querySelector('.sw-tray')!.innerHTML = tray(list);
    }
    if (focused) {
      const inp = box.querySelector<HTMLInputElement>('.sw-search input')!;
      inp.focus();
      inp.setSelectionRange(caret, caret);
    }
  }

  box.addEventListener('input', (e) => {
    const t = e.target as HTMLInputElement;
    if (!t.matches('.sw-search input')) return;
    query = t.value;
    render(true);
  });
  box.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLElement>('button');
    if (!b) return;
    if (b.dataset.tab) {
      tab = b.dataset.tab as typeof tab;
      picked = null;
      asking = false;
      return render();
    }
    if (b.dataset.key) {
      if (picked !== b.dataset.key) count = 1;
      picked = b.dataset.key;
      asking = false;
      return render();
    }
    const it = items().find((x) => x.key === picked);
    const act = b.dataset.act;
    if (act === 'close') return close();
    if (!it) return;
    const max = Math.min(it.n, MAX_TRADE);
    if (act === 'less') count = Math.max(1, count - 1);
    else if (act === 'more') count = Math.min(max, count + 1);
    else if (act === 'all') count = max;
    else if (act === 'where') {
      close();
      return d.where(it.id, itemLinks(it.id));
    } else if (act === 'sell') {
      if (isRare(it.id as ResourceId) && !asking) asking = true;
      else return sell(it);
    } else if (act === 'yes') return sell(it);
    else if (act === 'no') asking = false;
    render();
  });

  function sell(it: Item) {
    asking = false;
    const id = it.id as ResourceId;
    const n = Math.min(count, it.n);
    const r = d.save.act({ t: 'trade_sell', item: id, count: n });
    if (r.t === 'trade_sell' && r.ok) {
      d.save.save();
      d.say(ST.sold(n, nameOf(id), r.credits));
      count = 1;
      d.changed();
    }
    render();
  }

  window.addEventListener('keydown', (e) => {
    if (back.hidden) return;
    if (e.code === 'Escape') {
      e.stopImmediatePropagation();
      if (asking) {
        asking = false;
        render();
      } else close();
    } else if (e.key === '/' && document.activeElement?.tagName !== 'INPUT') {
      e.preventDefault();
      box.querySelector<HTMLInputElement>('.sw-search input')?.focus();
    }
  }, true);

  function open(id?: ResourceId | ToolId) {
    tab = 'all';
    query = '';
    asking = false;
    count = 1;
    picked = id ? items().find((it) => it.id === id)?.key ?? null : null;
    back.hidden = false;
    document.body.classList.add('cw-open');
    render();
  }
  function close() {
    if (back.hidden) return;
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
