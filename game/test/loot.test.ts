// Добыча вылазки: находки, рюкзак, смерть и тело (sim/loot.ts).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { LOOT_SPOTS, act, badAction, bagSize, bagUsed, makeShelter, parseShelter, serializeShelter, slotDurability, type Shelter } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 12, 12);
const alive = { wear: { weapon1: 0, weapon2: 0, armor: 0 }, used: {}, dead: false };
const dead = { ...alive, dead: true };
const sum = (r?: Record<string, number>) => Object.values(r ?? {}).reduce((a, b) => a + b, 0);
const start = (s: Shelter) => act(s, { t: 'fight_start' }, T0);
const loot = (s: Shelter, spot: number) => act(s, { t: 'loot', spot }, T0 + 10_000);
const stored = (s: Shelter, items: Record<string, number>) => Object.entries(items).every(([id, n]) => s.storage.count(id as never) >= n);

test('находка ложится в рюкзак, а на склад — только по возвращении живым', () => {
  const s = makeShelter(7);
  const before = serializeShelter(s);
  start(s);
  const r = loot(s, 0);
  assert.ok(r.t === 'loot' && sum(r.items) > 0);
  assert.deepEqual(s.sortie?.bag, r.items);
  assert.equal(JSON.parse(serializeShelter(s)).storage && JSON.stringify(JSON.parse(serializeShelter(s)).storage), JSON.stringify(JSON.parse(before).storage));
  act(s, { t: 'fight_end', ...alive }, T0 + 20_000);
  assert.ok(stored(s, r.items));
  assert.equal(s.sortie, null);
});

test('одно место обыскивается один раз, без вылазки и раньше 3 секунд — ничего', () => {
  const s = makeShelter(7);
  assert.deepEqual(loot(s, 0), { t: 'loot', items: {} });
  start(s);
  assert.deepEqual(act(s, { t: 'loot', spot: 0 }, T0 + 1000), { t: 'loot', items: {} });
  assert.ok(sum((loot(s, 0) as { items: Record<string, number> }).items) > 0);
  assert.deepEqual(loot(s, 0), { t: 'loot', items: {} });
});

test('ящик на своей локации одноразовый, остовы — каждый заход', () => {
  const s = makeShelter(7);
  const crate = LOOT_SPOTS.findIndex((p) => p.kind !== 'mower');
  start(s);
  assert.ok(sum((loot(s, crate) as { items: Record<string, number> }).items) > 0);
  act(s, { t: 'fight_end', ...alive }, T0);
  start(s);
  assert.deepEqual(loot(s, crate), { t: 'loot', items: {} });
  assert.ok(sum((loot(s, 0) as { items: Record<string, number> }).items) > 0);
});

test('смерть: рюкзак на теле, в следующий заход его можно вернуть; ящик не пропадает', () => {
  const s = makeShelter(7);
  start(s);
  const found = (loot(s, 0) as { items: Record<string, number> }).items;
  act(s, { t: 'fight_end', ...dead }, T0 + 20_000);
  assert.deepEqual(s.body, found);
  const back = parseShelter(serializeShelter(s), T0);
  assert.ok(back.ok);
  assert.deepEqual(back.shelter.body, found);
  start(s);
  assert.deepEqual(act(s, { t: 'loot_body' }, T0), { t: 'loot', items: found });
  assert.equal(s.body, null);
  act(s, { t: 'fight_end', ...alive }, T0);
  assert.ok(stored(s, found));
});

test('новая смерть: старый рюкзак пропадает', () => {
  const s = makeShelter(7);
  start(s);
  loot(s, 0);
  act(s, { t: 'fight_end', ...dead }, T0);
  start(s);
  act(s, { t: 'fight_end', ...dead }, T0);
  assert.equal(s.body, null);
});

