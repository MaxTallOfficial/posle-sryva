// Ревизия 2026-12-13, задачи 1–2: у построек и ящиков беты и этапа 2 части движутся.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, readFileSync } from 'node:fs';
import { MOTION, LOOT_HINGE, hingeAxis, hingeSign, fromRecord, partsMove, chargeCycle, CHARGE_SEC } from '../src/motion.ts';
import { OUT, text } from '../tools/motion.mjs';

function nodeNames(model: string): string[] | null {
  const path = new URL(`../../art/export/${model}.glb`, import.meta.url);
  if (!existsSync(path)) return null;
  const b = readFileSync(path);
  if (b.toString('latin1', 0, 4) !== 'glTF') return null; // LFS-указатель
  const json = JSON.parse(b.toString('utf8', 20, 20 + b.readUInt32LE(12))) as { nodes: { name?: string }[] };
  return json.nodes.map((n) => (n.name ?? '').replace(/^.*\./, ''));
}

/** движущихся узлов в модели нет — доделать в Blender (anim.md) */
// у ящика-хранилища крышка в модели уже открыта: закрыть её — в Blender
const NEEDS_BLENDER = ['stash_box_1', 'stash_box_2', 'workbench_5'];

for (const model of ['storage', 'wardrobe_1', 'stash_box_1', 'stash_box_2', 'medbay', 'sawmill_1', 'sawmill_2', 'sawmill_3',
  'stonecutter_1', 'stonecutter_2', 'smelter_1', 'smelter_2', 'loom_1', 'kitchen', 'forge', 'assembly_rig_1', 'assembly_rig_2',
  'workbench_2', 'workbench_5']) {
  test(`${model}: есть что двигать`, (t) => {
    const names = nodeNames(model);
    if (!names) return t.skip('модели нет на диске');
    const moving = names.filter((n) => Object.hasOwn(MOTION, n));
    assert.equal(moving.length > 0, !NEEDS_BLENDER.includes(model), `${model}: ${moving.join(', ') || 'ничего'}`);
  });
}

for (const box of ['loot_container', 'loot_fusebox', 'loot_boxes']) {
  test(`${box}: открывается`, (t) => {
    const names = nodeNames(box);
    if (!names) return t.skip('модели нет на диске');
    assert.ok(names.some((n) => LOOT_HINGE.test(n)));
  });
}

test('петля: крышка откидывается вверх, дверь — от модели', () => {
  const lid = hingeAxis([0.5, 0.03, 0.3]);
  assert.deepEqual([lid.lid, lid.axis], [true, [1, 0, 0]]);
  // крышка лежит от петли в сторону +z: вверх — это отрицательный угол вокруг x
  assert.equal(hingeSign(lid.axis, [0, 0, 0.3], [0, 1, 0]), -1);
  const door = hingeAxis([0.3, 0.8, 0.02]);
  assert.deepEqual([door.lid, door.axis, door.normal], [false, [0, 1, 0], [0, 0, 1]]);
  // левая и правая створки открываются в разные стороны
  assert.equal(hingeSign(door.axis, [0.3, 0, 0], [0, 0, 1]), -hingeSign(door.axis, [-0.3, 0, 0], [0, 0, 1]));
});

test('motion.json собран из нынешних записей (иначе: node tools/motion.mjs)', () => {
  assert.equal(readFileSync(OUT, 'utf8'), text());
});

test('движение по записи: дверца в одну сторону, качание в обе, ход от покоя', () => {
  assert.deepEqual(fromRecord('door_l', { type: 'hinge', axis: 'y', range: [0, -100] }), { kind: 'hinge', deg: -100, axis: 'y', when: 'near' });
  assert.equal(fromRecord('crucible', { type: 'hinge', axis: 'z', range: [-4, 4] })?.kind, 'rock');
  assert.deepEqual(fromRecord('carriage', { type: 'slide', axis: 'x', range: [-1, 2] }), { kind: 'slide', m: 1.5, mid: 0.5, hz: 0.25, axis: 'x' });
  assert.equal(fromRecord('belt', { type: 'fixed' }), null);
});

test('ремень пилорамы (scroll) не пропущен: дрожит, пока идёт работа', () => {
  assert.equal(fromRecord('belt', { type: 'scroll' })?.kind, 'shake');
});

test('постройка без очереди (стенд, гардероб) оживает, когда герой рядом; стенд — и пока идёт стройка', () => {
  const at = { slots: 0, queued: 0, near: false, building: false, id: 'wardrobe' };
  assert.equal(partsMove(at), false);
  assert.equal(partsMove({ ...at, near: true }), true);
  assert.equal(partsMove({ ...at, building: true }), false);
  assert.equal(partsMove({ ...at, id: 'assembly_rig', building: true }), true);
});

test('постройка с очередью движется только за работой', () => {
  const at = { slots: 10, queued: 0, near: true, building: true, id: 'sawmill' };
  assert.equal(partsMove(at), false);
  assert.equal(partsMove({ ...at, queued: 1, near: false }), true);
});

test('загрузка печи: крышка в сторону, потом бадья наверх и в котёл, потом всё назад', () => {
  const at = (t: number) => chargeCycle(t);
  assert.deepEqual(at(0), { lift: 0, swing: 0, skip: 0, tip: 0, tap: 0 });
  // крышка открыта раньше, чем тронулась бадья
  for (let t = 0; t < CHARGE_SEC; t += 0.1) {
    const c = at(t);
    if (c.skip > 0) assert.deepEqual([c.lift, c.swing], [1, 1], `бадья едет под крышкой, t=${t}`);
    if (c.tip > 0) assert.equal(c.skip, 1, `опрокинулась не наверху, t=${t}`);
    if (c.swing > 0) assert.equal(c.lift, 1, `крышка повёрнута не поднятой, t=${t}`);
    if (c.tap > 0) assert.equal(c.lift, 0, `слив при открытой крышке, t=${t}`);
    for (const v of Object.values(c)) assert.ok(v >= 0 && v <= 1);
  }
  assert.equal(Math.max(...[...Array(240)].map((_, i) => at(i / 10).tip)), 1);
  assert.deepEqual(at(CHARGE_SEC), at(0));
});
