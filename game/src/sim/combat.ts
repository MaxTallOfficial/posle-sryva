// Бой с машинами: числа и формулы (design/Вылазки и бой.md §3 «Удар со спины», «Броня машин», §15). Без графики и ИИ.
import enemies from '../../content/core/enemies.json' with { type: 'json' }
import { armorOf, damageTaken } from './gear.ts'
import { wearArmor } from './wear.ts'
import { hurt, type Health } from './health.ts'
import type { GearStats } from './registry.ts'
import type { Shelter } from './save.ts'
import type { Point } from './target.ts'

export type ArmorClass = NonNullable<GearStats['pierce']>
const CLASSES: readonly ArmorClass[] = ['light', 'armored', 'heavy', 'super']

/** Ломаемый узел машины (ТЗ одиночной игры, 2): спереди датчик, сбоку ходовая; сзади узлов нет. */
export interface EnemyPart { id: 'sensor' | 'drive'; zone: 'front' | 'side'; kind: 'soft' | 'hard'; hp: number }

export interface Enemy {
  parts?: EnemyPart[]
  name: string
  hp: number
  /** урон по герою за удар; с cloud — в секунду, пока герой в облаке */
  dmg: number
  armor: ArmorClass
  bleeds?: boolean
  /** спереди щит: урон проходит только со спины */
  shield?: boolean
  /** ход м/с, разгон м/с², разворот °/с */
  speed: number
  accel: number
  turn: number
  /** зрение: метры и полный угол, °; слух: идущего и пригнувшегося, м */
  sight: number
  fov: number
  hear: [number, number]
  /** бросает погоню: секунд без видимости и метров от своего места; нет — не бросает */
  lose?: number
  leash?: number
  attack: { kind: 'touch' | 'cone' | 'shot' | 'circle'; reach: number; angle?: number; windup: number; pause: number }
  /** облако на месте удара: сколько секунд держится и на сколько травит */
  cloud?: { sec: number; poison: number }
  /** рывок по прямой: с какого расстояния начинает, длина, скорость */
  rush?: { min: number; max: number; length: number; speed: number; windup?: number; dmg?: number }
}

/** Первый кусок прототипа: числа в content/core/enemies.json (ТЗ боя §15, §15.1). */
export const ENEMIES = enemies as Record<'mower' | 'sprayer' | 'courier' | 'dog' | 'guard_drone' | 'golem' | 'cleaner' | 'warden', Enemy>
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

/** Куда приходится удар: решает, где стоит герой. */
export const hitZone = (machine: Point, facing: Point, from: Point): 'front' | 'side' | 'back' =>
  isBehind(machine, facing, from) ? 'back' : isBehind(machine, { x: -facing.x, z: -facing.z }, from) ? 'front' : 'side'

/** Вид удара по узлу (Вылазки и бой §3): корпус считается твёрдым. */
export const typeMult = (hit: GearStats['hit'], kind: EnemyPart['kind']): number =>
  hit === 'slash' ? (kind === 'soft' ? 1.5 : 0.75) : hit === 'blunt' ? (kind === 'soft' ? 0.75 : 1.25) : 1

/** Урон по машине за одно попадание (у дробовика — за дробину). pierce — класс патронов для огнестрела. */
export function hitDamage(weapon: GearStats, enemy: Enemy, how: { behind?: boolean; unaware?: boolean; pierce?: ArmorClass } = {}): number {
  if (enemy.shield && !how.behind) return 0
  const pierce = how.pierce ?? weapon.pierce ?? 'light'
  const armor = CLASSES.indexOf(enemy.armor) > CLASSES.indexOf(pierce) ? UNDER_PIERCE : 1
  const mult = how.unaware ? UNAWARE_MULT : how.behind ? BACK_MULT : 1
  return (weapon.dmg ?? 0) * mult * armor
}

/** Машина ударила героя: броня снижает урон, косилка пускает кровь. */
export function strikeHero(s: Shelter, h: Health, enemy: Enemy, dmg = enemy.dmg): number {
  const d = damageTaken(dmg, armorOf(s))
  hurt(h, d, enemy.bleeds ?? false)
  wearArmor(s)
  return d
}
