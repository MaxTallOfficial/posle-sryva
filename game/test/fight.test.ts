// Бой на вылазке (sim/fight.ts).
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ENEMIES, act, badAction, brokenParts, gearStats, held, makeFight, makeShelter, report, stepFight, strike, swing, switchWeapon, useHeal } from '../src/sim/index.ts';

const T0 = Date.UTC(2026, 11, 12, 12);
const ME = { x: 0, z: 0 };
const still = { ...ME, moving: false, crouch: false, visible: true };
const run = (f: ReturnType<typeof makeFight>, sec: number) => { for (let t = 0; t < sec; t += 0.05) stepFight(f, still, 0.05); };

test('без оружия — труба; удар в спину незамеченной косилки ×3', () => {
  const f = makeFight(makeShelter(), [{ kind: 'mower', at: { x: 0, z: 1.2 }, face: { x: 0, z: 1 } }]);
  assert.deepEqual(held(f), { id: 'wpn_pipe', loaner: true });
  const r = swing(f, ME, { x: 0, z: 1 });
  assert.ok(r.ok && r.target === 0);
  assert.equal(swing(f, ME, { x: 0, z: 1 }).ok, false);
  assert.deepEqual(strike(f, 0, ME), { damage: 45, killed: false, crit: true });
  assert.equal(f.foes[0].m.mode, 'chase');
});

test('косилка подходит и бьёт; броня и оружие тают только после fight_end', () => {
  const s = makeShelter();
  s.storage.addAll({ ar_iron_body: 1, wpn_machete: 1 });
  act(s, { t: 'equip', item: 'ar_iron_body' }, T0);
  act(s, { t: 'equip', item: 'wpn_machete' }, T0);
  const f = makeFight(s, [{ kind: 'mower', at: { x: 0, z: 2 }, face: { x: 0, z: -1 } }]);
  run(f, 4);
  assert.ok(f.health.hp < 100 && f.wear.armor > 0);
  swing(f, ME, { x: 0, z: 1 });
  assert.equal(s.wardrobe.left.body, undefined);
  const end = { t: 'fight_end' as const, ...report(f) };
  assert.equal(badAction(end), null);
  act(s, end, T0);
  assert.equal(s.wardrobe.left.body, 100 - f.wear.armor);
  assert.equal(s.wardrobe.left.weapon1, 99);
});

test('смерть снимает ещё четверть брони; машину можно убить', () => {
  const s = makeShelter();
  s.storage.addAll({ ar_iron_body: 1 });
  act(s, { t: 'equip', item: 'ar_iron_body' }, T0);
  act(s, { t: 'fight_end', wear: { weapon1: 0, weapon2: 0, armor: 2 }, used: {}, dead: true }, T0);
  assert.equal(s.wardrobe.left.body, 73);
  const f = makeFight(s, [{ kind: 'mower', at: { x: 0, z: 1 }, face: { x: 0, z: -1 } }]);
  for (let i = 0; i < 10 && f.foes[0].hp > 0; i++) { f.cool = 0; swing(f, ME, { x: 0, z: 1 }); strike(f, 0, ME); }
  assert.equal(f.foes[0].hp, 0);
  assert.equal(strike(f, 0, ME), null);
});

test('огнестрел тратит патроны, бинт — из склада; второе оружие по смене', () => {
  const s = makeShelter();
  s.storage.addAll({ gun_zip_revolver: 1, wpn_pipe: 1 });
  act(s, { t: 'equip', item: 'wpn_pipe' }, T0);
  act(s, { t: 'equip', item: 'gun_zip_revolver' }, T0);
  s.storage.addAll({ ammo_scrap: 1, med_bandage: 1 });
  const f = makeFight(s, [{ kind: 'mower', at: { x: 0, z: 5 } }]);
  assert.equal(useHeal(f, 'bandage'), false);
  assert.equal(switchWeapon(f), true);
  assert.equal(swing(f, ME, { x: 0, z: 1 }).ok, true);
  f.cool = 0;
  assert.deepEqual(swing(f, ME, { x: 0, z: 1 }), { ok: false, reason: 'no_ammo' });
  f.health.hp = 50;
  assert.equal(useHeal(f, 'bandage'), true);
  act(s, { t: 'fight_end', ...report(f) }, T0);
  assert.equal(s.storage.count('ammo_scrap'), 0);
  assert.equal(s.storage.count('med_bandage'), 0);
  assert.ok(ENEMIES.mower.hp > 0);
});

const facingNorth = (s = makeShelter()) => {
  const f = makeFight(s, [{ kind: 'mower', at: { x: 0, z: 0 }, face: { x: 0, z: 1 } }]);
  f.foes[0].m.mode = 'chase';
  return f;
};
const front = { x: 0, z: 1 }, side = { x: 1, z: 0 }, back = { x: 0, z: -1 };

test('поломка по частям: спереди датчик, сбоку колёса, сзади корпус; вид удара множит урон', () => {
  // труба дробящая: по твёрдому (датчик, корпус) ×1,25, по мягким колёсам ×0,75
  const dmg = gearStats('wpn_pipe')!.dmg!;
  const a = facingNorth();
  assert.equal(strike(a, 0, front)!.damage, dmg * 1.25);
  const b = facingNorth();
  assert.equal(strike(b, 0, side)!.damage, dmg * 0.75);
  const c = facingNorth();
  assert.equal(strike(c, 0, back)!.damage, dmg * 2 * 1.25);
  assert.deepEqual(c.foes[0].parts, undefined);
});

test('сломанный узел даёт эффект и счёт: датчик и колёса', () => {
  const f = facingNorth();
  const broke: string[] = [];
  for (let i = 0; i < 2; i++) { const r = strike(f, 0, front)!; if (r.broke) broke.push(r.broke); }
  assert.deepEqual(broke, ['sensor']);
  assert.equal(f.foes[0].m.broken?.sensor, true);
  assert.equal(f.foes[0].m.broken?.drive, undefined);
  for (let i = 0; i < 2; i++) strike(f, 0, side);
  assert.equal(f.foes[0].m.broken?.drive, true);
  assert.equal(brokenParts(f.foes[0]), 2);
});
