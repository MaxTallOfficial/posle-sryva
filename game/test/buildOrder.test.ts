import { test } from 'node:test'
import assert from 'node:assert/strict'
import { CORE } from '../src/sim/content.ts'
import { BUILD_ORDER, buildList } from '../src/ui/buildOrder.ts'

test('в «Стройке» есть все постройки из контента (кроме верстака: его чинят)', () => {
  const need = Object.keys(CORE.data.buildings ?? {}).filter((id) => id !== 'workbench').sort()
  assert.deepEqual([...BUILD_ORDER].sort(), need)
  assert.deepEqual([...buildList()].sort(), need)
})
