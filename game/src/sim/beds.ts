// Грядки: вскопать, посадить, дождаться, собрать, перенести пустую, продать.
// Источники: «Экономика и ресурсы» 4, «ТЗ — убежище» 1.2 (шаг 3), 6.2.
// Предложения, которых в документах нет: время роста картофеля и моркови вне обучения, урожай моркови.
import { TOOLS, type ResourceId, type Yield } from './data.ts'
import { isBroken, type Tool } from './gather.ts'
import type { Base } from './craft.ts'
import type { Storage } from './storage.ts'

const SEC = 1000
const MIN = 60 * SEC

export interface CropDef {
  seed: ResourceId
  /** Урожай с одной грядки. */
  yield: Yield
  /** Время роста вне обучения, мс. */
  ms: number
}

export const CROPS = {
  potato: { seed: 'seed_potato', yield: { crop_potato: 4 }, ms: 20 * MIN },
  carrot: { seed: 'seed_carrot', yield: { crop_carrot: 4 }, ms: 30 * MIN },
} as const satisfies Record<string, CropDef>

export type CropId = keyof typeof CROPS

/** В обучении всё растёт минуту (ТЗ 1.2, шаг 3). */
export const TUTORIAL_GROW_MS = MIN

export interface Bed {
  /** Что растёт; null — вскопана и пуста. */
  crop: CropId | null
  /** Когда созреет; 0 — пусто. */
  readyAt: number
}

/** Цена вскапывания: 10 кредитов, каждая следующая дороже на 2, но не дороже 60 (Экон 4). n — сколько грядок уже есть. */
export function digPrice(n: number): number {
  return Math.min(60, 10 + 2 * n)
}

/** Сколько вернут за грядку при продаже: половина цены последней вскопанной. n — сколько грядок есть сейчас. */
export function sellPrice(n: number): number {
  return n > 0 ? Math.floor(digPrice(n - 1) / 2) : 0
}

/** Лопата, которой копать: самая крепкая целая. */
export function shovelOf(tools: Tool[]): Tool | undefined {
  return tools
    .filter((t) => TOOLS[t.def].kind === 'shovel' && !isBroken(t))
    .sort((a, b) => TOOLS[b.def].tier - TOOLS[a.def].tier || a.left - b.left)[0]
}

export interface Garden {
  beds: Map<string, Bed>
  credits: number
  base: Base
  storage: Storage
}

export type DigResult =
  | { ok: true; price: number; toolBroke: boolean }
  | { ok: false; reason: 'exists' | 'no_shovel' | 'no_credits' }

export function canDig(g: Garden, id: string): DigResult {
  if (g.beds.has(id)) return { ok: false, reason: 'exists' }
  if (!shovelOf(g.base.tools)) return { ok: false, reason: 'no_shovel' }
  const price = digPrice(g.beds.size)
  if (g.credits < price) return { ok: false, reason: 'no_credits' }
  return { ok: true, price, toolBroke: false }
}

/** Вскопать новую грядку: кредиты и одна копка лопаты. */
export function dig(g: Garden, id: string): DigResult & { credits?: number } {
  const check = canDig(g, id)
  if (!check.ok) return check
  const shovel = shovelOf(g.base.tools)!
  shovel.left -= 1
  const toolBroke = isBroken(shovel)
  if (toolBroke) g.base.tools = g.base.tools.filter((t) => t !== shovel)
  g.credits -= check.price
  g.beds.set(id, { crop: null, readyAt: 0 })
  return { ok: true, price: check.price, toolBroke }
}

export type PlantResult = { ok: true; readyAt: number } | { ok: false; reason: 'no_bed' | 'busy' | 'no_seed' }

export function plant(g: Garden, id: string, crop: CropId, now: number): PlantResult {
  const bed = g.beds.get(id)
  if (!bed) return { ok: false, reason: 'no_bed' }
  if (bed.crop) return { ok: false, reason: 'busy' }
  const def: CropDef = CROPS[crop]
  if (!g.storage.take({ [def.seed]: 1 })) return { ok: false, reason: 'no_seed' }
  bed.crop = crop
  bed.readyAt = now + (g.base.tutorial ? TUTORIAL_GROW_MS : def.ms)
  return { ok: true, readyAt: bed.readyAt }
}

/** Что можно посадить: первая культура, на которую есть семена. */
export function seedFor(storage: Storage): CropId | null {
  for (const id of Object.keys(CROPS) as CropId[]) if (storage.has(CROPS[id].seed, 1)) return id
  return null
}

export type BedPhase = 'empty' | 'growing' | 'ripe'

export function bedPhase(bed: Bed, now: number): BedPhase {
  return !bed.crop ? 'empty' : bed.readyAt <= now ? 'ripe' : 'growing'
}

/** Доля роста 0…1 — для вида ботвы. */
export function growth(bed: Bed, now: number, tutorial: boolean): number {
  if (!bed.crop) return 0
  const ms = tutorial ? TUTORIAL_GROW_MS : CROPS[bed.crop].ms
  return Math.max(0, Math.min(1, 1 - (bed.readyAt - now) / ms))
}

export type HarvestResult = { ok: true; gained: Yield } | { ok: false; reason: 'no_bed' | 'not_ripe' }

/** Собрать созревшее: урожай на склад, грядка снова вскопана и пуста. */
export function harvest(g: Garden, id: string, now: number): HarvestResult {
  const bed = g.beds.get(id)
  if (!bed) return { ok: false, reason: 'no_bed' }
  if (!bed.crop || bed.readyAt > now) return { ok: false, reason: 'not_ripe' }
  const gained: Yield = { ...CROPS[bed.crop].yield }
  g.storage.addAll(gained)
  bed.crop = null
  bed.readyAt = 0
  return { ok: true, gained }
}

/** Переносить и продавать можно только пустую грядку. */
export function canMoveBed(bed: Bed): boolean {
  return bed.crop === null
}

export type SellResult = { ok: true; credits: number } | { ok: false; reason: 'no_bed' | 'busy' }

export function sellBed(g: Garden, id: string): SellResult {
  const bed = g.beds.get(id)
  if (!bed) return { ok: false, reason: 'no_bed' }
  if (bed.crop) return { ok: false, reason: 'busy' }
  const credits = sellPrice(g.beds.size)
  g.beds.delete(id)
  g.credits += credits
  return { ok: true, credits }
}
