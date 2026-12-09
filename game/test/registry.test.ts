import { test, afterEach } from 'node:test'
import assert from 'node:assert/strict'
import {
  BUILDINGS, ITEM_NAME, MAP_POINTS, NODES, RECIPES, TOOLS, act, badAction, buildRegistry, mapPoint, readPack, enqueue, loadMods, makeShelter, parseShelter,
  registry, serializeShelter, type Pack,
} from '../src/sim/index.ts'
import { CORE } from '../src/sim/content.ts'

const NOW = 1_000_000

// пример мода: новый ресурс, инструмент, рецепт верстака и постройка; правка и удаление ключей core
const BIGAXE: Pack = {
  id: 'bigaxe',
  version: '1.0.0',
  data: {
    resources: { 'bigaxe:res_steel': { name: 'Сталь' } },
    tools: {
      'bigaxe:tool_axe_3': { name: 'Стальной топор', kind: 'axe', tier: 3, power: 25, durability: 400 },
      tool_axe_1: { durability: 999 },
    },
    recipes: {
      'bigaxe:tool_axe_3': { building: 'workbench', cost: { res_iron: 1 }, sec: 60, gives: { tool: 'bigaxe:tool_axe_3' } },
      'bigaxe:res_steel': { building: 'bigaxe:forge2', cost: { res_iron: 2 }, sec: 60, gives: { items: { 'bigaxe:res_steel': 1 } } },
    },
    buildings: {
      'bigaxe:forge2': { name: 'Горн', note: 'сталь', levels: [{ cost: { res_stone: 5 }, sec: 10, tutorial: true, queue: 3, speed: 1 }] },
    },
  },
}

afterEach(() => {
  assert.ok(loadMods([]).ok)
})

test('core собирается из JSON и совпадает с прежними таблицами', () => {
  const r = buildRegistry([CORE])
  assert.ok(r.ok)
  assert.equal(Object.keys(r.registry.tools).length, 7)
  assert.equal(Object.keys(r.registry.nodes).length, 25)
  assert.equal(Object.keys(r.registry.points).length, 123)
  assert.equal(TOOLS.tool_axe_1.power, 10)
  assert.equal(RECIPES.res_planks.ms, 5 * 60_000)
  assert.equal(BUILDINGS.workbench.length, 2)
  assert.equal(ITEM_NAME.res_logs, 'Брёвна')
  assert.deepEqual(registry().mods, [{ id: 'core', version: '0.1.0' }])
  assert.match(r.registry.hash, /^[0-9a-f]{8}$/)
})

test('мод добавляет и меняет записи; таблицы игры видят их сразу', () => {
  const r = loadMods([BIGAXE])
  assert.ok(r.ok, r.ok ? '' : r.errors.join('\n'))
  assert.equal(TOOLS['bigaxe:tool_axe_3'].power, 25)
  assert.equal(TOOLS.tool_axe_1.durability, 999)
  assert.equal(TOOLS.tool_axe_1.power, 10, 'поля, которых мод не трогал, остаются')
  assert.equal(ITEM_NAME['bigaxe:res_steel'], 'Сталь')
  assert.notEqual(r.registry.hash, buildRegistry([CORE]).ok && buildRegistry([CORE]))
  // рецепт мода ставится в очередь верстака тем же кодом игры
  const s = makeShelter()
  s.base.buildings.workbench = { level: 1, queue: [], headEndsAt: null, ready: {} }
  s.storage.add('res_iron', 1)
  assert.deepEqual(enqueue(s.base, s.storage, 'bigaxe:tool_axe_3', 1, NOW), { ok: true })
})

test('записи игры мод не убирает, записи другого мода — убирает', () => {
  const r = loadMods([{ id: 'nocan', version: '1', data: { resources: { food_canned: null } } }])
  assert.ok(!r.ok)
  assert.match(r.errors.join('\n'), /nocan\/resources\/food_canned: запись игры убрать нельзя/)
  assert.equal(ITEM_NAME.food_canned, 'Консервы')
  const ok = loadMods([BIGAXE, { id: 'nosteel', version: '1', data: { recipes: { 'bigaxe:res_steel': null } } }])
  assert.ok(ok.ok, ok.ok ? '' : ok.errors.join('\n'))
  assert.equal(RECIPES['bigaxe:res_steel'], undefined)
})

