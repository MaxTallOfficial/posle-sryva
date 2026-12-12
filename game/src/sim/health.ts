// Здоровье героя на вылазке (design/Вылазки и бой.md §3 «Эффекты здоровья», §15; лечение — Схема крафтов §12).
// Чистое состояние без графики: отрисовка читает только screenHealth.

export const MAX_HP = 100
/** Кровотечение: урон в секунду и длительность; повторный удар продлевает заново, не складывается. */
export const BLEED_DPS = 1
export const BLEED_SEC = 10
export const HEALS = {
  bandage: { hp: 10, sec: 5, stopsBleed: true },
  medkit: { hp: 50, sec: 3, stopsBleed: false },
} as const

export interface Health {
  hp: number
  /** сколько секунд ещё идёт кровь */
  bleedLeft: number
  /** сколько секунд ещё действует отравление (герой идёт медленнее) */
  poisonLeft: number
  /** лечение в ходу: сколько секунд осталось и сколько здоровья в секунду */
  heals: { left: number; rate: number }[]
}

export const makeHealth = (): Health => ({ hp: MAX_HP, bleedLeft: 0, poisonLeft: 0, heals: [] })

export function hurt(h: Health, damage: number, bleeds = false): void {
  h.hp = Math.max(0, h.hp - damage)
  if (bleeds && h.hp > 0) h.bleedLeft = BLEED_SEC
}

/** Отравление облаком: не складывается, держится заново. */
export const poison = (h: Health, sec: number): void => { h.poisonLeft = Math.max(h.poisonLeft, sec) }
export const POISON_SLOW = 1.5
/** Множитель скорости героя от отравления. */
export const poisonSpeed = (h: Health): number => (h.poisonLeft > 0 ? 1 / POISON_SLOW : 1)

export function heal(h: Health, kind: keyof typeof HEALS): void {
  const k = HEALS[kind]
  if (h.hp <= 0) return
  if (k.stopsBleed) h.bleedLeft = 0
  h.heals.push({ left: k.sec, rate: k.hp / k.sec })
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
