// Задания этапа 2 (design/ТЗ — этап 2 беты.md, раздел 4): поручения, дела и лента недели.
// Считается только сделанное после выдачи: у поручения свой счётчик, его двигают действия игрока.
import data from '../../content/core/tasks.json' with { type: 'json' }
import { MAP_POINTS, NODES } from './content.ts'
import { isOpenAt } from './plots.ts'
import { currentStep } from './tutorial.ts'
import type { Shelter } from './save.ts'
import type { ResourceId, Yield } from './data.ts'

export interface TaskDef { title: string; need: number; deed: string; credits: number; items: Yield; building?: string; staff?: boolean }
export const TASKS = data.tasks as unknown as Record<string, TaskDef>
export const DEEDS = data.deeds as Record<string, { need: number; points: number }>
export const LADDER = data.ladder as { points: number; credits?: number; items?: Yield }[]
export const TASK_POINTS: number = data.taskPoints

export const TASK_MS = 8 * 3600_000
export const TASK_SLOTS = 3
const DAY = 86_400_000
const WEEK = 7 * DAY
/** прошлую неделю можно добрать до среды 05:00 МСК */
const PREV_MS = 2 * DAY

/** понедельник 05:00 МСК (02:00 UTC): 1 января 1970 — четверг, первый понедельник — 5-го */
export const weekStart = (now: number): number => Math.floor((now - 4 * DAY - 2 * 3600_000) / WEEK) * WEEK + 4 * DAY + 2 * 3600_000

export interface Task { tpl: string; need: number; done: number; at: number }
export interface Week { start: number; points: number; claimed: number[]; deeds: Record<string, number> }
export interface Tasks { slots: Task[]; /** когда придёт следующее; 0 — таймер стоит */ nextAt: number; week: Week; prev: Week | null }

const newWeek = (start: number): Week => ({ start, points: 0, claimed: [], deeds: {} })
export const makeTasks = (): Tasks => ({ slots: [], nextAt: 0, week: newWeek(0), prev: null })

/** конечное на карте: сколько ещё можно добыть самому; работник соответствующей роли снимает предел */
function left(s: Shelter, deed: string): number {
  const [res, role] = deed === 'chop' ? ['res_logs', 'worker_woodcutter'] : deed === 'stone' ? ['res_stone', 'worker_mason'] : [null, null]
  if (!res || s.staff.some((w) => w.role === role)) return Infinity
  let n = 0
  for (const p of MAP_POINTS) {
    const node = s.nodes.get(p.id)
    const y = (NODES[node?.def ?? p.def].yield as Record<string, number>)[res]
    if (!y || !isOpenAt(s, p.at) || (node && node.left <= 0)) continue
    n += res === 'res_logs' ? 1 : y // деревья считаются штуками, камень — камнями
  }
  return n
}

const open = (s: Shelter, d: TaskDef): boolean =>
  (!d.building || !!(s.base.buildings as Record<string, unknown>)[d.building]) && (!d.staff || s.staff.length > 0) && left(s, d.deed) >= d.need

/** Сменить неделю и выдать пришедшие поручения. Вызывается перед каждым действием. */
export function refreshTasks(s: Shelter, now: number): void {
  if (currentStep(s)) return
  const t = s.tasks
  const start = weekStart(now)
  if (t.week.start !== start) {
    t.prev = t.week.start === start - WEEK && t.week.points > 0 ? t.week : null
    t.week = newWeek(start)
  }
  if (t.prev && now >= start + PREV_MS) t.prev = null
  // поручение, которое уже нечем выполнить, не держит место
  const dead = t.slots.filter((x) => x.done < x.need && left(s, TASKS[x.tpl].deed) < x.need - x.done)
  if (dead.length) {
    t.slots = t.slots.filter((x) => !dead.includes(x))
    t.nextAt ||= now + TASK_MS
  }
  if (!t.slots.length && !t.nextAt) t.nextAt = now
  while (t.slots.length < TASK_SLOTS && t.nextAt && t.nextAt <= now) {
    const free = Object.keys(TASKS).filter((k) => open(s, TASKS[k]) && !t.slots.some((x) => x.tpl === k))
    if (!free.length) break
    // выбор по зерну убежища и времени выдачи: сервер получит то же, а общий rng не сдвигается
    const tpl = free[Math.abs((s.rng ^ Math.floor(t.nextAt / 1000)) >>> 0) % free.length]
    t.slots.push({ tpl, need: TASKS[tpl].need, done: 0, at: t.nextAt })
    t.nextAt += TASK_MS
  }
  if (t.slots.length >= TASK_SLOTS) t.nextAt = 0
}

/** Дело сделано: двигает поручения и дела недели. */
export function addDeed(s: Shelter, deed: string, n: number): void {
  if (n <= 0 || currentStep(s)) return
  for (const x of s.tasks.slots) if (TASKS[x.tpl]?.deed === deed) x.done = Math.min(x.need, x.done + n)
  const def = DEEDS[deed]
  if (!def) return
  const week = s.tasks.week
  const was = week.deeds[deed] ?? 0
  week.deeds[deed] = was + n
  if (was < def.need && was + n >= def.need) week.points += def.points
}

export interface Reward { credits: number; items: Yield }
export type ClaimResult = ({ ok: true } & Reward) | { ok: false; reason: 'none' | 'not_done' | 'claimed' }

function give(s: Shelter, r: { credits?: number; items?: Yield }): { ok: true } & Reward {
  const credits = r.credits ?? 0
  const items = r.items ?? {}
  s.credits += credits
  s.storage.addAll(items as Partial<Record<ResourceId, number>>)
  return { ok: true, credits, items }
}

export function claimTask(s: Shelter, tpl: string, now: number): ClaimResult {
  const i = s.tasks.slots.findIndex((x) => x.tpl === tpl)
  if (i < 0) return { ok: false, reason: 'none' }
  if (s.tasks.slots[i].done < s.tasks.slots[i].need) return { ok: false, reason: 'not_done' }
  s.tasks.slots.splice(i, 1)
  if (!s.tasks.nextAt) s.tasks.nextAt = now + TASK_MS
  s.tasks.week.points += TASK_POINTS
  addDeed(s, 'tasks', 1)
  return give(s, TASKS[tpl])
}

export function claimWeek(s: Shelter, step: number, prev: boolean): ClaimResult {
  const week = prev ? s.tasks.prev : s.tasks.week
  const r = LADDER[step]
  if (!week || !r) return { ok: false, reason: 'none' }
  if (week.claimed.includes(step)) return { ok: false, reason: 'claimed' }
  if (week.points < r.points) return { ok: false, reason: 'not_done' }
  week.claimed.push(step)
  return give(s, r)
}
