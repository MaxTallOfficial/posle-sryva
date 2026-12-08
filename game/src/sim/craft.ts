// Очереди станков и стройка. Время (now, мс) всегда приходит снаружи: состояние досчитывается
// до now по отметкам времени, поэтому всё идёт и без игрока, а размер шага не влияет на итог.
import { BUILDINGS, RECIPES, TUTORIAL_ITEM_MS, type BuildingId, type LevelDef, type RecipeDef, type RecipeId } from './craftData.ts'
import type { Yield } from './data.ts'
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
}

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

export type EnqueueResult = { ok: true } | { ok: false; reason: 'not_built' | 'queue_full' | 'no_resources' }

/** Ставит count вещей в очередь нужной постройки — все или ни одной. Сырьё списывается сразу. */
export function enqueue(base: Base, storage: Storage, recipe: RecipeId, count: number, now: number): EnqueueResult {
  if (!Number.isInteger(count) || count < 1) throw new RangeError(`Количество должно быть целым и больше нуля: ${count}`)
  advance(base, now)
  const r: RecipeDef = RECIPES[recipe]
  const b = base.buildings[r.building]
  if (!b) return { ok: false, reason: 'not_built' }
  if (b.queue.length + count > levelDef(r.building, b.level).queue) return { ok: false, reason: 'queue_full' }
  const cost: Yield = {}
  for (const [id, n] of entries(r.cost)) cost[id] = n * count
  if (!storage.take(cost)) return { ok: false, reason: 'no_resources' }
  for (let i = 0; i < count; i++) b.queue.push(recipe)
  b.headEndsAt ??= now + itemMs(base, r.building, b, b.queue[0], now)
  return { ok: true }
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

/** Строит постройку или улучшает её на один уровень. Во время улучшения она работает на старом уровне. */
export function build(base: Base, storage: Storage, id: BuildingId, now: number): BuildResult {
  advance(base, now)
  if (base.construction) return { ok: false, reason: 'builder_busy' }
  const level = (base.buildings[id]?.level ?? 0) + 1
  const d: LevelDef | undefined = levelDef(id, level)
  if (!d) return { ok: false, reason: 'max_level' }
  if (base.tutorial && !d.tutorial) return { ok: false, reason: 'after_tutorial' }
  if (d.requires && (base.buildings[d.requires.building]?.level ?? 0) < d.requires.level) return { ok: false, reason: 'requires' }
  if (!storage.take(d.cost)) return { ok: false, reason: 'no_resources' }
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
