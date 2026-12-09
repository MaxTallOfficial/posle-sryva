// Общие сутки (Мир 11, ТЗ убежища 8): 90 минут день, 40 минут ночь, закат и рассвет около минуты.
// Время одно для всех игроков — считается от общей точки отсчёта, а не от входа в игру.
// now приходит снаружи (сейчас часы браузера, потом — серверное время).

export const DAY_MS = 90 * 60_000;
export const NIGHT_MS = 40 * 60_000;
export const CYCLE_MS = DAY_MS + NIGHT_MS;
/** закат и рассвет: столько длится переход света, по половине до и после границы */
export const TWILIGHT_MS = 60_000;
/** золотистый свет: столько от рассвета и до заката */
const GOLDEN_MS = 10 * 60_000;
/** точка отсчёта суток: в этот миг начался день */
export const EPOCH = Date.UTC(2026, 11, 1, 0, 0, 0);

export interface DayTime {
  night: boolean;
  /** до смены дня и ночи, мс */
  left: number;
  /** темнота: 0 — день, 1 — ночь, между — закат или рассвет */
  dark: number;
  /** золотистость дневного света: 1 у самого рассвета и заката, 0 — в середине дня */
  golden: number;
}

function smooth(x: number) {
  const t = Math.min(1, Math.max(0, x));
  return t * t * (3 - 2 * t);
}

/** где мы в сутках: мс с начала текущих суток */
export function cyclePos(now: number) {
  return (((now - EPOCH) % CYCLE_MS) + CYCLE_MS) % CYCLE_MS;
}

export function dayTime(now: number): DayTime {
  const p = cyclePos(now);
  const night = p >= DAY_MS;
  const left = night ? CYCLE_MS - p : DAY_MS - p;
  const h = TWILIGHT_MS / 2;
  // расстояние до ближайшей границы со знаком: + в сторону ночи
  const toDusk = p - DAY_MS; // < 0 днём перед закатом
  const toDawn = p < DAY_MS ? p : p - CYCLE_MS; // > 0 днём после рассвета, < 0 ночью перед ним
  const dusk = smooth((toDusk + h) / TWILIGHT_MS);
  const dawn = 1 - smooth((toDawn + h) / TWILIGHT_MS);
  const dark = night ? Math.min(dusk, dawn) : Math.max(dusk, dawn);
  const golden = night ? 0 : Math.max(1 - smooth(p / GOLDEN_MS), smooth((p - (DAY_MS - GOLDEN_MS)) / GOLDEN_MS));
  return { night, left, dark, golden };
}

/** начала ближайших ночей после now (расписание для карты) */
export function nextNights(now: number, n: number): number[] {
  const start = now - cyclePos(now) + DAY_MS;
  const first = start > now ? start : start + CYCLE_MS;
  return Array.from({ length: n }, (_, i) => first + i * CYCLE_MS);
}

/** «47 мин» — сколько осталось, с округлением вверх; меньше минуты — «1 мин» */
export function minutesLeft(ms: number) {
  return `${Math.max(1, Math.ceil(ms / 60_000))} мин`;
}
