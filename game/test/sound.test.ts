import { test } from 'node:test'
import assert from 'node:assert/strict'
import { existsSync, readdirSync, readFileSync } from 'node:fs'
import { admit, busGain, footStep, jitter, NODE_MATERIAL, pickVariant, silent, type Voice } from '../src/sound.ts'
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
  assert.equal(NODE_MATERIAL.stone_pile, 'stone')
  assert.equal(NODE_MATERIAL.pallet_stack, 'debris')
})
