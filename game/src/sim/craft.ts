// Очереди станков и стройка. Время (now, мс) всегда приходит снаружи: состояние досчитывается
// до now по отметкам времени, поэтому всё идёт и без игрока, а размер шага не влияет на итог.
import workers from '../../content/core/workers.json' with { type: 'json' }
import { BUILDINGS, RECIPES, TUTORIAL_ITEM_MS, type BuildingId, type LevelDef, type RecipeDef, type RecipeId } from './craftData.ts'
import type { ResourceId, Yield } from './data.ts'
import { RESOURCES } from './content.ts'
import { makeTool, type Tool } from './gather.ts'
import { entries, type Storage } from './storage.ts'

export interface Building {
  level: number
  /** Первая вещь в работе, остальные ждут. */
  queue: RecipeId[]
  /** Когда будет готова первая вещь; null — очередь пуста. */
  headEndsAt: number | null
  /** Готово и ждёт, пока заберут. */
  ready: Partial<Record<RecipeId, number>>
}

export interface Construction {
  building: BuildingId
  /** Уровень, который получится. */
  level: number
  startedAt: number
  endsAt: number
}

/** Простой объект: сохраняется через JSON как есть. */
export interface Base {
  tutorial: boolean
  buildings: Partial<Record<BuildingId, Building>>
  construction: Construction | null
  tools: Tool[]
  /** уровень мастера в мастерской; выводится из работников (settleMasters), в запись не идёт */
  masters?: Partial<Record<BuildingId, number>>
  /** мастерские, чей мастер остался без заряда (выводится из работников) */
  dry?: Partial<Record<BuildingId, true>>
}

/** мастерские, которые без мастера ничего не делают, и очередь мастера ур. 1 */
const WORKSHOPS = new Set<string>(Object.values(workers as Record<string, { workshop?: string }>).flatMap((w) => w.workshop ?? []))
export const MASTER_QUEUE = 2

export function makeBase(tutorial = true): Base {
  return { tutorial, buildings: {}, construction: null, tools: [] }
}

function levelDef(id: BuildingId, level: number): LevelDef {
  return BUILDINGS[id][level - 1]
}

function buildingList(base: Base): [BuildingId, Building][] {
  return Object.entries(base.buildings) as [BuildingId, Building][]
}

/** Сколько займёт вещь, начатая в момент at: скорость берётся на начало и до конца вещи не меняется. */
function itemMs(base: Base, id: BuildingId, b: Building, recipe: RecipeId, at: number): number {
  if (base.tutorial) return TUTORIAL_ITEM_MS
  const c = base.construction
  const level = c && c.building === id && c.endsAt <= at ? c.level : b.level
  return Math.round(RECIPES[recipe].ms / levelDef(id, level).speed)
}

/** Досчитывает очереди и стройку до now. Повторный вызов с тем же now ничего не меняет. */
export function advance(base: Base, now: number): void {
  for (const [id, b] of buildingList(base)) {
    while (b.headEndsAt !== null && b.headEndsAt <= now) {
      const done = b.queue.shift()!
      b.ready[done] = (b.ready[done] ?? 0) + 1
      const at: number = b.headEndsAt
      b.headEndsAt = b.queue.length > 0 ? at + itemMs(base, id, b, b.queue[0], at) : null
    }
  }
  // стройка — после очередей: itemMs сам видит уровень, который появился посреди шага
  const c = base.construction
  if (c && c.endsAt <= now) {
    finish(base, c.building, c.level)
    base.construction = null
  }
}

function finish(base: Base, id: BuildingId, level: number): void {
  const b = base.buildings[id]
  if (b) b.level = level
  else base.buildings[id] = { level, queue: [], headEndsAt: null, ready: {} }
}

/** Конец обучения: вещь в работе доделывается быстро, следующие — с обычным временем. */
export function endTutorial(base: Base, now: number): void {
  advance(base, now)
  base.tutorial = false
}

export type EnqueueResult = { ok: true } | { ok: false; reason: 'not_built' | 'no_master' | 'no_charge' | 'low_level' | 'queue_full' | 'no_resources' }

/** Можно ли поставить count вещей в очередь — без списания. Для окна: та же причина, что даст enqueue. */
export function canEnqueue(base: Base, storage: Storage, recipe: RecipeId, count: number, now: number): EnqueueResult {
  if (!Number.isInteger(count) || count < 1) throw new RangeError(`Количество должно быть целым и больше нуля: ${count}`)
  advance(base, now)
  const r: RecipeDef = RECIPES[recipe]
  const b = base.buildings[r.building]
  if (!b) return { ok: false, reason: 'not_built' }
  const shop = WORKSHOPS.has(r.building)
  const level = shop ? base.masters?.[r.building] : b.level
  if (!level) return { ok: false, reason: 'no_master' }
  if (shop && base.dry?.[r.building]) return { ok: false, reason: 'no_charge' }
  if (level < (r.level ?? 1)) return { ok: false, reason: 'low_level' }
  if (b.queue.length + count > (shop ? MASTER_QUEUE : levelDef(r.building, b.level).queue)) return { ok: false, reason: 'queue_full' }
  if (!storage.hasAll(times(r.cost, count)) || !anyOf(storage, r, count)) return { ok: false, reason: 'no_resources' }
  return { ok: true }
}

