// Быстрые слоты боя (sim/quick.ts): что можно класть, перенос, запись и чужие данные.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, badAction, makeShelter, parseShelter, serializeShelter, quickView, quickKind, QUICK_SLOTS } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 10, 12);

test('вид вещи для слота: лечение и еда — да, брёвна — нет', () => {
  assert.equal(quickKind('med_bandage'), 'heal');
  assert.equal(quickKind('herb_chamomile'), 'heal');
  assert.equal(quickKind('food_baked_potato'), 'food');
  assert.equal(quickKind('res_logs'), null);
});

test('слот: кладём то, что есть на складе; повтор переезжает, а не дублируется', () => {
  const s = makeShelter();
  assert.equal(s.quick.length, QUICK_SLOTS);
  assert.deepEqual(act(s, { t: 'quick_set', slot: 0, item: 'med_bandage' }, T0), { t: 'quick_set', ok: false, reason: 'none_in_storage' });
  s.storage.add('med_bandage', 3);
  s.storage.add('food_baked_potato', 2);
  assert.equal(act(s, { t: 'quick_set', slot: 0, item: 'med_bandage' }, T0).ok, true);
  assert.equal(act(s, { t: 'quick_set', slot: 1, item: 'food_baked_potato' }, T0).ok, true);
  act(s, { t: 'quick_set', slot: 1, item: 'med_bandage' }, T0);
  assert.deepEqual(s.quick, ['food_baked_potato', 'med_bandage', null, null]);
  assert.deepEqual(quickView(s)[1], { item: 'med_bandage', count: 3 });
  const r = act(s, { t: 'quick_set', slot: 2, item: 'res_logs' }, T0);
  assert.equal(r.ok, false);
  assert.equal(act(s, { t: 'quick_set', slot: 0, item: null }, T0).ok, true);
  assert.equal(s.quick[0], null);
});

test('форма действия: слот вне 0–3 и неизвестная вещь отвергаются', () => {
  assert.notEqual(badAction({ t: 'quick_set', slot: 4, item: null }), null);
  assert.notEqual(badAction({ t: 'quick_set', slot: 0, item: 'nope' }), null);
  assert.equal(badAction({ t: 'quick_set', slot: 3, item: null }), null);
});

test('запись: слоты переживают сохранение; старое сохранение без поля — все пусты', () => {
  const s = makeShelter();
  s.storage.add('med_bandage', 1);
  act(s, { t: 'quick_set', slot: 2, item: 'med_bandage' }, T0);
  const r = parseShelter(serializeShelter(s), T0);
  assert.ok(r.ok && r.shelter.quick[2] === 'med_bandage');
  const raw = JSON.parse(serializeShelter(makeShelter()));
  assert.equal('quick' in raw, false);
  const old = parseShelter(JSON.stringify(raw), T0);
  assert.ok(old.ok && old.shelter.quick.every((q) => q === null));
});
