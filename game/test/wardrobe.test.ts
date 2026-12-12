// Гардероб (sim/wardrobe.ts): вид снаряжения, надеть и снять, переезд со склада, образы, запись.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { RECIPES, RESOURCES, armorOf, damageTaken, gearStats, packSlots, speedFactor, act, badAction, gearKind, makeShelter, parseShelter, serializeShelter, wardrobeLevel, outfitLimit } from '../src/sim/index.ts'
import { levelNeed } from '../src/strings.ts';

const T0 = Date.UTC(2026, 11, 10, 12);

/** Построенный гардероб без стройки: как после первого уровня. */
function withWardrobe() {
  const s = makeShelter();
  s.base.buildings.wardrobe = { level: 1, queue: [], headEndsAt: null, ready: {} };
  return s;
}

test('вид снаряжения по ключу: оружие, броня, рюкзак, одежда; ресурсы — не снаряжение', () => {
  assert.equal(gearKind('wpn_pipe'), 'weapon');
  assert.equal(gearKind('gun_zip_revolver'), 'weapon');
  assert.equal(gearKind('bp_fragment'), null);
  assert.equal(gearKind('ar_iron_helm'), 'helm');
  assert.equal(gearKind('ar_titan_body'), 'body');
  assert.equal(gearKind('ar_cloth_boots'), 'boots');
  assert.equal(gearKind('bp_dural'), 'pack');
  assert.equal(gearKind('pack_skin_canvas'), null);
  assert.equal(gearKind('cl_cap'), 'fit_head');
  assert.equal(gearKind('cl_jeans'), 'fit_bottom');
  assert.equal(gearKind('res_logs'), null);
  assert.equal(gearKind('ammo_scrap'), null);
  assert.equal(gearKind('мод:wpn_laser'), 'weapon');
});

test('до постройки снаряжение лежит на складе и надевается оттуда', () => {
  const s = makeShelter();
  s.storage.add('wpn_pipe', 1);
  assert.equal(wardrobeLevel(s), 0);
  assert.equal(act(s, { t: 'equip', item: 'wpn_pipe' }, T0).ok, true);
  assert.equal(s.wardrobe.equipped.weapon1, 'wpn_pipe');
  assert.equal(s.storage.count('wpn_pipe'), 0);
  assert.equal(act(s, { t: 'unequip', slot: 'weapon1' }, T0).ok, true);
  assert.equal(s.storage.count('wpn_pipe'), 1);
});

test('после постройки всё снаряжение со склада переезжает в гардероб, остальное остаётся', () => {
  const s = makeShelter();
  s.storage.addAll({ wpn_pipe: 1, gun_zip_revolver: 1, ammo_scrap: 20, res_logs: 5, med_bandage: 2 });
  s.base.buildings.wardrobe = { level: 1, queue: [], headEndsAt: null, ready: {} };
  act(s, { t: 'sync' }, T0);
  assert.deepEqual(s.wardrobe.items, { wpn_pipe: 1, gun_zip_revolver: 1 });
  assert.equal(s.storage.count('ammo_scrap'), 20);
  assert.equal(s.storage.count('wpn_pipe'), 0);
  // найденное и купленное потом тоже уходит в гардероб
  s.storage.add('wpn_pipe', 1);
  act(s, { t: 'sync' }, T0);
  assert.equal(s.wardrobe.items.wpn_pipe, 2);
});

