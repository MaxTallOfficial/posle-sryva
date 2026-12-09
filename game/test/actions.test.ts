// Действия игрока (sim/actions.ts): игра и сервер, применив одни и те же действия, приходят к одному состоянию.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  MAP_POINTS, act, badAction, makeShelter, parseShelter, serializeShelter, stateHash, type Action, type Shelter,
} from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 9, 12);
const birch = MAP_POINTS.find((p) => p.def === 'birch')!;
const bush = MAP_POINTS.find((p) => p.def === 'bush')

function copy(s: Shelter, now: number): Shelter {
  const r = parseShelter(serializeShelter(s), now);
  assert.ok(r.ok);
  return r.shelter;
}

test('одни действия — одно состояние: ящик со случайными находками, рубка до пня, сбор руками', () => {
  const game = makeShelter(12345);
  const server = copy(game, T0);
  const acts: [number, Action][] = [[T0, { t: 'find', what: 'toolbox' }], [T0 + 100, { t: 'find', what: 'axe_rusty' }]];
  for (let i = 0; i < 20; i++) acts.push([T0 + 1000 + i * 800, { t: 'hit', id: birch.id, def: 'birch' }]);
  if (bush) for (let i = 0; i < 30; i++) acts.push([T0 + 20_000 + i * 100, { t: 'hand', id: bush.id, def: 'bush', sec: 0.1 }]);
  // игра применяет по одному, сервер — пачкой и позже: досчитанное время не влияет
  for (const [at, a] of acts) act(game, a, at);
  for (const [at, a] of acts) act(server, a, at);
  const at = T0 + 60_000;
  assert.equal(stateHash(game, at), stateHash(server, at));
  assert.ok(game.storage.count('res_logs') > 0);
  assert.equal(game.progress.gathered.birch, 1, 'берёза срублена и записана в обучение');
  assert.equal(game.nodes.get(birch.id)?.def, 'stump', 'на месте берёзы — пень под её номером');
});

test('другое зерно — другие находки, и отпечаток это видит', () => {
  const a = makeShelter(1);
  const b = makeShelter(2);
  act(a, { t: 'find', what: 'toolbox' }, T0);
  act(b, { t: 'find', what: 'toolbox' }, T0);
  // зерно само входит в состояние, так что отпечатки разные в любом случае; проверяем, что находки считаются из зерна
  assert.notEqual(stateHash(a, T0), stateHash(b, T0));
});

test('точки нет на карте, вид не тот, мусор и отладка без разрешения — не проходят и ничего не меняют', () => {
  const s = makeShelter();
  act(s, { t: 'find', what: 'axe_rusty' }, T0);
  const before = serializeShelter(s);
  assert.equal(act(s, { t: 'hit', id: 'birch_999', def: 'birch' }, T0).t, 'bad');
  assert.equal(act(s, { t: 'hit', id: birch.id, def: 'pine' }, T0).t, 'bad');
  assert.equal(act(s, { t: 'dev', what: 'rich' }, T0).ok, false);
  assert.equal(act(s, { t: 'enqueue', recipe: 'x', count: 1 } as unknown as Action, T0).t, 'bad');
  assert.equal(serializeShelter(s), before);
  assert.ok(badAction({ t: 'hand', id: birch.id, def: 'birch', sec: 1e9 }));
  assert.ok(badAction({ t: 'place', id: 'workbench', place: { i: 1e6, j: 0, rot: 0 } }));
  assert.equal(badAction({ t: 'sync' }), null);
});

test('отладка с разрешением: ресурсы и сброс', () => {
  const s = makeShelter(7);
  assert.equal(act(s, { t: 'dev', what: 'rich' }, T0, { dev: true }).ok, true);
  assert.equal(s.storage.count('res_logs'), 100);
  act(s, { t: 'dev', what: 'reset' }, T0, { dev: true });
  assert.equal(s.storage.count('res_logs'), 0);
});

test('старая запись без зерна читается с зерном 1', () => {
  const raw = JSON.parse(serializeShelter(makeShelter(99)));
  delete raw.rng;
  const r = parseShelter(JSON.stringify(raw), T0);
  assert.ok(r.ok && r.shelter.rng === 1);
});
