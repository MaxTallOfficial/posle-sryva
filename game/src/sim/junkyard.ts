// Свалка после зачистки: узлы с конечным запасом (ТЗ — ядра боссов и зачистка локаций, 2.3).
// Координаты — метры от середины площадки. Расставлены кодом: мимо ящиков, остовов и выхода (предложено).
import data from '../../content/core/junkyard.json' with { type: 'json' }
import type { Shelter } from './save.ts'
import type { ResourceId } from './data.ts'

export interface JunkNode { id: string; res: ResourceId; stock: number; at: [number, number] }
export const JUNK_NODES = Object.entries(data.nodes).map(([id, n]) => ({ id, ...n }) as unknown as JunkNode)
/** что разборщик находит на Свалке сверх домашнего */
export const JUNK_EXTRA = data.extra as unknown as Record<string, Partial<Record<ResourceId, number>>>
/** середина площадки до краёв */
/** где площадка стоит в сцене */
export const JUNK_AT = { x: 200, z: 0 }
export const JUNK_HALF = 13
export const JUNK_SLOTS = 6

export const junkLeft = (s: Shelter, id: string): number => Math.max(0, (JUNK_NODES.find((n) => n.id === id)?.stock ?? 0) - (s.junk[id] ?? 0))

/** Узлы нужного ресурса с запасом не дальше radius, ближние первыми. */
export const junkNear = (s: Shelter, res: ResourceId, at: { x: number; z: number }, radius: number): { node: JunkNode; d: number }[] =>
  JUNK_NODES.filter((n) => n.res === res && junkLeft(s, n.id) > 0)
    .map((node) => ({ node, d: Math.hypot(node.at[0] - at.x, node.at[1] - at.z) }))
    .filter((x) => x.d <= radius)
    .sort((a, b) => a.d - b.d)
