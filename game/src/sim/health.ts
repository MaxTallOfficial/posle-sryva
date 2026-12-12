// Здоровье героя на вылазке (design/Вылазки и бой.md §3 «Эффекты здоровья», §15; лечение — Схема крафтов §12).
// Чистое состояние без графики: отрисовка читает только screenHealth.

import type { UseDef } from './registry.ts'
import { RESOURCES } from './content.ts'

export const MAX_HP = 100
/** Кровотечение: урон в секунду и длительность; повторный удар продлевает заново, не складывается. */
export const BLEED_DPS = 1
export const BLEED_SEC = 10
export const MAX_FOOD = 100
/** Сытость тратится только в вылазке: единица за столько секунд; на нуле здоровье убывает. */
export const FOOD_SEC = 12
export const STARVE_DPS = 1
/** бодрящий состав: расход сытости ×0,7 */
export const HUNGER_SLOW = 0.7

export interface Health {
  hp: number
  /** сколько секунд ещё идёт кровь */
  bleedLeft: number
  /** сколько секунд ещё действует отравление (герой идёт медленнее) */
  poisonLeft: number
  /** лечение в ходу: сколько секунд осталось и сколько здоровья в секунду */
  heals: { left: number; rate: number }[]
  food: number
  /** баффы: сколько секунд осталось */
  buffs: Partial<Record<NonNullable<UseDef['buff']>, number>>
}

export const makeHealth = (): Health => ({ hp: MAX_HP, bleedLeft: 0, poisonLeft: 0, heals: [], food: MAX_FOOD, buffs: {} })

export function hurt(h: Health, damage: number, bleeds = false): void {
  h.hp = Math.max(0, h.hp - damage)
  if (bleeds && h.hp > 0) h.bleedLeft = BLEED_SEC
}

/** Отравление облаком: не складывается, держится заново. */
export const poison = (h: Health, sec: number): void => { h.poisonLeft = Math.max(h.poisonLeft, sec) }
export const POISON_SLOW = 1.5
/** Множитель скорости героя от отравления. */
export const poisonSpeed = (h: Health): number => (h.poisonLeft > 0 ? 1 / POISON_SLOW : 1)

/** Бинт и аптечка: числа — в содержимом (resources.json, use). */
export const heal = (h: Health, kind: 'bandage' | 'medkit'): void => applyUse(h, RESOURCES[kind === 'bandage' ? 'med_bandage' : 'med_kit'].use!)

/** Изменит ли что-нибудь: сытым и здоровым незачем есть и перевязываться. */
export const canUse = (h: Health, u: UseDef): boolean =>
  h.hp > 0 && (!!u.buff || (!!u.food && h.food < MAX_FOOD) || (!!u.hp && h.hp < MAX_HP) || (!!u.stops && h.bleedLeft > 0))

/** Сытость — сразу, здоровье — равномерно за sec, бафф — заново на весь срок. */
export function applyUse(h: Health, u: UseDef): void {
  if (h.hp <= 0) return
  if (u.stops) h.bleedLeft = 0
  if (u.food) h.food = Math.min(MAX_FOOD, h.food + u.food)
  if (u.hp) h.heals.push({ left: u.sec!, rate: u.hp / u.sec! })
  if (u.buff) h.buffs[u.buff] = u.dur ?? 0
}

export function tickHealth(h: Health, dt: number): void {
  if (h.hp <= 0) {
    h.bleedLeft = 0
    h.poisonLeft = 0
    h.heals = []
    return
  }
  h.poisonLeft = Math.max(0, h.poisonLeft - dt)
  const bleed = Math.min(dt, h.bleedLeft)
  h.bleedLeft -= bleed
  let gain = -bleed * BLEED_DPS
  const rate = (h.buffs.hunger_slow ? HUNGER_SLOW : 1) / FOOD_SEC
  const fed = Math.min(dt, h.food / rate)
  h.food = Math.max(0, h.food - fed * rate)
  gain -= (dt - fed) * STARVE_DPS
  for (const [id, left] of Object.entries(h.buffs) as [keyof Health['buffs'], number][]) {
    if (left > dt) h.buffs[id] = left - dt
    else delete h.buffs[id]
  }
  for (const x of h.heals) {
    const t = Math.min(dt, x.left)
    x.left -= t
    gain += t * x.rate
  }
  h.heals = h.heals.filter((x) => x.left > 0)
  h.hp = Math.max(0, Math.min(MAX_HP, h.hp + gain))
}

/** Что показывать на экране: насыщенность мира = доля здоровья, красные края — пока идёт кровь. */
export function screenHealth(h: Health): { saturation: number; bleeding: boolean } {
  return { saturation: h.hp / MAX_HP, bleeding: h.bleedLeft > 0 }
}