test('мод добавляет точки на карту: удар по ним проходит, как по точкам игры', () => {
  const mod: Pack = {
    id: 'bigmap',
    version: '1',
    data: {
      nodes: { 'bigmap:oak': { name: 'Дуб', mode: 'hit', tool: 'axe', hp: 10, yield: { res_logs: 5 } } },
      points: {
        'bigmap:oak_1': { def: 'bigmap:oak', look: 'bigmap:oak', at: [27, 12], yaw: 15 },
        birch_1: { at: [0, 0] },
      },
    },
  }
  const r = loadMods([mod])
  assert.ok(r.ok, r.ok ? '' : r.errors.join('\n'))
  assert.equal(mapPoint('bigmap:oak_1')?.def, 'bigmap:oak')
  assert.deepEqual(mapPoint('birch_1')?.at, [0, 0], 'мод может передвинуть точку игры')
  assert.equal(MAP_POINTS.at(-1)?.id, 'bigmap:oak_1')
  const s = makeShelter()
  s.base.tools.push({ def: 'tool_axe_1', left: 150 })
  const h = act(s, { t: 'hit', id: 'bigmap:oak_1', def: 'bigmap:oak' }, NOW)
  assert.equal(h.ok, true)
  assert.equal(s.storage.count('res_logs'), 5)
  // без мода точки нет: сервер такой удар отклонит
  assert.ok(loadMods([]).ok)
  assert.equal(mapPoint('bigmap:oak_1'), undefined)
})

test('точка карты: проверка полей', () => {
  const r = loadMods([{
    id: 'badmap', version: '1',
    data: { points: { 'badmap:p1': { def: 'ufo', look: 'x', at: [500, 0] }, 'badmap:p2': { def: 'birch', look: 'birch_a', at: [1] } } },
  }])
  assert.ok(!r.ok)
  const all = r.errors.join('\n')
  assert.match(all, /points\/badmap:p1\.def: нет такого точки: ufo|points\/badmap:p1\.def/)
  assert.match(all, /points\/badmap:p1\.at/)
  assert.match(all, /points\/badmap:p2\.at/)
})

test('ошибки мода — списком, таблицы не меняются', () => {
  const r = loadMods([{
    id: 'broken',
    version: '1',
    data: {
      tools: { tool_saw: { name: 'Пила', kind: 'saw', tier: 1, power: 1, durability: 1 } },
      nodes: { 'broken:tree': { name: 'Дерево', mode: 'hit', tool: 'axe', hp: -5, yield: { 'broken:nothing': 3 } } },
      recipes: { res_planks: { building: 'nowhere' } },
    },
  }])
  assert.ok(!r.ok)
  const all = r.errors.join('\n')
  assert.match(all, /broken\/tools\/tool_saw: новый ключ должен начинаться с «broken:»/)
  assert.match(all, /nodes\/broken:tree\.hp/)
  assert.match(all, /nodes\/broken:tree\.yield\.broken:nothing: нет такого ресурса/)
  assert.match(all, /recipes\/res_planks\.building: нет такой постройки|recipes\/res_planks\.building: нет такого постройки/)
  assert.equal(NODES['broken:tree'], undefined)
  assert.equal(RECIPES.res_planks.building, 'sawmill')
})

