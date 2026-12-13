// Окно «Гардероб», Интерфейс 2.0, вариант C: ui-lab/ui2 C_wardrobe, _outfit, _stats, C_s_wardrobe_item и их _pc.
// Слева герой с комплектами, справа места надетого, вещи для выбранного места и карточка выбранной вещи.
// Показано только то, что есть в sim: надеть и снять, разобрать и продать, комплекты и образы. Всё — действиями save.act.
// Общая шапка, вкладки, кнопки и вопрос — классы склада (storage.css), своё — wardrobe.css.
import { play } from '../audio';
import {
  ITEM_NAME, MAX_HP, bagSize, presetName, BUILDING_NAME, DYES, FREE_COLORS, NAME_MAX, colorOpen, itemLinks, repairQuote, RECIPES, RESOURCES, armorOf, damageTaken, entries, gearKind, gearSellPrice, gearStats,
  outfitLimit, slotBroken, slotDurability, slotsFor, speedFactor, wardrobeLevel, wearShare, WORN_SHARE,
  GEAR_SLOTS, isFitSlot, isLocked, type GearKind, type GearSlot, type Links, type PresetKind, type RepairTarget, type ResourceId, type Shelter,
} from '../sim/index.ts';
import type { Opened } from '../saveStore';
import { device } from '../device';
import { itemArt, silhouette, slotShape } from './itemArt';
import { serverNow } from '../net';
import { onPrefs, prefs } from './prefs';
import { aimCraft } from './craft';
import heroFemale from '../../ui-lab/ui2/asset/hero_f.png?url';
import heroMale from '../../ui-lab/ui2/asset/hero_m.png?url';
import './theme.css';
import './storage.css';
import './wardrobe.css';
import { upgradeButton } from './upgradeButton';
import { HT, foodLabel, foodMeter } from './hunger';

const placeWord = (n: number) => (n % 10 === 1 && n % 100 !== 11 ? 'место' : [2, 3, 4].includes(n % 10) && ![12, 13, 14].includes(n % 100) ? 'места' : 'мест');

// тексты черновые — вычитывает копирайтер (design/Голос игры.md)
export const WT = {
  title: 'Гардероб',
  back: 'Назад',
  close: 'Закрыть',
  cr: 'кредитов',
  tabs: { gear: 'Снаряжение', fit: 'Прикид' },
  slot: {
    helm: 'Голова', body: 'Корпус', boots: 'Ноги', pack: 'Рюкзак', weapon1: 'Оружие 1', weapon2: 'Оружие 2',
    fit_head: 'Голова', fit_face: 'Лицо', fit_top: 'Верх', fit_bottom: 'Низ', fit_feet: 'Обувь', fit_acc: 'Аксессуар',
  } satisfies Record<GearSlot, string>,
  emptySlot: 'пусто',
  nothing: 'Подходящих вещей нет',
  noFit: 'Таких вещей пока нет',
  sewn: 'Таких вещей пока нет. Их шьют на швейном столе',
  worn: 'Надето',
  wear: 'Надеть',
  off: 'Снять',
  dismantle: 'Разобрать',
  sell: 'Продать',
  takeOffFirst: 'Сначала сними',
  noSale: 'Не продаётся',
  keep: 'Оставить',
  replace: 'Заменить',
  askSell: (name: string) => `${name} — продать?`,
  sellFor: 'Продать за',
  askDismantle: (name: string) => `${name} — разобрать?`,
  noteSell: 'Обратно не вернуть.',
  noteDismantle: 'Вернётся половина материалов.',
  noteWorn: 'Вещь сейчас надета.',
  sold: (name: string, cr: number) => `Продано: ${name.toLowerCase()}, +${cr.toLocaleString('ru-RU')} кр.`,
  dismantled: (list: string) => `На склад: ${list}`,
  locked: 'Отмечено «Не продавать»',
  fail: 'Не получилось',
  sets: 'Комплекты',
  outfits: 'Образы',
  saveSet: 'Сохранить надетое как комплект',
  saveOutfit: 'Сохранить надетое как образ',
  setName: (n: number) => `Комплект ${n}`,
  outfitName: (n: number) => `Образ ${n}`,
  askReplace: (name: string) => `${name} — заменить надетым?`,
  noteReplace: 'Что было сохранено, пропадёт.',
  missing: (list: string) => `Нет в гардеробе: ${list}`,
  all: 'Все свойства',
  closeAll: 'Закрыть свойства',
  hp: 'Здоровье',
  armor: 'Броня',
  cuts: 'режет',
  damage: 'урона',
  dmg1: 'Урон (оружие 1)',
  speed: 'Скорость',
  pack: 'Рюкзак',
  places: (n: number) => `+${n} ${placeWord(n)}`,
  placesAll: (n: number) => `${n} ${placeWord(n)}`,
  dmg: 'Урон',
  became: 'станет',
  broken: 'Сломано',
  wornOut: 'На износе',
  count: (n: number) => `${n} шт.`,
  by: { armor: 'По броне', dmg: 'По урону', pack: 'По местам', name: 'По названию' },
  keys: { back: 'Назад', tabs: 'Вкладки', drag: 'Перетащить', wear: 'Надеть' },
  where: 'Где взять?',
  from: 'Откуда',
  nextSaved: 'Показать следующие',
  // прикид: броня и цвета
  armorShort: 'Броня',
  armorShow: 'Показывать броню',
  armorHint: 'Броня работает всегда. Здесь — только видно ли её на вылазке',
  zone: ['Основной цвет', 'Отделка'],
  native: 'Родной',
  colors: 'Цвета',
  needDye: 'Нужен краситель',
  dyeFrom: 'Нужен краситель. Его варят на швейном столе',
  openDye: 'Открыть',
  askDye: (name: string) => `Открыть цвет «${name}»?`,
  noteDye: 'Краситель потратится',
  // сохранённое
  nameHint: 'Как назвать? Например, «Свалка»',
  saveName: 'Сохранить',
  remove: 'Удалить',
  replaceWorn: 'Заменить надетым',
  askRemove: (name: string) => `${name} — удалить?`,
  noteRemove: 'Вещи останутся в гардеробе.',
  // ремонт
  repair: 'Ремонт',
  mend: 'Починить',
  durability: 'Прочность',
  of: 'из',
  need: 'Нужно',
  have: 'Есть',
  time: 'Время',
  mending: 'Чинится',
  mendingLeft: (t: string) => `Чинится · ${t.replace(/(\d) /g, '$1\u00a0')}`,
  lack: (list: string) => `Не хватает: ${list}`,
  station: (name: string, level: number) => `Нужна постройка: ${name}, ур. ${level}`,
  busy: 'Сейчас чинится другая вещь',
  hero: 'Герой',
  dash: '—',
};

export interface WardrobeDeps {
  layer: HTMLElement;
  save: Opened;
  icon(id: string): string | undefined;
  /** кто на подиуме; без него — героиня */
  hero?(): 'female' | 'male';
  /** «Где взять?»: закрыть окно и повести к источнику; без него кнопки нет, источники названы строкой */
  where?(id: ResourceId, links: Links): void;
  changed(): void;
  say(text: string): void;
  /** «Улучшить»: окно уже закрыто, открыть окно постройки */
  upgrade?(): void;
}

export interface WardrobeWindow {
  open(): void;
  close(): void;
  toggle(): void;
  readonly isOpen: boolean;
}

