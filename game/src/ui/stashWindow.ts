// Окно «Ящик» (stash_box), Интерфейс 2.0: ui-lab/ui2 C_chest_store, _store_scroll, _qty и C_chest_pc.
// Две сетки: слева ящик, справа склад. Телефон: одна штука переезжает по тапу, стопка — через «сколько».
// ПК: ещё перетаскивание и Shift+клик (вся стопка), Ctrl+клик (половина). Переносит sim (stash_put, stash_take).
import { loop, play } from '../audio';
import {
  BUILDING_NAME, ITEM_NAME, entries, gearKind, isRare, stashCapacity, stashLevel, stashUsed,
  type ResourceId, type Shelter,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { device } from '../device';
import { itemArt, silhouette } from './itemArt';
import { ICON, SORT_KEY, ST, TABS, chainOrder, esc, groupOf, loadSort, num, short, type Sort, type Tab } from './storage';
import { tierStyle } from './sortieKit';
import { upgradeButton } from './upgradeButton';
import { bindScale } from './winScale';
import './stashWindow.css';

// design/Тексты интерфейса 2.0.md, §10.1 (box.*)
const BT = {
  inBox: 'В ящике',
  stock: 'Склад',
  cap: (n: number, of: number) => `${n} из ${of} мест`,
  takeAll: 'Взять всё',
  putAll: 'Положить всё',
  partialPut: (n: number, of: number) => `Положено ${n} из ${of}. В ящике нет места`,
  full: 'Ящик полон',
  error: 'Не получилось. Попробуй ещё раз',
  less: 'Меньше',
  more: 'Больше',
  all: 'Всё',
  of: (n: number) => `из ${num(n)}`,
  move: (n: number) => `Переложить ${num(n)}`,
  cancel: 'Отмена',
  howMany: (name: string) => `Сколько: ${name}`,
  empty: 'Пустое место',
  keys: { back: 'Назад', click: 'Выбрать количество', shift: 'всё', ctrl: 'половина', drag: 'Переложить' },
};

/** «Сколько переложить»: тот же вопрос задаёт окно обыска (pic — готовая разметка значка) */
export function qtyDialog(pic: string, name: string, n: number, max: number): string {
  return `<div class="sx-veil"><div class="sx-dialog" role="dialog" aria-label="${esc(BT.howMany(name))}">
    <div class="sx-what">${pic}<b>${esc(name)}</b></div>
    <div class="sx-count">
      <button type="button" data-step="-1" aria-label="${BT.less}" ${n <= 1 ? 'disabled' : ''}>−</button>
      <span role="spinbutton" aria-valuenow="${n}"><b class="m">${num(n)}</b> <small>${BT.of(max)}</small></span>
      <button type="button" data-step="1" aria-label="${BT.more}" ${n >= max ? 'disabled' : ''}>+</button>
      <button type="button" class="sx-max" data-act="max">${BT.all}</button>
    </div>
    <div class="sx-answer"><button type="button" class="sx-btn" data-act="cancel">${BT.cancel}</button><button type="button" class="sw-go" data-act="move">${BT.move(n)}</button></div>
  </div></div>`;
}

/** счётчик меняется на месте: кнопку под пальцем нельзя перерисовывать, пока её держат */
export function paintQty(root: HTMLElement, n: number, max: number): void {
  const q = root.querySelector('.sx-count [role="spinbutton"]')!;
  q.setAttribute('aria-valuenow', String(n));
  q.querySelector('b')!.textContent = num(n);
  root.querySelector('[data-act="move"]')!.textContent = BT.move(n);
  root.querySelector<HTMLButtonElement>('[data-step="-1"]')!.disabled = n <= 1;
  root.querySelector<HTMLButtonElement>('[data-step="1"]')!.disabled = n >= max;
}

/** удержание «−» и «+»: через 0,45 с шагает само; held — отпускание даст ещё один click, его не считают */
export function holdRepeat() {
  let wait = 0, repeat = 0;
  const h = {
    held: false,
    start(step: () => void) {
      wait = window.setTimeout(() => {
        h.held = true;
        loop('ui_count', true);
        step();
        repeat = window.setInterval(step, 200);
      }, 450);
    },
    stop() {
      clearTimeout(wait);
      clearInterval(repeat);
      loop('ui_count', false);
    },
  };
  return h;
}

export interface StashDeps {
  layer: HTMLElement;
  save: Opened;
  icon(id: string): string | undefined;
  changed(): void;
  say(text: string): void;
  /** «Улучшить»: окно уже закрыто, открыть окно постройки */
  upgrade(): void;
}

/** откуда берём: из ящика или со склада */
type Side = 'box' | 'stock';
type Stack = [ResourceId, number];

/** уголки и ручка крышки ящика на ПК (C_chest_pc) */
const CORNER = '<svg class="sx-corner" width="26" height="26" viewBox="0 0 22 22" aria-hidden="true"><path d="M1 1h20v6H7v14H1z" fill="#5E6B7A" stroke="#0A0E13"/><circle cx="4.5" cy="4.5" r="2" fill="#A9B4C0"/><circle cx="15" cy="4" r="1.6" fill="#A9B4C0"/><circle cx="4" cy="15" r="1.6" fill="#A9B4C0"/></svg>';
const LID = `${CORNER.repeat(4)}<i class="sx-handle"></i>`;
const SWAP = '<svg class="sx-swap" width="36" height="36" viewBox="0 0 28 28" aria-hidden="true"><path d="M4 9h18l-5-5M24 19H6l5 5" stroke="#8291A5" stroke-width="2.4" fill="none" stroke-linecap="round" stroke-linejoin="round"/></svg>';

/** затухание у краёв и ползунок: видно, что сетка прокручивается (разметка .sx-scroll > .sx-view; её же берёт «Обыск») */
export function scrollEdges(view: HTMLElement): void {
  const wrap = view.parentElement!;
  const { scrollTop: at, scrollHeight: h, clientHeight: seen } = view;
  wrap.classList.toggle('over', h - seen > 1);
  wrap.classList.toggle('more-up', at > 1);
  wrap.classList.toggle('more-down', at < h - seen - 1);
  const thumb = wrap.querySelector<HTMLElement>('.sx-track b')!;
  thumb.style.top = `${(at / h) * 100}%`;
  thumb.style.height = `${(seen / h) * 100}%`;
}

let win: { open(): void } | null = null;
/** Открыть окно ящика; само окно создаётся при первом открытии */
export function openStash(d: StashDeps): void {
  (win ??= createStashWindow(d)).open();
}

function createStashWindow(d: StashDeps) {
  const back = document.createElement('div');
  back.className = 'sw-back';
  back.hidden = true;
  const box = document.createElement('div');
  box.className = 'sw sx';
  box.setAttribute('role', 'dialog');
  back.append(box);
  d.layer.append(back);
  back.addEventListener('pointerdown', (e) => e.stopPropagation());

  let tab: Tab = 'all';
  let sort: Sort = 'chain';
  let menu = false;
  /** открыт вопрос «сколько» */
  let ask: { side: Side; id: ResourceId; n: number; max: number } | null = null;
  const s = (): Shelter => d.save.shelter;
  const pc = () => box.classList.contains('pc');

  bindScale(box);
  device.onChange(() => {
    if (!back.hidden) render();
  });

  // ---------- вещи ----------
  const nameOf = (id: ResourceId) => ITEM_NAME[id] ?? id;
  const inTab = (id: ResourceId, t: Tab) => t === 'all' || (t === 'rare' ? isRare(id) : groupOf(id) === t);
  /** всё, что есть на этой стороне; снаряжению место в гардеробе */
  function all(side: Side): Stack[] {
    const src = side === 'box' ? s().stash : s().storage.snapshot();
    return (entries(src) as Stack[]).filter(([id, n]) => n > 0 && gearKind(id) === null);
  }
  /** то, что видно на вкладке, в порядке склада */
  function shown(side: Side): Stack[] {
    const rank = chainOrder();
    const chain = (a: Stack, b: Stack) => (rank.get(a[0]) ?? rank.size) - (rank.get(b[0]) ?? rank.size);
    const at = (id: ResourceId) => s().got[id]?.at ?? 0;
    const by: Record<Sort, (a: Stack, b: Stack) => number> = {
      chain,
      name: (a, b) => nameOf(a[0]).localeCompare(nameOf(b[0]), 'ru'),
      count: (a, b) => b[1] - a[1] || chain(a, b),
      fresh: (a, b) => at(b[0]) - at(a[0]) || chain(a, b),
    };
    return all(side).filter(([id]) => inTab(id, tab)).sort(by[sort]);
  }

  const pic = (id: ResourceId) => {
    const u = d.icon(id) ?? itemArt(id);
    return u ? `<img src="${u}" alt="" draggable="false">` : silhouette(id, 48);
  };
  const cell = (side: Side, [id, n]: Stack) =>
    `<button type="button" class="sw-cell${ask && ask.side === side && ask.id === id ? ' sx-on' : ''}" data-side="${side}" data-id="${esc(id)}" data-n="${short(n)}" style="${tierStyle(id)}" aria-label="${esc(nameOf(id))}, ${n}" title="${esc(nameOf(id))}">${pic(id)}</button>`;

  // ---------- отрисовка ----------
  function panel(side: Side): string {
    const list = shown(side);
    const level = stashLevel(s());
    const free = side === 'box' ? Math.max(0, stashCapacity(level) - stashUsed(s())) : 0;
    const holes = `<span class="sx-hole" role="img" aria-label="${BT.empty}"></span>`.repeat(free);
    const icon = side === 'box' ? d.icon(`stash_box_${level}`) : pc() ? d.icon('storage') : undefined;
    const title = side === 'box'
      ? `${pc() ? '' : `<b>${BT.inBox}</b>`}<span class="sx-cap">${BT.cap(stashUsed(s()), stashCapacity(level))}</span>`
      : `<b>${BT.stock}</b>`;
    // на телефоне «взять всё» и «положить всё» — в шапке своей половины, на ПК — крупно внизу
    const act = pc() ? '' : allButton(side, 'sx-btn');
    return `<section class="sx-side sx-${side}" data-drop="${side}">${pc() && side === 'box' ? LID : ''}
      <header class="sx-head">${icon ? `<img src="${icon}" alt="">` : ''}<div>${title}</div>${act}</header>
      <div class="sx-scroll"><div class="sx-view"><div class="sx-grid">${list.map((it) => cell(side, it)).join('')}${holes}</div></div>
        <i class="sx-fade up"></i><i class="sx-fade down"></i><i class="sx-track" aria-hidden="true"><b></b></i></div>
    </section>`;
  }

  function allButton(side: Side, cls: string): string {
    const key = pc() ? `<kbd>${side === 'box' ? 'F' : 'R'}</kbd>` : '';
    const label = side === 'box' ? BT.takeAll : BT.putAll;
    return `<button type="button" class="${cls}" data-all="${side}" ${shown(side).length ? '' : 'disabled'}>${label}${key}</button>`;
  }

  const dialog = () => (ask ? qtyDialog(pic(ask.id), nameOf(ask.id), ask.n, ask.max) : '');

  const key = (k: string, label: string) => `<span><kbd>${k}</kbd> ${label}</span>`;

  function render() {
    const items = [...all('box'), ...all('stock')];
    const tabs = TABS.filter(([t]) => t === 'all' || items.some(([id]) => inTab(id, t)));
    if (!tabs.some(([t]) => t === tab)) tab = 'all';
    const title = BUILDING_NAME.stash_box;
    box.setAttribute('aria-label', title);

    const scrolls = [...box.querySelectorAll('.sx-view')].map((v) => v.scrollTop);
    const tabScroll = box.querySelector('.sw-tabs')?.scrollLeft ?? 0;
    const bar = `<div class="sw-tabs" role="tablist">${tabs.map(([t, name]) => `<button type="button" role="tab" aria-selected="${t === tab}" data-tab="${t}" data-label="${name}">${name}</button>`).join('')}</div>`;
    const options = (Object.keys(ST.sort) as Sort[]).map((k) => `<button type="button" role="option" aria-selected="${k === sort}" data-sort="${k}"${k === 'chain' ? ` title="${ST.chainHint}"` : ''}>${ST.sort[k]}${k === sort ? ICON.tick : ''}</button>`).join('');

    box.innerHTML = `
      <header class="sw-top">
        <button type="button" class="sw-ico" data-act="back" aria-label="${ST.back}">${ICON.back}</button>
        <h1>${title}</h1>
        ${pc() ? '' : bar}
        <span class="sw-right">${upgradeButton(s(), 'stash_box')}
          <span class="sw-cr" role="img" aria-label="${s().credits} ${ST.cr}">${ICON.coin(18)}<b class="m">${num(s().credits)}</b></span>
          <button type="button" class="sw-ico" data-act="close" aria-label="${ST.close}">${ICON.close}</button></span>
      </header>
      ${pc() ? `<div class="sw-filters">${bar}
        <button type="button" class="sw-sort" data-act="menu" aria-haspopup="listbox" aria-expanded="${menu}" aria-label="${ST.sortBy}: ${ST.sort[sort]}"><span><small>${ST.sortBy}</small><b>${ST.sort[sort]}</b></span>${ICON.down}</button>
      </div>` : ''}
      <div class="sx-main">${panel('box')}${pc() ? SWAP : ''}${panel('stock')}</div>
      ${pc() ? `<div class="sx-actions">${allButton('box', 'sw-go')}${allButton('stock', 'sx-btn')}</div>
      <div class="sw-keys sx-keys">${key('Esc', BT.keys.back)}${key('ЛКМ', BT.keys.click)}${key('Shift', `+ клик: ${BT.keys.shift}`)}${key('Ctrl', `+ клик: ${BT.keys.ctrl}`)}${key('Тяни', BT.keys.drag)}</div>` : ''}
      ${menu ? `<div class="sw-veil" data-act="menu"></div><div class="sw-menu" role="listbox" aria-label="${ST.sortBy}">${options}</div>` : ''}
      ${dialog()}`;

    box.querySelectorAll<HTMLElement>('.sx-view').forEach((v, i) => {
      v.scrollTop = scrolls[i] ?? 0;
      v.addEventListener('scroll', () => scrollEdges(v), { passive: true });
      scrollEdges(v);
    });
    const tabsEl = box.querySelector('.sw-tabs');
    if (tabsEl) {
      tabsEl.scrollLeft = tabScroll;
      tabsEl.addEventListener('scroll', fadeTabs, { passive: true });
      fadeTabs();
    }
  }

  function fadeTabs() {
    const el = box.querySelector<HTMLElement>('.sw-tabs');
    if (!el) return;
    el.classList.toggle('more-l', el.scrollLeft > 1);
    el.classList.toggle('more-r', el.scrollLeft + el.clientWidth < el.scrollWidth - 1);
  }
  addEventListener('resize', () => {
    if (back.hidden) return;
    box.querySelectorAll<HTMLElement>('.sx-view').forEach(scrollEdges);
    fadeTabs();
  });

  // ---------- перенос ----------
  function send(side: Side, id: ResourceId, n: number) {
    const r = d.save.act({ t: side === 'box' ? 'stash_take' : 'stash_put', item: id, n });
    return (r.t === 'stash_take' || r.t === 'stash_put') && r.ok ? null : 'reason' in r ? String(r.reason) : 'error';
  }
  function commit() {
    d.save.save();
    d.changed();
    render();
  }
  function move(side: Side, id: ResourceId, n: number) {
    const fail = send(side, id, n);
    if (fail) d.say(fail === 'full' ? BT.full : BT.error);
    commit();
  }
  /** всё с вкладки; в ящик ложится то, чему хватило мест, склад без предела */
  function moveAll(side: Side) {
    const list = shown(side);
    if (!list.length) return;
    const done = list.filter(([id, n]) => !send(side, id, n)).length;
    if (done < list.length) d.say(side === 'stock' ? (done ? BT.partialPut(done, list.length) : BT.full) : BT.error);
    commit();
  }
  /** тап или клик по вещи: одна штука переезжает сразу, для стопки спрашиваем сколько */
  function choose(side: Side, id: ResourceId) {
    const max = all(side).find(([x]) => x === id)?.[1] ?? 0;
    if (max === 1) return move(side, id, 1);
    if (!max) return;
    // полный ящик не спрашивает «сколько» про вещь, которой в нём нет
    if (side === 'stock' && !s().stash[id] && stashUsed(s()) >= stashCapacity(stashLevel(s()))) return d.say(BT.full);
    ask = { side, id, n: Math.ceil(max / 2), max };
    render();
  }
  const countOf = (side: Side, id: ResourceId) => all(side).find(([x]) => x === id)?.[1] ?? 0;

  function setCount(n: number) {
    if (!ask) return;
    ask.n = Math.max(1, Math.min(ask.max, n));
    paintQty(box, ask.n, ask.max);
  }

  // ---------- мышь и касания ----------
  const steps = holdRepeat();
  /** ПК: вещь под мышью; ghost появляется, когда её потянули */
  let drag: { side: Side; id: ResourceId; x: number; y: number; cell: HTMLElement; ghost?: HTMLElement } | null = null;
  /** после перетаскивания и Ctrl+клика на Mac браузер не должен открыть «сколько» */
  let swallow = false;
  /** окно открывает тап по двору: его же click прилетает уже в окно — считаем только нажатия, начатые внутри */
  let armed = false;
  const release = () => steps.stop();
  const dropSide = (e: PointerEvent) => document.elementFromPoint(e.clientX, e.clientY)?.closest<HTMLElement>('[data-drop]')?.dataset.drop;
  function endDrag() {
    drag?.ghost?.remove();
    drag?.cell.classList.remove('sx-taken');
    box.querySelector('.sx-target')?.classList.remove('sx-target');
    drag = null;
  }

  box.addEventListener('pointerdown', (e) => {
    const t = e.target as HTMLElement;
    armed = true;
    steps.held = false;
    swallow = false;
    release();
    if (e.button !== 0) return;
    const step = t.closest<HTMLElement>('[data-step]');
    if (step) {
      const dir = Number(step.dataset.step) * 5;
      steps.start(() => setCount((ask?.n ?? 0) + dir));
      return;
    }
    const c = t.closest<HTMLElement>('.sw-cell');
    if (c && e.pointerType === 'mouse' && !e.ctrlKey && !e.shiftKey && !e.metaKey) {
      drag = { side: c.dataset.side as Side, id: c.dataset.id as ResourceId, x: e.clientX, y: e.clientY, cell: c };
    }
  });
  addEventListener('pointermove', (e) => {
    if (!drag) return;
    if (!drag.ghost) {
      if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return;
      const n = countOf(drag.side, drag.id);
      drag.ghost = document.createElement('div');
      drag.ghost.className = 'sx-ghost';
      drag.ghost.innerHTML = `<span class="sw-plate" style="${tierStyle(drag.id)}" data-n="${short(n)}">${pic(drag.id)}</span><b>${esc(nameOf(drag.id))} × ${num(n)}</b>`;
      box.append(drag.ghost);
      drag.cell.classList.add('sx-taken');
      void play('ui_drag');
    }
    const k = Number(box.style.getPropertyValue('--s')) || 1;
    drag.ghost.style.transform = `translate(${e.clientX / k - 36}px, ${e.clientY / k - 36}px)`;
    const over = dropSide(e);
    box.querySelectorAll<HTMLElement>('[data-drop]').forEach((p) => p.classList.toggle('sx-target', p.dataset.drop === over && over !== drag!.side));
  });
  addEventListener('pointerup', (e) => {
    release();
    if (!drag?.ghost) {
      drag = null;
      return;
    }
    const { side, id } = drag;
    const over = dropSide(e);
    swallow = true;
    endDrag();
    if (over && over !== side) {
      void play('ui_drop');
      move(side, id, countOf(side, id));
    }
  });
  addEventListener('pointercancel', () => {
    release();
    endDrag();
  });
  // долгое касание не должно открывать системное меню; на Mac Ctrl+клик приходит сюда, а не в click
  box.addEventListener('contextmenu', (e) => {
    e.preventDefault();
    const c = (e.target as HTMLElement).closest<HTMLElement>('.sw-cell');
    if (!c || !e.ctrlKey) return;
    swallow = true;
    half(c.dataset.side as Side, c.dataset.id as ResourceId);
  });
  const half = (side: Side, id: ResourceId) => move(side, id, Math.max(1, Math.floor(countOf(side, id) / 2)));

  /** шаг назад: «сколько» → список сортировки → закрыть */
  function goBack() {
    if (ask) ask = null;
    else if (menu) menu = false;
    else return close();
    render();
  }

  box.addEventListener('click', (e) => {
    const t = e.target as HTMLElement;
    if (!armed && e.detail) return;
    if (swallow) {
      swallow = false;
      return;
    }
    // тап мимо вопроса закрывает его
    if (t.classList.contains('sx-veil')) return goBack();
    const b = t.closest<HTMLElement>('button, .sw-veil');
    if (!b) return;
    const { tab: tb, sort: so, step, act, side, id, all: every } = b.dataset;
    if (step) {
      // после удержания отпускание даёт ещё один click — его не считаем
      if (!steps.held || e.detail === 0) setCount((ask?.n ?? 0) + Number(step));
      steps.held = false;
      return;
    }
    if (id) {
      if (e.shiftKey) return move(side as Side, id as ResourceId, countOf(side as Side, id as ResourceId));
      if (e.ctrlKey || e.metaKey) return half(side as Side, id as ResourceId);
      return choose(side as Side, id as ResourceId);
    }
    if (every) return moveAll(every as Side);
    if (tb) {
      if (tb !== tab) void play('ui_tab');
      tab = tb as Tab;
      render();
      box.querySelectorAll('.sx-view').forEach((v) => (v.scrollTop = 0));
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
    if (act === 'close') return close();
    if (act === 'upgrade') {
      close();
      return d.upgrade();
    }
    if (act === 'back' || act === 'cancel') return goBack();
    if (act === 'max') return setCount(ask?.max ?? 1);
    if (act === 'move' && ask) {
      const a = ask;
      ask = null;
      return move(a.side, a.id, a.n);
    }
    if (act === 'menu') menu = !menu;
    render();
  });

  // пока окно открыто, клавиши двора (ходьба, E, G, I) молчат
  addEventListener('keydown', (e) => {
    if (back.hidden) return;
    e.stopImmediatePropagation();
    if (e.code === 'Escape') {
      e.preventDefault();
      goBack();
    } else if (!ask && !e.repeat && !e.ctrlKey && !e.metaKey && (e.code === 'KeyF' || e.code === 'KeyR')) {
      moveAll(e.code === 'KeyF' ? 'box' : 'stock');
    }
  }, true);

  function close() {
    release();
    endDrag();
    back.hidden = true;
  }

  return {
    open() {
      tab = 'all';
      sort = loadSort();
      menu = false;
      ask = null;
      armed = false;
      back.hidden = false;
      render();
      box.querySelectorAll('.sx-view').forEach((v) => (v.scrollTop = 0));
    },
  };
}
