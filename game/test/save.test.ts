import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  SAVE_VERSION,
  Storage,
  build,
  endTutorial,
  enqueue,
  gatherByHand,
  hit,
  makeShelter,
  makeTool,
  parseShelter,
  serializeShelter,
  touchNode,
  type Shelter,
} from '../src/sim/index.ts'
import { SAVE_KEY, openSave, type TextStore } from '../src/saveStore.ts'

const MIN = 60_000
const T0 = 1_800_000_000_000

function reload(s: Shelter, now = T0): Shelter {
  const r = parseShelter(serializeShelter(s), now)
  assert.ok(r.ok, r.ok ? '' : r.detail)
  return r.shelter
}

/** Сохранение с подменённым полем: path — путь через точку. */
function spoiled(s: Shelter, path: string, value: unknown): string {
  const raw = JSON.parse(serializeShelter(s))
  const keys = path.split('.')
  const last = keys.pop()!
  let o = raw
  for (const k of keys) o = o[k]
  o[last] = value
  return JSON.stringify(raw)
}

function working(): Shelter {
  const s = makeShelter()
  endTutorial(s.base, T0)
  s.base.buildings.sawmill = { level: 1, queue: [], headEndsAt: null, ready: {} }
  s.storage.addAll({ res_logs: 100, res_stone: 30 })
  assert.ok(enqueue(s.base, s.storage, 'res_planks', 3, T0).ok)
  assert.ok(build(s.base, s.storage, 'stonecutter', T0).ok)
  s.base.tools.push({ def: 'tool_axe_rusty', left: 7 })
  touchNode(s, 'mower_frame_1', 'mower_frame')
  return s
}

test('новое убежище: 100 кредитов, пусто, переживает запись', () => {
  const s = makeShelter()
  assert.equal(s.credits, 100)
  assert.deepEqual(reload(s), s)
})

test('убранная точка остаётся убранной, недобитая — с тем же остатком и given', () => {
  const s = makeShelter()
  gatherByHand(touchNode(s, 'deadwood_1', 'deadwood'), 3, s.storage, Math.random)
  gatherByHand(touchNode(s, 'pallets_1', 'pallet_stack'), 4.5, s.storage, Math.random)
  const pick = makeTool('tool_pick_stone')
  s.base.tools.push(pick)
  for (let i = 0; i < 5; i++) hit(touchNode(s, 'mower_frame_1', 'mower_frame'), pick, s.storage)

  const r = reload(s)
  assert.deepEqual(r, s)
  assert.equal(touchNode(r, 'deadwood_1', 'deadwood').left, 0)
  assert.deepEqual(r.nodes.get('pallets_1'), { def: 'pallet_stack', left: 1, progress: 0.5, given: {} })
  assert.equal(r.nodes.get('mower_frame_1')!.left, 210)
  assert.equal(r.base.tools[0].left, 175)

  // добитая после загрузки точка даёт ровно табличный выход
  while (hit(r.nodes.get('mower_frame_1')!, r.base.tools[0], r.storage).ok);
  assert.equal(r.storage.count('res_scrap_iron'), 14)
  assert.equal(r.storage.count('res_scrap_copper'), 4)
})

test('пень хранится под номером дерева', () => {
  const s = makeShelter()
  const axe = makeTool('tool_axe_1')
  for (;;) {
    const r = hit(touchNode(s, 'birch_1', 'birch'), axe, s.storage)
    assert.ok(r.ok)
    if (r.leaves) s.nodes.set('birch_1', r.leaves)
    if (r.depleted) break
  }
  assert.equal(touchNode(reload(s), 'birch_1', 'birch').def, 'stump')
})

test('очереди и стройка досчитываются при загрузке', () => {
  const s = working()
  let r = reload(s, T0 + 11 * MIN)
  assert.deepEqual(r.base.buildings.sawmill!.ready, { res_planks: 2 })
  assert.equal(r.base.buildings.sawmill!.headEndsAt, T0 + 15 * MIN)
  assert.equal(r.base.construction?.building, 'stonecutter')
  r = reload(r, T0 + 60 * MIN)
  assert.deepEqual(r.base.buildings.sawmill!.ready, { res_planks: 3 })
  assert.equal(r.base.construction, null)
  assert.equal(r.base.buildings.stonecutter!.level, 1)
})

test('неизвестная версия — отдельный отказ', () => {
  for (const v of [SAVE_VERSION + 1, 0, '1', undefined]) {
    const r = parseShelter(spoiled(makeShelter(), 'version', v), T0)
    assert.ok(!r.ok && r.reason === 'unknown_version', String(v))
  }
})

test('битые данные — отказ, а не падение', () => {
  const good = serializeShelter(working())
  for (const text of ['', '{', 'null', '[]', '7', good.slice(0, -5)]) {
    const r = parseShelter(text, T0)
    assert.ok(!r.ok && r.reason === 'broken', text)
  }
  const cases: [string, unknown][] = [
    ['credits', -1], ['credits', null],
    ['storage', []], ['storage.res_logs', 1.5], ['storage.res_logs', '5'], ['storage.Res-Gold', 1], ['storage.toString', 1],
    ['nodes', null], ['nodes.mower_frame_1.def', 7], ['nodes.mower_frame_1.left', -3], ['nodes.mower_frame_1.given', null],
    ['nodes.mower_frame_1.progress', 'x'],
    ['base', undefined], ['base.tutorial', 'да'], ['base.tools', {}], ['base.tools.0', null],
    ['base.buildings.sawmill.level', 0], ['base.buildings.sawmill.queue', []], ['base.buildings.sawmill.headEndsAt', null],
    ['base.buildings.sawmill.queue.0', 5], ['base.buildings.sawmill.ready', { 'Res Iron': 1 }],
    ['base.buildings.Castle!', {}], ['base.construction.endsAt', null], ['base.construction', undefined],
  ]
  for (const [path, value] of cases) {
    const r = parseShelter(spoiled(working(), path, value), T0)
    assert.ok(!r.ok && r.reason === 'broken', `${path} = ${JSON.stringify(value)}`)
    assert.ok(r.detail.length > 0)
  }
})

