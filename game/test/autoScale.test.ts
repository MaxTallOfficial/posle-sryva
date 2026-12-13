import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createAutoScale } from '../src/autoScale.ts';

/** гоняет кадры по dt(плотность) и возвращает плотность в конце */
function run(frameMs: (ratio: number) => number, frames = 3000) {
  const push = createAutoScale([2, 1.5, 1.25, 1], 1000 / 60);
  let ratio = 2;
  for (let i = 0; i < frames; i++) ratio = push(frameMs(ratio)) ?? ratio;
  return ratio;
}

test('кадры успевают — разрешение не трогаем', () => {
  assert.equal(run(() => 16.7), 2);
});

test('тормозит GPU — понижаем, пока не станет хватать', () => {
  assert.equal(run((r) => Math.max(16.7, 8 * r * r)), 1.5);
});

test('понижение не помогает (тормозит процессор) — возвращаем как было', () => {
  assert.equal(run(() => 40), 2);
});

test('долгие паузы (скрытая вкладка) не считаются', () => {
  assert.equal(run(() => 1000), 2);
});
