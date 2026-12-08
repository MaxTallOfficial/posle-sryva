import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  BUILDINGS,
  RECIPES,
  Storage,
  advance,
  build,
  canBuild,
  canEnqueue,
  collect,
  endTutorial,
  enqueue,
  makeBase,
  queueSize,
  schedule,
  status,
  type Base,
  type BuildingId,
  type RecipeId,
  type ResourceId,
  type Yield,
} from '../src/sim/index.ts'

const SEC = 1000
const MIN = 60 * SEC
const T0 = 1_800_000_000_000

const rich = () =>
  new Storage({
    res_logs: 1000, res_planks: 1000, res_stone: 1000, res_blocks: 1000, res_iron: 1000, res_sticks: 100, res_wire: 100,
    res_scrap_iron: 300, res_scrap_copper: 300, res_flax: 30, res_cloth: 30,
  })

/** База после обучения с готовыми постройками. */
function baseWith(levels: Partial<Record<BuildingId, number>>): Base {
  const base = makeBase(false)
  for (const [id, level] of Object.entries(levels) as [BuildingId, number][]) {
    base.buildings[id] = { level, queue: [], headEndsAt: null, ready: {} }
  }
  return base
}

test('сумма цен до кузнеца сходится с таблицей 2.7 ТЗ', () => {
  const raw: Partial<Record<ResourceId, [ResourceId, number]>> = {
    res_planks: ['res_logs', 2],
    res_blocks: ['res_stone', 2],
    res_iron: ['res_scrap_iron', 3],
    res_cable: ['res_scrap_copper', 3],
  }
  const first: BuildingId[] = ['workbench', 'storage', 'sawmill', 'smelter', 'kitchen', 'loom', 'assembly_rig', 'stonecutter', 'forge']
  const crafts: RecipeId[] = [
    'tool_axe_stone', 'tool_pick_stone', 'tool_shovel_wood', 'tool_axe_1', 'tool_axe_1', 'tool_pick_1', 'tool_pick_1',
    'part_frame_1', 'part_drive_1', 'part_control_1',
  ]
  const costs: Yield[] = [...first.map((id) => BUILDINGS[id][0].cost), ...crafts.map((id) => RECIPES[id].cost)]
  const total = new Storage()
  for (const cost of costs) {
    for (const [id, n] of Object.entries(cost) as [ResourceId, number][]) {
      const [to, k] = raw[id] ?? [id, 1]
      total.add(to, n * k)
    }
  }
  assert.deepEqual(total.snapshot(), {
    res_logs: 402, res_stone: 198, res_scrap_iron: 210, res_scrap_copper: 30, res_sticks: 6, res_wire: 5, part_chip: 2,
  })
})

test('10 досок на лесопилке 1 — 50 минут, 20 на лесопилке 2 — 66 мин 40 с', () => {
  for (const [level, count, ms] of [[1, 10, 50 * MIN], [2, 20, 66 * MIN + 40 * SEC]]) {
    const base = baseWith({ sawmill: level })
    const s = new Storage({ res_logs: 40 })
    assert.ok(enqueue(base, s, 'res_planks', count, T0).ok)
    assert.equal(s.count('res_logs'), 40 - count * 2)
    advance(base, T0 + ms - 1)
    assert.equal(base.buildings.sawmill!.ready.res_planks, count - 1)
    advance(base, T0 + ms)
    assert.equal(base.buildings.sawmill!.ready.res_planks, count)
    assert.equal(base.buildings.sawmill!.headEndsAt, null)
  }
})

/** Очереди в трёх постройках и улучшение лесопилки через 12 минут. */
function busyBase(): { base: Base; storage: Storage } {
  const base = baseWith({ sawmill: 1, smelter: 1, workbench: 1 })
  const storage = rich()
  assert.ok(enqueue(base, storage, 'res_planks', 10, T0).ok)
  assert.ok(enqueue(base, storage, 'res_iron', 4, T0 + 7 * SEC).ok)
  assert.ok(enqueue(base, storage, 'tool_axe_1', 2, T0 + 9 * SEC).ok)
  assert.ok(build(base, storage, 'sawmill', T0 + 12 * MIN).ok)
  return { base, storage }
}

test('один большой шаг и много мелких дают одно и то же', () => {
  for (const end of [30, 42, 44, 47, 90]) {
    const big = busyBase()
    const small = busyBase()
    advance(big.base, T0 + end * MIN)
    for (let t = T0 + 12 * MIN; t <= T0 + end * MIN; t += SEC) advance(small.base, t)
    assert.deepEqual(big.base, small.base, `${end} мин`)
  }
})

