// В гостях: клады во дворе соседа (Друзья 3–4, «ТЗ — шаг 11 и строитель»).
// Клады копают лопатой: 1 прочность за клад. У каждого гостя свои клады, сбрасываются раз в сутки — в тот же час,
// что цены торговца. В обучении находки заранее известны (поле find у клада), потом — по таблице Друзья 3.
import { isBroken } from './gather.ts'
import { shovelOf } from './beds.ts'
import { NEIGHBORS, RESOURCES, type NeighborId, type ResourceId, type Yield } from './content.ts'
import type { Rng } from './gather.ts'
import type { Shelter } from './save.ts'
import { tradeDay } from './trade.ts'

export interface Visit {
  /** сутки, к которым относятся выкопанные клады */
  day: number
  dug: string[]
}

export type Visits = Partial<Record<NeighborId, Visit>>

const today = (s: Shelter, id: NeighborId, now: number): Visit => {
  const d = tradeDay(now)
  const v = s.visits[id]
  if (v && v.day === d) return v
  return (s.visits[id] = { day: d, dug: [] })
}

/** Клады, которые у соседа сегодня ещё не выкопаны. */
export function cladsLeft(s: Shelter, id: NeighborId, now: number): string[] {
  const n = NEIGHBORS[id]
  if (!n) return []
  const v = s.visits[id]
  const dug = v && v.day === tradeDay(now) ? v.dug : []
  return Object.keys(n.clads).filter((k) => !dug.includes(k))
}

/** Таблица находок обычного визита (Друзья 3; коллекций ещё нет — их доля ушла в материалы). Предложение по числам. */
const MATERIALS: ResourceId[] = ['res_planks', 'res_stone', 'res_wire', 'res_scrap_iron', 'res_sticks']
function rollFind(rng: Rng): { items: Yield; credits: number } {
  const x = rng()
  if (x < 0.4) return { items: {}, credits: 10 + Math.floor(rng() * 21) }
  if (x < 0.85) {
    const id = MATERIALS[Math.floor(rng() * MATERIALS.length)]
    return { items: { [id]: 2 + Math.floor(rng() * 4) }, credits: 0 }
  }
  if (x < 0.95) return { items: { [rng() < 0.5 ? 'seed_potato' : 'seed_carrot']: 2 + Math.floor(rng() * 3) } as Yield, credits: 0 }
  if (x < 0.98 && 'bp_fragment' in RESOURCES) return { items: { bp_fragment: 1 }, credits: 0 }
  return { items: { res_copper: 2 }, credits: 0 }
}

export type CladResult =
  | { ok: true; items: Yield; credits: number; toolBroke: boolean; left: number }
  | { ok: false; reason: 'no_neighbor' | 'no_clad' | 'dug' | 'no_shovel' }

/**
 * Выкопать клад. tutorial — находка из записи клада (в обучении); иначе случайная.
 * Склад и инструменты соседа не трогаются: всё найденное — гостю.
 */
export function digClad(s: Shelter, id: NeighborId, clad: string, now: number, rng: Rng): CladResult {
  const n = NEIGHBORS[id]
  if (!n) return { ok: false, reason: 'no_neighbor' }
  const def = n.clads[clad]
  if (!def) return { ok: false, reason: 'no_clad' }
  const v = today(s, id, now)
  if (v.dug.includes(clad)) return { ok: false, reason: 'dug' }
  const shovel = shovelOf(s.base.tools)
  if (!shovel) return { ok: false, reason: 'no_shovel' }
  shovel.left -= 1
  const toolBroke = isBroken(shovel)
  if (toolBroke) s.base.tools = s.base.tools.filter((t) => t !== shovel)
  const flag = `clad:${id}:${clad}`
  // первый раз клад даёт свою находку из данных (обучение), потом — по таблице
  const first = !s.progress.flags.includes(flag)
  const f = first && def.find ? { items: def.find.items ?? {}, credits: def.find.credits ?? 0 } : rollFind(rng)
  if (first) s.progress.flags.push(flag)
  s.storage.addAll(f.items)
  s.credits += f.credits
  v.dug.push(clad)
  return { ok: true, items: f.items, credits: f.credits, toolBroke, left: cladsLeft(s, id, now).length }
}

/** Сколько кладов у соседа найдено хоть раз — для шага обучения. */
export function cladsEverDug(s: Shelter, id: NeighborId): number {
  return s.progress.flags.filter((f) => f.startsWith(`clad:${id}:`)).length
}