type Tab = keyof typeof WT.tabs;
type Row = { key: string; id: ResourceId; n: number; on: boolean };
type Ask = { kind: 'sell' | 'dismantle' } | { kind: 'replace' | 'remove'; on: PresetKind; n: number } | { kind: 'dye'; id: string } | null;

const SLOTS: Record<Tab, GearSlot[]> = {
  gear: ['helm', 'body', 'boots', 'pack', 'weapon1', 'weapon2'],
  fit: GEAR_SLOTS.filter(isFitSlot),
};
/** сортировка на ПК зависит от того, что за место */
const measureOf = (slot: GearSlot): 'armor' | 'dmg' | 'pack' => (slot.startsWith('weapon') ? 'dmg' : slot === 'pack' ? 'pack' : 'armor');
const SORT_KEY = 'wardrobe.sort';

const esc = (s: string) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
const num = (n: number) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
/** «1 мин», «2 ч 5 мин» */
const span = (ms: number) => {
  const m = Math.max(1, Math.ceil(ms / 60000));
  return m < 60 ? `${m} мин` : `${Math.floor(m / 60)} ч${m % 60 ? ` ${m % 60} мин` : ''}`;
};
const hexOf = (id: string | null | undefined): string | undefined => (id ? (FREE_COLORS[id] ?? DYES[id])?.hex : undefined);
const colorName = (id: string | null | undefined): string => (id ? (FREE_COLORS[id] ?? DYES[id])?.name ?? WT.native : WT.native);
const percent = (f: number) => {
  const p = Math.round((f - 1) * 100);
  return p ? `${p > 0 ? '+' : '−'}${Math.abs(p)}%` : '0%';
};

const svg = (s: number, body: string, box = '0 0 32 32') => `<svg width="${s}" height="${s}" viewBox="${box}" aria-hidden="true">${body}</svg>`;
const ICON = {
  back: svg(20, '<path d="M14 6L4 16l10 10v-6.4h14v-7.2H14z" fill="#DCE4EC"/>'),
  close: svg(16, '<path d="M7 9.4L9.4 7 16 13.6 22.6 7 25 9.4 18.4 16l6.6 6.6-2.4 2.4-6.6-6.6L9.4 25 7 22.6l6.6-6.6z" fill="#DCE4EC"/>'),
  coin: svg(18, '<ellipse cx="16" cy="18.4" rx="12" ry="10.6" fill="#A8661C"/><ellipse cx="16" cy="15.6" rx="12" ry="10.6" fill="#FFC24D"/><ellipse cx="16" cy="15.6" rx="8.4" ry="7.2" fill="none" stroke="#E0952B" stroke-width="1.6"/><path d="M11.6 17.6a4.4 4.4 0 0 1 8.8 0" stroke="#6E3F0E" stroke-width="2.4" fill="none" stroke-linecap="round"/>'),
  eye: (off: boolean) => svg(18, `<path d="M2 16c3.4-6 8-9 14-9s10.6 3 14 9c-3.4 6-8 9-14 9S5.4 22 2 16z" fill="none" stroke="currentColor" stroke-width="2.6"/><circle cx="16" cy="16" r="4.4" fill="currentColor"/>${off ? '<path d="M5 27L27 5" stroke="currentColor" stroke-width="2.6"/>' : ''}`),
  check: svg(16, '<path d="M5 17l7 7L27 9" fill="none" stroke="currentColor" stroke-width="4"/>'),
  lock: svg(16, '<rect x="7" y="14" width="18" height="14" rx="2" fill="currentColor"/><path d="M11 14v-4a5 5 0 0 1 10 0v4" stroke="currentColor" stroke-width="3.2" fill="none"/>'),
  shield: (s: number) => svg(s, '<path d="M16 3l11 4v8c0 7-4.6 11.4-11 14C9.6 26.4 5 22 5 15V7z" fill="#A8B5C3"/><path d="M16 3v26C9.6 26.4 5 22 5 15V7z" fill="#7F8DA0"/>'),
};

