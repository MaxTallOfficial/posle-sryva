// Обучение целиком на точках двора: проходится без торговца и с пустым ящиком (ТЗ 10, п. 4).
import { test } from 'node:test'
import assert from 'node:assert/strict'
import {
  NODES, RECIPES, STEPS, TOOLS, TUTORIAL_YARD, build, cacheOpen, collect, currentStep, dig, enqueue, gatherByHand, harvest,
  cladsLeft, digClad, hearRadio, hit, isDepleted, makeNode, makeShelter, openCache, openToolbox, parseShelter, pickTool, plant, receiveBuilder, recordCraft,
  recordGather, repairGate, serializeShelter, sortieStub, syncTutorial, takeRustyAxe,
  type BuildingId, type Node, type NodeDef, type NodeId, type RecipeId, type Shelter, type ToolId,
} from '../src/sim/index.ts'

const T0 = 1_800_000_000_000

class Run {
  s: Shelter = makeShelter()
  now = T0
  yard = new Map<NodeId, number>(Object.entries(TUTORIAL_YARD) as [NodeId, number][])
  log: string[] = []

  tick(ms = 1000) { this.now += ms }

  craft(id: RecipeId, n = 1) {
    // очередь постройки ограничена: большими партиями — по частям
    for (; n > 5; n -= 5) this.craft(id, 5)
    const r = enqueue(this.s.base, this.s.storage, id, n, this.now)
    if (!r.ok) throw new Error(`${id}: ${r.reason} — ${JSON.stringify(this.s.storage.snapshot())}`)
    this.tick(n * 1000 + 10)
    recordCraft(this.s, collect(this.s.base, this.s.storage, RECIPES[id].building, this.now))
    this.sync()
  }

  build(id: BuildingId) {
    const r = build(this.s.base, this.s.storage, id, this.now)
    if (!r.ok) throw new Error(`стройка ${id}: ${r.reason} — ${JSON.stringify(this.s.storage.snapshot())}`)
    this.sync()
  }

  /** Есть сырьё на рецепт */
  can(id: RecipeId, n = 1) {
    return Object.entries(RECIPES[id].cost).every(([k, v]) => this.s.storage.count(k as never) >= (v as number) * n)
  }

  /** Инструмент нужного вида: сделать лучший, на какой хватает */
  ensureTool(kind: 'axe' | 'pickaxe') {
    if (this.s.base.tools.some((t) => TOOLS[t.def].kind === kind && t.left > 0)) return
    const iron: RecipeId = kind === 'axe' ? 'tool_axe_1' : 'tool_pick_1'
    const stone: RecipeId = kind === 'axe' ? 'tool_axe_stone' : 'tool_pick_stone'
    if (this.s.base.buildings.smelter) this.ironFor(3)
    if (this.s.base.buildings.sawmill) this.planksFor(2)
    if (this.can(iron)) return this.craft(iron)
    if (this.can(stone)) return this.craft(stone)
    throw new Error(`нечем сделать ${kind}: ${JSON.stringify(this.s.storage.snapshot())}`)
  }

  ironFor(n: number) {
    const lack = n - this.s.storage.count('res_iron')
    const n2 = Math.min(lack, Math.floor(this.s.storage.count('res_scrap_iron') / 3))
    if (n2 > 0) this.craft('res_iron', n2)
  }

  planksFor(n: number) {
    const lack = n - this.s.storage.count('res_planks')
    const n2 = Math.min(lack, Math.floor(this.s.storage.count('res_logs') / 2))
    if (n2 > 0) this.craft('res_planks', n2)
  }

  /** Убрать одну точку вида целиком */
  take(def: NodeId) {
    const left = this.yard.get(def) ?? 0
    if (left <= 0) throw new Error(`во дворе нет больше: ${def}`)
    this.yard.set(def, left - 1)
    let node: Node = makeNode(def)
    for (let guard = 0; guard < 1000; guard++) {
      const d: NodeDef = NODES[node.def]
      if (d.mode === 'hand') {
        gatherByHand(node, 60, this.s.storage, () => 0.5)
      } else {
        this.ensureTool(d.tool)
        const tool = pickTool(node, this.s.base.tools)!
        const r = hit(node, tool, this.s.storage)
        if (!r.ok) throw new Error(`${def}: ${r.reason}`)
        if (r.toolBroke) this.s.base.tools = this.s.base.tools.filter((t) => t.left > 0)
        if (r.depleted) {
          recordGather(this.s, node.def)
          if (r.leaves) { node = r.leaves; continue }
          break
        }
        continue
      }
      if (isDepleted(node)) { recordGather(this.s, node.def); break }
    }
    this.sync()
  }