test('чужие места и лишние поля не проходят проверку', () => {
  assert.equal(badAction({ t: 'loot', spot: 0 }), null);
  assert.notEqual(badAction({ t: 'loot', spot: 99 }), null);
  assert.notEqual(badAction({ t: 'loot', spot: 0.5 }), null);
  assert.equal(badAction({ t: 'fight_start' }), null);
  assert.equal(badAction({ t: 'loot_body' }), null);
});

test('смерть: оружие в руках теряет четверть прочности', () => {
  const s = makeShelter();
  s.storage.addAll({ wpn_machete: 1 });
  act(s, { t: 'equip', item: 'wpn_machete' }, T0);
  const max = slotDurability(s, 'weapon1')!.max;
  start(s);
  act(s, { t: 'fight_end', ...dead }, T0);
  assert.equal(slotDurability(s, 'weapon1')!.left, max - Math.ceil(max / 4));
});

test('три остова и пять мест обыска', () => {
  assert.equal(LOOT_SPOTS.filter((p) => p.kind === 'mower').length, 3);
  assert.equal(LOOT_SPOTS.length, 8);
});

test('рюкзак полон: лишнее не берётся, ответ «не влезает»', () => {
  const s = makeShelter(7);
  start(s);
  s.sortie!.bag = { res_logs: 20 * bagSize(s) };
  const r = loot(s, 0);
  assert.ok(r.t === 'loot' && r.full === true);
  assert.equal(bagUsed(s.sortie!.bag), bagSize(s));
});

test('выход отдаёт итоги; уход через меню оставляет найденное на теле', () => {
  const s = makeShelter(7);
  start(s);
  const found = (loot(s, 0) as { items: Record<string, number> }).items;
  assert.deepEqual(act(s, { t: 'fight_end', ...alive }, T0), { t: 'fight_end', items: found });
  start(s);
  const next = (loot(s, 1) as { items: Record<string, number> }).items;
  assert.deepEqual(act(s, { t: 'fight_end', ...alive, quit: true }, T0), { t: 'fight_end', items: {} });
  assert.deepEqual(s.body, next);
});

test('ящики пополняются раз в 2 часа по часам сервера', () => {
  const s = makeShelter(7);
  const crate = LOOT_SPOTS.findIndex((p) => p.kind !== 'mower');
  const at = (now: number) => {
    act(s, { t: 'fight_start' }, now);
    const r = act(s, { t: 'loot', spot: crate }, now + 10_000) as { items: Record<string, number> };
    act(s, { t: 'fight_end', ...alive }, now + 20_000);
    return sum(r.items);
  };
  const edge = Date.UTC(2026, 11, 13, 10, 0); // чётный час UTC — граница двух часов
  assert.ok(at(edge - 3_600_000) > 0);
  assert.equal(at(edge - 60_000), 0);
  assert.ok(at(edge + 60_000) > 0);
  const back = parseShelter(serializeShelter(s), edge + 120_000);
  assert.ok(back.ok && back.shelter.lootSlot === s.lootSlot);
});

const crateAt = () => LOOT_SPOTS.findIndex((p) => p.kind !== 'mower');
const got = (r: unknown) => (r as { items: Record<string, number> }).items;

test('осмотренный ящик не наполняется заново после ухода или смерти', () => {
  for (const end of [dead, { ...alive, quit: true }]) {
    const s = makeShelter(7);
    start(s);
    assert.ok(sum(got(loot(s, crateAt()))) > 0);
    act(s, { t: 'fight_end', ...end }, T0 + 20_000);
    start(s);
    assert.equal(sum(got(loot(s, crateAt()))), 0);
  }
});

test('что не влезло, остаётся в ящике — без нового броска', () => {
  const s = makeShelter(7);
  start(s);
  s.sortie!.bag = { res_logs: 20 * bagSize(s) };
  const r = loot(s, crateAt()) as { items: Record<string, number>; full?: boolean };
  assert.ok(r.full && sum(r.items) === 0);
  act(s, { t: 'fight_end', ...alive }, T0 + 20_000);
  const back = parseShelter(serializeShelter(s), T0);
  assert.ok(back.ok);
  start(back.shelter);
  const again = got(loot(back.shelter, crateAt()));
  assert.ok(sum(again) > 0);
  assert.equal(back.shelter.lootLeft[crateAt()], undefined);
});

