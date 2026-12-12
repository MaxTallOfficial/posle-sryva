// Сервер игры (прототип, ТЗ убежища 9.5): серверное время, аккаунт без пароля, сохранение убежища,
// одна живая сессия на аккаунт, перенос на другое устройство по коду. Без зависимостей: node server/index.ts.
// Сервер считает сам: игра присылает действия (удар, сбор, очередь, стройка, грядка…), сервер применяет их
// тем же кодом, что и игра (game/src/sim/actions.ts), и сверяет отпечаток состояния. Сохранение целиком не принимается.

import { createHash, randomBytes, timingSafeEqual } from 'node:crypto';
import { mkdirSync, readFileSync, renameSync, writeFileSync, existsSync } from 'node:fs';
import { createServer, type IncomingMessage, type ServerResponse } from 'node:http';
import { join, resolve } from 'node:path';
import { makeShelter, parseShelter, serializeShelter } from '../game/src/sim/save.ts';
import { loadWorld, modFile } from './world.ts';
import { act, stateHash, type Action, type Stamped } from '../game/src/sim/actions.ts';

const PORT = Number(process.env.PORT ?? 8787);
/** Мир этого процесса: MODS=bigaxe,oakgrove MODS_DIR=game/public/mods; без MODS — официальный (Моды.md, 6) */
const WORLD = await loadWorld(process.env.MODS_DIR, (process.env.MODS ?? '').split(',').map((s) => s.trim()).filter(Boolean));
const DATA_ROOT = process.env.DATA_DIR ?? resolve(import.meta.dirname, 'data');
// у каждого набора модов свои аккаунты и убежища: прогресс между мирами не переносится
const DATA = WORLD.mods.length ? join(DATA_ROOT, 'world.' + WORLD.mods.join('+')) : DATA_ROOT;
const MAX_SAVE = 128 * 1024; // убежище — 5–20 КБ (ТЗ 9.5), с запасом
const CODE_TTL = 10 * 60_000; // код переноса живёт 10 минут
const MAX_ACTS = 400; // действий в одной посылке: игра шлёт раз в 0,5 с, после офлайна — больше
/** кнопки отладки (конец обучения, ресурсы, сброс) и инструменты из адреса — только при DEV=1 */
const DEV = process.env.DEV === '1';
/** насколько вперёд игра может ошибаться во времени, мс */
const AHEAD = 3000;
/** сколько ударов и секунд сбора можно «накопить» паузой: дальше — не быстрее настоящего времени */
const BURST = 2000;
const HIT_MS = 350; // удар не чаще: самый быстрый замах в игре ~0,7 с
mkdirSync(DATA, { recursive: true });

