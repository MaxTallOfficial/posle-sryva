// Окно обыска и рюкзак в поле, Интерфейс 2.0: ui-lab/ui2 C_s_loot, _done, _full, _pc, _done_pc, C_s_loot_bag.
// Обыск: две сетки «объект | рюкзак», находки проявляются по одной, берёт sim (open_box, take_loot); игра не на паузе.
// Двойной тап или перетаскивание — стопка (из объекта take_loot, обратно put_loot), удержание — сколько, рюкзак полон — обмен.
import { play } from '../audio';
import { device } from '../device';
import { LOOT_SPOTS, RESOURCES, bagSize, bagUsed, isRare, registry, type ResourceId, type Yield } from '../sim/index.ts';
import {
  KT, art, esc, header, nameOf, num, sortieShell, stacks, tierOf, tierStyle, type SortieWinDeps,
} from './sortieKit';
import { holdRepeat, paintQty, qtyDialog, scrollEdges } from './stashWindow';
import { short } from './storage';
import { ui } from './hudIcons';
import './sortieHud.css';
import './lootWindow.css';
import { carried } from './carried';
import { sayGain } from './gain';

const LT = {
  title: 'Обыск',
  /** рюкзак, оставшийся на месте гибели (loc.bag) */
  body: 'Рюкзак павшего',
  empty: 'Пусто',
  pockets: 'Карманы',
  eat: 'Съесть',
  heal: 'Лечиться',
  fullHp: 'Здоровье полное',
  sated: 'Вы сыты',
  searching: 'Идёт поиск',
  searched: 'Обыскан',
  missed: (n: number) => `Не влезло: ${n} ${n % 10 === 1 && n % 100 !== 11 ? 'вещь' : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? 'вещи' : 'вещей'}`,
  again: 'Ещё раз — в рюкзак',
  back: 'Ещё раз — обратно',
  noRoom: 'Рюкзак полон',
  /** обмен при полном рюкзаке (C_s_loot_full) */
  swapAsk: (out: string, want: string) => `Поменять ${out} на ${want}?`,
  swapStays: (name: string, many: boolean, where: string) => `${name} ${many ? 'останутся' : 'останется'} ${where}`,
  swap: 'Поменять',
  cancel: 'Отмена',
  takeAll: 'Взять всё',
  near: 'Рядом машина',
  attack: 'Атака',
  hidden: 'Ещё не проявилось',
  revealing: 'Проявляется',
  hole: 'Пустое место',
  keys: [['Esc', 'Закрыть'], ['ЛКМ ×2', 'Перенести'], ['Зажать ЛКМ', 'Перетащить'], ['ПКМ', 'Подробнее']],
  /** подсказка только пока враг рядом */
  strike: ['Space', 'Удар'],
  bagKeys: [['Tab / Esc', 'Закрыть'], ['ЛКМ', 'Выбрать']],
};
/** сколько проявляется находка, с: от 0,5 до 1,5 — чем реже вещь, тем дольше */
const revealSec = (id: string) => Math.min(1.5, 0.5 + 0.25 * Math.max(tierOf(id), isRare(id as ResourceId) ? 3 : 0));
/** клавиши ходьбы: окно их не забирает */
const MOVE_KEYS = /^(Key[WASD]|Arrow)/;
/** названия мест обыска — заголовки таблиц «Лут.md» */
const SPOT: Record<(typeof LOOT_SPOTS)[number]['kind'], string> = {
  mower: 'Остов косилки', toolbox: 'Ящик с инструментом', panel: 'Электрощит', household: 'Бытовой шкаф', cargo: 'Грузовой контейнер',
};
/** где остаётся отданное при обмене */
const IN: Record<(typeof LOOT_SPOTS)[number]['kind'] | 'body', string> = {
  mower: 'в остове', toolbox: 'в ящике', panel: 'в щите', household: 'в шкафу', cargo: 'в контейнере', body: 'в рюкзаке павшего',
};

/** винительный для «Поменять … на …»: у вещей меняется только женский род в единственном числе */
const accus = (name: string) => /^(Семена|Брёвна)/.test(name) ? name
  : name.replace(/^((?:\S+(?:ая|яя) )*)(\S+)/, (_, adj: string, noun: string) =>
    adj.replace(/ая /g, 'ую ').replace(/яя /g, 'юю ') + noun.replace(/а$/, 'у').replace(/я$/, 'ю'));
const plural = (name: string) => /^(Семена|Брёвна)|^(?:\S+(?:ые|ие) )*\S+[ыи](?= |$)/.test(name);
const lower = (name: string) => name.charAt(0).toLowerCase() + name.slice(1);