test('с тела берётся не больше, чем влезает; остальное лежит', () => {
  const s = makeShelter(7);
  s.body = { res_logs: 20 * bagSize(s) };
  start(s);
  s.sortie!.bag = { res_iron: 20 * (bagSize(s) - 2) };
  const r = act(s, { t: 'loot_body' }, T0) as { items: Record<string, number>; full?: boolean };
  assert.deepEqual(r.items, { res_logs: 40 });
  assert.equal(r.full, true);
  assert.equal(bagUsed(s.sortie!.bag), bagSize(s));
  assert.equal(sum(s.body!), 20 * bagSize(s) - 40);
});

test('уход через меню не стирает прежний рюкзак на теле', () => {
  const s = makeShelter(7);
  s.body = { res_logs: 5 };
  start(s);
  s.sortie!.bag = { res_iron: 3 };
  act(s, { t: 'fight_end', ...alive, quit: true }, T0);
  assert.deepEqual(s.body, { res_logs: 5, res_iron: 3 });
});

test('вылазка оборвалась перезагрузкой: в следующий заход найденное лежит на теле', () => {
  const s = makeShelter(7);
  start(s);
  const found = got(loot(s, 0));
  start(s);
  assert.deepEqual(s.body, found);
  assert.deepEqual(s.sortie?.bag, {});
});

test('Свалка дарит мало готового (balance.md §2): среднее по 600 обыскам', () => {
  const mean = (kind: string, ids: string[]) => {
    const spot = LOOT_SPOTS.findIndex((p) => p.kind === kind);
    let n = 0;
    for (let seed = 1; seed <= 600; seed++) {
      const s = makeShelter(seed);
      start(s);
      const r = loot(s, spot) as { items: Record<string, number> };
      for (const id of ids) n += r.items[id] ?? 0;
    }
    return n / 600;
  };
  assert.ok(mean('cargo', ['res_planks']) < 7);
  assert.ok(mean('cargo', ['part_frame_1', 'part_drive_1', 'part_control_1']) < 0.3);
  assert.ok(mean('mower', ['part_control_1']) < 0.1);
  assert.ok(mean('mower', ['part_drive_1']) < 0.085);
  assert.ok(mean('toolbox', ['part_drive_1']) < 0.25);
  assert.ok(mean('panel', ['part_control_1']) < 0.4);
});

const open = (s: Shelter, spot: number) => (act(s, { t: 'open_box', spot }, T0 + 10_000) as { items: Record<string, number> }).items;
const take = (s: Shelter, spot: number, item?: string) =>
  act(s, { t: 'take_loot', spot, ...(item ? { item: item as never } : {}) }, T0 + 10_000) as { items: Record<string, number>; left: Record<string, number> };

test('открытый ящик ничего не кладёт сам: берут по одной вещи или всё', () => {
  const s = makeShelter(7);
  const crate = LOOT_SPOTS.findIndex((p) => p.kind === 'cargo');
  assert.deepEqual(open(s, crate), {}, 'без вылазки пусто');
  start(s);
  const inside = open(s, crate);
  assert.ok(sum(inside) > 0);
  assert.deepEqual(s.sortie?.bag, {});
  assert.deepEqual(open(s, crate), inside, 'открыть снова — то же самое');
  const [first] = Object.keys(inside);
  const one = take(s, crate, first);
  assert.deepEqual(one.items, { [first]: inside[first] });
  assert.equal(one.left[first], undefined);
  assert.deepEqual(s.sortie?.bag, one.items);
  const rest = take(s, crate);
  assert.deepEqual({ ...one.items, ...rest.items }, inside);
  assert.deepEqual(rest.left, {});
  assert.deepEqual(open(s, crate), {}, 'пустой ящик заново не наполняется');
  assert.ok(s.looted.includes(crate));
});