test('улучшение посреди очереди: вещь в работе — со старой скоростью, следующие — с новой', () => {
  const { base, storage } = busyBase() // стройка с 12-й по 42-ю минуту
  assert.deepEqual(status(base, 'sawmill', T0 + 41 * MIN), { phase: 'working', upgrading: true, hasReady: true })
  assert.equal(base.buildings.sawmill!.level, 1)
  assert.deepEqual(enqueue(base, storage, 'res_planks', 9, T0 + 41 * MIN), { ok: false, reason: 'queue_full' })
  advance(base, T0 + 43 * MIN)
  assert.equal(base.buildings.sawmill!.level, 2)
  assert.equal(base.construction, null)
  assert.equal(base.buildings.sawmill!.headEndsAt, T0 + 45 * MIN) // 9-я доска
  advance(base, T0 + 45 * MIN)
  assert.equal(base.buildings.sawmill!.headEndsAt, T0 + 48 * MIN + 20 * SEC) // 10-я
})

test('после простоя новая вещь начинается с момента пополнения', () => {
  const base = baseWith({ sawmill: 1 })
  const s = rich()
  enqueue(base, s, 'res_planks', 1, T0)
  enqueue(base, s, 'res_planks', 1, T0 + 60 * MIN)
  assert.equal(base.buildings.sawmill!.ready.res_planks, 1)
  assert.equal(base.buildings.sawmill!.headEndsAt, T0 + 65 * MIN)
})

test('забрать часть: остальное делается, готовое места в очереди не занимает', () => {
  const base = baseWith({ sawmill: 1 })
  const s = new Storage({ res_logs: 100 })
  enqueue(base, s, 'res_planks', 10, T0)
  assert.deepEqual(enqueue(base, s, 'res_planks', 1, T0), { ok: false, reason: 'queue_full' })
  assert.ok(enqueue(base, s, 'res_planks', 3, T0 + 15 * MIN).ok)
  assert.deepEqual(collect(base, s, 'sawmill', T0 + 15 * MIN), { res_planks: 3 })
  assert.equal(s.count('res_planks'), 3)
  assert.deepEqual(collect(base, s, 'sawmill', T0 + 15 * MIN), {}, 'второй раз забирать нечего')
  collect(base, s, 'sawmill', T0 + 65 * MIN)
  assert.equal(s.count('res_planks'), 13)
  assert.deepEqual(collect(base, s, 'forge', T0), {})
})

test('инструменты — герою с полной прочностью, бинты — по две штуки на склад', () => {
  const base = baseWith({ workbench: 1 })
  const s = rich()
  enqueue(base, s, 'tool_axe_1', 1, T0)
  enqueue(base, s, 'med_bandage', 1, T0)
  collect(base, s, 'workbench', T0 + 6 * MIN)
  assert.deepEqual(base.tools, [{ def: 'tool_axe_1', left: 150 }])
  assert.equal(s.count('med_bandage'), 2)
})

test('отказы ничего не списывают и не меняют', () => {
  const s = rich()
  const before = s.snapshot()
  const base = baseWith({ sawmill: 2, smelter: 1 })
  const was = structuredClone(base)
  assert.deepEqual(enqueue(base, s, 'res_blocks', 1, T0), { ok: false, reason: 'not_built' })
  assert.deepEqual(enqueue(base, s, 'res_planks', 21, T0), { ok: false, reason: 'queue_full' })
  assert.deepEqual(enqueue(base, s, 'res_lead', 1, T0), { ok: false, reason: 'no_resources' })
  assert.deepEqual(build(base, s, 'sawmill', T0), { ok: false, reason: 'max_level' })
  assert.deepEqual(build(base, s, 'forge', T0), { ok: false, reason: 'requires' })
  assert.deepEqual(build(makeBase(), s, 'assembly_rig', T0), { ok: false, reason: 'after_tutorial' })
  assert.throws(() => enqueue(base, s, 'res_planks', 0, T0), RangeError)
  assert.deepEqual(s.snapshot(), before)
  assert.deepEqual(base, was)

  const poor = new Storage({ res_planks: 60, res_stone: 40 })
  assert.deepEqual(build(base, poor, 'assembly_rig', T0), { ok: false, reason: 'no_resources' })
  assert.deepEqual(poor.snapshot(), { res_planks: 60, res_stone: 40 })

  assert.ok(build(base, s, 'assembly_rig', T0).ok)
  const paid = s.snapshot()
  assert.deepEqual(build(base, s, 'stonecutter', T0 + 59 * MIN), { ok: false, reason: 'builder_busy' })
  assert.deepEqual(s.snapshot(), paid)
  assert.ok(build(base, s, 'forge', T0 + 60 * MIN).ok, 'станок готов — строитель свободен, кузница открыта')
})

