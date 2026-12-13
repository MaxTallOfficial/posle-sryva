// «Сборы» (простые, бета), выбор снаряжения и карманов, Интерфейс 2.0: ui-lab/ui2 C_prep, C_s_prep_armor,
// C_s_prep_backpack, C_bag_weapon, C_bag_item. Всё — из гардероба и склада; надевает действие equip, карманы — set_pockets.
import {
  LOANER, POCKETS, RESOURCES, Storage, armorOf, bagSize, gearKind, gearStats, haveGear, pocketLimit, startSortie, wardrobeLevel,
  weaponsToArm, type GearKind, type GearSlot, type ResourceId, type Shelter, type Yield,
} from '../sim/index.ts';
import { slotShape } from './itemArt';
import { HT, foodLabel, foodMeter } from './hunger';
import { HUNGER_SHOW, nextMeal } from './hungerRule';
import { ui } from './hudIcons';
import {
  KT, PLACE, art, esc, header, hole, nameOf, plate, sortieShell, snapshotGear, tierStyle, type SortieWinDeps,
} from './sortieKit';

const PT = {
  title: 'Сборы',
  go: 'В путь',
  weapons: 'Оружие',
  armor: 'Броня',
  pockets: 'Карманы',
  none: 'пусто',
  loaner: 'на время вылазки',
  change: 'Сменить',
  nothing: 'Пока нечего надеть',
  wear: 'Надеть',
  take: 'Взять',
  askWear: 'Что надеть',
  askTake: 'Что взять',
  inWardrobe: 'в гардеробе',
  inStorage: 'на складе',
  worn: 'надет',
  here: 'сейчас здесь',
  first: 'сейчас первое',
  second: 'сейчас второе',
  armorAll: 'Броня всего',
  speed: 'Скорость',
  places: 'Мест',
  fail: 'Не получилось',
  pocket: 'Карман',
  askPut: 'Что положить',
  stock: (n: number) => `на складе ${n}`,
  otherPocket: 'в другом кармане',
  put: 'Положить в карман',
  free: 'Освободить карман',
};
const ARMOR_PART: Partial<Record<GearSlot, string>> = { helm: 'Броня шлема', body: 'Броня корпуса', boots: 'Броня ботинок' };
const SLOT: Partial<Record<GearSlot, string>> = {
  weapon1: 'Оружие 1', weapon2: 'Оружие 2', helm: 'Шлем', body: 'Корпус', boots: 'Ботинки', pack: KT.bag,
};

export interface PrepDeps extends SortieWinDeps {
  /** «В путь»: вылазка начинается (sortie.enter) */
  start(): void;
  /** «Назад» из сборов: вернуться на карту; нет — просто закрыть */
  back?(): void;
  changed?(): void;
  say?(text: string): void;
  place?: string;
}

export interface PrepWindow {
  open(): void;
  close(): void;
  readonly isOpen: boolean;
}

