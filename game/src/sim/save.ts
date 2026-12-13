import { LOOT_SPOTS, type Sortie } from './loot.ts'
// Состояние убежища и его запись в строку. Здесь нет ни localStorage, ни часов: строку и время дают снаружи.
import { settleMasters } from './workers.ts'
import { TASKS, TASK_SLOTS, makeTasks, type Tasks, type Week } from './tasks.ts'
import { advance, makeBase, type Base, type Building, type Construction } from './craft.ts'
import { BUILDINGS, RECIPES, type BuildingId, type RecipeDef, type RecipeId } from './craftData.ts'
import { NODES, RESOURCES, TOOLS, type NodeDef, type NodeId, type ToolId, type Yield } from './data.ts'
import { makeNode, type Node, type Tool } from './gather.ts'
import { CROPS, type Bed } from './beds.ts'
import { makeProgress, STEPS, type Progress } from './tutorial.ts'
import { Storage } from './storage.ts'
import { NEIGHBORS, registry, type NeighborId } from './content.ts'
import { anyKey } from './registry.ts'
import { makeTrade, type Trade } from './trade.ts'
import type { Visits } from './visits.ts'
import type { Got } from './stock.ts'
import type { RepairJob } from './wear.ts'
import { makeCalendar, type CalendarState } from './calendar.ts'
import { makeWardrobe, isFitSlot, migrateKeys, settleGear, GEAR_SLOTS, wardrobeEmpty, type GearSlot, type Wardrobe } from './wardrobe.ts'
import { WORKERS, type Assembly, type Worker, type WorkerRole } from './workers.ts'
import { unstashGear } from './stash.ts'

/** Меняется вместе с форматом; старые версии тогда нужно переводить в parseShelter. */
export const SAVE_VERSION = 1
export const START_CREDITS = 100

export interface Shelter {
  storage: Storage
  base: Base
  /**
   * Тронутые точки добычи по постоянному номеру; нетронутых здесь нет. Убранная точка остаётся с left = 0.
   * Пень после дерева живёт под номером дерева.
   */
  nodes: Map<string, Node>
  credits: number
  /** сытость дома и на вылазке, 0–100 (sim/homeFood.ts) */
  food: number
  /** наиграно в своём убежище, секунд: первые 20 минут голода нет */
  played: number
  /** Где стоят переносимые объекты (верстак, ящик, постройки): левая нижняя клетка и поворот. Нет — место по умолчанию. */
  places: Map<string, Place>
  /** Грядки по номеру; место — в places под 'bed.<номер>'. */
  beds: Map<string, Bed>
  /** Шаги обучения, разовые находки и счётчики. */
  progress: Progress
  /** Состояние случайных чисел (находки, семена с куста): одно у игры и сервера — sim/actions.ts shelterRng. */
  rng: number
  /**
   * «Хранилище потерянного» (design/Моды.md, 2.3): то, чего нет в нынешнем наборе модов — вещи на складе, инструменты,
   * точки, постройки, урожай. Не стирается: вернули мод — вернулось и это.
   */
  lost: Lost
  /** Продажи торговцу за текущие сутки: от них падает цена (sim/trade.ts). */
  trade: Trade
  /** Открытые участки сверх открытых с начала (sim/plots.ts), по порядку открытия. */
  plots: string[]
  /** Клады у соседей за текущие сутки (sim/visits.ts). */
  visits: Visits
  /** Гардероб: снаряжение и прикид, надетое и образы (sim/wardrobe.ts). */
  wardrobe: Wardrobe
  /** Ящик-хранилище (sim/stash.ts): вещь → штук. */
  stash: Record<string, number>
  /** зачищенные локации: когда взят ретранслятор */
  cleared: { junkyard?: number }
  /** Свалка: сколько выбрано из каждого узла (sim/junkyard.ts) */
  junk: Record<string, number>
  /** идущая вылазка: что в рюкзаке и что уже обыскано (sim/loot.ts) */
  sortie: Sortie | null
  /** рюкзак на теле после смерти в вылазке */
  body: Yield | null
  /** поручения и неделя */
  tasks: Tasks
  /** что игрок положил по карманам в «Сборах» (4 ячейки); нет поля — берётся само */
  pockets?: (string | null)[]
  /** осмотренные ящики локации в двухчасовой отрезок lootSlot (номера мест LOOT_SPOTS) */
  looted: number[]
  /** что не влезло в рюкзак и осталось в ящике (по номеру места) */
  lootLeft: Record<number, Yield>
  lootSlot: number
  /** Имя игрока из конструктора и настроек; пусто — «Выживший» (playerName). */
  name: string
  /** работники, сборка на станке и докупленные места */
  staff: Worker[]
  assembly: Assembly | null
  slotsBought: number
  /** Пришедшее по видам (sim/stock.ts) и вещи с замком «Не продавать». */
  got: Record<string, Got>
  locked: string[]
  /** Вещь в ремонте (sim/wear.ts). */
  repair: RepairJob | null
  /** Календарь заходов (sim/calendar.ts): день последней награды и сколько их забрано. */
  calendar: CalendarState
}