  takeAll(def: NodeId, n: number) { for (let i = 0; i < n; i++) this.take(def) }

  sync() { for (const st of syncTutorial(this.s, this.now)) this.log.push(st.id) }

  step() { return currentStep(this.s)?.id }
}

test('обучение 1–11 и финал проходятся на точках двора с пустым ящиком', () => {
  const r = new Run()
  const s = r.s
  assert.equal(r.step(), 'yard')

  // 1. Двор
  assert.ok(takeRustyAxe(s).ok)
  r.takeAll('birch_young', 3)
  r.takeAll('stone_pile', 3)
  r.takeAll('deadwood', 2)
  assert.equal(r.step(), 'bench')

  // 2. Верстак: ящик открыт, но его находки забираем — прогон с пустым ящиком
  const box = openToolbox(s, () => 0.5)
  assert.ok(box.ok)
  if (box.ok) {
    const extra = { ...box.items, seed_potato: 0 }
    s.storage.take(Object.fromEntries(Object.entries(extra).filter(([, n]) => n)) as never)
    s.credits -= box.credits
  }
  r.takeAll('fence_section', 2)
  r.build('workbench')
  r.craft('tool_pick_stone')
  r.craft('tool_axe_stone')
  assert.equal(r.step(), 'beds')

  // 3. Грядки
  r.take('pallet_stack')
  r.craft('tool_shovel_wood')
  for (const id of ['a', 'b', 'c']) {
    assert.ok(dig(s, id).ok); s.progress.dug++
    assert.ok(plant(s, id, 'potato', r.now).ok); s.progress.planted++
  }
  r.tick(60_000)
  for (const id of ['a', 'b', 'c']) { assert.ok(harvest(s, id, r.now).ok); s.progress.harvested++ }
  r.sync()
  assert.equal(s.storage.count('crop_potato'), 12)
  assert.equal(s.credits, 100 - 36)
  assert.equal(r.step(), 'ruins')

  // 4. Руины
  assert.equal(openCache(s).ok, false)
  r.take('ruin_beams'); r.take('ruin_bricks'); r.take('ruin_roof_sheets')
  assert.ok(cacheOpen(s))
  assert.ok(openCache(s).ok)
  r.sync()
  assert.equal(r.step(), 'buildings')

  // 5. Первые постройки: сырьё добираем во дворе
  r.takeAll('birch', 2)
  r.takeAll('stone_pile', 3)
  r.takeAll('boulder_small', 2)
  r.build('sawmill')
  r.build('smelter')
  r.takeAll('mower_frame', 1)
  r.takeAll('tin_pile', 4)
  r.takeAll('old_machinery', 1)
  r.takeAll('birch', 4)
  r.takeAll('pine', 2)
  r.takeAll('boulder_small', 2)
  r.take('boulder')
  r.takeAll('deadwood', 2)
  r.take('pallet_stack')
  r.takeAll('fence_section', 2)
  r.ironFor(16)
  r.planksFor(64)
  if (!s.progress.crafted.tool_axe_1) r.craft('tool_axe_1')
  if (!s.progress.crafted.tool_pick_1) r.craft('tool_pick_1')
  r.build('storage')
  r.build('kitchen')
  r.build('loom')
  assert.equal(r.step(), 'road_forest')

  // 6. Завал
  r.takeAll('fallen_trunk', 3)
  r.take('branch_pile')
  assert.equal(r.step(), 'sortie')

  // 7. Вылазка-заглушка
  assert.ok(sortieStub(s).ok)
  r.sync()
  assert.equal(r.step(), 'home')

  // 8. Дома
  r.craft('food_baked_potato')
  r.craft('res_cloth')
  r.craft('med_bandage')
  assert.equal(r.step(), 'road_dump')

  // 9. Ворота: железо и доски добираем переработкой
  r.ironFor(5); r.planksFor(10)
  assert.ok(repairGate(s).ok, JSON.stringify(s.storage.snapshot()))
  r.sync()
  assert.equal(r.step(), 'radio')

  // 10. Радио: открываются «Друзья»
  assert.ok(hearRadio(s).ok)
  r.sync()
  assert.equal(r.step(), 'efim')
  assert.equal(s.base.tutorial, true)

  // 11. У Деда Ефима: три клада своей лопатой; находки заранее известны
  assert.deepEqual(receiveBuilder(s), { ok: false, reason: 'locked' })
  const shovel = s.base.tools.find((t) => TOOLS[t.def].kind === 'shovel')!
  const before = shovel.left, credits = s.credits, seeds = s.storage.count('seed_carrot')
  for (const c of cladsLeft(s, 'efim', r.now)) assert.ok(digClad(s, 'efim', c, r.now, () => 0.5).ok)
  assert.deepEqual(digClad(s, 'efim', 'under_birch', r.now, () => 0.5), { ok: false, reason: 'dug' })
  assert.equal(shovel.left, before - 3)
  assert.equal(s.credits, credits + 30)
  assert.equal(s.storage.count('seed_carrot'), seeds + 4)
  r.sync()
  assert.equal(r.step(), 'builder')

  // финал: строитель у ворот — обучение кончилось, таймеры настоящие
  assert.ok(receiveBuilder(s).ok)
  r.sync()
  assert.equal(r.step(), 'rig')
  assert.equal(s.base.tutorial, false)
  assert.deepEqual(r.log, STEPS.slice(0, -1).map((st) => st.id))
  // клады сброшены на следующие сутки; находки дальше случайные
  assert.equal(cladsLeft(s, 'efim', r.now + 86_400_000).length, 3)
  const left = s.storage.snapshot()
  console.log('остаток после обучения:', JSON.stringify(left), 'точки:', JSON.stringify(Object.fromEntries(r.yard)))
})

