// Дерево крафта этапа 2 (ТЗ этапа 2, разделы 1 и 5): медпункт, камнерезка 2, культуры и блюда.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { canBuild, canEnqueue, enqueue, schedule, makeShelter, BUILDINGS, RECIPES, RESOURCES, CROPS } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 13, 12);
const built = (level: number) => ({ level, queue: [], headEndsAt: null, ready: {} });
function rich() {
  const s = makeShelter();
  s.base.tutorial = false;
  for (const id of Object.keys(RESOURCES)) s.storage.add(id as keyof typeof RESOURCES, 500);
  return s;
}

test('медпункт закрыт до станка ур. 2', () => {
  const s = rich();
  s.base.buildings.assembly_rig = built(1);
  assert.deepEqual(canBuild(s.base, s.storage, 'medbay', T0), { ok: false, reason: 'requires' });
  s.base.buildings.assembly_rig = built(2);
  assert.equal(canBuild(s.base, s.storage, 'medbay', T0).ok, true);
});

test('камнерезка ур. 2 делает блок за 200 с', () => {
  const s = rich();
  s.base.buildings.stonecutter = built(2);
  assert.equal(enqueue(s.base, s.storage, 'res_blocks', 1, T0).ok, true);
  assert.equal(schedule(s.base, 'stonecutter', T0)[0].endsAt, T0 + 200_000);
});

test('у каждого рецепта есть постройка и достижимый уровень', () => {
  for (const [id, r] of Object.entries(RECIPES)) {
    const levels = BUILDINGS[r.building]?.length ?? 0;
    assert.ok(levels >= (r.level ?? 1), id);
  }
});

test('медпункт и кухня: рецепты этапа 2', () => {
  const s = rich();
  s.base.buildings.medbay = built(1);
  s.base.buildings.kitchen = built(1);
  s.base.masters = { medbay: 1 };
  for (const id of ['med_kit', 'med_tonic', 'med_bandage_bay', 'food_carrot_salad', 'food_corn_porridge', 'food_pumpkin_stew'] as const)
    assert.deepEqual(canEnqueue(s.base, s.storage, id, 1, T0), { ok: true }, id);
  assert.deepEqual(RECIPES.med_bandage_bay.gives.items, { med_bandage: 5 });
});

test('культуры этапа 2: семена продаются, урожай по таблице', () => {
  for (const [crop, seed, price, sec, item, n] of [
    ['corn', 'seed_corn', 10, 3600, 'crop_corn', 3],
    ['pumpkin', 'seed_pumpkin', 25, 14400, 'crop_pumpkin', 1],
    ['chamomile', 'seed_chamomile', 12, 5400, 'herb_chamomile', 2],
    ['rapeseed', 'seed_rapeseed', 14, 7200, 'crop_rapeseed', 3],
    ['pepper', 'seed_pepper', 16, 7200, 'crop_pepper', 3],
  ] as const) {
    const c = CROPS[crop];
    assert.deepEqual([c.seed, c.ms, c.yield, RESOURCES[seed].buy], [seed, sec * 1000, { [item]: n }, price]);
  }
});