/** Сырые записи сохранения с ключами, которых нет в реестре. */
export interface Lost {
  storage: Record<string, number>
  tools: unknown[]
  nodes: Record<string, unknown>
  beds: Record<string, unknown>
  buildings: Record<string, unknown>
  /** вещи из очередей и готовое по постройкам: постройка → рецепт → штук; вернутся готовыми */
  ready: Record<string, Record<string, number>>
  construction: unknown
  gathered: Record<string, number>
  crafted: Record<string, number>
}

export function makeLost(): Lost {
  return { storage: {}, tools: [], nodes: {}, beds: {}, buildings: {}, ready: {}, construction: null, gathered: {}, crafted: {} }
}

function lostEmpty(l: Lost): boolean {
  return l.construction === null && l.tools.length === 0
    && [l.storage, l.nodes, l.beds, l.buildings, l.ready, l.gathered, l.crafted].every((o) => Object.keys(o).length === 0)
}

export interface Place {
  i: number
  j: number
  /** Поворот по 90°: 0–3. */
  rot: number
}

/** seed — зерно случайных чисел; новое убежище на сервере получает случайное. */
export function makeShelter(seed = 1): Shelter {
  return {
    storage: new Storage(), base: makeBase(), nodes: new Map(), credits: START_CREDITS, food: 100, played: 0, places: new Map(),
    beds: new Map(), progress: makeProgress(), rng: seed >>> 0, lost: makeLost(), trade: makeTrade(), plots: [], visits: {}, wardrobe: makeWardrobe(), stash: {}, cleared: {}, junk: {}, sortie: null, body: null, tasks: makeTasks(), looted: [], lootLeft: {}, lootSlot: 0, name: '', staff: [], assembly: null, slotsBought: 0, got: {}, locked: [], calendar: makeCalendar(), repair: null,
  }
}

/** Точка по номеру; при первом обращении — целая. */
export function touchNode(s: Shelter, id: string, def: NodeId): Node {
  let node = s.nodes.get(id)
  if (!node) s.nodes.set(id, (node = makeNode(def)))
  return node
}

export function serializeShelter(s: Shelter): string {
  return JSON.stringify({
    version: SAVE_VERSION,
    credits: s.credits,
    ...(s.food < 100 ? { food: s.food } : {}),
    ...(s.played ? { played: s.played } : {}),
    storage: s.storage.snapshot(),
    base: s.base,
    nodes: Object.fromEntries(s.nodes),
    places: Object.fromEntries(s.places),
    beds: Object.fromEntries(s.beds),
    progress: s.progress,
    rng: s.rng,
    trade: s.trade,
    plots: s.plots,
    ...(Object.keys(s.visits).length ? { visits: s.visits } : {}),
    ...(wardrobeEmpty(s.wardrobe) ? {} : { wardrobe: s.wardrobe }),
    ...(Object.keys(s.stash).length ? { stash: s.stash } : {}),
    ...(s.calendar.n ? { calendar: s.calendar } : {}),
    ...(s.repair ? { repair: s.repair } : {}),
    ...(Object.keys(s.got).length ? { got: s.got } : {}),
    ...(s.locked.length ? { locked: s.locked } : {}),
    ...(s.name ? { name: s.name } : {}),
    ...(s.staff.length ? { staff: s.staff } : {}),
    ...(s.assembly ? { assembly: s.assembly } : {}),
    ...(s.slotsBought ? { slotsBought: s.slotsBought } : {}),
    ...(s.sortie ? { sortie: s.sortie } : {}),
    ...(s.cleared.junkyard ? { cleared: s.cleared } : {}),
    ...(Object.keys(s.junk).length ? { junk: s.junk } : {}),
    ...(s.body ? { body: s.body } : {}),
    ...(s.tasks.week.start ? { tasks: s.tasks } : {}),
    ...(s.pockets?.some(Boolean) ? { pockets: s.pockets } : {}),
    ...(s.looted.length ? { looted: s.looted } : {}),
    ...(s.lootSlot ? { lootSlot: s.lootSlot } : {}),
    ...(Object.keys(s.lootLeft).length ? { lootLeft: s.lootLeft } : {}),
    // с какими модами записано (design/Моды.md, 2.3); сверку мира с сервером добавит этап М4
    mods: registry().mods,
    ...(lostEmpty(s.lost) ? {} : { lost: s.lost }),
  })
}