test('невзятое ждёт в ящике до следующей вылазки, закрытый ящик взять нельзя', () => {
  const s = makeShelter(7);
  const crate = LOOT_SPOTS.findIndex((p) => p.kind !== 'mower');
  start(s);
  assert.deepEqual(take(s, crate).items, {});
  const inside = open(s, crate);
  act(s, { t: 'fight_end', ...alive }, T0);
  start(s);
  assert.deepEqual(open(s, crate), inside);
});

test('тело открывается тем же окном: spot −1', () => {
  const s = makeShelter(7);
  start(s);
  take(s, 0); // ещё не открыт
  open(s, 0);
  take(s, 0);
  const carried = { ...s.sortie!.bag };
  act(s, { t: 'fight_end', ...dead }, T0);
  start(s);
  assert.deepEqual(open(s, -1), carried);
  assert.deepEqual(take(s, -1).items, carried);
  assert.equal(s.body, null);
  assert.equal(badAction({ t: 'open_box', spot: -1 }), null);
  assert.notEqual(badAction({ t: 'take_loot', spot: 0, item: 'нет такого' }), null);
});

const put = (s: Shelter, spot: number, item: string, n: number) =>
  act(s, { t: 'put_loot', spot, item: item as never, n }, T0 + 10_000) as { items: Record<string, number> };

test('take_loot с n берёт столько, остальное лежит', () => {
  const s = makeShelter(1);
  act(s, { t: 'fight_start' }, T0);
  s.lootLeft[7] = { res_iron: 10 };
  const r = act(s, { t: 'take_loot', spot: 7, item: 'res_iron' as never, n: 3 }, T0 + 10_000) as { items: object; left: object };
  assert.deepEqual(r.items, { res_iron: 3 });
  assert.deepEqual(r.left, { res_iron: 7 });
  assert.deepEqual(s.sortie!.bag, { res_iron: 3 });
});

test('put_loot кладёт из рюкзака обратно в место, не больше чем есть', () => {
  const s = makeShelter(1);
  act(s, { t: 'fight_start' }, T0);
  s.lootLeft[7] = { res_iron: 5 };
  take(s, 7);
  assert.ok(s.looted.includes(7));
  assert.deepEqual(put(s, 7, 'res_iron', 99).items, { res_iron: 5 });
  assert.deepEqual(s.lootLeft[7], { res_iron: 5 });
  assert.ok(!s.looted.includes(7));
  assert.deepEqual(s.sortie!.bag, {});
});

test('put_loot на тело и отказ в неоткрытое место', () => {
  const s = makeShelter(1);
  act(s, { t: 'fight_start' }, T0);
  s.sortie!.bag = { res_iron: 4 };
  assert.deepEqual(put(s, 7, 'res_iron', 1).items, {});
  assert.equal(s.lootLeft[7], undefined);
  assert.deepEqual(put(s, -1, 'res_iron', 1).items, { res_iron: 1 });
  assert.deepEqual(s.body, { res_iron: 1 });
  assert.deepEqual(s.sortie!.bag, { res_iron: 3 });
});

test('put_loot и n проверяются', () => {
  assert.equal(badAction({ t: 'put_loot', spot: 0, item: 'res_iron', n: 1 }), null);
  assert.equal(badAction({ t: 'take_loot', spot: 0, item: 'res_iron', n: 2 }), null);
  for (const n of [0, -1, 1.5, '1']) assert.notEqual(badAction({ t: 'put_loot', spot: 0, item: 'res_iron', n }), null);
  assert.notEqual(badAction({ t: 'put_loot', spot: 0, n: 1 }), null);
  assert.notEqual(badAction({ t: 'take_loot', spot: 0, item: 'res_iron', n: 0 }), null);
});