interface Account {
  id: string;
  /** ключи устройств (хеши): у каждого устройства свой, до 8 */
  tokens: string[];
  /** живая сессия: писать может только она */
  session: string;
  version: number;
  save: string | null;
  /** время последнего применённого действия: следующие не могут быть раньше */
  lastAt?: number;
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
/** Адрес игрока: за своим прокси (запрос с этой же машины) — последний из X-Forwarded-For. */
function clientIp(req: IncomingMessage): string {
  const peer = req.socket.remoteAddress ?? '?';
  const fwd = String(req.headers['x-forwarded-for'] ?? '').split(',').pop()!.trim();
  return fwd && /^(127\.|::1$|::ffff:127\.)/.test(peer) ? fwd : peer;
}
// подбор кода и новые аккаунты: не больше 10 в минуту с адреса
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

/** Темп: удары и ручной сбор не быстрее настоящего времени (с запасом на паузы). В памяти, на аккаунт. */
const paces = new Map<string, { hit: number; hand: number }>();
function paceOf(id: string) {
  let p = paces.get(id);
  if (!p) paces.set(id, (p = { hit: 0, hand: 0 }));
  const q = p;
  return {
    allow(x: Action, at: number): boolean {
      if (x?.t === 'hit') {
        const next = Math.max(q.hit, at - BURST) + HIT_MS;
        if (next > at + AHEAD) return false;
        q.hit = next;
      } else if (x?.t === 'hand' && typeof x.sec === 'number') {
        const next = Math.max(q.hand, at - BURST) + x.sec * 1000;
        if (next > at + AHEAD) return false;
        q.hand = next;
      }
      return true;
    },
  };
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

/** Игра с другим набором модов в этот мир не пускается. Официальный мир старых игр без отпечатка принимает, мир с модами — нет. */
function worldMismatch(reg: unknown): boolean {
  return reg === undefined ? WORLD.mods.length > 0 : reg !== WORLD.hash;
}

export async function handle(req: IncomingMessage, res: ServerResponse) {
  const url = new URL(req.url ?? '/', 'http://x');
  const route = `${req.method} ${url.pathname}`;
  try {
    // скачивание мода мира: /api/mods/<id>/<файл>
    const mf = req.method === 'GET' ? /^\/api\/mods\/([a-z0-9_]+)\/(.+)$/.exec(url.pathname) : null;
    if (mf) {
      const f = modFile(WORLD, mf[1], mf[2]);
      if (!f) return send(res, 404, { error: 'not_found' });
      res.writeHead(200, { 'content-type': f.type, 'cache-control': 'no-cache' });
      return void res.end(f.data);
    }
    switch (route) {
      case 'GET /api/time':
        return send(res, 200, { now: Date.now() });

      // какой это мир: игра ставит те же моды и сверяет отпечаток
      case 'GET /api/world':
        return send(res, 200, { mods: WORLD.mods, hash: WORLD.hash });

      case 'POST /api/account': {
        if (tooMany('new ' + clientIp(req))) return send(res, 429, { error: 'slow_down' });
        const { a, token } = newAccount();
        return send(res, 200, { id: a.id, token });
      }

      // занять живую сессию: прежнее устройство дальше писать не сможет («Игра открыта на другом устройстве»)
      case 'POST /api/session': {
        const a = auth(req);
        if (!a) return send(res, 401, { error: 'auth' });
        if (worldMismatch(((await body(req)) as { reg?: unknown }).reg)) return send(res, 409, { error: 'world', hash: WORLD.hash, mods: WORLD.mods });
        a.session = randomBytes(12).toString('hex');
        if (a.save === null) {
          // новое убежище создаёт сервер: со своим зерном случайных чисел
          a.save = serializeShelter(makeShelter(randomBytes(4).readUInt32BE()));
          a.version++;
          a.updatedAt = Date.now();
        }
        store(a);
        return send(res, 200, { session: a.session, version: a.version, save: a.save, updatedAt: a.updatedAt, now: Date.now() });
      }

      // действия игрока: применить по порядку, ответить версией и тем, сошёлся ли отпечаток
      case 'POST /api/act': {
        const a = auth(req);
        if (!a) return send(res, 401, { error: 'auth' });
        const b = (await body(req)) as { session?: string; base?: number; acts?: Stamped[]; hashAt?: number; hash?: string; reg?: string };
        if (worldMismatch(b.reg)) return send(res, 409, { error: 'world', hash: WORLD.hash, mods: WORLD.mods });
        if (b.session !== a.session) return send(res, 423, { error: 'other_device' });
        if (b.base !== a.version) return send(res, 409, { error: 'version', version: a.version, save: a.save });
        if (!Array.isArray(b.acts) || b.acts.length > MAX_ACTS) return send(res, 400, { error: 'acts' });
        const now = Date.now();
        let at = a.lastAt ?? 0;
        const r = parseShelter(a.save ?? serializeShelter(makeShelter()), Math.min(at, now));
        if (!r.ok) return send(res, 500, { error: 'save' });
        const s = r.shelter;
        const pace = paceOf(a.id);
        let rejected = 0;
        for (const st of b.acts) {
          // время действия — не раньше предыдущего и не позже настоящего
          at = Math.min(now, Math.max(at, typeof st?.at === 'number' && Number.isFinite(st.at) ? st.at : now));
          const x = st?.a as Action;
          if (!pace.allow(x, at)) {
            rejected++;
            continue;
          }
          const res1 = act(s, x, at, { dev: DEV });
          if (res1.t === 'bad' || (res1.t === 'dev' && !res1.ok)) rejected++;
        }
        a.save = serializeShelter(s);
        a.lastAt = at;
        a.version++;
        a.updatedAt = now;
        store(a);
        const hashAt = Math.min(now + AHEAD, Math.max(at, typeof b.hashAt === 'number' ? b.hashAt : at));
        const match = rejected === 0 && typeof b.hash === 'string' && stateHash(s, hashAt) === b.hash;
        if (!match) console.warn('[server] расхождение', a.id, { rejected, acts: b.acts.length });
        // не сошлось — игра берёт состояние сервера
        return send(res, 200, match ? { version: a.version, match } : { version: a.version, match, save: a.save, lastAt: a.lastAt });
      }

      // перенос: старое устройство получает код, новое вводит его и получает тот же аккаунт
      case 'POST /api/link': {
        const a = auth(req);
        if (!a) return send(res, 401, { error: 'auth' });
        return send(res, 200, { code: newCode(a.id), ttl: CODE_TTL });
      }
      case 'POST /api/link/claim': {
        if (tooMany(clientIp(req))) return send(res, 429, { error: 'slow_down' });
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
  // HOST=127.0.0.1 на настоящем сервере: снаружи — только через прокси с HTTPS
  createServer((req, res) => void handle(req, res)).listen(PORT, process.env.HOST, () => console.log(`[server] http://localhost:${PORT}`));
}
