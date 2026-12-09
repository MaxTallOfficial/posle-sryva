// Сервер игры (прототип, ТЗ убежища 9.5): серверное время, аккаунт без пароля, сохранение убежища,
// одна живая сессия на аккаунт, перенос на другое устройство по коду. Без зависимостей: node server/index.ts.
// Сохранение проверяется тем же разбором, что и в игре (game/src/sim/save.ts).
// Пока сервер хранит состояние целиком; удары и добычу он начнёт считать сам вместе с бункерами.

import { createHash, randomBytes, timingSafeEqual } from 'node:crypto';
import { mkdirSync, readFileSync, renameSync, writeFileSync, existsSync } from 'node:fs';
import { createServer, type IncomingMessage, type ServerResponse } from 'node:http';
import { join, resolve } from 'node:path';
import { parseShelter } from '../game/src/sim/save.ts';

const PORT = Number(process.env.PORT ?? 8787);
const DATA = process.env.DATA_DIR ?? resolve(import.meta.dirname, 'data');
const MAX_SAVE = 128 * 1024; // убежище — 5–20 КБ (ТЗ 9.5), с запасом
const CODE_TTL = 10 * 60_000; // код переноса живёт 10 минут
mkdirSync(DATA, { recursive: true });

interface Account {
  id: string;
  /** ключи устройств (хеши): у каждого устройства свой, до 8 */
  tokens: string[];
  /** живая сессия: писать может только она */
  session: string;
  version: number;
  save: string | null;
  updatedAt: number;
  createdAt: number;
}

const hash = (s: string) => createHash('sha256').update(s).digest('hex');
const fileOf = (id: string) => join(DATA, `${id}.json`);
const cache = new Map<string, Account>();

function load(id: string): Account | null {
  if (!/^[a-f0-9]{16}$/.test(id)) return null;
  const c = cache.get(id);
  if (c) return c;
  const f = fileOf(id);
  if (!existsSync(f)) return null;
  const a = JSON.parse(readFileSync(f, 'utf8')) as Account;
  cache.set(id, a);
  return a;
}
function store(a: Account) {
  cache.set(a.id, a);
  const f = fileOf(a.id);
  writeFileSync(f + '.tmp', JSON.stringify(a));
  renameSync(f + '.tmp', f); // запись целиком или никак
}

/** Аккаунт по заголовку Authorization: Bearer <id>.<token> */
function auth(req: IncomingMessage): Account | null {
  const m = /^Bearer ([a-f0-9]{16})\.([a-f0-9]{64})$/.exec(req.headers.authorization ?? '');
  if (!m) return null;
  const a = load(m[1]);
  if (!a) return null;
  const got = Buffer.from(hash(m[2]), 'hex');
  return a.tokens.some((t) => timingSafeEqual(Buffer.from(t, 'hex'), got)) ? a : null;
}

function newAccount(): { a: Account; token: string } {
  const token = randomBytes(32).toString('hex');
  const now = Date.now();
  const a: Account = { id: randomBytes(8).toString('hex'), tokens: [hash(token)], session: '', version: 0, save: null, updatedAt: now, createdAt: now };
  store(a);
  return { a, token };
}

// коды переноса: 6 цифр → аккаунт; в памяти, живут 10 минут
const codes = new Map<string, { id: string; until: number }>();
function newCode(id: string) {
  for (const [c, v] of codes) if (v.until < Date.now() || v.id === id) codes.delete(c);
  let c: string;
  do c = String(100000 + (randomBytes(4).readUInt32BE() % 900000));
  while (codes.has(c));
  codes.set(c, { id, until: Date.now() + CODE_TTL });
  return c;
}
// подбор кода: не больше 10 попыток в минуту с адреса
const tries = new Map<string, { n: number; since: number }>();
function tooMany(ip: string) {
  const t = tries.get(ip);
  const now = Date.now();
  if (!t || now - t.since > 60_000) {
    tries.set(ip, { n: 1, since: now });
    return false;
  }
  return ++t.n > 10;
}

async function body(req: IncomingMessage): Promise<unknown> {
  const chunks: Buffer[] = [];
  let size = 0;
  for await (const c of req) {
    size += (c as Buffer).length;
    if (size > MAX_SAVE * 2) throw new Error('too_large');
    chunks.push(c as Buffer);
  }
  const text = Buffer.concat(chunks).toString('utf8');
  return text ? JSON.parse(text) : {};
}

function send(res: ServerResponse, code: number, data: unknown) {
  res.writeHead(code, { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' });
  res.end(JSON.stringify(data));
}

export async function handle(req: IncomingMessage, res: ServerResponse) {
  const url = new URL(req.url ?? '/', 'http://x');
  const route = `${req.method} ${url.pathname}`;
  try {
    switch (route) {
      case 'GET /api/time':
        return send(res, 200, { now: Date.now() });

      case 'POST /api/account': {
        const { a, token } = newAccount();
        return send(res, 200, { id: a.id, token });
      }

      // занять живую сессию: прежнее устройство дальше писать не сможет («Игра открыта на другом устройстве»)
      case 'POST /api/session': {
        const a = auth(req);
        if (!a) return send(res, 401, { error: 'auth' });
        a.session = randomBytes(12).toString('hex');
        store(a);
        return send(res, 200, { session: a.session, version: a.version, save: a.save, updatedAt: a.updatedAt, now: Date.now() });
      }

      case 'PUT /api/save': {
        const a = auth(req);
        if (!a) return send(res, 401, { error: 'auth' });
        const b = (await body(req)) as { session?: string; base?: number; save?: string | null };
        if (b.session !== a.session) return send(res, 423, { error: 'other_device' });
        if (b.base !== a.version) return send(res, 409, { error: 'version', version: a.version });
        if (b.save !== null) {
          if (typeof b.save !== 'string' || b.save.length > MAX_SAVE) return send(res, 400, { error: 'size' });
          const r = parseShelter(b.save, Date.now());
          if (!r.ok) return send(res, 400, { error: 'invalid', reason: r.reason });
        }
        a.save = b.save ?? null;
        a.version++;
        a.updatedAt = Date.now();
        store(a);
        return send(res, 200, { version: a.version, updatedAt: a.updatedAt });
      }

      // перенос: старое устройство получает код, новое вводит его и получает тот же аккаунт
      case 'POST /api/link': {
        const a = auth(req);
        if (!a) return send(res, 401, { error: 'auth' });
        return send(res, 200, { code: newCode(a.id), ttl: CODE_TTL });
      }
      case 'POST /api/link/claim': {
        if (tooMany(req.socket.remoteAddress ?? '?')) return send(res, 429, { error: 'slow_down' });
        const b = (await body(req)) as { code?: string };
        const c = codes.get(String(b.code ?? '').replace(/\D/g, ''));
        if (!c || c.until < Date.now()) return send(res, 404, { error: 'code' });
        codes.delete(String(b.code).replace(/\D/g, ''));
        const a = load(c.id);
        if (!a) return send(res, 404, { error: 'code' });
        // новому устройству — свой ключ; старое продолжает работать (это тот же игрок)
        const token = randomBytes(32).toString('hex');
        a.tokens = [...a.tokens, hash(token)].slice(-8);
        store(a);
        return send(res, 200, { id: a.id, token });
      }
    }
    return send(res, 404, { error: 'not_found' });
  } catch (e) {
    console.error('[server]', route, e);
    return send(res, (e as Error).message === 'too_large' ? 413 : 400, { error: 'bad_request' });
  }
}

if (import.meta.main) {
  createServer((req, res) => void handle(req, res)).listen(PORT, () => console.log(`[server] http://localhost:${PORT}`));
}
