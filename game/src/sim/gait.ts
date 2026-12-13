// Шаг и бег героя: при неполном отклонении стика — шаг, а не бег в замедлении (замечание пользователя 2026-12-13).

/** отклонение стика, с которого бег */
const RUN_AT = 0.75;
/** мёртвая зона стика */
export const STICK_DEAD = 0.15;

/** доля полной скорости по отклонению стика 0…1: шаг 0,25…0,5, бег 0,8…1 — промежуточного «медленного бега» нет */
export function stickPace(mag: number): number {
  const m = Math.min(1, mag);
  if (m <= STICK_DEAD) return 0;
  if (m < RUN_AT) return 0.25 + 0.25 * (m - STICK_DEAD) / (RUN_AT - STICK_DEAD);
  return 0.8 + 0.2 * Math.min(1, (m - RUN_AT) / (0.95 - RUN_AT));
}

/** ниже — чистый шаг, выше — чистый бег, м/с */
const WALK_TOP = 2.0, RUN_FROM = 2.6;

/** доля клипа бега в смеси по скорости героя, м/с */
export function runShare(speed: number): number {
  const u = Math.min(1, Math.max(0, (speed - WALK_TOP) / (RUN_FROM - WALK_TOP)));
  return u * u * (3 - 2 * u);
}
