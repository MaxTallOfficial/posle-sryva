import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, makeShelter, wares } from '../src/sim/index.ts';
import { canEatItem, hungerCross, nextMeal } from '../src/ui/hungerRule.ts';

test('уведомление: один раз ниже 30, снова — только после 50', () => {
  let armed = true;
  const said = [45, 30, 29.9, 12, 40, 20, 50, 29].map((food) => {
    const r = hungerCross(armed, food);
    armed = r.armed;
    return r.notify;
  });
  assert.deepEqual(said, [false, false, true, false, false, false, false, true]);
});

test('«Съесть» на карточке есть только у того, что сим съест; проверка склад не тратит', () => {
  const s = makeShelter();
  assert.equal(nextMeal(s), null);
  s.food = 45;
  s.storage.addAll({ food_canned: 3, crop_potato: 2 });
  assert.equal(nextMeal(s), 'food_canned');
  assert.equal(canEatItem(s, 'food_canned'), true);
  assert.equal(s.storage.count('food_canned'), 3);
  assert.equal(s.food, 45);
  act(s, { t: 'home_eat' }, 0);
  assert.equal(s.food, 65);
});

test('консервы за 30 кредитов продаёт торговый терминал', () => {
  assert.deepEqual(wares().find((w) => w.id === 'food_canned'), { id: 'food_canned', price: 30 });
});