export type ParseResult =
  | { ok: true; shelter: Shelter }
  | { ok: false; reason: 'broken' | 'unknown_version'; detail: string }

/** Читает сохранение и досчитывает очереди и стройку до now. Ничего не бросает. */
export function parseShelter(text: string, now: number): ParseResult {
  try {
    const raw = obj(JSON.parse(migrateKeys(text)), 'сохранение')
    if (raw.version !== SAVE_VERSION) {
      return { ok: false, reason: 'unknown_version', detail: `версия ${JSON.stringify(raw.version)}, нужна ${SAVE_VERSION}` }
    }
    restoreLost(raw)
    const L = (lost = makeLost())
    const nodes = new Map<string, Node>()
    for (const [id, n] of Object.entries(obj(raw.nodes, 'точки'))) {
      const def = obj(n, `точка ${id}`).def
      if (known(NODES, def)) nodes.set(id, readNode(n, `точка ${id}`))
      else if (typeof def === 'string' && anyKey(def)) L.nodes[id] = n
      else fail(`точка ${id}`)
    }
    const beds = new Map<string, Bed>()
    for (const [id, b] of Object.entries(raw.beds === undefined ? {} : obj(raw.beds, 'грядки'))) {
      const crop = obj(b, `грядка ${id}`).crop
      if (crop !== null && !known(CROPS, crop) && typeof crop === 'string' && anyKey(crop)) {
        // грядка остаётся вскопанной, посаженное ждёт мода
        L.beds[id] = b
        beds.set(id, { crop: null, readyAt: 0 })
      } else beds.set(id, readBed(b, `грядка ${id}`))
    }
    const shelter: Shelter = {
      credits: int(raw.credits, 'кредиты'),
      // полей нет в записях до 2026-12-14 (голод дома): сыт, льгота с начала
      food: typeof raw.food === 'number' && raw.food >= 0 ? Math.min(100, raw.food) : 100,
      played: typeof raw.played === 'number' && raw.played > 0 ? raw.played : 0,
      storage: new Storage(readYield(raw.storage, 'склад', L.storage)),
      base: readBase(raw.base),
      nodes,
      // поля нет в записях до 2026-12-08: объекты стоят по умолчанию
      places: new Map(Object.entries(raw.places === undefined ? {} : obj(raw.places, 'места')).map(([id, p]) => [id, readPlace(p, `место ${id}`)])),
      // полей нет в записях до 2026-12-09: грядок нет, обучение с начала
      beds,
      progress: raw.progress === undefined ? makeProgress() : readProgress(raw.progress),
      // поля нет в записях до 2026-12-09 (сервер считает сам): зерно 1 у игры и у сервера одинаково
      rng: raw.rng === undefined ? 1 : int(raw.rng, 'зерно') >>> 0,
      lost: L,
      // поля нет в записях до 2026-12-09 (торговец): продаж не было; товар неизвестного мода в счёт не идёт
      trade: raw.trade === undefined ? makeTrade() : readTrade(raw.trade),
      // поля нет в записях до 2026-12-09 (участки): открыт только двор. Участок мода, которого нет, остаётся в списке
      plots: raw.plots === undefined ? [] : list(raw.plots, 'участки').map((id) => {
        if (typeof id !== 'string' || !anyKey(id)) fail('участки')
        return id as string
      }),
      // поля нет в записях до 2026-12-10 (гости): кладов не копали. Сосед мода, которого нет, отбрасывается
      visits: raw.visits === undefined ? {} : readVisits(raw.visits),
      // поля нет в записях до 2026-12-10 (быстрые слоты): все пусты. Вещь мода, которой нет, освобождает слот
      // поля нет в записях до 2026-12-10 (гардероб). Вещь мода, которой нет, возвращается в потерянное и не пропадает
      wardrobe: raw.wardrobe === undefined ? makeWardrobe() : readWardrobe(raw.wardrobe, L.storage),
      // поля нет в записях до 2026-12-11 (ящик). Вещь мода, которой нет, возвращается в потерянное
      stash: raw.stash === undefined ? {} : readStash(raw.stash, L.storage),
      // поля нет в записях до 2026-12-12 (календарь): ни одного захода
      calendar: raw.calendar === undefined ? makeCalendar() : readCalendar(raw.calendar),
      repair: raw.repair === undefined ? null : readRepair(raw.repair),
      // вылазка: чего в записях нет — того нет; вещь убранного мода из рюкзака выпадает
      sortie: isRecord(raw.sortie) ? { at: Number(raw.sortie.at) || 0, bag: readBag(raw.sortie.bag), searched: readSpots(raw.sortie.searched), ...(isRecord(raw.sortie.pockets) ? { pockets: readBag(raw.sortie.pockets) } : {}), ...(raw.sortie.peace === true ? { peace: true } : {}) } : null,
      // полей нет в записях до 2026-12-13 (зачистка): Свалка чужая, запасы целы
      cleared: isRecord(raw.cleared) && Number(raw.cleared.junkyard) > 0 ? { junkyard: Number(raw.cleared.junkyard) } : {},
      junk: isRecord(raw.junk) ? Object.fromEntries(Object.entries(raw.junk).filter(([, n]) => Number.isSafeInteger(n) && (n as number) > 0)) as Record<string, number> : {},
      body: isRecord(raw.body) ? readBag(raw.body) : null,
      tasks: readTasks(raw.tasks),
      ...(Array.isArray(raw.pockets) ? { pockets: raw.pockets.slice(0, 4).map((id) => (typeof id === 'string' && Object.hasOwn(RESOURCES, id) ? id : null)) } : {}),
      looted: readSpots(raw.looted),
      lootLeft: isRecord(raw.lootLeft) ? Object.fromEntries(Object.entries(raw.lootLeft).filter(([, v]) => isRecord(v)).map(([k, v]) => [k, readBag(v as Record<string, unknown>)])) : {},
      lootSlot: typeof raw.lootSlot === 'number' ? raw.lootSlot : 0,
      // полей нет в записях до 2026-12-13 (работники); роль убранного мода не появляется
      staff: raw.staff === undefined ? [] : readStaff(raw.staff),
      assembly: isRecord(raw.assembly) && Object.hasOwn(WORKERS, String(raw.assembly.role)) ? { role: raw.assembly.role as WorkerRole, endsAt: int(raw.assembly.endsAt, 'сборка') } : null,
      slotsBought: raw.slotsBought === undefined ? 0 : int(raw.slotsBought, 'места'),
      name: typeof raw.name === 'string' ? cleanName(raw.name) : '',
      got: raw.got === undefined ? {} : readGot(raw.got),
      locked: raw.locked === undefined ? [] : list(raw.locked, 'замки').map((x) => (typeof x === 'string' && anyKey(x) ? x : fail('замки'))),
    }
    advance(shelter.base, now)
    // снаряжение со склада переезжает в гардероб, когда он построен (старые записи, мод вернулся)
    unstashGear(shelter)
    settleGear(shelter)
    settleMasters(shelter)
    return { ok: true, shelter }
  } catch (e) {
    return { ok: false, reason: 'broken', detail: e instanceof Error ? e.message : String(e) }
  } finally {
    lost = makeLost()
  }
}

