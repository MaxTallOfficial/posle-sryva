// Зачистка Свалки и работники на ней (design/ТЗ — ядра боссов и зачистка локаций, 2).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  HACK_SEC, HIT_PAUSE, JUNK_EXTRA, JUNK_NODES, WORKERS, act, alive, badAction, junkLeft, makeFight, makeRelay, makeShelter,
  parseShelter, serializeShelter, stepRelay, type Shelter,
} from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 12, 12);
const H = 3600_000;
const end = { wear: { weapon1: 0, weapon2: 0, armor: 0 }, used: {}, dead: false };
const relayRun = (night = false) => ({ f: makeFight(makeShelter(), []), r: makeRelay(night) });
const hold = (x: ReturnType<typeof relayRun>, sec: number, at = true) => { for (let i = 0; i < Math.round(sec * 10); i++) stepRelay(x.f, x.r, at, 0.1); };
const killAll = (x: ReturnType<typeof relayRun>) => { for (const foe of alive(x.f)) foe.hp = 0; };

test('взлом 30 секунд у терминала; удар ставит на паузу, накопленное не теряется', () => {
  const x = relayRun();
  hold(x, 10);
  hold(x, 5, false);
  assert.ok(Math.abs(x.r.hack - 10) < 0.2);
  x.f.health.hp -= 8;
  hold(x, HIT_PAUSE);
  assert.ok(Math.abs(x.r.hack - 10) < 0.2);
  hold(x, HACK_SEC - 10 - 0.5);
  assert.equal(alive(x.f).length, 0);
  hold(x, 1);
  assert.equal(alive(x.f).length, 2);
});

test('три волны 2, 3, 3; отбил последнюю — локация взята, уцелевшие засыпают', () => {
  const x = relayRun();
  hold(x, HACK_SEC + 0.5);
  killAll(x);
  hold(x, 1);
  assert.equal(alive(x.f).length, 3);
  // не добил волну — следующая всё равно приходит
  hold(x, 61);
  assert.equal(alive(x.f).length, 6);
  assert.equal(x.r.done, false);
  for (const foe of alive(x.f).slice(3)) foe.hp = 0;
  hold(x, 1);
  assert.equal(x.r.done, true);
  assert.equal(alive(x.f).length, 0);
  assert.equal(x.f.foes.filter((f) => f.asleep).length, 3);
});

test('ночью есть четвёртая волна', () => {
  const x = relayRun(true);
  hold(x, HACK_SEC + 0.5);
  for (let i = 0; i < 3; i++) { killAll(x); hold(x, 1); }
  assert.equal(x.r.done, false);
  assert.equal(alive(x.f).length, 3);
  killAll(x);
  hold(x, 1);
  assert.equal(x.r.done, true);
});

const sortie = (s: Shelter, extra: object, at = T0) => {
  act(s, { t: 'fight_start' }, at);
  act(s, { t: 'fight_end', ...end, ...extra }, at + 60_000);
};

test('взятый ретранслятор ставит флаг один раз; без него и слишком быстро — нет', () => {
  const s = makeShelter();
  sortie(s, {});
  assert.equal(s.cleared.junkyard, undefined);
  act(s, { t: 'fight_start' }, T0);
  act(s, { t: 'fight_end', ...end, took: true }, T0 + 5000);
  assert.equal(s.cleared.junkyard, undefined);
  sortie(s, { took: true });
  assert.equal(s.cleared.junkyard, T0 + 60_000);
  sortie(s, { took: true }, T0 + H);
  assert.equal(s.cleared.junkyard, T0 + 60_000);
  const back = parseShelter(serializeShelter(s), T0 + H);
  assert.ok(back.ok && back.shelter.cleared.junkyard === T0 + 60_000);
  assert.ok(badAction({ t: 'fight_end', ...end, took: 1 }));
});

test('на зачищенной Свалке ящики не пополняются', () => {
  const taken = (cleared: boolean) => {
    const s = makeShelter(7);
    if (cleared) s.cleared.junkyard = T0;
    act(s, { t: 'fight_start' }, T0);
    act(s, { t: 'loot', spot: 7 }, T0 + 10_000);
    sortie(s, {}, T0 + 3 * H);
    return s.looted.includes(7);
  };
  assert.equal(taken(false), false);
  assert.equal(taken(true), true);
});

