// Ящик-хранилище (sim/stash.ts): ячейки 20/30/40, вещь = ячейка, стопка ресурса = ячейка.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, makeShelter, parseShelter, serializeShelter, stashUsed, stashCapacity, gearSellPrice, RESOURCES, type ResourceId } from '../src/sim/index.ts';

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

const res = (r: unknown) => r as { ok: boolean; reason?: string };

test('снаряжение в ящик не кладётся', () => {
  const s = withStash();
  s.storage.add('wpn_pipe', 2);
  assert.deepEqual(act(s, { t: 'stash_put', item: 'wpn_pipe', n: 1 }, T0), { t: 'stash_put', ok: false, reason: 'bad_item' });
  assert.equal(s.storage.count('wpn_pipe'), 2);
});

test('20 разных ресурсов заполняют ящик; 21-й не входит, в свою стопку докладывается; после улучшения всё на месте', () => {
  const s = withStash();
  const ids = Object.keys(RESOURCES).filter((id) => /^(res|food|seed|med|part)_/.test(id)).slice(0, 21) as ResourceId[];
  assert.equal(ids.length, 21);
  for (const id of ids) s.storage.add(id, 2);
  for (const id of ids.slice(0, 20)) assert.equal(res(act(s, { t: 'stash_put', item: id, n: 1 }, T0)).ok, true);
  assert.equal(res(act(s, { t: 'stash_put', item: ids[20], n: 1 }, T0)).reason, 'full');
  assert.equal(res(act(s, { t: 'stash_put', item: ids[0], n: 1 }, T0)).ok, true);
  s.base.buildings.stash_box!.level = 2;
  assert.equal(res(act(s, { t: 'stash_put', item: ids[20], n: 1 }, T0)).ok, true);
  assert.equal(stashUsed(s), 21);
  assert.equal(s.storage.count(ids[1]), 1);
});

test('старое сохранение со снаряжением в ящике: вещь уезжает из ящика на склад', () => {
  const s = withStash();
  s.stash.wpn_pipe = 2;
  const back = parseShelter(serializeShelter(s), T0);
  assert.ok(back.ok);
  assert.deepEqual(back.shelter.stash, {});
  assert.equal(back.shelter.storage.count('wpn_pipe'), 2);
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

test('цена продажи падает с износом', () => {
  const full = gearSellPrice('ar_iron_body')!;
  assert.equal(gearSellPrice('ar_iron_body', 0.5), Math.max(1, Math.floor(full / 2)));
});
