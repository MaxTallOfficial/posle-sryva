// Окно обыска и рюкзак в поле, Интерфейс 2.0: ui-lab/ui2 C_s_loot, C_s_loot_bag.
// Находки в рюкзак кладёт sim (search), окно их показывает. Рюкзак — shelter.sortie.bag.
import { LOOT_SPOTS, RESOURCES, bagSize, bagUsed, registry, type ResourceId, type SpotLoot } from '../sim/index.ts';
import {
  KT, art, cells, esc, header, hole, nameOf, num, sortieShell, stacks, tierStyle, watchRows, type SortieWinDeps,
} from './sortieKit';

const LT = {
  title: 'Обыск',
  /** рюкзак, оставшийся на месте гибели (loc.bag) */
  body: 'Рюкзак павшего',
  taken: 'Взято в рюкзак',
  rest: 'Взято в рюкзак. Остальное не влезло',
  empty: 'Пусто',
  full: 'Не влезает: рюкзак полон',
};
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

export interface LootWindow {
  /** результат обыска (SortieDeps.onLoot); spot — номер места из LOOT_SPOTS, если известен */
  open(r: SpotLoot, spot?: number): void;
  openBag(): void;
  close(): void;
  readonly isOpen: boolean;
}

export function createLootWindow(d: SortieWinDeps): LootWindow {
  /** null — смотрим рюкзак */
  let loot: { r: SpotLoot; spot?: number } | null = null;
  /** выбранная ячейка рюкзака */
  let at = 0;
  const shell = sortieShell('so-loot', LT.title, () => shell.hide());
  const bag = () => d.save.shelter.sortie?.bag ?? {};
  const places = () => KT.places(bagUsed(bag()), bagSize(d.save.shelter));

  const panelHead = (title: string, note: string, warn: boolean, pic = '') =>
    `<div class="so-ph">${pic}<div><h2>${esc(title)}</h2>${note ? `<p class="${warn ? 'so-warn' : ''}">${esc(note)}</p>` : ''}</div></div>`;

  function searchView(r: SpotLoot, spot?: number): string {
    const kind = spot === undefined ? undefined : LOOT_SPOTS[spot]?.kind;
    const found = stacks(r.items);
    const size = bagSize(d.save.shelter);
    // без номера места обыскали свой рюкзак с тела; найденное sim уже положил в рюкзак — так и пишем
    const note = found.length ? (r.full ? LT.rest : LT.taken) : r.full ? LT.full : LT.empty;
    return `${header({ title: LT.title, close: true })}
      <div class="so-body so-cols">
        <section class="so-panel">
          ${panelHead(kind ? SPOT[kind] : LT.body, note, !!r.full, boxPic(kind ? BOX[kind] : 'supply_box'))}
          <div class="so-rows"><div class="so-grid so-found">${cells(d, found, 10, 60, 44)}</div></div>
        </section>
        <section class="so-panel">
          ${panelHead(KT.bag, places(), bagUsed(bag()) >= size)}
          <div class="so-rows"><div class="so-grid so-pack">${cells(d, stacks(bag()), size, 60, 44)}</div></div>
        </section>
      </div>`;
  }

  function bagView(): string {
    const list = stacks(bag());
    const size = bagSize(d.save.shelter);
    at = Math.min(at, Math.max(0, list.length - 1));
    const sel = list[at];
    const grid = list.map(([id, n], i) =>
      `<button type="button" class="sw-cell${i === at ? ' on' : ''}" data-cell="${i}" aria-pressed="${i === at}" aria-label="${esc(nameOf(id))}, ${n}" data-n="${num(n)}" style="--cell:60px;--img:44px;${tierStyle(id)}">${art(d, id, 44)}</button>`).join('')
      + Array.from({ length: Math.max(0, size - list.length) }, () => hole(60)).join('');
    const desc = sel ? RESOURCES[sel[0] as ResourceId]?.desc ?? '' : '';
    return `${header({ title: KT.bag, close: true })}
      <div class="so-body so-cols so-bagview">
        <section class="so-panel"><h2 class="so-title">${places()}</h2><div class="so-rows"><div class="so-grid so-pack">${grid}</div></div></section>
        <section class="so-panel so-card">${sel
          ? `<div class="so-item">${art(d, sel[0], 64)}<div><h2>${esc(nameOf(sel[0]))}</h2></div></div>${desc ? `<p>${esc(desc)}</p>` : ''}`
          : `<p class="so-none">${LT.empty}</p>`}</section>
      </div>`;
  }

  function render() {
    shell.box.innerHTML = loot ? searchView(loot.r, loot.spot) : bagView();
    watchRows(shell.box);
  }

  shell.box.addEventListener('click', (e) => {
    const el = (e.target as HTMLElement).closest<HTMLElement>('[data-act],[data-cell]');
    if (!el) return;
    if (el.dataset.act === 'close') shell.hide();
    else if (el.dataset.cell) {
      at = Number(el.dataset.cell);
      const top = shell.box.querySelector('.so-grid')?.scrollTop ?? 0;
      render();
      shell.box.querySelector('.so-grid')!.scrollTop = top; // выбор вещи не отматывает список наверх
    }
  });

  return {
    open(r, spot) {
      loot = { r, spot };
      shell.show();
      render();
    },
    openBag() {
      loot = null;
      at = 0;
      shell.show();
      render();
    },
    close: () => shell.hide(),
    get isOpen() {
      return shell.isOpen;
    },
  };
}
