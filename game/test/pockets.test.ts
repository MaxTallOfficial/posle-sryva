// Карманы (Сценарии — правила): 4 стопки расходников уходят в вылазку, при гибели лежат на теле.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, makeFight, makeShelter, parseShelter, pocketLimit, serializeShelter, stock } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 13, 12);
const NO_WEAR = { weapon1: 0, weapon2: 0, armor: 0 };
const packed = () => {
  const s = makeShelter();
  s.storage.add('med_bandage', 30);
  s.storage.add('ammo_scrap', 80);
  act(s, { t: 'fight_start' }, T0);
  return s;
};
const end = (s: ReturnType<typeof makeShelter>, dead: boolean, used: Record<string, number>) =>
  act(s, { t: 'fight_end', wear: NO_WEAR, used, dead }, T0 + 60_000);

test('в вылазку уходит по одной стопке, бой считает карманы, а не склад', () => {
  const s = packed();
  // стрелять нечем — патроны не берутся
  assert.deepEqual(s.sortie!.pockets, { med_bandage: 20 });
  assert.equal(s.storage.count('med_bandage'), 10);
  assert.equal(stock(makeFight(s, []), 'med_bandage'), 20);
});

test('вышел — остаток карманов вернулся на склад', () => {
  const s = packed();
  end(s, false, { med_bandage: 3 });
  assert.equal(s.storage.count('med_bandage'), 27);
  assert.equal(s.body, null);
  assert.equal(s.got.med_bandage, undefined, 'своё из карманов — не новинка');
});

test('погиб — остаток карманов на теле, на складе только то, что не брал', () => {
  const s = packed();
  end(s, true, { med_bandage: 3 });
  assert.equal(s.storage.count('med_bandage'), 10);
  assert.deepEqual(s.body, { med_bandage: 17 });
});

test('карманов четыре, с ружьём берутся и патроны; запись их помнит', () => {
  const s = makeShelter();
  for (const id of ['med_bandage', 'med_kit', 'ammo_scrap', 'food_canned', 'kit_repair', 'med_tonic'] as const) s.storage.add(id, 2);
  s.wardrobe.equipped.weapon1 = 'gun_zip_revolver';
  act(s, { t: 'fight_start' }, T0);
  assert.deepEqual(Object.keys(s.sortie!.pockets!), ['med_bandage', 'med_kit', 'ammo_scrap', 'food_canned']);
  const r = parseShelter(serializeShelter(s), T0);
  assert.ok(r.ok);
  assert.deepEqual(r.shelter.sortie!.pockets, s.sortie!.pockets);
});

test('выбранные карманы: берётся по ним, пустой выбор — авто; лишнее в карман не кладётся', () => {
  const s = makeShelter();
  s.storage.add('med_bandage', 30);
  s.storage.add('food_canned', 5);
  const bad = act(s, { t: 'set_pockets', items: ['res_scrap_iron', null, null, null] }, T0);
  assert.equal(bad.t, 'bad');
  act(s, { t: 'set_pockets', items: ['food_canned', null, 'med_bandage', 'med_bandage'] }, T0);
  const r = parseShelter(serializeShelter(s), T0);
  assert.ok(r.ok);
  assert.deepEqual(r.shelter.pockets, ['food_canned', null, 'med_bandage', 'med_bandage']);
  act(s, { t: 'fight_start' }, T0);
  assert.deepEqual(s.sortie!.pockets, { food_canned: 5, med_bandage: 30 });
  end(s, false, {});
  act(s, { t: 'set_pockets', items: [null, null, null, null] }, T0);
  act(s, { t: 'fight_start' }, T0);
  assert.deepEqual(s.sortie!.pockets, { med_bandage: 20, food_canned: 5 });
  assert.equal(pocketLimit('ammo_scrap'), 50);
  assert.equal(pocketLimit('res_scrap_iron'), 0);
});
