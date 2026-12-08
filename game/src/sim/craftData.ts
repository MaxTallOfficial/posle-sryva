// Рецепты, очереди и цены построек первого периода убежища.
// Источники: «Экономика и ресурсы» 3, «Схема крафтов и прогресса» 4, 5, 8, 9, 14, «ТЗ — убежище» 4.2.
// Предложения, которых в документах нет: время инструментов и деталей на верстаке, очередь верстака,
// очереди камнерезки и ткацкого станка, TUTORIAL_BUILD_MS.
import type { ToolId, Yield } from './data.ts'

const SEC = 1000
const MIN = 60 * SEC
const HOUR = 60 * MIN

export type BuildingId =
  | 'workbench'
  | 'storage'
  | 'sawmill'
  | 'stonecutter'
  | 'smelter'
  | 'loom'
  | 'kitchen'
  | 'assembly_rig'
  | 'forge'

export interface RecipeDef {
  building: BuildingId
  cost: Yield
  /** Время на одну вещь в очереди при скорости 1, мс. */
  ms: number
  /** Что выходит: ресурсы на склад или инструмент герою. */
  gives: { items: Yield } | { tool: ToolId }
}

export const RECIPES = {
  res_planks: { building: 'sawmill', cost: { res_logs: 2 }, ms: 5 * MIN, gives: { items: { res_planks: 1 } } },
  res_blocks: { building: 'stonecutter', cost: { res_stone: 2 }, ms: 5 * MIN, gives: { items: { res_blocks: 1 } } },
  res_iron: { building: 'smelter', cost: { res_scrap_iron: 3 }, ms: 10 * MIN, gives: { items: { res_iron: 1 } } },
  res_copper: { building: 'smelter', cost: { res_scrap_copper: 3 }, ms: 10 * MIN, gives: { items: { res_copper: 1 } } },
  res_lead: { building: 'smelter', cost: { res_scrap_lead: 3 }, ms: 10 * MIN, gives: { items: { res_lead: 1 } } },
  res_cable: { building: 'smelter', cost: { res_copper: 1 }, ms: 10 * MIN, gives: { items: { res_cable: 1 } } },
  // Предложение: время печёного картофеля в документах не задано
  food_baked_potato: { building: 'kitchen', cost: { crop_potato: 2 }, ms: 2 * MIN, gives: { items: { food_baked_potato: 1 } } },
  res_cloth: { building: 'loom', cost: { res_flax: 3 }, ms: 15 * MIN, gives: { items: { res_cloth: 1 } } },

  tool_axe_stone: { building: 'workbench', cost: { res_sticks: 2, res_stone: 1, res_wire: 1 }, ms: 5 * SEC, gives: { tool: 'tool_axe_stone' } },
  tool_pick_stone: { building: 'workbench', cost: { res_sticks: 2, res_stone: 2, res_wire: 1 }, ms: 5 * SEC, gives: { tool: 'tool_pick_stone' } },
  tool_shovel_wood: { building: 'workbench', cost: { res_sticks: 2, res_planks: 1, res_wire: 1 }, ms: 5 * SEC, gives: { tool: 'tool_shovel_wood' } },
  tool_axe_1: { building: 'workbench', cost: { res_planks: 2, res_iron: 3 }, ms: 2 * MIN, gives: { tool: 'tool_axe_1' } },
  tool_pick_1: { building: 'workbench', cost: { res_planks: 2, res_iron: 3 }, ms: 2 * MIN, gives: { tool: 'tool_pick_1' } },
  tool_shovel_1: { building: 'workbench', cost: { res_planks: 2, res_iron: 2 }, ms: 2 * MIN, gives: { tool: 'tool_shovel_1' } },
  med_bandage: { building: 'workbench', cost: { res_cloth: 1 }, ms: 4 * MIN, gives: { items: { med_bandage: 2 } } },
  part_frame_1: { building: 'workbench', cost: { res_planks: 10, res_iron: 4 }, ms: HOUR, gives: { items: { part_frame_1: 1 } } },
  part_drive_1: { building: 'workbench', cost: { res_iron: 4, res_cable: 6 }, ms: HOUR, gives: { items: { part_drive_1: 1 } } },
  part_control_1: { building: 'workbench', cost: { part_chip: 2, res_cable: 4 }, ms: HOUR, gives: { items: { part_control_1: 1 } } },
} as const satisfies Record<string, RecipeDef>

export type RecipeId = keyof typeof RECIPES

export interface LevelDef {
  cost: Yield
  /** Время стройки, мс. */
  ms: number
  /** Можно ставить в обучении — тогда мгновенно. Остальное открывается после обучения. */
  tutorial: boolean
  /** Какая постройка и какого уровня нужна. */
  requires?: { building: BuildingId; level: number }
  /** Мест в очереди; 0 — постройка ничего не делает сама. */
  queue: number
  speed: number
}

/** Постройка из обучения, поставленная после него. */
const TUTORIAL_BUILD_MS = 2 * MIN

/** Уровни по порядку: [0] — первый. */
export const BUILDINGS: Record<BuildingId, readonly LevelDef[]> = {
  workbench: [
    { cost: { res_logs: 10, res_stone: 5, res_planks: 2, res_wire: 2 }, ms: TUTORIAL_BUILD_MS, tutorial: true, queue: 5, speed: 1 },
    { cost: { res_planks: 30, res_blocks: 20, res_iron: 10 }, ms: 30 * MIN, tutorial: false, queue: 5, speed: 1 },
  ],
  storage: [{ cost: { res_planks: 20, res_stone: 10 }, ms: TUTORIAL_BUILD_MS, tutorial: true, queue: 0, speed: 1 }],
  sawmill: [
    { cost: { res_logs: 20, res_stone: 10 }, ms: TUTORIAL_BUILD_MS, tutorial: true, queue: 10, speed: 1 },
    { cost: { res_planks: 40, res_blocks: 20, res_iron: 10 }, ms: 30 * MIN, tutorial: false, queue: 20, speed: 1.5 },
  ],
  stonecutter: [{ cost: { res_stone: 30 }, ms: 15 * MIN, tutorial: false, queue: 10, speed: 1 }],
  smelter: [{ cost: { res_stone: 20, res_logs: 10 }, ms: TUTORIAL_BUILD_MS, tutorial: true, queue: 10, speed: 1 }],
  loom: [{ cost: { res_planks: 20, res_iron: 5 }, ms: TUTORIAL_BUILD_MS, tutorial: true, queue: 10, speed: 1 }],
  // очередь кухни — Предложение: в документах её нет
  kitchen: [{ cost: { res_planks: 20, res_stone: 20, res_iron: 5 }, ms: TUTORIAL_BUILD_MS, tutorial: true, queue: 5, speed: 1 }],
  assembly_rig: [{ cost: { res_planks: 60, res_stone: 40, res_iron: 20 }, ms: HOUR, tutorial: false, queue: 0, speed: 1 }],
  forge: [
    {
      cost: { res_planks: 40, res_blocks: 30, res_iron: 20 },
      ms: HOUR,
      tutorial: false,
      requires: { building: 'assembly_rig', level: 1 },
      queue: 0,
      speed: 1,
    },
  ],
}

/** В обучении любая вещь в очереди делается за секунду. */
export const TUTORIAL_ITEM_MS = SEC
