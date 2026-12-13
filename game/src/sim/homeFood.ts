// Голод в убежище (design/ТЗ — голод в убежище.md): мягче, чем в вылазке — здоровье не убывает,
// тратится, только пока игрок у себя и игра на экране (клиент шлёт home_tick).
import { RESOURCES, type ResourceId } from './content.ts'
import type { Shelter } from './save.ts'
import { MAX_FOOD } from './health.ts'

/** секунд на единицу сытости дома */
export const HOME_FOOD_SEC = 60
/** первые 20 минут новой игры голода нет */
const GRACE_SEC = 1200
/** сырое — только дома и только когда готового нет */
const RAW: ResourceId[] = ['crop_potato', 'crop_carrot']
const RAW_FOOD = 6

export function tickHome(s: Shelter, sec: number): void {
  s.played += sec
  if (s.base.tutorial) return
  // льгота: тратится только время после 20 минут
  const spent = Math.min(sec, Math.max(0, s.played - GRACE_SEC))
  s.food = Math.max(0, s.food - spent / HOME_FOOD_SEC)
}

/** «Поесть» дома: самое лёгкое блюдо, которое закрывает нехватку, иначе самое сытное. Боевые блюда (с бонусом) не берёт.
 *  want — игрок выбрал сам: берём именно его, любое блюдо или сырое. */
export function eatHome(s: Shelter, want?: ResourceId): ResourceId | null {
  const need = MAX_FOOD - s.food
  if (need < 1) return null
  if (want) {
    const food = RESOURCES[want].use?.food ?? (RAW.includes(want) ? RAW_FOOD : 0)
    if (!food || s.storage.count(want) < 1) return null
    s.storage.take({ [want]: 1 })
    s.food = Math.min(MAX_FOOD, s.food + food)
    return want
  }
  const dishes = Object.values(RESOURCES)
    .filter((r) => r.use?.food && !r.use.buff && s.storage.count(r.id as ResourceId) > 0)
    .sort((a, b) => a.use!.food! - b.use!.food!)
  const dish = dishes.find((r) => r.use!.food! >= need) ?? dishes.at(-1)
  const id = (dish?.id as ResourceId | undefined) ?? RAW.find((r) => s.storage.count(r) > 0)
  if (!id) return null
  s.storage.take({ [id]: 1 })
  s.food = Math.min(MAX_FOOD, s.food + (dish ? dish.use!.food! : RAW_FOOD))
  return id
}

/** Во сколько раз дольше идёт добыча и копка руками при такой сытости. */
export function workPace(food: number): number {
  return food >= 70 ? 0.85 : food < 30 ? 1.5 : 1
}

/** С какой сытостью выходят на вылазку и возвращаются домой: не ниже 30. */
export const carriedFood = (food: number): number => Math.min(MAX_FOOD, Math.max(30, food))
