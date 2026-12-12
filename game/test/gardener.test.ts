// Огородник этапа 2 (ТЗ этапа 2, 3, п. 9): до 4 грядок в кольце, те же семена, урожай в кучку.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, makeShelter, parseShelter, serializeShelter, gardenerDue, CROPS, type Shelter } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 13, 12);
const H = 3600_000;
const ms = CROPS.potato.ms;
const per = Object.values(CROPS.potato.yield)[0]!;

function garden(beds: number, seeds: number): Shelter {
  const s = makeShelter();
  s.base.tutorial = false;
  s.storage.addAll({ seed_potato: seeds, bat_lead: 5 });
  for (let i = 1; i <= beds; i++) {
    s.beds.set(String(i), { crop: 'potato', readyAt: T0 + ms });
    s.places.set('bed.' + i, { i, j: 0, rot: 0 });
  }
  s.staff.push({ id: 'w1', role: 'worker_gardener', level: 1, at: 'reserve', k: 1, chargeUntil: 0, since: T0, pile: {} });
  return s;
}
const post = (s: Shelter) => {
  assert.equal((act(s, { t: 'post_worker', id: 'w1', place: { i: 0, j: 0, rot: 0 } }, T0) as { ok: boolean }).ok, true);
  act(s, { t: 'charge_worker', id: 'w1' }, T0);
};

test('без грядок рядом огородника не поставить', () => {
  const s = garden(0, 0);
  assert.equal((act(s, { t: 'post_worker', id: 'w1', place: { i: 0, j: 0, rot: 0 } }, T0) as { reason?: string }).reason, 'too_far');
});

test('собирает в кучку, сажает те же семена, ведёт не больше четырёх грядок', () => {
  const s = garden(5, 4);
  post(s);
  assert.equal(gardenerDue(s, T0), false);
  assert.equal(gardenerDue(s, T0 + ms), true);
  act(s, { t: 'sync' }, T0 + 2 * ms + 1);
  const pile = s.staff[0].pile;
  assert.equal(Object.values(pile)[0], 8 * per, 'две жатвы с четырёх грядок: четырёх семян хватило на один пересев');
  assert.equal(s.storage.count('seed_potato'), 0);
  assert.equal(s.beds.get('1')!.crop, null, 'семена кончились — грядка пустая');
  assert.equal(s.beds.get('5')!.crop, 'potato', 'пятая не его');
  // семена появились — сажает то, что росло, с этого момента
  s.storage.add('seed_potato', 1);
  act(s, { t: 'sync' }, T0 + 3 * ms);
  assert.equal([...s.beds.values()].filter((b) => b.crop && b.readyAt === T0 + 4 * ms).length, 1);
});

test('без заряда грядки не трогает; запись помнит, что росло', () => {
  const s = garden(1, 2);
  post(s);
  act(s, { t: 'sync' }, T0 + 30 * H);
  const r = parseShelter(serializeShelter(s), T0 + 30 * H);
  assert.ok(r.ok);
  assert.equal(r.shelter.beds.get('1')!.last, 'potato');
  s.storage.add('seed_potato', 1);
  act(s, { t: 'sync' }, T0 + 40 * H);
  assert.equal(s.storage.count('seed_potato'), 1);
});
