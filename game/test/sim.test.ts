import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  NODES,
  START_ZONE,
  Storage,
  gatherByHand,
  hit,
  isBroken,
  makeNode,
  makeTool,
  pickTool,
  type Node,
  type NodeId,
  type Tool,
  type ToolId,
} from '../src/sim/index.ts'

const never = () => 0.99 // семена не выпадают
const always = () => 0 // семена выпадают, 1 посадка картофеля

/** Бьёт точку до конца, при поломке берёт новый инструмент; возвращает число ударов. */
function chopAll(node: Node, storage: Storage, toolId: ToolId, spawned: Node[] = []): number {
  let tool = makeTool(toolId)
  let hits = 0
  for (;;) {
    const r = hit(node, tool, storage)
    assert.ok(r.ok, `удар по ${node.def} не прошёл`)
    hits++
    if (r.leaves) spawned.push(r.leaves)
    if (r.depleted) return hits
    if (r.toolBroke) tool = makeTool(toolId)
  }
}

function clearStartZone(axe: ToolId, pick: ToolId, rng: () => number) {
  const storage = new Storage()
  let axeHits = 0
  let pickHits = 0
  const queue: Node[] = []
  for (const [id, n] of Object.entries(START_ZONE) as [NodeId, number][]) {
    for (let i = 0; i < n; i++) queue.push(makeNode(id))
  }
  while (queue.length > 0) {
    const node = queue.shift()!
    const d = NODES[node.def]
    if (d.mode === 'hand') {
      // собираем мелкими кадрами, как в игре
      while (!gatherByHand(node, 0.1, storage, rng).depleted);
    } else if (d.tool === 'axe') {
      axeHits += chopAll(node, storage, axe, queue)
    } else {
      pickHits += chopAll(node, storage, pick, queue)
    }
  }
  return { storage, axeHits, pickHits }
}

const START_TOTAL = {
  res_logs: 510,
  res_planks: 16,
  res_sticks: 28,
  res_wire: 12,
  res_stone: 249,
  res_scrap_iron: 220,
  res_scrap_copper: 34,
  res_scrap_lead: 9,
}

test('вся стартовая зона железными инструментами даёт ровно итог таблицы 2.3', () => {
  const { storage, axeHits, pickHits } = clearStartZone('tool_axe_1', 'tool_pick_1', never)
  assert.deepEqual(storage.snapshot(), START_TOTAL)
  // в ТЗ: «добыча дольше»: втрое против 280 топором и 300 киркой
  assert.ok(Math.abs(axeHits - 770) <= 30, `ударов топором: ${axeHits}`)
  assert.ok(Math.abs(pickHits - 900) <= 45, `ударов киркой: ${pickHits}`)
})

test('тем же итогом — ржавым топором и самодельной киркой', () => {
  const { storage } = clearStartZone('tool_axe_rusty', 'tool_pick_stone', never)
  assert.deepEqual(storage.snapshot(), START_TOTAL)
})

test('семена с кустов не меняют итог сырья', () => {
  const { storage } = clearStartZone('tool_axe_1', 'tool_pick_1', always)
  const snap = storage.snapshot()
  assert.equal(snap.seed_potato, 12)
  delete snap.seed_potato
  assert.deepEqual(snap, START_TOTAL)
})

