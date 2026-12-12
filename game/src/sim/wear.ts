// Износ и ремонт (design/Схема крафтов и прогресса.md §17). Прочность 0 — вещь остаётся, но не работает.
// Счёт вещей прежний (штуки в гардеробе, на складе, в ящике); здесь — только прочность тех копий, что не целые.
import { BUILDINGS, RECIPES, RESOURCES, TOOLS, type RecipeId, type ResourceId } from './content.ts'
import { entries } from './storage.ts'
import type { Shelter } from './save.ts'
import { spendCarried } from './loot.ts'
import type { GearSlot } from './wardrobe.ts'

/** Полный ремонт: доля основного материала и времени крафта. */
export const REPAIR_COST = 0.3
export const REPAIR_TIME = 0.2
export const REPAIR_MIN_MS = 60_000
/** Ремонтный набор возвращает эту долю прочности надетой вещи. */
export const KIT_SHARE = 0.4
export const KIT_ID = 'kit_repair'
export const DEATH_WEAR = 0.25
/** «На износе» — меньше этой доли. */
export const WORN_SHARE = 0.2
const ARMOR_SLOTS: readonly GearSlot[] = ['helm', 'body', 'boots']

export const maxDurability = (id: string): number | undefined =>
  (Object.hasOwn(RESOURCES, id) ? RESOURCES[id as ResourceId].gear?.durability : undefined)

const spares = (s: Shelter, id: string): number =>
  (s.wardrobe.items[id] ?? 0) + s.storage.count(id as ResourceId) + (s.stash[id] ?? 0)

function addWorn(s: Shelter, id: string, left: number): void {
  const max = maxDurability(id)
  if (max === undefined || left >= max) return
  ;(s.wardrobe.worn[id] ??= []).push(left)
}

function removeWorn(s: Shelter, id: string, i: number): void {
  const list = s.wardrobe.worn[id]
  list.splice(i, 1)
  if (!list.length) delete s.wardrobe.worn[id]
}

/** Индекс самой целой (best) или самой убитой копии среди изношенных. */
const pick = (list: number[], best: boolean): number => list.reduce((b, x, i) => ((best ? x > list[b] : x < list[b]) ? i : b), 0)

/** Перед тем как одну копию взять в руки: целая первой, иначе самая крепкая. Вызывать, пока копия ещё в запасе. */
export function wearTakeBest(s: Shelter, id: string): number | undefined {
  const list = s.wardrobe.worn[id]
  if (!list || spares(s, id) > list.length) return undefined
  const i = pick(list, true)
  const left = list[i]
  removeWorn(s, id, i)
  return left
}

/** Копия уничтожена (продана, разобрана): уходит самая убитая. Возвращает долю прочности. */
export function wearDrop(s: Shelter, id: string): number {
  const list = s.wardrobe.worn[id]
  const max = maxDurability(id)
  if (!list || max === undefined) return 1
  const i = pick(list, false)
  const share = list[i] / max
  removeWorn(s, id, i)
  return share
}

/** Доля прочности копии, которую продали бы следующей. */
export function wearShare(s: Shelter, id: string): number {
  const list = s.wardrobe.worn[id]
  const max = maxDurability(id)
  return !list || max === undefined ? 1 : list[pick(list, false)] / max
}

/** Во сколько целых вещей идут n штук, которые продали бы следующими (самые убитые — первыми). */
export function wearWorth(s: Shelter, id: string, n: number): number {
  const max = maxDurability(id)
  if (max === undefined) return n
  const worn = [...(s.wardrobe.worn[id] ?? [])].sort((a, b) => a - b).slice(0, n)
  return n - worn.length + worn.reduce((a, left) => a + left / max, 0)
}

/** Вещь надели: прочность копии переезжает в слот; снятая — обратно в запас. */
export function wearSwap(s: Shelter, slot: GearSlot, prev: string | undefined, next: number | undefined): void {
  const was = s.wardrobe.left[slot]
  if (prev && was !== undefined) addWorn(s, prev, was)
  if (next === undefined) delete s.wardrobe.left[slot]
  else s.wardrobe.left[slot] = next
}

/** Сколько прочности у надетого; undefined — слот пуст или вещь не изнашивается. */
export function slotDurability(s: Shelter, slot: GearSlot): { left: number; max: number } | undefined {
  const id = s.wardrobe.equipped[slot]
  const max = id === undefined ? undefined : maxDurability(id)
  return max === undefined ? undefined : { left: s.wardrobe.left[slot] ?? max, max }
}

export const slotBroken = (s: Shelter, slot: GearSlot): boolean => slotDurability(s, slot)?.left === 0

function wearSlot(s: Shelter, slot: GearSlot): void {
  const d = slotDurability(s, slot)
  if (d && d.left > 0) s.wardrobe.left[slot] = d.left - 1
}

/** Удар или выстрел надетым оружием: false — сломано или слот пуст. */
export function useWeapon(s: Shelter, slot: 'weapon1' | 'weapon2'): boolean {
  if (!s.wardrobe.equipped[slot] || slotBroken(s, slot)) return false
  wearSlot(s, slot)
  return true
}

/** Попадание по герою: по единице с каждой надетой части брони. */
export const wearArmor = (s: Shelter): void => ARMOR_SLOTS.forEach((slot) => wearSlot(s, slot))