test('оружие занимает свободный из двух слотов; смена возвращает прежнее; чужой слот — отказ', () => {
  const s = withWardrobe();
  s.wardrobe.items = { wpn_pipe: 1, gun_zip_revolver: 1 };
  act(s, { t: 'equip', item: 'wpn_pipe' }, T0);
  act(s, { t: 'equip', item: 'gun_zip_revolver' }, T0);
  assert.deepEqual(s.wardrobe.equipped, { weapon1: 'wpn_pipe', weapon2: 'gun_zip_revolver' });
  assert.deepEqual(s.wardrobe.items, {});
  assert.deepEqual(act(s, { t: 'equip', item: 'wpn_pipe', slot: 'helm' }, T0), { t: 'equip', ok: false, reason: 'bad_slot' });
  assert.deepEqual(act(s, { t: 'equip', item: 'res_logs' }, T0), { t: 'equip', ok: false, reason: 'not_gear' });
  assert.deepEqual(act(s, { t: 'equip', item: 'ar_iron_helm' }, T0).ok, false);
  s.wardrobe.items = { wpn_pipe: 1 };
  act(s, { t: 'equip', item: 'wpn_pipe', slot: 'weapon2' }, T0);
  assert.equal(s.wardrobe.equipped.weapon2, 'wpn_pipe');
  assert.deepEqual(s.wardrobe.items, { gun_zip_revolver: 1 });
});

test('образы: уровень задаёт число, образ надевает, чего нет — в missing', () => {
  const s = withWardrobe();
  assert.equal(outfitLimit(1), 1);
  s.wardrobe.items = { wpn_pipe: 1, gun_zip_revolver: 1 };
  act(s, { t: 'equip', item: 'wpn_pipe' }, T0);
  act(s, { t: 'equip', item: 'gun_zip_revolver' }, T0);
  assert.equal(act(s, { t: 'set_save', n: 0 }, T0).ok, true);
  assert.equal(act(s, { t: 'set_save', n: 1 }, T0).ok, false, 'на первом уровне один комплект');
  act(s, { t: 'unequip', slot: 'weapon2' }, T0);
  act(s, { t: 'unequip', slot: 'weapon1' }, T0);
  s.wardrobe.items = { wpn_pipe: 1 };
  const r = act(s, { t: 'set_apply', n: 0 }, T0);
  assert.deepEqual(r, { t: 'set_apply', ok: true, missing: ['gun_zip_revolver'] });
  assert.equal(s.wardrobe.equipped.weapon1, 'wpn_pipe');
  assert.equal(act(s, { t: 'set_apply', n: 3 }, T0).ok, false);
});

test('образы и комплекты считаются отдельно: образ — только прикид, комплект — только снаряжение', () => {
  const s = withWardrobe();
  s.wardrobe.items = { wpn_pipe: 1, cl_cap: 1 };
  act(s, { t: 'equip', item: 'wpn_pipe' }, T0);
  act(s, { t: 'equip', item: 'cl_cap' }, T0);
  assert.equal(act(s, { t: 'outfit_save', n: 0 }, T0).ok, true);
  assert.equal(act(s, { t: 'set_save', n: 0 }, T0).ok, true, 'комплект не занимает место образа');
  assert.deepEqual(s.wardrobe.outfits[0], { fit_head: 'cl_cap' });
  assert.deepEqual(s.wardrobe.sets[0], { weapon1: 'wpn_pipe' });
});

test('форма действий', () => {
  assert.notEqual(badAction({ t: 'equip', item: 'nope' }), null);
  assert.notEqual(badAction({ t: 'unequip', slot: 'hands' }), null);
  assert.notEqual(badAction({ t: 'outfit_save', n: 9 }), null);
  assert.equal(badAction({ t: 'equip', item: 'wpn_pipe', slot: 'weapon2' }), null);
});

test('запись: гардероб переживает сохранение; старая запись читается; снаряжение на складе при чтении переезжает', () => {
  const s = withWardrobe();
  s.wardrobe.items = { wpn_pipe: 2 };
  act(s, { t: 'equip', item: 'wpn_pipe' }, T0);
  act(s, { t: 'outfit_save', n: 0 }, T0);
  const r = parseShelter(serializeShelter(s), T0);
  assert.ok(r.ok);
  assert.deepEqual(r.ok && r.shelter.wardrobe, s.wardrobe);
  const raw = JSON.parse(serializeShelter(makeShelter()));
  assert.equal('wardrobe' in raw, false);
  // запись с гардеробом и снаряжением на складе (было до постройки)
  const old = JSON.parse(serializeShelter(s));
  old.storage.gun_zip_revolver = 1;
  const r2 = parseShelter(JSON.stringify(old), T0);
  assert.ok(r2.ok && r2.shelter.wardrobe.items.gun_zip_revolver === 1 && r2.shelter.storage.count('gun_zip_revolver') === 0);
});

