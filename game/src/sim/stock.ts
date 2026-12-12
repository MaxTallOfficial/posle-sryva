// Склад: что пришло нового и когда, замок «Не продавать», продажа инструмента (ТЗ «Склад и настройки» 1, q-028).
import { RECIPES, RESOURCES, TOOLS, type RecipeId, type ResourceId } from './content.ts'
import { entries } from './storage.ts'
import type { Shelter } from './save.ts'

/** n — сколько пришло и ещё не смотрели; at — когда пришло в последний раз (для «Новые сверху»). */
export interface Got { n: number; at: number }

/** Всё, что есть, по видам: перекладывание между складом, ящиком, гардеробом и слотом «новым» не считается. */
export function holdings(s: Shelter): Map<string, number> {
  const m = new Map<string, number>()
  const add = (id: string, n: number): void => { m.set(id, (m.get(id) ?? 0) + n) }
  for (const [id, n] of entries(s.storage.snapshot())) add(id, n ?? 0)
  for (const [id, n] of Object.entries(s.wardrobe.items)) add(id, n)
  for (const [id, n] of Object.entries(s.stash)) add(id, n)
  for (const id of Object.values(s.wardrobe.equipped)) if (id) add(id, 1)
  for (const t of s.base.tools) add(t.def, 1)
  for (const [id, n] of Object.entries(s.sortie?.pockets ?? {})) add(id, n ?? 0)
  return m
}

export function noteArrivals(s: Shelter, before: Map<string, number>, now: number): void {
  for (const [id, n] of holdings(s)) {
    const plus = n - (before.get(id) ?? 0)
    if (plus > 0) s.got[id] = { n: (s.got[id]?.n ?? 0) + plus, at: now }
  }
}

export const unseen = (s: Shelter, id: string): number => s.got[id]?.n ?? 0

export function markSeen(s: Shelter, items: readonly string[]): void {
  for (const id of items) if (Object.hasOwn(s.got, id)) s.got[id] = { n: 0, at: s.got[id].at }
}

export const isLocked = (s: Shelter, id: string): boolean => s.locked.includes(id)

export function setLocked(s: Shelter, id: string, on: boolean): void {
  s.locked = s.locked.filter((x) => x !== id)
  if (on) s.locked.push(id)
}

/** Цена инструмента (q-028): половина материалов рецепта × доля прочности, не меньше 1; без рецепта не берут. */
export function toolSellPrice(s: Shelter, index: number): number | null {
  const t = s.base.tools[index]
  const r = t && Object.hasOwn(RECIPES, t.def) ? RECIPES[t.def as RecipeId] : undefined
  if (!r) return null
  const sum = entries(r.cost).reduce((a, [res, n]) => a + (RESOURCES[res as ResourceId]?.sell ?? 0) * (n ?? 0), 0)
  return Math.max(1, Math.floor((sum / 2) * (Math.max(0, t.left) / TOOLS[t.def].durability)))
}

export type SellToolResult = { ok: true; credits: number } | { ok: false; reason: 'none' | 'no_recipe' | 'locked' | 'in_repair' }

export function sellTool(s: Shelter, index: number): SellToolResult {
  const t = s.base.tools[index]
  if (!t) return { ok: false, reason: 'none' }
  if (isLocked(s, t.def)) return { ok: false, reason: 'locked' }
  // ремонт помнит инструмент по номеру: пока чинят такой же, не продаём
  if (s.repair && 'tool' in s.repair && s.repair.key === t.def) return { ok: false, reason: 'in_repair' }
  const price = toolSellPrice(s, index)
  if (price === null) return { ok: false, reason: 'no_recipe' }
  s.base.tools.splice(index, 1)
  s.credits += price
  return { ok: true, credits: price }
}
