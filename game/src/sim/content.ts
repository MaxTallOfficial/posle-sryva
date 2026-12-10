// Живые таблицы содержимого (design/Моды.md, 2.1). Их видит весь код игры и сервера: NODES, TOOLS, RECIPES…
// При загрузке модуля они собраны из пакета core; installRegistry подменяет их содержимое реестром с модами.
// Объекты таблиц не пересоздаются — их только наполняют заново, поэтому ссылки на них в коде остаются верными.
import resources from '../../content/core/resources.json' with { type: 'json' }
import tools from '../../content/core/tools.json' with { type: 'json' }
import nodes from '../../content/core/nodes.json' with { type: 'json' }
import recipes from '../../content/core/recipes.json' with { type: 'json' }
import buildings from '../../content/core/buildings.json' with { type: 'json' }
import crops from '../../content/core/crops.json' with { type: 'json' }
import points from '../../content/core/points.json' with { type: 'json' }
import plots from '../../content/core/plots.json' with { type: 'json' }
import machines from '../../content/core/machines.json' with { type: 'json' }
import neighbors from '../../content/core/neighbors.json' with { type: 'json' }
import manifest from '../../content/core/mod.json' with { type: 'json' }
import * as R from './registry.ts'
import { buildRegistry, type ModKey, type Pack, type Registry } from './registry.ts'

/** Ключи core известны при сборке (опечатка в них ловится типом); ключи модов — `мод:имя`. */
export type ResourceId = keyof typeof resources | ModKey
export type ToolId = keyof typeof tools | ModKey
export type NodeId = keyof typeof nodes | ModKey
export type RecipeId = keyof typeof recipes | ModKey
export type BuildingId = keyof typeof buildings | ModKey
export type CropId = keyof typeof crops | ModKey
export type PointId = keyof typeof points | ModKey
export type PlotId = keyof typeof plots | ModKey
export type MachineId = keyof typeof machines | ModKey
export type NeighborId = keyof typeof neighbors | ModKey

// Записи с ключами игры вместо строк: реестр проверил ссылки, дальше код опирается на типы.
export type Yield = Partial<Record<ResourceId, number>>
export type ResourceDef = R.ResourceDef
export type ToolKind = R.ToolKind
export type ToolDef = R.ToolDef
export type HitNodeDef = Omit<R.HitNodeDef, 'yield' | 'leaves'> & { yield: Yield; leaves?: NodeId }
export type HandNodeDef = Omit<R.HandNodeDef, 'yield'> & { yield: Yield }
export type NodeDef = HitNodeDef | HandNodeDef
export type RecipeDef = Omit<R.RecipeDef, 'building' | 'cost' | 'gives'> & {
  building: BuildingId
  cost: Yield
  gives: { items: Yield } | { tool: ToolId }
}
export type LevelDef = Omit<R.LevelDef, 'cost' | 'requires'> & { cost: Yield; requires?: { building: BuildingId; level: number } }
export type BuildingDef = Omit<R.BuildingDef, 'levels'> & { levels: LevelDef[] }
export type CropDef = Omit<R.CropDef, 'seed' | 'yield'> & { seed: ResourceId; yield: Yield }
export type MapPoint = Omit<R.PointDef, 'def'> & { def: NodeId }
export type PlotDef = Omit<R.PlotDef, 'cost' | 'requires'> & { cost: Yield; requires?: { building: BuildingId; level: number } }
export type CladDef = Omit<R.CladDef, 'find'> & { find?: { items?: Yield; credits?: number } }
export type NeighborDef = Omit<R.NeighborDef, 'clads'> & { clads: Record<string, CladDef> }

export const CORE: Pack = { id: manifest.id, version: manifest.version, data: { resources, tools, nodes, recipes, buildings, crops, points: points as Record<string, unknown>, plots: plots as Record<string, unknown>, neighbors: neighbors as Record<string, unknown>, machines: machines as Record<string, unknown> } }

