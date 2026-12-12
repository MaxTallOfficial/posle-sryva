// Что даёт надетое (Схема крафтов 10–12): броня и урон, скорость, ячейки рюкзака. Только числа; сам бой считает позже.
import { slotBroken } from './wear.ts'
import type { GearSlot } from './wardrobe.ts'
import { RESOURCES, type ResourceId } from './content.ts'
import type { GearStats } from './registry.ts'
import type { Shelter } from './save.ts'

export type { GearStats }

export const ARMOR_K = 17

export function gearStats(id: string): GearStats | undefined {
  return Object.hasOwn(RESOURCES, id) ? RESOURCES[id as ResourceId].gear : undefined
}

const worn = (s: Shelter): string[] => Object.values(s.wardrobe.equipped).filter((x): x is string => !!x)
/** Сломанное не защищает (§17). */
const working = (s: Shelter): string[] => Object.entries(s.wardrobe.equipped).filter(([slot, x]) => !!x && !slotBroken(s, slot as GearSlot)).map(([, x]) => x!)

/** Броня героя: сумма по надетому. */
export function armorOf(s: Shelter): number {
  return working(s).reduce((a, id) => a + (gearStats(id)?.armor ?? 0), 0)
}

/** Итоговый урон = урон × 17 / (17 + броня); броня 17 срезает половину. */
export function damageTaken(dmg: number, armor: number): number {
  return (dmg * ARMOR_K) / (ARMOR_K + armor)
}

/** Множитель скорости героя от брони: 1 — обычная, 0,95 — на 5% медленнее. Не ниже половины. */
export function speedFactor(s: Shelter): number {
  return Math.max(0.5, 1 + worn(s).reduce((a, id) => a + (gearStats(id)?.speed ?? 0), 0))
}

/** Ячеек рюкзака сверх базовых — от надетого рюкзака. */
export function packSlots(s: Shelter): number {
  const id = s.wardrobe.equipped.pack
  return id ? (gearStats(id)?.slots ?? 0) : 0
}
