// Проверка сервера без сети: node --test server/test.ts
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { mkdtempSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { makeShelter, serializeShelter } from '../game/src/sim/save.ts';

const dir = mkdtempSync(join(tmpdir(), 'farm-server-'));
process.env.DATA_DIR = dir;
const { handle } = await import('./index.ts');

test('аккаунт, сессия, сохранение, второе устройство, перенос по коду', async () => {
  const srv = createServer((q, r) => void handle(q, r)).listen(0);
  const port = (srv.address() as { port: number }).port;
  const api = async (method: string, path: string, body?: unknown, key?: string) => {
    const r = await fetch(`http://localhost:${port}${path}`, {
      method, body: body === undefined ? undefined : JSON.stringify(body),
      headers: key ? { authorization: `Bearer ${key}` } : {},
    });
    return { code: r.status, data: (await r.json()) as Record<string, any> };
  };
  try {
    const t = await api('GET', '/api/time');
    assert.ok(Math.abs(t.data.now - Date.now()) < 5000);

    const acc = (await api('POST', '/api/account')).data;
    const key = `${acc.id}.${acc.token}`;
    assert.equal((await api('POST', '/api/session', undefined, 'bad')).code, 401);
    const s1 = (await api('POST', '/api/session', undefined, key)).data;
    assert.equal(s1.version, 0);
    assert.equal(s1.save, null);

    const save = serializeShelter(makeShelter());
    const w = await api('PUT', '/api/save', { session: s1.session, base: 0, save }, key);
    assert.equal(w.code, 200);
    assert.equal(w.data.version, 1);
    // старая версия — отказ
    assert.equal((await api('PUT', '/api/save', { session: s1.session, base: 0, save }, key)).code, 409);
    // мусор не принимается
    assert.equal((await api('PUT', '/api/save', { session: s1.session, base: 1, save: '{"x":1}' }, key)).code, 400);

    // перенос: код → новое устройство со своим ключом, старый ключ тоже работает
    const code = (await api('POST', '/api/link', undefined, key)).data.code as string;
    assert.match(code, /^\d{6}$/);
    assert.equal((await api('POST', '/api/link/claim', { code: '000000' })).code, 404);
    const acc2 = (await api('POST', '/api/link/claim', { code })).data;
    assert.equal(acc2.id, acc.id);
    assert.equal((await api('POST', '/api/link/claim', { code })).code, 404, 'код одноразовый');
    const key2 = `${acc2.id}.${acc2.token}`;

    // второе устройство заняло сессию — первое больше не пишет
    const s2 = (await api('POST', '/api/session', undefined, key2)).data;
    assert.equal(s2.version, 1);
    assert.equal(s2.save, save);
    assert.equal((await api('PUT', '/api/save', { session: s1.session, base: 1, save }, key)).code, 423);
    assert.equal((await api('PUT', '/api/save', { session: s2.session, base: 1, save }, key2)).code, 200);
  } finally {
    srv.close();
    rmSync(dir, { recursive: true, force: true });
  }
});