/** Куда разбор складывает незнакомое: на время parseShelter — L нового убежища. */
let lost: Lost = makeLost()

const known = (table: object, v: unknown): boolean => typeof v === 'string' && Object.hasOwn(table, v)

const addTo = (to: Record<string, number>, from: Record<string, unknown>) => {
  for (const [k, n] of Object.entries(from)) if (Number.isSafeInteger(n)) to[k] = (to[k] ?? 0) + (n as number)
}

/** Вернуть потерянное в сырую запись перед разбором: что снова знакомо — встанет на место, прочее разбор отложит опять. */
function restoreLost(raw: Record<string, unknown>): void {
  if (raw.lost === undefined) return
  const l = obj(raw.lost, 'потерянное')
  const sub = (k: string) => (l[k] === undefined || l[k] === null ? {} : obj(l[k], `потерянное, ${k}`))
  raw.storage = { ...obj(raw.storage, 'склад') }
  addTo(raw.storage as Record<string, number>, sub('storage'))
  const nodes = (raw.nodes = { ...obj(raw.nodes, 'точки') })
  for (const [id, n] of Object.entries(sub('nodes'))) if (!(id in nodes)) nodes[id] = n
  const beds = (raw.beds = { ...(raw.beds === undefined ? {} : obj(raw.beds, 'грядки')) })
  // проданная за это время грядка не возвращается: ей негде стоять
  for (const [id, b] of Object.entries(sub('beds'))) if (id in beds && obj(beds[id], 'грядка').crop === null) beds[id] = b
  const base = (raw.base = { ...obj(raw.base, 'убежище') })
  base.tools = [...list(base.tools, 'инструменты'), ...(l.tools === undefined ? [] : list(l.tools, 'потерянное, инструменты'))]
  const buildings = (base.buildings = { ...obj(base.buildings, 'постройки') })
  for (const [id, b] of Object.entries(sub('buildings'))) if (!(id in buildings)) buildings[id] = b
  for (const [id, r] of Object.entries(sub('ready'))) {
    if (!(id in buildings)) continue
    const b = (buildings[id] = { ...obj(buildings[id], `постройка ${id}`) })
    const ready = (b.ready = { ...obj(b.ready, `постройка ${id}`) })
    addTo(ready as Record<string, number>, obj(r, 'потерянное, готовое'))
  }
  if (base.construction === null && l.construction !== undefined && l.construction !== null) base.construction = l.construction
  if (raw.progress !== undefined) {
    const p = (raw.progress = { ...obj(raw.progress, 'обучение') })
    p.gathered = { ...obj(p.gathered, 'убрано') }
    addTo(p.gathered as Record<string, number>, sub('gathered'))
    p.crafted = { ...obj(p.crafted, 'сделано') }
    addTo(p.crafted as Record<string, number>, sub('crafted'))
  }
}