test('всё снаряжение из содержимого игры распознаётся и надевается', () => {
  const gear = Object.keys(RESOURCES).filter((id) => gearKind(id) !== null);
  for (const id of ['wpn_machete', 'wpn_fireaxe', 'ar_iron_body', 'bp_cloth', 'cl_cap', 'cl_travel_pants', 'cl_travel_boots', 'cl_travel_cloak']) assert.ok(gear.includes(id), id);
  const s = withWardrobe();
  for (const id of gear) s.wardrobe.items[id] = 1;
  for (const id of gear) assert.equal(act(s, { t: 'equip', item: id as never }, T0).ok, true, id);
  // слотов оружия два, а стволов больше: лишнее вернулось в гардероб, ничего не пропало
  const worn = Object.values(s.wardrobe.equipped).length;
  const left = Object.values(s.wardrobe.items).reduce((a, b) => a + b, 0);
  assert.equal(worn + left, gear.length);
  assert.ok(s.wardrobe.equipped.weapon1 && s.wardrobe.equipped.weapon2 && s.wardrobe.equipped.fit_head && s.wardrobe.equipped.pack);
});

test('мачете с кузницы после «Забрать» попадает в гардероб, а не на склад', () => {
  const s = withWardrobe();
  s.base.buildings.forge = { level: 1, queue: [], headEndsAt: null, ready: {} };
  s.storage.addAll({ res_iron: 4, res_planks: 1 });
  s.base.masters = { forge: 1 };
  assert.equal(act(s, { t: 'enqueue', recipe: 'wpn_machete', count: 1 }, T0).ok, true);
  const later = T0 + 3600 * 1000;
  act(s, { t: 'collect', building: 'forge' }, later);
  assert.equal(s.wardrobe.items.wpn_machete, 1);
  assert.equal(s.storage.count('wpn_machete'), 0);
});

test('характеристики: броня считается по надетому, 17 срезает половину, железо замедляет, рюкзак даёт ячейки', () => {
  const s = withWardrobe();
  s.wardrobe.items = { ar_iron_helm: 1, ar_iron_body: 1, ar_iron_boots: 1, bp_cloth: 1, wpn_machete: 1 };
  for (const id of Object.keys(s.wardrobe.items)) act(s, { t: 'equip', item: id as never }, T0);
  assert.equal(armorOf(s), 15);
  assert.equal(packSlots(s), 5);
  assert.equal(speedFactor(s), 0.85);
  assert.equal(damageTaken(34, 17), 17);
  assert.deepEqual(gearStats('wpn_machete'), { tier: 1, hit: 'slash', dmg: 16, rate: 1.2, range: 1.6, durability: 100, pierce: 'light' });
  assert.equal(gearStats('res_logs'), undefined);
});

test('тканевая броня делается на верстаке 2-го уровня, на первом — нет', () => {
  const s = makeShelter();
  s.base.buildings.workbench = { level: 1, queue: [], headEndsAt: null, ready: {} };
  s.storage.add('res_cloth', 6);
  assert.deepEqual(act(s, { t: 'enqueue', recipe: 'ar_cloth_body', count: 1 }, T0), { t: 'enqueue', ok: false, reason: 'low_level' });
  s.base.buildings.workbench!.level = 2;
  assert.equal(act(s, { t: 'enqueue', recipe: 'ar_cloth_body', count: 1 }, T0).ok, true);
});

