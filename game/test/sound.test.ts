import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import {
  actSounds, admit, busGain, foeLoops, foeSounds, footStep, hitSound, isMetal, jitter, NODE_MATERIAL, nodeBreak, pickVariant, placeFade, placeSounds,
  searchSounds, silent, spotSounds, stationLoop, strikeSounds, useSound, type ItemInfo, type Voice,
} from '../src/sound.ts'
import sounds from '../content/core/sounds.json' with { type: 'json' }
import nodes from '../content/core/nodes.json' with { type: 'json' }

const P = { vol: 80, music: 0, sfx: 50, voice: 100, bg: false }

test('громкость шины — квадрат ползунка, музыка на нуле не глушит эффекты', () => {
  assert.equal(busGain(P, 'master').toFixed(2), '0.64')
  assert.equal(busGain(P, 'music'), 0)
  assert.equal(busGain(P, 'sfx'), 0.25)
})

test('в скрытой вкладке тишина, если фоновый звук не включён', () => {
  assert.equal(silent(P, true), true)
  assert.equal(silent(P, false), false)
  assert.equal(silent({ ...P, bg: true }, true), false)
})

const v = (id: string, prio: number, at: number): Voice => ({ id, prio, at })

test('сверх предела вытесняется самый тихий по важности и самый старый', () => {
  const act = [v('mower_attack', 3, 1), v('step', 1, 2), v('step', 1, 3)]
  assert.deepEqual(admit(act, v('hit_light', 2, 4), 3, 8), { play: true, stop: act[1] })
  // шаг не вытесняет более важное
  assert.deepEqual(admit([act[0]], v('step', 1, 4), 1, 8), { play: false })
  assert.deepEqual(admit(act, v('x', 1, 4), 24, 8), { play: true })
})

test('одно событие не звучит чаще своего max', () => {
  const act = [v('step', 1, 1), v('step', 1, 2)]
  assert.deepEqual(admit(act, v('step', 1, 3), 24, 2), { play: true, stop: act[0] })
})

test('каждый звуковой файл на месте и записан в SOURCES.md', () => {
  const dir = new URL('../public/audio/', import.meta.url)
  const listed = readFileSync(new URL('SOURCES.md', dir), 'utf8')
  const files = readdirSync(dir, { recursive: true, encoding: 'utf8' }).filter((f) => f.endsWith('.m4a'))
  for (const f of files) assert.ok(listed.includes(f), `нет источника: ${f}`)
  for (const e of Object.values(sounds)) for (const f of e.files) assert.ok(existsSync(new URL(f, dir)), `нет файла: ${f}`)
})

test('из набора кусков не повторяется прошлый; высота ±5 %, громкость ±2 дБ', () => {
  for (let last = 0; last < 4; last++)
    for (const r of [0, 0.3, 0.7, 0.999]) {
      const i = pickVariant(4, last, () => r)
      assert.ok(i >= 0 && i < 4 && i !== last)
    }
  assert.equal(pickVariant(1, 0, () => 0.5), 0)
  assert.deepEqual(jitter(() => 1), { rate: 1.05, db: 2 })
  assert.deepEqual(jitter(() => 0), { rate: 0.95, db: -2 })
})

test('шаг звучит один раз на касании стопы, дрожь у земли не считается', () => {
  let down = true
  const hits: number[] = []
  for (const h of [0, 0.03, 0.05, 0.02, 0.09, 0.15, 0.06, 0.02, 0.04, 0.01, 0.12, 0]) {
    const s = footStep(down, h)
    down = s.down
    if (s.hit) hits.push(h)
  }
  assert.deepEqual(hits, [0.02, 0])
})

test('звуки повторяющихся действий заведены, без файлов молчат', () => {
  const list = sounds as Record<string, { files: string[]; max: number }>
  for (const id of ['swing_axe', 'swing_pick', 'swing_shovel', 'swing_hand', 'hit_wood', 'hit_stone', 'hit_metal', 'hit_earth', 'hit_debris',
    'tree_fall', 'harvest', 'node_break_wood', 'node_break_stone', 'node_break_metal', 'tool_break'])
    assert.ok(list[id], id)
  for (const id of ['chop_wood', 'mine_stone', 'mine_scrap', 'dig', 'gather_hand']) assert.ok(!list[id], id)
})

test('у каждой точки добычи есть материал удара', () => {
  for (const id of Object.keys(nodes)) assert.ok(id in NODE_MATERIAL, id)
  assert.equal(NODE_MATERIAL.pine, 'wood')
  assert.equal(NODE_MATERIAL.car_body, 'metal')
  assert.equal(NODE_MATERIAL.stone_pile, 'pebbles')
  assert.equal(NODE_MATERIAL.pallet_stack, 'board')
})

const known = (...ids: (string | null)[]) => { for (const id of ids) if (id) assert.ok(id in sounds, id) }

test('удар и развал точки — по матрице материалов', () => {
  assert.equal(hitSound('thicket'), 'hit_brush')
  assert.equal(hitSound('stone_pile'), 'hit_pebbles')
  assert.equal(hitSound('fence_section'), 'pry_board')
  assert.equal(nodeBreak('ruin_beams'), 'node_break_wood')
  assert.equal(nodeBreak('car_body'), 'node_break_metal')
  assert.equal(nodeBreak('bush'), null)
  for (const id of Object.keys(nodes)) known(hitSound(id), nodeBreak(id))
})

