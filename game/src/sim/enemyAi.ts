// Поведение машины (design/Вылазки и бой.md §3.1, §3.2, §15.1): замечает, идёт, замахивается, бьёт, бросает.
// Без графики: сцена передаёт героя и видимость, читает положение и режим; урон — через strikeHero.
import type { Enemy } from './combat.ts'
import type { Point } from './target.ts'

export const HERO_RADIUS = 0.35
/** Следующий замах по герою — не раньше чем через столько после удара (§3.2, одна атака за раз). */
export const ATTACK_GAP = 0.7

export type Mode = 'idle' | 'chase' | 'windup' | 'rush' | 'spray' | 'pause' | 'return'

export interface Machine extends Point {
  id: number
  face: Point
  home: Point
  /** где героя видели или слышали в последний раз: туда и идёт */
  last: Point
  mode: Mode
  speed: number
  /** сколько осталось замаха, паузы или пути рывка */
  t: number
  /** сколько секунд герой не виден и не слышен */
  lost: number
  rushing: boolean
  struck: boolean
  /** на сколько секунд отравить героя в этом шаге (0 — нет): сцена передаёт в poison() */
  poison: number
  broken?: { sensor?: boolean; drive?: boolean }
}

export interface Hero extends Point { moving: boolean; crouch: boolean; visible: boolean; poisoned?: boolean }
/** Очередь атак: кто сейчас замахивается и сколько ждать следующему. */
export interface Director { busy: number | null; cool: number }

export const makeMachine = (id: number, at: Point, face: Point = { x: 0, z: 1 }): Machine =>
  ({ id, x: at.x, z: at.z, face, home: { x: at.x, z: at.z }, last: { x: at.x, z: at.z }, mode: 'idle', speed: 0, t: 0, lost: 0, rushing: false, struck: false, poison: 0 })
export const makeDirector = (): Director => ({ busy: null, cool: 0 })
export const tickDirector = (d: Director, dt: number): void => { d.cool = Math.max(0, d.cool - dt) }

const dist = (a: Point, b: Point): number => Math.hypot(b.x - a.x, b.z - a.z)

function angleTo(m: Machine, p: Point): number {
  const a = Math.atan2(p.x - m.x, p.z - m.z) - Math.atan2(m.face.x, m.face.z)
  return Math.atan2(Math.sin(a), Math.cos(a))
}

export function notices(m: Machine, def: Enemy, hero: Hero): boolean {
  const d = dist(m, hero)
  const k = m.broken?.sensor ? 0.5 : 1
  if (hero.visible && d <= def.sight * k && (Math.abs(angleTo(m, hero)) * 180) / Math.PI <= (def.fov * k) / 2) return true
  return hero.moving && d <= def.hear[hero.crouch ? 1 : 0]
}

function turn(m: Machine, def: Enemy, to: Point, dt: number): void {
  const max = (def.turn * (m.broken?.drive ? 0.5 : 1) * Math.PI * dt) / 180
  const a = Math.atan2(m.face.x, m.face.z) + Math.max(-max, Math.min(max, angleTo(m, to)))
  m.face = { x: Math.sin(a), z: Math.cos(a) }
}

function go(m: Machine, def: Enemy, to: Point, stop: number, dt: number): void {
  turn(m, def, to, dt)
  const top = def.speed * (m.broken?.drive ? 0.5 : 1)
  // пока не довернулась к цели, машина не едет вбок
  const want = Math.abs(angleTo(m, to)) > Math.PI / 2 ? 0 : top
  m.speed = Math.min(want, m.speed + def.accel * dt)
  const step = Math.min(m.speed * dt, Math.max(0, dist(m, to) - stop))
  m.x += m.face.x * step
  m.z += m.face.z * step
}