// ---------- проверка полей: каждая функция возвращает значение или бросает понятную ошибку ----------

function fail(what: string): never {
  throw new Error(`${what}: неверные данные`)
}

function obj(v: unknown, what: string): Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v) ? (v as Record<string, unknown>) : fail(what)
}

function list(v: unknown, what: string): unknown[] {
  return Array.isArray(v) ? v : fail(what)
}

function num(v: unknown, what: string): number {
  return typeof v === 'number' && Number.isFinite(v) && v >= 0 ? v : fail(what)
}

function int(v: unknown, what: string): number {
  return Number.isSafeInteger(v) ? num(v, what) : fail(what)
}

function key<T extends object>(table: T, v: unknown, what: string): keyof T {
  return typeof v === 'string' && Object.hasOwn(table, v) ? (v as keyof T) : fail(`${what} (${String(v)})`)
}

/** Счётчики по ключам; незнакомый, но правильно записанный ключ уходит в stash (нет stash — пропадает). */
function counts<T extends object>(table: T, v: unknown, what: string, stash?: Record<string, number>): Partial<Record<keyof T, number>> {
  const out: Partial<Record<keyof T, number>> = {}
  for (const [id, n] of Object.entries(obj(v, what))) {
    const k = int(n, `${what}, ${id}`)
    if (Object.hasOwn(table, id)) out[id as keyof T] = k
    else if (anyKey(id)) {
      if (stash) stash[id] = (stash[id] ?? 0) + k
    } else fail(`${what} (${id})`)
  }
  return out
}

function readVisits(v: unknown): Visits {
  const out: Visits = {}
  for (const [id, x] of Object.entries(obj(v, 'гости'))) {
    if (!anyKey(id)) fail('гости')
    const r = obj(x, `гости ${id}`)
    if (!Object.hasOwn(NEIGHBORS, id)) continue
    out[id as NeighborId] = {
      day: Number.isSafeInteger(r.day) ? (r.day as number) : fail('гости'),
      dug: list(r.dug, 'клады').map((k) => (typeof k === 'string' ? k : fail('клады'))),
    }
  }
  return out
}

function readTrade(v: unknown): Trade {
  const r = obj(v, 'торговля')
  return { day: Number.isSafeInteger(r.day) ? (r.day as number) : fail('торговля'), sold: counts(RESOURCES, r.sold, 'продано', {}) }
}

function readYield(v: unknown, what: string, stash?: Record<string, number>): Yield {
  return counts(RESOURCES, v, what, stash)
}

// остаток больше табличного — не порча, а уменьшенное число в таблице: срезаем, прогресс из-за этого не теряем
function readNode(v: unknown, what: string): Node {
  const r = obj(v, what)
  const id = key(NODES, r.def, what)
  const d: NodeDef = NODES[id]
  return {
    def: id,
    left: Math.min(int(r.left, what), d.mode === 'hit' ? d.hp : d.units),
    progress: num(r.progress, what),
    given: readYield(r.given, what),
  }
}

function readBed(v: unknown, what: string): Bed {
  const r = obj(v, what)
  const crop = r.crop === null ? null : key(CROPS, r.crop, what)
  const last = typeof r.last === 'string' && Object.hasOwn(CROPS, r.last) ? { last: r.last as Bed['last'] } : {}
  return { crop, readyAt: crop ? num(r.readyAt, what) : 0, ...last }
}

