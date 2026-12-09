// Числа картинки, перенесённые из теста стиля в Blender (art/source/style-test/build_style_test.py).
// Документ: design/Стиль, звук и музыка.md, раздел 2.3 «Дизайн-система стилизации».
import { Color3 } from '@babylonjs/core';

/** Цвет в hex (как в документах и в Blender) → Color3 в гамма-пространстве. */
export const hex = (h: string) => Color3.FromHexString(h);

/** sRGB → линейный: для чисел, которые в Blender были линейными. */
export const lin = (c: Color3) => c.toLinearSpace();

export interface Look {
  /** яркость ступеней: тень, середина, свет (в линейных единицах, как в Blender) */
  s0: number; s1: number; s2: number;
  /** пороги ступеней и мягкость их краёв */
  t1: number; t2: number; w: number; w2: number;
  /** делитель освещённости: ночью свет слабее, а ступени те же */
  lscale: number;
  /** насколько цвет источника света окрашивает предмет (фонарь ночью) */
  hue: number;
  /** обесцвечивание и цветокоррекция; litgrade — насколько тёплый свет фонаря их снимает */
  desat: number; grade: Color3; litgrade: number;
  /** цвет теней */
  stint: Color3;
  /** виньетка */
  vig: number;
  /** солнце (луна), небо */
  sun: number; sunColor: Color3; sky: number; skyColor: Color3; clear: Color3;
  /** фонарь героя */
  lamp: number;
  /** мягкий свет на самом герое */
  halo: number;
  /** свечение экранов */
  glow: number;
}

export const DAY: Look = {
  s0: 0.56, s1: 0.80, s2: 1.0,
  t1: 0.35, t2: 0.62, w: 0.085, w2: 0.085,
  lscale: 1.0, hue: 0.0,
  desat: 0.0, grade: new Color3(1.0, 0.98, 0.94), litgrade: 0.0,
  stint: new Color3(0.78, 0.84, 1.0),
  vig: 0.0,
  sun: 2.85, sunColor: new Color3(1, 1, 1), sky: 0.55, skyColor: lin(hex('#9DB6CF')), clear: hex('#9DB6CF'),
  lamp: 0.0,
  halo: 0.0,
  glow: 0.55,
};

export const NIGHT: Look = {
  s0: 0.30, s1: 0.55, s2: 0.88,
  t1: 0.35, t2: 1.25, w: 0.05, w2: 0.45,
  lscale: 0.3, hue: 0.9,
  desat: 0.45, grade: new Color3(0.42, 0.52, 0.86), litgrade: 0.8,
  stint: new Color3(0.70, 0.78, 1.0),
  vig: 0.6,
  sun: 0.6, sunColor: new Color3(0.85, 0.9, 1.0), sky: 0.09, skyColor: lin(hex('#9DB6CF')), clear: hex('#1B2433'),
  lamp: 3.2,
  halo: 1.2,
  glow: 1.0,
};

/** Текущий режим: материалы и пост-эффект читают его каждый кадр. */
export const look: Look = { ...DAY };

export function setLook(l: Look) {
  Object.assign(look, l);
}

/** Контур (стиль D, как в превью Blender: art/source/lib/look.py OUTLINE['D']): одна мягкая линия ~1,5 px
 *  тоном самой вещи, только внешний силуэт. Толщина — в пикселях кадра высотой 1080. */
export const OUTLINE = {
  color: new Color3(0.07, 0.06, 0.05),
  outerPx: 1.5,
  /** внутренние линии: 0 — нет */
  innerPx: 0,
  /** 0 — линия единого цвета color; 1 — тёмный тон самой вещи */
  tone: 1,
  /** во сколько раз линия темнее цвета вещи у края */
  toneK: 0.36,
};

/**
 * Перевод координат из Blender (Z вверх, правая система) в сцену Babylon (Y вверх, левая система)
 * с учётом того, как загрузчик glTF разворачивает модели: x → −x, y → −z, z → y.
 */
export const fromBlender = (x: number, y: number, z: number): [number, number, number] => [-x, z, -y];

/** золотистые утро и вечер (ТЗ убежища 8): тёплое солнце, тени вытягиваются */
const GOLD = { sunColor: new Color3(1, 0.82, 0.6), clear: hex('#C9B79A'), grade: new Color3(1.04, 0.95, 0.84), sun: 0.85 };

/**
 * Свет по часам: dark 0 — день, 1 — ночь; golden — золотистость дня у рассвета и заката.
 * Числа и цвета смешиваются между DAY и NIGHT; цвета — свои копии, пресеты не трогаем.
 */
export function mixLook(dark: number, golden: number) {
  const g = golden * (1 - dark);
  const day: Look = {
    ...DAY,
    sun: DAY.sun * (1 - (1 - GOLD.sun) * g),
    sunColor: Color3.Lerp(DAY.sunColor, GOLD.sunColor, g),
    clear: Color3.Lerp(DAY.clear, GOLD.clear, g),
    grade: Color3.Lerp(DAY.grade, GOLD.grade, g),
  };
  for (const k of Object.keys(DAY) as (keyof Look)[]) {
    const a = day[k], b = NIGHT[k];
    (look as unknown as Record<string, unknown>)[k] =
      a instanceof Color3 ? Color3.Lerp(a, b as Color3, dark) : (a as number) + ((b as number) - (a as number)) * dark;
  }
}
