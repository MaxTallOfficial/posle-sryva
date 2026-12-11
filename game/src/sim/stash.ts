// Ящик-хранилище (stash_box): отложить вещи отдельно от склада (q-027/q-031).
// Вместимость — ячейками: одна вещь снаряжения = одна ячейка, стопка ресурса = одна ячейка.
import type { Shelter } from './save.ts'
import type { ResourceId } from './data.ts'
import { RESOURCES } from './content.ts'
import { gearKind, haveGear, takeGear, putGear } from './wardrobe.ts'

/** Ячеек по уровню ящика (0 — не построен). Константа по уровню: если решат считать объёмом, меняется только cellsOf. */
export const STASH_CELLS = [0, 20, 30, 40] as const

export const stashLevel = (s: Shelter): number => s.base.buildings.stash_box?.level ?? 0
export const stashCapacity = (level: number): number => STASH_CELLS[Math.min(Math.max(level, 0), STASH_CELLS.length - 1)]

/** Сколько ячеек занимает n штук вещи: снаряжение — по ячейке на штуку, остальное — одна на стопку. */
export const cellsOf = (id: string, n: number): number => (n <= 0 ? 0 : gearKind(id) !== null ? n : 1)

export function stashUsed(s: Shelter): number {
  let sum = 0
  for (const [id, n] of Object.entries(s.stash)) sum += cellsOf(id, n)
  return sum
}

export type StashResult = { ok: true } | { ok: false; reason: 'no_stash' | 'bad_item' | 'none' | 'full' }

function have(s: Shelter, id: string): number {
  return gearKind(id) !== null ? haveGear(s, id) : s.storage.count(id as ResourceId)
}

/** Положить n штук со склада (или из гардероба) в ящик. */
export function stashPut(s: Shelter, id: string, n: number): StashResult {
  if (stashLevel(s) < 1) return { ok: false, reason: 'no_stash' }
  if (!Object.hasOwn(RESOURCES, id) || !Number.isInteger(n) || n < 1) return { ok: false, reason: 'bad_item' }
  if (have(s, id) < n) return { ok: false, reason: 'none' }
  const grow = cellsOf(id, (s.stash[id] ?? 0) + n) - cellsOf(id, s.stash[id] ?? 0)
  if (stashUsed(s) + grow > stashCapacity(stashLevel(s))) return { ok: false, reason: 'full' }
  if (gearKind(id) !== null) for (let i = 0; i < n; i++) takeGear(s, id)
  else s.storage.take({ [id]: n } as Partial<Record<ResourceId, number>>)
  s.stash[id] = (s.stash[id] ?? 0) + n
  return { ok: true }
}

/** Забрать n штук обратно: снаряжение — в гардероб (или на склад), остальное — на склад. Склад без предела. */
export function stashTake(s: Shelter, id: string, n: number): StashResult {
  if (stashLevel(s) < 1) return { ok: false, reason: 'no_stash' }
  if (!Number.isInteger(n) || n < 1 || !Object.hasOwn(s.stash, id)) return { ok: false, reason: 'bad_item' }
  if ((s.stash[id] ?? 0) < n) return { ok: false, reason: 'none' }
  if (gearKind(id) !== null) for (let i = 0; i < n; i++) putGear(s, id)
  else s.storage.add(id as ResourceId, n)
  if ((s.stash[id] -= n) === 0) delete s.stash[id]
  return { ok: true }
}
