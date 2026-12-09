// Торговый терминал (sim/trade.ts): цены из содержимого, падение цены от продаж, сброс в 05:00, железа не продаёт.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  RESOURCES, act, makeShelter, nextReset, parseShelter, priceFactor, sellQuote, serializeShelter, tradeDay, wares,
} from '../src/sim/index.ts';

const NOON = Date.UTC(2026, 11, 9, 9); // 12:00 по Москве

test('торговец продаёт семена, палки и проволоку, но не железо и не лом', () => {
  const ids = wares().map((w) => w.id);
  for (const id of ['seed_potato', 'seed_carrot', 'res_sticks', 'res_wire']) assert.ok(ids.includes(id as never), id);
  for (const id of ['res_iron', 'res_scrap_iron', 'res_copper', 'res_logs']) assert.ok(!ids.includes(id as never), id);
});

test('купить дороже, чем продать: перепродажа не кормит (Экон 2)', () => {
  for (const w of wares()) assert.ok((RESOURCES[w.id].sell ?? 0) < w.price, w.id);
  // посадка картофеля 5, урожай 4 картофелины — около 12
  assert.equal(RESOURCES.seed_potato.buy, 5);
  assert.equal(4 * (RESOURCES.crop_potato.sell ?? 0), 12);
});

test('покупка: кредиты списаны, вещь на складе; без кредитов — отказ', () => {
  const s = makeShelter();
  const r = act(s, { t: 'buy', item: 'seed_potato', count: 4 }, NOON);
  assert.ok(r.ok);
  assert.equal(s.credits, 100 - 20);
  assert.equal(s.storage.count('seed_potato'), 4);
  assert.equal(act(s, { t: 'buy', item: 'seed_potato', count: 100 }, NOON).ok, false);
  assert.equal(act(s, { t: 'buy', item: 'res_iron', count: 1 }, NOON).ok, false, 'железо не продаётся');
});

test('цена падает на 2% за каждые 10 проданных, не ниже 30%, и возвращается в 05:00 по Москве', () => {
  assert.equal(priceFactor(9), 1);
  assert.equal(priceFactor(10), 0.98);
  assert.equal(priceFactor(5000), 0.3);
  const s = makeShelter();
  s.storage.addAll({ crop_potato: 500 });
  const first = sellQuote(s, 'crop_potato', 100, NOON);
  assert.ok(first > 0.9 * 300 && first < 300, 'первая сотня почти по полной цене');
  act(s, { t: 'trade_sell', item: 'crop_potato', count: 400 }, NOON);
  const later = sellQuote(s, 'crop_potato', 100, NOON);
  assert.ok(later < 0.4 * 300, 'пятая сотня — около трети');
  // 04:59 по Москве ещё те же сутки, 05:00 — новые
  const reset = nextReset(NOON);
  assert.equal(new Date(reset).getUTCHours(), 2);
  assert.equal(tradeDay(reset - 1), tradeDay(NOON));
  assert.equal(sellQuote(s, 'crop_potato', 100, reset), first);
});

test('продать нельзя больше, чем есть; продажи живут в сохранении', () => {
  const s = makeShelter();
  s.storage.addAll({ res_logs: 30 });
  assert.equal(act(s, { t: 'trade_sell', item: 'res_logs', count: 31 }, NOON).ok, false);
  const r = act(s, { t: 'trade_sell', item: 'res_logs', count: 30 }, NOON);
  assert.ok(r.ok && r.t === 'trade_sell' && r.credits === 30, 'дешёвое (1 кр.) не дешевеет: не меньше 1 кредита');
  const back = parseShelter(serializeShelter(s), NOON);
  assert.ok(back.ok);
  assert.equal(back.shelter.trade.sold.res_logs, 30);
  assert.equal(back.shelter.credits, 130);
});

test('по одной или пачкой — одна сумма', () => {
  const a = makeShelter();
  const b = makeShelter();
  a.storage.addAll({ crop_carrot: 200 });
  b.storage.addAll({ crop_carrot: 200 });
  act(a, { t: 'trade_sell', item: 'crop_carrot', count: 200 }, NOON);
  for (let i = 0; i < 200; i++) act(b, { t: 'trade_sell', item: 'crop_carrot', count: 1 }, NOON);
  assert.equal(a.credits, b.credits);
  assert.ok(a.credits - 100 < 200 * 4, 'цена падала');
});
