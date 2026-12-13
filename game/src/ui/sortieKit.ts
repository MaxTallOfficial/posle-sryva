// Общее окон вылазки («Сборы», «Обыск», «Итоги», «Герой пал»), Интерфейс 2.0.
// Окно, шапка, плашка вещи и кнопки — классы склада (storage.css), своё — sortieWin.css.
import { ITEM_NAME, bagUsed, gearStats, slotDurability, type GearSlot, type ResourceId, type Shelter, type Yield } from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { silhouette } from './itemArt';
import { ui } from './hudIcons';
import { bindScale } from './winScale';
import './theme.css';
import './storage.css';
import './sortieWin.css';

export interface SortieWinDeps {
  save: Opened;
  icon(id: string): string | undefined;
}

export const PLACE = 'Свалка техники';
export const KT = { back: 'Назад', close: 'Закрыть', cr: 'Кредиты', bag: 'Рюкзак', places: (used: number, all: number) => `${used} из ${all} мест` };

export const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
export const num = (n: number) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');

export const nameOf = (id: string): string => ITEM_NAME[id as ResourceId] ?? id;
export const tierOf = (id: string): number => Math.min(4, gearStats(id)?.tier ?? 0);
export const tierStyle = (id: string) => `--q:var(--ui-tier-${tierOf(id)});--d:${tierOf(id)}`;

export function art(d: SortieWinDeps, id: string, size: number): string {
  const url = d.icon(id);
  return url ? `<img src="${url}" alt="" width="${size}" height="${size}">` : silhouette(id, size);
}

/** Плашка вещи с числом: не нажимается. */
export const plate = (d: SortieWinDeps, id: string, n: number, cell: number, img: number) =>
  `<span class="sw-plate" role="img" aria-label="${esc(nameOf(id))}, ${n}" title="${esc(nameOf(id))}" data-n="${num(n)}" style="--cell:${cell}px;--img:${img}px;${tierStyle(id)}">${art(d, id, img)}</span>`;

export const hole = (cell: number) => `<i class="so-hole" style="--cell:${cell}px"></i>`;

/** Находки по ячейкам рюкзака: сколько ячеек занимает вещь, знает sim (bagUsed). */
export function stacks(bag: Yield): [string, number][] {
  return Object.entries(bag).flatMap(([id, total]) => {
    let size = 1;
    while (size < (total as number) && bagUsed({ [id]: size + 1 }) === 1) size++;
    return Array.from({ length: Math.ceil((total as number) / size) }, (_, i): [string, number] => [id, Math.min(size, (total as number) - i * size)]);
  });
}

/** ячейки по порядку и пустые до count */
export const cells = (d: SortieWinDeps, list: [string, number][], count: number, cell: number, img: number) =>
  list.map(([id, n]) => plate(d, id, n, cell, img)).join('') + Array.from({ length: Math.max(0, count - list.length) }, () => hole(cell)).join('');

// ---------- ряды ячеек ----------
/** сколько видно от следующего ряда, если все не влезли: иначе не понять, что список листается */
const PEEK = 20;
let rowsWatch: ResizeObserver | undefined;

function fitRows(rows: HTMLElement): void {
  const grid = rows.firstElementChild as HTMLElement | null;
  const cell = grid?.firstElementChild as HTMLElement | null;
  if (!grid || !cell) return;
  grid.style.maxHeight = '';
  const h = rows.clientHeight;
  if (!h || grid.scrollHeight <= h + 1) return;
  const style = getComputedStyle(grid);
  const step = cell.offsetHeight + parseFloat(style.rowGap);
  const edge = parseFloat(style.paddingTop) + PEEK;
  grid.style.maxHeight = `${Math.min(h, Math.max(1, Math.floor((h - edge) / step)) * step + edge)}px`;
}

/** Звать после каждой новой разметки окна. */
export function watchRows(box: HTMLElement): void {
  rowsWatch ??= new ResizeObserver((list) => list.forEach((e) => fitRows(e.target as HTMLElement)));
  box.querySelectorAll('.so-rows').forEach((rows) => rowsWatch!.observe(rows));
}

// ---------- износ: «было → стало» для «Герой пал» ----------
const WORN: GearSlot[] = ['weapon1', 'weapon2', 'helm', 'body', 'boots'];
let before: Partial<Record<GearSlot, { id: string; left: number }>> = {};

/** Запомнить прочность надетого перед выходом («В путь»). */
export function snapshotGear(s: Shelter): void {
  before = {};
  for (const slot of WORN) {
    const id = s.wardrobe.equipped[slot];
    const d = slotDurability(s, slot);
    if (id && d) before[slot] = { id, left: d.left };
  }
}

/** Что стёрлось с выхода; без снимка (страницу открыли заново посреди вылазки) — что есть сейчас. */
export function wornDown(s: Shelter): { id: string; from?: number; left: number; max: number }[] {
  return WORN.flatMap((slot) => {
    const id = s.wardrobe.equipped[slot];
    const d = slotDurability(s, slot);
    if (!id || !d) return [];
    const was = before[slot]?.id === id ? before[slot]!.left : undefined;
    if (was === undefined ? d.left === d.max : was <= d.left) return [];
    return [{ id, from: was, left: d.left, max: d.max }];
  });
}

// ---------- окно ----------
export interface Shell {
  box: HTMLElement;
  show(): void;
  hide(): void;
  readonly isOpen: boolean;
}

/** Окно на весь экран поверх боевого HUD, поэтому прямо в body. onEsc — «на шаг назад». */
export function sortieShell(cls: string, label: string, onEsc: () => void): Shell {
  const back = document.createElement('div');
  back.className = 'sw-back';
  back.hidden = true;
  const box = document.createElement('div');
  box.className = `sw so ${cls}`;
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-label', label);
  back.append(box);
  document.body.append(back);
  back.addEventListener('pointerdown', (e) => e.stopPropagation());
  bindScale(box);
  window.addEventListener('keydown', (e) => {
    if (back.hidden || e.code !== 'Escape') return;
    e.stopImmediatePropagation();
    e.preventDefault();
    onEsc();
  }, true);
  return {
    box,
    show() {
      back.hidden = false;
      document.body.classList.add('cw-open');
    },
    hide() {
      if (back.hidden) return;
      back.hidden = true;
      document.body.classList.remove('cw-open');
    },
    get isOpen() {
      return !back.hidden;
    },
  };
}

/** Шапка: «назад», заголовок с подписью, справа кредиты, свои кнопки и «×». */
export function header(o: { title: string; sub?: string; back?: boolean; close?: boolean; credits?: number; mid?: string; extra?: string }): string {
  return `<header class="sw-top${o.back ? '' : ' so-nb'}">
    ${o.back ? `<button type="button" class="sw-ico" data-act="back" aria-label="${KT.back}">${ui('back', 20)}</button>` : ''}
    <h1>${esc(o.title)}</h1>${o.sub ? `<span class="so-sub">${esc(o.sub)}</span>` : ''}${o.mid ?? ''}
    <span class="sw-right">
      ${o.credits === undefined ? '' : `<span class="sw-cr" role="img" aria-label="${KT.cr}: ${o.credits}">${ui('coin', 18)}<b class="m">${num(o.credits)}</b></span>`}
      ${o.extra ?? ''}
      ${o.close ? `<button type="button" class="sw-ico" data-act="close" aria-label="${KT.close}">${ui('close', 16)}</button>` : ''}
    </span>
  </header>`;
}
