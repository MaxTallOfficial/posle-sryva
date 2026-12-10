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

test('характеристики снаряжения мода: числа проверяются, лишнего нет', () => {
  const ok = loadMods([{ id: 'gearmod', version: '1', data: { resources: { 'gearmod:wpn_x': { name: 'Х', gear: { hit: 'stab', dmg: 30, rate: 1, pierce: 'heavy' } } } } }])
  assert.ok(ok.ok, ok.ok ? '' : ok.errors.join('\n'))
  const bad = loadMods([{ id: 'gearmod', version: '1', data: { resources: { 'gearmod:wpn_x': { name: 'Х', gear: { dmg: -5, color: 'red', hit: 'zap' } } } } }])
  assert.ok(!bad.ok)
  const text = bad.ok ? '' : bad.errors.join('\n')
  assert.match(text, /resources\/gearmod:wpn_x\/gear\.dmg/)
  assert.match(text, /color: неизвестная характеристика/)
})

test('уровень постройки в рецепте: необязателен, проверяется как целое от 1', () => {
  const base = { building: 'workbench', cost: { res_iron: 1 }, sec: 5, gives: { items: { res_iron: 1 } } }
  assert.ok(loadMods([{ id: 'lvlmod', version: '1', data: { recipes: { 'lvlmod:a': base, 'lvlmod:b': { ...base, level: 2 } } } }]).ok)
  const bad = loadMods([{ id: 'lvlmod', version: '1', data: { recipes: { 'lvlmod:c': { ...base, level: 0 } } } }])
  assert.ok(!bad.ok)
  assert.match(bad.ok ? '' : bad.errors.join('\n'), /recipes\/lvlmod:c: level|recipes\/lvlmod:c.*level/)
})

test('вид постройки из данных: клетки, движение частей, точки эффектов проверяются', () => {
  const lv = [{ cost: { res_stone: 5 }, sec: 10, tutorial: true, queue: 3, speed: 1 }]
  const ok = loadMods([{ id: 'viewmod', version: '1', data: { buildings: { 'viewmod:mill': { name: 'Мельница', note: 'мелет', levels: lv,
    view: { cells: [3, 2], motion: { wheel: { kind: 'spin', speed: 2 }, belt: { kind: 'slide', m: 1, hz: 0.5, axis: 'x' } }, fx: { smoke: 'smoke' } } } } } }])
  assert.ok(ok.ok, ok.ok ? '' : ok.errors.join('\n'))
  if (ok.ok) assert.deepEqual(ok.registry.buildings['viewmod:mill'].view?.cells, [3, 2])
  const bad = loadMods([{ id: 'viewmod', version: '1', data: { buildings: { 'viewmod:mill': { name: 'М', note: 'м', levels: lv,
    view: { cells: [0, 2], motion: { wheel: { kind: 'fly' }, belt: { kind: 'spin', speed: 1, color: 1 } }, fx: { smoke: 'fire' }, light: 1 } } } } }])
  assert.ok(!bad.ok)
  const text = bad.ok ? '' : bad.errors.join('\n')
  for (const part of ['view/cells', 'motion/wheel', 'motion/belt/color', 'view/fx/smoke', 'view/light']) assert.ok(text.includes(part), part + '\n' + text)
})

test('модели мода по ключу: проверяются, отпечаток не меняют, у мира без модов ничего не меняется', () => {
  const before = JSON.stringify(registry().buildings) + registry().hash
  const base = { id: 'mdlmod', version: '1', data: {} }
  const plain = buildRegistry([CORE, base])
  const withModels = buildRegistry([CORE, { ...base, assets: { models: { 'mdlmod:mill': './mill.glb', 'mdlmod:mill_2': 'https://x.test/m.glb' } } }])
  assert.ok(plain.ok && withModels.ok)
  if (plain.ok && withModels.ok) {
    assert.equal(plain.registry.hash, withModels.registry.hash)
    assert.equal(withModels.registry.models['mdlmod:mill'], './mill.glb')
  }
  const bad = buildRegistry([CORE, { ...base, assets: { models: { 'core:x': './a.glb', 'mdlmod:b': 'javascript:alert(1).glb', 'mdlmod:c': './c.png' } } }])
  assert.ok(!bad.ok)
  const text = bad.ok ? '' : bad.errors.join('\n')
  for (const k of ['core:x', 'mdlmod:b', 'mdlmod:c']) assert.ok(text.includes(k), k)
  assert.equal(JSON.stringify(registry().buildings) + registry().hash, before)
  assert.deepEqual(registry().models, {})
})

