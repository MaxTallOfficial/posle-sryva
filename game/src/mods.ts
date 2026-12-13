// Мир с модами (design/Моды.md, 3 и 6): какие моды включены, загрузка их папок, отдельное сохранение.
// Этап М3 — только локальный мир: моды из адреса (?mods=a,b), сервер не участвует, официальное убежище не трогается.
// Моды лежат в public/mods/<id>/ (mod.json и файлы разделов, формат — content/README.md).
import { loadMods, readPack, registry, type Pack } from './sim/index.ts';
import type { TextStore } from './saveStore';

const MOD_ID = /^[a-z][a-z0-9_]{2,31}$/;
const MAX_MODS = 32;

// тексты черновые: финальные даст копирайтер (design/Голос игры.md)
const T = {
  badge: (ids: string[]) => `Мир с модами: ${ids.join(', ')}`,
  failed: 'Моды не загрузились',
};

export class ModError extends Error {
  constructor(readonly errors: string[]) {
    super(`${T.failed}:\n${errors.join('\n')}`);
  }
}

export interface World {
  /** моды мира по порядку; пусто — официальный мир */
  mods: string[];
  /** локальный мир: без сервера, своё сохранение */
  local: boolean;
  /** хранилище мира: в локальном мире ключи сохранения получают свою приставку */
  store(base: TextStore): TextStore;
  /** приставка ключей хранилища мира: у мира с модами своя, у официального пусто */
  prefix: string;
}

/** Моды из адреса страницы: ?mods=bigaxe,bigmap. Неверное имя — ошибка, а не тихий пропуск. */
export function modsFromUrl(search: string): string[] {
  const raw = new URLSearchParams(search).get('mods');
  if (!raw) return [];
  const ids = raw.split(',').map((s) => s.trim()).filter(Boolean);
  const bad = ids.filter((id) => !MOD_ID.test(id) || id === 'core');
  if (bad.length) throw new ModError(bad.map((id) => `«${id}»: имя мода — латиница, цифры и _, 3–32 знака, с буквы`));
  if (ids.length > MAX_MODS) throw new ModError([`модов больше ${MAX_MODS}`]);
  if (new Set(ids).size !== ids.length) throw new ModError(['мод указан дважды']);
  return ids;
}

/** Прочитать папку мода по адресу. Нет файла — null (у Vite на неизвестный путь приходит страница, а не 404). */
export async function fetchPack(id: string, base = `${import.meta.env.BASE_URL}mods/`): Promise<Pack> {
  const read = async (file: string) => {
    const r = await fetch(`${base}${id}/${file}`, { cache: 'no-cache' });
    if (!r.ok || !(r.headers.get('content-type') ?? '').includes('json')) return null;
    return r.text();
  };
  let pack: Pack;
  try {
    pack = await readPack(read);
  } catch (e) {
    throw new ModError([`${id}: ${e instanceof Error ? e.message : String(e)}`]);
  }
  // пути ./x.glb в assets.json считаются от папки мода
  for (const group of [pack.assets?.models, pack.assets?.icons]) {
    for (const [k, u] of Object.entries(group ?? {})) if (typeof u === 'string' && u.startsWith('./')) group![k] = `${base}${id}/${u.slice(2)}`;
  }
  if (pack.id !== id) throw new ModError([`${id}: в mod.json другое имя — ${pack.id}`]);
  return pack;
}

/** Открыть мир по адресу страницы: загрузить моды и поставить их в таблицы игры. */
export async function openWorld(search: string): Promise<World> {
  const mods = modsFromUrl(search);
  if (!mods.length) return serverWorld();
  const packs = await Promise.all(mods.map((id) => fetchPack(id)));
  const r = loadMods(packs);
  if (!r.ok) throw new ModError(r.errors);
  // своё сохранение у каждого набора модов: другой набор — другое убежище (design/Моды.md, 6)
  const prefix = `world.${mods.join('+')}.`;
  console.info('[mods] мир с модами', registry().mods, 'отпечаток', registry().hash);
  return {
    mods,
    local: true,
    prefix,
    store: (s) => ({
      getItem: (k) => s.getItem(prefix + k),
      setItem: (k, v) => s.setItem(prefix + k, v),
      removeItem: (k) => s.removeItem(prefix + k),
    }),
  };
}

/** Мир сервера (Моды.md 6, М4): сервер называет моды и отпечаток, игра скачивает моды у него и сверяет отпечаток. Нет сервера или мир официальный — как раньше. */
async function serverWorld(): Promise<World> {
  const official: World = { mods: [], local: false, store: (s) => s, prefix: '' };
  let info: { mods?: unknown; hash?: unknown };
  try {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), 2500);
    const r = await fetch(`${import.meta.env?.BASE_URL ?? '/'}api/world`, { signal: ctl.signal, cache: 'no-store' }).finally(() => clearTimeout(timer));
    if (!r.ok || !(r.headers.get('content-type') ?? '').includes('json')) return official;
    info = (await r.json()) as typeof info;
  } catch {
    return official;
  }
  const mods = Array.isArray(info.mods) ? info.mods.filter((m): m is string => typeof m === 'string') : [];
  if (!mods.length) return official;
  const bad = mods.filter((id) => !MOD_ID.test(id) || id === 'core');
  if (bad.length || mods.length > MAX_MODS) throw new ModError(['сервер назвал неверный набор модов']);
  const r = loadMods(await Promise.all(mods.map((id) => fetchPack(id, `${import.meta.env?.BASE_URL ?? '/'}api/mods/`))));
  if (!r.ok) throw new ModError(r.errors);
  if (r.registry.hash !== info.hash) throw new ModError([`Отпечаток модов не совпал с сервером: ${r.registry.hash} и ${String(info.hash)}`]);
  const prefix = `world.${mods.join('+')}.`;
  return {
    mods,
    local: false,
    prefix,
    store: (s) => ({
      getItem: (k) => s.getItem(prefix + k),
      setItem: (k, v) => s.setItem(prefix + k, v),
      removeItem: (k) => s.removeItem(prefix + k),
    }),
  };
}

/** Метка в углу: игрок видит, что он не в официальном мире. */
export function showWorldBadge(root: HTMLElement, w: World) {
  if (!w.mods.length) return;
  const el = document.createElement('div');
  el.className = 'mods-badge';
  el.textContent = T.badge(w.mods);
  // стиль здесь же: метка временная, весь интерфейс переделывается (design/Интерфейс — без нейрослопа.md)
  Object.assign(el.style, {
    position: 'fixed', right: '10px', bottom: '10px', zIndex: '50', padding: '4px 10px', borderRadius: '8px',
    background: 'rgba(33,30,26,0.82)', color: '#FFB547', font: '600 13px Rubik, sans-serif', pointerEvents: 'none',
  });
  root.append(el);
}
