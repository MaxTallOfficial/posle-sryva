// Настройки игрока (ТЗ «Склад и настройки», раздел 2): хранятся на устройстве, применяются сразу, без «Сохранить».
// На телефоне и ПК обычно нужны разные шрифт и звук, поэтому не на сервере.
import { device } from '../device';

export type Quality = 'high' | 'mid' | 'low';
export interface Prefs {
  /** звук: 0–100 (звука в игре пока нет — значения ждут его) */
  vol: number;
  music: number;
  sfx: number;
  voice: number;
  /** играть звук, когда вкладка не активна */
  bg: boolean;
  /** размер текста, % */
  text: number;
  /** размер интерфейса, % (умножает масштаб HUD --s) */
  ui: number;
  /** меньше тряски: удар не толкает кадр */
  calm: boolean;
  /** меньше вспышек и мигания */
  soft: boolean;
  /** качество графики; null — по устройству */
  quality: Quality | null;
  /** частота кадров; null — по устройству */
  fps: 30 | 60 | null;
  /** вибрация (только телефон) */
  vibe: boolean;
  /** камера возвращается к герою, когда он пошёл */
  follow: boolean;
}

export const DEFAULTS: Prefs = {
  vol: 80, music: 60, sfx: 80, voice: 80, bg: false,
  text: 100, ui: 100, calm: false, soft: false,
  quality: null, fps: null,
  vibe: true, follow: true,
};
export const TEXT_SIZES = [90, 100, 115, 130] as const;

const KEY = 'prefs.v1';
function load(): Prefs {
  try {
    const raw = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Partial<Prefs>;
    return { ...DEFAULTS, ...raw };
  } catch {
    return { ...DEFAULTS };
  }
}

export const prefs: Prefs = load();
const subs: ((p: Prefs) => void)[] = [];

export function setPrefs(patch: Partial<Prefs>) {
  Object.assign(prefs, patch);
  try {
    localStorage.setItem(KEY, JSON.stringify(prefs));
  } catch {
    /* без хранилища настройки живут до перезагрузки */
  }
  for (const f of subs) f(prefs);
}

/** Подписка: вызывается сразу и после каждой правки */
export function onPrefs(f: (p: Prefs) => void) {
  subs.push(f);
  f(prefs);
}

/** Качество по устройству: телефон — среднее, ПК — высокое */
export const quality = (): Quality => prefs.quality ?? (device.touch ? 'mid' : 'high');
/** Частота по устройству: телефон 30 (бережёт батарею), ПК 60 */
export const fps = (): 30 | 60 => prefs.fps ?? (device.touch ? 30 : 60);
