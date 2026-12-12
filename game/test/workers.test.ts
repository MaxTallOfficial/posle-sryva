// Работники этапа 2 (ТЗ этапа 2, раздел 3): сборка, заряд, кучка, места, разбор.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, makeShelter, parseShelter, serializeShelter, enqueue, MAP_POINTS, NODES, type Shelter, type ResourceId } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 13, 12);
const H = 3600_000;
const built = (level: number) => ({ level, queue: [], headEndsAt: null, ready: {} });
function rich(): Shelter {
  const s = makeShelter();
  s.base.tutorial = false;
  s.base.buildings.assembly_rig = built(1);
  for (const id of ['part_frame_1', 'part_drive_1', 'part_control_1', 'res_planks', 'res_blocks', 'res_iron', 'res_lead', 'res_copper', 'core_simple', 'bat_lead'] as ResourceId[]) s.storage.add(id, 500);
  return s;
}
const ok = (r: unknown) => (r as { ok: boolean }).ok;
const why = (r: unknown) => (r as { reason?: string }).reason;
/** клетка двора на расстоянии около d метров от ближайшего дерева */
function cellAt(d: number) {
  const trees = MAP_POINTS.filter((p) => 'res_logs' in NODES[p.def].yield);
  let best = { i: 0, j: 0, rot: 0 }, err = Infinity;
  for (let i = -40; i < 40; i++) for (let j = -40; j < 40; j++) {
    const at = spotAt({ i, j });
    if (Math.abs(at[0]) > 30 || Math.abs(at[1]) > 30) continue;
    const near = Math.min(...trees.map((p) => Math.hypot(p.at[0] - at[0], p.at[1] - at[1])));
    if (Math.abs(near - d) < err) { err = Math.abs(near - d); best = { i, j, rot: 0 }; }
  }
  return best;
}
import { spotAt } from '../src/sim/plots.ts';

function woodcutter(s: Shelter) {
  assert.equal(ok(act(s, { t: 'assemble', role: 'worker_woodcutter' }, T0)), true);
  assert.equal(ok(act(s, { t: 'assembled' }, T0 + 2 * H)), true);
  return s.staff.at(-1)!;
}

test('станок делает одно дело за раз; кузнец без кузницы закрыт', () => {
  const s = rich();
  assert.equal(why(act(s, { t: 'assemble', role: 'worker_smith' }, T0)), 'no_workshop');
  assert.equal(why(act(s, { t: 'assemble', role: 'worker_gardener' }, T0)), 'low_rig');
  assert.equal(ok(act(s, { t: 'assemble', role: 'worker_woodcutter' }, T0)), true);
  assert.equal(why(act(s, { t: 'assemble', role: 'worker_mason' }, T0)), 'busy');
  assert.equal(why(act(s, { t: 'assembled' }, T0 + H)), 'not_ready');
  assert.equal(ok(act(s, { t: 'assembled' }, T0 + 2 * H)), true);
  assert.equal(s.staff[0].at, 'reserve');
});

test('дровосек за сутки: 48 брёвен у дерева, вдвое меньше в 12 м; без заряда ничего', () => {
  for (const [d, n] of [[1, 48], [11.9, 24]] as const) {
    const s = rich();
    const w = woodcutter(s);
    assert.equal(ok(act(s, { t: 'post_worker', id: w.id, place: cellAt(d) }, T0 + 2 * H)), true, String(d));
    act(s, { t: 'collect_worker', id: w.id }, T0 + 12 * H);
    assert.equal(s.storage.count('res_logs'), 0, 'без заряда');
    assert.equal(ok(act(s, { t: 'charge_worker', id: w.id }, T0 + 12 * H)), true);
    act(s, { t: 'collect_worker', id: w.id }, T0 + 60 * H);
    assert.ok(Math.abs(s.storage.count('res_logs') - n) <= 1, `${d}: ${s.storage.count('res_logs')}`);
  }
});

test('мест 6: седьмой не ставится; покупка за 5000 даёт седьмое', () => {
  const s = rich();
  for (let i = 0; i < 7; i++) s.staff.push({ id: 'w' + i, role: i < 2 ? 'worker_woodcutter' : i < 4 ? 'worker_mason' : i < 6 ? 'worker_scrapper' : 'worker_woodcutter', level: 1, at: 'reserve', k: 1, chargeUntil: 0, since: T0, pile: {} });
  s.staff[6].role = 'worker_gardener';
  s.beds.set('g', { crop: null, readyAt: 0 });
  s.places.set('bed.g', cellAt(1));
  for (let i = 0; i < 6; i++) s.staff[i].at = { i, j: 0 };
  assert.equal(why(act(s, { t: 'post_worker', id: 'w6', place: cellAt(1) }, T0)), 'no_slots');
  assert.equal(why(act(s, { t: 'buy_slot' }, T0)), 'no_credits');
  s.credits = 5000;
  assert.equal(ok(act(s, { t: 'buy_slot' }, T0)), true);
  assert.equal(s.credits, 0);
  assert.equal(ok(act(s, { t: 'post_worker', id: 'w6', place: cellAt(1) }, T0)), true);
});

