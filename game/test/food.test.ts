// Сытость и еда в вылазке (ТЗ — этап 2 беты, 1).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, badAction, makeFight, makeShelter, pickFood, quickKind, report, stepFight, useItem, useRefusal, useSpeed, stock } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 12, 12);
const still = { x: 0, z: 0, moving: false, crouch: false, visible: true };
const run = (f: ReturnType<typeof makeFight>, sec: number) => { for (let i = 0; i < Math.round(sec * 20); i++) stepFight(f, still, 0.05); };
const bag = (items: Record<string, number>) => { const s = makeShelter(); s.storage.addAll(items); return { s, f: makeFight(s, []) }; };

test('сытость 100 тает за 1200 с, потом здоровье убывает на 1 в секунду', () => {
  const { f } = bag({});
  run(f, 600);
  assert.ok(Math.abs(f.health.food - 50) < 0.1);
  run(f, 600);
  assert.ok(f.health.food < 0.1 && f.health.hp > 99);
  run(f, 10);
  assert.ok(Math.abs(f.health.hp - 90) < 0.2);
});

test('картошка: сытость сразу, здоровье за 10 с, две секунды вдвое медленнее, перезарядка общая с бинтом', () => {
  const { s, f } = bag({ food_baked_potato: 1, med_bandage: 1 });
  f.health.food = 50;
  f.health.hp = 50;
  assert.equal(useItem(f, 'food_baked_potato'), true);
  assert.equal(f.health.food, 65);
  assert.equal(useSpeed(f), 0.5);
  assert.equal(useItem(f, 'med_bandage'), false);
  run(f, 1.9);
  assert.equal(useSpeed(f), 0.5);
  run(f, 0.2);
  assert.equal(useSpeed(f), 1);
  run(f, 9);
  assert.ok(Math.abs(f.health.hp - 55) < 0.2);
  assert.equal(useItem(f, 'med_bandage'), true);
  assert.equal(badAction({ t: 'fight_end', ...report(f) }), null);
  act(s, { t: 'fight_end', ...report(f) }, T0);
  assert.equal(s.storage.count('food_baked_potato'), 0);
});

test('сытым и здоровым есть незачем; чужое не съесть', () => {
  const { f } = bag({ food_baked_potato: 1, med_bandage: 1, res_iron: 1 });
  assert.equal(useItem(f, 'food_baked_potato'), false);
  assert.equal(useItem(f, 'med_bandage'), false);
  assert.equal(useItem(f, 'res_iron'), false);
  assert.equal(stock(f, 'food_baked_potato'), 1);
});

test('«Поесть» берёт самое лёгкое, что закрывает нехватку, иначе самое сытное', () => {
  const { f } = bag({ food_baked_potato: 1, food_canned: 1 });
  f.health.food = 84;
  assert.equal(pickFood(f), 'food_canned');
  f.health.food = 90;
  assert.equal(pickFood(f), 'food_baked_potato');
  f.health.food = 25;
  assert.equal(pickFood(f), 'food_canned');
  assert.equal(pickFood(bag({}).f), null);
});

test('бодрящий состав: сытость тает в 0,7 раза, повтор продлевает до 600 с, не складывается', () => {
  const { f } = bag({ med_tonic: 2 });
  assert.equal(useItem(f, 'med_tonic'), true);
  run(f, 120);
  assert.ok(Math.abs(f.health.food - 93) < 0.2);
  assert.equal(useItem(f, 'med_tonic'), true);
  assert.equal(f.health.buffs.hunger_slow, 600);
});

test('ромашка в быстрый слот не идёт', () => {
  assert.equal(quickKind('herb_chamomile'), null);
});

test('аптечка применяется 4 с, и всё это время другое не применить; отказ называет причину', () => {
  const { f } = bag({ med_kit: 2, food_baked_potato: 1 });
  assert.equal(useRefusal(f, 'med_kit'), 'full_hp');
  assert.equal(useRefusal(f, 'food_baked_potato'), 'full');
  f.health.hp = 20;
  assert.equal(useRefusal(f, 'med_kit'), null);
  assert.equal(useItem(f, 'med_kit'), true);
  run(f, 3.5);
  assert.equal(useSpeed(f), 0.5);
  assert.equal(useItem(f, 'med_kit'), false);
  run(f, 0.6);
  assert.equal(useSpeed(f), 1);
  assert.equal(useItem(f, 'med_kit'), true);
});