test('удары по точкам совпадают со столбцом таблицы', () => {
  const cases: [NodeId, number, number][] = [
    // точка, ударов железным, ударов ржавым/самодельным
    ['birch_young', 15, 25],
    ['birch', 30, 50],
    ['pine', 42, 70],
    ['stump', 4, 7],
    ['fallen_trunk', 18, 30],
    ['ruin_beams', 18, 30],
    ['boulder_small', 18, 30],
    ['boulder', 36, 60],
    ['concrete_block', 36, 60],
    ['ruin_bricks', 36, 60],
    ['tin_pile', 18, 30],
    ['old_machinery', 30, 50],
    ['car_body', 48, 80],
    ['truck_cab', 48, 80],
    ['mower_frame', 24, 40],
    ['battery_stack', 12, 20],
    ['cable_reel', 15, 25],
    ['ruin_roof_sheets', 12, 20],
  ]
  for (const [id, iron, crude] of cases) {
    const isAxe = NODES[id].mode === 'hit' && NODES[id].tool === 'axe'
    assert.equal(chopAll(makeNode(id), new Storage(), isAxe ? 'tool_axe_1' : 'tool_pick_1'), iron, `${id} железным`)
    assert.equal(chopAll(makeNode(id), new Storage(), isAxe ? 'tool_axe_rusty' : 'tool_pick_stone'), crude, `${id} ржавым`)
  }
})

test('удар: прочность, пропорциональный выход, накопление дробей', () => {
  const s = new Storage()
  const birch = makeNode('birch')
  const axe = makeTool('tool_axe_rusty')
  // 6 прочности из 300 × 20 брёвен = 0,4 бревна: остаток копится
  let r = hit(birch, axe, s)
  assert.ok(r.ok)
  assert.equal(birch.left, 294)
  assert.equal(axe.left, 179)
  assert.equal(s.count('res_logs'), 0)
  for (let i = 0; i < 9; i++) { r = hit(birch, axe, s); assert.ok(r.ok) }
  assert.equal(s.count('res_logs'), 4)
})

test('железный топор: берёза за 30 ударов, все 20 брёвен', () => {
  const s = new Storage()
  const birch = makeNode('birch')
  const axe = makeTool('tool_axe_1')
  for (let i = 0; i < 30; i++) assert.ok(hit(birch, axe, s).ok)
  assert.equal(birch.left, 0)
  assert.equal(s.count('res_logs'), 20)
})

test('после дерева остаётся пень, после пня — ничего', () => {
  const s = new Storage()
  const spawned: Node[] = []
  chopAll(makeNode('pine'), s, 'tool_axe_1', spawned)
  assert.equal(spawned.length, 1)
  assert.equal(spawned[0].def, 'stump')
  assert.equal(spawned[0].left, 40)
  chopAll(spawned[0], s, 'tool_axe_1', spawned)
  assert.equal(spawned.length, 1)
  assert.equal(s.count('res_logs'), 30)
  // упавший ствол и балки пня не оставляют
  chopAll(makeNode('fallen_trunk'), s, 'tool_axe_1', spawned)
  assert.equal(spawned.length, 1)
})

test('инструмент изнашивается и ломается на нуле', () => {
  const s = new Storage()
  const axe = makeTool('tool_axe_rusty')
  let broke = 0
  let hits = 0
  while (!isBroken(axe)) {
    const node = makeNode('birch')
    while (!isBroken(axe) && node.left > 0) {
      const r = hit(node, axe, s)
      assert.ok(r.ok)
      hits++
      if (r.toolBroke) broke++
    }
  }
  assert.equal(hits, 180)
  assert.equal(broke, 1)
  assert.equal(axe.left, 0)
  const r = hit(makeNode('birch'), axe, s)
  assert.deepEqual(r, { ok: false, reason: 'broken_tool' })
})

test('не тот инструмент, ручная точка, истощённая точка — удар не проходит', () => {
  const s = new Storage()
  assert.deepEqual(hit(makeNode('boulder'), makeTool('tool_axe_1'), s), { ok: false, reason: 'wrong_tool' })
  assert.deepEqual(hit(makeNode('birch'), makeTool('tool_shovel_1'), s), { ok: false, reason: 'wrong_tool' })
  assert.deepEqual(hit(makeNode('bush'), makeTool('tool_axe_1'), s), { ok: false, reason: 'wrong_mode' })
  const stump = makeNode('stump')
  chopAll(stump, s, 'tool_axe_1')
  const axe = makeTool('tool_axe_1')
  assert.deepEqual(hit(stump, axe, s), { ok: false, reason: 'depleted' })
  assert.equal(axe.left, 450, 'неудачный удар не изнашивает')
})