test('разбор возвращает по половине деталей, не меньше одной, без ядра', () => {
  const s = rich();
  const w = woodcutter(s);
  const before = (id: ResourceId) => s.storage.count(id);
  const [f, c] = [before('part_frame_1'), before('core_simple')];
  assert.equal(ok(act(s, { t: 'scrap_worker', id: w.id }, T0 + 3 * H)), true);
  assert.equal(before('part_frame_1'), f + 1);
  assert.equal(before('core_simple'), c);
  assert.equal(s.staff.length, 0);
});

test('запись и чтение: через 10 часов кучка выросла на 20 брёвен', () => {
  const s = rich();
  const w = woodcutter(s);
  act(s, { t: 'post_worker', id: w.id, place: cellAt(1) }, T0 + 2 * H);
  act(s, { t: 'charge_worker', id: w.id }, T0 + 2 * H);
  const back = parseShelter(serializeShelter(s), T0 + 2 * H);
  assert.ok(back.ok);
  act(back.shelter, { t: 'collect_worker', id: w.id }, T0 + 12 * H);
  assert.equal(back.shelter.storage.count('res_logs'), 20);
});

test('батарея: 10 любых культур, свинец и медь', () => {
  const s = rich();
  s.base.buildings.workbench = built(1);
  assert.deepEqual(enqueue(s.base, s.storage, 'bat_lead', 1, T0), { ok: false, reason: 'no_resources' });
  s.storage.add('crop_potato', 6);
  s.storage.add('crop_carrot', 6);
  assert.deepEqual(enqueue(s.base, s.storage, 'bat_lead', 1, T0), { ok: true });
  assert.equal(s.storage.count('crop_potato') + s.storage.count('crop_carrot'), 2);
});

test('мастер сам встаёт в свою свободную мастерскую, второй ждёт в резерве', () => {
  const s = rich();
  s.base.buildings.forge = built(1);
  for (const t of [0, 4 * H]) {
    assert.equal(ok(act(s, { t: 'assemble', role: 'worker_smith' }, T0 + t)), true);
    assert.equal(ok(act(s, { t: 'assembled' }, T0 + t + 3 * H)), true);
  }
  assert.deepEqual(s.staff.map((x) => x.at), [{ workshop: 'forge' }, 'reserve']);
  act(s, { t: 'scrap_worker', id: s.staff[0].id }, T0 + 8 * H);
  assert.deepEqual(s.staff.map((x) => x.at), [{ workshop: 'forge' }]);
});

test('зарядка не сжигает остаток: сутки добавляются к тому, что есть', () => {
  const s = rich();
  const w = woodcutter(s);
  act(s, { t: 'charge_worker', id: w.id }, T0 + 3 * H);
  act(s, { t: 'charge_worker', id: w.id }, T0 + 4 * H);
  assert.equal(w.chargeUntil, T0 + 3 * H + 48 * H);
});

test('кузница без кузнеца рецепт не берёт; с кузнецом очередь 2 и есть детали', () => {
  const s = rich();
  s.base.buildings.forge = built(1);
  const make = () => why(act(s, { t: 'enqueue', recipe: 'smith_frame_1', count: 1 }, T0 + 4 * H));
  assert.equal(make(), 'no_master');
  assert.equal(ok(act(s, { t: 'assemble', role: 'worker_smith' }, T0)), true);
  act(s, { t: 'assembled' }, T0 + 3 * H);
  assert.equal(make(), 'no_charge');
  assert.equal(ok(act(s, { t: 'charge_worker', id: s.staff[0].id }, T0 + 4 * H)), true);
  assert.equal(make(), undefined);
  assert.equal(make(), undefined);
  assert.equal(make(), 'queue_full');
  const r = parseShelter(serializeShelter(s), T0 + 4 * H);
  assert.ok(r.ok && r.shelter.base.masters?.forge === 1);
});

test('поворот поставленного работника сохраняется', () => {
  const s = rich();
  const w = woodcutter(s);
  assert.equal(ok(act(s, { t: 'post_worker', id: w.id, place: { ...cellAt(1), rot: 3 } }, T0 + 2 * H)), true);
  const r = parseShelter(serializeShelter(s), T0 + 2 * H);
  assert.ok(r.ok);
  assert.equal((r.shelter.staff[0].at as { rot?: number }).rot, 3);
});

test('мастер копит заряд и тратит его только на свою очередь', () => {
  const s = rich();
  s.base.buildings.forge = built(1);
  act(s, { t: 'assemble', role: 'worker_smith' }, T0);
  act(s, { t: 'assembled' }, T0 + 3 * H);
  const w = s.staff[0];
  assert.equal(ok(act(s, { t: 'charge_worker', id: w.id }, T0 + 3 * H)), true);
  assert.equal(w.charge, 24 * H);
  act(s, { t: 'enqueue', recipe: 'smith_frame_1', count: 2 }, T0 + 4 * H);
  assert.equal(w.charge, 23 * H);
  const r = parseShelter(serializeShelter(s), T0 + 4 * H);
  assert.ok(r.ok && r.shelter.staff[0].charge === 23 * H);
});