function hits(m: Machine, def: Enemy, hero: Hero): boolean {
  const d = dist(m, hero)
  const { kind, reach, angle = 0 } = def.attack
  if (d > reach + 1e-9) return false
  if (kind === 'circle' || kind === 'touch') return true
  const off = Math.abs(angleTo(m, hero))
  if (kind === 'cone') return (off * 180) / Math.PI <= angle / 2
  return off < Math.PI / 2 && d * Math.sin(off) <= HERO_RADIUS
}

function release(m: Machine, d: Director, def: Enemy): void {
  m.mode = 'pause'
  m.t = def.attack.pause
  m.speed = 0
  if (d.busy === m.id) {
    d.busy = null
    d.cool = ATTACK_GAP
  }
}

/** Шаг машины. Возвращает урон по герою, если в этот шаг она попала, иначе 0. */
export function stepMachine(m: Machine, def: Enemy, hero: Hero, d: Director, dt: number): number {
  m.poison = 0
  const sees = notices(m, def, hero)
  m.lost = sees ? 0 : m.lost + dt
  if (sees) m.last = { x: hero.x, z: hero.z }
  switch (m.mode) {
    case 'idle':
      if (sees) m.mode = 'chase'
      return 0
    case 'return':
      if (sees && (def.leash === undefined || dist(hero, m.home) <= def.leash)) m.mode = 'chase'
      else if (dist(m, m.home) < 0.3) { m.mode = 'idle'; m.speed = 0 }
      else go(m, def, m.home, 0, dt)
      return 0
    case 'chase': {
      if ((def.lose !== undefined && m.lost >= def.lose) || (def.leash !== undefined && dist(m, m.home) > def.leash)) {
        m.mode = 'return'
        return 0
      }
      const far = dist(m, hero)
      const rush = !!def.rush && far >= def.rush.min && far <= def.rush.max
      const near = far <= def.attack.reach
      const aimed = def.attack.kind === 'circle' || Math.abs(angleTo(m, hero)) < 0.35
      if ((rush || near) && aimed && hero.visible && !(def.cloud && hero.poisoned) && d.busy === null && d.cool === 0) {
        d.busy = m.id
        m.mode = 'windup'
        m.rushing = rush
        m.struck = false
        m.speed = 0
        m.t = rush ? (def.rush!.windup ?? def.attack.windup) : def.attack.windup
        return 0
      }
      go(m, def, m.last, sees ? def.attack.reach * 0.8 : 0, dt)
      return 0
    }
    case 'windup':
      // направление удара зафиксировано в начале замаха: от него уходят шагом
      if ((m.t -= dt) > 0) return 0
      if (m.rushing) { m.mode = 'rush'; m.t = def.rush!.length; return 0 }
      if (def.cloud) { m.mode = 'spray'; m.t = def.cloud.sec; return 0 }
      release(m, d, def)
      return hits(m, def, hero) ? def.dmg : 0
    case 'rush': {
      const step = Math.min(def.rush!.speed * (m.broken?.drive ? 0.5 : 1) * dt, m.t)
      m.x += m.face.x * step
      m.z += m.face.z * step
      m.t -= step
      let dmg = 0
      if (!m.struck && dist(m, hero) <= def.attack.reach) { m.struck = true; dmg = def.rush!.dmg ?? def.dmg }
      if (m.t <= 1e-9) release(m, d, def)
      return dmg
    }
    case 'spray': {
      // облако стоит там, куда пшикнули: вышел из конуса — не задевает
      const step = Math.min(dt, m.t)
      const inside = hits(m, def, hero)
      if (inside) m.poison = def.cloud!.poison
      if ((m.t -= step) <= 1e-9) release(m, d, def)
      return inside ? def.dmg * step : 0
    }
    case 'pause':
      if ((m.t -= dt) <= 0) m.mode = 'chase'
      return 0
  }
}

/** Машину убили или выключили: очередь атак освобождается. */
export function dropMachine(m: Machine, d: Director): void {
  if (d.busy === m.id) d.busy = null
}