const own = () => {
  const s = makeShelter(3);
  s.cleared.junkyard = T0;
  s.storage.addAll({ bat_lead: 20 });
  const roles = ['worker_scrapper', 'worker_scrapper', 'worker_scrapper', 'worker_mason', 'worker_mason', 'worker_woodcutter'] as const;
  roles.forEach((role, i) => s.staff.push({ id: 'w' + (i + 1), role, level: 1, at: 'reserve', k: 1, chargeUntil: 0, since: T0, pile: {} }));
  return s;
};
const visit = (s: Shelter, at = T0) => act(s, { t: 'visit_start' }, at);
const post = (s: Shelter, id: string, node: string, at = T0) => {
  const n = JUNK_NODES.find((x) => x.id === node)!;
  return act(s, { t: 'post_junk', id, x: n.at[0], z: n.at[1] }, at) as { ok: boolean; reason?: string };
};

test('на Свалке 16 груд по 60 и 6 завалов по 30', () => {
  const heaps = JUNK_NODES.filter((n) => n.res === 'res_scrap_iron');
  const rubble = JUNK_NODES.filter((n) => n.res === 'res_stone');
  assert.deepEqual([heaps.length, rubble.length], [16, 6]);
  assert.ok(heaps.every((n) => n.stock === 60) && rubble.every((n) => n.stock === 30));
});

test('поставить можно только в поездке на зачищенную; не больше двух одной роли; дровосеку нечего', () => {
  const s = own();
  assert.equal(post(s, 'w1', 'heap_1').reason, 'not_there');
  s.cleared = {};
  visit(s);
  assert.equal(post(s, 'w1', 'heap_1').reason, 'not_there');
  s.cleared.junkyard = T0;
  visit(s);
  assert.equal(post(s, 'w1', 'heap_1').ok, true);
  assert.equal(post(s, 'w2', 'heap_2').ok, true);
  assert.equal(post(s, 'w3', 'heap_3').reason, 'role_limit');
  assert.equal(post(s, 'w6', 'heap_1').reason, 'too_far');
  assert.equal(s.sortie?.pockets, undefined);
});

test('разборщик за сутки берёт 40 лома из груд и попутную медь со свинцом', () => {
  const s = own();
  visit(s);
  post(s, 'w1', 'heap_1');
  act(s, { t: 'charge_worker', id: 'w1' }, T0);
  act(s, { t: 'fight_end', ...end }, T0 + 1000);
  assert.deepEqual(act(s, { t: 'collect_worker', id: 'w1' }, T0 + 25 * H), { t: 'collect_worker', ok: true, taken: {} });
  visit(s, T0 + 25 * H);
  const r = act(s, { t: 'collect_worker', id: 'w1' }, T0 + 25 * H) as { taken: Record<string, number> };
  assert.equal(r.taken.res_scrap_iron, 40);
  assert.ok(r.taken.res_scrap_copper > 0 && r.taken.res_scrap_copper < 15);
  assert.ok(r.taken.res_scrap_lead > 0 && r.taken.res_scrap_lead < 12);
  assert.equal(JUNK_NODES.filter((n) => n.res === 'res_scrap_iron').reduce((a, n) => a + junkLeft(s, n.id), 0), 16 * 60 - 40);
  const back = parseShelter(serializeShelter(s), T0 + 26 * H);
  assert.ok(back.ok && junkLeft(back.shelter, 'heap_1') === junkLeft(s, 'heap_1'));
  assert.deepEqual(back.ok && back.shelter.staff[0].at, s.staff[0].at);
});

test('запас конечен: выбранные узлы не восстанавливаются, работник стоит', () => {
  const s = own();
  visit(s);
  post(s, 'w4', 'rubble_1');
  let total = 0;
  for (let day = 0; day < 8; day++) {
    visit(s, T0 + day * 25 * H);
    total += (act(s, { t: 'charge_worker', id: 'w4' }, T0 + day * 25 * H) as { taken?: Record<string, number> }).taken?.res_stone ?? 0;
  }
  assert.equal(total, 6 * 30);
  assert.ok(JUNK_NODES.filter((n) => n.res === 'res_stone').every((n) => junkLeft(s, n.id) === 0));
});

test('разборщик на своей Свалке изредка находит простое ядро: два за 3 дня — около одного', () => {
  assert.ok(Math.abs(2 * 40 * 3 * JUNK_EXTRA.worker_scrapper!.core_simple! - 1) < 0.2);
  assert.equal(WORKERS.worker_scrapper.extra?.core_simple, undefined, 'дома ядер он не находит');
});
