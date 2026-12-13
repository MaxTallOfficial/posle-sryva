// «Что чинить?»: тап по карману с ремнабором (ПК — 3–6) открывает панель над карманами, удержание 5 с на вещи чинит её
// (Сценарии интерфейса 6.10). Бой под панелью идёт. Живёт внутри HUD вылазки (.sh) и масштабируется вместе с ним.
import './repairPick.css';
import { RESOURCES, registry, type GearSlot } from '../sim';
import { itemArt, silhouette } from './itemArt';
import { ui } from './hudIcons';

export interface WornItem { slot: GearSlot; id: string; left: number; max: number }

const HOLD_MS = 5000;
/** клавиша кармана короче этого — «повторный тап»: закрыть, а не чинить */
const TAP_MS = 300;

const nameOf = (id: string): string => (RESOURCES as Record<string, { name: string } | undefined>)[id]?.name ?? id;
const iconOf = (id: string): string => {
  const src = registry().icons[id] ?? itemArt(id);
  return src ? `<img src="${src}" alt="">` : silhouette(id, 32);
};

interface Hold { slot: GearSlot; t0: number; /** палец (pointerId) или клавиша (code) */ by: number | string }

export function makeRepairPick(host: HTMLElement, onPick: (slot: GearSlot) => void) {
  const box = document.createElement('div');
  box.className = 'rp';
  box.hidden = true;
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-label', 'Что чинить?');
  box.innerHTML = `<div class="rp-head"><h2>Что чинить?</h2><button type="button" class="rp-x" aria-label="Закрыть">${ui('close', 18)}</button></div><div class="rp-list"></div>`;
  host.append(box);
  const list = box.querySelector<HTMLElement>('.rp-list')!;
  const x = box.querySelector<HTMLButtonElement>('.rp-x')!;

  let items: WornItem[] = [];
  const rows = new Map<GearSlot, HTMLButtonElement>();
  /** карман, из которого открыли: его клавиша чинит первую строку */
  let pocket = -1;
  let hold: Hold | null = null;
  let frame = 0;

  const blocked = () => document.body.classList.contains('cw-open');

  const paint = () => {
    for (const it of items) {
      const row = rows.get(it.slot);
      if (!row) continue;
      const ms = hold?.slot === it.slot ? performance.now() - hold.t0 : -1;
      const note = ms < 0 ? `прочность ${it.left} из ${it.max}` : `держи ещё ${Math.max(1, Math.ceil((HOLD_MS - ms) / 1000))} с`;
      const small = row.querySelector('small')!;
      if (small.textContent !== note) {
        small.textContent = note;
        row.setAttribute('aria-label', `${nameOf(it.id)}, прочность ${it.left} из ${it.max}. Держи 5 секунд, чтобы починить`);
      }
      row.style.setProperty('--p', `${ms < 0 ? 0 : Math.min(100, (ms / HOLD_MS) * 100).toFixed(1)}%`);
    }
  };

  const release = () => {
    if (!hold) return;
    hold = null;
    cancelAnimationFrame(frame);
    paint();
  };

  const close = () => {
    release();
    box.hidden = true;
    rows.clear();
    list.textContent = '';
  };

  const tick = () => {
    if (!hold) return;
    if (blocked()) return close(); // поверх боя открылось окно (обыск) — держать нечего
    if (performance.now() - hold.t0 >= HOLD_MS) {
      const { slot } = hold;
      close();
      return onPick(slot);
    }
    paint();
    frame = requestAnimationFrame(tick);
  };

  const start = (slot: GearSlot, by: Hold['by']) => {
    if (hold) return;
    hold = { slot, t0: performance.now(), by };
    tick();
  };

  const addRow = (it: WornItem) => {
    const row = document.createElement('button');
    row.type = 'button';
    row.className = 'rp-row';
    row.innerHTML = `${iconOf(it.id)}<span><b>${nameOf(it.id)}</b><small></small></span>`;
    row.addEventListener('pointerdown', (e) => {
      if (e.button !== 0) return;
      e.preventDefault(); // без фокуса: пробел остаётся ударом
      start(it.slot, e.pointerId);
    });
    const lift = (e: PointerEvent) => { if (hold?.by === e.pointerId) release(); };
    for (const type of ['pointerup', 'pointercancel', 'pointerleave'] as const) row.addEventListener(type, lift);
    rows.set(it.slot, row);
    list.append(row);
  };

  /** Порядок строк не меняется, пока панель открыта: палец не должен попасть в уехавшую строку. */
  const sync = () => {
    for (const [slot, row] of rows) {
      if (items.some((it) => it.slot === slot)) continue;
      if (hold?.slot === slot) release();
      row.remove();
      rows.delete(slot);
    }
    for (const it of items) if (!rows.has(it.slot)) addRow(it);
    paint();
  };

  x.addEventListener('click', close);
  box.addEventListener('contextmenu', (e) => e.preventDefault()); // долгое нажатие на телефоне не зовёт меню

  // Перехват раньше сцены и HUD: пробел на строке — не удар, клавиша кармана — не повторное открытие
  addEventListener('keydown', (e) => {
    if (box.hidden || blocked()) return;
    const eat = () => { e.preventDefault(); e.stopImmediatePropagation(); };
    const press = e.code === 'Space' || e.code === 'Enter' || e.code === 'NumpadEnter';
    if (e.code === `Digit${pocket + 3}`) {
      eat();
      const first = list.querySelector('.rp-row');
      const slot = [...rows].find(([, row]) => row === first)?.[0];
      if (!e.repeat && slot) start(slot, e.code);
    } else if (press && e.target instanceof HTMLButtonElement && box.contains(e.target)) {
      if (e.target === x) return e.stopImmediatePropagation(); // закрытие — обычный click кнопки
      eat();
      const slot = [...rows].find(([, row]) => row === e.target)?.[0];
      if (!e.repeat && slot) start(slot, e.code);
    } else if (e.code === 'Tab') {
      eat(); // пока панель открыта, Tab ходит по ней, а не открывает рюкзак
      const all = [...box.querySelectorAll('button')];
      const at = all.indexOf(document.activeElement as HTMLButtonElement);
      all[(at < 0 ? (e.shiftKey ? all.length - 1 : 1) : at + (e.shiftKey ? all.length - 1 : 1)) % all.length]?.focus();
    }
  }, true);
  addEventListener('keyup', (e) => {
    if (hold?.by !== e.code) return;
    e.preventDefault();
    if (e.code.startsWith('Digit') && performance.now() - hold.t0 < TAP_MS) close();
    else release();
  }, true);
  // ушли из окна — отпускание клавиши или пальца не придёт
  addEventListener('blur', release);
  document.addEventListener('visibilitychange', release);

  return {
    get isOpen() { return !box.hidden; },
    close,
    /** тап по карману: открыть, повторный — закрыть */
    toggle(i: number) {
      if (!box.hidden && pocket === i) return close();
      close();
      if (!items.length) return;
      pocket = i;
      box.hidden = false;
      sync();
      list.scrollTop = 0;
    },
    /** изношенное из надетого, самое изношенное первым; зовётся каждый кадр. Пустой список закрывает панель */
    set(next: WornItem[]) {
      items = next;
      if (box.hidden) return;
      if (items.length) sync();
      else close();
    },
  };
}