test('ящик и находки — по одному разу', () => {
  const s = makeShelter()
  assert.ok(openToolbox(s, () => 0).ok)
  assert.equal(s.storage.count('seed_potato'), 5)
  assert.deepEqual(openToolbox(s, () => 0), { ok: false, reason: 'done' })
  assert.ok(takeRustyAxe(s).ok)
  assert.equal(takeRustyAxe(s).ok, false)
  assert.equal(s.base.tools.filter((t) => t.def === ('tool_axe_rusty' as ToolId)).length, 1)
  assert.deepEqual(sortieStub(s), { ok: false, reason: 'locked' })
  assert.deepEqual(hearRadio(s), { ok: false, reason: 'locked' })
})

test('шаги, находки и грядки переживают запись', () => {
  const s = makeShelter()
  takeRustyAxe(s)
  recordGather(s, 'birch_young')
  s.beds.set('bed.1', { crop: 'potato', readyAt: T0 + 5000 })
  s.beds.set('bed.2', { crop: null, readyAt: 0 })
  const r = parseShelter(serializeShelter(s), T0)
  assert.ok(r.ok)
  if (!r.ok) return
  assert.deepEqual(r.shelter.progress, s.progress)
  assert.deepEqual([...r.shelter.beds], [...s.beds])
})

test('старая запись без обучения читается: обучение с начала', () => {
  const raw = JSON.parse(serializeShelter(makeShelter()))
  delete raw.progress
  delete raw.beds
  const r = parseShelter(JSON.stringify(raw), T0)
  assert.ok(r.ok)
  if (r.ok) assert.equal(r.shelter.progress.step, 0)
})

test('клады у соседа переживают запись; без лопаты не копаются', () => {
  const s = makeShelter()
  assert.deepEqual(digClad(s, 'efim', 'under_birch', T0, () => 0), { ok: false, reason: 'no_shovel' })
  s.base.tools.push({ def: 'tool_shovel_wood' as ToolId, left: 1 } as Shelter['base']['tools'][number])
  const r = digClad(s, 'efim', 'under_birch', T0, () => 0)
  assert.ok(r.ok && r.toolBroke && r.left === 2)
  const back = parseShelter(serializeShelter(s), T0)
  assert.ok(back.ok)
  assert.deepEqual(cladsLeft(back.shelter, 'efim', T0), ['under_boulder', 'under_wreck'])
  assert.deepEqual(digClad(s, 'nobody' as 'efim', 'x', T0, () => 0), { ok: false, reason: 'no_neighbor' })
})
