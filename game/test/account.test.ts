// Смена убежища по коду: прежнее помнится, к нему можно вернуться (net.ts).
import { test } from 'node:test';
import assert from 'node:assert/strict';

const mem = new Map<string, string>();
Object.assign(globalThis, {
  localStorage: { getItem: (k: string) => mem.get(k) ?? null, setItem: (k: string, v: string) => void mem.set(k, v), removeItem: (k: string) => void mem.delete(k) },
  addEventListener: () => {},
  window: globalThis,
  document: { addEventListener: () => {} },
  fetch: async (path: string) => new Response(JSON.stringify(path === '/api/link/claim' ? { id: 'b', token: '2' } : { now: 0 }), { status: 200 }),
});

test('код меняет убежище, прежнее остаётся и возвращается', async () => {
  const { claimCode, hasPreviousShelter, returnShelter } = await import('../src/net.ts');
  mem.set('account', JSON.stringify({ id: 'a', token: '1' }));
  assert.equal(hasPreviousShelter(), false);
  assert.equal(await returnShelter('shelter'), 'none');
  assert.equal(await claimCode('123456', 'shelter'), 'ok');
  assert.equal(JSON.parse(mem.get('account')!).id, 'b');
  assert.equal(hasPreviousShelter(), true);
  assert.equal(await returnShelter('shelter'), 'ok');
  assert.equal(JSON.parse(mem.get('account')!).id, 'a');
  assert.equal(JSON.parse(mem.get('account.prev')!).id, 'b');
});
