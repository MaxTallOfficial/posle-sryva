import { test } from 'node:test';
import assert from 'node:assert/strict';

// телефон: грубый указатель; слушатели окна собираем, чтобы слать им события руками
const heard = new Map<string, ((e: unknown) => void)[]>();
Object.assign(globalThis, {
  matchMedia: () => ({ matches: true }),
  addEventListener: (type: string, f: (e: unknown) => void) => heard.set(type, [...(heard.get(type) ?? []), f]),
  document: { body: { classList: { toggle() {} } } },
});
const fire = (type: string, e: object) => heard.get(type)?.forEach((f) => f(e));
const { device } = await import('../src/device.ts');

test('тапы в разных местах не переключают телефон на ПК (совместимые события мыши после касания)', () => {
  for (const [x, y] of [[10, 10], [300, 200], [40, 90]]) {
    fire('pointerdown', { pointerType: 'touch' });
    fire('pointermove', { pointerType: 'touch', clientX: x, clientY: y });
    fire('mousemove', { clientX: x, clientY: y });
    assert.equal(device.kind, 'touch');
  }
});

test('клавиши с экранной клавиатуры в поле ввода не переключают на ПК', () => {
  fire('keydown', { code: 'KeyW', target: { tagName: 'INPUT' } });
  assert.equal(device.kind, 'touch');
});

test('настоящая мышь переключает на ПК, касание — обратно', () => {
  fire('pointermove', { pointerType: 'mouse', clientX: 0, clientY: 0 });
  fire('pointermove', { pointerType: 'mouse', clientX: 100, clientY: 0 });
  assert.equal(device.kind, 'pc');
  fire('pointerdown', { pointerType: 'touch' });
  assert.equal(device.kind, 'touch');
});