/** вид места — рендер модели из art/export/icons */
const BOXES = import.meta.glob<string>('../../../art/export/icons/{mower_wreck,toolbox_old,supply_box,stash_box_1,loot_container}_128.png', { eager: true, query: '?url', import: 'default' });
const BOX: Record<(typeof LOOT_SPOTS)[number]['kind'], string> = {
  mower: 'mower_wreck', toolbox: 'toolbox_old', panel: 'supply_box', household: 'stash_box_1', cargo: 'loot_container',
};
const boxPic = (id: string) => `<img src="${registry().icons[id] ?? BOXES[`../../../art/export/icons/${id}_128.png`] ?? ''}" alt="">`;

export interface LootDeps extends SortieWinDeps {
  /** враг рядом: красная кромка, «Рядом машина» и круг атаки поверх окна */
  foeNear?(): boolean;
  /** круг атаки или Space: окно уже закрыто, ударить сразу */
  attack?(): void;
  /** любое число, которое меняется, когда героя задели (например, время удара): урон закрывает окно */
  hits?(): number;
}

export interface LootWindow {
  /** открыть обыск места (spot −1 — тело с рюкзаком); окно само зовёт open_box, take_loot и put_loot */
  open(spot: number): void;
  openBag(): void;
  close(): void;
  readonly isOpen: boolean;
  /** открыт именно рюкзак: в своей вылазке он ставит бой на паузу (обыск — нет) */
  readonly isBag: boolean;
}

type Side = 'obj' | 'bag';
/** ячейка объекта: при n = 0 пустая, но место за ней остаётся до нового обыска */
interface Slot { id: string; n: number }

/** открытый объект: что лежит, что выбрано */
interface Box {
  spot: number;
  items: Yield;
  slots: Slot[];
  seen: Set<string>;
  now: { id: string; at: number; ms: number } | null;
  sel: { side: Side; id: string; i: number } | null;
  /** обмен: ячейка рюкзака, которую отдаём; null — предлагает окно */
  out: number | null;
  /** открыт вопрос «сколько» */
  ask: { side: Side; id: string; i: number; n: number; max: number } | null;
  /** не влезли в рюкзак при последней попытке */
  missed: Set<string>;
  /** только что легли в рюкзак — вспышка */
  fresh: Set<string>;
  hits: number | undefined;
}

