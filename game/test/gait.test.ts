import { test } from 'node:test';
import assert from 'node:assert/strict';
import { stickPace, runShare, gaitPhase, gaitCycles } from '../src/sim/gait.ts';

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

test('шаг и бег в одной фазе ног: бег опережает шаг на четверть цикла, туда и обратно', () => {
  assert.equal(gaitPhase('run', 0), 0.25);
  assert.equal(gaitPhase('run', 0.9), 0.15);
  assert.equal(gaitPhase('walk', 0.25), 0);
  assert.equal(gaitPhase('walk', 0.1), 0.85);
});

test('шаг и бег крутят ноги с одной частотой — смесь не расползается', () => {
  for (const speed of [1.2, 2.0, 2.3, 2.6, 3.6]) {
    const c = gaitCycles(speed, runShare(speed), 7 / 6, 0.7);
    assert.ok(c > 0.4 && c < 1.6, `${speed} м/с: ${c} циклов/с`);
  }
  assert.ok(Math.abs(gaitCycles(1.5, 0, 7 / 6, 0.7) - 1 / (7 / 6)) < 1e-9);
  assert.ok(Math.abs(gaitCycles(3.6, 1, 7 / 6, 0.7) - 1 / 0.7) < 1e-9);
});
