import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CYCLE_MS, DAY_MS, EPOCH, NIGHT_MS, TWILIGHT_MS, dayTime, minutesLeft, nextNights } from '../src/sim/clock.ts';

const MIN = 60_000;

test('сутки: 90 минут день, 40 ночь, общие для всех', () => {
  assert.equal(CYCLE_MS, 130 * MIN);
  const noon = dayTime(EPOCH + 45 * MIN);
  assert.equal(noon.night, false);
  assert.equal(noon.left, 45 * MIN);
  assert.equal(noon.dark, 0);
  assert.equal(noon.golden, 0);
  const mid = dayTime(EPOCH + DAY_MS + 20 * MIN);
  assert.equal(mid.night, true);
  assert.equal(mid.left, 20 * MIN);
  assert.equal(mid.dark, 1);
  // следующие сутки повторяют первые; до точки отсчёта — тоже
  assert.deepEqual(dayTime(EPOCH + 45 * MIN + CYCLE_MS * 7), noon);
  assert.deepEqual(dayTime(EPOCH + 45 * MIN - CYCLE_MS * 3), noon);
});

test('закат и рассвет — плавно за минуту, вокруг границы', () => {
  const at = (ms: number) => dayTime(EPOCH + ms).dark;
  assert.equal(at(DAY_MS - TWILIGHT_MS), 0);
  assert.ok(Math.abs(at(DAY_MS) - 0.5) < 1e-9);
  assert.equal(at(DAY_MS + TWILIGHT_MS), 1);
  assert.ok(at(DAY_MS - 10_000) > 0 && at(DAY_MS - 10_000) < 0.5);
  assert.equal(at(CYCLE_MS - TWILIGHT_MS), 1);
  assert.ok(Math.abs(at(CYCLE_MS) - 0.5) < 1e-9);
  assert.equal(at(CYCLE_MS + TWILIGHT_MS), 0);
  // темнота не скачет ни в одной точке суток
  let prev = at(0);
  for (let t = 1000; t <= CYCLE_MS * 2; t += 1000) {
    const d = at(t);
    assert.ok(Math.abs(d - prev) < 0.05, `скачок в ${t}`);
    prev = d;
  }
});

test('золотой свет у рассвета и заката', () => {
  assert.ok(dayTime(EPOCH + 1000).golden > 0.99);
  assert.ok(dayTime(EPOCH + DAY_MS - 1000).golden > 0.99);
  assert.equal(dayTime(EPOCH + DAY_MS / 2).golden, 0);
});

test('расписание ночей и подпись времени', () => {
  const now = EPOCH + 10 * MIN;
  assert.deepEqual(nextNights(now, 2), [EPOCH + DAY_MS, EPOCH + DAY_MS + CYCLE_MS]);
  // ночью первая в списке — следующая, а не текущая
  assert.equal(nextNights(EPOCH + DAY_MS + MIN, 1)[0], EPOCH + DAY_MS + CYCLE_MS);
  assert.equal(minutesLeft(47 * MIN - 1), '47 мин');
  assert.equal(minutesLeft(5000), '1 мин');
  assert.equal(NIGHT_MS, 40 * MIN);
});