export function createLootWindow(d: LootDeps): LootWindow {
  let view: 'box' | 'bag' = 'bag';
  let box: Box | null = null;
  /** проявленное не сбрасывается, пока лежит то же самое */
  const revealed = new Map<string, Set<string>>();
  /** выбранная ячейка рюкзака */
  let at = 0;
  // Esc сначала закрывает вопрос «сколько», потом окно
  const shell = sortieShell('so-loot sx', LT.title, () => (view === 'box' && box?.ask ? unask() : close()));
  const bag = () => d.save.shelter.sortie?.bag ?? {};
  const places = () => KT.places(bagUsed(bag()), bagSize(d.save.shelter));

  const pc = () => shell.box.classList.contains('pc');
  const $ = <T extends HTMLElement = HTMLElement>(sel: string) => shell.box.querySelector<T>(sel)!;
  const img = () => (pc() ? 54 : 48);

  // ---------- общая разметка: половины .sx, шапка со значком, подсказки на ПК ----------
  const bagPic = () => `<i class="lt-bagpic">${ui('bag', pc() ? 48 : 36)}</i>`;
  const head = (pic: string, name: string, cap = '', strong = false) =>
    `${pic}<div><b>${esc(name)}</b><span class="sx-cap${strong ? ' lt-strong' : ''}">${esc(cap)}</span></div>`;
  const side = (name: Side, top: string, body: string, foot = '') => `<section class="sx-side lt-${name}" data-drop="${name}">
      <header class="sx-head">${top}</header>
      <div class="sx-scroll"><div class="sx-view">${body}</div><i class="sx-fade up"></i><i class="sx-fade down"></i><i class="sx-track" aria-hidden="true"><b></b></i></div>${foot}
    </section>`;
  const grid = (list: string[] = []) => `<div class="sx-grid">${list.join('')}</div>`;
  const keysBar = (keys: string[][], extra = '') =>
    pc() ? `<div class="sw-keys sx-keys">${keys.map(([k, t]) => `<span><kbd>${k}</kbd> ${t}</span>`).join('')}${extra}</div>` : '';
  const emptyCell = () => `<i class="lt-hole" role="img" aria-label="${LT.hole}"></i>`;
  const pad = (list: string[], count: number) => [...list, ...Array.from({ length: Math.max(0, count - list.length) }, emptyCell)];
  const edges = () => shell.box.querySelectorAll<HTMLElement>('.sx-view').forEach(scrollEdges);
  const watch = () => {
    shell.box.querySelectorAll<HTMLElement>('.sx-view').forEach((v) => v.addEventListener('scroll', () => scrollEdges(v), { passive: true }));
    edges();
  };

  /** «Рюкзак»: сверху то, что взято в карманы (его можно съесть или применить), ниже находки */
  function bagView(): string {
    const own = Object.entries(carried.items).filter(([id, n]) => n > 0 && RESOURCES[id as ResourceId]?.use);
    const list = stacks(bag());
    const size = bagSize(d.save.shelter);
    const every = [...own, ...list];
    at = Math.min(at, Math.max(0, every.length - 1));
    const sel = every[at];
    const pick = ([id, n]: [string, number], i: number) =>
      `<button type="button" class="sw-cell${i === at ? ' sx-on' : ''}" data-cell="${i}" aria-pressed="${i === at}" aria-label="${esc(nameOf(id))}, ${n}" data-n="${short(n)}" style="${tierStyle(id)}">${art(d, id, img())}</button>`;
    const pockets = own.length ? `<h2 class="lt-sub">${LT.pockets}</h2>${grid(own.map(pick))}<hr class="lt-split">` : '';
    const def = sel ? RESOURCES[sel[0] as ResourceId] : undefined;
    // действие и эффект числом — только у вещи из кармана (ТЗ этапа 2, уточнения, 5); у состава своя кнопка в HUD
    const use = at < own.length ? def?.use : undefined;
    const act = use?.food ? LT.eat : use?.hp || use?.stops ? LT.heal : '';
    const effect = act ? [use!.food && `+${use!.food} сытости`, use!.hp && `+${use!.hp} здоровья`].filter(Boolean).join(', ') : '';
    const card = sel
      ? `<header class="sx-head">${art(d, sel[0], 64)}<div><b>${esc(nameOf(sel[0]))}</b><span class="sx-cap">${effect}</span></div></header>
        <div class="lt-about">${def?.desc ? `<p>${esc(def.desc)}</p>` : ''}</div>
        ${act ? `<div class="lt-foot"><button type="button" class="sw-go" data-act="use" data-id="${sel[0]}">${act}</button></div>` : ''}`
      : `<p class="lt-none">${LT.empty}</p>`;
    return `${header({ title: KT.bag, close: true })}
      <div class="sx-main lt-bagview">
        ${side('bag', head(bagPic(), KT.bag, places(), bagUsed(bag()) >= size), pockets + grid(pad(list.map((x, i) => pick(x, own.length + i)), size)))}
        <section class="sx-side lt-card">${card}</section>
      </div>${keysBar(LT.bagKeys)}`;
  }

  // ---------- обыск: «объект | рюкзак» ----------
  const titleOf = (spot: number) => (spot < 0 ? LT.body : SPOT[LOOT_SPOTS[spot].kind]);
  const picOf = (spot: number) => (spot < 0 ? bagPic() : boxPic(BOX[LOOT_SPOTS[spot].kind]));
  const scale = () => Number(shell.box.style.getPropertyValue('--s')) || 1;

  /** сколько штук вещи в одной ячейке */
  const stackOf = (id: string) => stacks({ [id]: 999 } as Yield)[0][1];
  /** сколько колонок встало в сетку: пустые ячейки добиваются под них */
  const columns = (el: HTMLElement) => getComputedStyle(el).gridTemplateColumns.split(' ').filter((x) => x.endsWith('px')).length || 4;

  /** вещь поместится хоть частично */
  const fits = (id: string) => {
    const b = bag();
    const more = { ...b, [id]: ((b as Record<string, number>)[id] ?? 0) + 1 };
    return bagUsed(more) <= bagSize(d.save.shelter);
  };

  function skeleton(b: Box) {
    const kbd = pc() ? '<kbd>F</kbd>' : '';
    const [key, what] = LT.strike;
    shell.box.innerHTML = `${header({ title: LT.title, close: true })}
      <div class="sx-main">
        ${side('obj', head(picOf(b.spot), titleOf(b.spot)), grid(), `<div class="lt-foot"><div class="lt-line" role="status"></div><button type="button" class="sw-go lt-all" data-act="all">${LT.takeAll}${kbd}</button><div class="lt-swap" hidden></div></div>`)}
        ${side('bag', head(bagPic(), KT.bag), grid())}
      </div>
      ${keysBar(LT.keys, `<span class="lt-kstrike" hidden><kbd>${key}</kbd> ${what}</span>`)}
      <div class="lt-near" hidden aria-hidden="true"></div>
      <div class="lt-alert" hidden role="status">${LT.near}</div>
      <button type="button" class="sh-attack" data-act="attack" aria-label="${LT.attack}" hidden></button>`;
    watch();
  }

  /** меняются только изменившиеся ячейки: кнопку под пальцем проявление соседней не перерисовывает */
  function fill(grid: HTMLElement, list: string[]) {
    list.forEach((html, i) => {
      const old = grid.children[i] as (HTMLElement & { html?: string }) | undefined;
      if (old?.html === html) return;
      const t = document.createElement('template');
      t.innerHTML = html;
      const el = t.content.firstElementChild as HTMLElement & { html?: string };
      el.html = html;
      const focused = old === document.activeElement;
      if (old) old.replaceWith(el);
      else grid.append(el);
      if (focused) el.focus();
    });
    while (grid.children.length > list.length) grid.lastElementChild!.remove();
  }

  const cell = (side: Side, id: string, n: number, i: number, cls: string) =>
    `<button type="button" class="sw-cell${cls}" data-side="${side}" data-id="${esc(id)}" data-i="${i}" data-n="${short(n)}" style="${tierStyle(id)}" aria-label="${esc(nameOf(id))}, ${n}" title="${esc(nameOf(id))}">${art(d, id, img())}</button>`;

  /** ячейки объекта догоняют sim: взятое уходит сначала из нажатой, возвращённое ложится в свои и пустые */
  function settle(b: Box, from?: number) {
    const items = b.items as Record<string, number>;
    for (const id of new Set([...b.slots.map((x) => x.id), ...Object.keys(items)])) {
      const own = b.slots.filter((x) => x.id === id);
      let diff = (items[id] ?? 0) - own.reduce((sum, x) => sum + x.n, 0);
      if (diff < 0) {
        const first = from === undefined ? undefined : b.slots[from];
        for (const x of [...(first?.id === id ? [first] : []), ...own.reverse()]) {
          const cut = Math.min(x.n, -diff);
          x.n -= cut;
          diff += cut;
        }
      } else if (diff > 0) {
        const size = stackOf(id);
        for (let k = 0; diff > 0; k++) {
          let x = k < own.length ? own[k] : b.slots.find((y) => !y.n);
          if (!x) b.slots.push((x = { id, n: 0 }));
          if (!x.n) x.id = id;
          const add = Math.min(size - x.n, diff);
          x.n += add;
          diff -= add;
        }
      }
    }
  }

  /** какую ячейку рюкзака предложить взамен: самый низкий тир, еду, лекарства и патроны — в последнюю очередь */
  function spare(want: string): number {
    const worth = (id: string) => tierOf(id) * 2 + (RESOURCES[id as ResourceId]?.use || id.startsWith('ammo_') ? 1 : 0);
    let best = -1;
    const packed = stacks(bag());
    packed.forEach(([id], i) => {
      if (id !== want && (best < 0 || worth(id) < worth(packed[best][0]))) best = i;
    });
    return best;
  }

  /** обмен: выбрана вещь объекта, а в рюкзак она не влезает */
  function swapping(b: Box): { want: NonNullable<Box['sel']>; out: number } | null {
    const want = b.sel;
    if (want?.side !== 'obj' || b.ask || !b.slots[want.i]?.n || fits(want.id)) return null;
    const packed = stacks(bag());
    const out = b.out !== null && packed[b.out] && packed[b.out][0] !== want.id ? b.out : spare(want.id);
    return out < 0 ? null : { want, out };
  }

  function update() {
    const b = box!;
    const items = b.items as Record<string, number>;
    const ids = Object.keys(items);
    const size = bagSize(d.save.shelter);
    const swap = swapping(b);
    const on = (side: Side, i: number) => (b.sel?.side === side && b.sel.i === i ? ' sx-on' : '');

    const obj = b.slots.map(({ id, n }, i) => {
      if (!n) return emptyCell();
      if (b.seen.has(id)) return cell('obj', id, n, i, on('obj', i));
      if (id !== b.now?.id || b.slots.findIndex((x) => x.id === id) !== i) return `<div class="lt-rv lt-wait" role="img" aria-label="${LT.hidden}"></div>`;
      return `<div class="lt-rv lt-now" role="progressbar" aria-label="${LT.revealing}" style="${tierStyle(id)}">${art(d, id, img())}<i class="lt-scan"></i><i class="lt-corners"></i><i class="lt-bar"><i></i></i></div>`;
    });
    const grids = { obj: $('.lt-obj .sx-grid'), bag: $('.lt-bag .sx-grid') };
    const cols = columns(grids.obj);
    // два ряда, при обмене — один: под сеткой вопрос и две кнопки (C_s_loot_full)
    fill(grids.obj, pad(obj, Math.max(swap ? 1 : 2, Math.ceil(obj.length / cols)) * cols));

    const packed = stacks(bag());
    const last = new Map(packed.map(([id], i) => [id, i]));
    fill(grids.bag, pad(packed.map(([id, n], i) =>
      cell('bag', id, n, i, (swap?.out === i ? ' sx-on' : on('bag', i)) + (b.fresh.has(id) && last.get(id) === i ? ' lt-fl' : ''))), size));

    const missed = stacks(Object.fromEntries(ids.filter((id) => b.missed.has(id)).map((id) => [id, items[id]])) as Yield).length;
    const busy = ids.some((id) => !b.seen.has(id));
    const note = (sel: string, text: string, strong: boolean) => {
      const el = $(sel);
      el.textContent = text;
      el.classList.toggle('lt-strong', strong);
    };
    note('.lt-obj .sx-cap', missed ? LT.missed(missed) : busy ? LT.searching : ids.length || b.seen.size ? LT.searched : LT.empty, missed > 0);
    note('.lt-bag .sx-cap', places(), bagUsed(bag()) >= size);

    const sel = b.sel;
    const count = !sel ? 0 : sel.side === 'obj' ? b.slots[sel.i]?.n : packed[sel.i]?.[1];
    $('.lt-line').innerHTML = sel && count
      ? `<b>${esc(nameOf(sel.id))} × ${num(count)}</b><span>${sel.side === 'bag' ? LT.back : fits(sel.id) ? LT.again : LT.noRoom}</span>`
      : '';

    const ask = $<HTMLElement>('.lt-swap') as HTMLElement & { html?: string };
    let html = '';
    if (swap) {
      const out = nameOf(packed[swap.out][0]);
      const where = IN[b.spot < 0 ? 'body' : LOOT_SPOTS[b.spot].kind];
      html = `<p class="lt-q">${esc(LT.swapAsk(lower(accus(out)), lower(accus(nameOf(swap.want.id)))))}</p><p class="lt-where">${esc(LT.swapStays(out, plural(out), where))}</p>
        <div class="sx-answer"><button type="button" class="sx-btn" data-act="cancel">${LT.cancel}</button><button type="button" class="sw-go" data-act="swap">${LT.swap}</button></div>`;
    }
    if (ask.html !== html) ask.innerHTML = ask.html = html;
    ask.hidden = !swap;
    ask.parentElement!.classList.toggle('lt-trade', !!swap);
    $('.lt-line').hidden = $('.lt-all').hidden = !!swap;
    $<HTMLButtonElement>('.lt-all').disabled = !ids.some((id) => b.seen.has(id) && fits(id));
    edges();
    // выбранная вещь не уезжает под вопрос
    if (swap) {
      const view = $('.lt-obj .sx-view');
      const low = grids.obj.children[swap.want.i].getBoundingClientRect().bottom - view.getBoundingClientRect().bottom;
      if (low > 0) view.scrollTop += low / scale() + 4;
    }
  }

  /** item не задан — всё проявленное; n и from — стопка из нажатой ячейки или выбранное число */
  function take(item?: string, n?: number, from?: number) {
    const b = box!;
    const known = Object.keys(b.items).filter((id) => b.seen.has(id));
    const list = item !== undefined ? [item] : known.length === Object.keys(b.items).length ? [undefined] : known;
    const before = { ...bag() } as Record<string, number>;
    b.missed.clear();
    for (const id of list) {
      const r = d.save.act({ t: 'take_loot', spot: b.spot, item: id as ResourceId | undefined, n });
      if (r.t !== 'take_loot') break;
      b.items = r.left;
      // не влезло то из просимого, что осталось лежать
      if (r.full) for (const x of id === undefined ? Object.keys(r.left) : [id]) if ((r.left as Record<string, number>)[x]) b.missed.add(x);
    }
    b.fresh = new Set(Object.entries(bag()).filter(([id, have]) => (have as number) > (before[id] ?? 0)).map(([id]) => id));
    moved(b, from);
  }

  /** положить из рюкзака обратно; false — sim не взял */
  function stow(b: Box, id: string, n: number): boolean {
    const r = d.save.act({ t: 'put_loot', spot: b.spot, item: id as ResourceId, n });
    if (r.t !== 'put_loot' || !Object.keys(r.items).length) return false;
    b.items = r.left;
    // свою вещь герой знает: проявлять заново нечего
    b.seen.add(id);
    if (b.now?.id === id) b.now = null;
    settle(b);
    return true;
  }

  function put(id: string, n: number) {
    const b = box!;
    if (!stow(b, id, n)) return;
    b.missed.clear();
    b.fresh.clear();
    moved(b);
  }

  /** обмен: стопка из рюкзака — в объект, выбранная — в освободившееся место */
  function trade() {
    const b = box!;
    const swap = swapping(b);
    if (!swap) return;
    const [id, n] = stacks(bag())[swap.out];
    const { id: want, i } = swap.want;
    if (stow(b, id, n)) take(want, b.slots[i].n, i);
  }

  function moved(b: Box, from?: number) {
    settle(b, from);
    b.sel = b.out = null;
    d.save.save();
    update();
  }

  const have = (side: Side, id: string) => ((side === 'obj' ? box!.items : bag()) as Record<string, number>)[id] ?? 0;

  /** удержание: спросить, сколько; одну штуку и то, что не влезет, спрашивать не о чем */
  function choose(side: Side, id: string, i: number): boolean {
    const b = box!;
    const max = have(side, id);
    if (max < 2 || (side === 'obj' && !fits(id))) return false;
    const n = Math.ceil(max / 2);
    b.ask = { side, id, i, n, max };
    b.sel = { side, id, i };
    update();
    shell.box.insertAdjacentHTML('beforeend', qtyDialog(art(d, id, 48), nameOf(id), n, max));
    return true;
  }

  function count(n: number) {
    const a = box?.ask;
    if (!a) return;
    a.n = Math.max(1, Math.min(a.max, n));
    paintQty(shell.box, a.n, a.max);
  }

  function unask() {
    const b = box!;
    steps.stop();
    b.ask = b.sel = b.out = null;
    shell.box.querySelector('.sx-veil')?.remove();
    update();
  }

  // проявление, враг рядом и урон — по кадрам, пока окно открыто
  let frame = 0;
  function tick() {
    const b = box;
    if (!b || view !== 'box' || !shell.isOpen) return;
    if (d.hits && d.hits() !== b.hits) return close();
    const near = !!d.foeNear?.();
    const circle = $('.sh-attack');
    if (circle.hidden === near) {
      circle.hidden = !near;
      shell.box.querySelectorAll<HTMLElement>('.lt-near, .lt-alert, .lt-kstrike').forEach((el) => (el.hidden = !near));
      // то же оружие и патроны, что на кнопке боевого HUD
      if (near) circle.innerHTML = document.querySelector('.sh .sh-attack')?.innerHTML ?? '';
    }
    const now = performance.now();
    if (!b.now) {
      const id = Object.keys(b.items).find((x) => !b.seen.has(x));
      if (id) {
        b.now = { id, at: now, ms: revealSec(id) * 1000 };
        update();
      }
    } else if (now - b.now.at >= b.now.ms) {
      const { id } = b.now;
      b.seen.add(id);
      b.now = null;
      void play(`loot_reveal_t${Math.min(2, tierOf(id)) as 0 | 1 | 2}`);
      update();
    }
    if (b.now) $('.lt-now').style.setProperty('--p', Math.min(1, (now - b.now.at) / b.now.ms).toFixed(3));
    frame = requestAnimationFrame(tick);
  }

  function openBox(spot: number) {
    const r = d.save.act({ t: 'open_box', spot });
    if (r.t !== 'open_box') return;
    d.save.save();
    const run = d.save.shelter.sortie;
    const key = spot < 0 ? `body:${run?.at}` : `${d.save.shelter.lootSlot}:${spot}`;
    const seen = revealed.get(key) ?? new Set<string>();
    revealed.set(key, seen);
    void play('ui_glitch');
    if (!Object.keys(r.items).length) void play('search_empty');
    view = 'box';
    const slots = stacks(r.items).map(([id, n]) => ({ id, n }));
    box = { spot, items: r.items, slots, seen, now: null, sel: null, out: null, ask: null, missed: new Set(), fresh: new Set(), hits: d.hits?.() };
    shell.show();
    skeleton(box);
    update();
    cancelAnimationFrame(frame);
    tick();
  }

  function strike() {
    close();
    d.attack?.();
  }

  // ---------- удержание, перетаскивание и «подробнее» ----------
  let drag: { side: Side; id: string; i: number; n: number; x: number; y: number; cell: HTMLElement; ghost?: HTMLElement } | null = null;
  /** после удержания и перетаскивания браузер не должен засчитать клик */
  let swallow = false;
  /** удержание вещи — «сколько»; «−» и «+» под пальцем шагают сами */
  let hold = 0;
  const steps = holdRepeat();
  const release = () => {
    clearTimeout(hold);
    steps.stop();
  };
  const under = (e: PointerEvent) => document.elementFromPoint(e.clientX, e.clientY);
  const over = (e: PointerEvent) => under(e)?.closest<HTMLElement>('[data-drop]')?.dataset.drop;
  const endDrag = () => {
    drag?.ghost?.remove();
    drag?.cell.classList.remove('sx-taken');
    shell.box.querySelector('.sx-target')?.classList.remove('sx-target');
    drag = null;
  };
  shell.box.addEventListener('pointerdown', (e) => {
    swallow = false;
    steps.held = false;
    release();
    shell.box.querySelector('.lt-tip')?.remove();
    if (view !== 'box' || e.button !== 0) return;
    const el = e.target as HTMLElement;
    // удар — по нажатию, как на кнопке HUD
    if (el.closest('.sh-attack')) return strike();
    const step = el.closest<HTMLElement>('[data-step]');
    if (step) return steps.start(() => count((box!.ask?.n ?? 0) + Number(step.dataset.step) * 5));
    const c = el.closest<HTMLElement>('.sw-cell[data-side]');
    if (!c) return;
    const side = c.dataset.side as Side;
    const id = c.dataset.id!;
    const i = Number(c.dataset.i);
    const n = side === 'obj' ? box!.slots[i].n : stacks(bag())[i][1];
    drag = { side, id, i, n, x: e.clientX, y: e.clientY, cell: c };
    hold = window.setTimeout(() => {
      if (!choose(side, id, i)) return;
      swallow = true;
      endDrag();
    }, 450);
  });
  addEventListener('pointermove', (e) => {
    if (!drag) return;
    const k = scale();
    if (!drag.ghost) {
      if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 8) return;
      clearTimeout(hold);
      drag.ghost = document.createElement('div');
      drag.ghost.className = 'sx-ghost';
      drag.ghost.innerHTML = `<span class="sw-plate" style="${tierStyle(drag.id)}" data-n="${short(drag.n)}">${art(d, drag.id, img())}</span><b>${esc(nameOf(drag.id))} × ${num(drag.n)}</b>`;
      shell.box.append(drag.ghost);
      drag.cell.classList.add('sx-taken');
      void play('ui_drag');
    }
    drag.ghost.style.transform = `translate(${e.clientX / k - 36}px, ${e.clientY / k - 36}px)`;
    const to = over(e);
    shell.box.querySelectorAll<HTMLElement>('[data-drop]').forEach((p) => p.classList.toggle('sx-target', p.dataset.drop === to && to !== drag!.side));
  });
  addEventListener('pointerup', (e) => {
    release();
    if (!drag?.ghost) {
      drag = null;
      return;
    }
    const { side, id, i, n } = drag;
    const to = over(e);
    const onto = under(e)?.closest<HTMLElement>('.sw-cell[data-side="bag"]')?.dataset.i;
    swallow = true;
    endDrag();
    if (!to || to === side) return;
    void play('ui_drop');
    if (side === 'bag') put(id, n);
    else if (fits(id)) take(id, n, i);
    else {
      // рюкзак полон: вещь под пальцем — та, на что меняем
      box!.sel = { side, id, i };
      box!.out = onto === undefined ? null : Number(onto);
      update();
    }
  });
  addEventListener('pointercancel', () => {
    release();
    endDrag();
  });
  shell.box.addEventListener('contextmenu', (e) => {
    e.preventDefault(); // долгое касание не открывает меню браузера
    const c = (e.target as HTMLElement).closest<HTMLElement>('.sw-cell[data-side]');
    if (view !== 'box' || !c || !pc()) return;
    endDrag();
    const id = c.dataset.id as ResourceId;
    const tip = document.createElement('div');
    tip.className = 'lt-tip';
    const desc = RESOURCES[id]?.desc;
    tip.innerHTML = `<b>${esc(nameOf(id))}</b>${desc ? `<p>${esc(desc)}</p>` : ''}`;
    tip.style.left = `${e.clientX / scale() + 12}px`;
    tip.style.top = `${e.clientY / scale() + 12}px`;
    shell.box.querySelector('.lt-tip')?.remove();
    shell.box.append(tip);
  });

  function boxClick(e: MouseEvent) {
    if (swallow) {
      swallow = false;
      if (e.detail) return;
    }
    const t = e.target as HTMLElement;
    // тап мимо вопроса «сколько» закрывает его
    if (t.classList.contains('sx-veil')) return unask();
    const el = t.closest<HTMLElement>('[data-act],[data-step],.sw-cell');
    if (!el || !box) return;
    const { act, side, id, i, step } = el.dataset;
    const ask = box.ask;
    if (step) {
      // после удержания отпускание даёт ещё один click — его не считаем
      if (!steps.held || e.detail === 0) count((ask?.n ?? 0) + Number(step));
      steps.held = false;
    } else if (act === 'close') close();
    else if (act === 'all') take();
    // с клавиатуры (Enter) pointerdown не приходит
    else if (act === 'attack') strike();
    else if (act === 'max') count(ask?.max ?? 1);
    else if (act === 'cancel') unask();
    else if (act === 'swap') trade();
    else if (act === 'move' && ask) {
      unask();
      if (ask.side === 'obj') take(ask.id, ask.n, ask.i);
      else put(ask.id, ask.n);
    } else if (side) tap(side as Side, id!, Number(i));
  }

  /** тап выбирает, второй тап переносит всю стопку; при обмене тап по рюкзаку меняет, что отдать */
  function tap(side: Side, id: string, i: number) {
    const b = box!;
    const sel = b.sel;
    const swap = swapping(b);
    if (swap && side === 'bag') b.out = i;
    else if (sel?.side === side && sel.i === i && sel.id === id) {
      if (side === 'bag') return put(id, stacks(bag())[i][1]);
      if (!swap) return take(id, b.slots[i].n, i);
    } else {
      b.sel = { side, id, i };
      b.out = null;
    }
    update();
  }

  // игра идёт: пока открыт обыск, клавиши боя и двора молчат, ходьба работает
  addEventListener('keydown', (e) => {
    if (view !== 'box' || !shell.isOpen || MOVE_KEYS.test(e.code) || e.ctrlKey || e.metaKey || e.altKey) return;
    e.stopImmediatePropagation();
    if ((e.code === 'Space' || e.code === 'KeyJ') && d.foeNear?.()) {
      e.preventDefault();
      if (!e.repeat) strike();
    } else if (e.code === 'KeyF' && !e.repeat && !box?.ask && !$<HTMLButtonElement>('.lt-all').disabled) take();
  }, true);

  addEventListener('resize', () => {
    if (!shell.isOpen) return;
    if (view === 'box') update();
    else edges();
  });
  device.onChange(() => {
    if (!shell.isOpen) return;
    if (view !== 'box') return render();
    box!.ask = null;
    skeleton(box!);
    update();
  });

  function close() {
    cancelAnimationFrame(frame);
    release();
    endDrag();
    shell.hide();
  }

  function render() {
    shell.box.innerHTML = bagView();
    watch();
  }

  shell.box.addEventListener('click', (e) => {
    if (view === 'box') return boxClick(e);
    const el = (e.target as HTMLElement).closest<HTMLElement>('[data-act],[data-cell]');
    if (!el) return;
    if (el.dataset.act === 'close') shell.hide();
    else if (el.dataset.act === 'use') {
      const why = carried.use(el.dataset.id!);
      if (why) sayGain(why === 'full' ? LT.sated : LT.fullHp, el.dataset.id);
      // пока окно открыто, бой стоит: еда и лекарство применяются уже в бою
      else shell.hide();
    }
    else if (el.dataset.cell) {
      at = Number(el.dataset.cell);
      const top = $('.lt-bag .sx-view').scrollTop;
      render();
      $('.lt-bag .sx-view').scrollTop = top; // выбор вещи не отматывает список наверх
    }
  });

  // Tab открывает рюкзак (sortieHud.ts) — он же и закрывает; в старом «Обыске» клавиша остаётся за переходом по кнопкам.
  // Перехват раньше HUD: тот же Tab не должен открыть рюкзак снова
  addEventListener('keydown', (e) => {
    if (e.code !== 'Tab' || !shell.isOpen || view !== 'bag') return;
    e.preventDefault();
    e.stopImmediatePropagation();
    if (!e.repeat) shell.hide();
  }, true);

  return {
    open: openBox,
    openBag() {
      view = 'bag';
      at = 0;
      shell.show();
      render();
    },
    close,
    get isOpen() {
      return shell.isOpen;
    },
    get isBag() {
      return shell.isOpen && view === 'bag';
    },
  };
}
