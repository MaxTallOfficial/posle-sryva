import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, badAction, RESOURCES, makeFight, makeShelter, parseShelter, serializeShelter, workPace, report, type ResourceId, type Shelter } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 14, 12);
/** игрок после обучения и льготных 20 минут */
function hungry(food = 100): Shelter {
  const s = makeShelter();
  s.base.tutorial = false;
  s.played = 1200;
  s.food = food;
  return s;
}
const tick = (s: Shelter, sec: number) => { for (let t = 0; t < sec; t += 20) act(s, { t: 'home_tick', sec: 20 }, T0 + t * 1000); };

test('дома 1 единица за 60 секунд', () => {
  const s = hungry();
  tick(s, 600);
  assert.equal(Math.round(s.food), 90);
});

test('в обучении и первые 20 минут не тратится', () => {
  const s = makeShelter();
  s.food = 100;
  tick(s, 600);
  assert.equal(s.food, 100);
  s.base.tutorial = false;
  s.played = 0;
  tick(s, 1200);
  assert.equal(s.food, 100);
  tick(s, 600);
  assert.equal(Math.round(s.food), 90);
});

test('темп руками: сыт быстрее на 15 %, голоден медленнее в 1,5 раза', () => {
  assert.equal(workPace(70), 0.85);
  assert.equal(workPace(69), 1);
  assert.equal(workPace(30), 1);
  assert.equal(workPace(29), 1.5);
});

test('«Поесть»: самое лёгкое, что закрывает нехватку; боевое блюдо не берёт; без готового — сырая картошка', () => {
  const s = hungry(80);
  s.storage.addAll({ food_carrot_salad: 1, food_pumpkin_stew: 1 });
  act(s, { t: 'home_eat' }, T0);
  assert.equal(s.food, 100);
  assert.equal(s.storage.count('food_pumpkin_stew'), 0);
  const r = hungry(10);
  r.storage.addAll({ crop_potato: 2 });
  act(r, { t: 'home_eat' }, T0);
  assert.equal(r.food, 16);
  assert.equal(r.storage.count('crop_potato'), 1);
  const full = hungry(100);
  full.storage.addAll({ food_carrot_salad: 1 });
  act(full, { t: 'home_eat' }, T0);
  assert.equal(full.storage.count('food_carrot_salad'), 1);
});

test('вылазка начинается с домашней сытостью, но не ниже 30; после смерти дома 50', () => {
  const s = hungry(10);
  assert.equal(makeFight(s, []).health.food, 30);
  assert.equal(makeFight(hungry(64), []).health.food, 64);
  const f = makeFight(s, []);
  act(s, { t: 'fight_end', ...report(f), dead: true }, T0);
  assert.equal(s.food, 50);
  f.health.food = 72;
  act(s, { t: 'fight_end', ...report(f) }, T0);
  assert.equal(s.food, 72);
  f.health.food = 3;
  act(s, { t: 'fight_end', ...report(f) }, T0);
  assert.equal(s.food, 30);
});

test('сытость и наигранное время переживают запись; старая запись — сыт', () => {
  const s = hungry(41);
  const r = parseShelter(serializeShelter(s), T0);
  assert.ok(r.ok);
  assert.deepEqual([r.shelter.food, r.shelter.played], [41, 1200]);
  const full = makeShelter();
  full.food = 100;
  const old = parseShelter(serializeShelter(full), T0);
  assert.ok(old.ok);
  assert.deepEqual([old.shelter.food, old.shelter.played], [100, 0]);
});


test('еда с первых минут: новая игра — 45, в ящике 3 банки, «Поесть» даёт 65, терминал продаёт за 30', () => {
  const s = makeShelter();
  assert.equal(s.food, 45);
  act(s, { t: 'find', what: 'toolbox' }, T0);
  assert.ok(s.storage.count('food_canned') >= 3);
  act(s, { t: 'home_eat' }, T0);
  assert.equal(s.food, 65);
  assert.equal(RESOURCES.food_canned.buy, 30);
});

test('«Съесть» на складе: берём именно выбранное, блюдо с бонусом тоже; не еду и пустое — нет', () => {
  const s = hungry(10);
  s.storage.addAll({ food_carrot_salad: 1, food_canned: 1, crop_potato: 1, res_planks: 1 });
  assert.equal(badAction({ t: 'home_eat', item: 'crop_potato' }), null);
  // выбрано более сытное, чем взял бы сам
  s.storage.addAll({ food_pumpkin_stew: 1 });
  act(s, { t: 'home_eat', item: 'food_pumpkin_stew' }, T0);
  assert.equal(s.storage.count('food_pumpkin_stew'), 0);
  assert.equal(s.storage.count('food_carrot_salad'), 1);
  s.food = 10;
  act(s, { t: 'home_eat', item: 'crop_potato' }, T0);
  assert.equal(s.storage.count('crop_potato'), 0);
  const food = s.food;
  act(s, { t: 'home_eat', item: 'res_planks' }, T0);
  act(s, { t: 'home_eat', item: 'food_pumpkin_stew' }, T0);
  assert.equal(s.food, food);
  assert.equal(s.storage.count('res_planks'), 1);
  assert.notEqual(badAction({ t: 'home_eat', item: 'нет такого' }), null);
});
