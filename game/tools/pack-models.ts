// Сжатие моделей для игры: art/export/<имя>.glb → game/.models/<имя>-<хеш>.glb (ТЗ убежища 9.1: убежище до 10 МБ).
// Исходники в art/export/ не меняются. Копия пересобирается сама, когда меняется исходник или настройки ниже:
// модели будут заменяться, поэтому здесь нет ничего под отдельную модель — только правила по слотам текстур.
//
// - текстуры → KTX2 (Basis Universal, на видеокарте ASTC/BC/ETC): цвет и свечение ETC1S, нормали UASTC + zstd;
//   сторона не больше MAX_COLOR / MAX_NORMAL (исходники 2048–4096);
// - геометрия → EXT_meshopt_compression + KHR_mesh_quantization. Позиции не квантуются: иначе меняются
//   преобразования узлов, а игра опирается на узлы и пустышки моделей (parts.ts). Узлы не удаляются (без prune).
//
// Нужен KTX-Software (команда `ktx`, 4.4+). Плагин Vite — packModels() в vite.config.ts;
// прогреть кэш заранее: npm run models.
import { createHash } from 'node:crypto';
import { existsSync, mkdirSync, readFileSync, readdirSync, renameSync, statSync, unlinkSync, writeFileSync } from 'node:fs';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO, PropertyType } from '@gltf-transform/core';
import { ALL_EXTENSIONS, EXTMeshoptCompression } from '@gltf-transform/extensions';
import { dedup, quantize, reorder } from '@gltf-transform/functions';
import { toktx, Mode } from '@gltf-transform/cli';
import { MeshoptDecoder, MeshoptEncoder } from 'meshoptimizer';
import sharp from 'sharp';

const HERE = dirname(fileURLToPath(import.meta.url));
export const SRC_DIR = resolve(HERE, '../../art/export');
export const OUT_DIR = resolve(HERE, '../.models');

const MAX_COLOR = 1024; // цвет и свечение
const MAX_NORMAL = 512; // нормали: у тун-материала они дают только мягкий рельеф
const ETC1S_QUALITY = 200; // 1–255, по умолчанию 128 — заметные пятна на ровных заливках
/** Меняй при любой правке правил выше — тогда все копии пересоберутся. */
const VERSION = `v1 c${MAX_COLOR} n${MAX_NORMAL} q${ETC1S_QUALITY}`;

let io: NodeIO | undefined;
async function getIO() {
  if (io) return io;
  await MeshoptEncoder.ready;
  await MeshoptDecoder.ready;
  io = new NodeIO()
    .registerExtensions(ALL_EXTENSIONS)
    .registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder });
  return io;
}

const outName = (src: string, hash: string) => `${basename(src, '.glb')}-${hash}.glb`;

function hashOf(src: string) {
  return createHash('sha1').update(VERSION).update(readFileSync(src)).digest('hex').slice(0, 10);
}

async function build(src: string, out: string) {
  const io = await getIO();
  const doc = await io.read(src);
  // лишний вывод gltf-transform в консоль Vite не нужен
  doc.setLogger({ debug() {}, info() {}, warn: (m: string) => console.warn('[models]', m), error: (m: string) => console.error('[models]', m) } as never);
  const attrs = /^(NORMAL|TANGENT|TEXCOORD|JOINTS|WEIGHTS|COLOR)(_\d+)?$/;
  await doc.transform(
    dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.TEXTURE] }),
    toktx({ mode: Mode.UASTC, slots: /normalTexture/, resize: [MAX_NORMAL, MAX_NORMAL], encoder: sharp, level: 2, zstd: 18 }),
    toktx({ mode: Mode.ETC1S, slots: /^(?!normalTexture).*/, resize: [MAX_COLOR, MAX_COLOR], encoder: sharp, quality: ETC1S_QUALITY }),
    reorder({ encoder: MeshoptEncoder, target: 'size' }),
    quantize({ pattern: attrs, patternTargets: attrs, quantizeNormal: 8, quantizeTexcoord: 12 }),
  );
  doc.createExtension(EXTMeshoptCompression).setRequired(true)
    .setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  for (const t of doc.getRoot().listTextures()) {
    if (t.getMimeType() !== 'image/ktx2') throw new Error(`${basename(src)}: текстура ${t.getName()} не сжалась в KTX2`);
  }
  const tmp = out + '.tmp';
  writeFileSync(tmp, await io.writeBinary(doc));
  renameSync(tmp, out);
}

