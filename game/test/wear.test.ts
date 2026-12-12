// Износ и ремонт (sim/wear.ts, Схема крафтов §17).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ENEMIES, act, armorOf, makeHealth, makeShelter, makeTool, parseShelter, serializeShelter, slotDurability, strikeHero, useWeapon, repairQuote, wearShare, badAction, makeFight, stock, syncWear } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 12, 12);
const built = (level: number) => ({ level, queue: [], headEndsAt: null, ready: {} });

function hero() {
  const s = makeShelter();
  s.base.buildings.wardrobe = built(1);
  s.base.buildings.forge = built(3);
  s.wardrobe.items = { ar_iron_body: 2, wpn_machete: 1 };
  act(s, { t: 'equip', item: 'ar_iron_body' }, T0);
  act(s, { t: 'equip', item: 'wpn_machete' }, T0);
  return s;
}

test('удар по герою снимает 1 с брони; при 0 не защищает и не пропадает', () => {
  const s = hero();
  const armor = armorOf(s);
  strikeHero(s, makeHealth(), ENEMIES.mower);
  assert.deepEqual(slotDurability(s, 'body'), { left: 99, max: 100 });
  s.wardrobe.left.body = 0;
  assert.equal(armorOf(s), 0);
  assert.ok(armor > 0);
  assert.equal(s.wardrobe.equipped.body, 'ar_iron_body');
});

test('оружие: удар — единица; сломанным не бьют', () => {
  const s = hero();
  assert.equal(useWeapon(s, 'weapon1'), true);
  assert.equal(slotDurability(s, 'weapon1')?.left, 99);
  s.wardrobe.left.weapon1 = 0;
  assert.equal(useWeapon(s, 'weapon1'), false);
});

test('снятая изношенная вещь помнит прочность; надевается сперва целая; продаётся сперва убитая', () => {
  const s = hero();
  s.wardrobe.left.body = 40;
  act(s, { t: 'unequip', slot: 'body' }, T0);
  assert.deepEqual(s.wardrobe.worn.ar_iron_body, [40]);
  assert.equal(wearShare(s, 'ar_iron_body'), 0.4);
  act(s, { t: 'equip', item: 'ar_iron_body' }, T0);
  assert.equal(slotDurability(s, 'body')?.left, 100);
  const r = act(s, { t: 'sell_gear', item: 'ar_iron_body' }, T0) as { ok: boolean; credits: number };
  assert.ok(r.ok);
  assert.deepEqual(s.wardrobe.worn, {});
});

test('ремонт: 30% основного материала по доле износа, время 20%; по одной вещи; к сроку — как новая', () => {
  const s = hero();
  s.wardrobe.left.weapon1 = 50;
  s.storage.add('res_iron', 5);
  const q = repairQuote(s, { slot: 'weapon1' });
  assert.ok(q.ok);
  assert.deepEqual(q.ok && q.cost, { res_iron: 1 });
  assert.equal(q.ok && q.ms, 90_000);
  assert.equal((act(s, { t: 'repair', target: { slot: 'weapon1' } }, T0) as { ok: boolean }).ok, true);
  assert.equal(s.storage.count('res_iron'), 4);
  assert.equal((act(s, { t: 'repair', target: { slot: 'weapon1' } }, T0 + 1) as { reason?: string }).reason, 'busy');
  const back = parseShelter(serializeShelter(s), T0);
  assert.ok(back.ok && back.shelter.repair?.key === 'wpn_machete' && back.shelter.wardrobe.left.weapon1 === 50);
  act(s, { t: 'unequip', slot: 'helm' }, T0 + 90_000);
  assert.equal(slotDurability(s, 'weapon1')?.left, 100);
  assert.equal(s.repair, null);
});

test('сломанный инструмент остаётся и чинится; без станции — нельзя', () => {
  const s = makeShelter();
  const tool = makeTool('tool_axe_stone');
  tool.left = 0;
  s.base.tools.push(tool);
  assert.equal((repairQuote(s, { tool: 0 }) as { reason?: string }).reason, 'no_station');
  s.base.buildings.workbench = built(3);
  assert.equal(repairQuote(s, { tool: 0 }).ok, true);
});

test('ремонтный набор возвращает 40%', () => {
  const s = hero();
  s.wardrobe.left.body = 10;
  s.storage.add('kit_repair', 1);
  act(s, { t: 'repair_kit', slot: 'body' }, T0);
  assert.equal(slotDurability(s, 'body')?.left, 50);
  assert.equal(s.storage.count('kit_repair'), 0);
});

test('труба и самопал чинятся по рецепту', () => {
  const s = hero();
  s.base.buildings.workbench = built(1);
  s.wardrobe.worn.wpn_pipe = [30];
  s.wardrobe.worn.gun_zip_revolver = [75];
  s.wardrobe.items = { wpn_pipe: 1, gun_zip_revolver: 1 };
  for (const item of ['wpn_pipe', 'gun_zip_revolver']) {
    const q = repairQuote(s, { item });
    assert.deepEqual(q.ok && q.cost, { res_iron: 1 }, item);
  }
});

test('ремнабор в вылазке: сначала списывается износ боя, потом возвращается 40%', () => {
  const s = hero();
  s.storage.add('kit_repair', 1);
  const f = makeFight(s, []);
  const max = slotDurability(s, 'body')!.max;
  f.wear.armor = 30;
  f.s.wardrobe.left.body = max - 30;
  act(s, { t: 'repair_kit', slot: 'body', wear: { ...f.wear } }, T0);
  syncWear(f, s);
  assert.equal(slotDurability(s, 'body')!.left, max - 30 + Math.ceil(max * 0.4) > max ? max : max - 30 + Math.ceil(max * 0.4));
  assert.deepEqual(slotDurability(f.s, 'body'), slotDurability(s, 'body'));
  assert.deepEqual(f.wear, { weapon1: 0, weapon2: 0, armor: 0 });
  assert.equal(stock(f, 'kit_repair'), 0);
  assert.equal(badAction({ t: 'repair_kit', slot: 'body', wear: { weapon1: -1, weapon2: 0, armor: 0 } }) === null, false);
  assert.equal(badAction({ t: 'repair_kit', slot: 'body' }), null);
});