test('обучение: стройка сразу, вещь за секунду; после него — обычное время', () => {
  const base = makeBase()
  const s = rich()
  assert.deepEqual(build(base, s, 'sawmill', T0), { ok: true, endsAt: T0 })
  enqueue(base, s, 'res_planks', 10, T0)
  endTutorial(base, T0 + 3500)
  assert.equal(base.buildings.sawmill!.ready.res_planks, 3)
  advance(base, T0 + 4000)
  assert.equal(base.buildings.sawmill!.ready.res_planks, 4)
  assert.equal(base.buildings.sawmill!.headEndsAt, T0 + 4000 + 5 * MIN)
  assert.deepEqual(build(base, s, 'storage', T0 + 5000), { ok: true, endsAt: T0 + 5000 + 2 * MIN })
})

test('состояния постройки', () => {
  const base = makeBase(false)
  const s = rich()
  const phase = (t: number) => status(base, 'stonecutter', T0 + t).phase
  assert.equal(phase(0), 'absent')
  build(base, s, 'stonecutter', T0)
  assert.equal(phase(14 * MIN), 'building')
  assert.equal(phase(15 * MIN), 'waiting')
  enqueue(base, s, 'res_blocks', 1, T0 + 15 * MIN)
  assert.equal(phase(16 * MIN), 'working')
  assert.equal(phase(20 * MIN), 'ready')
  collect(base, s, 'stonecutter', T0 + 20 * MIN)
  assert.equal(phase(20 * MIN), 'waiting')
})

test('состояние после JSON продолжает работать так же', () => {
  const a = busyBase()
  advance(a.base, T0 + 20 * MIN)
  const base = JSON.parse(JSON.stringify(a.base)) as Base
  const storage = new Storage(JSON.parse(JSON.stringify(a.storage.snapshot())) as Yield)
  for (const x of [a, { base, storage }]) {
    for (const id of ['sawmill', 'smelter', 'workbench'] as const) collect(x.base, x.storage, id, T0 + 46 * MIN)
  }
  assert.deepEqual(base, a.base)
  assert.deepEqual(storage.snapshot(), a.storage.snapshot())
  assert.equal(base.tools.length, 2)
})

test('проверки без списания дают те же причины, что и действия', () => {
  const base = baseWith({ sawmill: 1 })
  const store = new Storage({ res_logs: 4 })
  assert.deepEqual(canEnqueue(base, store, 'res_planks', 3, T0), { ok: false, reason: 'no_resources' })
  assert.deepEqual(canEnqueue(base, store, 'res_planks', 2, T0), { ok: true })
  assert.equal(store.count('res_logs'), 4)
  assert.deepEqual(canEnqueue(base, store, 'res_blocks', 1, T0), { ok: false, reason: 'not_built' })
  assert.deepEqual(canEnqueue(base, rich(), 'res_planks', 11, T0), { ok: false, reason: 'queue_full' })

  const c = canBuild(base, rich(), 'sawmill', T0)
  assert.ok(c.ok && c.level === 2 && c.def.cost.res_iron === 10)
  assert.deepEqual(canBuild(base, store, 'sawmill', T0), { ok: false, reason: 'no_resources' })
  assert.deepEqual(canBuild(base, rich(), 'forge', T0), { ok: false, reason: 'requires' })
  assert.deepEqual(canBuild(makeBase(true), rich(), 'stonecutter', T0), { ok: false, reason: 'after_tutorial' })
  assert.equal(queueSize(base, 'sawmill'), 10)
  assert.equal(queueSize(base, 'storage'), 0)
})

test('расписание очереди: вещи одна за другой, первая с начала работы', () => {
  const base = baseWith({ sawmill: 1 })
  enqueue(base, rich(), 'res_planks', 3, T0)
  const at = T0 + 2 * MIN
  const s = schedule(base, 'sawmill', at)
  assert.deepEqual(s.map((x) => [x.startsAt - T0, x.endsAt - T0]), [[0, 5 * MIN], [5 * MIN, 10 * MIN], [10 * MIN, 15 * MIN]])
  // первая готова — в расписании остаются две
  assert.equal(schedule(base, 'sawmill', T0 + 6 * MIN).length, 2)
  assert.deepEqual(schedule(base, 'smelter', at), [])
})
