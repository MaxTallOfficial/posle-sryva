// Склад (ТЗ «Склад и настройки», 1.2 и 1.4): раздел вещи и связи «откуда берётся / на что идёт» — по таблицам игры.
// Одна функция на всё: окно склада, ссылка «Где взять?» и потом гид в меню.
import { BUILDING_DEFS, BUILDING_NAME, CROPS, ITEM_NAME, NODES, NODE_NAME, PLOTS, RECIPES, RESOURCES, TOOLS, type BuildingId, type NodeId, type RecipeId, type ResourceId, type ToolId } from './content.ts'
import { gearKind } from './wardrobe.ts'

export const CATEGORIES = ['materials', 'parts', 'tools', 'weapons', 'gear', 'food', 'harvest'] as const
export type Category = (typeof CATEGORIES)[number]

/** Раздел склада по ключу вещи (у вещей модов — по той же приставке после «мод:»). */
export function categoryOf(id: ResourceId | ToolId): Category {
  if (id in TOOLS) return 'tools'
  const k = id.includes(':') ? id.slice(id.indexOf(':') + 1) : id
  // броня, одежда и рюкзаки (bp_cloth) — снаряжение; bp_fragment — обрывок чертежа, это деталь
  const gear = gearKind(id)
  if (gear !== null && gear !== 'weapon') return 'gear'
  if (/^(part_|core_|bp_)/.test(k)) return 'parts'
  if (/^(gun_|wpn_|ammo_)/.test(k)) return 'weapons'
  if (/^(food_|med_)/.test(k)) return 'food'
  if (/^(seed_|crop_|herb_)/.test(k)) return 'harvest'
  return 'materials'
}

export type Source =
  | { kind: 'node'; node: NodeId; name: string }
  | { kind: 'recipe'; recipe: RecipeId; building: BuildingId; name: string }
  | { kind: 'crop'; name: string }
  | { kind: 'trade'; name: string }

export interface Links {
  from: Source[]
  /** куда идёт: имена построек и вещей, без повторов */
  to: string[]
}

/** Откуда берётся и на что идёт вещь — по точкам добычи, рецептам, грядкам, постройкам, участкам и торговцу. */
export function itemLinks(id: ResourceId | ToolId): Links {
  const from: Source[] = []
  const seen = new Set<string>()
  const add = (s: Source) => {
    if (seen.has(s.name)) return
    seen.add(s.name)
    from.push(s)
  }
  for (const [nid, n] of Object.entries(NODES) as [NodeId, (typeof NODES)[NodeId]][]) {
    if (id in n.yield) add({ kind: 'node', node: nid, name: NODE_NAME[nid] })
  }
  for (const [rid, r] of Object.entries(RECIPES) as [RecipeId, (typeof RECIPES)[RecipeId]][]) {
    const gives = 'items' in r.gives ? id in r.gives.items : r.gives.tool === id
    if (gives) add({ kind: 'recipe', recipe: rid, building: r.building, name: BUILDING_NAME[r.building] })
  }
  for (const c of Object.values(CROPS)) if (id in c.yield) add({ kind: 'crop', name: 'Грядка' })
  if ((RESOURCES as Record<string, { buy?: number }>)[id]?.buy !== undefined) add({ kind: 'trade', name: 'Торговец' })

  const to: string[] = []
  const put = (name: string) => {
    if (name && !to.includes(name)) to.push(name)
  }
  for (const r of Object.values(RECIPES)) {
    if (!(id in r.cost)) continue
    if ('items' in r.gives) for (const g of Object.keys(r.gives.items)) put(ITEM_NAME[g as ResourceId])
    else put(ITEM_NAME[r.gives.tool])
  }
  for (const [bid, b] of Object.entries(BUILDING_DEFS) as [BuildingId, (typeof BUILDING_DEFS)[BuildingId]][]) {
    if (b.levels.some((l) => id in l.cost)) put(BUILDING_NAME[bid])
  }
  for (const c of Object.values(CROPS)) if (c.seed === id) put('Грядка')
  if (Object.values(PLOTS).some((p) => id in p.cost)) put('Участки')
  return { from, to }
}

/** Редкое — продажа с подтверждением (ТЗ 1.4): дорогое или то, что берут только с машин и из тайников. */
export function isRare(id: ResourceId): boolean {
  const k = id.includes(':') ? id.slice(id.indexOf(':') + 1) : id
  return /^(core_|bp_)/.test(k) || ((RESOURCES as Record<string, { sell?: number }>)[id]?.sell ?? 0) >= 50
}