/** Ставит count вещей в очередь нужной постройки — все или ни одной. Сырьё списывается сразу. */
export function enqueue(base: Base, storage: Storage, recipe: RecipeId, count: number, now: number): EnqueueResult {
  const check = canEnqueue(base, storage, recipe, count, now)
  if (!check.ok) return check
  const r: RecipeDef = RECIPES[recipe]
  const b = base.buildings[r.building]!
  storage.take(times(r.cost, count))
  storage.take(anyOf(storage, r, count)!)
  for (let i = 0; i < count; i++) b.queue.push(recipe)
  b.headEndsAt ??= now + itemMs(base, r.building, b, b.queue[0], now)
  return { ok: true }
}

/** Что списать за costAny: добирает нужное число любыми вещами с таким началом ключа; null — не хватает. */
function anyOf(storage: Storage, r: RecipeDef, count: number): Yield | null {
  const out: Yield = {}
  for (const [prefix, n] of Object.entries(r.costAny ?? {})) {
    let left = n * count
    for (const id of Object.keys(RESOURCES) as ResourceId[]) {
      if (!left || !id.startsWith(prefix)) continue
      const k = Math.min(left, storage.count(id))
      if (k) out[id] = k
      left -= k
    }
    if (left) return null
  }
  return out
}

function times(cost: Yield, count: number): Yield {
  const out: Yield = {}
  for (const [id, n] of entries(cost)) out[id] = n * count
  return out
}

/** Сколько мест в очереди у постройки сейчас; 0 — не построена или ничего не делает. */
export function queueSize(base: Base, id: BuildingId): number {
  const b = base.buildings[id]
  return b ? levelDef(id, b.level).queue : 0
}

export interface Slot {
  recipe: RecipeId
  startsAt: number
  endsAt: number
}

/** Очередь по времени: когда начнётся и кончится каждая вещь. Ничего не меняет, кроме досчёта до now. */
export function schedule(base: Base, id: BuildingId, now: number): Slot[] {
  advance(base, now)
  const b = base.buildings[id]
  if (!b || b.headEndsAt === null) return []
  const out: Slot[] = []
  let end = b.headEndsAt
  b.queue.forEach((recipe, i) => {
    if (i > 0) end += itemMs(base, id, b, recipe, end)
    out.push({ recipe, startsAt: 0, endsAt: end })
  })
  // первая: длительность по скорости сейчас (улучшение посреди вещи сдвигает только полосу, не время конца)
  out[0].startsAt = Math.min(now, out[0].endsAt - itemMs(base, id, b, out[0].recipe, now))
  for (let i = 1; i < out.length; i++) out[i].startsAt = out[i - 1].endsAt
  return out
}

/** Забирает всё готовое: ресурсы — на склад, инструменты — герою. Возвращает, сколько чего забрано. */
export function collect(base: Base, storage: Storage, id: BuildingId, now: number): Building['ready'] {
  advance(base, now)
  const b = base.buildings[id]
  if (!b) return {}
  const taken = b.ready
  b.ready = {}
  for (const [recipe, n] of Object.entries(taken) as [RecipeId, number][]) {
    const { gives }: RecipeDef = RECIPES[recipe]
    for (let i = 0; i < n; i++) {
      if ('tool' in gives) base.tools.push(makeTool(gives.tool))
      else storage.addAll(gives.items)
    }
  }
  return taken
}

export type BuildResult =
  | { ok: true; endsAt: number }
  | { ok: false; reason: 'max_level' | 'after_tutorial' | 'requires' | 'builder_busy' | 'no_resources' }

export type BuildCheck = { ok: true; level: number; def: LevelDef } | Extract<BuildResult, { ok: false }>

/** Можно ли строить или улучшать — без списания. Цену и время следующего уровня даёт def. */
export function canBuild(base: Base, storage: Storage, id: BuildingId, now: number): BuildCheck {
  advance(base, now)
  const level = (base.buildings[id]?.level ?? 0) + 1
  if (base.construction) return { ok: false, reason: 'builder_busy' }
  const d: LevelDef | undefined = levelDef(id, level)
  if (!d) return { ok: false, reason: 'max_level' }
  if (base.tutorial && !d.tutorial) return { ok: false, reason: 'after_tutorial' }
  if (d.requires && (base.buildings[d.requires.building]?.level ?? 0) < d.requires.level) return { ok: false, reason: 'requires' }
  if (!storage.hasAll(d.cost)) return { ok: false, reason: 'no_resources' }
  return { ok: true, level, def: d }
}

/** Строит постройку или улучшает её на один уровень. Во время улучшения она работает на старом уровне. */
export function build(base: Base, storage: Storage, id: BuildingId, now: number): BuildResult {
  const check = canBuild(base, storage, id, now)
  if (!check.ok) return check
  const { level, def: d } = check
  storage.take(d.cost)
  if (base.tutorial) {
    finish(base, id, level)
    return { ok: true, endsAt: now }
  }
  base.construction = { building: id, level, startedAt: now, endsAt: now + d.ms }
  return { ok: true, endsAt: now + d.ms }
}

export interface BuildingStatus {
  /** absent — нет, building — строится впервые, working — работает, ready — всё готово, waiting — очередь пуста. */
  phase: 'absent' | 'building' | 'working' | 'ready' | 'waiting'
  /** Идёт улучшение: леса стоят, но постройка работает. */
  upgrading: boolean
  /** Есть что забрать — бывает и во время работы. */
  hasReady: boolean
}

export function status(base: Base, id: BuildingId, now: number): BuildingStatus {
  advance(base, now)
  const b = base.buildings[id]
  const inWork = base.construction?.building === id
  if (!b) return { phase: inWork ? 'building' : 'absent', upgrading: false, hasReady: false }
  const hasReady = Object.keys(b.ready).length > 0
  return { phase: b.queue.length > 0 ? 'working' : hasReady ? 'ready' : 'waiting', upgrading: inWork, hasReady }
}