test('причина «мало уровня» называет постройку и уровень', () => {
  assert.equal(levelNeed(RECIPES.ar_cloth_body), 'Нужен верстак ур. 2');
  assert.equal(levelNeed(undefined), 'Сначала улучши постройку');
});

test('разбор снаряжения: половина материалов вниз, но не меньше 1; вещь исчезает, материалы на складе', () => {
  const s = withWardrobe();
  s.wardrobe.items = { ar_iron_body: 1, wpn_machete: 1, res_logs: 0 };
  const cost = RECIPES.ar_iron_body.cost;
  const r = act(s, { t: 'dismantle', item: 'ar_iron_body' }, T0);
  assert.equal(r.ok, true);
  for (const [res, n] of Object.entries(cost)) assert.equal(s.storage.count(res as never), Math.max(1, Math.floor((n as number) / 2)), res);
  assert.equal(s.wardrobe.items.ar_iron_body, undefined);
  assert.deepEqual(act(s, { t: 'dismantle', item: 'ar_iron_body' }, T0), { t: 'dismantle', ok: false, reason: 'none' });
  assert.deepEqual(act(s, { t: 'dismantle', item: 'res_logs' }, T0), { t: 'dismantle', ok: false, reason: 'not_gear' });
});

test('старые ключи вещей в сохранении читаются по таблице алиасов', () => {
  const s = withWardrobe();
  s.wardrobe.items = { ar_iron_body: 1, cl_cap: 1 };
  const old = serializeShelter(s).replaceAll('ar_iron_body', 'arm_iron_body').replaceAll('cl_cap', 'cloth_cap');
  assert.ok(old.includes('arm_iron_body'));
  const r = parseShelter(old, T0);
  assert.ok(r.ok);
  assert.deepEqual(r.ok && r.shelter.wardrobe.items, { ar_iron_body: 1, cl_cap: 1 });
});

test('продажа снаряжения: половина цен материалов, не надетое, с ядром нельзя', () => {
  const s = withWardrobe();
  s.wardrobe.items = { ar_iron_body: 1, wpn_machete: 1 };
  const want = Math.max(1, Math.floor(Object.entries(RECIPES.ar_iron_body.cost).reduce((a, [r, n]) => a + (RESOURCES[r as keyof typeof RESOURCES].sell ?? 0) * (n ?? 0), 0) / 2));
  const c0 = s.credits;
  assert.deepEqual(act(s, { t: 'sell_gear', item: 'ar_iron_body' }, T0), { t: 'sell_gear', ok: true, credits: want });
  assert.equal(s.credits, c0 + want);
  assert.deepEqual(act(s, { t: 'sell_gear', item: 'ar_iron_body' }, T0), { t: 'sell_gear', ok: false, reason: 'none' });
  assert.deepEqual(act(s, { t: 'sell_gear', item: 'res_logs' }, T0), { t: 'sell_gear', ok: false, reason: 'not_gear' });
});

test('слоты лица и аксессуара; именная вещь не продаётся и не разбирается', () => {
  assert.equal(gearKind('cl_scout_visor'), 'fit_face');
  assert.equal(gearKind('cl_respirator'), 'fit_face');
  assert.equal(gearKind('cl_drone_charm'), 'fit_acc');
  assert.equal(gearKind('cl_beanie'), 'fit_head');
  const s = withWardrobe();
  s.wardrobe.items = { ar_iron_body: 1 };
  RESOURCES.ar_iron_body.unique = true;
  try {
    assert.deepEqual(act(s, { t: 'sell_gear', item: 'ar_iron_body' }, T0), { t: 'sell_gear', ok: false, reason: 'unique' });
    assert.deepEqual(act(s, { t: 'dismantle', item: 'ar_iron_body' }, T0), { t: 'dismantle', ok: false, reason: 'unique' });
  } finally {
    delete RESOURCES.ar_iron_body.unique;
  }
});
