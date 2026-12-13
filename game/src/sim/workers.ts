// Работники (ТЗ этапа 2, раздел 3): сборка на станке, заряд, добыча по прошедшему времени, места.
// Мастерские (кузница, медпункт) без мастера рецептов не берут; заряд мастеру не нужен.
import type { Bed } from './beds.ts'
import data from '../../content/core/workers.json' with { type: 'json' }
import type { Shelter } from './save.ts'
import type { ResourceId, Yield } from './data.ts'
import { CROPS, MAP_POINTS, NODES, PLOTS, type BuildingId } from './content.ts'
import { JUNK_EXTRA, JUNK_HALF, JUNK_SLOTS, junkNear } from './junkyard.ts'
import { isOpenAt, isPlotOpen, spotAt, type PlotId } from './plots.ts'

export type WorkerRole = keyof typeof data
export interface WorkerDef {
  name: string
  rig: number
  sec: number
  cost: Yield
  /** добытчик: что носит, штука за ходку длиной trip секунд */
  gathers?: ResourceId
  trip?: number
  extra?: Partial<Record<ResourceId, number>>
  /** мастер: в какой постройке стоит */
  workshop?: BuildingId
}
export const WORKERS = data as unknown as Record<WorkerRole, WorkerDef>

export interface Cell { i: number; j: number }
export interface Worker {
  id: string
  role: WorkerRole
  level: number
  at: 'reserve' | Cell | { workshop: BuildingId } | { loc: 'junkyard'; x: number; z: number }
  /** множитель длины ходки от дальности до ресурса: 1…2 */
  k: number
  chargeUntil: number
  /** мастер: сколько миллисекунд работы осталось; тратится только на очередь его мастерской */
  charge?: number
  /** с какого времени считается текущая ходка */
  since: number
  pile: Yield
}
export interface Assembly { role: WorkerRole; endsAt: number }

export const RING = 12
/** ближе стольких метров до ресурса ходка самая короткая */
export const NEAR = 4
export const CHARGE_MS = 24 * 3600_000
export const SLOT_PRICES = [5000, 15000, 45000]

export const isPosted = (w: Worker): w is Worker & { at: Cell } => typeof w.at === 'object' && 'i' in w.at
export const onJunk = (w: Worker): w is Worker & { at: { loc: 'junkyard'; x: number; z: number } } => typeof w.at === 'object' && 'loc' in w.at
/** работника Свалки обслуживают только лично, в мирной поездке */
const away = (s: Shelter, w: Worker): boolean => onJunk(w) && !s.sortie?.peace
export const workerSlots = (s: Shelter): number => Math.min(12, 6 + Object.keys(PLOTS).filter((p) => !PLOTS[p as PlotId].start && isPlotOpen(s, p as PlotId)).length) + s.slotsBought

/** Сколько метров от клетки до ближайшей открытой точки ресурса; Infinity — нет. */
export function reach(s: Shelter, role: WorkerRole, cell: Cell): number {
  const need = WORKERS[role].gathers
  const at = spotAt(cell)
  let best = Infinity
  for (const p of MAP_POINTS) {
    if (!need || !(need in NODES[p.def].yield) || !isOpenAt(s, p.at)) continue
    best = Math.min(best, Math.hypot(p.at[0] - at[0], p.at[1] - at[1]))
  }
  return best
}

/** Досчитать кучку добытчика: пока заряд не кончился, штука за ходку. */
export function accrue(w: Worker, now: number, random: () => number): void {
  const def = WORKERS[w.role]
  if (!isPosted(w) || !def.gathers) return
  const trip = def.trip! * 1000 * w.k
  const trips = Math.floor((Math.min(now, w.chargeUntil) - w.since) / trip)
  if (trips <= 0) return
  w.since += trips * trip
  w.pile[def.gathers] = (w.pile[def.gathers] ?? 0) + trips
  for (const [id, chance] of Object.entries(def.extra ?? {}) as [ResourceId, number][])
    for (let i = 0; i < trips; i++) if (random() < chance) w.pile[id] = (w.pile[id] ?? 0) + 1
}

const ratio = (d: number): number => (d <= NEAR ? 1 : 1 + (d - NEAR) / (RING - NEAR))

/** То же на Свалке: штуки берутся из запаса ближних узлов; кончились — работник стоит. */
function accrueJunk(s: Shelter, w: Worker, now: number, random: () => number): void {
  const def = WORKERS[w.role]
  if (!onJunk(w) || !def.gathers) return
  const trip = def.trip! * 1000 * w.k
  const trips = Math.floor((Math.min(now, w.chargeUntil) - w.since) / trip)
  if (trips <= 0) return
  w.since += trips * trip
  let got = 0
  for (const { node } of junkNear(s, def.gathers, w.at, RING)) {
    const n = Math.min(trips - got, node.stock - (s.junk[node.id] ?? 0))
    s.junk[node.id] = (s.junk[node.id] ?? 0) + n
    got += n
    if (got === trips) break
  }
  if (!got) return
  w.pile[def.gathers] = (w.pile[def.gathers] ?? 0) + got
  for (const [id, chance] of Object.entries({ ...def.extra, ...JUNK_EXTRA[w.role] }) as [ResourceId, number][])
    for (let i = 0; i < got; i++) if (random() < chance) w.pile[id] = (w.pile[id] ?? 0) + 1
}

