// Календарь заходов (sim/calendar.ts).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { CALENDAR, RESOURCES, act, calendarView, gameDay, makeShelter, parseShelter, serializeShelter } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 12, 12);
const DAY = 86_400_000;

test('28 наград, все вещи есть в игре', () => {
  assert.equal(CALENDAR.length, 28);
  for (const r of CALENDAR) for (const id of Object.keys(r.items ?? {})) assert.ok(Object.hasOwn(RESOURCES, id), id);
});

test('день меняется в 05:00 МСК; одна награда в день; пропуск не обнуляет', () => {
  assert.equal(gameDay(Date.UTC(2026, 11, 12, 1, 59)) + 1, gameDay(Date.UTC(2026, 11, 12, 2, 0)));
  const s = makeShelter();
  const credits = s.credits;
  assert.equal((act(s, { t: 'calendar_claim' }, T0) as { ok: boolean }).ok, true);
  assert.equal(s.credits, credits + 50);
  assert.deepEqual(act(s, { t: 'calendar_claim' }, T0 + 3600_000), { t: 'calendar_claim', ok: false, reason: 'claimed' });
  act(s, { t: 'calendar_claim' }, T0 + 10 * DAY);
  assert.equal(s.storage.count('res_planks'), 10);
  const back = parseShelter(serializeShelter(s), T0);
  assert.ok(back.ok && back.shelter.calendar.n === 2);
});

test('на втором круге краситель и шапка заменяются на кредиты', () => {
  const s = makeShelter();
  s.calendar = { day: 0, n: 28 + 20 };
  assert.deepEqual(calendarView(s, T0).reward, { credits: 200, items: {} });
  s.calendar.n = 28 + 27;
  assert.deepEqual(calendarView(s, T0).reward, { credits: 500, items: {} });
  s.calendar.n = 27;
  assert.equal(calendarView(s, T0).reward.items?.cl_beanie, 1);
});
