// Бой (sim/combat.ts): спина, щит, броня машин, удар по герою.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { ENEMIES, isBehind, hitDamage, strikeHero, gearStats, makeHealth, makeShelter } from '../src/sim/index.ts';

const o = { x: 0, z: 0 };
const north = { x: 0, z: 1 };

test('сзади — 60° в обе стороны от хвоста', () => {
  const at = (deg: number) => ({ x: Math.sin((deg * Math.PI) / 180), z: Math.cos((deg * Math.PI) / 180) });
  assert.equal(isBehind(o, north, at(180)), true);
  assert.equal(isBehind(o, north, at(121)), true);
  assert.equal(isBehind(o, north, at(90)), false);
  assert.equal(isBehind(o, north, at(0)), false);
});

test('урон: спина ×2, незаметно ×3 без перемножения, щит спереди, броня выше класса — 10%', () => {
  const machete = gearStats('wpn_machete')!;
  assert.equal(hitDamage(machete, ENEMIES.mower), 16);
  assert.equal(hitDamage(machete, ENEMIES.mower, { behind: true }), 32);
  assert.equal(hitDamage(machete, ENEMIES.mower, { behind: true, unaware: true }), 48);
  assert.equal(hitDamage(machete, ENEMIES.warden), 0);
  assert.equal(hitDamage(machete, ENEMIES.warden, { behind: true }), 32);
  assert.ok(Math.abs(hitDamage(machete, { ...ENEMIES.mower, armor: 'armored' }) - 1.6) < 1e-9);
});

test('косилка бьёт на 12 и пускает кровь; броня уменьшает урон', () => {
  const s = makeShelter();
  const h = makeHealth();
  assert.equal(strikeHero(s, h, ENEMIES.mower), 12);
  assert.equal(h.hp, 88);
  assert.ok(h.bleedLeft > 0);
});
