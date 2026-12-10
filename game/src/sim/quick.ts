// Быстрые слоты (ТЗ «Бой и эффекты», 4): четыре места под лечение, еду, бусты и метательное.
// Слот помнит вид вещи; сколько её осталось, берётся со склада. Само применение — в бою, когда он появится.
import { RESOURCES, type ResourceId } from './content.ts'
import type { Shelter } from './save.ts'

export const QUICK_SLOTS = 4

/** Что кладётся в слот: лечение, еда, бусты, метательное. Вид — по приставке ключа (у вещей модов — после «мод:»). */
export type QuickKind = 'heal' | 'food' | 'boost' | 'throw'

export function quickKind(id: ResourceId): QuickKind | null {
  const k = id.includes(':') ? id.slice(id.indexOf(':') + 1) : id
  // Каталог: med_stim, med_tonic, med_antistatic, med_antidote, med_burn_salve — бусты и противоядия, остальная медицина лечит
  if (/^med_(stim|tonic|antistatic|antidote|burn_salve)/.test(k)) return 'boost'
  if (/^(med_|herb_chamomile)/.test(k)) return 'heal'
  if (/^food_/.test(k)) return 'food'
  if (/^thr_/.test(k)) return 'throw'
  return null
}

export type Quick = (ResourceId | null)[]

export const makeQuick = (): Quick => Array<ResourceId | null>(QUICK_SLOTS).fill(null)

export type QuickResult = { ok: true } | { ok: false; reason: 'bad_slot' | 'not_quick' | 'none_in_storage' }

/** Положить вещь в слот (item = null — очистить). Вещь одна на все слоты: повтор переезжает, а не дублируется. */
export function setQuick(s: Shelter, slot: number, item: ResourceId | null): QuickResult {
  if (!Number.isInteger(slot) || slot < 0 || slot >= QUICK_SLOTS) return { ok: false, reason: 'bad_slot' }
  if (item === null) {
    s.quick[slot] = null
    return { ok: true }
  }
  if (!Object.hasOwn(RESOURCES, item) || quickKind(item) === null) return { ok: false, reason: 'not_quick' }
  if (!s.storage.has(item, 1)) return { ok: false, reason: 'none_in_storage' }
  const was = s.quick.indexOf(item)
  if (was >= 0) s.quick[was] = s.quick[slot]
  s.quick[slot] = item
  return { ok: true }
}

/** Что показывает слот: вещь и сколько её на складе (0 — слот приглушён). */
export function quickView(s: Shelter): { item: ResourceId | null; count: number }[] {
  return s.quick.map((item) => ({ item, count: item ? s.storage.count(item) : 0 }))
}
