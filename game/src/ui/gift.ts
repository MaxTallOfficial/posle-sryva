// Окно «Подарок за заход», Интерфейс 2.0, вариант C: ui-lab/ui2 C_chest_loot (ждёт), C_gift_claimed, C_gift_back, C_gift_done.
// Сетка и награды — sim/calendar (content/core/calendar.json), забирает действие calendar_claim.
// Шапка и главная кнопка — классы склада (storage.css), своё — gift.css.
import { play } from '../audio';
import {
  CALENDAR, ITEM_NAME, calendarView, entries, gameDay, gearKind, gearStats,
  type CalendarReward, type ResourceId,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { serverNow } from '../net';
import { silhouette } from './itemArt';
import { bindScale } from './winScale';
import './theme.css';
import './storage.css';
import './gift.css';

// тексты — design/Тексты интерфейса 2.0.md §11
const GT = {
  title: 'Подарок за заход',
  back: 'Назад',
  close: 'Закрыть',
  cr: 'Кредиты',
  day: (n: number) => `Заход ${n}`,
  today: 'Сегодня',
  claimed: 'Забрано',
  take: 'Забрать всё',
  toStore: 'На складе',
  toWardrobe: 'В гардеробе',
  taken: 'Сегодняшний подарок уже забран',
  nextTomorrow: 'Следующий — завтра',
  nextAt: (time: string) => `Следующий — в ${time}`,
  done: (n: number) => `Все ${n} подарков получены`,
  again: 'Завтра календарь начнётся сначала',
  fail: 'Не получилось',
};

export interface GiftDeps {
  layer: HTMLElement;
  save: Opened;
  icon(id: string): string | undefined;
  changed(): void;
  say(text: string): void;
}

export interface GiftWindow {
  /** back — куда вернуться по «Назад» и Esc (окно «Задания») */
  open(back?: () => void): void;
  close(): void;
  readonly isOpen: boolean;
}

/** дней в полосе; сегодня стоит третьим (макет) */
const SHOWN = 6;
const DAY = 86_400_000;
/** игровой день меняется в 05:00 по Москве — 02:00 UTC (sim/calendar.gameDay) */
const DAY_SHIFT = 2 * 3_600_000;

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
const num = (n: number) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const creditWord = (n: number) => (n % 10 === 1 && n % 100 !== 11 ? 'кредит' : [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100) ? 'кредита' : 'кредитов');

const svg = (s: number, body: string, box = '0 0 32 32') => `<svg width="${s}" height="${s}" viewBox="${box}" aria-hidden="true">${body}</svg>`;
const ICON = {
  back: svg(20, '<path d="M14 6L4 16l10 10v-6.4h14v-7.2H14z" fill="#DCE4EC"/>'),
  close: svg(16, '<path d="M7 9.4L9.4 7 16 13.6 22.6 7 25 9.4 18.4 16l6.6 6.6-2.4 2.4-6.6-6.6L9.4 25 7 22.6l6.6-6.6z" fill="#DCE4EC"/>'),
  coin: (s: number) => svg(s, '<ellipse cx="16" cy="18.4" rx="12" ry="10.6" fill="#A8661C"/><ellipse cx="16" cy="15.6" rx="12" ry="10.6" fill="#FFC24D"/><ellipse cx="16" cy="15.6" rx="8.4" ry="7.2" fill="none" stroke="#E0952B" stroke-width="1.6"/><path d="M11.6 17.6a4.4 4.4 0 0 1 8.8 0" stroke="#6E3F0E" stroke-width="2.4" fill="none" stroke-linecap="round"/>'),
  check: svg(16, '<path d="M2.5 8.5l3.5 3.5 7.5-8" fill="none" stroke="currentColor" stroke-width="2.4"/>', '0 0 16 16'),
};

/** Одна строка награды: кредиты (id = null) или вещь. */
interface Prize { id: ResourceId | null; n: number; tier: number; name: string }

/** Кредиты первыми, дальше вещи по тиру: самая редкая — последней и крупнее (ТЗ 2.0, 5.6). */
function prizesOf(r: CalendarReward): Prize[] {
  const items = entries(r.items ?? {})
    .map(([id, n]): Prize => ({ id, n, tier: Math.min(4, gearStats(id)?.tier ?? 0), name: ITEM_NAME[id] ?? id }))
    .sort((a, b) => a.tier - b.tier);
  return r.credits ? [{ id: null, n: r.credits, tier: 0, name: GT.cr }, ...items] : items;
}

/** «На складе: доски × 10», «В гардеробе: вязаная шапка и 300 кредитов», «+50 кредитов» */
export function rewardText(r: CalendarReward): string {
  const items = prizesOf(r).filter((p) => p.id);
  const names = items.map((p) => `${p.name.toLowerCase()}${p.n > 1 ? ` × ${num(p.n)}` : ''}`);
  const money = r.credits ? `${num(r.credits)} ${creditWord(r.credits)}` : '';
  if (!items.length) return `+${money}`;
  const where = items.every((p) => gearKind(p.id!) !== null) ? GT.toWardrobe : GT.toStore;
  return `${where}: ${[...names, money].filter(Boolean).join(' и ')}`;
}

export function createGiftWindow(d: GiftDeps): GiftWindow {
  const back = document.createElement('div');
  back.className = 'sw-back';
  back.hidden = true;
  const box = document.createElement('div');
  box.className = 'sw gf';
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-label', GT.title);
  back.append(box);
  d.layer.append(back);
  back.addEventListener('pointerdown', (e) => e.stopPropagation());
  bindScale(box);

  /** что забрали, пока окно открыто: награды гаснут, внизу — куда они легли */
  let got: CalendarReward | null = null;

  const s = () => d.save.shelter;
  /** награда за заход с номером n по счёту с самого начала */
  const rewardAt = (n: number) => calendarView({ ...s(), calendar: { day: 0, n } }, serverNow()).reward;

  const pic = (id: ResourceId, size: number) => {
    const url = d.icon(id);
    return url ? `<img src="${url}" alt="" width="${size}" height="${size}">` : silhouette(id, size);
  };

  function strip(ready: boolean): string {
    const { n } = s().calendar;
    const len = CALENDAR.length;
    const cur = ready ? n : Math.max(0, n - 1);
    const round = cur - (cur % len);
    const from = Math.max(0, Math.min(len - SHOWN, (cur % len) - 2));
    return Array.from({ length: Math.min(SHOWN, len) }, (_, k) => {
      const at = round + from + k;
      const today = ready && at === n;
      let what: string;
      if (at < n) what = `<span class="gf-got">${ICON.check}${GT.claimed}</span>`;
      else if (today) what = `<b>${GT.today}</b>`;
      else {
        const list = prizesOf(rewardAt(at));
        // двум наградам тесно со знаком «×»
        const x = list.length > 1 ? '' : '× ';
        what = list.slice(-2).map((p) => `<span class="gf-one" role="img" aria-label="${esc(p.name)} ${p.n}">${p.id ? pic(p.id, 24) : ICON.coin(20)}${p.id && p.n === 1 && list.length > 1 ? '' : `${x}${num(p.n)}`}</span>`).join('');
      }
      return `<li class="gf-day${today ? ' on' : ''}"${today ? ' aria-current="date"' : ''}><span>${GT.day(from + k + 1)}</span><span class="gf-what">${what}</span></li>`;
    }).join('');
  }

  function prizes(r: CalendarReward): string {
    const list = prizesOf(r);
    return list.map((p, i) => {
      const big = i === list.length - 1 && (p.id !== null || list.length === 1);
      const art = p.id ? pic(p.id, big ? 94 : 76) : ICON.coin(big ? 72 : 60);
      return `<li class="gf-prize${big ? ' big' : ''}" style="--q:var(--ui-tier-${p.tier});--d:${p.tier}">
        <i class="gf-glow"></i><span class="sw-plate" data-n="${num(p.n)}">${art}</span><span class="gf-name">${esc(p.name)}</span></li>`;
    }).join('');
  }

  /** «завтра», а если новый день начнётся ещё сегодня по часам игрока — время */
  function next(now: number): string {
    const at = new Date((gameDay(now) + 1) * DAY + DAY_SHIFT);
    if (at.toDateString() !== new Date(now).toDateString()) return GT.nextTomorrow;
    return GT.nextAt(at.toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' }));
  }

  function body(ready: boolean, now: number): string {
    if (ready) {
      return `<ul class="gf-prizes">${prizes(calendarView(s(), now).reward)}</ul>
        <button type="button" class="sw-go gf-take" data-act="take">${GT.take}</button>`;
    }
    if (got) {
      return `<ul class="gf-prizes dim">${prizes(got)}</ul>
        <p class="gf-toast" role="status"><i>${ICON.check}</i>${esc(rewardText(got))}</p>`;
    }
    const { n } = s().calendar;
    if (n > 0 && n % CALENDAR.length === 0) {
      return `<div class="gf-note"><h2>${GT.done(CALENDAR.length)}</h2><p>${GT.again}</p></div>`;
    }
    const last = prizesOf(rewardAt(Math.max(0, n - 1))).at(-1);
    const art = !last ? '' : last.id ? pic(last.id, 96) : ICON.coin(96);
    return `<div class="gf-note">${art}<h2>${GT.taken}</h2><p>${next(now)}</p></div>`;
  }

  function render() {
    const now = serverNow();
    const { ready } = calendarView(s(), now);
    if (ready) got = null; // пока окно было открыто, начался новый день
    const credits = s().credits;
    box.innerHTML = `
      <header class="sw-top">
        <button type="button" class="sw-ico" data-act="back" aria-label="${GT.back}">${ICON.back}</button>
        <h1>${GT.title}</h1>
        <span class="sw-right">
          <span class="sw-cr" role="img" aria-label="${GT.cr}: ${credits}">${ICON.coin(18)}<b class="m">${num(credits)}</b></span>
          <button type="button" class="sw-ico" data-act="close" aria-label="${GT.close}">${ICON.close}</button></span>
      </header>
      <div class="gf-body">
        <ol class="gf-strip">${strip(ready)}</ol>
        ${body(ready, now)}
      </div>`;
  }

  function take() {
    const r = d.save.act({ t: 'calendar_claim' });
    if (!r.ok) d.say(r.reason === 'claimed' ? GT.taken : GT.fail);
    else {
      got = r.reward;
      void play('ui_glitch');
      d.changed();
    }
    render();
  }

  box.addEventListener('click', (e) => {
    const act = (e.target as HTMLElement).closest<HTMLElement>('[data-act]')?.dataset.act;
    if (act === 'close') close();
    else if (act === 'back') goBack();
    else if (act === 'take') take();
  });

  window.addEventListener('keydown', (e) => {
    if (back.hidden || e.code !== 'Escape') return;
    e.stopImmediatePropagation();
    e.preventDefault();
    goBack();
  }, true);

  let from: (() => void) | undefined;
  function goBack() {
    close();
    from?.();
  }
  function open(ret?: () => void) {
    from = ret;
    got = null;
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
    get isOpen() {
      return !back.hidden;
    },
  };
}
