// Находки ревизии кода 2026-12-13 (reports/revision-2026-12-13/code.md): сохранение и действия.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, actionTime, makeShelter, MAX_LAG, parseShelter, serializeShelter, type Action } from '../src/sim/index.ts';
import { sell, sellQuote } from '../src/sim/trade.ts';
import { search, startSortie } from '../src/sim/loot.ts';

const T0 = Date.UTC(2026, 11, 13, 12);
const reload = (s: ReturnType<typeof makeShelter>) => {
  const r = parseShelter(serializeShelter(s), T0);
  assert.ok(r.ok, r.ok ? '' : r.detail);
  return r.shelter;
};

test('износ без гардероба переживает запись: снятая вещь не чинится сама', () => {
  const s = makeShelter();
  s.wardrobe.worn.wpn_pipe = [5];
  assert.deepEqual(reload(s).wardrobe.worn, { wpn_pipe: [5] });
});

test('клад с ключом прототипа не находится', () => {
  const s = makeShelter();
  s.base.tools.push({ def: 'tool_shovel_wood', left: 100 });
  for (const clad of ['constructor', 'toString', '__proto__']) {
    const r = act(s, { t: 'clad', nb: 'efim', clad } as unknown as Action, T0) as { ok: boolean };
    assert.equal((r as { reason?: string }).reason, 'no_clad', clad);
  }
});

test('«просмотрено» и ремонт с лишними полями не портят запись', () => {
  const s = makeShelter();
  act(s, { t: 'seen', items: ['constructor', '__proto__'] } as unknown as Action, T0);
  reload(s);
  s.base.buildings.workbench = { level: 2, queue: [], headEndsAt: null, ready: {} };
  s.storage.add('res_iron', 50); s.storage.add('res_scrap_iron', 50); s.storage.add('res_planks', 50);
  s.wardrobe.worn.wpn_pipe = [5];
  s.storage.add('wpn_pipe', 1);
  const r = act(s, { t: 'repair', target: { item: 'wpn_pipe', tool: 'x' } } as unknown as Action, T0) as { ok?: boolean; t: string };
  if (r.t !== 'bad' && r.ok) reload(s);
  assert.ok(!s.repair || !('tool' in s.repair));
});

test('время действия: не в будущее, не назад и не дальше часа от серверного', () => {
  const now = T0;
  assert.equal(actionTime(now - 5000, 0, now), now - 5000);
  assert.equal(actionTime(now + 5000, 0, now), now);
  assert.equal(actionTime(now - 27 * 86_400_000, now - 30 * 86_400_000, now), now - MAX_LAG);
  assert.equal(actionTime(now - 9000, now - 1000, now), now - 1000);
  assert.equal(actionTime(undefined, 0, now), now);
});

test('продажа со склада изношенной вещи дешевле, и износ уходит с ней', () => {
  const s = makeShelter();
  s.storage.add('wpn_pipe', 1);
  const whole = sellQuote(s, 'wpn_pipe', 1, T0);
  s.wardrobe.worn.wpn_pipe = [5];
  const r = sell(s, 'wpn_pipe', 1, T0);
  assert.ok(r.ok && r.credits < whole, `${r.ok && r.credits} < ${whole}`);
  assert.equal(s.wardrobe.worn.wpn_pipe, undefined);
});

test('остов обыскивается снова только после пополнения, как ящики', () => {
  const s = makeShelter();
  const rnd = () => 0.5;
  startSortie(s, T0);
  assert.ok(Object.keys(search(s, 0, T0 + 10_000, rnd).items).length);
  startSortie(s, T0 + 60_000);
  assert.deepEqual(search(s, 0, T0 + 70_000, rnd).items, {});
  startSortie(s, T0 + 3 * 3600_000);
  assert.ok(Object.keys(search(s, 0, T0 + 3 * 3600_000 + 10_000, rnd).items).length);
});