/** Задания не критичны: что не читается — начинается заново, убежище из-за них не ломается */
function readTasks(v: unknown): Tasks {
  const out = makeTasks()
  if (!isRecord(v)) return out
  const n = (x: unknown) => (Number.isFinite(x) ? (x as number) : 0)
  const week = (w: unknown): Week | null =>
    isRecord(w)
      ? { start: n(w.start), points: n(w.points), claimed: Array.isArray(w.claimed) ? w.claimed.map(n) : [], deeds: isRecord(w.deeds) ? Object.fromEntries(Object.entries(w.deeds).map(([k, x]) => [k, n(x)])) : {} }
      : null
  out.slots = (Array.isArray(v.slots) ? v.slots : []).filter(isRecord).filter((x) => Object.hasOwn(TASKS, x.tpl as string))
    .slice(0, TASK_SLOTS).map((x) => ({ tpl: x.tpl as string, need: n(x.need), done: n(x.done), at: n(x.at) }))
  out.nextAt = n(v.nextAt)
  out.week = week(v.week) ?? out.week
  out.prev = week(v.prev)
  return out
}

function readProgress(v: unknown): Progress {
  const r = obj(v, 'обучение')
  const step = int(r.step, 'шаг обучения')
  return {
    step: Math.min(step, STEPS.length),
    flags: list(r.flags, 'отметки').map((f) => (typeof f === 'string' ? f : fail('отметки'))),
    gathered: counts(NODES, r.gathered, 'убрано', lost.gathered),
    crafted: counts(RECIPES, r.crafted, 'сделано', lost.crafted),
    dug: int(r.dug, 'вскопано'),
    planted: int(r.planted, 'посажено'),
    harvested: int(r.harvested, 'собрано'),
  }
}

function readPlace(v: unknown, what: string): Place {
  const r = obj(v, what)
  const cell = (x: unknown) => (Number.isSafeInteger(x) ? (x as number) : fail(what))
  const rot = cell(r.rot)
  return { i: cell(r.i), j: cell(r.j), rot: rot >= 0 && rot <= 3 ? rot : fail(what) }
}

function readTool(v: unknown): Tool {
  const r = obj(v, 'инструмент')
  const id: ToolId = key(TOOLS, r.def, 'инструмент')
  return { def: id, left: Math.min(int(r.left, 'инструмент'), TOOLS[id].durability) }
}

// уровней стало меньше (мод их убрал) — постройка остаётся на последнем
function readLevel(id: BuildingId, v: unknown): number {
  const level = int(v, `уровень ${id}`)
  return level >= 1 ? Math.min(level, BUILDINGS[id].length) : fail(`уровень ${id}`)
}

function readBuilding(id: BuildingId, v: unknown): Building {
  const what = `постройка ${id}`
  const r = obj(v, what)
  // рецепт, которого нет или который теперь в другой постройке, уходит в потерянное готовым
  const fits = (x: unknown): x is RecipeId => known(RECIPES, x) && (RECIPES[x as RecipeId] as RecipeDef).building === id
  const stash = (x: string, n: number) => {
    if (!anyKey(x)) fail(what)
    const to = (lost.ready[id] ??= {})
    to[x] = (to[x] ?? 0) + n
  }
  const queue: RecipeId[] = []
  for (const x of list(r.queue, what)) {
    if (fits(x)) queue.push(x)
    else stash(typeof x === 'string' ? x : fail(what), 1)
  }
  const raw = list(r.queue, what)
  let headEndsAt = r.headEndsAt === null ? null : num(r.headEndsAt, what)
  // без этой пары advance взял бы вещь из пустой очереди
  if ((raw.length === 0) !== (headEndsAt === null)) fail(what)
  if (queue.length === 0) headEndsAt = null
  const ready: Building['ready'] = {}
  for (const [x, n] of Object.entries(obj(r.ready, what))) {
    if (fits(x)) ready[x] = int(n, what)
    else stash(x, int(n, what))
  }
  return { level: readLevel(id, r.level), queue, headEndsAt, ready }
}

function readConstruction(v: unknown): Construction | null {
  if (v === null) return null
  const r = obj(v, 'стройка')
  if (!known(BUILDINGS, r.building) && typeof r.building === 'string' && anyKey(r.building)) {
    lost.construction = v
    return null
  }
  const building = key(BUILDINGS, r.building, 'стройка')
  return {
    building,
    level: readLevel(building, r.level),
    startedAt: num(r.startedAt, 'стройка'),
    endsAt: num(r.endsAt, 'стройка'),
  }
}

