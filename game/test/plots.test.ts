// Участки убежища (sim/plots.ts): закрытый не даёт добывать и строить, открывается за завал, кредиты и ресурсы.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  MAP_POINTS, PLOTS, act, buildRegistry, CORE, checkPlot, isOpenAt, makeShelter, parseShelter, plotAt, serializeShelter,
  spotAt, plotProgress, gateRemaining, type Shelter,
} from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 9, 12);

/** Убрать точки завала участка, как будто их разобрали. */
function clearGate(s: Shelter, id: keyof typeof PLOTS) {
  for (const g of PLOTS[id].gate) {
    const p = MAP_POINTS.find((q) => q.id === g)!;
    s.nodes.set(g, { def: p.def, left: 0, progress: 0, given: {} });
  }
}

test('каждая точка карты лежит на каком-то участке, точки завала — на открытом с начала', () => {
  for (const p of MAP_POINTS) assert.ok(plotAt(p.at), `точка ${p.id} вне участков`);
  const s = makeShelter();
  for (const plot of Object.values(PLOTS)) for (const g of plot.gate) {
    const p = MAP_POINTS.find((q) => q.id === g)!;
    assert.ok(isOpenAt(s, p.at), `завал ${g} недоступен с начала`);
  }
});

test('в закрытом участке не добывают и не строят', () => {
  const s = makeShelter();
  const inside = MAP_POINTS.find((p) => plotAt(p.at)?.id === 'p1' && p.def === 'birch')!;
  assert.equal(act(s, { t: 'hit', id: inside.id, def: inside.def }, T0).ok, false);
  assert.equal(s.nodes.has(inside.id), false, 'точку не завели');
  // клетка в середине пустыря П-1: восток −15, север 39
  const cell = { i: Math.floor(15 / 1.5), j: Math.floor(-39 / 1.5), rot: 0 };
  assert.equal(plotAt(spotAt(cell))?.id, 'p1');
  const r = act(s, { t: 'dig', id: 'b1', place: cell }, T0);
  assert.equal(r.t, 'bad');
});

test('открыть пустырь: сначала завал, потом кредиты; открытое переживает запись', () => {
  const s = makeShelter();
  s.credits = 1000;
  assert.deepEqual(act(s, { t: 'open_plot', id: 'p1' }, T0), { t: 'open_plot', ok: false, reason: 'gate' });
  clearGate(s, 'p1');
  s.credits = 399;
  assert.deepEqual(act(s, { t: 'open_plot', id: 'p1' }, T0), { t: 'open_plot', ok: false, reason: 'credits' });
  s.credits = 450;
  assert.deepEqual(act(s, { t: 'open_plot', id: 'p1' }, T0), { t: 'open_plot', ok: true });
  assert.equal(s.credits, 50);
  assert.deepEqual(act(s, { t: 'open_plot', id: 'p1' }, T0), { t: 'open_plot', ok: false, reason: 'open' });
  const inside = MAP_POINTS.find((p) => plotAt(p.at)?.id === 'p1' && p.def === 'stone_pile')!;
  assert.equal(act(s, { t: 'hand', id: inside.id, def: inside.def, sec: 1 }, T0).ok, true);
  const r = parseShelter(serializeShelter(s), T0);
  assert.ok(r.ok);
  assert.deepEqual(r.shelter.plots, ['p1']);
});

test('рудник: нужен станок и ресурсы, их списывают', () => {
  const s = makeShelter();
  clearGate(s, 'mine');
  assert.ok(checkPlot(s, 'mine').requires, 'без станка нельзя');
  s.base.buildings.assembly_rig = { level: 1, queue: [], headEndsAt: null, ready: {} };
  assert.deepEqual(checkPlot(s, 'mine').items, { res_planks: 20, res_stone: 10, res_iron: 4 });
  s.storage.addAll({ res_planks: 25, res_stone: 10, res_iron: 4 });
  assert.equal(act(s, { t: 'open_plot', id: 'mine' }, T0).ok, true);
  assert.equal(s.storage.count('res_planks'), 5);
  assert.equal(s.storage.count('res_iron'), 0);
});

test('старая запись без участков читается: открыт только двор', () => {
  const raw = JSON.parse(serializeShelter(makeShelter()));
  delete raw.plots;
  const r = parseShelter(JSON.stringify(raw), T0);
  assert.ok(r.ok);
  assert.deepEqual(r.shelter.plots, []);
});

test('реестр ловит завал внутри участка и мод без двора', () => {
  const bad = buildRegistry([CORE, { id: 'zzz', version: '1', data: { plots: { p1: { gate: ['p1_birch_1'] } } } }]);
  assert.equal(bad.ok, false);
  assert.match(!bad.ok ? bad.errors.join('\n') : '', /снаружи/);
  const noStart = buildRegistry([CORE, { id: 'zzz', version: '1', data: { plots: { yard: { start: false } } } }]);
  assert.equal(noStart.ok, false);
});

test('шаги таблички: у рудника 7 — станок, 3 валуна, доски, камень, железо', () => {
  const s = makeShelter();
  assert.deepEqual(plotProgress(s, 'mine'), { done: 0, all: 7 });
  const first = PLOTS.mine.gate[0];
  const p = MAP_POINTS.find((q) => q.id === first)!;
  s.nodes.set(first, { def: p.def, left: 0, progress: 0, given: {} });
  assert.equal(plotProgress(s, 'mine').done, 1);
  assert.deepEqual(gateRemaining(s, 'mine'), PLOTS.mine.gate.slice(1));
  assert.deepEqual(plotProgress(s, 'pond'), { done: 0, all: 4 });
  clearGate(s, 'pond');
  assert.deepEqual(plotProgress(s, 'pond'), { done: 4, all: 4 });
});
