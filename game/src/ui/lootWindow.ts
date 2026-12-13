// Окно обыска и рюкзак в поле, Интерфейс 2.0: ui-lab/ui2 C_s_loot, _done, _full, _pc, _done_pc, C_s_loot_bag.
// Обыск: две сетки «объект | рюкзак», находки проявляются по одной, берёт sim (open_box, take_loot); игра не на паузе.
// Старый вызов open(found, spot) — находки уже в рюкзаке (sim search) — живёт, пока сцена не перейдёт на open(spot).
import { play } from '../audio';
import { device } from '../device';
import { LOOT_SPOTS, RESOURCES, bagSize, bagUsed, isRare, registry, type ResourceId, type SpotLoot, type Yield } from '../sim/index.ts';
import {
  KT, art, esc, header, nameOf, num, sortieShell, stacks, tierOf, tierStyle, type SortieWinDeps,
} from './sortieKit';
import { scrollEdges } from './stashWindow';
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
  taken: 'Взято в рюкзак',
  rest: 'Взято в рюкзак. Остальное не влезло',
  empty: 'Пусто',
  full: 'Не влезло: рюкзак полон',
  pockets: 'Карманы',
  eat: 'Съесть',
  heal: 'Лечиться',
  fullHp: 'Здоровье полное',
  sated: 'Вы сыты',
  searching: 'Идёт поиск',
  searched: 'Обыскан',
  missed: (n: number) => `Не влезло: ${n} ${n % 10 === 1 && n % 100 !== 11 ? 'вещь' : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? 'вещи' : 'вещей'}`,
  again: 'Ещё раз — в рюкзак',
  noRoom: 'Рюкзак полон',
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
  foundKeys: [['Esc', 'Закрыть']],
};
/** сколько проявляется находка, с: от 0,5 до 1,5 — чем реже вещь, тем дольше */
const revealSec = (id: string) => Math.min(1.5, 0.5 + 0.25 * Math.max(tierOf(id), isRare(id as ResourceId) ? 3 : 0));
/** клавиши ходьбы: окно их не забирает */
const MOVE_KEYS = /^(Key[WASD]|Arrow)/;
/** названия мест обыска — заголовки таблиц «Лут.md» */
const SPOT: Record<(typeof LOOT_SPOTS)[number]['kind'], string> = {
  mower: 'Остов косилки', toolbox: 'Ящик с инструментом', panel: 'Электрощит', household: 'Бытовой шкаф', cargo: 'Грузовой контейнер',
};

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
  /** открыть обыск места (spot −1 — тело с рюкзаком); окно само зовёт open_box и take_loot */
  open(spot: number): void;
  /** старый путь: результат search (SortieDeps.onLoot); spot — номер места из LOOT_SPOTS, если известен */
  open(r: SpotLoot, spot?: number): void;
  openBag(): void;
  close(): void;
  readonly isOpen: boolean;
}

/** открытый объект: что лежит, что выбрано */
interface Box {
  spot: number;
  items: Yield;
  /** ячейки объекта по порядку, как при открытии: взятая остаётся пустой на месте до нового обыска */
  slots: [string, number][];
  seen: Set<string>;
  now: { id: string; at: number; ms: number } | null;
  sel: { side: 'obj' | 'bag'; id: string; i: number } | null;
  /** не влезли в рюкзак при последней попытке */
  missed: Set<string>;
  /** только что легли в рюкзак — вспышка */
  fresh: Set<string>;
  hits: number | undefined;
}

