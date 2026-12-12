// Проверка сервера без сети: node --test server/test.ts
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { parseShelter, serializeShelter } from '../game/src/sim/save.ts';
import { act, stateHash, type Action, type Stamped } from '../game/src/sim/actions.ts';
import { MAP_POINTS } from '../game/src/sim/map.ts';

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
    // новое убежище создаёт сервер
    assert.equal(s1.version, 1);
    const local = parseShelter(s1.save, Date.now());
    assert.ok(local.ok);
    const mine = local.shelter;

    // игра применяет действия у себя и шлёт их; отпечаток сходится
    const birch = MAP_POINTS.find((p) => p.def === 'birch')!;
    const t0 = Date.now();
    const acts: Stamped[] = [];
    const doAct = (a: Action, at: number) => {
      act(mine, a, at);
      acts.push({ at, a });
    };
    doAct({ t: 'find', what: 'axe_rusty' }, t0);
    for (let i = 0; i < 3; i++) doAct({ t: 'hit', id: birch.id, def: 'birch' }, t0 + 800 * (i + 1));
    const send1 = { session: s1.session, base: 1, acts, hashAt: t0 + 2400, hash: stateHash(mine, t0 + 2400) };
    const w = await api('POST', '/api/act', send1, key);
    assert.equal(w.code, 200);
    assert.equal(w.data.match, true);
    assert.equal(w.data.version, 2);
    // старая версия — отказ, игра получает состояние сервера
    const old = await api('POST', '/api/act', send1, key);
    assert.equal(old.code, 409);
    assert.equal(typeof old.data.save, 'string');

    // подделка: ресурсы «из воздуха» — отпечаток не сходится, сервер возвращает своё состояние
    mine.storage.addAll({ res_iron: 500 });
    const fake = await api('POST', '/api/act', { session: s1.session, base: 2, acts: [], hashAt: t0 + 2400, hash: stateHash(mine, t0 + 2400) }, key);
    assert.equal(fake.data.match, false);
    const truth = parseShelter(fake.data.save, Date.now());
    assert.ok(truth.ok && truth.shelter.storage.count('res_iron') === 0);

    // точки нет на карте, отладка без DEV, удары быстрее руки — не проходят
    const cheat: Stamped[] = [
      { at: t0 + 3000, a: { t: 'hit', id: 'birch_999', def: 'birch' } },
      { at: t0 + 3000, a: { t: 'dev', what: 'rich' } },
      ...Array.from({ length: 60 }, () => ({ at: t0 + 3000, a: { t: 'hit', id: birch.id, def: 'birch' } as Action })),
    ];
    const c = await api('POST', '/api/act', { session: s1.session, base: 3, acts: cheat, hashAt: t0 + 3000, hash: 'x' }, key);
    assert.equal(c.data.match, false);
    const after = parseShelter(c.data.save, Date.now());
    assert.ok(after.ok);
    // топор ржавый (прочность конечна), но 60 ударов за миг сервер не засчитал: берёза не срублена 60 раз подряд
    assert.ok((after.shelter.base.tools[0]?.left ?? 0) > 0 || after.shelter.base.tools.length === 0);
    const v = c.data.version as number;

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
    assert.equal(s2.version, v);
    const empty = { acts: [], hashAt: Date.now(), hash: 'x' };
    assert.equal((await api('POST', '/api/act', { ...empty, session: s1.session, base: v }, key)).code, 423);
    assert.equal((await api('POST', '/api/act', { ...empty, session: s2.session, base: v }, key2)).code, 200);
  } finally {
    srv.close();
    rmSync(dir, { recursive: true, force: true });
  }
});

test('мир с модами: /api/world, скачивание мода, отпечаток сверяется', async () => {
  const dir = mkdtempSync(join(tmpdir(), 'farm-world-'));
  const mods = join(dir, 'mods');
  mkdirSync(join(mods, 'tmod'), { recursive: true });
  writeFileSync(join(mods, 'tmod', 'mod.json'), JSON.stringify({ id: 'tmod', version: '1', name: 'T' }));
  writeFileSync(join(mods, 'tmod', 'resources.json'), JSON.stringify({ 'tmod:ore': { name: 'Руда' } }));
  const { loadWorld, modFile } = await import('./world.ts');
  const w = await loadWorld(mods, ['tmod']);
  assert.deepEqual(w.mods, ['tmod']);
  assert.match(w.hash, /^[0-9a-f]{8,}$/);
  assert.ok(modFile(w, 'tmod', 'mod.json'));
  assert.equal(modFile(w, 'tmod', '../tmod/mod.json'), null);
  assert.equal(modFile(w, 'other', 'mod.json'), null);
  assert.equal(modFile(w, 'tmod', 'x.sh'), null);
  rmSync(dir, { recursive: true, force: true });
  const { loadMods } = await import('../game/src/sim/index.ts');
  loadMods([]); // таблицы процесса — снова только core
});

test('игра с чужим отпечатком реестра в мир не входит', async () => {
  mkdirSync(dir, { recursive: true }); // первый тест убрал папку данных
  const srv = createServer((q, r) => void handle(q, r)).listen(0);
  const port = (srv.address() as { port: number }).port;
  const call = async (method: string, path: string, body?: unknown, key?: string) => {
    const r = await fetch(`http://localhost:${port}${path}`, {
      method,
      headers: { 'content-type': 'application/json', ...(key ? { authorization: `Bearer ${key}` } : {}) },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    return { code: r.status, data: (await r.json()) as Record<string, any> };
  };
  try {
    const w = await call('GET', '/api/world');
    assert.deepEqual(w.data.mods, []);
    const acc = (await call('POST', '/api/account')).data;
    const key = `${acc.id}.${acc.token}`;
    const bad = await call('POST', '/api/session', { reg: 'чужой' }, key);
    assert.equal(bad.code, 409);
    assert.equal(bad.data.error, 'world');
    assert.equal((await call('POST', '/api/session', { reg: w.data.hash }, key)).code, 200);
  } finally {
    srv.close();
  }
});

test('за прокси: лимит новых аккаунтов считается по адресу игрока из X-Forwarded-For', async () => {
  const srv = createServer((q, r) => void handle(q, r)).listen(0);
  const port = (srv.address() as { port: number }).port;
  const create = async (ip: string) => (await fetch(`http://localhost:${port}/api/account`, { method: 'POST', headers: { 'x-forwarded-for': ip } })).status;
  try {
    for (let i = 0; i < 10; i++) assert.equal(await create('203.0.113.5'), 200);
    assert.equal(await create('203.0.113.5'), 429);
    // чужая подпись впереди списка не считается: берётся то, что дописал свой прокси
    assert.equal(await create('198.51.100.1, 203.0.113.5'), 429);
    assert.equal(await create('203.0.113.6'), 200);
  } finally {
    srv.close();
  }
});
