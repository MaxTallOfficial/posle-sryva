// Находки ревизии кода 2026-12-13 (reports/revision-2026-12-13/code.md): сохранение и действия.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, makeShelter, parseShelter, serializeShelter, type Action } from '../src/sim/index.ts';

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
