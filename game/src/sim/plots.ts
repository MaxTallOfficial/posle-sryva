// Участки убежища (ТЗ 2.5, 3.7): двор открыт с начала, остальные открывают за кредиты, ресурсы и разобранный завал.
// Закрытый участок виден, но по нему не ходят, в нём не добывают и не строят. Открытое хранится в shelter.plots.
// Раскладка участков — данные: content/core/plots.json.
import { PLOTS, POINT_BY_ID, type PlotDef, type PlotId, type ResourceId } from './content.ts'
import { inRect } from './registry.ts'
import type { Shelter } from './save.ts'

export type { PlotDef, PlotId }

/** Клетка сетки построек, м (art/source/lib/camera_iso.json, cell_m; Камера и сетка 5). */
export const CELL_M = 1.5

/**
 * Середина клетки (i, j) в осях карты: восток, север. Сетка построек — в осях сцены,
 * где x — на запад, z — на юг (game/src/look.ts fromBlender), поэтому знаки обратные.
 */
export function spotAt(c: { i: number; j: number }): [number, number] {
  return [-(c.i + 0.5) * CELL_M, -(c.j + 0.5) * CELL_M]
}

/** Участок, в котором лежит место (восток, север); вне всех участков — null (кулиса). */
export function plotAt(at: readonly [number, number]): PlotDef | null {
  for (const p of Object.values(PLOTS)) if (inRect(p.rect, at)) return p
  return null
}

export function isPlotOpen(s: Shelter, id: PlotId): boolean {
  const p = PLOTS[id]
  return !!p && (p.start || s.plots.includes(id))
}

/** Можно ли здесь быть: место лежит на открытом участке. Без участков в данных открыто всё. */
export function isOpenAt(s: Shelter, at: readonly [number, number]): boolean {
  if (!Object.keys(PLOTS).length) return true
  const p = plotAt(at)
  return !!p && isPlotOpen(s, p.id as PlotId)
}

/** Точки завала, которые ещё стоят. */
export function gateRemaining(s: Shelter, id: PlotId): string[] {
  return PLOTS[id].gate.filter((g) => {
    const n = s.nodes.get(g)
    return !n || n.left > 0 || n.def !== POINT_BY_ID.get(g)?.def
  })
}

/** Сколько точек завала ещё не убрано. */
export function gateLeft(s: Shelter, id: PlotId): number {
  return gateRemaining(s, id).length
}

/**
 * Шаги открытия для таблички: постройка, каждая точка завала, кредиты, каждый вид ресурса.
 * У рудника 7 шагов: станок, 3 валуна, доски, камень, железо.
 */
export function plotProgress(s: Shelter, id: PlotId): { done: number; all: number } {
  const p = PLOTS[id]
  const c = checkPlot(s, id)
  const items = Object.keys(p.cost).length
  const all = (p.requires ? 1 : 0) + p.gate.length + (p.credits ? 1 : 0) + items
  const done = (p.requires && !c.requires ? 1 : 0) + (p.gate.length - c.gate) + (p.credits && !c.credits ? 1 : 0)
    + items - Object.keys(c.items).length
  return { done, all }
}

export interface PlotCheck {
  ok: boolean
  open: boolean
  gate: number
  credits: number
  /** чего не хватает на складе */
  items: Partial<Record<ResourceId, number>>
  /** не построено нужное: постройка и уровень */
  requires: PlotDef['requires'] | null
}

/** Что мешает открыть участок. */
export function checkPlot(s: Shelter, id: PlotId): PlotCheck {
  const p = PLOTS[id]
  const items: Partial<Record<ResourceId, number>> = {}
  for (const [k, n] of Object.entries(p.cost) as [ResourceId, number][]) {
    const lack = n - s.storage.count(k)
    if (lack > 0) items[k] = lack
  }
  const req = p.requires && (s.base.buildings[p.requires.building]?.level ?? 0) < p.requires.level ? p.requires : null
  const gate = gateLeft(s, id)
  const credits = Math.max(0, p.credits - s.credits)
  const open = isPlotOpen(s, id)
  return { ok: !open && !gate && !credits && !Object.keys(items).length && !req, open, gate, credits, items, requires: req }
}

export type OpenPlotResult = { ok: true } | { ok: false; reason: 'open' | 'gate' | 'credits' | 'items' | 'requires' }

export function openPlot(s: Shelter, id: PlotId): OpenPlotResult {
  const c = checkPlot(s, id)
  if (c.open) return { ok: false, reason: 'open' }
  if (c.requires) return { ok: false, reason: 'requires' }
  if (c.gate) return { ok: false, reason: 'gate' }
  if (c.credits) return { ok: false, reason: 'credits' }
  if (Object.keys(c.items).length || !s.storage.take(PLOTS[id].cost)) return { ok: false, reason: 'items' }
  s.credits -= PLOTS[id].credits
  s.plots.push(id)
  return { ok: true }
}