export function createWardrobeWindow(d: WardrobeDeps): WardrobeWindow {
  const back = document.createElement('div');
  back.className = 'sw-back';
  back.hidden = true;
  const box = document.createElement('div');
  box.className = 'sw wd';
  box.setAttribute('role', 'dialog');
  box.setAttribute('aria-label', WT.title);
  back.append(box);
  d.layer.append(back);
  back.addEventListener('pointerdown', (e) => e.stopPropagation());

  let tab: Tab = 'gear';
  const slotOf: Record<Tab, GearSlot> = { gear: 'body', fit: 'fit_top' };
  let picked: string | null = null;
  let full = false; // карточка запасной вещи раскрыта: разобрать и продать
  let ask: Ask = null;
  let stats = false;
  let fix = false; // открыт ремонт выбранной вещи
  const page: Partial<Record<PresetKind, number>> = {}; // пролистанная страница комплектов и образов
  let edit: { kind: PresetKind; n: number } | null = null; // имя, замена и удаление сохранённого
  let zone = 0;
  let want: string | null = null; // тронутый закрытый цвет
  let byName = loadSort();
  const s = (): Shelter => d.save.shelter;

  function loadSort(): boolean {
    try {
      return localStorage.getItem(SORT_KEY) === 'name';
    } catch {
      return false;
    }
  }

  // ---------- размер и устройство ----------
  const layout = () => {
    // раскладке ПК нужно окно: в маленьком и с мышью остаётся телефонная
    const pc = !device.touch && innerWidth >= 1000 && innerHeight >= 600;
    const [w, h] = pc ? [1280, 720] : [844, 390];
    // не меньше 1: цели не мельче 44 px даже в маленьком окне
    const scale = Math.max(1, Math.min(1.6, innerWidth / w, innerHeight / h) * (prefs.ui / 100));
    back.style.setProperty('--s', scale.toFixed(4));
    box.classList.toggle('pc', pc);
  };
  const relayout = () => {
    layout();
    // пока набирают имя, окно не перерисовывается: клавиатура телефона меняет высоту
    if (!back.hidden && document.activeElement?.className !== 'wd-input') render();
  };
  addEventListener('resize', relayout);
  device.onChange(relayout);
  onPrefs(layout);
  layout();

  // ---------- вещи ----------
  const nameOf = (id: string) => ITEM_NAME[id as ResourceId] ?? id;
  const kindOf = (slot: GearSlot): GearKind => (slot === 'weapon1' || slot === 'weapon2' ? 'weapon' : slot);
  /** что лежит запасом: в гардеробе, а пока он не построен — на складе */
  const stock = (): [string, number][] => (wardrobeLevel(s()) > 0 ? Object.entries(s().wardrobe.items) : entries(s().storage.snapshot()) as [string, number][]);
  const measure = (id: string, m: 'armor' | 'dmg' | 'pack') => {
    const g = gearStats(id);
    return (m === 'armor' ? g?.armor : m === 'dmg' ? g?.dmg : g?.slots) ?? 0;
  };

  function rows(slot: GearSlot): Row[] {
    const kind = kindOf(slot);
    const order = Object.keys(RESOURCES);
    const spare: Row[] = stock()
      .filter(([id, n]) => n > 0 && Object.hasOwn(RESOURCES, id) && gearKind(id) === kind)
      .map(([id, n]) => ({ key: id, id: id as ResourceId, n, on: false }));
    spare.sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
    if (box.classList.contains('pc')) {
      const m = measureOf(slot);
      spare.sort((a, b) => (byName || isFitSlot(slot) ? nameOf(a.id).localeCompare(nameOf(b.id), 'ru') : measure(b.id, m) - measure(a.id, m)));
    }
    const on = s().wardrobe.equipped[slot] as ResourceId | undefined;
    return on ? [{ key: `on:${slot}`, id: on, n: 1, on: true }, ...spare] : spare;
  }

  const pic = (id: string, size: number) => {
    const u = d.icon(id) ?? itemArt(id);
    return u ? `<img src="${u}" alt="" draggable="false">` : silhouette(id, size);
  };
  /** рамка и точки тира; у одежды тира нет — плашка нейтральная */
  const plate = (id: string) => {
    const tier = Math.min(4, gearStats(id)?.tier ?? 0);
    return `<span class="sw-plate" style="--q:var(--ui-tier-${tier});--d:${tier}">${pic(id, 28)}</span>`;
  };

  /** доля прочности копии: у надетой — из слота, у запасной — той, что уйдёт следующей */
  function wearMark(row: Row, slot: GearSlot): string {
    const dur = row.on ? slotDurability(s(), slot) : undefined;
    const share = row.on ? (dur ? dur.left / dur.max : 1) : wearShare(s(), row.id);
    if (share <= 0) return `<span class="wd-bad">${WT.broken}</span>`;
    return share < WORN_SHARE ? `<span class="wd-bad">${WT.wornOut}</span>` : '';
  }

  function rowHtml(row: Row, slot: GearSlot): string {
    const g = gearStats(row.id);
    const sub = [
      g?.speed ? `${WT.speed} <span class="m">${percent(1 + g.speed)}</span>` : '',
      row.n > 1 ? WT.count(row.n) : '',
      mending(row, slot) ? `<span class="wd-bad">${WT.mending}</span>` : wearMark(row, slot),
    ].filter(Boolean).join(' · ');
    const value = g?.armor ? `<span class="wd-value" aria-label="${WT.armor}: +${g.armor}">${ICON.shield(16)}<span class="m">+${g.armor}</span></span>`
      : g?.dmg ? `<span class="wd-value">${WT.dmg} <span class="m">${g.dmg}</span></span>`
        : g?.slots ? `<span class="wd-value">${WT.places(g.slots)}</span>` : '';
    const on = row.key === picked;
    return `<button type="button" class="wd-row${on ? ' on' : ''}" data-row="${esc(row.key)}" aria-pressed="${on}">${plate(row.id)}
      <span class="wd-name"><b>${esc(nameOf(row.id))}</b>${sub ? `<small>${sub}</small>` : ''}</span>${value}<span class="wd-state">${row.on ? WT.worn : ''}</span></button>`;
  }

  // ---------- ремонт ----------
  const repairTarget = (row: Row, slot: GearSlot): RepairTarget => (row.on ? { slot } : { item: row.id });
  const mending = (row: Row, slot: GearSlot) => {
    const job = s().repair;
    return !!job && job.key === row.id && (row.on ? 'slot' in job && job.slot === slot : 'item' in job);
  };
  /** есть что чинить (даже если пока не на чем) */
  const damaged = (row: Row, slot: GearSlot) => {
    if (mending(row, slot)) return true;
    const q = repairQuote(s(), repairTarget(row, slot));
    return q.ok || q.reason === 'no_station';
  };

  function sources(id: ResourceId): string {
    const links = itemLinks(id);
    if (!links.from.length) return '';
    // кнопка сама показывает источники; строка — только когда вести некуда
    return d.where ? `<button type="button" class="sw-link" data-act="where" data-id="${esc(id)}">${WT.where}</button>`
      : `<small class="wd-from">${WT.from}: ${esc(links.from.map((x) => x.name).slice(0, 3).join(', '))}</small>`;
  }

  /** для пустого места: откуда берётся самая простая вещь этого вида */
  function empty(slot: GearSlot): string {
    const kind = kindOf(slot);
    const first = (Object.keys(RESOURCES) as ResourceId[])
      .filter((id) => gearKind(id) === kind && itemLinks(id).from.length)
      .sort((a, b) => (gearStats(a)?.tier ?? 0) - (gearStats(b)?.tier ?? 0))[0];
    const none = !isFitSlot(slot) ? WT.nothing : first ? WT.sewn : WT.noFit;
    return `<div class="wd-none"><span>${none}</span>${first ? sources(first) : ''}</div>`;
  }

  function repairPanel(sel: Row) {
    const slot = slotOf[tab];
    const max = (sel.on ? slotDurability(s(), slot)?.max : gearStats(sel.id)?.durability) ?? 0;
    const left = (sel.on ? slotDurability(s(), slot)?.left : Math.round(wearShare(s(), sel.id) * max)) ?? 0;
    const head = `<header><h2>${WT.repair}</h2><span>${esc(nameOf(sel.id))}</span><button type="button" class="sw-ico" data-act="fix" aria-label="${WT.closeAll}">${ICON.close}</button></header>
      <div class="wd-dur"><span>${WT.durability} <span class="m">${Math.max(0, left)}</span> ${WT.of} <span class="m">${max}</span></span><i class="sw-bar${left <= 0 ? ' worn' : ''}"><b style="width:${max ? Math.max(0, Math.round((left / max) * 100)) : 0}%"></b></i></div>`;
    const wrap = (body: string) => `<section class="wd-stats wd-fix" aria-label="${WT.repair}">${head}${body}</section>`;
    const job = s().repair;
    const q = repairQuote(s(), repairTarget(sel, slot));
    if (!q.ok) {
      const r = RECIPES[sel.id as keyof typeof RECIPES];
      return wrap(`<p class="wd-note wd-bad">${WT.station(BUILDING_NAME[r.building], r.level ?? 1)}</p><button type="button" class="sw-go" disabled>${WT.mend}</button>`);
    }
    const cost = entries(q.cost) as [ResourceId, number][];
    const lack = cost.filter(([id, n]) => s().storage.count(id) < n);
    const why = job ? WT.busy : lack.length ? WT.lack(lack.map(([id, n]) => `${nameOf(id).toLowerCase()} ${n - s().storage.count(id)}`).join(', ')) : '';
    return wrap(`<table class="wd-cost"><tr><th>${WT.repair}</th><th>${WT.need}</th><th>${WT.have}</th></tr>${cost
      .map(([id, n]) => `<tr><td>${esc(nameOf(id))}</td><td class="m">${n}</td><td class="m${s().storage.count(id) < n ? ' wd-bad' : ''}">${s().storage.count(id)}</td></tr>`).join('')}</table>
      <p class="wd-note">${WT.time}: ${span(q.ms)}</p>
      ${why ? `<p class="wd-note wd-bad">${why}</p>${lack.length && d.where && itemLinks(lack[0][0]).from.length ? `<button type="button" class="sw-link" data-act="where" data-id="${esc(lack[0][0])}">${WT.where}</button>` : ''}` : ''}
      <button type="button" class="sw-go" data-act="mend" ${why ? 'disabled' : ''}>${WT.mend}</button>`);
  }

  // ---------- сохранённое: имя, замена, удаление ----------
  const lookName = (kind: PresetKind, n: number) => presetName(s(), kind, n) ?? (kind === 'outfits' ? WT.outfitName : WT.setName)(n + 1);

  function editPanel({ kind, n }: { kind: PresetKind; n: number }) {
    const head = `<header><h2>${esc(lookName(kind, n))}</h2><span></span><button type="button" class="sw-ico" data-act="edit" aria-label="${WT.closeAll}">${ICON.close}</button></header>`;
    const wrap = (body: string) => `<section class="wd-stats wd-edit" aria-label="${esc(lookName(kind, n))}">${head}${body}</section>`;
    if (ask?.kind === 'remove' || ask?.kind === 'replace') {
      const gone = ask.kind === 'remove';
      // что внутри — чтобы было видно, что пропадёт
      const inside = (Object.values(s().wardrobe[kind][n] ?? {}) as string[]).map((id) => `<li>${plate(id)}<span>${esc(nameOf(id as ResourceId))}</span></li>`).join('');
      return wrap(`<ul class="wd-inside">${inside}</ul>${askBlock(esc(gone ? WT.askRemove(lookName(kind, n)) : WT.askReplace(lookName(kind, n))),
        gone ? WT.noteRemove : WT.noteReplace, gone ? WT.remove : WT.replace, gone)}`);
    }
    return wrap(`
      <input class="wd-input" type="text" maxlength="${NAME_MAX}" enterkeyhint="done" placeholder="${WT.nameHint}" aria-label="${WT.nameHint}" value="${esc(presetName(s(), kind, n) ?? '')}">
      <button type="button" class="sw-go" data-act="rename">${WT.saveName}</button>
      <div class="wd-edit-acts"><button type="button" class="sw-no" data-act="replace">${WT.replaceWorn}</button><button type="button" class="wd-break" data-act="remove">${WT.remove}</button></div>`);
  }

  // ---------- цвета ----------
  /** выбранная вещь прикида раскрыта прямо в списке: надеть и покрасить */
  function paint(row: Row) {
    const set = s().wardrobe.colors[row.id] ?? [];
    const now = set[zone] ?? null;
    const asked = ask?.kind === 'dye' ? ask.id : null;
    // пока спрашивают про краситель, в выбранной зоне уже виден будущий цвет
    const zones = [0, 1].map((z) => {
      const c = asked && z === zone ? asked : set[z];
      return `<button type="button" role="tab" aria-selected="${z === zone}" data-zone="${z}"><i class="wd-chip${c ? '' : ' none'}" style="--c:${hexOf(c) ?? 'transparent'}"></i><span><small>${WT.zone[z]}</small><b>${colorName(c)}</b></span></button>`;
    }).join('');
    const swatch = (id: string) => {
      const open = !id || colorOpen(s(), id);
      return `<button type="button" class="wd-swatch${id ? '' : ' none'}${open ? '' : ' closed'}${want === id && !open ? ' want' : ''}" style="--c:${hexOf(id) ?? 'transparent'}" data-color="${id}" aria-pressed="${(now ?? '') === id}" aria-label="${colorName(id)}${open ? '' : `, ${WT.needDye.toLowerCase()}`}">${(now ?? '') === id ? ICON.check : open ? '' : ICON.lock}</button>`;
    };
    const closed = Object.keys(DYES).filter((id) => !colorOpen(s(), id));
    const target = want && closed.includes(want) ? (want as ResourceId) : null;
    const have = !!target && Object.hasOwn(RESOURCES, target) && s().storage.count(target) > 0;
    const note = target
      ? have ? `<b>${colorName(target)}</b><button type="button" class="sw-link" data-act="dye">${WT.openDye}</button>` : `<span>${WT.dyeFrom}</span>${d.where && Object.hasOwn(RESOURCES, target) && itemLinks(target).from.length ? `<button type="button" class="sw-link" data-act="where" data-id="${esc(target)}">${WT.where}</button>` : ''}`
      : closed.length ? `<span>${WT.needDye}</span>` : '';
    const enter = box.classList.contains('pc') ? '<kbd>Enter</kbd>' : '';
    return `<div class="wd-card wd-paint">
      <div class="wd-paint-head"><button type="button" class="wd-paint-name" data-row="${esc(row.key)}">${plate(row.id)}<b>${esc(nameOf(row.id))}</b></button><button type="button" class="sw-go" data-act="${row.on ? 'off' : 'wear'}">${row.on ? WT.off : WT.wear}${enter}</button></div>
      <div class="wd-zones" role="tablist">${zones}</div>
      ${asked ? `<div class="wd-colors wd-dye-ask" role="alertdialog"><span><b>${esc(WT.askDye(colorName(asked)))}</b><small>${WT.noteDye}</small></span><button type="button" class="sw-no" data-act="no">${WT.keep}</button><button type="button" class="sw-go" data-act="yes">${WT.openDye}</button></div>` : `<div class="wd-colors"><div class="wd-saved wd-swatches" data-scroll="colors" role="group" aria-label="${WT.colors}">${['', ...Object.keys(FREE_COLORS), ...Object.keys(DYES)].map(swatch).join('')}</div>${note ? `<div class="wd-dye">${note}</div>` : ''}</div>`}
    </div>`;
  }

  // ---------- свойства ----------
  interface Sheet { armor: number; dmg: number | undefined; speed: number; pack: number }
  /** свойства надетого; swap — что было бы, надень эту вещь (считает тот же sim) */
  function sheet(swap?: { slot: GearSlot; id: string }): Sheet {
    let sh = s();
    if (swap) {
      const equipped = { ...sh.wardrobe.equipped, [swap.slot]: swap.id };
      const left = { ...sh.wardrobe.left };
      delete left[swap.slot];
      sh = { ...sh, wardrobe: { ...sh.wardrobe, equipped, left } } as Shelter;
    }
    const w = sh.wardrobe.equipped.weapon1;
    return { armor: armorOf(sh), dmg: w && !slotBroken(sh, 'weapon1') ? gearStats(w)?.dmg : undefined, speed: speedFactor(sh), pack: bagSize(sh) };
  }
  const cut = (armor: number) => `${Math.round(100 - damageTaken(100, armor))}%`;
  const tone = (a: number, b: number) => (b > a ? 'up' : 'down');
  const change = (a: string, b: string, t: string) =>
    a === b ? `<span class="m">${a}</span>` : `<span class="wd-change" aria-label="${a}, ${WT.became} ${b}"><span class="m">${a}</span><i>→</i><b class="m ${t}">${b}</b></span>`;

  function compare(sel: Row | undefined) {
    const now = sheet();
    const next = sel && !sel.on && tab === 'gear' ? sheet({ slot: slotOf.gear, id: sel.id }) : now;
    return { now, next };
  }

  function statsPanel(sel: Row | undefined) {
    const { now, next } = compare(sel);
    const row = (k: string, v: string, note = '') => `<div class="wd-prop"><div><span>${k}</span>${note}</div><div>${v}</div></div>`;
    const cuts = now.armor === next.armor ? `<span class="m">${cut(now.armor)}</span>`
      : `<span class="m">${cut(now.armor)}</span> → <span class="m ${tone(now.armor, next.armor)}">${cut(next.armor)}</span>`;
    const dmg = (v: number | undefined) => (v === undefined ? WT.dash : String(v));
    return `<section class="wd-stats" aria-label="${WT.all}">
      <header><h2>${WT.all}</h2><span>${sel ? esc(nameOf(sel.id)) : ''}</span><button type="button" class="sw-ico" data-act="stats" aria-label="${WT.closeAll}">${ICON.close}</button></header>
      ${row(WT.hp, `<span class="m">${MAX_HP}</span>`)}
      ${row(WT.armor, change(String(now.armor), String(next.armor), tone(now.armor, next.armor)), `<small>${WT.cuts} ${cuts} ${WT.damage}</small>`)}
      ${row(WT.dmg1, change(dmg(now.dmg), dmg(next.dmg), tone(now.dmg ?? 0, next.dmg ?? 0)))}
      ${row(WT.speed, change(percent(now.speed), percent(next.speed), tone(now.speed, next.speed)))}
      ${row(WT.pack, change(now.pack === next.pack ? WT.placesAll(now.pack) : String(now.pack), WT.placesAll(next.pack), tone(now.pack, next.pack)))}
    </section>`;
  }

  /** ПК: крупная «Броня» и две строки слева */
  function summary(sel: Row | undefined) {
    const { now, next } = compare(sel);
    const arrow = now.armor === next.armor ? '' : `<i>→</i><b class="m ${tone(now.armor, next.armor)}">${next.armor}</b>`;
    return `<div class="wd-sum">
      <div><small>${WT.armor}</small><div class="wd-big"><h2>${now.armor}</h2>${arrow}</div><span>${WT.cuts} <span class="m">${cut(next.armor)}</span> ${WT.damage}</span></div>
      <div><small>${WT.dmg1}</small><span class="m">${now.dmg ?? WT.dash}</span></div>
      <div><small>${WT.speed}</small><span class="m">${percent(now.speed)}</span></div>
      ${foodBlock()}
      <button type="button" class="sw-link" data-act="stats">${WT.all}</button>
    </div>`;
  }

  /** Сытость видна всегда: на ПК строкой в свойствах, на касании — в углу у фигуры. */
  const foodBlock = () => `<div class="wd-food" role="img" aria-label="${foodLabel(s().food)}"><span>${HT.food}</span>${foodMeter(s().food)}</div>`;

  // ---------- комплекты и образы ----------
  const same = (saved: Partial<Record<GearSlot, string>>, fit: boolean) =>
    GEAR_SLOTS.filter((x) => isFitSlot(x) === fit).every((x) => !saved[x] || s().wardrobe.equipped[x] === saved[x]);

  function looks(kind: 'sets' | 'outfits') {
    const limit = outfitLimit(wardrobeLevel(s()));
    if (!limit) return '';
    const fit = kind === 'outfits';
    const list = s().wardrobe[kind].slice(0, limit);
    const name = fit ? WT.outfitName : WT.setName;
    const saved = list.map((o, i) => (o ? `<button type="button" data-look="${kind}" data-n="${i}" aria-pressed="${same(o, fit)}">${esc(presetName(s(), kind, i) ?? name(i + 1))}</button>` : '')).join('');
    const free = Array.from({ length: limit }, (_, i) => i).find((i) => !list[i]);
    return `<div class="wd-looks"><span>${fit ? WT.outfits : WT.sets}</span><div><div class="wd-saved" data-scroll="${kind}">${saved}</div><button type="button" class="wd-add" data-save="${kind}" data-n="${free ?? ''}" aria-label="${fit ? WT.saveOutfit : WT.saveSet}" ${free === undefined ? 'disabled' : ''}>+</button></div></div>`;
  }

  // ---------- герой ----------
  const tint = (id: string) => {
    const c = tab === 'fit' ? hexOf(s().wardrobe.colors[id]?.[0]) : undefined;
    return c ? ` style="border-color:${c};background:${c}55"` : '';
  };

  function hero() {
    const worn = s().wardrobe.equipped;
    const [head, torso]: GearSlot[] = tab === 'gear' ? ['helm', 'body'] : ['fit_head', 'fit_top'];
    const src = d.hero?.() === 'male' ? heroMale : heroFemale;
    return `<div class="wd-figure"><i class="wd-podium" aria-hidden="true"></i><img src="${src}" alt="${WT.hero}" draggable="false">${worn[head] ? '<i class="wd-on head" aria-hidden="true"></i>' : ''}${worn[torso] ? `<i class="wd-on torso" aria-hidden="true"${tint(worn[torso]!)}></i>` : ''}</div>`;
  }

  // ---------- карточка ----------
  const sellPrice = (id: ResourceId) => (RESOURCES[id].unique ? null : gearSellPrice(id, wearShare(s(), id)));
  const canDismantle = (id: ResourceId) => !RESOURCES[id].unique && Object.hasOwn(RECIPES, id);
  /** title и yes — готовая разметка; danger — необратимое: кнопка красная */
  const askBlock = (title: string, note: string, yes: string, danger = false) =>
    `<div class="sw-ask" role="alertdialog"><b>${title}</b><span>${note}</span><div><button type="button" class="sw-no" data-act="no">${WT.keep}</button><button type="button" class="sw-go${danger ? ' danger' : ''}" data-act="yes">${yes}</button></div></div>`;
  /** спрашиваем только про надетое и вещи второго тира и выше (ТЗ гардероба) */
  const precious = (row: Row) => row.on || (gearStats(row.id)?.tier ?? 0) >= 2;

  function card(sel: Row | undefined) {
    const wrap = (inner: string, cls = '') => `<div class="wd-card${cls}">${inner}</div>`;
    // у прикида кнопки — в раскрытой вещи списка
    if (!sel || tab === 'fit') return '';
    const name = esc(nameOf(sel.id));
    if (ask) {
      const worn = sel.on ? `${WT.noteWorn} ` : '';
      return wrap(ask.kind === 'sell'
        ? askBlock(esc(WT.askSell(nameOf(sel.id))), worn + WT.noteSell, `${WT.sellFor} <span class="m">${num(sellPrice(sel.id) ?? 0)}</span> ${ICON.coin}`)
        : askBlock(esc(WT.askDismantle(nameOf(sel.id))), worn + WT.noteDismantle, WT.dismantle, true), ' ask');
    }
    const enter = box.classList.contains('pc') ? '<kbd>Enter</kbd>' : '';
    const main = `<button type="button" class="sw-go" data-act="${sel.on ? 'off' : 'wear'}">${sel.on ? WT.off : WT.wear}${enter}</button>`;
    const broken = damaged(sel, slotOf[tab]);
    if (!sel.on && !full && !broken) return wrap(`<b class="wd-card-name">${name}</b>${main}`);
    const price = sel.on ? null : sellPrice(sel.id);
    const locked = !sel.on && isLocked(s(), sel.id);
    const why = sel.on ? WT.takeOffFirst : locked ? WT.locked : price === null ? WT.noSale : '';
    const job = s().repair;
    const mend = !broken ? '' : job && mending(sel, slotOf[tab])
      ? `<button type="button" class="wd-mend" disabled><span data-left>${WT.mendingLeft(span(job.endsAt - serverNow()))}</span></button>`
      : `<button type="button" class="wd-mend" data-act="fix">${WT.mend}</button>`;
    return wrap(`<button type="button" class="wd-break" data-act="dismantle" ${canDismantle(sel.id) ? '' : 'disabled'}>${WT.dismantle}</button>
      <span class="wd-sell"><button type="button" data-act="sell" ${price === null || locked ? 'disabled' : ''}>${WT.sell}</button><small>${why}</small></span>${mend}${main}`, broken ? ' full four' : ' full');
  }

  /** комплекты на телефоне — целыми кнопками: что не влезло, листается стрелкой, без обрезанных надписей */
  function paginate(row: HTMLElement) {
    const kind = row.dataset.scroll as PresetKind;
    const all = [...row.querySelectorAll<HTMLElement>('button')];
    if (all.length < 2 || row.scrollWidth <= row.clientWidth + 1) return;
    const next = document.createElement('button');
    next.type = 'button';
    next.className = 'wd-next';
    next.dataset.act = 'next';
    next.dataset.kind = kind;
    next.setAttribute('aria-label', WT.nextSaved);
    next.textContent = '›';
    row.after(next);
    const room = row.clientWidth;
    const gap = parseFloat(getComputedStyle(row).columnGap) || 0;
    const pages: HTMLElement[][] = [[]];
    let used = 0;
    for (const b of all) {
      const w = Math.min(room, b.offsetWidth);
      if (used && used + gap + w > room) {
        pages.push([]);
        used = 0;
      }
      used += (used ? gap : 0) + w;
      pages[pages.length - 1].push(b);
    }
    // не листали — показываем страницу с надетым
    const worn = pages.findIndex((list) => list.some((b) => b.getAttribute('aria-pressed') === 'true'));
    const at = (page[kind] ?? Math.max(0, worn)) % pages.length;
    next.dataset.page = String((at + 1) % pages.length);
    all.forEach((b) => (b.hidden = !pages[at].includes(b)));
  }

  /** список не режет строку снизу: остаток высоты уходит в отступ */
  function wholeRows(list: HTMLElement) {
    const row = list.querySelector<HTMLElement>('.wd-row');
    if (!row || list.querySelector('.wd-paint')) return;
    const rest = list.clientHeight % row.offsetHeight;
    // не хватает пары точек — строку не жертвуем
    if (row.offsetHeight - rest > 4) list.style.marginBottom = `${rest}px`;
    list.classList.add('snap');
  }

  // ---------- отрисовка ----------
  function selected(list: Row[]): Row | undefined {
    if (!list.some((r) => r.key === picked)) {
      picked = list[0]?.key ?? null;
      full = false;
    }
    return list.find((r) => r.key === picked);
  }

  function render() {
    const pc = box.classList.contains('pc');
    const slot = slotOf[tab];
    const list = rows(slot);
    const sel = selected(list);
    const worn = s().wardrobe.equipped;
    const scroll = box.querySelector('.wd-list')?.scrollTop ?? 0;
    const aside = new Map([...box.querySelectorAll<HTMLElement>('[data-scroll]')].map((e) => [e.dataset.scroll, e.scrollLeft]));
    const old = box.querySelector<HTMLInputElement>('.wd-input');
    const typing = old && document.activeElement === old ? { value: old.value, at: old.selectionStart ?? old.value.length } : null;
    if (fix && (!sel || !damaged(sel, slot) || mending(sel, slot))) fix = false;
    const panel = edit ? editPanel(edit) : fix && sel ? repairPanel(sel) : stats ? statsPanel(sel) : '';

    const tabs = `<div class="wd-tabs">${pc ? '<kbd>Q</kbd>' : ''}<div class="sw-tabs" role="tablist">${(Object.keys(WT.tabs) as Tab[])
      .map((t) => `<button type="button" role="tab" aria-selected="${t === tab}" data-tab="${t}" data-label="${WT.tabs[t]}"><span>${WT.tabs[t]}</span></button>`).join('')}</div>${pc ? '<kbd>E</kbd>' : ''}</div>`;
    const slots = SLOTS[tab].map((x) => {
      const id = worn[x];
      const shape = x === 'pack' ? itemArt('bp_cloth') : x === 'weapon1' ? itemArt('gun_zip_revolver') : x === 'weapon2' ? itemArt('wpn_machete') : undefined;
      const img = id ? pic(id, pc ? 36 : 26) : shape ? `<img src="${shape}" alt="" draggable="false">` : slotShape(kindOf(x), pc ? 36 : 26);
      return `<button type="button" class="wd-slot${x === slot ? ' on' : ''}${id ? '' : ' empty'}" data-slot="${x}" aria-pressed="${x === slot}" aria-label="${WT.slot[x]}: ${id ? esc(nameOf(id)) : WT.emptySlot}">${img}${WT.slot[x]}</button>`;
    }).join('');
    const by = byName || isFitSlot(slot) ? WT.by.name : WT.by[measureOf(slot)];
    const sort = pc ? `<div class="wd-sort">${tab === 'gear' ? `<button type="button" data-act="sort">${by} ▾</button>` : ''}</div>` : '';
    const key = (k: string, label: string) => `<span><kbd>${k}</kbd> ${label}</span>`;

    box.innerHTML = `
      <header class="sw-top">
        <button type="button" class="sw-ico" data-act="back" aria-label="${WT.back}">${ICON.back}</button>
        <h1>${WT.title}</h1>
        ${pc ? tabs : ''}
        <span class="sw-right">${d.upgrade ? upgradeButton(s(), 'wardrobe') : ''}
          <span class="sw-cr" role="img" aria-label="${s().credits} ${WT.cr}">${ICON.coin}<b class="m">${num(s().credits)}</b></span>
          <button type="button" class="sw-ico" data-act="close" aria-label="${WT.close}">${ICON.close}</button></span>
      </header>
      ${pc ? '' : tabs}
      <div class="wd-main">
        <div class="wd-left">
          <div class="wd-upper">${pc && tab === 'gear' ? summary(sel) : ''}
            <div class="wd-stage">${tab === 'fit' ? `<button type="button" class="wd-armor" data-act="armor" aria-pressed="${!s().wardrobe.hideArmor}" aria-label="${WT.armorShow}">${ICON.eye(s().wardrobe.hideArmor)}${WT.armorShort}</button>` : pc ? '' : `<button type="button" class="sw-link" data-act="stats">${WT.all}</button>`}${hero()}${pc ? '' : foodBlock()}</div>
          </div>
          ${pc && tab !== 'gear' ? foodBlock() : ''}
          ${pc ? looks('sets') + looks('outfits') : looks(tab === 'fit' ? 'outfits' : 'sets')}
        </div>
        <div class="wd-right${panel && !pc ? ' props' : ''}">${panel && !pc ? panel : `
          <div class="wd-slots">${slots}</div>
          ${sort}
          <div class="wd-list">${list.length ? list.map((r) => (tab === 'fit' && r.key === picked ? paint(r) : rowHtml(r, slot))).join('') : empty(slot)}</div>
          ${card(sel)}`}
        </div>
      </div>
      ${pc ? `<div class="sw-keys">${key('Esc', WT.keys.back)}<span><kbd>Q</kbd> <kbd>E</kbd> ${WT.keys.tabs}</span>${key('ЛКМ', WT.keys.drag)}${key('2×ЛКМ', WT.keys.wear)}</div>` : ''}
      ${pc ? panel : ''}`;

    for (const row of box.querySelectorAll<HTMLElement>('[data-scroll]')) {
      if (!pc && row.dataset.scroll !== 'colors') {
        paginate(row);
        continue;
      }
      const was = aside.get(row.dataset.scroll);
      if (was !== undefined) row.scrollLeft = was;
      // выбранный цвет виден сразу, даже если он в конце ряда
      else if (row.dataset.scroll === 'colors') row.scrollLeft = Math.max(0, (row.querySelector<HTMLElement>('[aria-pressed="true"]')?.offsetLeft ?? 0) - row.clientWidth / 2);
      // справа есть ещё — край гаснет, чтобы было видно, что ряд листается
      const more = () => row.classList.toggle('more', row.scrollWidth > row.clientWidth + row.scrollLeft + 1);
      row.addEventListener('scroll', more, { passive: true });
      more();
    }
    const input = box.querySelector<HTMLInputElement>('.wd-input');
    if (input && typing) {
      input.value = typing.value;
      input.focus();
      input.setSelectionRange(typing.at, typing.at);
    }
    const listEl = box.querySelector<HTMLElement>('.wd-list');
    if (listEl) wholeRows(listEl);
    if (listEl) {
      listEl.scrollTop = scroll;
      // карточка с вопросом выше — выбранная строка остаётся на виду
      const row = listEl.querySelector<HTMLElement>('.wd-row.on, .wd-paint');
      if (row) {
        const a = row.getBoundingClientRect(), b = listEl.getBoundingClientRect();
        const over = a.bottom > b.bottom ? a.bottom - b.bottom : a.top < b.top ? a.top - b.top : 0;
        listEl.scrollTop += over / scaleOf();
      }
    }
  }

  // ---------- действия ----------
  function done(text?: string) {
    d.save.save();
    if (text) d.say(text);
    d.changed();
  }

  /** надеть на выбранное место (или указанное — перетаскиванием) */
  function wear(id: ResourceId, slot: GearSlot) {
    const r = d.save.act({ t: 'equip', item: id, slot });
    if (!r.ok) return d.say(WT.fail);
    slotOf[tab] = slot;
    picked = `on:${slot}`;
    full = false;
    done();
  }

  function takeOff(slot: GearSlot) {
    const id = s().wardrobe.equipped[slot];
    const r = d.save.act({ t: 'unequip', slot });
    if (!r.ok || !id) return d.say(WT.fail);
    picked = id;
    full = true; // снял — дальше обычно продают или разбирают
    done();
  }

  function remove(sel: Row, kind: 'sell' | 'dismantle') {
    const slot = slotOf[tab];
    const name = nameOf(sel.id);
    if (kind === 'sell') {
      const r = d.save.act({ t: 'sell_gear', item: sel.id });
      if (!r.ok) return d.say(r.reason === 'locked' ? WT.locked : WT.fail);
      return done(WT.sold(name, r.credits));
    }
    if (sel.on && !d.save.act({ t: 'unequip', slot }).ok) return d.say(WT.fail);
    const r = d.save.act({ t: 'dismantle', item: sel.id });
    if (!r.ok) return d.say(WT.fail);
    done(WT.dismantled(entries(r.items).map(([res, n]) => `${nameOf(res).toLowerCase()} ${n}`).join(', ')));
  }

  function keep(kind: 'sets' | 'outfits', n: number) {
    delete page[kind];
    const r = d.save.act({ t: kind === 'sets' ? 'set_save' : 'outfit_save', n });
    if (!r.ok) return d.say(WT.fail);
    done();
  }

  function apply(kind: 'sets' | 'outfits', n: number) {
    const r = d.save.act({ t: kind === 'sets' ? 'set_apply' : 'outfit_apply', n });
    if (!r.ok) return d.say(WT.fail);
    picked = null;
    done(r.missing.length ? WT.missing(r.missing.map((id) => nameOf(id).toLowerCase()).join(', ')) : undefined);
  }

  function setTab(t: Tab) {
    if (t === tab) return;
    void play('ui_tab');
    tab = t;
    picked = null;
    ask = null;
    stats = fix = false;
    edit = null;
    want = null;
    render();
  }

  function rename() {
    if (!edit) return;
    const name = box.querySelector<HTMLInputElement>('.wd-input')?.value ?? '';
    if (!d.save.act({ t: 'preset_name', kind: edit.kind, n: edit.n, name }).ok) return d.say(WT.fail);
    edit = null;
    done();
  }

  function showArmor() {
    d.save.act({ t: 'armor_show', on: s().wardrobe.hideArmor });
    // первое касание — объяснить, что меняется только вид
    try {
      if (!localStorage.getItem('wardrobe.armorHint')) {
        localStorage.setItem('wardrobe.armorHint', '1');
        return done(WT.armorHint);
      }
    } catch {
      /* без хранилища подсказку не повторяем */
    }
    done();
  }

  function dye(id: ResourceId) {
    const sel = rows(slotOf.fit).find((x) => x.key === picked);
    if (!d.save.act({ t: 'dye_unlock', item: id }).ok) return d.say(WT.fail);
    want = null;
    if (sel) d.save.act({ t: 'color', item: sel.id, zone, color: id });
    done();
  }

  /** шаг назад: вопрос → свойства → раскрытая карточка → закрыть */
  function goBack() {
    const sel = rows(slotOf[tab]).find((r) => r.key === picked);
    if (ask) ask = null;
    else if (edit) edit = null;
    else if (fix) fix = false;
    else if (stats) stats = false;
    else if (full && !sel?.on) full = false;
    else return close();
    render();
  }

  // долгое нажатие (правая кнопка или нажатие на уже надетый) на комплекте или образе — имя, замена, удаление
  let wait = 0, held = false;
  const release = () => clearTimeout(wait);
  function openEdit(b: HTMLElement) {
    const kind: PresetKind = b.dataset.look === 'outfits' ? 'outfits' : 'sets';
    const t: Tab = kind === 'outfits' ? 'fit' : 'gear';
    if (t !== tab) {
      tab = t;
      picked = null;
    }
    stats = fix = false;
    ask = null;
    edit = { kind, n: Number(b.dataset.n) };
    render();
  }

  // перетаскивание вещи на место (ПК)
  let drag: { id: ResourceId; x: number; y: number; ghost: HTMLElement | null } | null = null;
  let dragged = false;
  const scaleOf = () => Number(back.style.getPropertyValue('--s')) || 1;
  const slotAt = (e: PointerEvent) => (document.elementFromPoint(e.clientX, e.clientY) as HTMLElement | null)?.closest<HTMLElement>('.wd-slot.drop');
  function dragMove(e: PointerEvent) {
    if (!drag) return;
    if (!drag.ghost) {
      if (Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 6) return;
      const kind = gearKind(drag.id)!;
      const to = slotsFor(kind);
      const g = document.createElement('div');
      g.className = 'wd-ghost';
      g.innerHTML = `${plate(drag.id)}<div><b>${esc(nameOf(drag.id))}</b>${gearStats(drag.id)?.armor ? `<span>${WT.armor} <span class="m">+${gearStats(drag.id)!.armor}</span></span>` : ''}</div>`;
      box.append(g);
      drag.ghost = g;
      void play('ui_drag');
      dragged = true;
      box.classList.add('drag');
      for (const el of box.querySelectorAll<HTMLElement>('.wd-slot')) el.classList.toggle('drop', to.includes(el.dataset.slot as GearSlot));
    }
    drag.ghost.style.transform = `translate(${e.clientX / scaleOf()}px, ${e.clientY / scaleOf()}px)`;
    for (const el of box.querySelectorAll('.wd-slot.over')) el.classList.remove('over');
    slotAt(e)?.classList.add('over');
  }
  function dragEnd(e: PointerEvent) {
    release();
    const g = drag;
    drag = null;
    if (!g?.ghost) return;
    const to = e.type === 'pointerup' ? slotAt(e)?.dataset.slot as GearSlot | undefined : undefined;
    g.ghost.remove();
    box.classList.remove('drag');
    for (const el of box.querySelectorAll('.wd-slot.drop')) el.classList.remove('drop', 'over');
    if (to) {
      void play('ui_drop');
      wear(g.id, to);
      render();
    }
  }
  addEventListener('pointermove', dragMove);
  addEventListener('pointerup', dragEnd);
  addEventListener('pointercancel', dragEnd);

  box.addEventListener('pointerdown', (e) => {
    const t = e.target as HTMLElement;
    held = dragged = false;
    release();
    if (e.button !== 0) return;
    const look = t.closest<HTMLElement>('[data-look]');
    if (look) {
      wait = window.setTimeout(() => {
        held = true;
        openEdit(look);
      }, 450);
      return;
    }
    const row = box.classList.contains('pc') ? t.closest<HTMLElement>('[data-row]') : null;
    if (!row) return;
    const r = rows(slotOf[tab]).find((x) => x.key === row.dataset.row);
    if (r && !r.on) drag = { id: r.id, x: e.clientX, y: e.clientY, ghost: null };
  });
  box.addEventListener('contextmenu', (e) => {
    e.preventDefault();
    const look = (e.target as HTMLElement).closest<HTMLElement>('[data-look]');
    if (look) {
      release();
      openEdit(look);
    }
  });

  let last = { key: '', at: 0 };
  box.addEventListener('click', (e) => {
    const b = (e.target as HTMLElement).closest<HTMLButtonElement>('button');
    if (!b || b.disabled) return;
    const { tab: t, slot, row, look, save, n, act, zone: z, color, id } = b.dataset;
    // после долгого нажатия и перетаскивания отпускание даёт ещё один click — его не считаем
    if ((held || dragged) && e.detail !== 0) {
      held = dragged = false;
      return;
    }
    if (t) return setTab(t as Tab);
    if (z) {
      zone = Number(z);
      want = null;
    } else if (color !== undefined) {
      const sel = rows(slotOf.fit).find((x) => x.key === picked);
      ask = null;
      if (color && !colorOpen(s(), color)) want = color;
      else if (sel) {
        want = null;
        if (!d.save.act({ t: 'color', item: sel.id, zone, color: color || null }).ok) return d.say(WT.fail);
        done();
      }
    } else if (slot) {
      slotOf[tab] = slot as GearSlot;
      picked = null;
      ask = null;
      fix = false;
      want = null;
    } else if (row) {
      const r = rows(slotOf[tab]).find((x) => x.key === row);
      if (!r) return;
      const twice = box.classList.contains('pc') && last.key === row && e.timeStamp - last.at < 400;
      last = { key: row, at: e.timeStamp };
      ask = null;
      if (twice && !r.on) wear(r.id, slotOf[tab]);
      // повторное нажатие на выбранную запасную вещь раскрывает карточку: разобрать и продать
      else if (picked === row) full = !full;
      else {
        picked = row;
        full = false;
        want = null;
      }
    } else if (look) {
      ask = null;
      if (b.getAttribute('aria-pressed') === 'true') return openEdit(b);
      edit = null;
      delete page[look as PresetKind];
      apply(look as PresetKind, Number(n));
    } else if (save) keep(save as PresetKind, Number(n));
    else if (act === 'close') return close();
    else if (act === 'upgrade') {
      close();
      return d.upgrade?.();
    }
    else if (act === 'back') return goBack();
    else if (act === 'stats') {
      stats = !stats;
      fix = false;
      edit = null;
    } else if (act === 'next') {
      page[b.dataset.kind as PresetKind] = Number(b.dataset.page);
    } else if (act === 'fix') {
      fix = !fix;
      stats = false;
    } else if (act === 'edit') edit = null;
    else if (act === 'rename') rename();
    else if (act === 'armor') showArmor();
    else if (act === 'no') ask = null;
    else if (act === 'where') {
      close();
      aimCraft(id!);
      d.where?.(id as ResourceId, itemLinks(id as ResourceId));
      return aimCraft(null);
    } else if (act === 'dye' && want) ask = { kind: 'dye', id: want };
    else if ((act === 'replace' || act === 'remove') && edit) {
      ask = { kind: act, on: edit.kind, n: edit.n };
    }
    else if (act === 'sort') {
      byName = !byName;
      try {
        localStorage.setItem(SORT_KEY, byName ? 'name' : 'best');
      } catch {
        /* без хранилища выбор живёт до перезагрузки */
      }
    } else {
      const sel = rows(slotOf[tab]).find((x) => x.key === picked);
      if (act === 'yes' && ask?.kind === 'replace') {
        const { on, n: at } = ask;
        ask = null;
        edit = null;
        keep(on, at);
      } else if (act === 'yes' && ask?.kind === 'remove') {
        const { on, n: at } = ask;
        ask = null;
        edit = null;
        void play('ui_confirm');
        if (d.save.act({ t: 'preset_remove', kind: on, n: at }).ok) done();
      } else if (act === 'yes' && ask?.kind === 'dye') {
        const to = ask.id as ResourceId;
        ask = null;
        dye(to);
      } else if (!sel) return;
      else if (act === 'mend') {
        const r = d.save.act({ t: 'repair', target: repairTarget(sel, slotOf[tab]) });
        if (!r.ok) return d.say(WT.fail);
        fix = false;
        done();
      }
      else if (act === 'wear') wear(sel.id, slotOf[tab]);
      else if (act === 'off') takeOff(slotOf[tab]);
      else if (act === 'sell' || act === 'dismantle') {
        if (precious(sel)) ask = { kind: act };
        else remove(sel, act);
      }
      else if (act === 'yes' && (ask?.kind === 'sell' || ask?.kind === 'dismantle')) {
        const kind = ask.kind;
        ask = null;
        if (kind === 'dismantle') void play('ui_confirm');
        remove(sel, kind);
      }
    }
    render();
  });

  window.addEventListener('keydown', (e) => {
    if (back.hidden) return;
    const writing = (e.target as HTMLElement).className === 'wd-input';
    // пока набирают имя, буквы не переключают вкладки и не доходят до игры
    if (writing && e.code !== 'Escape') {
      e.stopImmediatePropagation();
      if (e.code === 'Enter') {
        e.preventDefault();
        rename();
        render();
      }
      return;
    }
    if (e.code === 'Escape') {
      e.stopImmediatePropagation();
      e.preventDefault();
      goBack();
    } else if ((e.code === 'KeyQ' || e.code === 'KeyE') && !e.repeat) {
      e.preventDefault();
      setTab(tab === 'gear' ? 'fit' : 'gear');
    } else if (e.code === 'Enter' && !e.repeat && !ask) {
      // на кнопке Enter нажимает её саму; на строке вещи и вне кнопок — надеть или снять выбранное
      const at = document.activeElement as HTMLElement | null;
      if (at?.tagName === 'BUTTON' && box.contains(at) && !at.dataset.row) return;
      const sel = rows(slotOf[tab]).find((x) => x.key === (at?.dataset.row ?? picked));
      if (!sel) return;
      e.preventDefault();
      if (sel.on) takeOff(slotOf[tab]);
      else wear(sel.id, slotOf[tab]);
      render();
    }
  }, true);

  setInterval(() => {
    const left = back.hidden ? null : box.querySelector('[data-left]');
    if (!left) return;
    const job = s().repair;
    if (job) left.textContent = WT.mendingLeft(span(job.endsAt - serverNow()));
    else render();
  }, 5000);

  function open() {
    tab = 'gear';
    slotOf.gear = 'body';
    slotOf.fit = 'fit_top';
    picked = null;
    full = stats = fix = false;
    edit = null;
    zone = 0;
    want = null;
    ask = null;
    back.hidden = false;
    document.body.classList.add('cw-open');
    layout();
    box.innerHTML = '';
    render();
    // комплекты раскладываются по ширине букв — когда шрифт догрузился, раскладываем заново
    if (document.fonts.status !== 'loaded') document.fonts.ready.then(() => !back.hidden && render());
  }
  function close() {
    if (back.hidden) return;
    release();
    drag?.ghost?.remove();
    drag = null;
    box.classList.remove('drag');
    back.hidden = true;
    document.body.classList.remove('cw-open');
  }
  return {
    open,
    close,
    toggle: () => (back.hidden ? open() : close()),
    get isOpen() {
      return !back.hidden;
    },
  };
}
