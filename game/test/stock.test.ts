// Склад: «новое», замок, продажа инструмента (sim/stock.ts).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { act, badAction, makeShelter, makeTool, parseShelter, playerName, serializeShelter, unseen } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 12, 12);

test('пришедшее помечается новым, перекладывание — нет; открыли — погасло, время осталось', () => {
  const s = makeShelter();
  act(s, { t: 'calendar_claim' }, T0);
  s.calendar = { day: 0, n: 1 };
  act(s, { t: 'calendar_claim' }, T0 + 1000);
  assert.equal(unseen(s, 'res_planks'), 10);
  act(s, { t: 'seen', items: ['res_planks'] }, T0 + 2000);
  assert.deepEqual(s.got.res_planks, { n: 0, at: T0 + 1000 });
  s.base.buildings.stash_box = { level: 1, queue: [], headEndsAt: null, ready: {} };
  act(s, { t: 'stash_put', item: 'res_planks', n: 5 }, T0 + 3000);
  act(s, { t: 'stash_take', item: 'res_planks', n: 5 }, T0 + 4000);
  assert.equal(unseen(s, 'res_planks'), 0);
});

test('замок не даёт продать; переживает сохранение', () => {
  const s = makeShelter();
  s.storage.add('res_iron', 5);
  const lock = { t: 'lock' as const, item: 'res_iron', on: true };
  assert.equal(badAction(lock), null);
  act(s, lock, T0);
  assert.equal((act(s, { t: 'trade_sell', item: 'res_iron', count: 1 }, T0) as { reason?: string }).reason, 'locked');
  const back = parseShelter(serializeShelter(s), T0);
  assert.ok(back.ok && back.shelter.locked[0] === 'res_iron');
});

test('инструмент продаётся за половину материалов по прочности, не меньше 1; без рецепта не берут', () => {
  const s = makeShelter();
  s.base.tools.push(makeTool('tool_axe_rusty'), makeTool('tool_axe_1'));
  assert.equal((act(s, { t: 'sell_tool', tool: 0 }, T0) as { reason?: string }).reason, 'no_recipe');
  const full = act(s, { t: 'sell_tool', tool: 1 }, T0) as { ok: boolean; credits: number };
  assert.ok(full.ok && full.credits >= 1);
  const worn = makeTool('tool_axe_1');
  worn.left = 0;
  s.base.tools.push(worn);
  assert.equal((act(s, { t: 'sell_tool', tool: 1 }, T0) as { credits: number }).credits, 1);
});

test('имя игрока чистится, режется до 16 и переживает сохранение; пустое — «Выживший»', () => {
  const s = makeShelter();
  assert.equal(playerName(s), 'Выживший');
  act(s, { t: 'player_name', name: '  Марта   из  депо и окрестностей ' }, T0);
  assert.equal(s.name, 'Марта из депо и');
  const back = parseShelter(serializeShelter(s), T0);
  assert.ok(back.ok && back.shelter.name === s.name);
});