const pending = new Map<string, Promise<string>>();
// не больше 4 сборок разом: toktx сам грузит ядра, а сервер Vite просит все модели сцены одновременно
let running = 0;
const waiting: (() => void)[] = [];
async function limited<T>(job: () => Promise<T>): Promise<T> {
  if (running >= 4) await new Promise<void>((r) => waiting.push(r));
  running++;
  try { return await job(); } finally { running--; waiting.shift()?.(); }
}

/** Файл — заглушка Git LFS (модель выгружена на GitHub и не лежит на диске): ~130 байт текста вместо .glb. */
function isLfsStub(src: string): boolean {
  return statSync(src).size < 1024 && readFileSync(src, 'utf8').startsWith('version https://git-lfs');
}
const warned = new Set<string>();

/** Сжатая копия исходника; собирает её, если копии ещё нет. Возвращает путь к копии. */
export function packModel(src: string): Promise<string> {
  // модели нет на диске: сборка и запуск не падают, эта модель в игре не загрузится (вернуть: git lfs pull --include=<файл>)
  if (isLfsStub(src)) {
    if (!warned.has(src)) {
      warned.add(src);
      console.warn(`[models] ${basename(src)} — заглушка LFS, модели на диске нет`);
    }
    return Promise.resolve(src);
  }
  const out = join(OUT_DIR, outName(src, hashOf(src)));
  if (existsSync(out)) return Promise.resolve(out);
  let p = pending.get(out);
  if (!p) {
    mkdirSync(OUT_DIR, { recursive: true });
        p = limited(() => build(src, out)).then(() => {
      // старые копии этой модели больше не нужны — место на диске ограничено
      const name = basename(src, '.glb');
      for (const f of readdirSync(OUT_DIR)) {
        if (f !== basename(out) && f.endsWith('.glb') && f.slice(0, f.lastIndexOf('-')) === name) unlinkSync(join(OUT_DIR, f));
      }
      const kb = (n: number) => `${(n / 1024 / 1024).toFixed(2)} МБ`;
      console.log(`[models] ${name}: ${kb(statSync(src).size)} → ${kb(statSync(out).size)}`);
      return out;
    }).finally(() => pending.delete(out));
    pending.set(out, p);
  }
  return p;
}

/** Плагин Vite: любой импорт art/export/*.glb (с ?url и через import.meta.glob) отдаёт сжатую копию. */
export function packModels() {
  return {
    name: 'pack-models',
    enforce: 'pre' as const,
    async resolveId(this: { resolve: (id: string, importer?: string, o?: object) => Promise<{ id: string } | null> }, id: string, importer: string | undefined, options: object) {
      const [path, query] = id.split('?');
      if (!path.endsWith('.glb')) return null;
      const r = await this.resolve(path, importer, { ...options, skipSelf: true });
      if (!r) return null;
      const file = r.id.split('?')[0];
      if (dirname(file) !== SRC_DIR) return null;
      const out = await packModel(file);
      return query ? `${out}?${query}` : out;
    },
  };
}

// npm run models [имя…] — собрать копии заранее
if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const only = process.argv.slice(2);
  const files = readdirSync(SRC_DIR).filter((f) => f.endsWith('.glb') && (!only.length || only.includes(basename(f, '.glb'))));
  await Promise.all(files.map((f) => packModel(join(SRC_DIR, f))));
}
