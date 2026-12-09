// Данные добычи стартовой зоны убежища.
// Источник: «design/ТЗ — убежище (первая локация).md», разделы 2.1–2.3.

// Таблицы — в content/core/*.json, собираются реестром (registry.ts, content.ts); здесь — прежние имена для кода.
export { NODES, RESOURCES, TOOLS, type NodeId, type ResourceId, type ToolId } from './content.ts'
export type { HandNodeDef, HitNodeDef, NodeDef, ToolDef, ToolKind, Yield } from './content.ts'
import type { NodeId } from './content.ts'

/**
 * Сколько точек каждого вида в стартовой зоне (столбец «Штук»).
 * Пней здесь нет: они появляются только после деревьев.
 */
export const START_ZONE: Partial<Record<NodeId, number>> = {
  birch_young: 6,
  birch: 9,
  pine: 6,
  fallen_trunk: 3,
  branch_pile: 1,
  deadwood: 4,
  bush: 12,
  fence_section: 4,
  pallet_stack: 2,
  ruin_beams: 1,
  stone_pile: 6,
  boulder_small: 6,
  boulder: 8,
  concrete_block: 4,
  ruin_bricks: 1,
  tin_pile: 4,
  old_machinery: 3,
  car_body: 1,
  truck_cab: 1,
  mower_frame: 1,
  battery_stack: 1,
  cable_reel: 1,
  ruin_roof_sheets: 1,
}
