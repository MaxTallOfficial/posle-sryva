// Окно торгового терминала (Интерфейс и уведомления 3.2, №17): купить семена и простые материалы, продать со склада.
// Интерфейс 2.0, макеты ui-lab/ui2: C_s_trader, C_s_trader_sell. Цены и правила — sim/trade.ts. Тексты — в T, черновые.
import { play } from '../audio';
import {
  ITEM_NAME, MAX_TRADE, entries, nextReset, sellQuote, unitPrice, wares, RESOURCES, type ResourceId, type Shelter,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { iconUrl } from '../stations';
import { art, esc, header, num, sortieShell, tierStyle, type SortieWinDeps } from './sortieKit';
import { itemArt } from './itemArt';
import { ui } from './hudIcons';
import { serverNow } from '../net';
import './trade.css';

const T = {
  title: 'Торговый терминал',
  buy: 'Купить',
  sell: 'Продать',
  have: (n: number) => `На складе: ${n.toLocaleString('ru-RU')}`,
  buyFor: 'Купить за',
  sellFor: 'Продать за',
  dropped: 'Сегодня продано много — цена упала',
  all: 'Всё',
  empty: 'На складе нечего продать',
  reset: (t: string) => `Цены вернутся в ${t} по Москве`,
  noCredits: 'Не хватает кредитов',
  qty: 'Сколько',
};

/** стрелка «цена упала» */
const DOWN = '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M7 13L1 6h4V1h4v5h4z" fill="currentColor"/></svg>';

export interface TradeWindow {
  open(): void;
  close(): void;
  readonly isOpen: boolean;
}

export function createTradeWindow(
  layer: HTMLElement,
  save: Opened,
  opts: { changed(): void; say(text: string): void },
): TradeWindow {
  const shell = sortieShell('tr-win', T.title, () => api.close());
  const { box } = shell;
  layer.append(box.parentElement!); // внутри HUD: плашки «не хватает кредитов» поверх окна
  const d: SortieWinDeps = { save, icon: (id) => iconUrl(id) ?? itemArt(id) };
  const s = (): Shelter => save.shelter;

  let tab: 'buy' | 'sell' = 'buy';
  const picked: { buy?: ResourceId; sell?: ResourceId } = {};
  let buyQty = 1;
  let sellQty: 1 | 10 | 'all' = 1;

  const name = (id: ResourceId) => ITEM_NAME[id];
  const coins = (n: number) => `${ui('coin', 18)}<b class="m">${num(n)}</b>`;
  const stock = () => entries(s().storage.snapshot()).filter(([id, n]) => n > 0 && RESOURCES[id]?.sell);
  const qtyRow = (list: [string, string, boolean, boolean][]) =>
    `<div class="tr-qty" role="group" aria-label="${T.qty}">${list.map(([v, label, on, ok]) => `<button type="button" data-qty="${v}" aria-pressed="${on}"${ok ? '' : ' disabled'}>${label}</button>`).join('')}</div>`;

  function buyBody(): string {
    const sh = s();
    const list = wares();
    const cur = list.find((w) => w.id === picked.buy) ?? list[0];
    picked.buy = cur?.id;
    const tiles = list.map((w) => `<button type="button" class="tr-tile" data-id="${w.id}" aria-pressed="${w.id === cur?.id}">${art(d, w.id, 64)}<span><span>${esc(name(w.id))}</span><span class="tr-price">${coins(w.price)}</span></span></button>`).join('');
    if (!cur) return '';
    const total = cur.price * buyQty;
    return `<div class="tr-list tr-tiles">${tiles}</div>
      <aside class="tr-side">
        ${art(d, cur.id, 64)}<h2>${esc(name(cur.id))}</h2><p>${T.have(sh.storage.count(cur.id))}</p>
        <span class="tr-gap"></span>
        ${qtyRow([1, 5].map((n) => [String(n), `×${n}`, buyQty === n, true]))}
        <button type="button" class="sw-go" data-act="buy"${sh.credits >= total ? '' : ' disabled'}>${T.buyFor} ${num(total)}${ui('coin', 18)}</button>
      </aside>`;
  }

  function sellBody(): string {
    const now = serverNow();
    const sh = s();
    const list = stock();
    // время сброса — по Москве (sim/trade.ts), а не по часам устройства
    const time = new Date(nextReset(now)).toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Moscow' });
    const reset = `<p class="tr-reset">${esc(T.reset(time))}</p>`;
    const cur = list.find(([id]) => id === picked.sell) ?? list[0];
    picked.sell = cur?.[0];
    if (!cur) return `<div class="tr-list"><p class="tr-empty">${T.empty}</p>${reset}</div>`;
    const [id, n] = cur;
    if (sellQty === 10 && n < 10) sellQty = 1;
    const count = sellQty === 'all' ? Math.min(n, MAX_TRADE) : sellQty;
    const p = unitPrice(sh, id, now);
    const cells = list.map(([i, k]) => `<button type="button" class="sw-cell${i === id ? ' on' : ''}" data-id="${i}" data-n="${num(k)}" aria-pressed="${i === id}" aria-label="${esc(name(i))}, ${k}" title="${esc(name(i))}" style="--cell:72px;--img:56px;${tierStyle(i)}">${art(d, i, 56)}</button>`).join('');
    return `<div class="tr-list"><div class="tr-cells">${cells}</div>${reset}</div>
      <aside class="tr-side">
        ${art(d, id, 56)}<h2>${esc(name(id))}</h2><p class="tr-have">${T.have(n)}<span class="tr-price" aria-label="${num(p.price)} за штуку">· ${ui('coin', 16)}${num(p.price)}</span></p>
        ${p.dropped ? `<p class="tr-down">${DOWN}<span>${T.dropped}</span></p>` : ''}
        <span class="tr-gap"></span>
        ${qtyRow([['1', '1', sellQty === 1, true], ['10', '10', sellQty === 10, n >= 10], ['all', T.all, sellQty === 'all', true]])}
        <button type="button" class="sw-go" data-act="sell">${T.sellFor} ${num(sellQuote(sh, id, count, now))}${ui('coin', 18)}</button>
      </aside>`;
  }

  function render() {
    const focused = (document.activeElement as HTMLElement | null)?.closest<HTMLElement>('.tr-win button');
    const key = focused && ['data-id', 'data-qty', 'data-tab', 'data-act'].map((a) => focused.hasAttribute(a) ? `[${a}="${focused.getAttribute(a)}"]` : '').join('');
    const scroll = box.querySelector('.tr-list')?.scrollTop ?? 0;
    const tabs = `<div class="sw-tabs" role="tablist">${([['buy', T.buy], ['sell', T.sell]] as const).map(([t, label]) => `<button type="button" role="tab" aria-selected="${t === tab}" data-tab="${t}" data-label="${label}">${label}</button>`).join('')}</div>`;
    box.innerHTML = `${header({ title: T.title, mid: tabs, back: true, close: true, credits: s().credits })}
      <div class="tr-body">${tab === 'buy' ? buyBody() : sellBody()}</div>`;
    const list = box.querySelector('.tr-list');
    if (list) list.scrollTop = scroll;
    if (key) box.querySelector<HTMLElement>(`button${key}`)?.focus();
  }

  box.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button');
    if (!b || b.disabled) return;
    const { act, tab: to, id, qty } = b.dataset;
    if (act === 'close' || act === 'back') return api.close();
    if (to && to !== tab) void play('ui_tab');
    if (to) tab = to as typeof tab;
    else if (id) picked[tab] = id as ResourceId;
    else if (qty) {
      if (tab === 'buy') buyQty = Number(qty);
      else sellQty = qty === 'all' ? 'all' : (Number(qty) as 1 | 10);
    } else {
      const item = picked[tab]!;
      const count = tab === 'buy' ? buyQty : sellQty === 'all' ? Math.min(s().storage.count(item), MAX_TRADE) : sellQty;
      const r = save.act({ t: act === 'buy' ? 'buy' : 'trade_sell', item, count });
      if (!r.ok && 'reason' in r && r.reason === 'no_credits') opts.say(T.noCredits);
      opts.changed();
    }
    render();
  });

  const api: TradeWindow = {
    open() {
      tab = 'buy';
      shell.show();
      render();
    },
    close: () => shell.hide(),
    get isOpen() {
      return shell.isOpen;
    },
  };
  return api;
}