function readBase(v: unknown): Base {
  const r = obj(v, 'убежище')
  if (typeof r.tutorial !== 'boolean') fail('обучение')
  const buildings: Base['buildings'] = {}
  for (const [k, b] of Object.entries(obj(r.buildings, 'постройки'))) {
    if (!known(BUILDINGS, k)) {
      lost.buildings[anyKey(k) ? k : fail(`постройки (${k})`)] = b
      continue
    }
    const id = k as BuildingId
    buildings[id] = readBuilding(id, b)
  }
  const tools: Tool[] = []
  for (const t of list(r.tools, 'инструменты')) {
    const def = obj(t, 'инструмент').def
    if (known(TOOLS, def)) tools.push(readTool(t))
    else if (typeof def === 'string' && anyKey(def)) lost.tools.push(t)
    else fail('инструмент')
  }
  return {
    tutorial: r.tutorial,
    buildings,
    construction: readConstruction(r.construction),
    tools,
  }
}

export const PLAYER_NAME_MAX = 16
export const DEFAULT_PLAYER_NAME = 'Выживший'
/** Пробелы по краям и подряд убраны, не длиннее 16 знаков. */
export const cleanName = (name: string): string => [...name.replace(/\s+/g, ' ').trim()].slice(0, PLAYER_NAME_MAX).join('').trim()
export const playerName = (s: Shelter): string => s.name || DEFAULT_PLAYER_NAME

const isRecord = (v: unknown): v is Record<string, unknown> => typeof v === 'object' && v !== null && !Array.isArray(v)
const readSpots = (v: unknown): number[] => (Array.isArray(v) ? v.filter((i): i is number => Number.isInteger(i) && i >= 0 && i < LOOT_SPOTS.length) : [])
const readBag = (v: unknown): Yield => (isRecord(v) ? Object.fromEntries(Object.entries(v).filter(([id, n]) => Object.hasOwn(RESOURCES, id) && Number.isInteger(n) && (n as number) > 0)) as Yield : {})

function readGot(v: unknown): Record<string, Got> {
  const out: Record<string, Got> = {}
  for (const [id, raw] of Object.entries(obj(v, 'новое'))) {
    if (!anyKey(id)) fail('новое')
    const r = obj(raw, 'новое')
    out[id] = { n: int(r.n, 'новое'), at: int(r.at, 'новое') }
  }
  return out
}

function readStaff(v: unknown): Worker[] {
  return list(v, 'работники').map((x) => {
    const w = obj(x, 'работник')
    const role = String(w.role) as WorkerRole
    const at = w.at === 'reserve' ? 'reserve' as const : obj(w.at, 'работник')
    if (typeof w.id !== 'string' || !Object.hasOwn(WORKERS, role) || typeof w.k !== 'number' || !(w.k >= 1 && w.k <= 2)) fail('работник')
    return {
      id: w.id as string, role, level: int(w.level, 'работник'),
      at: at === 'reserve' ? at : at.loc === 'junkyard' ? { loc: 'junkyard' as const, x: Number(at.x) || 0, z: Number(at.z) || 0 } : 'workshop' in at ? { workshop: at.workshop as BuildingId } : { i: Number(at.i) | 0, j: Number(at.j) | 0, ...(Number(at.rot) | 0 ? { rot: Number(at.rot) | 0 } : {}) },
      k: w.k as number, chargeUntil: Number(w.chargeUntil) || 0, since: Number(w.since) || 0, ...(Number(w.charge) > 0 ? { charge: Number(w.charge) } : {}), pile: readYield(w.pile, 'кучка', {}),
    }
  })
}

function readRepair(v: unknown): RepairJob | null {
  const r = obj(v, 'ремонт')
  if (typeof r.key !== 'string' || !anyKey(r.key)) fail('ремонт')
  const at = { key: r.key, endsAt: int(r.endsAt, 'ремонт') }
  // вещь мода, которой нет: ремонт отменяется
  if (!Object.hasOwn(RESOURCES, at.key) && !Object.hasOwn(TOOLS, at.key)) return null
  if (r.tool !== undefined) return { ...at, tool: int(r.tool, 'ремонт') }
  if (typeof r.item === 'string') return { ...at, item: r.item }
  if (!(GEAR_SLOTS as readonly string[]).includes(r.slot as string)) fail('ремонт')
  return { ...at, slot: r.slot as GearSlot }
}