export function createLootWindow(d: LootDeps): LootWindow {
  let view: 'box' | 'bag' | 'found' = 'bag';
  let found: { r: SpotLoot; spot?: number } | null = null;
  let box: Box | null = null;
  /** проявленное не сбрасывается, пока лежит то же самое */
  const revealed = new Map<string, Set<string>>();
  /** выбранная ячейка рюкзака */
  let at = 0;
  const shell = sortieShell('so-loot sx', LT.title, () => close());
  const bag = () => d.save.shelter.sortie?.bag ?? {};
  const places = () => KT.places(bagUsed(bag()), bagSize(d.save.shelter));

  const pc = () => shell.box.classList.contains('pc');
  const $ = <T extends HTMLElement = HTMLElement>(sel: string) => shell.box.querySelector<T>(sel)!;
  const img = () => (pc() ? 54 : 48);

  // ---------- общая разметка: половины .sx, шапка со значком, подсказки на ПК ----------
  const bagPic = () => `<i class="lt-bagpic">${ui('bag', pc() ? 48 : 36)}</i>`;
  const head = (pic: string, name: string, cap = '', strong = false) =>
    `${pic}<div><b>${esc(name)}</b><span class="sx-cap${strong ? ' lt-strong' : ''}">${esc(cap)}</span></div>`;
  const side = (name: 'obj' | 'bag', top: string, body: string, foot = '') => `<section class="sx-side lt-${name}" data-drop="${name}">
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

  /** старый путь (SortieDeps.onLoot): найденное sim уже положил в рюкзак — так и пишем */
  function searchView(r: SpotLoot, spot?: number): string {
    const kind = spot === undefined ? undefined : LOOT_SPOTS[spot]?.kind;
    const got = stacks(r.items);
    const size = bagSize(d.save.shelter);
    const note = got.length ? (r.full ? LT.rest : LT.taken) : r.full ? LT.full : LT.empty;
    const still = ([id, n]: [string, number]) =>
      `<span class="sw-cell" role="img" aria-label="${esc(nameOf(id))}, ${n}" data-n="${short(n)}" style="${tierStyle(id)}">${art(d, id, img())}</span>`;
    const cols = pc() ? 5 : 4;
    return `${header({ title: LT.title, close: true })}
      <div class="sx-main">
        ${side('obj', head(kind ? boxPic(BOX[kind]) : bagPic(), kind ? SPOT[kind] : LT.body, note, !!r.full), grid(pad(got.map(still), Math.max(cols * 2, Math.ceil(got.length / cols) * cols))))}
        ${side('bag', head(bagPic(), KT.bag, places(), bagUsed(bag()) >= size), grid(pad(stacks(bag()).map(still), size)))}
      </div>${keysBar(LT.foundKeys)}`;
  }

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
        ${side('obj', head(picOf(b.spot), titleOf(b.spot)), grid(), `<div class="lt-foot"><div class="lt-line" role="status"></div><button type="button" class="sw-go lt-all" data-act="all">${LT.takeAll}${kbd}</button></div>`)}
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

  const cell = (side: 'obj' | 'bag', id: string, n: number, i: number, cls: string) =>
    `<button type="button" class="sw-cell${cls}" data-side="${side}" data-id="${esc(id)}" data-i="${i}" data-n="${short(n)}" style="${tierStyle(id)}" aria-label="${esc(nameOf(id))}, ${n}" title="${esc(nameOf(id))}">${art(d, id, img())}</button>`;

  function update() {
    const b = box!;
    const items = b.items as Record<string, number>;
    const ids = Object.keys(items);
    const size = bagSize(d.save.shelter);
    const on = (side: string, i: number) => (b.sel?.side === side && b.sel.i === i ? ' sx-on' : '');

    const rest = { ...items };
    const obj = b.slots.map(([id, max], i) => {
      if (!b.seen.has(id)) {
        if (id !== b.now?.id || b.slots.findIndex(([x]) => x === id) !== i) return `<div class="lt-rv lt-wait" role="img" aria-label="${LT.hidden}"></div>`;
        return `<div class="lt-rv lt-now" role="progressbar" aria-label="${LT.revealing}" style="${tierStyle(id)}">${art(d, id, img())}<i class="lt-scan"></i><i class="lt-corners"></i><i class="lt-bar"><i></i></i></div>`;
      }
      const n = Math.min(max, rest[id] ?? 0);
      rest[id] = (rest[id] ?? 0) - n;
      return n ? cell('obj', id, n, i, on('obj', i)) : emptyCell();
    });
    const cols = pc() ? 5 : 4;
    fill($('.lt-obj .sx-grid'), pad(obj, Math.max(cols * 2, Math.ceil(obj.length / cols) * cols)));

    const packed = stacks(bag());
    const last = new Map(packed.map(([id], i) => [id, i]));
    fill($('.lt-bag .sx-grid'), pad(packed.map(([id, n], i) =>
      cell('bag', id, n, i, on('bag', i) + (b.fresh.has(id) && last.get(id) === i ? ' lt-fl' : ''))), size));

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
    const count = !sel ? 0 : sel.side === 'obj' ? items[sel.id] : packed[sel.i]?.[1];
    $('.lt-line').innerHTML = sel && count
      ? `<b>${esc(nameOf(sel.id))} × ${num(count)}</b>${sel.side === 'obj' ? `<span>${fits(sel.id) ? LT.again : LT.noRoom}</span>` : ''}`
      : '';
    $<HTMLButtonElement>('.lt-all').disabled = !ids.some((id) => b.seen.has(id) && fits(id));
    edges();
  }

  /** item не задан — всё проявленное */
  function take(item?: string) {
    const b = box!;
    const known = Object.keys(b.items).filter((id) => b.seen.has(id));
    const list = item !== undefined ? [item] : known.length === Object.keys(b.items).length ? [undefined] : known;
    const before = { ...bag() } as Record<string, number>;
    b.missed.clear();
    for (const id of list) {
      const r = d.save.act({ t: 'take_loot', spot: b.spot, item: id as ResourceId | undefined });
      if (r.t !== 'take_loot') break;
      b.items = r.left;
      // не влезло то из просимого, что осталось лежать
      if (r.full) for (const x of id === undefined ? Object.keys(r.left) : [id]) if ((r.left as Record<string, number>)[x]) b.missed.add(x);
    }
    b.fresh = new Set(Object.entries(bag()).filter(([id, n]) => (n as number) > (before[id] ?? 0)).map(([id]) => id));
    b.sel = null;
    d.save.save();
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
    box = { spot, items: r.items, slots: stacks(r.items), seen, now: null, sel: null, missed: new Set(), fresh: new Set(), hits: d.hits?.() };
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

  // ---------- перетаскивание и «подробнее» ----------
  let drag: { id: string; i: number; x: number; y: number; cell: HTMLElement; ghost?: HTMLElement } | null = null;
  /** после перетаскивания браузер не должен засчитать клик */
  let swallow = false;
  const over = (e: PointerEvent) => document.elementFromPoint(e.clientX, e.clientY)?.closest<HTMLElement>('[data-drop]')?.dataset.drop;
  const endDrag = () => {
    drag?.ghost?.remove();
    drag?.cell.classList.remove('sx-taken');
    shell.box.querySelector('.sx-target')?.classList.remove('sx-target');
    drag = null;
  };
  shell.box.addEventListener('pointerdown', (e) => {
    swallow = false;
    shell.box.querySelector('.lt-tip')?.remove();
    if (view !== 'box' || e.button !== 0) return;
    const el = e.target as HTMLElement;
    // удар — по нажатию, как на кнопке HUD
    if (el.closest('.sh-attack')) return strike();
    const c = el.closest<HTMLElement>('.sw-cell[data-side="obj"]');
    if (c) drag = { id: c.dataset.id!, i: Number(c.dataset.i), x: e.clientX, y: e.clientY, cell: c };
  });
  addEventListener('pointermove', (e) => {
    if (!drag) return;
    const k = scale();
    if (!drag.ghost) {
      if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 8) return;
      const n = (box!.items as Record<string, number>)[drag.id];
      drag.ghost = document.createElement('div');
      drag.ghost.className = 'sx-ghost';
      drag.ghost.innerHTML = `<span class="sw-plate" style="${tierStyle(drag.id)}" data-n="${short(n)}">${art(d, drag.id, pc() ? 54 : 48)}</span><b>${esc(nameOf(drag.id))} × ${num(n)}</b>`;
      shell.box.append(drag.ghost);
      drag.cell.classList.add('sx-taken');
      void play('ui_drag');
    }
    drag.ghost.style.transform = `translate(${e.clientX / k - 36}px, ${e.clientY / k - 36}px)`;
    $('.lt-bag').classList.toggle('sx-target', over(e) === 'bag');
  });
  addEventListener('pointerup', (e) => {
    if (!drag?.ghost) {
      drag = null;
      return;
    }
    const { id } = drag;
    const drop = over(e) === 'bag';
    swallow = true;
    endDrag();
    if (drop) {
      void play('ui_drop');
      take(id);
    }
  });
  addEventListener('pointercancel', endDrag);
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
      return;
    }
    const el = (e.target as HTMLElement).closest<HTMLElement>('[data-act],.sw-cell');
    if (!el || !box) return;
    const { act, side, id, i } = el.dataset;
    if (act === 'close') close();
    else if (act === 'all') take();
    // с клавиатуры (Enter) pointerdown не приходит
    else if (act === 'attack') strike();
    else if (side) {
      const sel = box.sel;
      // второй тап по выбранной вещи объекта переносит всю стопку
      if (side === 'obj' && sel?.side === 'obj' && sel.i === Number(i) && sel.id === id) return take(id);
      box.sel = { side: side as 'obj' | 'bag', id: id!, i: Number(i) };
      update();
    }
  }

  // игра идёт: пока открыт обыск, клавиши боя и двора молчат, ходьба работает
  addEventListener('keydown', (e) => {
    if (view !== 'box' || !shell.isOpen || MOVE_KEYS.test(e.code) || e.ctrlKey || e.metaKey || e.altKey) return;
    e.stopImmediatePropagation();
    if ((e.code === 'Space' || e.code === 'KeyJ') && d.foeNear?.()) {
      e.preventDefault();
      if (!e.repeat) strike();
    } else if (e.code === 'KeyF' && !e.repeat && !$<HTMLButtonElement>('.lt-all').disabled) take();
  }, true);

  addEventListener('resize', () => {
    if (shell.isOpen) edges();
  });
  device.onChange(() => {
    if (!shell.isOpen) return;
    if (view !== 'box') return render();
    skeleton(box!);
    update();
  });

  function close() {
    cancelAnimationFrame(frame);
    endDrag();
    shell.hide();
  }

  function render() {
    shell.box.innerHTML = view === 'found' ? searchView(found!.r, found!.spot) : bagView();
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
    open(r: SpotLoot | number, spot?: number) {
      if (typeof r === 'number') return openBox(r);
      void play('ui_glitch');
      view = 'found';
      found = { r, spot };
      shell.show();
      render();
    },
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
  };
}
