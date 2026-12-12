// Цвета, имена комплектов, рюкзак (sim/look.ts).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, badAction, bagSize, makeShelter, parseShelter, presetName, serializeShelter, type Action } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 12, 12);
const ok = (r: unknown): boolean => (r as { ok: boolean }).ok;

test('краситель открывается банкой один раз, закрытым цветом не красят, цвет переживает сохранение', () => {
  const s = makeShelter();
  const paint: Action = { t: 'color', item: 'cl_cap', zone: 0, color: 'dye_raspberry' };
  assert.equal(badAction(paint), null);
  assert.equal(ok(act(s, paint, T0)), false);
  s.storage.add('dye_raspberry', 2);
  assert.ok(ok(act(s, { t: 'dye_unlock', item: 'dye_raspberry' }, T0)));
  assert.equal(ok(act(s, { t: 'dye_unlock', item: 'dye_raspberry' }, T0)), false);
  assert.equal(s.storage.count('dye_raspberry'), 1);
  assert.ok(ok(act(s, paint, T0)));
  act(s, { t: 'armor_show', on: false }, T0);
  const back = parseShelter(serializeShelter(s), T0);
  assert.ok(back.ok && back.shelter.wardrobe.hideArmor);
  assert.deepEqual(back.ok && back.shelter.wardrobe.colors.cl_cap, ['dye_raspberry', null]);
});

test('имя и удаление комплекта; с тканевым рюкзаком 15 ячеек', () => {
  const s = makeShelter();
  s.base.buildings.wardrobe = { level: 1, queue: [], headEndsAt: null, ready: {} };
  assert.equal(bagSize(s), 10);
  s.wardrobe.items.bp_cloth = 1;
  act(s, { t: 'equip', item: 'bp_cloth' }, T0);
  assert.equal(bagSize(s), 15);
  act(s, { t: 'set_save', n: 0 }, T0);
  act(s, { t: 'preset_name', kind: 'sets', n: 0, name: ' Вылазка ' }, T0);
  assert.equal(presetName(s, 'sets', 0), 'Вылазка');
  act(s, { t: 'preset_remove', kind: 'sets', n: 0 }, T0);
  assert.equal(s.wardrobe.sets[0], null);
  assert.equal(presetName(s, 'sets', 0), null);
});