export const RESOURCES = {} as Record<ResourceId, ResourceDef>
export const TOOLS = {} as Record<ToolId, ToolDef>
export const NODES = {} as Record<NodeId, NodeDef>
export const RECIPES = {} as Record<RecipeId, RecipeDef>
/** Уровни построек по порядку: [0] — первый. */
export const BUILDINGS = {} as Record<BuildingId, readonly LevelDef[]>
export const BUILDING_DEFS = {} as Record<BuildingId, BuildingDef>
export const CROPS = {} as Record<CropId, CropDef>
/** Имена ресурсов и инструментов (значки — art/export/icons по тому же ключу). */
export const ITEM_NAME = {} as Record<ResourceId | ToolId, string>
export const BUILDING_NAME = {} as Record<BuildingId, string>
export const BUILDING_NOTE = {} as Record<BuildingId, string>
export const NODE_NAME = {} as Record<NodeId, string>
/** Раскладка карты в порядке пакетов: core, потом точки модов. */
export const MAP_POINTS: MapPoint[] = []
export const POINT_BY_ID = new Map<string, MapPoint>()
/** Участки убежища (ТЗ 3.7) по ключу. */
export const PLOTS = {} as Record<PlotId, PlotDef>
/** Соседи и чужие убежища, куда ходят в гости (Друзья 3–4). */
export const NEIGHBORS = {} as Record<NeighborId, NeighborDef>
/** Машины-враги: имя и краткое имя для интерфейса (бой — позже). */
export const MACHINES = {} as Record<MachineId, R.MachineDef>

let current: Registry

/** Какой реестр сейчас в таблицах: список модов и отпечаток. */
export function registry(): Registry {
  return current
}

/** Наполнить таблицы реестром (мир с модами). Всё, что ссылается на таблицы, сразу видит новое содержимое. */
export function installRegistry(reg: Registry): void {
  const fillRaw = <T>(table: Record<string, T>, from: Record<string, T>) => {
    for (const k of Object.keys(table)) delete table[k]
    Object.assign(table, from)
  }
  const map = <A, B>(o: Record<string, A>, f: (a: A) => B) => Object.fromEntries(Object.entries(o).map(([k, v]) => [k, f(v)]))
  // реестр уже проверил, что каждая ссылка ведёт на существующий ключ: строки здесь — это ключи игры
  const fill = <T>(table: Record<string, T>, from: Record<string, unknown>) => fillRaw(table, from as Record<string, T>)
  fill(RESOURCES, reg.resources)
  fill(TOOLS, reg.tools)
  fill(NODES, reg.nodes)
  fill(RECIPES, reg.recipes)
  fill(BUILDING_DEFS, reg.buildings)
  fill(BUILDINGS, map(reg.buildings, (b) => b.levels))
  fill(CROPS, reg.crops)
  fill(ITEM_NAME, { ...map(reg.resources, (r) => r.name), ...map(reg.tools, (t) => t.name) })
  fill(BUILDING_NAME, map(reg.buildings, (b) => b.name))
  fill(BUILDING_NOTE, map(reg.buildings, (b) => b.note))
  fill(NODE_NAME, map(reg.nodes, (n) => n.name))
  fill(PLOTS, reg.plots)
  fill(NEIGHBORS, reg.neighbors)
  fill(MACHINES, reg.machines)
  MAP_POINTS.length = 0
  MAP_POINTS.push(...(Object.values(reg.points) as MapPoint[]))
  POINT_BY_ID.clear()
  for (const p of MAP_POINTS) POINT_BY_ID.set(p.id, p)
  current = reg
}

/** Собрать реестр из core и модов и поставить его в таблицы; при ошибках таблицы не меняются. */
export function loadMods(mods: readonly Pack[]): { ok: true; registry: Registry } | { ok: false; errors: string[] } {
  const r = buildRegistry([CORE, ...mods])
  if (r.ok) installRegistry(r.registry)
  return r
}

{
  const r = buildRegistry([CORE])
  if (!r.ok) throw new Error('Содержимое core не собралось:\n' + r.errors.join('\n'))
  installRegistry(r.registry)
}