test('без мода его вещи уходят в потерянное и возвращаются вместе с модом', () => {
  assert.ok(loadMods([BIGAXE]).ok)
  const s = makeShelter()
  s.storage.add('bigaxe:res_steel', 4)
  s.storage.add('res_logs', 7)
  s.base.tools.push({ def: 'bigaxe:tool_axe_3', left: 100 })
  s.base.buildings['bigaxe:forge2'] = { level: 1, queue: ['bigaxe:res_steel'], headEndsAt: NOW + 60_000, ready: {} }
  s.base.buildings.workbench = { level: 1, queue: ['bigaxe:tool_axe_3', 'tool_axe_stone'], headEndsAt: NOW + 1000, ready: { 'bigaxe:tool_axe_3': 1 } }
  const withMod = serializeShelter(s)
  assert.deepEqual(JSON.parse(withMod).mods.map((m: { id: string }) => m.id), ['core', 'bigaxe'])

  // мир без мода: убежище читается, чужое — в потерянном
  assert.ok(loadMods([]).ok)
  const a = parseShelter(withMod, NOW)
  assert.ok(a.ok, a.ok ? '' : a.detail)
  assert.equal(a.shelter.storage.count('res_logs'), 7)
  assert.equal(a.shelter.lost.storage['bigaxe:res_steel'], 4)
  assert.equal(a.shelter.base.tools.length, 0)
  assert.equal(a.shelter.base.buildings['bigaxe:forge2'], undefined)
  assert.deepEqual(a.shelter.base.buildings.workbench?.queue, ['tool_axe_stone'])
  assert.deepEqual(a.shelter.lost.ready.workbench, { 'bigaxe:tool_axe_3': 2 })
  // без мода игра идёт дальше, потерянное переживает запись
  a.shelter.storage.add('res_logs', 1)
  const without = serializeShelter(a.shelter)

  // мод вернули: всё на месте, вещи из очереди — готовыми
  assert.ok(loadMods([BIGAXE]).ok)
  const b = parseShelter(without, NOW)
  assert.ok(b.ok, b.ok ? '' : b.detail)
  assert.equal(b.shelter.storage.count('bigaxe:res_steel'), 4)
  assert.equal(b.shelter.storage.count('res_logs'), 8)
  assert.deepEqual(b.shelter.base.tools, [{ def: 'bigaxe:tool_axe_3', left: 100 }])
  assert.ok(b.shelter.base.buildings['bigaxe:forge2'])
  assert.deepEqual(b.shelter.base.buildings.workbench?.ready, { 'bigaxe:tool_axe_3': 2 })
  assert.equal(JSON.parse(serializeShelter(b.shelter)).lost, undefined, 'вернулось всё — потерянного нет')
})

test('действия принимают номера точек и вещей модов (с двоеточием)', () => {
  assert.equal(badAction({ t: 'hit', id: 'bigmap:oak_1', def: 'birch' }), null)
  assert.equal(badAction({ t: 'place', id: 'st.bigaxe:forge2', place: { i: 1, j: 2, rot: 0 } }), null)
  assert.notEqual(badAction({ t: 'hit', id: 'oak 1', def: 'birch' }), null)
})

test('пример мода public/mods/bigaxe собирается и встаёт в таблицы', async () => {
  const { readFile } = await import('node:fs/promises')
  const dir = new URL('../public/mods/bigaxe/', import.meta.url)
  const pack = await readPack((f) => readFile(new URL(f, dir), 'utf8').catch(() => null))
  const r = loadMods([pack])
  assert.ok(r.ok, r.ok ? '' : r.errors.join('\n'))
  assert.equal(TOOLS['bigaxe:tool_axe_steel'].power, 16)
  assert.equal(TOOLS.tool_axe_rusty.durability, 80)
  assert.equal(RECIPES['bigaxe:tool_axe_steel'].building, 'workbench')
})

test('примеры модов собираются вместе: bigaxe и oakgrove', async () => {
  const { readFile } = await import('node:fs/promises')
  const load = (id: string) => {
    const dir = new URL(`../public/mods/${id}/`, import.meta.url)
    return readPack((f) => readFile(new URL(f, dir), 'utf8').catch(() => null))
  }
  const r = loadMods([await load('bigaxe'), await load('oakgrove')])
  assert.ok(r.ok, r.ok ? '' : r.errors.join('\n'))
  assert.equal(MAP_POINTS.filter((p) => p.def === 'oakgrove:oak').length, 3)
})
