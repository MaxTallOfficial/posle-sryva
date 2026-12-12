// Задания этапа 2 (ТЗ этапа 2, раздел 4): поручения, неделя.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, makeShelter, parseShelter, serializeShelter, MAP_POINTS, NODES, STEPS, TASK_MS, weekStart, type Shelter } from '../src/sim/index.ts';

// понедельник 14 декабря 2026, 05:00 МСК
const MON = Date.UTC(2026, 11, 14, 2);
const T0 = MON + 3600_000;

const ready = (): Shelter => {
  const s = makeShelter(7);
  s.progress.step = STEPS.length;
  act(s, { t: 'sync' }, T0);
  return s;
};
/** поручение нужного шаблона, чтобы не зависеть от случайного выбора */
const give = (s: Shelter, tpl: string, need: number) => { s.tasks.slots[0] = { tpl, need, done: 0, at: T0 }; };

test('до конца обучения поручений нет; потом одно сразу и по одному каждые 8 часов, не больше трёх', () => {
  const s = makeShelter(7);
  act(s, { t: 'sync' }, T0);
  assert.equal(s.tasks.slots.length, 0);
  const r = ready();
  assert.equal(r.tasks.slots.length, 1);
  act(r, { t: 'sync' }, T0 + TASK_MS - 1);
  assert.equal(r.tasks.slots.length, 1);
  act(r, { t: 'sync' }, T0 + TASK_MS * 9);
  assert.equal(r.tasks.slots.length, 3);
  assert.equal(new Set(r.tasks.slots.map((t) => t.tpl)).size, 3);
  assert.equal(r.tasks.nextAt, 0);
});

test('засчитывается сделанное после выдачи; награда на склад, +200 очков, таймер идёт снова', () => {
  const s = ready();
  give(s, 't_harvest', 1);
  assert.equal(act(s, { t: 'task_claim', tpl: 't_harvest' }, T0).t, 'task_claim');
  assert.equal(s.tasks.week.points, 0, 'не сделано — не выдаётся');
  s.beds.set('1', { crop: 'potato', readyAt: T0, at: { i: 0, j: 0, rot: 0 } } as never);
  act(s, { t: 'harvest', id: '1' }, T0 + 1000);
  assert.equal(s.tasks.slots[0].done, 1);
  const credits = s.credits;
  act(s, { t: 'task_claim', tpl: 't_harvest' }, T0 + 2000);
  assert.equal(s.tasks.slots.length, 0);
  assert.equal(s.credits, credits + 30);
  assert.equal(s.storage.count('seed_potato') >= 6, true);
  assert.equal(s.tasks.week.points, 200);
  assert.equal(s.tasks.nextAt, T0 + TASK_MS, 'таймер уже шёл — не сбивается');
});

test('дела недели дают очки один раз; ступень забирается один раз', () => {
  const s = ready();
  for (let i = 0; i < 4; i++) act(s, { t: 'fight_start' }, T0 + i * 10_000), act(s, { t: 'fight_end', wear: { weapon1: 0, weapon2: 0, armor: 0 }, used: {}, dead: false }, T0 + i * 10_000 + 5000);
  assert.equal(s.tasks.week.points, 150);
  s.tasks.week.points = 200;
  act(s, { t: 'week_claim', step: 0 }, T0 + 60_000);
  act(s, { t: 'week_claim', step: 0 }, T0 + 60_000);
  assert.equal(s.storage.count('res_planks'), 20);
  act(s, { t: 'week_claim', step: 1 }, T0 + 60_000);
  assert.equal(s.storage.count('med_bandage'), 0, 'очков на вторую ступень не хватает');
});

test('в понедельник очки обнуляются, прошлую неделю можно забрать до среды', () => {
  const s = ready();
  assert.equal(weekStart(T0), MON);
  assert.equal(weekStart(MON - 1), MON - 7 * 86_400_000);
  s.tasks.week.points = 500;
  act(s, { t: 'sync' }, MON + 7 * 86_400_000 + 1000);
  assert.equal(s.tasks.week.points, 0);
  act(s, { t: 'week_claim', step: 0, prev: true }, MON + 8 * 86_400_000);
  assert.equal(s.storage.count('res_planks'), 20);
  act(s, { t: 'week_claim', step: 1, prev: true }, MON + 9 * 86_400_000 + 1000);
  assert.equal(s.storage.count('med_bandage'), 0, 'после среды пропало');
});

test('запись помнит задания', () => {
  const s = ready();
  s.tasks.week.points = 500;
  s.tasks.week.claimed = [0, 1];
  const r = parseShelter(serializeShelter(s), T0);
  assert.ok(r.ok);
  assert.deepEqual(r.shelter.tasks, s.tasks);
});

test('рубить и камень засчитывают добычу работников; когда добыть нечем — поручения нет', () => {
  const s = ready();
  give(s, 't_chop', 6);
  s.tasks.slots.push({ tpl: 't_stone', need: 20, done: 0, at: T0 });
  s.staff.push({ id: 'w1', role: 'worker_woodcutter', level: 1, at: 'reserve', k: 1, chargeUntil: 0, since: T0, pile: { res_logs: 65 } });
  s.staff.push({ id: 'w2', role: 'worker_mason', level: 1, at: 'reserve', k: 1, chargeUntil: 0, since: T0, pile: { res_stone: 7 } });
  act(s, { t: 'collect_worker', id: 'w1' }, T0 + 1000);
  act(s, { t: 'collect_worker', id: 'w2' }, T0 + 1000);
  assert.deepEqual(s.tasks.slots.map((x) => [x.tpl, x.done]), [['t_chop', 3], ['t_stone', 7]]);
  s.staff = [];
  for (const p of MAP_POINTS) if ('res_logs' in NODES[p.def].yield || 'res_stone' in NODES[p.def].yield) s.nodes.set(p.id, { def: p.def, left: 0, progress: 0, given: {} });
  act(s, { t: 'sync' }, T0 + TASK_MS * 9);
  assert.equal(s.tasks.slots.some((x) => x.tpl === 't_chop' || x.tpl === 't_stone'), false);
});
