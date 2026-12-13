// Поведение машин (sim/enemyAi.ts): зрение и слух, погоня, замах, рывок, одна атака за раз.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ENEMIES, makeMachine, makeDirector, tickDirector, stepMachine, notices, type Hero, type Machine, type Director, type Enemy, makeHealth, tickHealth, poison, poisonSpeed } from '../src/sim/index.ts';

const hero = (x: number, z: number, o: Partial<Hero> = {}): Hero => ({ x, z, moving: false, crouch: false, visible: true, ...o });
const mower = ENEMIES.mower;

function run(m: Machine, def: Enemy, h: Hero, d: Director, sec: number): number {
  let dmg = 0;
  for (let i = 0; i < sec * 20; i++) { tickDirector(d, 0.05); dmg += stepMachine(m, def, h, d, 0.05); }
  return dmg;
}

test('зрение 9 м и 90°, слух идущего 6 м, пригнувшегося 2 м, стоящего не слышно', () => {
  const m = makeMachine(1, { x: 0, z: 0 });
  assert.equal(notices(m, mower, hero(0, 8)), true);
  assert.equal(notices(m, mower, hero(0, 10)), false);
  assert.equal(notices(m, mower, hero(0, -5)), false);
  assert.equal(notices(m, mower, hero(0, -5, { moving: true })), true);
  assert.equal(notices(m, mower, hero(0, -5, { moving: true, crouch: true })), false);
  assert.equal(notices(m, mower, hero(0, 8, { visible: false })), false);
  m.broken = { sensor: true };
  assert.equal(notices(m, mower, hero(0, 8)), false);
});

test('замечает, замахивается не меньше 0,8 с и бьёт; потом пауза', () => {
  const m = makeMachine(1, { x: 0, z: 0 });
  const d = makeDirector();
  const h = hero(0, 1);
  assert.equal(run(m, mower, h, d, 0.7), 0);
  assert.equal(run(m, mower, h, d, 0.3), 12);
  assert.equal(m.mode, 'pause');
  assert.equal(run(m, mower, h, d, 1), 0);
});

test('рывок по прямой: шаг в сторону во время замаха спасает', () => {
  const d = makeDirector();
  const stay = makeMachine(1, { x: 0, z: 0 });
  assert.equal(run(stay, mower, hero(0, 4), d, 2), 12);
  const miss = makeMachine(2, { x: 0, z: 0 });
  const d2 = makeDirector();
  run(miss, mower, hero(0, 4), d2, 0.2);
  assert.equal(miss.mode, 'windup');
  assert.equal(run(miss, mower, hero(3, 3), d2, 1.6), 0);
});

test('замахивается по герою только одна', () => {
  const d = makeDirector();
  const a = makeMachine(1, { x: 0, z: 0 });
  const b = makeMachine(2, { x: 0, z: 2 }, { x: 0, z: -1 });
  const h = hero(0, 1);
  run(a, mower, h, d, 0.2);
  run(b, mower, h, d, 0.2);
  assert.equal(a.mode, 'windup');
  assert.equal(b.mode, 'chase');
});

test('облако опрыскивателя: 2 с по 6 в секунду, травит; отравленного новым не поливает', () => {
  const m = makeMachine(1, { x: 0, z: 0 });
  const d = makeDirector();
  const h = hero(0, 4);
  const hp = makeHealth();
  let dmg = 0;
  for (let i = 0; i < 80; i++) { tickDirector(d, 0.05); tickHealth(hp, 0.05); dmg += stepMachine(m, ENEMIES.sprayer, { ...h, poisoned: hp.poisonLeft > 0 }, d, 0.05); if (m.poison) poison(hp, m.poison); }
  assert.ok(Math.abs(dmg - 12) < 0.4, String(dmg));
  assert.ok(hp.poisonLeft > 0);
  assert.equal(poisonSpeed(hp), 1 / 1.5);
  run(m, ENEMIES.sprayer, hero(0, 4, { poisoned: true }), d, 5);
  assert.notEqual(m.mode, 'windup');
});

test('бросает погоню без видимости и возвращается на место', () => {
  const m = makeMachine(1, { x: 0, z: 0 });
  const d = makeDirector();
  run(m, mower, hero(0, 7), d, 0.5);
  assert.equal(m.mode, 'chase');
  run(m, mower, hero(0, 30, { visible: false }), d, 14);
  assert.equal(m.mode, 'idle');
  assert.ok(Math.hypot(m.x, m.z) < 0.4);
});

test('сломанные колёса: ход и разворот вдвое медленнее', () => {
  const after = (broken: boolean) => {
    const m = makeMachine(0, { x: 0, z: 0 }, { x: 0, z: 1 });
    m.mode = 'chase';
    if (broken) m.broken = { drive: true };
    const hero = { x: 7, z: 0, moving: true, crouch: false, visible: true };
    stepMachine(m, ENEMIES.mower, hero, makeDirector(), 0.5);
    return Math.atan2(m.face.x, m.face.z);
  };
  assert.ok(Math.abs(after(true) - after(false) / 2) < 1e-6);
});