const settle = (s: Shelter, w: Worker, now: number, random: () => number): void =>
  onJunk(w) ? accrueJunk(s, w, now, random) : accrue(w, now, random)

export type WorkerResult =
  | { ok: true }
  | { ok: false; reason: 'no_rig' | 'low_rig' | 'no_workshop' | 'busy' | 'not_ready' | 'no_resources' | 'no_worker' | 'no_slots' | 'role_limit' | 'has_master' | 'too_far' | 'no_credits' | 'not_there' }

const no = (reason: Exclude<WorkerResult, { ok: true }>['reason']): WorkerResult => ({ ok: false, reason })

/** Мастер этой роли уже собран: второй не нужен, место освобождает разбор. */
export const hasMaster = (s: Shelter, role: WorkerRole): boolean => !!WORKERS[role].workshop && s.staff.some((w) => w.role === role)

export function assemble(s: Shelter, role: WorkerRole, now: number): WorkerResult {
  const def = WORKERS[role]
  const rig = s.base.buildings.assembly_rig?.level ?? 0
  if (!rig) return no('no_rig')
  if (rig < def.rig) return no('low_rig')
  if (def.workshop && !s.base.buildings[def.workshop]) return no('no_workshop')
  if (hasMaster(s, role)) return no('has_master') // мастер один на мастерскую
  if (s.assembly) return no('busy')
  if (!s.storage.hasAll(def.cost)) return no('no_resources')
  s.storage.take(def.cost)
  s.assembly = { role, endsAt: now + def.sec * 1000 }
  return { ok: true }
}

export function takeAssembled(s: Shelter, now: number): WorkerResult {
  if (!s.assembly || s.assembly.endsAt > now) return no('not_ready')
  let n = 1
  while (s.staff.some((w) => w.id === 'w' + n)) n++
  s.staff.push({ id: 'w' + n, role: s.assembly.role, level: 1, at: 'reserve', k: 1, chargeUntil: 0, since: now, pile: {} })
  s.assembly = null
  return { ok: true }
}

/** сколько грядок ведёт один огородник */
export const TEND_BEDS = 4
/** не больше стольких работников одной роли на точках */
export const PER_ROLE = 2

/** Грядки в кольце огородника, ближние первыми. */
export function bedsNear(s: Shelter, cell: Cell): string[] {
  const at = spotAt(cell)
  return [...s.beds.keys()]
    .flatMap((id) => {
      const place = s.places.get('bed.' + id)
      if (!place) return []
      const p = spotAt(place)
      const d = Math.hypot(p[0] - at[0], p[1] - at[1])
      return d <= RING ? [{ id, d }] : []
    })
    .sort((a, b) => a.d - b.d || a.id.localeCompare(b.id))
    .map((x) => x.id)
}

/**
 * Огородник ведёт до 4 ближних грядок, пока заряжен: созревшее — в кучку, на то же место те же семена.
 * Досчитывается по прошедшему времени: созревания идут по очереди, чтобы семена делились поровну.
 */
export function tendBeds(s: Shelter, now: number): void {
  for (const w of s.staff) {
    if (w.role !== 'worker_gardener' || !isPosted(w)) continue
    const end = Math.min(now, w.chargeUntil)
    if (end < w.since) continue
    const beds = bedsNear(s, w.at).slice(0, TEND_BEDS).map((id) => s.beds.get(id)!)
    const sow = (bed: Bed, at: number) => {
      if (!bed.last || !s.storage.take({ [CROPS[bed.last].seed]: 1 })) return
      bed.crop = bed.last
      bed.readyAt = at + CROPS[bed.last].ms
    }
    for (;;) {
      const bed = beds.filter((b) => b.crop && b.readyAt <= end).sort((a, b) => a.readyAt - b.readyAt)[0]
      if (!bed) break
      const at = Math.max(bed.readyAt, w.since)
      for (const [id, n] of Object.entries(CROPS[bed.crop!].yield) as [ResourceId, number][]) w.pile[id] = (w.pile[id] ?? 0) + n
      bed.last = bed.crop!
      bed.crop = null
      bed.readyAt = 0
      sow(bed, at)
    }
    if (now <= w.chargeUntil) for (const bed of beds) if (!bed.crop) sow(bed, now)
    w.since = end
  }
}

/** Пора ли досчитать огород: у заряженного огородника созрела грядка (чтобы сцена не ждала действий игрока). */
export function gardenerDue(s: Shelter, now: number): boolean {
  return s.staff.some((w) => w.role === 'worker_gardener' && isPosted(w) && bedsNear(s, w.at).slice(0, TEND_BEDS).some((id) => {
    const bed = s.beds.get(id)!
    return !!bed.crop && bed.readyAt <= Math.min(now, w.chargeUntil)
  }))
}

