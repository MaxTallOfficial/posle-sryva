// Внешний вид и подписи гардероба (ТЗ «Гардероб», 3; «Прикид, броня и красители», 3): цвета и красители,
// «Показывать броню», имена и удаление сохранённых комплектов и образов, размер рюкзака.
import colors from '../../content/core/colors.json' with { type: 'json' }
import { RESOURCES, type ResourceId } from './content.ts'
import { packSlots } from './gear.ts'
import { gearKind } from './wardrobe.ts'
import type { Shelter } from './save.ts'

export interface Color { name: string; hex: string }
export const FREE_COLORS: Readonly<Record<string, Color>> = colors.free
/** Красители: ключ цвета = ключ вещи; открывается один раз и навсегда. */
export const DYES: Readonly<Record<string, Color>> = colors.dyes
/** Зон цвета у одежды — не больше двух. */
export const COLOR_ZONES = 2
/** Свои ячейки героя без рюкзака. */
export const BASE_BAG = 10
export const NAME_MAX = 20

export type PresetKind = 'outfits' | 'sets'
export type LookResult = { ok: true } | { ok: false; reason: 'none' | 'closed' | 'already' }

export const isColor = (id: string): boolean => Object.hasOwn(FREE_COLORS, id) || Object.hasOwn(DYES, id)
export const colorOpen = (s: Shelter, id: string): boolean => Object.hasOwn(FREE_COLORS, id) || s.wardrobe.dyes.includes(id)

/** Открыть краситель: банка со склада тратится, цвет остаётся. */
export function unlockDye(s: Shelter, id: string): LookResult {
  if (s.wardrobe.dyes.includes(id)) return { ok: false, reason: 'already' }
  if (!Object.hasOwn(DYES, id) || !Object.hasOwn(RESOURCES, id) || !s.storage.take({ [id]: 1 } as Partial<Record<ResourceId, number>>)) return { ok: false, reason: 'none' }
  s.wardrobe.dyes.push(id)
  return { ok: true }
}

/** Покрасить зону вещи прикида; color null — вернуть родной цвет. Цвет запоминается за видом вещи. */
export function setColor(s: Shelter, item: string, zone: number, color: string | null): LookResult {
  if (!gearKind(item)?.startsWith('fit_')) return { ok: false, reason: 'none' }
  if (color !== null && !colorOpen(s, color)) return { ok: false, reason: 'closed' }
  const zones = Array.from({ length: COLOR_ZONES }, (_, i) => s.wardrobe.colors[item]?.[i] ?? null)
  zones[zone] = color
  if (zones.some((c) => c !== null)) s.wardrobe.colors[item] = zones
  else delete s.wardrobe.colors[item]
  return { ok: true }
}

export const presetName = (s: Shelter, kind: PresetKind, n: number): string | null => s.wardrobe.names[`${kind}:${n}`] ?? null

/** Переименовать сохранённое; пустое имя — вернуть имя по умолчанию. */
export function renamePreset(s: Shelter, kind: PresetKind, n: number, name: string): LookResult {
  if (!s.wardrobe[kind][n]) return { ok: false, reason: 'none' }
  const text = name.trim().slice(0, NAME_MAX)
  if (text) s.wardrobe.names[`${kind}:${n}`] = text
  else delete s.wardrobe.names[`${kind}:${n}`]
  return { ok: true }
}

export function removePreset(s: Shelter, kind: PresetKind, n: number): LookResult {
  if (!s.wardrobe[kind][n]) return { ok: false, reason: 'none' }
  s.wardrobe[kind][n] = null
  delete s.wardrobe.names[`${kind}:${n}`]
  return { ok: true }
}

/** Сколько ячеек несёт герой: свои плюс надетый рюкзак. */
export function bagSize(s: Shelter): number {
  return BASE_BAG + packSlots(s)
}
