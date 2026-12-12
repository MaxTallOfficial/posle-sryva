// Выбор цели (sim/target.ts): сектор, видимость, удержание, автоприцел телефона.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { pickTarget, autoAim, aimWeapon, gearStats, type AimMachine } from '../src/sim/index.ts';

const hero = { x: 0, z: 0 };
const ahead = { x: 0, z: 1 };
const melee = { kind: 'melee' as const, range: 3 };
const gun = { kind: 'gun' as const, range: 10 };
/** Машина на расстоянии r под углом deg от направления вперёд. */
const at = (id: number, r: number, deg: number, visible = true): AimMachine =>
  ({ id, x: r * Math.sin((deg * Math.PI) / 180), z: r * Math.cos((deg * Math.PI) / 180), visible });

test('ширина сектора: ближнее 90°, огнестрел 30°, дальность оружия', () => {
  assert.equal(pickTarget(hero, ahead, melee, [at(1, 2, 44)]), 1);
  assert.equal(pickTarget(hero, ahead, melee, [at(1, 2, 46)]), null);
  assert.equal(pickTarget(hero, ahead, gun, [at(1, 5, 14)]), 1);
  assert.equal(pickTarget(hero, ahead, gun, [at(1, 5, 16)]), null);
  assert.equal(pickTarget(hero, ahead, melee, [at(1, 3.2, 0)]), null);
});

test('ближайшая видимая; за укрытием не считается', () => {
  assert.equal(pickTarget(hero, ahead, gun, [at(1, 6, 0), at(2, 4, 5), at(3, 2, 0, false)]), 2);
});

test('цель держится до края сектора + 10°', () => {
  assert.equal(pickTarget(hero, ahead, gun, [at(1, 5, 24)], 1), 1);
  assert.equal(pickTarget(hero, ahead, gun, [at(1, 5, 26)], 1), null);
});

test('другая отбирает цель, только если ближе на 1 м', () => {
  assert.equal(pickTarget(hero, ahead, gun, [at(1, 5, 0), at(2, 4.5, 3)], 1), 1);
  assert.equal(pickTarget(hero, ahead, gun, [at(1, 5, 0), at(2, 4, 3)], 1), 2);
});

test('телефон: на ближайшую со всех сторон, без целей — куда идёт', () => {
  const a = autoAim(hero, ahead, melee, [at(1, 2, 180)]);
  assert.equal(a.target, 1);
  assert.ok(a.dir.z < 0);
  assert.deepEqual(autoAim(hero, ahead, melee, []), { dir: ahead, target: null });
  assert.equal(autoAim(hero, ahead, melee, [at(1, 2.5, 90), at(2, 2, -90)], 1).target, 1);
});

test('дальности из Схемы крафтов 10.1: у всего оружия в игре есть дальность', () => {
  const expected = { wpn_pipe: 1.6, wpn_machete: 1.6, wpn_fireaxe: 1.8, gun_zip_revolver: 7 };
  for (const [id, range] of Object.entries(expected)) assert.equal(aimWeapon(gearStats(id))?.range, range, id);
  assert.equal(aimWeapon(gearStats('gun_zip_revolver'))?.kind, 'gun');
  assert.equal(aimWeapon(gearStats('wpn_pipe'))?.kind, 'melee');
});
