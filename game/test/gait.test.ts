import { test } from 'node:test';
import assert from 'node:assert/strict';
import { stickPace, runShare } from '../src/sim/gait.ts';

const SPEED = 3.6;

test('неполное отклонение стика — шаг, а не замедленный бег', () => {
  for (const mag of [0.2, 0.4, 0.6, 0.74]) assert.equal(runShare(stickPace(mag) * SPEED), 0, `mag ${mag}`);
});

test('стик до упора — бег в полную скорость', () => {
  assert.equal(stickPace(1), 1);
  assert.equal(runShare(stickPace(1) * SPEED), 1);
});

test('у порога бега нет медленного бега: от 0,75 сразу быстрый', () => {
  assert.ok(stickPace(0.76) * SPEED >= 2.8);
  assert.equal(runShare(stickPace(0.76) * SPEED), 1);
});

test('в мёртвой зоне стоим, шаг растёт с отклонением', () => {
  assert.equal(stickPace(0.1), 0);
  assert.ok(stickPace(0.3) < stickPace(0.7));
  assert.ok(stickPace(0.2) * SPEED >= 0.8);
});
