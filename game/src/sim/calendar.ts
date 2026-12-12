// Календарь заходов (design/Обучение и задания.md §5): 28 наград по кругу, по одной в игровой день.
// Считаются заходы, а не серия: пропуск ничего не обнуляет. Награды — content/core/calendar.json.
import calendar from '../../content/core/calendar.json' with { type: 'json' }
import { entries } from './storage.ts'
import type { Yield } from './data.ts'
import type { Shelter } from './save.ts'

export interface CalendarReward {
  credits?: number
  items?: Yield
  /** эти вещи дают только на первом круге, дальше вместо них кредиты */
  once?: string[]
}

export const CALENDAR = calendar.days as CalendarReward[]
export const REPEAT_CREDITS: number = calendar.repeatCredits

/** n — сколько наград забрано; day — игровой день последней. */
export interface CalendarState { day: number; n: number }
export const makeCalendar = (): CalendarState => ({ day: 0, n: 0 })

/** Игровой день меняется в 05:00 по Москве (02:00 UTC). */
export const gameDay = (now: number): number => Math.floor((now - 2 * 3600_000) / 86_400_000)

/** Что дадут за следующий заход и можно ли забрать сейчас; index — клетка 0–27. */
export function calendarView(s: Shelter, now: number): { index: number; ready: boolean; reward: CalendarReward } {
  const index = s.calendar.n % CALENDAR.length
  const base = CALENDAR[index]
  let reward = base
  if (s.calendar.n >= CALENDAR.length && base.once) {
    const items = Object.fromEntries(entries(base.items ?? {}).filter(([id]) => !base.once!.includes(id)))
    reward = { credits: (base.credits ?? 0) + REPEAT_CREDITS * base.once.length, items }
  }
  return { index, ready: gameDay(now) > s.calendar.day, reward }
}

export type CalendarResult = { ok: true; index: number; reward: CalendarReward } | { ok: false; reason: 'claimed' }

export function claimCalendar(s: Shelter, now: number): CalendarResult {
  const { index, ready, reward } = calendarView(s, now)
  if (!ready) return { ok: false, reason: 'claimed' }
  s.credits += reward.credits ?? 0
  s.storage.addAll(reward.items ?? {})
  s.calendar = { day: gameDay(now), n: s.calendar.n + 1 }
  return { ok: true, index, reward }
}