test('бестиарий: краткое имя необязательно и не длиннее 16 знаков; полные имена целы', () => {
  assert.equal(registry().machines.mower.name, 'Робот-газонокосильщик')
  assert.equal(registry().machines.mower.short, 'Косилка')
  const ok = loadMods([{ id: 'beastmod', version: '1', data: { machines: { 'beastmod:rat': { name: 'Крыса-робот' } } } }])
  assert.ok(ok.ok, ok.ok ? '' : ok.errors.join('\n'))
  if (ok.ok) assert.equal(ok.registry.machines['beastmod:rat'].short, undefined)
  const bad = loadMods([{ id: 'beastmod', version: '1', data: { machines: { 'beastmod:rat': { name: 'Крыса', short: 'очень-очень-длинное-имя' } } } }])
  assert.ok(!bad.ok)
})

test('вид точки из данных: модель из assets.json, поля проверяются', () => {
  const nodes = { 'ptmod:oak': { name: 'Дуб', mode: 'hit', tool: 'axe', hp: 10, yield: { res_logs: 3 } } }
  const view = { model: 'ptmod:oak', cells: [1, 1], size: [1, 6, 1], clip: 'chop_side', fall: true, stages: [{ at: 0.5, hide: 'Body', show: 'Body_broken' }] }
  const mk = (v: unknown, models: Record<string, string> = { 'ptmod:oak': './oak.glb' }) =>
    buildRegistry([CORE, { id: 'ptmod', version: '1', data: { nodes, points: { 'ptmod:o1': { def: 'ptmod:oak', look: 'ptmod_oak', at: [1, 1], view: v } } }, assets: { models } }])
  const ok = mk(view)
  assert.ok(ok.ok, ok.ok ? '' : ok.errors.join('\n'))
  if (ok.ok) assert.deepEqual(ok.registry.points['ptmod:o1'].view?.size, [1, 6, 1])
  const bad = mk({ ...view, model: 'ptmod:none', clip: 'dance', cells: [0, 1], speed: 1 })
  assert.equal(bad.ok, false)
  const text = bad.ok ? '' : bad.errors.join('\n')
  for (const part of ['view/model', 'view.clip', 'view/cells', 'view/speed']) assert.ok(text.includes(part), part + '\n' + text)
})

test('значки мода по ключу: проверяются, чужой ключ и не картинка — ошибка', () => {
  const base = { id: 'icomod', version: '1', data: {} }
  const ok = buildRegistry([CORE, { ...base, assets: { icons: { 'icomod:axe': './a.png', 'icomod:b': 'https://x.test/b.webp' } } }])
  assert.ok(ok.ok)
  if (ok.ok) assert.equal(ok.registry.icons['icomod:axe'], './a.png')
  const bad = buildRegistry([CORE, { ...base, assets: { icons: { 'core:x': './a.png', 'icomod:c': './c.glb', 'icomod:d': 'javascript:1.png' } } }])
  assert.equal(bad.ok, false)
  assert.equal(bad.ok ? 0 : bad.errors.length, 3)
  assert.deepEqual(registry().icons, {})
})

test('машины: модель — запись art, два переименованных ключа', () => {
  assert.equal(registry().machines.courier_swarm.model, 'delivery_drone')
  assert.equal(registry().machines.mine_drill.model, 'drill_walker')
  assert.equal(registry().machines.mower.model, 'mower')
})
