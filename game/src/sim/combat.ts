// Бой с машинами: числа и формулы (design/Вылазки и бой.md §3 «Удар со спины», «Броня машин», §15). Без графики и ИИ.
import { armorOf, damageTaken } from './gear.ts'
import { hurt, type Health } from './health.ts'
import type { GearStats } from './registry.ts'
import type { Shelter } from './save.ts'
import type { Point } from './target.ts'

export type ArmorClass = NonNullable<GearStats['pierce']>
const CLASSES: readonly ArmorClass[] = ['light', 'armored', 'heavy', 'super']

export interface Enemy {
  hp: number
  /** урон по герою за удар (у опрыскивателя — в секунду в облаке) */
  dmg: number
  armor: ArmorClass
  bleeds?: boolean
  /** спереди щит: урон проходит только со спины */
  shield?: boolean
}

/** Первый кусок прототипа (§15). */
export const ENEMIES = {
  mower: { hp: 60, dmg: 12, armor: 'light', bleeds: true },
  sprayer: { hp: 30, dmg: 6, armor: 'light' },
  courier: { hp: 40, dmg: 10, armor: 'light' },
  dog: { hp: 35, dmg: 8, armor: 'light' },
  guard_drone: { hp: 120, dmg: 10, armor: 'light' },
  golem: { hp: 400, dmg: 25, armor: 'light' },
  cleaner: { hp: 900, dmg: 35, armor: 'light' },
  warden: { hp: 1200, dmg: 20, armor: 'light', shield: true },
} as const satisfies Record<string, Enemy>
export type EnemyId = keyof typeof ENEMIES

export const BACK_MULT = 2
export const UNAWARE_MULT = 3
/** «Сзади» — сектор 120° за машиной. */
export const BACK_HALF_DEG = 60
/** По броне выше своего класса оружие бьёт на эту долю урона. */
export const UNDER_PIERCE = 0.1

/** Стоит ли бьющий за спиной машины; facing — куда машина смотрит. */
export function isBehind(machine: Point, facing: Point, from: Point): boolean {
  const x = from.x - machine.x, z = from.z - machine.z
  const len = Math.hypot(x, z) * Math.hypot(facing.x, facing.z)
  if (len === 0) return false
  return -(x * facing.x + z * facing.z) / len >= Math.cos((BACK_HALF_DEG * Math.PI) / 180) - 1e-9
}

/** Урон по машине за одно попадание (у дробовика — за дробину). pierce — класс патронов для огнестрела. */
export function hitDamage(weapon: GearStats, enemy: Enemy, how: { behind?: boolean; unaware?: boolean; pierce?: ArmorClass } = {}): number {
  if (enemy.shield && !how.behind) return 0
  const pierce = how.pierce ?? weapon.pierce ?? 'light'
  const armor = CLASSES.indexOf(enemy.armor) > CLASSES.indexOf(pierce) ? UNDER_PIERCE : 1
  const mult = how.unaware ? UNAWARE_MULT : how.behind ? BACK_MULT : 1
  return (weapon.dmg ?? 0) * mult * armor
}

/** Машина ударила героя: броня снижает урон, косилка пускает кровь. */
export function strikeHero(s: Shelter, h: Health, enemy: Enemy): number {
  const d = damageTaken(enemy.dmg, armorOf(s))
  hurt(h, d, enemy.bleeds ?? false)
  return d
}