function readCalendar(v: unknown): CalendarState {
  const r = obj(v, 'календарь')
  return { day: int(r.day, 'календарь'), n: int(r.n, 'календарь') }
}

function readStash(v: unknown, lostStorage: Record<string, number>): Record<string, number> {
  const out: Record<string, number> = {}
  for (const [id, n] of Object.entries(obj(v, 'ящик'))) {
    const k = int(n, 'ящик')
    if (!anyKey(id)) fail('ящик')
    if (!Object.hasOwn(RESOURCES, id)) lostStorage[id] = (lostStorage[id] ?? 0) + k
    else if (k > 0) out[id] = k
  }
  return out
}

function readWardrobe(v: unknown, stash: Record<string, number>): Wardrobe {
  const r = obj(v, 'гардероб')
  const w = makeWardrobe()
  const lose = (id: string, n = 1) => { stash[id] = (stash[id] ?? 0) + n }
  for (const [id, n] of Object.entries(obj(r.items, 'гардероб, вещи'))) {
    const k = int(n, 'гардероб, вещи')
    if (!anyKey(id)) fail('гардероб, вещи')
    if (Object.hasOwn(RESOURCES, id)) { if (k > 0) w.items[id] = k } else lose(id, k)
  }
  for (const [slot, id] of Object.entries(obj(r.equipped, 'гардероб, надетое'))) {
    if (!(GEAR_SLOTS as readonly string[]).includes(slot) || typeof id !== 'string' || !anyKey(id)) fail('гардероб, надетое')
    if (Object.hasOwn(RESOURCES, id)) w.equipped[slot as GearSlot] = id
    else lose(id)
  }
  for (const [slot, n] of Object.entries(obj(r.left ?? {}, 'гардероб, прочность'))) {
    if (!(GEAR_SLOTS as readonly string[]).includes(slot)) fail('гардероб, прочность')
    if (w.equipped[slot as GearSlot]) w.left[slot as GearSlot] = int(n, 'гардероб, прочность')
  }
  for (const [id, l] of Object.entries(obj(r.worn ?? {}, 'гардероб, износ'))) {
    if (!anyKey(id)) fail('гардероб, износ')
    const v = list(l, 'гардероб, износ').map((x) => int(x, 'гардероб, износ'))
    if (Object.hasOwn(RESOURCES, id) && v.length) w.worn[id] = v
  }
  const readLooks = (key: 'outfits' | 'sets', what: string) => {
    for (const o of list(r[key], what)) {
      if (o === null) { w[key].push(null); continue }
      const out: Partial<Record<GearSlot, string>> = {}
      for (const [slot, id] of Object.entries(obj(o, what))) {
        if (!(GEAR_SLOTS as readonly string[]).includes(slot) || typeof id !== 'string' || !anyKey(id)) fail(what)
        // Старые записи хранили образ целиком: прикид остаётся образом, снаряжение уходит в комплект.
        if (Object.hasOwn(RESOURCES, id) && isFitSlot(slot as GearSlot) === (key === 'outfits')) out[slot as GearSlot] = id
      }
      w[key].push(out)
    }
  }
  w.dyes = list(r.dyes ?? [], 'красители').map((x) => (typeof x === 'string' && anyKey(x) ? x : fail('красители')))
  for (const [id, zones] of Object.entries(obj(r.colors ?? {}, 'цвета'))) {
    if (!anyKey(id)) fail('цвета')
    w.colors[id] = list(zones, 'цвета').map((x) => (x === null || (typeof x === 'string' && anyKey(x)) ? x : fail('цвета')))
  }
  for (const [key, name] of Object.entries(obj(r.names ?? {}, 'имена'))) {
    if (!/^(sets|outfits):\d+$/.test(key) || typeof name !== 'string') fail('имена')
    w.names[key] = name as string
  }
  w.hideArmor = r.hideArmor === true
  readLooks('outfits', 'гардероб, образы')
  readLooks('sets', 'гардероб, комплекты')
  if (r.sets === undefined) {
    // миграция: из старых образов вынимаем снаряжение в комплекты
    for (const o of list(r.outfits, 'гардероб, образы')) {
      if (o === null) { w.sets.push(null); continue }
      const out: Partial<Record<GearSlot, string>> = {}
      for (const [slot, id] of Object.entries(o as Record<string, unknown>)) {
        if (typeof id === 'string' && Object.hasOwn(RESOURCES, id) && (GEAR_SLOTS as readonly string[]).includes(slot) && !isFitSlot(slot as GearSlot)) out[slot as GearSlot] = id
      }
      w.sets.push(out)
    }
  }
  return w
}
