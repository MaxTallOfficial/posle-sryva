// Зачистка локации: взлом ретранслятора и волны машин (ТЗ ядер и зачистки, 2.2; Вылазки и бой, 12).
// Живёт только в бою, не в сохранении: ушёл или погиб во время волн — в следующий раз сначала.
import { dropMachine, makeMachine } from './enemyAi.ts'
import { ENEMIES } from './combat.ts'
import { alive, type Fight } from './fight.ts'
import type { Point } from './target.ts'

export const HACK_SEC = 30
/** после удара взлом стоит столько секунд (предложено) */
export const HIT_PAUSE = 2
const WAVES = [2, 3, 3]
const NIGHT_WAVE = 3
/** следующая волна приходит, когда отбита прежняя, но не позже этого (предложено) */
export const WAVE_SEC = 60
/** всего машин в волнах, с ночной */
export const RELAY_FOES = 11

export interface Relay {
  hack: number
  pause: number
  /** здоровье героя на прошлом шаге: по нему видно удар */
  hp: number
  waves: number[]
  /** сколько волн уже пришло */
  wave: number
  wait: number
  /** номера машин последней волны */
  ids: number[]
  done: boolean
  terminal: Point
  spawns: Point[]
}

export const makeRelay = (night: boolean, terminal: Point = { x: 9, z: -11 }, spawns: Point[] = [{ x: -8, z: -12 }, { x: 0, z: -12 }, { x: 8, z: -12 }]): Relay => ({
  hack: 0, pause: 0, hp: Infinity, waves: night ? [...WAVES, NIGHT_WAVE] : [...WAVES], wave: 0, wait: 0, ids: [], done: false, terminal, spawns,
})

function send(f: Fight, r: Relay): void {
  r.ids = []
  for (let i = 0; i < r.waves[r.wave]; i++) {
    const id = f.foes.length
    const m = makeMachine(id, r.spawns[i % r.spawns.length], { x: 0, z: 1 })
    // идут к ретранслятору
    m.mode = 'chase'
    m.last = { x: r.terminal.x, z: r.terminal.z }
    f.foes.push({ kind: 'mower', m, hp: ENEMIES.mower.hp, sprayed: false })
    r.ids.push(id)
  }
  r.wave++
  r.wait = 0
}

/** Шаг зачистки; зовётся вместе со stepFight. atTerminal — герой стоит у терминала. */
export function stepRelay(f: Fight, r: Relay, atTerminal: boolean, dt: number): void {
  const hit = f.health.hp < r.hp && r.hp !== Infinity
  r.hp = f.health.hp
  if (r.done || f.health.hp <= 0) return
  if (r.wave === 0) {
    if (hit) r.pause = HIT_PAUSE
    if (r.pause > 0) r.pause -= dt
    else if (atTerminal) r.hack += dt
    if (r.hack >= HACK_SEC) send(f, r)
    return
  }
  r.wait += dt
  const beaten = !alive(f).some((x) => r.ids.includes(x.m.id))
  if (r.wave < r.waves.length) {
    if (beaten || r.wait >= WAVE_SEC) send(f, r)
  } else if (beaten) {
    r.done = true
    for (const foe of alive(f)) {
      foe.hp = 0
      foe.asleep = true
      dropMachine(foe.m, f.director)
    }
  }
}