test('незнакомые ключи — не порча: уходят в потерянное (моды, design/Моды.md 2.3)', () => {
  const cases: [string, unknown, (sh: Shelter) => unknown][] = [
    ['storage.res_gold', 1, (sh) => sh.lost.storage.res_gold],
    ['nodes.mower_frame_1.def', 'ufo', (sh) => sh.lost.nodes.mower_frame_1],
    ['base.tools.0.def', 'constructor', (sh) => sh.lost.tools[0]],
    ['base.buildings.sawmill.queue.0', 'res_iron', (sh) => sh.lost.ready.sawmill?.res_iron],
    ['base.buildings.sawmill.ready', { res_iron: 1 }, (sh) => sh.lost.ready.sawmill?.res_iron],
    ['base.construction.building', 'castle', (sh) => sh.lost.construction],
  ]
  for (const [path, value, where] of cases) {
    const r = parseShelter(spoiled(working(), path, value), T0)
    assert.ok(r.ok, `${path} = ${JSON.stringify(value)}: ${r.ok ? '' : r.detail}`)
    assert.ok(where(r.shelter), `${path}: нет в потерянном`)
  }
  // уровней у постройки стало меньше — остаётся на последнем
  const lv = parseShelter(spoiled(working(), 'base.buildings.sawmill.level', 9), T0)
  assert.ok(lv.ok)
  assert.equal(lv.shelter.base.buildings.sawmill?.level, 2)
})

test('остаток больше табличного срезается', () => {
  const r = parseShelter(spoiled(working(), 'nodes.mower_frame_1.left', 900), T0)
  assert.ok(r.ok)
  assert.equal(r.shelter.nodes.get('mower_frame_1')!.left, 240)
})

// ---------- обёртка над хранилищем ----------

function memory(init: Record<string, string> = {}) {
  const data = new Map(Object.entries(init))
  const store: TextStore = { getItem: (k) => data.get(k) ?? null, setItem: (k, v) => void data.set(k, v), removeItem: (k) => void data.delete(k) }
  return { data, store }
}

test('хранилище: записал — прочитал', () => {
  const { store } = memory()
  const a = openSave(() => store, T0)
  a.shelter.storage.add('res_planks', 4)
  assert.ok(a.save())
  const b = openSave(() => store, T0)
  assert.equal(b.rejected, false)
  assert.deepEqual(b.shelter.storage, new Storage({ res_planks: 4 }))
})

test('хранилище: нечитаемая запись отложена под другим ключом', () => {
  for (const text of ['{oops', spoiled(makeShelter(), 'version', 99)]) {
    const { data, store } = memory({ [SAVE_KEY]: text })
    const o = openSave(() => store, T0)
    assert.equal(o.rejected, true)
    assert.equal(o.shelter.credits, 100)
    assert.ok(o.save())
    assert.equal(data.get(`${SAVE_KEY}.rejected.${T0}`), text)
    assert.ok(parseShelter(data.get(SAVE_KEY)!, T0).ok)
  }
})

test('хранилище: отложить не вышло — старую запись не затираем', () => {
  const { data, store } = memory({ [SAVE_KEY]: '{oops' })
  const full: TextStore = {
    getItem: store.getItem,
    removeItem: store.removeItem,
    setItem: (k, v) => {
      if (k !== SAVE_KEY) throw new Error('нет места')
      store.setItem(k, v)
    },
  }
  const o = openSave(() => full, T0)
  assert.equal(o.save(), false)
  assert.equal(data.get(SAVE_KEY), '{oops')
})

test('хранилище закрыто — игра идёт без сохранения', () => {
  const o = openSave(() => { throw new Error('SecurityError') }, T0)
  assert.equal(o.shelter.credits, 100)
  assert.equal(o.save(), false)
})

test('места объектов на сетке переживают запись; старая запись без мест читается', () => {
  const s = makeShelter()
  s.places.set('workbench', { i: -3, j: 2, rot: 1 })
  assert.deepEqual(reload(s).places.get('workbench'), { i: -3, j: 2, rot: 1 })
  const old = JSON.parse(serializeShelter(makeShelter()))
  delete old.places
  const r = parseShelter(JSON.stringify(old), T0)
  assert.ok(r.ok)
  assert.equal(r.shelter.places.size, 0)
  for (const bad of [{ i: 0.5, j: 0, rot: 0 }, { i: 0, j: 0, rot: 4 }, { i: 0, j: 0 }]) {
    assert.equal(parseShelter(spoiled(s, 'places.workbench', bad), T0).ok, false)
  }
})

test('хранилище: сброс стирает запись, и она не пишется обратно', () => {
  const { data, store } = memory()
  const o = openSave(() => store, T0)
  assert.ok(o.save())
  o.wipe()
  assert.equal(data.has(SAVE_KEY), false)
  assert.equal(o.save(), false)
  assert.equal(data.has(SAVE_KEY), false)
})
