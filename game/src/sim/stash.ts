// Ящик-хранилище (stash_box): отложить вещи отдельно от склада (q-027/q-031).
// Вместимость — ячейками: стопка любой величины = одна ячейка; снаряжение сюда не кладётся.
import type { Shelter } from './save.ts'
import type { ResourceId } from './data.ts'
import { RESOURCES } from './content.ts'
import { gearKind, putGear } from './wardrobe.ts'

/** Ячеек по уровню ящика (0 — не построен). Константа по уровню. */
export const STASH_CELLS = [0, 20, 30, 40] as const

export const stashLevel = (s: Shelter): number => s.base.buildings.stash_box?.level ?? 0
export const stashCapacity = (level: number): number => STASH_CELLS[Math.min(Math.max(level, 0), STASH_CELLS.length - 1)]

export const stashUsed = (s: Shelter): number => Object.values(s.stash).filter((n) => n > 0).length

export type StashResult = { ok: true } | { ok: false; reason: 'no_stash' | 'bad_item' | 'none' | 'full' }

/** Положить n штук со склада в ящик. Снаряжению место в гардеробе, не здесь (Прикид, 35). */
export function stashPut(s: Shelter, id: string, n: number): StashResult {
  if (stashLevel(s) < 1) return { ok: false, reason: 'no_stash' }
  if (!Object.hasOwn(RESOURCES, id) || gearKind(id) !== null || !Number.isInteger(n) || n < 1) return { ok: false, reason: 'bad_item' }
  if (s.storage.count(id as ResourceId) < n) return { ok: false, reason: 'none' }
  if (!s.stash[id] && stashUsed(s) >= stashCapacity(stashLevel(s))) return { ok: false, reason: 'full' }
  s.storage.take({ [id]: n } as Partial<Record<ResourceId, number>>)
  s.stash[id] = (s.stash[id] ?? 0) + n
  return { ok: true }
}

/** Забрать n штук обратно на склад; он без предела. */
export function stashTake(s: Shelter, id: string, n: number): StashResult {
  if (stashLevel(s) < 1) return { ok: false, reason: 'no_stash' }
  if (!Number.isInteger(n) || n < 1 || !Object.hasOwn(s.stash, id)) return { ok: false, reason: 'bad_item' }
  if ((s.stash[id] ?? 0) < n) return { ok: false, reason: 'none' }
  s.storage.add(id as ResourceId, n)
  if ((s.stash[id] -= n) === 0) delete s.stash[id]
  return { ok: true }
}

/** Старые записи со снаряжением в ящике: оно уезжает в гардероб, а без гардероба — на склад. */
export function unstashGear(s: Shelter): void {
  for (const [id, n] of Object.entries(s.stash)) {
    if (gearKind(id) === null) continue
    for (let i = 0; i < n; i++) putGear(s, id)
    delete s.stash[id]
  }
}
