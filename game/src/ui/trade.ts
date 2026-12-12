// Окно торгового терминала (Интерфейс и уведомления 3.2, №17): купить семена и простые материалы, продать со склада.
// Временный тонкий слой поверх sim/trade.ts — весь интерфейс будет переделан. Тексты — в T, черновые.
import {
  ITEM_NAME, MAX_TRADE, entries, nextReset, unitPrice, wares, RESOURCES, type ResourceId, type Shelter,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { iconUrl } from '../stations';
import { itemArt } from './itemArt';
import { serverNow } from '../net';
import { device } from '../device';

const T = {
  title: 'Торговый терминал',
  buy: 'Купить',
  sell: 'Продать',
  have: (n: number) => `на складе: ${n.toLocaleString('ru-RU')}`,
  each: (n: number) => `${n.toLocaleString('ru-RU')} кр.`,
  dropped: 'Сегодня продано много — цена упала',
  all: 'Всё',
  empty: 'На складе нечего продать',
  reset: (t: string) => `Цены вернутся в ${t} по Москве`,
  noCredits: 'Не хватает кредитов',
  close: 'Закрыть',
};

const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);

function pic(id: string) {
  const u = iconUrl(id) ?? itemArt(id);
  return u ? `<img src="${u}" alt="" width="36" height="36">` : `<i class="cw-noicon" style="width:36px;height:36px">${esc((ITEM_NAME[id as ResourceId] ?? id).slice(0, 1))}</i>`;
}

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
  const back = document.createElement('div');
  back.className = 'hp-back tr-back';
  back.hidden = true;
  layer.appendChild(back);
  const s = (): Shelter => save.shelter;

  function row(id: ResourceId, price: string, note: string, btns: { n: number; label: string; ok: boolean }[], act: 'buy' | 'sell', dropped = false) {
    return `<li>
      ${pic(id)}
      <span class="tr-name"><b>${esc(ITEM_NAME[id])}</b><small>${esc(note)}</small></span>
      <span class="tr-price${dropped ? ' down' : ''}" ${dropped ? `title="${esc(T.dropped)}"` : ''}>${dropped ? '↓ ' : ''}${price}</span>
      <span class="tr-btns">${btns.map((b) => `<button type="button" class="j-btn" data-act="${act}" data-id="${id}" data-n="${b.n}" ${b.ok ? '' : 'disabled'}>${b.label}</button>`).join('')}</span>
    </li>`;
  }

  function render() {
    const now = serverNow();
    const sh = s();
    const buy = wares().map((w) => row(w.id, T.each(w.price), T.have(sh.storage.count(w.id)),
      [1, 5].map((n) => ({ n, label: `×${n}`, ok: sh.credits >= w.price * n })), 'buy')).join('');
    const stock = entries(sh.storage.snapshot()).filter(([id, n]) => n > 0 && RESOURCES[id]?.sell);
    const sell = stock.map(([id, n]) => {
      const p = unitPrice(sh, id, now);
      const all = Math.min(n, MAX_TRADE);
      // меньше 10 — кнопка «10» есть, но выключена: ряды кнопок стоят ровно
      const btns = [{ n: 1, label: '1', ok: true }, { n: 10, label: '10', ok: n >= 10 }, { n: all, label: T.all, ok: true }];
      return row(id, T.each(p.price), T.have(n), btns, 'sell', p.dropped);
    }).join('');
    const at = new Date(nextReset(now));
    // время сброса — по Москве (sim/trade.ts), а не по часам устройства
    const time = at.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit', timeZone: 'Europe/Moscow' });
    const scroll = [...back.querySelectorAll('section')].map((x) => x.scrollTop);
    back.innerHTML = `<div class="hp-pop tr-pop" role="dialog" aria-modal="true" aria-labelledby="tr-title">
      <header><h3 id="tr-title">${T.title}</h3><span class="tr-credits">${sh.credits} кр.</span><button type="button" class="hp-x" data-act="close" aria-label="${T.close}">×</button></header>
      <div class="tr-cols">
        <section><h4>${T.buy}</h4><ul>${buy}</ul></section>
        <section class="tr-sell"><h4>${T.sell}</h4>${sell ? `<ul>${sell}</ul>` : `<p class="tr-empty">${T.empty}</p>`}<p class="tr-reset">${esc(T.reset(time))}</p></section>
      </div>
    </div>`;
    fit();
    back.querySelectorAll('section').forEach((x, i) => (x.scrollTop = scroll[i] ?? 0));
  }

  /** Просторный экран — окно целиком без прокрутки. Телефон и окно, где пришлось бы ужимать (кнопки стали бы
   *  мельче 44 px, ТЗ 2.0, §3), — на весь экран в натуральную величину, колонки листаются. */
  function fit() {
    const b = back.querySelector<HTMLElement>('.tr-pop');
    if (!b) return;
    b.style.transform = 'none';
    back.classList.remove('full');
    const k = Math.min(1.15, (innerWidth - 16) / b.offsetWidth, (innerHeight - 16) / b.offsetHeight);
    const full = device.touch || k < 1;
    back.classList.toggle('full', full);
    if (!full) b.style.transform = `scale(${k})`;
  }

  back.addEventListener('pointerdown', (e) => {
    e.stopPropagation();
    if (e.target === back) api.close();
  });
  back.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button');
    if (!b) return;
    if (b.dataset.act === 'close') return api.close();
    const id = b.dataset.id as ResourceId;
    const n = Number(b.dataset.n);
    const r = b.dataset.act === 'buy' ? save.act({ t: 'buy', item: id, count: n }) : save.act({ t: 'trade_sell', item: id, count: n });
    if (!r.ok && 'reason' in r && r.reason === 'no_credits') opts.say(T.noCredits);
    opts.changed();
    render();
  });
  addEventListener('resize', () => !back.hidden && fit());
  addEventListener('keydown', (e) => {
    if (back.hidden || e.code !== 'Escape') return;
    e.stopImmediatePropagation();
    api.close();
  }, true);

  const api: TradeWindow = {
    open() {
      back.hidden = false;
      document.body.classList.add('cw-open');
      render();
    },
    close() {
      back.hidden = true;
      document.body.classList.remove('cw-open');
    },
    get isOpen() {
      return !back.hidden;
    },
  };
  return api;
}
