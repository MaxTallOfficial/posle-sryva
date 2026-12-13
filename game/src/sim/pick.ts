// Цель кнопки действия и E (design/ТЗ — кнопка действия.md §3.1). Чистая функция без графики:
// сцены собирают кандидатов, здесь только выбор. Цель атаки — отдельно, sim/target.ts.

/** Дальше радиуса на столько метров текущая цель ещё держится. */
export const KEEP_EXTRA_M = 0.5
/** Вещь того же класса отбирает цель, только если лучше по баллу на столько. */
export const SWITCH_BETTER = 0.5

/** Классы приоритета 3.1: меньше — важнее. */
export const RANK = { goal: 1, urgent: 2, loot: 3, search: 4, gather: 5, station: 6, bed: 7 } as const

export interface PickPoint { x: number; z: number }
export interface PickCandidate extends PickPoint {
  id: string
  /** класс из RANK */
  rank: number
  /** от героя до края вещи, м; x, z — её середина (для направления) */
  edge: number
}
export interface PickOpts {
  hero: PickPoint
  /** куда смотрит герой */
  face: PickPoint
  radius: number
  /** цель прошлого раза */
  held?: string | null
  /** герой работает — цель не меняется */
  busy?: boolean
}

const EPS = 1e-9

/** расстояние до края (м) + (1 − cos угла между взглядом и направлением на вещь) */
function score(o: PickOpts, c: PickCandidate): number {
  const dx = c.x - o.hero.x, dz = c.z - o.hero.z
  const len = Math.hypot(dx, dz) * Math.hypot(o.face.x, o.face.z)
  return c.edge + (len < EPS ? 0 : 1 - (dx * o.face.x + dz * o.face.z) / len)
}

export function pickTarget<T extends PickCandidate>(list: readonly T[], o: PickOpts): T | null {
  const held = list.find((c) => c.id === o.held)
  if (held && o.busy) return held
  let best: T | null = null
  for (const c of list) {
    if (c.edge > o.radius + EPS) continue
    if (!best || c.rank < best.rank || (c.rank === best.rank && score(o, c) < score(o, best))) best = c
  }
  if (!held || held.edge > o.radius + KEEP_EXTRA_M + EPS) return best
  if (!best || best.rank > held.rank) return held
  return best.rank < held.rank || score(o, best) <= score(o, held) - SWITCH_BETTER + EPS ? best : held
}
