// Состояние убежища и его запись в строку. Здесь нет ни localStorage, ни часов: строку и время дают снаружи.
import { advance, makeBase, type Base, type Building, type Construction } from './craft.ts'
import { BUILDINGS, RECIPES, type BuildingId, type RecipeDef, type RecipeId } from './craftData.ts'
import { NODES, TOOLS, type NodeDef, type NodeId, type ResourceId, type ToolId, type Yield } from './data.ts'
import { makeNode, type Node, type Tool } from './gather.ts'
import { CROPS, type Bed } from './beds.ts'
import { makeProgress, STEPS, type Progress } from './tutorial.ts'
import { Storage } from './storage.ts'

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
  /** Где стоят переносимые объекты (верстак, ящик, постройки): левая нижняя клетка и поворот. Нет — место по умолчанию. */
  places: Map<string, Place>
  /** Грядки по номеру; место — в places под 'bed.<номер>'. */
  beds: Map<string, Bed>
  /** Шаги обучения, разовые находки и счётчики. */
  progress: Progress
  /** Состояние случайных чисел (находки, семена с куста): одно у игры и сервера — sim/actions.ts shelterRng. */
  rng: number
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
    storage: new Storage(), base: makeBase(), nodes: new Map(), credits: START_CREDITS, places: new Map(),
    beds: new Map(), progress: makeProgress(), rng: seed >>> 0,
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
    storage: s.storage.snapshot(),
    base: s.base,
    nodes: Object.fromEntries(s.nodes),
    places: Object.fromEntries(s.places),
    beds: Object.fromEntries(s.beds),
    progress: s.progress,
    rng: s.rng,
  })
}

export type ParseResult =
  | { ok: true; shelter: Shelter }
  | { ok: false; reason: 'broken' | 'unknown_version'; detail: string }

/** Читает сохранение и досчитывает очереди и стройку до now. Ничего не бросает. */
export function parseShelter(text: string, now: number): ParseResult {
  try {
    const raw = obj(JSON.parse(text), 'сохранение')
    if (raw.version !== SAVE_VERSION) {
      return { ok: false, reason: 'unknown_version', detail: `версия ${JSON.stringify(raw.version)}, нужна ${SAVE_VERSION}` }
    }
    const shelter: Shelter = {
      credits: int(raw.credits, 'кредиты'),
      storage: new Storage(readYield(raw.storage, 'склад')),
      base: readBase(raw.base),
      nodes: new Map(Object.entries(obj(raw.nodes, 'точки')).map(([id, n]) => [id, readNode(n, `точка ${id}`)])),
      // поля нет в записях до 2026-12-08: объекты стоят по умолчанию
      places: new Map(Object.entries(raw.places === undefined ? {} : obj(raw.places, 'места')).map(([id, p]) => [id, readPlace(p, `место ${id}`)])),
      // полей нет в записях до 2026-12-09: грядок нет, обучение с начала
      beds: new Map(Object.entries(raw.beds === undefined ? {} : obj(raw.beds, 'грядки')).map(([id, b]) => [id, readBed(b, `грядка ${id}`)])),
      progress: raw.progress === undefined ? makeProgress() : readProgress(raw.progress),
      // поля нет в записях до 2026-12-09 (сервер считает сам): зерно 1 у игры и у сервера одинаково
      rng: raw.rng === undefined ? 1 : int(raw.rng, 'зерно') >>> 0,
    }
    advance(shelter.base, now)
    return { ok: true, shelter }
  } catch (e) {
    return { ok: false, reason: 'broken', detail: e instanceof Error ? e.message : String(e) }
  }
}

// ---------- проверка полей: каждая функция возвращает значение или бросает понятную ошибку ----------

// полнота списка проверяется типом: новый ресурс без строки здесь не соберётся
const RESOURCES: Record<ResourceId, true> = {
  res_logs: true, res_planks: true, res_sticks: true, res_wire: true, res_stone: true,
  res_scrap_iron: true, res_scrap_copper: true, res_scrap_lead: true, seed_potato: true, seed_carrot: true,
  res_blocks: true, res_iron: true, res_copper: true, res_lead: true, res_cable: true, res_flax: true, res_cloth: true,
  med_bandage: true, part_chip: true, part_frame_1: true, part_drive_1: true, part_control_1: true,
  crop_potato: true, crop_carrot: true, food_baked_potato: true, food_canned: true, herb_chamomile: true, core_simple: true,
  bp_fragment: true, gun_zip_revolver: true, ammo_scrap: true, wpn_pipe: true,
}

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

function counts<T extends object>(table: T, v: unknown, what: string): Partial<Record<keyof T, number>> {
  const out: Partial<Record<keyof T, number>> = {}
  for (const [id, n] of Object.entries(obj(v, what))) out[key(table, id, what)] = int(n, `${what}, ${id}`)
  return out
}

function readYield(v: unknown, what: string): Yield {
  return counts(RESOURCES, v, what)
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
  return { crop, readyAt: crop ? num(r.readyAt, what) : 0 }
}

function readProgress(v: unknown): Progress {
  const r = obj(v, 'обучение')
  const step = int(r.step, 'шаг обучения')
  return {
    step: Math.min(step, STEPS.length),
    flags: list(r.flags, 'отметки').map((f) => (typeof f === 'string' ? f : fail('отметки'))),
    gathered: counts(NODES, r.gathered, 'убрано'),
    crafted: counts(RECIPES, r.crafted, 'сделано'),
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

function readLevel(id: BuildingId, v: unknown): number {
  const level = int(v, `уровень ${id}`)
  return level >= 1 && level <= BUILDINGS[id].length ? level : fail(`уровень ${id}`)
}

function readBuilding(id: BuildingId, v: unknown): Building {
  const what = `постройка ${id}`
  const r = obj(v, what)
  const recipe = (x: unknown): RecipeId => {
    const rid = key(RECIPES, x, what)
    const def: RecipeDef = RECIPES[rid]
    return def.building === id ? rid : fail(what)
  }
  const queue = list(r.queue, what).map(recipe)
  const headEndsAt = r.headEndsAt === null ? null : num(r.headEndsAt, what)
  // без этой пары advance взял бы вещь из пустой очереди
  if ((queue.length === 0) !== (headEndsAt === null)) fail(what)
  const ready = counts(RECIPES, r.ready, what)
  Object.keys(ready).forEach(recipe)
  return { level: readLevel(id, r.level), queue, headEndsAt, ready }
}

function readConstruction(v: unknown): Construction | null {
  if (v === null) return null
  const r = obj(v, 'стройка')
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
    const id = key(BUILDINGS, k, 'постройки')
    buildings[id] = readBuilding(id, b)
  }
  return {
    tutorial: r.tutorial,
    buildings,
    construction: readConstruction(r.construction),
    tools: list(r.tools, 'инструменты').map(readTool),
  }
}