/** Мастера расставлять не нужно: свободная своя мастерская занимается сама, иначе он ждёт в резерве. */
export function settleMasters(s: Shelter): void {
  delete s.base.masters
  delete s.base.dry
  for (const w of s.staff) {
    const shop = WORKERS[w.role].workshop
    if (!shop || !s.base.buildings[shop]) continue
    if (w.at === 'reserve' && !s.staff.some((x) => typeof x.at === 'object' && 'workshop' in x.at && x.at.workshop === shop)) w.at = { workshop: shop }
    if (w.at !== 'reserve') {
      ;(s.base.masters ??= {})[shop] = w.level
      if (!w.charge) (s.base.dry ??= {})[shop] = true
    }
  }
}

/** Мастер мастерской тратит заряд на поставленное в очередь. */
export function spendMaster(s: Shelter, shop: BuildingId, ms: number): void {
  const w = s.staff.find((x) => typeof x.at === 'object' && 'workshop' in x.at && x.at.workshop === shop)
  if (w?.charge) w.charge = Math.max(0, w.charge - ms)
}

const find = (s: Shelter, id: string) => s.staff.find((w) => w.id === id)

/** Поставить добытчика на точку дома. */
export function postWorker(s: Shelter, id: string, place: Cell & { rot?: number }, now: number, random: () => number): WorkerResult {
  const w = find(s, id)
  if (!w || WORKERS[w.role].workshop) return no('no_worker')
  if (away(s, w)) return no('not_there')
  const others = s.staff.filter((x) => x !== w && isPosted(x))
  if (!isPosted(w) && others.length >= workerSlots(s)) return no('no_slots')
  if (others.filter((x) => x.role === w.role).length >= PER_ROLE) return no('role_limit')
  const d = WORKERS[w.role].gathers ? reach(s, w.role, place) : w.role === 'worker_gardener' && !bedsNear(s, place).length ? Infinity : 0
  if (d > RING) return no('too_far')
  settle(s, w, now, random)
  w.at = { i: place.i, j: place.j, ...(place.rot ? { rot: place.rot } : {}) }
  w.k = ratio(d)
  w.since = now
  return { ok: true }
}

/** Поставить добытчика на зачищенной Свалке; только стоя на ней. */
export function postJunk(s: Shelter, id: string, x: number, z: number, now: number, random: () => number): WorkerResult {
  const w = find(s, id)
  if (!w || WORKERS[w.role].workshop) return no('no_worker')
  if (!s.sortie?.peace) return no('not_there')
  const others = s.staff.filter((o) => o !== w && onJunk(o))
  if (!onJunk(w) && others.length >= JUNK_SLOTS) return no('no_slots')
  if (others.filter((o) => o.role === w.role).length >= PER_ROLE) return no('role_limit')
  const res = WORKERS[w.role].gathers
  const near = res && Math.abs(x) <= JUNK_HALF && Math.abs(z) <= JUNK_HALF ? junkNear(s, res, { x, z }, RING)[0] : undefined
  if (!near) return no('too_far')
  settle(s, w, now, random)
  w.at = { loc: 'junkyard', x, z }
  w.k = ratio(near.d)
  w.since = now
  return { ok: true }
}

/** Забрать кучку; вернуть, что легло на склад. */
export function collectWorker(s: Shelter, id: string, now: number, random: () => number): Yield {
  const w = find(s, id)
  if (!w || away(s, w)) return {}
  settle(s, w, now, random)
  const taken = w.pile
  w.pile = {}
  s.storage.addAll(taken)
  return taken
}

/** Батарея: сутки работы, заодно забирает кучку. */
export function chargeWorker(s: Shelter, id: string, now: number, random: () => number): WorkerResult & { taken?: Yield } {
  const w = find(s, id)
  if (!w) return no('no_worker')
  if (away(s, w)) return no('not_there')
  if (!s.storage.has('bat_lead', 1)) return no('no_resources')
  const taken = collectWorker(s, id, now, random)
  s.storage.take({ bat_lead: 1 })
  if (WORKERS[w.role].workshop) w.charge = (w.charge ?? 0) + CHARGE_MS
  // простоял без заряда — ходка начинается заново
  if (w.chargeUntil < now) w.since = now
  w.chargeUntil = Math.max(now, w.chargeUntil) + CHARGE_MS
  return { ok: true, taken }
}

/** Разбор: половина каждой детали (не меньше одной); ядро и материалы не возвращаются. */
export function scrapWorker(s: Shelter, id: string, now: number, random: () => number): WorkerResult {
  const at = find(s, id)
  if (!at) return no('no_worker')
  if (away(s, at)) return no('not_there')
  collectWorker(s, id, now, random)
  const w = find(s, id)!
  for (const [item, n] of Object.entries(WORKERS[w.role].cost) as [ResourceId, number][])
    if (item.startsWith('part_')) s.storage.add(item, Math.max(1, Math.floor(n / 2)))
  s.staff.splice(s.staff.indexOf(w), 1)
  return { ok: true }
}

export function buySlot(s: Shelter): WorkerResult {
  const price = SLOT_PRICES[s.slotsBought]
  if (price === undefined) return no('no_slots')
  if (s.credits < price) return no('no_credits')
  s.credits -= price
  s.slotsBought++
  return { ok: true }
}
