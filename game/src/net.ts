// Связь с сервером игры (server/index.ts): серверное время, действия игрока, одна живая сессия, перенос по коду.
// Сервер главный и считает сам (ТЗ 9.5): игра применяет действие сразу, кладёт его в очередь и раз в 0,5 с
// отправляет очередь с отпечатком своего состояния. Не сошлось — берём состояние сервера.
// Нет сервера — игра идёт на часах и хранилище браузера; очередь копится и уйдёт при следующем входе.
import { DEFAULT_PLAYER_NAME, registry, type Stamped } from './sim/index.ts';

const ACCOUNT_KEY = 'account';
/** одно прежнее убежище этого устройства (Сценарии — правила, «Главное меню») */
const PREV_KEY = 'account.prev';
/** { version, outbox } — версия сервера, на которой стоит локальная запись, и действия после неё */
const SYNC_SUFFIX = '.sync';
const FLUSH_MS = 500;
const RETRY_MS = 10_000;
/** без связи копим не больше: дальше локальные изменения при входе уступят серверу */
const MAX_OUTBOX = 5000;
/** сколько отправлять за раз (сервер принимает до 400) */
const BATCH = 300;

interface Account { id: string; token: string; name?: string }
interface Sync { version: number; outbox: Stamped[]; overflow?: boolean }

let offset = 0;
let online = false;
let session = '';
let account: Account | null = null;
let sync: Sync = { version: 0, outbox: [] };
let saveKey = 'shelter';
let syncKey = 'shelter' + SYNC_SUFFIX;
let timer = 0;
let saveTimer = 0;
let sending = false;
let lost = false;
let hashOf: ((at: number) => string) | null = null;

/** Серверное время, мс. Без сервера — часы устройства */
export function serverNow() {
  return Date.now() + offset;
}

export const net = {
  get online() {
    return online;
  },
  /** игру открыли на другом устройстве: этому писать нельзя */
  onLost: null as (() => void) | null,
  /** состояние разошлось с сервером: его запись уже в хранилище, игру нужно перезапустить */
  onResync: null as (() => void) | null,
};

function readJson<T>(key: string): T | null {
  try {
    return JSON.parse(localStorage.getItem(key) ?? 'null') as T | null;
  } catch {
    return null;
  }
}
function writeJson(key: string, v: unknown) {
  try {
    localStorage.setItem(key, JSON.stringify(v));
  } catch {
    /* хранилище закрыто — живём в памяти */
  }
}
const keepSync = () => writeJson(syncKey, sync);

/** адрес сервера игры — под тем же путём, что и сама игра */
const at = (path: string) => (import.meta.env?.BASE_URL ?? '/') + path.slice(1);