test('петля станка по уровню, прежняя глушится', () => {
  assert.deepEqual(stationLoop('sawmill', 1, sounds), { play: 'loop_sawmill', stop: ['loop_sawmill_2'] })
  assert.deepEqual(stationLoop('sawmill', 3, sounds), { play: 'loop_sawmill_2', stop: ['loop_sawmill'] })
  assert.deepEqual(stationLoop('assembly_rig', 2, sounds), { play: 'loop_rig_2', stop: ['loop_rig'] })
  assert.deepEqual(stationLoop('kitchen', 2, sounds), { play: 'loop_kitchen', stop: [] })
  assert.deepEqual(stationLoop('storage', 1, sounds), { play: null, stop: [] })
})

test('бой с косилкой: пули, датчик, крит и перемены машины', () => {
  assert.deepEqual(strikeSounds('melee', {}), { now: ['hit_light'], late: null })
  assert.deepEqual(strikeSounds('gun', { crit: true }), { now: ['bullet_metal'], late: 'hit_crit' })
  assert.deepEqual(strikeSounds('melee', { part: 'sensor', broke: 'sensor' }).now, ['hit_glass', 'part_break'])
  const at = (mode: string, hp = 100) => ({ mode, hp })
  assert.deepEqual(foeSounds(null, at('chase')), [])
  assert.deepEqual(foeSounds(at('idle'), at('chase', 80)), ['mower_hurt', 'mower_notice'])
  assert.deepEqual(foeSounds(at('chase'), at('windup')), ['mower_windup'])
  assert.deepEqual(foeSounds(at('windup'), at('rush')), ['mower_rush'])
  assert.deepEqual(foeSounds(at('windup'), at('pause')), ['mower_attack'])
  assert.deepEqual(foeSounds(at('rush', 10), at('rush', 0)), ['mower_off'])
  assert.deepEqual(foeSounds(at('rush', 0), at('rush', 0)), [])
  assert.deepEqual(foeLoops([{ mode: 'idle', hp: 1, dist: 5 }, { mode: 'chase', hp: 1, dist: 50 }]), { idle: true, move: false })
})

test('фон и музыка по месту и времени суток', () => {
  const home = { where: 'home', night: false } as const, night = { where: 'home', night: true } as const, out = { where: 'sortie', night: true } as const
  assert.deepEqual(placeSounds(night), { amb: 'amb_home_night', mus: 'mus_home_night' })
  assert.deepEqual(placeSounds(out), { amb: 'amb_junkyard', mus: 'mus_sortie' })
  assert.equal(placeFade(home, night), 60)
  assert.equal(placeFade(night, out), 2)
  assert.equal(placeFade(null, home), 2)
  for (const p of [home, night, out]) known(...Object.values(placeSounds(p)), ...spotSounds(p))
})

test('лечение, броня и обыск', () => {
  assert.equal(useSound({ food: 10 }), 'eat')
  assert.equal(useSound({ buff: 'x' }), 'drink')
  assert.equal(useSound({ take: 4 }), 'heal_kit')
  assert.equal(useSound({}), 'heal')
  assert.equal(isMetal({ armor: 8, speed: -0.05 }), true)
  assert.equal(isMetal({ armor: 4 }), false)
  for (const k of ['mower', 'toolbox', 'panel', 'household', 'cargo', undefined]) known(...Object.values(searchSounds(k)))
})

test('действия игрока звучат по исходу', () => {
  const info: ItemInfo = { tier: (id) => (id === 'x' ? 4 : 0), wear: (id) => (id === 'helm' ? 'metal' : null) }
  const say = (a: Parameters<typeof actSounds>[0], r: Omit<Parameters<typeof actSounds>[1], 't'> = {}) => actSounds(a, { t: a.t, ...r }, info)
  assert.deepEqual(say({ t: 'enqueue' }, { ok: true }), ['craft_start'])
  assert.deepEqual(say({ t: 'enqueue' }, { ok: false }), ['ui_deny'])
  assert.deepEqual(say({ t: 'hit' }, { ok: false }), [])
  assert.deepEqual(say({ t: 'equip', item: 'helm' }, { ok: true }), ['equip_metal'])
  assert.deepEqual(say({ t: 'equip', item: 'gun' }, { ok: true }), [])
  assert.deepEqual(say({ t: 'collect_worker' }, { taken: { a: 1 } }), ['worker_done'])
  assert.deepEqual(say({ t: 'loot' }, { items: {} }), ['search_empty'])
  assert.deepEqual(say({ t: 'loot' }, { items: {}, full: true }), ['bag_full'])
  assert.deepEqual(say({ t: 'loot' }, { items: { x: 1 } }), ['loot_reveal_t2'])
  for (const t of ['build', 'sell', 'trade_sell', 'task_claim', 'collect', 'charge_worker', 'post_worker', 'assembled', 'plant', 'repair_kit', 'outfit_apply', 'clad', 'take_loot'])
    known(...say({ t }, { ok: true, taken: { a: 1 } }))
})