test('сбор руками: по времени, порциями', () => {
  const s = new Storage()
  const stones = makeNode('stone_pile')
  let r = gatherByHand(stones, 2.5, s, never)
  assert.equal(r.units, 0)
  assert.equal(s.count('res_stone'), 0)
  r = gatherByHand(stones, 0.8, s, never)
  assert.equal(r.units, 1)
  assert.ok(r.depleted)
  assert.ok(Math.abs(r.leftover - 0.3) < 1e-9)
  assert.equal(s.count('res_stone'), 3)

  const pallets = makeNode('pallet_stack')
  r = gatherByHand(pallets, 4, s, never)
  assert.deepEqual(r.gained, { res_planks: 2 })
  assert.equal(r.depleted, false)
  r = gatherByHand(pallets, 20, s, never)
  assert.deepEqual(r.gained, { res_planks: 2 })
  assert.ok(r.depleted)
  assert.equal(r.leftover, 16)

  const fence = makeNode('fence_section')
  r = gatherByHand(fence, 4, s, never)
  assert.deepEqual(r.gained, { res_planks: 2, res_wire: 3 })
})

test('сбор руками не трогает инструменты', () => {
  const s = new Storage()
  const axe = makeTool('tool_axe_rusty')
  gatherByHand(makeNode('deadwood'), 3, s, never)
  assert.equal(axe.left, 180)
  assert.throws(() => gatherByHand(makeNode('birch'), 1, s, never))
})

test('семена с куста — от переданной случайности', () => {
  const seq = (...xs: number[]) => () => xs.shift()!
  let s = new Storage()
  gatherByHand(makeNode('bush'), 4, s, seq(0.1, 0.7, 0.9)) // выпало, 2 штуки, морковь
  assert.deepEqual(s.snapshot(), { res_sticks: 1, seed_carrot: 2 })
  s = new Storage()
  gatherByHand(makeNode('bush'), 4, s, seq(0.3))
  assert.deepEqual(s.snapshot(), { res_sticks: 1 })
})

test('склад: добавить, проверить, списать целиком или никак', () => {
  const s = new Storage()
  s.add('res_logs', 5)
  s.addAll({ res_sticks: 2, res_stone: 1 })
  assert.ok(s.has('res_logs', 5))
  assert.ok(!s.has('res_logs', 6))
  assert.ok(s.hasAll({ res_sticks: 2, res_stone: 1 }))
  assert.ok(!s.take({ res_sticks: 2, res_wire: 1 }))
  assert.equal(s.count('res_sticks'), 2, 'при нехватке ничего не списано')
  assert.ok(s.take({ res_sticks: 2, res_stone: 1, res_logs: 1 }))
  assert.deepEqual(s.snapshot(), { res_logs: 4 })
  assert.throws(() => s.add('res_logs', -1))
  assert.throws(() => s.add('res_logs', 0.5))
})

test('выбор инструмента: сильнее, при равной силе — изношенней', () => {
  const rusty: Tool = { def: 'tool_axe_rusty', left: 30 }
  const crude = makeTool('tool_axe_stone')
  const pick = makeTool('tool_pick_stone')
  const birch = makeNode('birch')
  assert.equal(pickTool(birch, [crude, rusty, pick]), rusty)
  const iron = makeTool('tool_axe_1')
  assert.equal(pickTool(birch, [crude, rusty, iron]), iron)
  assert.equal(pickTool(birch, [{ def: 'tool_axe_rusty', left: 0 }, crude]), crude)
  assert.equal(pickTool(makeNode('boulder'), [crude, rusty]), undefined)
  assert.equal(pickTool(makeNode('bush'), [crude]), undefined)
})
