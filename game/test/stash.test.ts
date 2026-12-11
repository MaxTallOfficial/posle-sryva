// Ящик-хранилище (sim/stash.ts): ячейки 20/30/40, вещь = ячейка, стопка ресурса = ячейка.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, makeShelter, parseShelter, serializeShelter, stashUsed, stashCapacity, wearFactor, gearSellPrice } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 11, 12);

function withStash(level = 1) {
  const s = makeShelter();
  s.base.buildings.stash_box = { level, queue: [], headEndsAt: null, ready: {} };
  return s;
}

test('вместимость по уровням: 0, 20, 30, 40', () => {
  assert.deepEqual([0, 1, 2, 3, 9].map(stashCapacity), [0, 20, 30, 40, 40]);
});

test('без ящика класть нельзя', () => {
  const s = makeShelter();
  s.storage.add('res_logs', 5);
  assert.deepEqual(act(s, { t: 'stash_put', item: 'res_logs', n: 5 }, T0), { t: 'stash_put', ok: false, reason: 'no_stash' });
});

test('ресурсы стопкой: любое число — одна ячейка; склад без предела', () => {
  const s = withStash();
  s.storage.add('res_logs', 500);
  assert.equal((act(s, { t: 'stash_put', item: 'res_logs', n: 300 }, T0) as { ok: boolean }).ok, true);
  assert.equal(stashUsed(s), 1);
  assert.equal(s.storage.count('res_logs'), 200);
  assert.equal((act(s, { t: 'stash_take', item: 'res_logs', n: 300 }, T0) as { ok: boolean }).ok, true);
  assert.equal(s.storage.count('res_logs'), 500);
  assert.equal(s.stash.res_logs, undefined);
});

test('снаряжение: одна вещь — одна ячейка, переполнение отказ', () => {
  const s = withStash();
  s.storage.add('wpn_pipe', 25);
  assert.equal((act(s, { t: 'stash_put', item: 'wpn_pipe', n: 20 }, T0) as { ok: boolean }).ok, true);
  assert.equal(stashUsed(s), 20);
  assert.deepEqual(act(s, { t: 'stash_put', item: 'wpn_pipe', n: 1 }, T0), { t: 'stash_put', ok: false, reason: 'full' });
  s.base.buildings.stash_box!.level = 2;
  assert.equal((act(s, { t: 'stash_put', item: 'wpn_pipe', n: 5 }, T0) as { ok: boolean }).ok, true);
  assert.equal(stashUsed(s), 25);
});

test('нет столько вещей — отказ; забрать больше, чем лежит — отказ', () => {
  const s = withStash();
  s.storage.add('res_logs', 2);
  assert.equal((act(s, { t: 'stash_put', item: 'res_logs', n: 3 }, T0) as { reason?: string }).reason, 'none');
  act(s, { t: 'stash_put', item: 'res_logs', n: 2 }, T0);
  assert.equal((act(s, { t: 'stash_take', item: 'res_logs', n: 3 }, T0) as { reason?: string }).reason, 'none');
});

test('запись и чтение ящика', () => {
  const s = withStash(2);
  s.storage.add('res_logs', 7);
  act(s, { t: 'stash_put', item: 'res_logs', n: 7 }, T0);
  const back = parseShelter(serializeShelter(s), T0);
  assert.ok(back.ok);
  if (!back.ok) return;
  assert.deepEqual(back.shelter.stash, { res_logs: 7 });
  assert.equal(back.shelter.base.buildings.stash_box?.level, 2);
});

test('цена продажи: износ пока не влияет, но задел есть', () => {
  assert.equal(wearFactor('wpn_pipe'), 1);
  const p = gearSellPrice('wpn_pipe');
  assert.ok(p === null || p >= 1);
});
