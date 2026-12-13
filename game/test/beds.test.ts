import { test } from 'node:test'
import assert from 'node:assert/strict'
import { bedPhase, canMoveBed, dig, digPrice, endTutorial, growth, harvest, makeShelter, makeTool, plant, sellBed, sellPrice } from '../src/sim/index.ts'

const T0 = 1_800_000_000_000

const garden = () => {
  const s = makeShelter()
  s.base.tools.push(makeTool('tool_shovel_wood'))
  s.storage.add('seed_potato', 5)
  return s
}

test('цена копки растёт на 2 и не выше 60', () => {
  assert.deepEqual([0, 1, 2, 24, 25, 40].map(digPrice), [10, 12, 14, 58, 60, 60])
  assert.equal(sellPrice(0), 0)
  assert.equal(sellPrice(3), 7)
})

test('копка: кредиты и копка лопаты; без лопаты и кредитов — нельзя', () => {
  const s = garden()
  assert.deepEqual(dig(s, 'x'), { ok: true, price: 10, toolBroke: false })
  assert.equal(s.credits, 90)
  assert.equal(s.base.tools[0].left, 19)
  assert.deepEqual(dig(s, 'x'), { ok: false, reason: 'exists' })
  s.credits = 5
  assert.deepEqual(dig(s, 'y'), { ok: false, reason: 'no_credits' })
  s.base.tools = []
  s.credits = 100
  assert.deepEqual(dig(s, 'y'), { ok: false, reason: 'no_shovel' })
})

test('лопата ломается на последней копке', () => {
  const s = garden()
  s.base.tools[0].left = 1
  s.credits = 1000
  assert.deepEqual(dig(s, 'a'), { ok: true, price: 10, toolBroke: true })
  assert.equal(s.base.tools[0].left, 0) // сломанная остаётся (§17), копать ею нельзя
})

test('посадка, рост минуту в обучении, сбор 4 картофелин', () => {
  const s = garden()
  dig(s, 'a')
  assert.ok(plant(s, 'a', 'potato', T0).ok)
  assert.deepEqual(plant(s, 'a', 'potato', T0), { ok: false, reason: 'busy' })
  const bed = s.beds.get('a')!
  assert.equal(bedPhase(bed, T0 + 30_000), 'growing')
  assert.equal(growth(bed, T0 + 30_000, true), 0.5)
  assert.deepEqual(harvest(s, 'a', T0 + 30_000), { ok: false, reason: 'not_ripe' })
  assert.equal(canMoveBed(bed), false)
  assert.deepEqual(harvest(s, 'a', T0 + 60_000), { ok: true, gained: { crop_potato: 4 } })
  assert.equal(bedPhase(bed, T0 + 60_000), 'empty')
  assert.equal(s.storage.count('seed_potato'), 4)
})

test('после обучения картофель растёт 10 минут', () => {
  const s = garden()
  endTutorial(s.base, T0)
  dig(s, 'a')
  const r = plant(s, 'a', 'potato', T0)
  assert.ok(r.ok && r.readyAt === T0 + 10 * 60_000)
})

test('без семян не посадить; продать можно только пустую — за половину', () => {
  const s = garden()
  s.storage.take({ seed_potato: 5 })
  dig(s, 'a'); dig(s, 'b')
  assert.deepEqual(plant(s, 'a', 'potato', T0), { ok: false, reason: 'no_seed' })
  assert.equal(s.credits, 78)
  assert.deepEqual(sellBed(s, 'b'), { ok: true, credits: 6 })
  assert.equal(s.credits, 84)
  s.storage.add('seed_potato', 1)
  plant(s, 'a', 'potato', T0)
  assert.deepEqual(sellBed(s, 'a'), { ok: false, reason: 'busy' })
})

test('лён растёт на грядке 45 минут и даёт 3 волокна', () => {
  const s = garden()
  endTutorial(s.base, T0)
  s.storage.add('seed_flax', 1)
  dig(s, 'a')
  assert.ok(plant(s, 'a', 'flax', T0).ok)
  assert.equal(bedPhase(s.beds.get('a')!, T0 + 44 * 60_000), 'growing')
  assert.deepEqual(harvest(s, 'a', T0 + 45 * 60_000), { ok: true, gained: { res_flax: 3 } })
})