async function api(method: string, path: string, body?: unknown, ms = 4000) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms);
  try {
    const r = await fetch(at(path), {
      method,
      signal: ctl.signal,
      headers: { 'content-type': 'application/json', ...(account ? { authorization: `Bearer ${account.id}.${account.token}` } : {}) },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
    const data = (await r.json().catch(() => ({}))) as Record<string, unknown>;
    return { code: r.status, data };
  } finally {
    clearTimeout(t);
  }
}

function readSync(): Sync {
  const s = readJson<Sync>(syncKey);
  return s && typeof s.version === 'number' && Array.isArray(s.outbox) ? s : { version: 0, outbox: [] };
}

/**
 * Вход: сверить часы, получить аккаунт и сессию, подложить в хранилище запись сервера.
 * Своя запись остаётся, только если сервер с тех пор не менялся: тогда её действия уйдут на сервер.
 * Вызывается до чтения сохранения. Без сервера тихо возвращает false.
 */
export async function boot(key: string): Promise<boolean> {
  saveKey = key;
  syncKey = key + SYNC_SUFFIX;
  sync = readSync();
  try {
    const t0 = Date.now();
    const t = await api('GET', '/api/time', undefined, 2500);
    if (t.code !== 200 || typeof t.data.now !== 'number') return false;
    offset = (t.data.now as number) + (Date.now() - t0) / 2 - Date.now();

    account = readJson<Account>(ACCOUNT_KEY);
    if (!account) {
      const a = await api('POST', '/api/account');
      if (a.code !== 200) return false;
      account = a.data as unknown as Account;
      writeJson(ACCOUNT_KEY, account);
    }
    // отпечаток реестра: сервер мира с другим набором модов не пустит (design/Моды.md, 6)
    const s = await api('POST', '/api/session', { reg: registry().hash });
    if (s.code === 401) {
      // ключ этого устройства сервер не знает (данные сервера стёрли): новый аккаунт
      account = null;
      localStorage.removeItem(ACCOUNT_KEY);
      return boot(key);
    }
    if (s.code !== 200) return false;
    session = s.data.session as string;
    const version = s.data.version as number;
    const remote = s.data.save as string;
    const local = localStorage.getItem(key);
    // своя запись остаётся, только если в ней есть неотправленные действия на той же версии сервера:
    // их сервер проверит, а если запись подменили, отпечаток не сойдётся и игра возьмёт состояние сервера
    const mine = local !== null && sync.version === version && sync.outbox.length > 0 && !sync.overflow;
    if (!mine) {
      // сервер главный; расходящуюся офлайн-запись откладываем копией
      if (local !== null && local !== remote) keepCopy(key, local);
      localStorage.setItem(key, remote);
      sync = { version, outbox: [] };
      keepSync();
    }
    online = true;
    if (sync.outbox.length) schedule(FLUSH_MS);
    return true;
  } catch {
    return false;
  }
}

/** Одна последняя копия расходящейся записи: старые забили бы хранилище, и игра осталась бы офлайн */
function keepCopy(key: string, local: string) {
  try {
    for (const k of Object.keys(localStorage)) if (k.startsWith(`${key}.offline.`)) localStorage.removeItem(k);
    localStorage.setItem(`${key}.offline.${Date.now()}`, local);
  } catch {
    // места нет — обойдёмся без копии
  }
}

/** Игра загрузила убежище: чем считать отпечаток состояния для сверки */
export function attach(hash: (at: number) => string) {
  hashOf = hash;
  if (online && sync.outbox.length) schedule(FLUSH_MS);
}

/** Действие сделано (уже применено к состоянию игры): в очередь на сервер */
export function send(st: Stamped) {
  if (lost) return;
  // действия не склеиваем: сервер обязан посчитать те же числа, а улетевшее в запросе менять нельзя
  const out = sync.outbox;
  if (out.length >= MAX_OUTBOX) {
    sync.overflow = true;
  } else out.push(st);
  clearTimeout(saveTimer);
  saveTimer = window.setTimeout(keepSync, 300);
  if (online && !timer) schedule(FLUSH_MS);
}

function schedule(ms: number) {
  clearTimeout(timer);
  timer = window.setTimeout(() => {
    timer = 0;
    void flush();
  }, ms);
}

/** Сервер прислал своё состояние: оно в хранилище, игру — перезапустить */
function adopt(save: unknown, version: number) {
  if (typeof save !== 'string') return;
  localStorage.setItem(saveKey, save);
  sync = { version, outbox: [] };
  keepSync();
  lost = true; // до перезапуска больше ничего не шлём
  net.onResync?.();
}

function body(n: number) {
  const at = serverNow();
  return { session, reg: registry().hash, base: sync.version, acts: sync.outbox.slice(0, n), hashAt: at, hash: hashOf!(at) };
}

async function flush() {
  if (sending || lost || !online || !hashOf || !sync.outbox.length) return;
  sending = true;
  // отпечаток — состояния после всех действий очереди, поэтому за раз шлём всю (кроме длинной офлайн-очереди)
  const n = Math.min(sync.outbox.length, BATCH);
  const whole = n === sync.outbox.length;
  const b = whole ? body(n) : { ...body(n), hash: '' };
  try {
    const r = await api('POST', '/api/act', b);
    if (r.code === 200) {
      const version = r.data.version as number;
      // промежуточную часть длинной очереди не сверяем: отпечаток у игры — только после всей очереди
      if (r.data.match === true || !whole) {
        sync.outbox.splice(0, n);
        sync.version = version;
        keepSync();
      } else adopt(r.data.save, version);
    } else if (r.code === 423) {
      lost = true;
      net.onLost?.();
    } else if (r.code === 409 && r.data.error === 'world') {
      // сервер мира сменил набор модов: перезапуск возьмёт новый
      lost = true;
      net.onResync?.();
    } else if (r.code === 409) {
      // запись сервера ушла вперёд (ответ на прошлую посылку потерялся): берём её
      adopt(r.data.save, r.data.version as number);
    } else schedule(RETRY_MS);
  } catch {
    // связь пропала — повторим позже, очередь цела
    schedule(RETRY_MS);
  } finally {
    sending = false;
    if (!lost && sync.outbox.length && !timer) schedule(FLUSH_MS);
  }
}

/** Код переноса на другое устройство (6 цифр, 10 минут) */
export async function linkCode(): Promise<string | null> {
  if (!online) return null;
  const r = await api('POST', '/api/link').catch(() => null);
  return r?.code === 200 ? (r.data.code as string) : null;
}

/** Ввести код с другого устройства: этот браузер становится тем же игроком. true — перезагрузить игру */
export async function claimCode(code: string, key: string): Promise<'ok' | 'bad' | 'offline'> {
  const r = await api('POST', '/api/link/claim', { code }).catch(() => null);
  if (!r) return 'offline';
  if (r.code !== 200) return 'bad';
  await switchTo(r.data as unknown as Account, key);
  return 'ok';
}

/** Прежнее убежище для строки «Прежнее убежище: имя»; null — возвращаться некуда */
export function previousShelter(): { name: string } | null {
  const p = readJson<Account>(PREV_KEY);
  return p ? { name: p.name || DEFAULT_PLAYER_NAME } : null;
}

/** Вернуться в прежнее убежище; нынешнее становится прежним. true — перезагрузить игру */
export async function returnShelter(key: string): Promise<'ok' | 'none' | 'offline'> {
  const prev = readJson<Account>(PREV_KEY);
  if (!prev) return 'none';
  if ((await api('GET', '/api/time').catch(() => null))?.code !== 200) return 'offline';
  await switchTo(prev, key);
  return 'ok';
}

/** Сменить убежище этого устройства: прежнее не пропадает — его ключ входа запомнен, запись хранит сервер */
async function switchTo(next: Account, key: string) {
  // несданные действия нынешнего убежища — на сервер, пока вход ещё его
  clearTimeout(timer);
  timer = 0;
  await flush();
  const cur = readJson<Account>(ACCOUNT_KEY);
  if (cur && cur.id !== next.id) writeJson(PREV_KEY, { ...cur, name: readJson<{ name?: string }>(saveKey || key)?.name ?? '' });
  writeJson(ACCOUNT_KEY, next);
  localStorage.removeItem(saveKey || key);
  // до перезагрузки ничего не слать, и уход со страницы не должен вернуть старую очередь
  lost = true;
  sync = { version: -1, outbox: [] };
  syncKey = (saveKey || key) + SYNC_SUFFIX;
  keepSync();
}

/** Кнопка «Сброс» в отладке: забыть очередь (запись сервера сбросит действие dev) */
export function forget() {
  sync.outbox = [];
  keepSync();
}

// уход со страницы — сохранить очередь и отправить, что не ушло
addEventListener('pagehide', () => {
  keepSync();
  // длинную офлайн-очередь частью не шлём: версия сервера уйдёт вперёд и остаток отбросится
  if (!sync.outbox.length || sync.outbox.length > BATCH || lost || !online || !account || !hashOf || sending) return;
  fetch(at('/api/act'), {
    method: 'POST',
    keepalive: true,
    headers: { 'content-type': 'application/json', authorization: `Bearer ${account.id}.${account.token}` },
    body: JSON.stringify(body(Math.min(sync.outbox.length, BATCH))),
  }).catch(() => {});
});