/** Итог боя: удары оружием и попадания по броне; при смерти броня теряет ещё четверть (§17). */
export function applyFightWear(s: Shelter, w: { weapon1: number; weapon2: number; armor: number }, dead: boolean): void {
  const cut = (slot: GearSlot, n: number): void => {
    const d = slotDurability(s, slot)
    if (d && n > 0) s.wardrobe.left[slot] = Math.max(0, d.left - n)
  }
  // смерть: надетое и оружие в руках остаются, но теряют четверть прочности
  const death = (slot: GearSlot): number => (dead ? Math.ceil((slotDurability(s, slot)?.max ?? 0) * DEATH_WEAR) : 0)
  cut('weapon1', w.weapon1 + death('weapon1'))
  cut('weapon2', w.weapon2 + death('weapon2'))
  for (const slot of ARMOR_SLOTS) cut(slot, w.armor + death(slot))
}

export type KitResult = { ok: true; left: number } | { ok: false; reason: 'none' | 'nothing' }

export function useRepairKit(s: Shelter, slot: GearSlot): KitResult {
  const d = slotDurability(s, slot)
  if (!d || d.left >= d.max) return { ok: false, reason: 'nothing' }
  if (!spendCarried(s, KIT_ID as ResourceId, 1)) return { ok: false, reason: 'none' }
  const left = Math.min(d.max, d.left + Math.ceil(d.max * KIT_SHARE))
  if (left >= d.max) delete s.wardrobe.left[slot]
  else s.wardrobe.left[slot] = left
  return { ok: true, left }
}

/** Что чинить: надетое, изношенная копия вещи или инструмент по номеру. */
export type RepairTarget = { slot: GearSlot } | { item: string } | { tool: number }
export type RepairJob = RepairTarget & { key: string; endsAt: number }
export interface RepairQuote { key: string; cost: Partial<Record<ResourceId, number>>; ms: number }
export type RepairFail = 'nothing' | 'no_recipe' | 'no_station' | 'busy' | 'not_enough'
export type RepairResult = ({ ok: true } & RepairQuote) | { ok: false; reason: RepairFail }

function damage(s: Shelter, t: RepairTarget): { key: string; missing: number } | undefined {
  if ('slot' in t) {
    const d = slotDurability(s, t.slot)
    return d && d.left < d.max ? { key: s.wardrobe.equipped[t.slot]!, missing: 1 - d.left / d.max } : undefined
  }
  if ('item' in t) {
    const list = s.wardrobe.worn[t.item]
    const max = maxDurability(t.item)
    return list && max !== undefined ? { key: t.item, missing: 1 - list[pick(list, false)] / max } : undefined
  }
  const tool = s.base.tools[t.tool]
  if (!tool) return undefined
  const max = TOOLS[tool.def].durability
  return tool.left < max ? { key: tool.def, missing: 1 - Math.max(0, tool.left) / max } : undefined
}

/** Цена и время ремонта: 30% основного материала рецепта × недостающая доля (вверх, не меньше 1), 20% времени (не меньше минуты). */
export function repairQuote(s: Shelter, t: RepairTarget): RepairResult {
  const d = damage(s, t)
  if (!d) return { ok: false, reason: 'nothing' }
  if (!Object.hasOwn(RECIPES, d.key)) return { ok: false, reason: 'no_recipe' }
  const r = RECIPES[d.key as RecipeId]
  const level = s.base.buildings[r.building]?.level ?? 0
  if (level < Math.min(r.level ?? 1, BUILDINGS[r.building].length)) return { ok: false, reason: 'no_station' }
  // основной материал — тот, которого в рецепте больше всего
  const main = entries(r.cost).reduce((a, b) => (b[1] > a[1] ? b : a))
  const n = Math.max(1, Math.ceil(main[1] * REPAIR_COST * d.missing - 1e-9))
  const ms = Math.max(REPAIR_MIN_MS, Math.round(r.ms * REPAIR_TIME * d.missing))
  return { ok: true, key: d.key, cost: { [main[0]]: n }, ms }
}

/** Отдать в ремонт: материал списывается сразу, прочность вернётся к сроку. Чинят по одной вещи. */
export function startRepair(s: Shelter, t: RepairTarget, now: number): RepairResult {
  if (s.repair) return { ok: false, reason: 'busy' }
  // только нужное поле: лишние из присланного действия запись потом не прочтёт
  t = 'tool' in t ? { tool: t.tool } : 'slot' in t ? { slot: t.slot } : { item: t.item }
  const q = repairQuote(s, t)
  if (!q.ok) return q
  if (!s.storage.take(q.cost)) return { ok: false, reason: 'not_enough' }
  s.repair = { ...t, key: q.key, endsAt: now + q.ms }
  return q
}

/** Срок вышел — вещь как новая. Если за это время её сняли или продали, чинится такая же изношенная копия. */
export function settleRepair(s: Shelter, now: number): void {
  const job = s.repair
  if (!job || now < job.endsAt) return
  s.repair = null
  if ('tool' in job) {
    const tool = s.base.tools[job.tool]?.def === job.key ? s.base.tools[job.tool] : s.base.tools.find((x) => x.def === job.key)
    if (tool) tool.left = TOOLS[tool.def].durability
    return
  }
  if ('slot' in job && s.wardrobe.equipped[job.slot] === job.key) {
    delete s.wardrobe.left[job.slot]
    return
  }
  const list = s.wardrobe.worn[job.key]
  if (list) removeWorn(s, job.key, pick(list, false))
}
