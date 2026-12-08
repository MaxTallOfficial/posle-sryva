// Данные добычи стартовой зоны убежища.
// Источник: «design/ТЗ — убежище (первая локация).md», разделы 2.1–2.3.

export type ResourceId =
  | 'res_logs'
  | 'res_planks'
  | 'res_sticks'
  | 'res_wire'
  | 'res_stone'
  | 'res_scrap_iron'
  | 'res_scrap_copper'
  | 'res_scrap_lead'
  | 'seed_potato'
  | 'seed_carrot'
  // переработка и верстак (craftData.ts)
  | 'res_blocks'
  | 'res_iron'
  | 'res_copper'
  | 'res_lead'
  | 'res_cable'
  | 'res_flax'
  | 'res_cloth'
  | 'med_bandage'
  | 'part_chip'
  | 'part_frame_1'
  | 'part_drive_1'
  | 'part_control_1'
  // урожай, кухня и находки обучения (ТЗ убежища 1.2, 2.4)
  | 'crop_potato'
  | 'crop_carrot'
  | 'food_baked_potato'
  | 'food_canned'
  | 'herb_chamomile'
  | 'core_simple'
  | 'bp_fragment'
  | 'gun_zip_revolver'
  | 'ammo_scrap'
  | 'wpn_pipe'

export type Yield = Partial<Record<ResourceId, number>>

export type ToolKind = 'axe' | 'pickaxe' | 'shovel'

export interface ToolDef {
  id: string
  kind: ToolKind
  tier: number
  /** Сила удара; у лопаты 0 — она не бьёт по точкам. */
  power: number
  /** Прочность в ударах (у лопаты — в копках). */
  durability: number
}

/** Таблица 2.2. */
export const TOOLS = {
  tool_axe_rusty: { id: 'tool_axe_rusty', kind: 'axe', tier: 0, power: 6, durability: 60 },
  tool_axe_stone: { id: 'tool_axe_stone', kind: 'axe', tier: 0, power: 6, durability: 60 },
  tool_pick_stone: { id: 'tool_pick_stone', kind: 'pickaxe', tier: 0, power: 6, durability: 60 },
  tool_shovel_wood: { id: 'tool_shovel_wood', kind: 'shovel', tier: 0, power: 0, durability: 20 },
  tool_axe_1: { id: 'tool_axe_1', kind: 'axe', tier: 1, power: 10, durability: 150 },
  tool_pick_1: { id: 'tool_pick_1', kind: 'pickaxe', tier: 1, power: 10, durability: 150 },
  tool_shovel_1: { id: 'tool_shovel_1', kind: 'shovel', tier: 1, power: 0, durability: 40 },
} as const satisfies Record<string, ToolDef>

export type ToolId = keyof typeof TOOLS

/** Точка, которую бьют инструментом: прочность и выход за всю точку. */
export interface HitNodeDef {
  id: string
  mode: 'hit'
  tool: 'axe' | 'pickaxe'
  hp: number
  yield: Yield
  /** Во что превращается после истощения (дерево → пень). */
  leaves?: string
}

/** Точка, которую собирают руками: время и выход на одну порцию. */
export interface HandNodeDef {
  id: string
  mode: 'hand'
  /** Секунд на одну порцию. */
  seconds: number
  /** Сколько порций в точке (стопка поддонов — 2). */
  units: number
  /** Выход с одной порции. */
  yield: Yield
  /** Шанс семян с порции (куст). */
  seedChance?: number
}

export type NodeDef = HitNodeDef | HandNodeDef

/** Таблица 2.3. */
export const NODES = {
  birch_young: { id: 'birch_young', mode: 'hit', tool: 'axe', hp: 60, yield: { res_logs: 12 }, leaves: 'stump' },
  birch: { id: 'birch', mode: 'hit', tool: 'axe', hp: 100, yield: { res_logs: 20 }, leaves: 'stump' },
  pine: { id: 'pine', mode: 'hit', tool: 'axe', hp: 140, yield: { res_logs: 28 }, leaves: 'stump' },
  stump: { id: 'stump', mode: 'hit', tool: 'axe', hp: 20, yield: { res_logs: 2 } },
  fallen_trunk: { id: 'fallen_trunk', mode: 'hit', tool: 'axe', hp: 60, yield: { res_logs: 12 } },
  ruin_beams: { id: 'ruin_beams', mode: 'hit', tool: 'axe', hp: 60, yield: { res_logs: 12 } },

  branch_pile: { id: 'branch_pile', mode: 'hand', seconds: 2, units: 1, yield: { res_sticks: 4 } },
  deadwood: { id: 'deadwood', mode: 'hand', seconds: 1.5, units: 1, yield: { res_sticks: 3 } },
  bush: { id: 'bush', mode: 'hand', seconds: 2, units: 1, yield: { res_sticks: 1 }, seedChance: 0.25 },
  fence_section: { id: 'fence_section', mode: 'hand', seconds: 2, units: 1, yield: { res_planks: 2, res_wire: 3 } },
  pallet_stack: { id: 'pallet_stack', mode: 'hand', seconds: 2, units: 2, yield: { res_planks: 2 } },
  stone_pile: { id: 'stone_pile', mode: 'hand', seconds: 1.2, units: 1, yield: { res_stone: 3 } },

  boulder_small: { id: 'boulder_small', mode: 'hit', tool: 'pickaxe', hp: 60, yield: { res_stone: 8 } },
  boulder: { id: 'boulder', mode: 'hit', tool: 'pickaxe', hp: 120, yield: { res_stone: 15 } },
  concrete_block: { id: 'concrete_block', mode: 'hit', tool: 'pickaxe', hp: 120, yield: { res_stone: 12, res_scrap_iron: 3 } },
  ruin_bricks: { id: 'ruin_bricks', mode: 'hit', tool: 'pickaxe', hp: 120, yield: { res_stone: 15 } },
  tin_pile: { id: 'tin_pile', mode: 'hit', tool: 'pickaxe', hp: 60, yield: { res_scrap_iron: 15 } },
  old_machinery: { id: 'old_machinery', mode: 'hit', tool: 'pickaxe', hp: 100, yield: { res_scrap_iron: 18, res_scrap_copper: 4 } },
  car_body: { id: 'car_body', mode: 'hit', tool: 'pickaxe', hp: 160, yield: { res_scrap_iron: 34, res_scrap_copper: 2, res_scrap_lead: 3 } },
  truck_cab: { id: 'truck_cab', mode: 'hit', tool: 'pickaxe', hp: 160, yield: { res_scrap_iron: 36, res_scrap_copper: 2 } },
  mower_frame: { id: 'mower_frame', mode: 'hit', tool: 'pickaxe', hp: 80, yield: { res_scrap_iron: 14, res_scrap_copper: 4 } },
  battery_stack: { id: 'battery_stack', mode: 'hit', tool: 'pickaxe', hp: 40, yield: { res_scrap_lead: 6, res_scrap_copper: 2 } },
  cable_reel: { id: 'cable_reel', mode: 'hit', tool: 'pickaxe', hp: 50, yield: { res_scrap_copper: 12 } },
  ruin_roof_sheets: { id: 'ruin_roof_sheets', mode: 'hit', tool: 'pickaxe', hp: 40, yield: { res_scrap_iron: 10 } },
} as const satisfies Record<string, NodeDef>

export type NodeId = keyof typeof NODES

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
