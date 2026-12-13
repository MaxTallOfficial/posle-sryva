// Цель кнопки действия (sim/pick.ts, ТЗ кнопки действия 3.1): балл, радиус, приоритеты, гистерезис, работа.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { pickTarget, type PickCandidate, type PickOpts } from '../src/sim/pick.ts';

const o: PickOpts = { hero: { x: 0, z: 0 }, face: { x: 0, z: 1 }, radius: 3 };
/** Вещь в edge метрах под углом deg от взгляда героя. */
const at = (id: string, edge: number, deg = 0, rank = 5): PickCandidate =>
  ({ id, rank, edge, x: edge * Math.sin((deg * Math.PI) / 180), z: edge * Math.cos((deg * Math.PI) / 180) });
const id = (list: PickCandidate[], more: Partial<PickOpts> = {}) => pickTarget(list, { ...o, ...more })?.id ?? null;

test('пусто и дальше радиуса — цели нет', () => {
  assert.equal(id([]), null);
  assert.equal(id([at('a', 3.01)]), null);
  assert.equal(id([at('a', 3)]), 'a');
});

test('балл: впереди без надбавки, сбоку +1 м, сзади +2 м', () => {
  assert.equal(id([at('ahead', 1.5), at('behind', 1, 180)]), 'ahead');
  assert.equal(id([at('ahead', 2.5), at('side', 1.4, 90)]), 'side');
  assert.equal(id([at('ahead', 2.3), at('side', 1.4, 90)]), 'ahead');
  assert.equal(id([at('ahead', 2.9), at('behind', 1, 180)]), 'ahead');
});

test('приоритет класса важнее балла', () => {
  assert.equal(id([at('tree', 0.5, 0, 5), at('body', 2.8, 180, 3)]), 'body');
  assert.equal(id([at('tree', 0.5, 0, 5), at('far', 3.5, 0, 1)]), 'tree');
});

test('гистерезис: другая отбирает цель, только если лучше на 0,5', () => {
  assert.equal(id([at('a', 2), at('b', 1.6)], { held: 'a' }), 'a');
  assert.equal(id([at('a', 2), at('b', 1.5)], { held: 'a' }), 'b');
});

test('цель держится до радиуса + 0,5 м', () => {
  assert.equal(id([at('a', 3.5)], { held: 'a' }), 'a');
  assert.equal(id([at('a', 3.51)], { held: 'a' }), null);
  assert.equal(id([at('a', 3.4), at('b', 3)], { held: 'a' }), 'a');
  assert.equal(id([at('a', 3.5), at('b', 2.9)], { held: 'a' }), 'b');
});

test('класс выше отбирает цель сразу, ниже — не отбирает', () => {
  assert.equal(id([at('a', 1, 0, 5), at('b', 2, 0, 3)], { held: 'a' }), 'b');
  assert.equal(id([at('a', 3.2, 0, 5), at('b', 1, 0, 6)], { held: 'a' }), 'a');
});

test('пока герой работает, цель не меняется; пропала — обычный выбор', () => {
  assert.equal(id([at('a', 8, 180, 7), at('b', 1, 0, 3)], { held: 'a', busy: true }), 'a');
  assert.equal(id([at('b', 1)], { held: 'a', busy: true }), 'b');
});
