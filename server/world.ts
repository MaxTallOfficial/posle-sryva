// Мир сервера (design/Моды.md, 6, этап М4): какие моды в этом мире и отпечаток их реестра.
// Один процесс сервера — один мир: таблицы игры в процессе одни (Моды.md 8.1). Миры с разными модами — отдельные процессы
// со своим портом и данными. Моды — папки `<MODS_DIR>/<id>/`, формат — game/content/README.md.
import { readFileSync, existsSync, statSync } from 'node:fs';
import { join, resolve, sep } from 'node:path';
import { loadMods, readPack, registry } from '../game/src/sim/index.ts';

export interface World {
  /** моды по порядку загрузки; пусто — официальный мир */
  mods: string[];
  /** отпечаток собранного реестра: игра с другим не пускается */
  hash: string;
  /** папка с модами; нет — отдавать нечего */
  dir: string | null;
}

const MOD_ID = /^[a-z][a-z0-9_]{2,31}$/;

/** Загрузить моды мира в таблицы процесса. Ошибка мода — исключение со списком: сервер не стартует. */
export async function loadWorld(dir: string | undefined, ids: string[]): Promise<World> {
  if (!ids.length) return { mods: [], hash: registry().hash, dir: null };
  if (!dir) throw new Error('MODS задан, а MODS_DIR нет');
  const root = resolve(dir);
  const packs = await Promise.all(ids.map((id) => {
    if (!MOD_ID.test(id) || id === 'core') throw new Error(`«${id}»: неверное имя мода`);
    return readPack(async (file) => {
      const p = join(root, id, file);
      return existsSync(p) && statSync(p).isFile() ? readFileSync(p, 'utf8') : null;
    });
  }));
  const r = loadMods(packs);
  if (!r.ok) throw new Error('Моды мира не собрались:\n' + r.errors.join('\n'));
  return { mods: ids, hash: registry().hash, dir: root };
}

const TYPES: Record<string, string> = {
  json: 'application/json', glb: 'model/gltf-binary', png: 'image/png', webp: 'image/webp', ogg: 'audio/ogg', mp3: 'audio/mpeg',
};

/** Файл мода для скачивания: только из модов этого мира, только известные виды, без выхода из папки. */
export function modFile(w: World, id: string, file: string): { data: Buffer; type: string } | null {
  if (!w.dir || !w.mods.includes(id) || !/^[A-Za-z0-9_.\-]+(\/[A-Za-z0-9_.\-]+)*$/.test(file) || file.split('/').some((s) => s === '..' || s === '.')) return null;
  const type = TYPES[file.slice(file.lastIndexOf('.') + 1).toLowerCase()];
  const p = resolve(w.dir, id, file);
  if (!type || !p.startsWith(join(w.dir, id) + sep) || !existsSync(p) || !statSync(p).isFile()) return null;
  return { data: readFileSync(p), type };
}
