// Связь с сервером игры (server/index.ts): серверное время, сохранение, одна живая сессия, перенос по коду.
// Сервер главный (ТЗ 9.5): при входе берём его сохранение; пишем с номером версии — чужую запись не затрём.
// Нет сервера — игра идёт на часах и хранилище браузера, как раньше; связь подхватится при следующем входе.

const ACCOUNT_KEY = 'account';
const SYNC_KEY = 'shelter.sync'; // { version, dirty } — версия сервера, на которой стоит локальная запись

interface Account { id: string; token: string }
interface Sync { version: number; dirty: boolean }

let offset = 0;
let online = false;
let session = '';
let version = 0;
let account: Account | null = null;
let pending: string | null | undefined; // что ждёт отправки (null — стереть)
let timer = 0;
let sending = false;
let lost = false;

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

async function api(method: string, path: string, body?: unknown, ms = 4000) {
  const ctl = new AbortController();
  const t = setTimeout(() => ctl.abort(), ms);
  try {
    const r = await fetch(path, {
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

/**
 * Вход: сверить часы, получить аккаунт и сессию, подложить в хранилище сохранение сервера, если оно новее.
 * Вызывается до чтения сохранения. Без сервера тихо возвращает false.
 */
export async function boot(saveKey: string): Promise<boolean> {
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
    const s = await api('POST', '/api/session');
    if (s.code === 401) {
      // ключ этого устройства сервер не знает (данные сервера стёрли): начинаем с локальной записью как новый аккаунт
      account = null;
      localStorage.removeItem(ACCOUNT_KEY);
      return boot(saveKey);
    }
    if (s.code !== 200) return false;
    session = s.data.session as string;
    version = s.data.version as number;
    const sync = readJson<Sync>(SYNC_KEY) ?? { version: 0, dirty: true };
    const remote = s.data.save as string | null;
    const local = localStorage.getItem(saveKey);
    if (local !== null && sync.dirty && (remote === null || sync.version === version)) {
      // здесь играли без связи, а сервер с тех пор не менялся — отправляем своё
      pending = local;
      schedule(0);
    } else if (remote !== null) {
      // сервер главный: берём его запись; офлайн-изменения, которые с ней разошлись, откладываем копией
      if (local !== null && sync.dirty && local !== remote) localStorage.setItem(`${saveKey}.offline.${Date.now()}`, local);
      localStorage.setItem(saveKey, remote);
      writeJson(SYNC_KEY, { version, dirty: false });
    }
    online = true;
    return true;
  } catch {
    return false;
  }
}

/** Записать сохранение на сервер (с задержкой: частые записи склеиваются) */
export function push(text: string | null) {
  writeJson(SYNC_KEY, { version, dirty: true });
  if (!online || lost) return;
  pending = text;
  schedule(1500);
}

function schedule(ms: number) {
  clearTimeout(timer);
  timer = window.setTimeout(() => void flush(), ms);
}

async function flush() {
  if (sending || pending === undefined || lost) return;
  sending = true;
  const text = pending;
  pending = undefined;
  try {
    const r = await api('PUT', '/api/save', { session, base: version, save: text });
    if (r.code === 200) {
      version = r.data.version as number;
      if (pending === undefined) writeJson(SYNC_KEY, { version, dirty: false });
    } else if (r.code === 423 || r.code === 409) {
      lost = true;
      net.onLost?.();
    } else if (r.code >= 500 || r.code === 0) {
      pending ??= text;
      schedule(10_000);
    } else console.warn('[net] сервер не принял сохранение:', r.code, r.data);
  } catch {
    // связь пропала — повторим позже, локальная запись цела
    pending ??= text;
    schedule(10_000);
  } finally {
    sending = false;
    if (pending !== undefined && !lost) schedule(1500);
  }
}

/** Код переноса на другое устройство (6 цифр, 10 минут) */
export async function linkCode(): Promise<string | null> {
  if (!online) return null;
  const r = await api('POST', '/api/link').catch(() => null);
  return r?.code === 200 ? (r.data.code as string) : null;
}

/** Ввести код с другого устройства: этот браузер становится тем же игроком. true — перезагрузить игру */
export async function claimCode(code: string, saveKey: string): Promise<'ok' | 'bad' | 'offline'> {
  const r = await api('POST', '/api/link/claim', { code }).catch(() => null);
  if (!r) return 'offline';
  if (r.code !== 200) return 'bad';
  writeJson(ACCOUNT_KEY, r.data);
  // своё убежище этого устройства заменяется убежищем аккаунта
  localStorage.removeItem(saveKey);
  writeJson(SYNC_KEY, { version: 0, dirty: false });
  return 'ok';
}

// уход со страницы — отправить, что не ушло
addEventListener('pagehide', () => {
  if (pending === undefined || lost || !online || !account) return;
  fetch('/api/save', {
    method: 'PUT',
    keepalive: true,
    headers: { 'content-type': 'application/json', authorization: `Bearer ${account.id}.${account.token}` },
    body: JSON.stringify({ session, base: version, save: pending }),
  }).catch(() => {});
});
