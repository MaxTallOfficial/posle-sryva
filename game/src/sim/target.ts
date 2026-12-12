// Выбор цели атаки (design/Вылазки и бой.md §3 «Сектор атаки»). Чистые функции без графики:
// отрисовка только читает номер цели и ставит кольцо, конуса на экране нет.

import type { GearStats } from './registry.ts'

export type WeaponKind = 'melee' | 'gun'

/** Полная ширина сектора, градусы (числа стартовые, проверить в игре). */
export const SECTOR_DEG: Record<WeaponKind, number> = { melee: 90, gun: 30 }
/** Выбранная цель держится, пока не ушла за край сектора ещё на столько градусов. */
export const KEEP_EXTRA_DEG = 10
/** Другая машина отбирает цель, только если ближе хотя бы на столько метров. */
export const SWITCH_CLOSER_M = 1

export interface Point { x: number; z: number }
export interface AimWeapon { kind: WeaponKind; range: number }
/** visible: false — за стеной или крупным укрытием (считает сцена). */
export interface AimMachine extends Point { id: number; visible: boolean }

/** Оружие для прицела по характеристикам вещи: с магазином — огнестрел, иначе ближнее; без дальности цели не выбирают. */
export function aimWeapon(g: GearStats | undefined): AimWeapon | null {
  return g?.range === undefined ? null : { kind: g.mag === undefined ? 'melee' : 'gun', range: g.range }
}

const EPS = 1e-9
const dist = (a: Point, b: Point): number => Math.hypot(b.x - a.x, b.z - a.z)

/** Угол между направлением и машиной, градусы. */
function offAngle(hero: Point, dir: Point, m: Point): number {
  const d = dist(hero, m)
  if (d < EPS) return 0
  const cos = ((m.x - hero.x) * dir.x + (m.z - hero.z) * dir.z) / (d * Math.hypot(dir.x, dir.z))
  return (Math.acos(Math.max(-1, Math.min(1, cos))) * 180) / Math.PI
}

const reachable = (hero: Point, w: AimWeapon, m: AimMachine): boolean => m.visible && dist(hero, m) <= w.range + EPS

function nearest(hero: Point, list: readonly AimMachine[]): AimMachine | null {
  let best: AimMachine | null = null
  for (const m of list) if (!best || dist(hero, m) < dist(hero, best)) best = m
  return best
}

/** Новая цель или прежняя: прежняя остаётся, пока никто из кандидатов не стал ближе на SWITCH_CLOSER_M. */
function hold(hero: Point, held: AimMachine | null, best: AimMachine | null): AimMachine | null {
  if (!held) return best
  return best && dist(hero, best) <= dist(hero, held) - SWITCH_CLOSER_M + EPS ? best : held
}

/** Номер цели в секторе по направлению dir или null (тогда атака идёт по направлению). */
export function pickTarget(hero: Point, dir: Point, weapon: AimWeapon, machines: readonly AimMachine[], prev: number | null = null): number | null {
  if (Math.hypot(dir.x, dir.z) < EPS) return null
  const half = SECTOR_DEG[weapon.kind] / 2
  const inReach = machines.filter((m) => reachable(hero, weapon, m))
  const best = nearest(hero, inReach.filter((m) => offAngle(hero, dir, m) <= half + EPS))
  const held = inReach.find((m) => m.id === prev && offAngle(hero, dir, m) <= half + KEEP_EXTRA_DEG + EPS) ?? null
  return hold(hero, held, best)?.id ?? null
}

/** Телефон без ручного прицела: сектор смотрит на ближайшую цель (с тем же удержанием), без целей — куда идёт герой. */
export function autoAim(hero: Point, move: Point, weapon: AimWeapon, machines: readonly AimMachine[], prev: number | null = null): { dir: Point; target: number | null } {
  const inReach = machines.filter((m) => reachable(hero, weapon, m))
  const m = hold(hero, inReach.find((x) => x.id === prev) ?? null, nearest(hero, inReach))
  if (!m) return { dir: move, target: null }
  const dir = dist(hero, m) < EPS ? move : { x: m.x - hero.x, z: m.z - hero.z }
  return { dir, target: m.id }
}
