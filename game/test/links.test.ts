import { test } from 'node:test'
import assert from 'node:assert/strict'
import { categoryOf, isRare, itemLinks, type ResourceId, type ToolId } from '../src/sim/index.ts'

test('разделы склада по ключу вещи', () => {
  assert.equal(categoryOf('res_planks' as ResourceId), 'materials')
  assert.equal(categoryOf('core_simple' as ResourceId), 'parts')
  assert.equal(categoryOf('tool_axe_1' as ToolId), 'tools')
  assert.equal(categoryOf('ammo_scrap' as ResourceId), 'weapons')
  assert.equal(categoryOf('med_bandage' as ResourceId), 'food')
  assert.equal(categoryOf('seed_potato' as ResourceId), 'harvest')
  assert.equal(categoryOf('bp_cloth' as ResourceId), 'gear')
  assert.equal(categoryOf('ar_iron_body' as ResourceId), 'gear')
  assert.equal(categoryOf('cl_cap' as ResourceId), 'gear')
  assert.equal(categoryOf('bp_fragment' as ResourceId), 'parts')
})

test('доски: с лесопилки, идут на постройки', () => {
  const l = itemLinks('res_planks' as ResourceId)
  assert.ok(l.from.some((s) => s.kind === 'recipe' && s.building === 'sawmill'))
  assert.ok(l.to.length > 0)
  assert.equal(new Set(l.to).size, l.to.length)
})

test('брёвна — с деревьев; ядро редкое, доски нет', () => {
  assert.ok(itemLinks('res_logs' as ResourceId).from.some((s) => s.kind === 'node'))
  assert.ok(isRare('core_simple' as ResourceId))
  assert.ok(!isRare('res_planks' as ResourceId))
})
