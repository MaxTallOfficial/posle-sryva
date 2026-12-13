// Окно обыска и рюкзак в поле, Интерфейс 2.0: ui-lab/ui2 C_s_loot, C_s_loot_bag.
// Находки в рюкзак кладёт sim (search), окно их показывает. Рюкзак — shelter.sortie.bag.
import { play } from '../audio';
import { LOOT_SPOTS, RESOURCES, bagSize, bagUsed, registry, type ResourceId, type SpotLoot } from '../sim/index.ts';
import {
  KT, art, cells, esc, header, hole, nameOf, num, sortieShell, stacks, tierStyle, watchRows, type SortieWinDeps,
} from './sortieKit';
import { carried } from './carried';
import { sayGain } from './gain';

const LT = {
  title: 'Обыск',
  /** рюкзак, оставшийся на месте гибели (loc.bag) */
  body: 'Рюкзак павшего',
  taken: 'Взято в рюкзак',
  rest: 'Взято в рюкзак. Остальное не влезло',
  empty: 'Пусто',
  full: 'Не влезает: рюкзак полон',
  pockets: 'Карманы',
  eat: 'Съесть',
  heal: 'Лечиться',
  fullHp: 'Здоровье полное',
  sated: 'Вы сыты',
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

  /** «Рюкзак»: сверху то, что взято в карманы (его можно съесть или применить), ниже находки */
  function bagView(): string {
    const own = Object.entries(carried.items).filter(([id, n]) => n > 0 && RESOURCES[id as ResourceId]?.use);
    const list = stacks(bag());
    const size = bagSize(d.save.shelter);
    const every = [...own, ...list];
    at = Math.min(at, Math.max(0, every.length - 1));
    const sel = every[at];
    const cell = ([id, n]: [string, number], i: number) =>
      `<button type="button" class="sw-cell${i === at ? ' on' : ''}" data-cell="${i}" aria-pressed="${i === at}" aria-label="${esc(nameOf(id))}, ${n}" data-n="${num(n)}" style="--cell:60px;--img:44px;${tierStyle(id)}">${art(d, id, 44)}</button>`;
    const grid = list.map((x, i) => cell(x, own.length + i)).join('')
      + Array.from({ length: Math.max(0, size - list.length) }, () => hole(60)).join('');
    const def = sel ? RESOURCES[sel[0] as ResourceId] : undefined;
    // действие и эффект числом — только у вещи из кармана (ТЗ этапа 2, уточнения, 5); у состава своя кнопка в HUD
    const use = at < own.length ? def?.use : undefined;
    const act = use?.food ? LT.eat : use?.hp || use?.stops ? LT.heal : '';
    const effect = act ? [use!.food && `+${use!.food} сытости`, use!.hp && `+${use!.hp} здоровья`].filter(Boolean).join(', ') : '';
    return `${header({ title: KT.bag, close: true })}
      <div class="so-body so-cols so-bagview">
        <section class="so-panel">${own.length ? `<h2 class="so-title">${LT.pockets}</h2><div class="so-grid so-pack so-carried">${own.map(cell).join('')}</div>` : ''}<h2 class="so-title">${places()}</h2><div class="so-rows"><div class="so-grid so-pack">${grid}</div></div></section>
        <section class="so-panel so-card">${sel
          ? `<div class="so-item">${art(d, sel[0], 64)}<div><h2>${esc(nameOf(sel[0]))}</h2>${effect ? `<small>${effect}</small>` : ''}</div></div>${def?.desc ? `<p>${esc(def.desc)}</p>` : ''}${act ? `<i class="so-grow"></i><button type="button" class="sw-go" data-act="use" data-id="${sel[0]}">${act}</button>` : ''}`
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
    else if (el.dataset.act === 'use') {
      const why = carried.use(el.dataset.id!);
      if (why) sayGain(why === 'full' ? LT.sated : LT.fullHp, el.dataset.id);
      // пока окно открыто, бой стоит: еда и лекарство применяются уже в бою
      else shell.hide();
    }
    else if (el.dataset.cell) {
      at = Number(el.dataset.cell);
      const top = shell.box.querySelector('.so-rows .so-grid')?.scrollTop ?? 0;
      render();
      shell.box.querySelector('.so-rows .so-grid')!.scrollTop = top; // выбор вещи не отматывает список наверх
    }
  });

  // Tab открывает рюкзак (sortieHud.ts) — он же и закрывает; в «Обыске» клавиша остаётся за переходом по кнопкам.
  // Перехват раньше HUD: тот же Tab не должен открыть рюкзак снова
  addEventListener('keydown', (e) => {
    if (e.code !== 'Tab' || !shell.isOpen || loot) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    if (!e.repeat) shell.hide();
  }, true);

  return {
    open(r, spot) {
      void play('ui_glitch');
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
