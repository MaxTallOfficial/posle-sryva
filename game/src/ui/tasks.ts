// Окно «Задания», Интерфейс 2.0: ui-lab/ui2 C_tasks, _empty, _pc («Поручения») и C_weekly, _pc, _gift, _last, _done («Неделя»).
// Правила — ТЗ этапа 2, §4; поручения, дела и ступени — sim/tasks (content/core/tasks.json).
// Окно, шапка и кнопки — классы склада (storage.css), своё — tasks.css.
import { play } from '../audio';
import {
  DEEDS, ITEM_NAME, LADDER, TASKS, TASK_POINTS, calendarView, currentStep, entries, weekStart,
  type ResourceId, type Shelter, type Task,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { serverNow } from '../net';
import { device } from '../device';
import { rewardText } from './gift';
import { silhouette } from './itemArt';
import { ui } from './hudIcons';
import { esc, header, num, sortieShell } from './sortieKit';
import './tasks.css';

// тексты — design/Тексты интерфейса 2.0.md §12 и макеты C_tasks*, C_weekly*
const TT = {
  title: 'Задания',
  week: 'Неделя',
  orders: 'Поручения',
  workers: 'Работники',
  claim: 'Забрать',
  claimed: 'Забрано',
  onMap: 'На карте',
  showMap: 'Показать на карте',
  done: 'Сделано',
  nextTask: 'Новое поручение',
  emptySlot: 'Пустое место поручения',
  through: (t: string) => `через ${t}`,
  of: (a: number, b: number) => `${num(a)} из ${num(b)}`,
  bonus: (n: number) => `+${num(n)} ${points(n)}`,
  rewards: 'Награды недели',
  reset: (t: string) => `Новая неделя через ${t}`,
  bar: (a: number, b: number) => `${num(a)} из ${num(b)} ${b === 1 ? 'очка' : 'очков'}`,
  prize: (n: number) => `Ступень ${n} · ящик Опекуна`,
  chest: 'Ящик Опекуна',
  step: (n: number) => `Ступень ${n}`,
  more: (n: number) => `Ещё ${num(n)}<br>${points(n)}`,
  ahead: (n: number) => `${num(n)}<br>${points(n)}`,
  credits: 'Кредиты',
  dye: (name: string) => `Краситель: ${name.toLowerCase()}`,
  gift: 'Подарок за заход',
  giftTake: 'Забрать 1',
  last: (n: number) => `Прошлая неделя: ${n} ${plural(n, 'награда ждёт', 'награды ждут', 'наград ждут')} до среды`,
  allDone: 'Неделя закрыта, всё забрано. Новая — в понедельник в 05:00 по Москве',
  fail: 'Не получилось',
  back: 'Назад',
  tabs: 'Вкладки',
};

/** названия дел недели; порядок здесь — порядок строк. Числа — из DEEDS. */
const DEED_TITLE: Record<string, (n: number) => string> = {
  sortie: (n) => `Сходить на вылазку ${n} ${plural(n, 'раз', 'раза', 'раз')}`,
  mower: (n) => `Победить ${n} косилок`,
  harvest: (n) => `Собрать урожай с ${n} ${plural(n, 'грядки', 'грядок', 'грядок')}`,
  craft: (n) => `Сделать ${n} вещей`,
  tasks: (n) => `Выполнить ${n} поручения`,
  workers: (n) => `Забрать у работников ${n} ${plural(n, 'штуку', 'штуки', 'штук')}`,
};

/** значок карточки поручения — по делу */
const DEED_ART: Record<string, string> = {
  chop: 'res_logs', stone: 'res_stone', harvest: 'res_potato', cook: 'food_pumpkin_stew', bench: 'workbench_1',
  smelt: 'res_iron', scrap: 'res_scrap_iron', mower: 'mower', battery: 'bat_lead', workers: 'worker_post',
};

const WEEK_MS = 7 * 86_400_000;

function plural(n: number, one: string, few: string, many: string): string {
  const d = n % 10, h = n % 100;
  return d === 1 && h !== 11 ? one : d >= 2 && d <= 4 && (h < 12 || h > 14) ? few : many;
}
const points = (n: number) => plural(n, 'очко', 'очка', 'очков');

/** «2 ч 40 мин», «40 мин», для недели «3 дня 4 ч» */
function left(ms: number): string {
  const min = Math.max(1, Math.ceil(ms / 60_000));
  const d = Math.floor(min / 1440), h = Math.floor(min / 60) % 24, m = min % 60;
  if (d) return `${d} ${plural(d, 'день', 'дня', 'дней')} ${h} ч`;
  return h ? `${h} ч ${m} мин` : `${m} мин`;
}

const CHECK = '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M2.5 8.5l3.5 3.5 7.5-8" fill="none" stroke="currentColor" stroke-width="2.4"/></svg>';
const PIN = '<svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 2a7.5 7.5 0 0 0-7.5 7.5C4.5 15 12 22 12 22s7.5-7 7.5-12.5A7.5 7.5 0 0 0 12 2z" fill="#35E3D0"/><circle cx="12" cy="9.5" r="2.8" fill="#0D1219"/></svg>';
const CLOCK = '<svg width="48" height="48" viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="#4A586A" stroke-width="2"/><path d="M12 7v5l3.5 2" fill="none" stroke="#4A586A" stroke-width="2"/></svg>';

export interface TasksDeps {
  save: Opened;
  icon(id: string): string | undefined;
  /** перейти к месту дела (для workers — открыть «Работников»); null — идти некуда, кнопки нет */
  place(deed: string): (() => void) | null;
  /** окно «Подарок за заход»; back — вернуться сюда */
  gift(back: () => void): void;
  changed(): void;
  say(text: string): void;
  /** плитка «Задания»: открыта после обучения, сколько наград можно забрать */
  hud(tile: { open: boolean; claim: number }): void;
}

export interface TasksWindow {
  open(tab?: Tab): void;
  close(): void;
  readonly isOpen: boolean;
}

type Tab = 'week' | 'tasks';

export function createTasksWindow(d: TasksDeps): TasksWindow {
  const s = (): Shelter => d.save.shelter;
  let tab: Tab = 'week';
  let shown = '';
  let tile = '';
  /** ленту ступеней подвести к нужной при следующей отрисовке */
  let aim = false;

  const win = sortieShell('tk', TT.title, () => close());

  const pic = (id: string, size: number) => {
    const url = d.icon(id);
    return url ? `<img src="${url}" alt="" width="${size}" height="${size}">` : silhouette(id, size);
  };
  const itemName = (id: ResourceId) => (id.startsWith('dye_') ? TT.dye(ITEM_NAME[id]) : ITEM_NAME[id] ?? id);

  const ready = (t: Task) => t.done >= t.need;
  /** ступени, награду которых можно забрать сейчас */
  const open = (w: Shelter['tasks']['week'] | null): number[] =>
    w ? LADDER.flatMap((r, i) => (w.points >= r.points && !w.claimed.includes(i) ? [i] : [])) : [];
  const giftReady = () => calendarView(s(), serverNow()).ready;

  // ---------- поручения ----------
  function card(t: Task): string {
    const def = TASKS[t.tpl];
    const full = ready(t);
    const reward = [
      def.credits ? `<span role="img" aria-label="${TT.credits}: ${def.credits}">${ui('coin', 18)}${num(def.credits)}</span>` : '',
      ...entries(def.items).map(([id, n]) => `<span role="img" aria-label="${esc(itemName(id))}, ${n}">${pic(id, 28)}<span>×${num(n)}</span></span>`),
    ].join('');
    const button = full
      ? `<button type="button" class="sw-go tk-claim" data-act="task" data-tpl="${esc(t.tpl)}">${TT.claim}</button>`
      : d.place(def.deed) ? `<button type="button" class="tk-second" data-act="place" data-deed="${esc(def.deed)}">${PIN}${TT.onMap}</button>` : '';
    return `<article class="tk-card${full ? ' ready' : ''}">
      <div class="tk-art">${pic(DEED_ART[def.deed] ?? 'parcel', 64)}</div>
      <h2>${esc(def.title)}</h2>
      <div class="tk-progress"><span class="tk-bar" role="progressbar" aria-valuemin="0" aria-valuemax="${t.need}" aria-valuenow="${t.done}"><i style="width:${Math.min(100, (t.done / t.need) * 100)}%"></i></span>
        <span class="tk-count">${full ? '' : TT.of(t.done, t.need)}</span></div>
      <div class="tk-reward">${reward}</div>
      <p class="tk-bonus">${TT.bonus(TASK_POINTS)}</p>
      <div class="tk-foot">${button}</div>
    </article>`;
  }

  function tasksHtml(now: number): string {
    const t = s().tasks;
    const slots = t.slots.filter((x) => TASKS[x.tpl]).sort((a, b) => Number(ready(b)) - Number(ready(a)));
    const timer = t.nextAt > now;
    const empty = Array.from({ length: Math.max(0, 3 - slots.length) }, (_, i) => (i === 0 && timer
      ? `<div class="tk-empty">${CLOCK}<span>${TT.nextTask}<br>${TT.through(left(t.nextAt - now))}</span></div>`
      : `<div class="tk-empty" role="img" aria-label="${TT.emptySlot}"></div>`)).join('');
    return `<div class="tk-cards">${slots.map(card).join('')}${empty}</div>`;
  }

  // ---------- неделя ----------
  function stepCard(i: number, points_: number, claimed: number[], next: number): string {
    const r = LADDER[i];
    const items = entries(r.items ?? {});
    const all = [
      ...(r.credits ? [`${TT.credits} ×\u00a0${num(r.credits)}`] : []),
      ...items.map(([id, n]) => (n > 1 ? `${itemName(id)} ×\u00a0${num(n)}` : itemName(id))),
    ];
    const chest = all.length > 1;
    const name = chest ? TT.chest : all[0] ?? '';
    const art = chest ? pic('supply_box', 56) : items.length ? pic(items[0][0], 56) : ui('coin', 56);
    const got = claimed.includes(i);
    const take = !got && points_ >= r.points;
    const state = got ? `<span class="tk-got">${CHECK}${TT.claimed}</span>`
      : take ? `<button type="button" class="sw-go tk-claim" data-act="step" data-step="${i}">${TT.claim}</button>`
      : `<span class="tk-need">${i === next ? TT.more(r.points - points_) : TT.ahead(r.points)}</span>`;
    return `<li class="tk-step${take ? ' on' : ''}"${chest ? ` title="${esc(all.join(', '))}" aria-label="${esc(`${TT.step(i + 1)}: ${TT.chest}. ${all.join(', ')}`)}"` : ''}>
      <span class="tk-n">${TT.step(i + 1)}</span><span class="tk-art">${art}</span><span class="tk-name">${esc(name)}</span><span class="tk-state">${state}</span></li>`;
  }

  function deedRow(deed: string): string {
    const def = DEEDS[deed];
    const have = s().tasks.week.deeds[deed] ?? 0;
    const full = have >= def.need;
    const title = DEED_TITLE[deed]?.(def.need) ?? deed;
    const sub = full ? TT.bonus(def.points) : `${TT.of(have, def.need)} · ${TT.bonus(def.points)}`;
    let act = '';
    if (full) act = `<span class="tk-check" role="img" aria-label="${TT.done}">${CHECK}</span>`;
    else if (deed === 'tasks') act = `<button type="button" class="tk-second wide" data-act="tab" data-tab="tasks">${TT.orders}</button>`;
    else if (d.place(deed)) {
      act = deed === 'workers'
        ? `<button type="button" class="tk-second wide" data-act="place" data-deed="${deed}">${TT.workers}</button>`
        : `<button type="button" class="tk-second pin" data-act="place" data-deed="${esc(deed)}" aria-label="${TT.showMap}: ${esc(title)}">${PIN}</button>`;
    }
    return `<div class="tk-deed${full ? ' full' : ''}"><div><b>${esc(title)}</b><span>${sub}</span></div>${act}</div>`;
  }

  function weekHtml(now: number): string {
    const { week, prev } = s().tasks;
    const max = LADDER.at(-1)!.points;
    const closed = week.claimed.length >= LADDER.length;
    const next = LADDER.findIndex((r) => r.points > week.points);
    const old = open(prev).length;
    const order = Object.keys(DEED_TITLE);
    const at = (k: string) => (order.includes(k) ? order.indexOf(k) : order.length);
    const gift = giftReady()
      ? `<div class="tk-deed gift"><div><b>${TT.gift}</b></div><button type="button" class="sw-go tk-claim" data-act="gift">${TT.giftTake}</button></div>` : '';
    const rows = closed
      ? `<p class="tk-all" role="status">${TT.allDone}</p>`
      : Object.keys(DEEDS).sort((a, b) => at(a) - at(b)).map(deedRow).join('');
    return `<div class="tk-week${old ? ' old' : ''}${closed ? ' closed' : ''}">
      <div class="tk-left">
        ${old ? `<div class="tk-last"><span>${TT.last(old)}</span><button type="button" class="sw-go tk-claim" data-act="prev">${TT.claim}</button></div>` : ''}
        <div class="tk-head"><h2>${TT.rewards}</h2>${closed ? '' : `<span>${TT.reset(left(weekStart(now) + WEEK_MS - now))}</span>`}</div>
        <div class="tk-points"><b>${TT.bar(week.points, max)}</b><span>${TT.prize(LADDER.length)}</span></div>
        <div class="tk-bar big" role="progressbar" aria-valuemin="0" aria-valuemax="${max}" aria-valuenow="${week.points}"><i style="width:${Math.min(100, (week.points / max) * 100)}%"></i></div>
        <ol class="tk-steps" data-scroll="steps">${LADDER.map((_, i) => stepCard(i, week.points, week.claimed, next)).join('')}</ol>
      </div>
      <aside class="tk-side" data-scroll="side">${gift}${rows}</aside>
    </div>`;
  }

  // ---------- окно ----------
  function html(now: number): string {
    const tabs = `<nav class="tk-tabs">${(['week', 'tasks'] as const).map((t) =>
      `<button type="button" data-act="tab" data-tab="${t}" aria-pressed="${t === tab}">${t === 'week' ? TT.week : TT.orders}</button>`).join('')}</nav>`;
    const keys = device.touch ? '' : `<footer class="tk-keys"><span><kbd>Esc</kbd> ${TT.back}</span>${tab === 'week' ? `<span><kbd>Q</kbd> <kbd>E</kbd> ${TT.tabs}</span>` : ''}</footer>`;
    return `${header({ title: TT.title, back: true, close: true, credits: s().credits })}${tabs}
      <div class="tk-body">${tab === 'week' ? weekHtml(now) : tasksHtml(now)}</div>${keys}`;
  }

  function render() {
    const next = html(serverNow());
    if (next === shown) return;
    const kept = new Map([...win.box.querySelectorAll<HTMLElement>('[data-scroll]')].map((e) => [e.dataset.scroll!, [e.scrollLeft, e.scrollTop]]));
    win.box.innerHTML = shown = next;
    for (const e of win.box.querySelectorAll<HTMLElement>('[data-scroll]')) {
      const was = kept.get(e.dataset.scroll!);
      if (was) [e.scrollLeft, e.scrollTop] = was;
    }
    const strip = win.box.querySelector<HTMLElement>('.tk-steps');
    if (aim && strip) {
      aim = false;
      // первая незабранная — третьей в ряду; всё забрано — конец ленты
      const claimed = s().tasks.week.claimed;
      const i = LADDER.findIndex((_, k) => !claimed.includes(k));
      const card_ = strip.children[Math.max(0, i - 2)] as HTMLElement;
      strip.scrollLeft = i < 0 ? strip.scrollWidth : card_.offsetLeft - (strip.firstElementChild as HTMLElement).offsetLeft;
    }
  }

  // ---------- действия ----------

  function claimed() {
    d.changed();
    tick();
  }

  function task(tpl: string) {
    const r = d.save.act({ t: 'task_claim', tpl });
    if (!r.ok) d.say(TT.fail);
    else d.say(rewardText(r));
    claimed();
  }

  function step(steps: number[], prev: boolean) {
    const sum = { credits: 0, items: {} as Partial<Record<ResourceId, number>> };
    let failed = false;
    for (const i of steps) {
      const r = d.save.act({ t: 'week_claim', step: i, prev });
      if (!r.ok) { failed = true; continue; }
      sum.credits += r.credits;
      for (const [id, n] of entries(r.items)) sum.items[id] = (sum.items[id] ?? 0) + n;
    }
    if (sum.credits || Object.keys(sum.items).length) d.say(rewardText(sum));
    else if (failed) d.say(TT.fail);
    claimed();
  }

  function show(next: Tab) {
    if (next !== tab) {
      aim = true;
      void play('ui_tab');
    }
    tab = next;
    render();
  }

  /** забранная карточка уезжает, под палец встаёт соседняя: второй тап двойного не считается */
  let quiet = 0;

  win.box.addEventListener('click', (e) => {
    if (performance.now() < quiet) return;
    const b = (e.target as HTMLElement).closest<HTMLElement>('[data-act]');
    if (!b) return;
    const { act } = b.dataset;
    if (act === 'close' || act === 'back') close();
    else if (act === 'tab') show(b.dataset.tab as Tab);
    else if (act === 'task') {
      quiet = performance.now() + 500;
      task(b.dataset.tpl!);
    }
    else if (act === 'step') step([Number(b.dataset.step)], false);
    else if (act === 'prev') step(open(s().tasks.prev), true);
    else if (act === 'gift') {
      close();
      d.gift(() => openWin('week'));
    } else if (act === 'place') {
      const go = d.place(b.dataset.deed!);
      close();
      go?.();
    }
  });

  window.addEventListener('keydown', (e) => {
    if (!win.isOpen || (e.code !== 'KeyQ' && e.code !== 'KeyE')) return;
    e.stopImmediatePropagation();
    if (!e.repeat) show(tab === 'week' ? 'tasks' : 'week');
  }, true);

  function openWin(next?: Tab) {
    d.save.act({ t: 'sync' });
    const t = s().tasks;
    // сразу туда, где есть что забрать
    tab = next ?? (t.slots.some(ready) && !open(t.week).length && !open(t.prev).length && !giftReady() ? 'tasks' : 'week');
    shown = '';
    aim = true;
    win.box.innerHTML = '';
    win.show();
    render();
    tick();
  }
  function close() {
    win.hide();
  }

  /** раз в секунду: таймеры, новая неделя, метка на плитке */
  let synced = '';
  function tick() {
    const locked = !!currentStep(s());
    const now = serverNow();
    // новая неделя и новое поручение приходят через действие; один раз на срок, даже если выдать нечего
    const { week, nextAt } = s().tasks;
    const due = week.start !== weekStart(now) || (win.isOpen && nextAt > 0 && nextAt <= now);
    const mark = `${weekStart(now)}|${nextAt}`;
    if (!locked && due && synced !== mark) {
      synced = mark;
      d.save.act({ t: 'sync' });
    }
    const t = s().tasks;
    const claim = locked ? 0 : t.slots.filter(ready).length + open(t.week).length + open(t.prev).length + Number(giftReady());
    const key = `${locked}|${claim}`;
    if (key !== tile) {
      tile = key;
      d.hud({ open: !locked, claim });
    }
    if (win.isOpen) render();
  }
  setInterval(tick, 1000);
  tick();

  return {
    open: openWin,
    close,
    get isOpen() {
      return win.isOpen;
    },
  };
}
