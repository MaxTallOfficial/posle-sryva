// Здоровье (sim/health.ts): кровотечение, лечение, значения для экрана.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { makeHealth, hurt, heal, tickHealth, screenHealth } from '../src/sim/index.ts';

const run = (h: ReturnType<typeof makeHealth>, sec: number) => { for (let i = 0; i < sec * 10; i++) tickHealth(h, 0.1); };
const near = (a: number, b: number) => assert.ok(Math.abs(a - b) < 1e-6, `${a} ≠ ${b}`);

test('кровотечение: 1 в секунду 10 секунд, повторный удар продлевает, не складывается', () => {
  const h = makeHealth();
  hurt(h, 12, true);
  run(h, 4);
  near(h.hp, 84);
  hurt(h, 0, true);
  run(h, 20);
  near(h.hp, 74);
  assert.equal(screenHealth(h).bleeding, false);
});

test('бинт снимает кровь сразу и даёт +10 за 5 с; аптечка +50 за 3 с, не выше 100', () => {
  const h = makeHealth();
  hurt(h, 40, true);
  heal(h, 'bandage');
  assert.equal(screenHealth(h).bleeding, false);
  run(h, 2.5);
  near(h.hp, 65);
  run(h, 3);
  near(h.hp, 70);
  heal(h, 'medkit');
  run(h, 5);
  near(h.hp, 100);
});

test('экран: насыщенность равна доле здоровья; мёртвый не лечится', () => {
  const h = makeHealth();
  hurt(h, 75);
  assert.equal(screenHealth(h).saturation, 0.25);
  hurt(h, 100, true);
  heal(h, 'medkit');
  run(h, 3);
  assert.equal(h.hp, 0);
});