export function createPrepWindow(d: PrepDeps): PrepWindow {
  /** какое место меняем; null — сами сборы */
  let slot: GearSlot | null = null;
  /** какой карман меняем, 0…3; null — не карман */
  let pocket: number | null = null;
  let picked = '';
  const s = () => d.save.shelter;
  const shell = sortieShell('so-prep', PT.title, () => back());

  const kindOf = (x: GearSlot): GearKind => (x === 'weapon1' || x === 'weapon2' ? 'weapon' : (x as GearKind));

  // ---------- карманы ----------
  /** Что сим положит в карманы на fight_start: его же startSortie на копии склада */
  function carried(): Yield {
    const run = s().sortie;
    const copy: Shelter = { ...s(), body: null, sortie: run && { ...run, bag: {} }, storage: new Storage(s().storage.snapshot()) };
    startSortie(copy, 0);
    return copy.sortie?.pockets ?? {};
  }

  /** Что в каком кармане: выбранное игроком, а пока не выбирал — то, что сим наберёт сам */
  function pocketIds(): (string | null)[] {
    const own = (s().pockets ?? []).map((id) => (id && pocketLimit(id) > 0 ? id : null));
    const list = own.some(Boolean) ? own : Object.keys(carried());
    return Array.from({ length: POCKETS }, (_, i) => list[i] ?? null);
  }

  function pockets(): string {
    const c = carried();
    return pocketIds().map((id, i) => {
      const n = id ? c[id as ResourceId] ?? 0 : 0;
      const what = n ? `${nameOf(id!)}, ${n} шт.` : PT.none;
      return `<button type="button" class="pr-slot" data-pocket="${i}" aria-label="${PT.pocket} ${i + 1}: ${esc(what)}. ${PT.change}">${n ? plate(d, id!, n, 80, 56) : hole(80)}</button>`;
    }).join('');
  }

  // ---------- сборы ----------
  function weapon(x: 'weapon1' | 'weapon2'): string {
    const own = s().wardrobe.equipped[x];
    // пустые руки — дадут запасное (sim/fight)
    const id = own ?? (x === 'weapon1' && !s().wardrobe.equipped.weapon2 ? LOANER : undefined);
    const name = id ? nameOf(id) : PT.none;
    return `<button type="button" class="pr-row pr-weapon" data-slot="${x}" aria-label="${SLOT[x]}: ${esc(name)}. ${PT.change}">
      ${id ? art(d, id, 60) : slotShape('weapon', 60)}<span><b>${esc(name)}</b><small>${id && !own ? PT.loaner : SLOT[x]}</small></span></button>`;
  }

  function armor(x: 'helm' | 'body' | 'boots'): string {
    const id = s().wardrobe.equipped[x];
    // «Железный шлем» → «железный»: что за вещь, уже сказано слева
    const word = id ? nameOf(id).split(' ')[0].toLowerCase() : PT.none;
    return `<button type="button" class="pr-row pr-armor${id ? '' : ' empty'}" data-slot="${x}" aria-label="${SLOT[x]}: ${esc(word)}. ${PT.change}">
      ${id ? art(d, id, 32) : slotShape(x, 32)}<b>${SLOT[x]}</b><small>${esc(word)}</small></button>`;
  }

  /** голоден перед выездом: сказать и дать поесть; выезду не мешает */
  function hunger(): string {
    const food = s().food;
    if (food >= HUNGER_SHOW) return '';
    return `<div class="pr-hunger"><span role="img" aria-label="${foodLabel(food)}">${foodMeter(food)}</span><span>${HT.hungry}</span>
      <button type="button" class="sw-no" data-act="eat"${nextMeal(s()) ? '' : ' disabled'}>${HT.eat}</button></div>`;
  }

  function mainView(): string {
    const e = s().wardrobe.equipped;
    const places = KT.places(0, bagSize(s()));
    return `${header({ title: PT.title, sub: d.place ?? PLACE, back: true, close: true, credits: s().credits,
        extra: `<button type="button" class="sw-go pr-go" data-act="go">${PT.go}</button>` })}
      <div class="so-body pr-body">
        <div class="pr-cols">
          <section class="pr-guns"><h2>${PT.weapons}</h2>${weapon('weapon1')}${weapon('weapon2')}</section>
          <section class="pr-arm"><h2>${PT.armor}</h2>${armor('helm')}${armor('body')}${armor('boots')}</section>
          <section class="pr-pockets"><h2>${PT.pockets}</h2><div>${pockets()}</div></section>
        </div>
        <div class="pr-foot"><button type="button" class="pr-row pr-bag" data-slot="pack" aria-label="${KT.bag}: ${places}. ${PT.change}">
          ${ui('bag', 34)}<span><b>${KT.bag}</b><small>${places}</small></span>${e.pack ? art(d, e.pack, 40) : ''}</button>${hunger()}</div>
      </div>`;
  }

  // ---------- выбор вещи на место ----------
  function options(x: GearSlot): string[] {
    const kind = kindOf(x);
    const cur = s().wardrobe.equipped[x];
    const other = x === 'weapon1' ? s().wardrobe.equipped.weapon2 : x === 'weapon2' ? s().wardrobe.equipped.weapon1 : undefined;
    const tier = (id: string) => gearStats(id)?.tier ?? 0;
    const owned = Object.keys(RESOURCES)
      .filter((id) => id !== cur && gearKind(id) === kind && haveGear(s(), id) > 0)
      .sort((a, b) => tier(b) - tier(a));
    return [...new Set([...owned, ...(other ? [other] : []), ...(cur ? [cur] : [])])];
  }

  function where(x: GearSlot, id: string): string {
    if (s().wardrobe.equipped[x] === id) return kindOf(x) === 'weapon' ? PT.here : PT.worn;
    if (haveGear(s(), id) > 0) return wardrobeLevel(s()) > 0 ? PT.inWardrobe : PT.inStorage;
    return x === 'weapon1' ? PT.second : PT.first;
  }

  const row = (name: string, from: number, to: number, sign = '') =>
    `<div class="pr-stat"><span>${esc(name)}</span><b class="${to > from ? 'up' : to < from ? 'down' : ''}">${sign}${from} → ${sign}${to}</b></div>`;

  function stats(x: GearSlot, id: string): string {
    const cur = s().wardrobe.equipped[x];
    const a = cur ? gearStats(cur) : undefined;
    const b = gearStats(id);
    if (x === 'pack') return row(PT.places, bagSize(s()), bagSize(s()) - (a?.slots ?? 0) + (b?.slots ?? 0));
    if (kindOf(x) === 'weapon') {
      const desc = RESOURCES[id as ResourceId]?.desc;
      return desc ? `<p>${esc(desc)}</p>` : '';
    }
    const all = armorOf(s());
    const speed = Math.round((b?.speed ?? 0) * 100);
    return row(ARMOR_PART[x]!, a?.armor ?? 0, b?.armor ?? 0, '+')
      + row(PT.armorAll, all, all - (a?.armor ?? 0) + (b?.armor ?? 0))
      + (speed ? `<div class="pr-stat"><span>${PT.speed}</span><b>${speed > 0 ? '+' : '−'}${Math.abs(speed)}%</b></div>` : '');
  }

  function pickView(x: GearSlot): string {
    const list = options(x);
    if (!list.includes(picked)) picked = list[0] ?? '';
    const weaponPick = kindOf(x) === 'weapon';
    const cur = s().wardrobe.equipped[x];
    const can = picked !== '' && picked !== cur && haveGear(s(), picked) > 0;
    const tiles = list.map((id) =>
      `<button type="button" class="pr-tile" data-pick="${id}" aria-pressed="${id === picked}" style="${tierStyle(id)}">
        ${art(d, id, weaponPick ? 60 : 56)}<b>${esc(nameOf(id))}</b><small>${where(x, id)}</small></button>`).join('');
    return `${header({ title: SLOT[x]!, sub: PT.title, back: true, close: true, credits: s().credits })}
      <div class="so-body so-cols pr-pick${weaponPick ? ' weapon' : ''}">
        <section class="so-panel"><h2 class="so-title">${weaponPick || x === 'pack' ? PT.askTake : PT.askWear}</h2>
          ${list.length ? `<div class="pr-tiles">${tiles}</div>` : `<p class="so-none">${PT.nothing}</p>`}</section>
        <section class="so-panel so-card">${picked
          ? `<div class="so-item">${art(d, picked, weaponPick ? 64 : 48)}<div><h2>${esc(nameOf(picked))}</h2><small>${where(x, picked)}</small></div></div>
             ${stats(x, picked)}<i class="so-grow"></i>
             <button type="button" class="sw-go" data-act="wear"${can ? '' : ' disabled'}>${weaponPick ? PT.take : PT.wear}</button>`
          : ''}</section>
      </div>`;
  }

  // ---------- выбор вещи в карман ----------
  function pocketView(at: number): string {
    const ids = pocketIds();
    const cur = ids[at];
    const stock = (id: string) => s().storage.count(id as ResourceId);
    const free = Object.keys(RESOURCES).filter((id) => pocketLimit(id) > 0 && stock(id) > 0 && !ids.includes(id));
    const list = [...free, ...(cur ? [cur] : []), ...ids.filter((id, i): id is string => i !== at && !!id)];
    if (!list.includes(picked)) picked = list[0] ?? '';
    const where = (id: string) => (id === cur ? PT.here : ids.includes(id) ? PT.otherPocket : PT.stock(stock(id)));
    const tiles = list.map((id) =>
      `<button type="button" class="pr-tile" data-pick="${id}" aria-pressed="${id === picked}" style="${tierStyle(id)}">
        ${art(d, id, 60)}<b>${esc(nameOf(id))}</b><small>${where(id)}</small></button>`).join('');
    const desc = picked ? RESOURCES[picked as ResourceId]?.desc : '';
    // освободить последний занятый нечем: сим тогда снова наберёт карманы сам
    const canFree = ids.some((id, i) => i !== at && id) && !!cur;
    return `${header({ title: PT.pocket, back: true, close: true })}
      <div class="so-body so-cols pr-pick weapon pocket">
        <section class="so-panel"><h2 class="so-title">${PT.askPut}</h2>
          ${list.length ? `<div class="pr-tiles">${tiles}</div>` : ''}</section>
        <section class="so-panel so-card">${picked
          ? `<div class="so-item">${art(d, picked, 64)}<div><h2>${esc(nameOf(picked))}</h2><small>${PT.stock(stock(picked))}</small></div></div>
             ${desc ? `<p>${esc(desc)}</p>` : ''}<i class="so-grow"></i>
             <button type="button" class="sw-no" data-act="free"${canFree ? '' : ' disabled'}>${PT.free}</button>
             <button type="button" class="sw-go" data-act="put"${picked !== cur && stock(picked) > 0 ? '' : ' disabled'}>${PT.put}</button>`
          : ''}</section>
      </div>`;
  }

  /** Вещь из другого кармана меняется местами с той, что здесь: дважды одно и то же не берут */
  function put(id: string | null) {
    if (pocket === null) return;
    const items = pocketIds();
    const from = id ? items.indexOf(id) : -1;
    if (from >= 0) items[from] = items[pocket];
    items[pocket] = id;
    if (d.save.act({ t: 'set_pockets', items }).t === 'bad') d.say?.(PT.fail);
    else d.changed?.();
    back();
  }

  function render() {
    shell.box.innerHTML = pocket !== null ? pocketView(pocket) : slot ? pickView(slot) : mainView();
  }

  function back() {
    if (!slot && pocket === null) {
      shell.hide();
      return d.back?.();
    }
    slot = null;
    pocket = null;
    render();
  }

  function wear() {
    if (!slot) return;
    const r = d.save.act({ t: 'equip', item: picked as ResourceId, slot });
    if (!r.ok) {
      d.say?.(PT.fail);
      return render();
    }
    d.changed?.();
    back();
  }

  shell.box.addEventListener('click', (e) => {
    const el = (e.target as HTMLElement).closest<HTMLElement>('[data-act],[data-slot],[data-pick],[data-pocket]');
    if (!el || (el as HTMLButtonElement).disabled) return;
    const { act, slot: to, pick, pocket: cell } = el.dataset;
    if (cell) {
      pocket = Number(cell);
      picked = '';
      render();
    } else if (to) {
      slot = to as GearSlot;
      picked = '';
      render();
    } else if (pick) {
      picked = pick;
      render();
    } else if (act === 'back') back();
    else if (act === 'close') shell.hide();
    else if (act === 'wear') wear();
    else if (act === 'eat') {
      d.save.act({ t: 'home_eat' });
      d.changed?.();
      render();
    }
    else if (act === 'put') put(picked);
    else if (act === 'free') put(null);
    else if (act === 'go') {
      snapshotGear(s());
      shell.hide();
      d.start();
    }
  });

  return {
    open() {
      // в руки — лучшее из гардероба, как это сделает сама вылазка: в окне видно, с чем герой пойдёт
      for (const a of weaponsToArm(s())) d.save.act({ t: 'equip', item: a.item as ResourceId, slot: a.slot });
      slot = null;
      pocket = null;
      shell.show();
      render();
      d.changed?.();
    },
    close: () => shell.hide(),
    get isOpen() {
      return shell.isOpen;
    },
  };
}
