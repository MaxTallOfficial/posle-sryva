// Гардероб (ТЗ «Гардероб», 1–3, 6): единственное место, где лежит и меняется всё, что надевают на героя —
// оружие, броня, рюкзаки, прикид. До постройки такое снаряжение лежит на складе; после — переезжает в гардероб само.
// Где что делается: settleGear после каждого действия (sim/actions.ts) и при чтении сохранения (sim/save.ts).
import { wearDrop, wearShare, wearSwap, wearTakeBest } from './wear.ts'
import { RECIPES, RESOURCES, type RecipeId, type ResourceId } from './content.ts'
import type { Shelter } from './save.ts'

/** Слоты надетого: два оружия, три брони, рюкзак и четыре слота прикида (Герой 4.1: голова, верх, низ, обувь). */
export const GEAR_SLOTS = ['weapon1', 'weapon2', 'helm', 'body', 'boots', 'pack', 'fit_head', 'fit_face', 'fit_top', 'fit_bottom', 'fit_feet', 'fit_acc'] as const
export type GearSlot = (typeof GEAR_SLOTS)[number]

export type GearKind = 'weapon' | 'helm' | 'body' | 'boots' | 'pack' | 'fit_head' | 'fit_face' | 'fit_top' | 'fit_bottom' | 'fit_feet' | 'fit_acc'

/** Прикид по ключам документа «Прикид, броня и красители» (серия cl_). Лицо и аксессуар — свои слоты (закрытый шлем перекрывает лицо — это показ, не правило). */
const FIT: Record<string, GearKind> = {
  cl_cap: 'fit_head', cl_beanie: 'fit_head', cl_bandana: 'fit_head', cl_courier_cap: 'fit_head', cl_fisher_panama: 'fit_head',
  cl_hardhat: 'fit_head', cl_ushanka: 'fit_head', cl_beret: 'fit_head',
  cl_travel_cloak: 'fit_top', cl_hoodie: 'fit_top', cl_sweater: 'fit_top', cl_work_jacket: 'fit_top', cl_raincoat: 'fit_top', cl_patch_poncho: 'fit_top',
  cl_overalls: 'fit_top', cl_electrician_overalls: 'fit_top', cl_logo_sweater: 'fit_top', cl_trucker_jacket: 'fit_top', cl_vest_work: 'fit_top',
  cl_plaid_shirt: 'fit_top', cl_wire_sweater: 'fit_top', cl_camo_jacket: 'fit_top',
  cl_scout_visor: 'fit_face', cl_respirator: 'fit_face', cl_resident_scarf: 'fit_acc', cl_drone_charm: 'fit_acc',
  cl_travel_pants: 'fit_bottom', cl_jeans: 'fit_bottom', cl_warm_pants: 'fit_bottom',
  cl_travel_boots: 'fit_feet', cl_work_boots: 'fit_feet', cl_sneakers: 'fit_feet', cl_boots_warm: 'fit_feet',
}

/** Старые ключи вещей (до 2026-12-11) → ключи документа. Сохранения читают их по этой таблице. */
export const KEY_ALIASES: Record<string, string> = {
  arm_cloth_head: 'ar_cloth_helm', arm_cloth_body: 'ar_cloth_body', arm_cloth_feet: 'ar_cloth_boots',
  arm_iron_head: 'ar_iron_helm', arm_iron_body: 'ar_iron_body', arm_iron_feet: 'ar_iron_boots', arm_ti_body: 'ar_titan_body',
  pack_cloth: 'bp_cloth', pack_dural: 'bp_dural',
  cloth_cap: 'cl_cap', cloth_cargo_pants: 'cl_travel_pants', cloth_boots: 'cl_travel_boots', cloth_cloak_hood: 'cl_travel_cloak',
  cloth_jeans: 'cl_jeans', cloth_overalls: 'cl_overalls',
  pack_ti: 'bp_titan', cloth_knit_hat: 'cl_beanie', cloth_pants: 'cl_warm_pants', cloth_tall_boots: 'cl_boots_warm', cloth_warden_visor: 'cl_scout_visor',
  cloth_work_boots: 'cl_work_boots', cloth_hoodie: 'cl_hoodie', cloth_sneakers: 'cl_sneakers', cloth_sweater: 'cl_sweater', cloth_bandana: 'cl_bandana',
  cloth_work_jacket: 'cl_work_jacket', cloth_raincoat: 'cl_raincoat', cloth_patch_poncho: 'cl_patch_poncho',
}
const ALIAS_RE = new RegExp(`"(${Object.keys(KEY_ALIASES).join('|')})"`, 'g')
/** Текст сохранения со старыми ключами вещей, переписанными на новые (ключи и значения: целые строки в кавычках). */
export const migrateKeys = (text: string): string => text.replace(ALIAS_RE, (_, k: string) => `"${KEY_ALIASES[k]}"`)

/** Вид снаряжения по ключу вещи (у вещей модов — по той же приставке после «мод:»); null — не снаряжение, лежит на складе. */
export function gearKind(id: string): GearKind | null {
  const k = id.includes(':') ? id.slice(id.indexOf(':') + 1) : id
  if (/^(wpn_|gun_)/.test(k)) return 'weapon'
  if (/^pack_skin/.test(k)) return null // чехол рюкзака по умолчанию — часть героя
  if (k === 'bp_fragment') return null // обрывок чертежа, не рюкзак
  if (/^bp_/.test(k)) return 'pack'
  const arm = /^ar_[a-z]+_(helm|body|boots)$/.exec(k)
  if (arm) return arm[1] === 'helm' ? 'helm' : arm[1] as 'body' | 'boots'
  return FIT[k] ?? null
}

/** В какие слоты вещь можно надеть. */
export function slotsFor(kind: GearKind): GearSlot[] {
  return kind === 'weapon' ? ['weapon1', 'weapon2'] : [kind]
}

export interface Wardrobe {
  /** Что лежит (не надето): вид вещи → штук. */
  items: Record<string, number>
  /** Что надето сейчас. */
  equipped: Partial<Record<GearSlot, string>>
  /** Прочность надетого, если не целое (sim/wear.ts). */
  left: Partial<Record<GearSlot, number>>
  /** Прочность изношенных копий в запасе: вид → по числу на копию. */
  worn: Record<string, number[]>
  /** Сохранённые образы прикида: только слоты fit_*. */
  outfits: (Partial<Record<GearSlot, string>> | null)[]
  /** Сохранённые комплекты снаряжения: только оружие, броня, рюкзак. Считаются отдельно от образов (решено 2026-12-11, q-022). */
  sets: (Partial<Record<GearSlot, string>> | null)[]
  /** Открытые красители, цвета зон по видам вещей, имена комплектов и образов ('sets:0'), скрыта ли броня (sim/look.ts). */
  dyes: string[]
  colors: Record<string, (string | null)[]>
  names: Record<string, string>
  hideArmor: boolean
}

export const makeWardrobe = (): Wardrobe => ({ items: {}, equipped: {}, left: {}, worn: {}, outfits: [], sets: [], dyes: [], colors: {}, names: {}, hideArmor: false })

export const isFitSlot = (slot: GearSlot): boolean => slot.startsWith('fit_')

export const wardrobeEmpty = (w: Wardrobe): boolean =>
  Object.keys(w.items).length === 0 && Object.keys(w.equipped).length === 0 && Object.keys(w.worn).length === 0 && Object.keys(w.left).length === 0 && w.outfits.length === 0 && w.sets.length === 0 &&
  w.dyes.length === 0 && Object.keys(w.colors).length === 0 && Object.keys(w.names).length === 0 && !w.hideArmor

/** Уровень гардероба: 0 — не построен. */
export const wardrobeLevel = (s: Shelter): number => s.base.buildings.wardrobe?.level ?? 0

/** Сколько образов можно хранить по уровню (ТЗ 4): 1, 3, 5; столько же комплектов — отдельно. */
export const outfitLimit = (level: number): number => [0, 1, 3, 5][Math.min(level, 3)]

/** Сколько штук вещи есть для надевания: в гардеробе, а пока его нет — на складе. */
export function haveGear(s: Shelter, id: string): number {
  return wardrobeLevel(s) > 0 ? (s.wardrobe.items[id] ?? 0) : s.storage.count(id as ResourceId)
}

export function takeGear(s: Shelter, id: string): boolean {
  if (haveGear(s, id) < 1) return false
  if (wardrobeLevel(s) > 0) {
    if (--s.wardrobe.items[id] === 0) delete s.wardrobe.items[id]
  } else s.storage.take({ [id]: 1 } as Partial<Record<ResourceId, number>>)
  return true
}

export function putGear(s: Shelter, id: string): void {
  if (wardrobeLevel(s) > 0) s.wardrobe.items[id] = (s.wardrobe.items[id] ?? 0) + 1
  else s.storage.add(id as ResourceId, 1)
}

/** Склад → гардероб: всё снаряжение со склада переезжает, когда гардероб построен. Идемпотентно. */
export function settleGear(s: Shelter): void {
  if (wardrobeLevel(s) < 1) return
  for (const [id, n] of Object.entries(s.storage.snapshot())) {
    if (!n || gearKind(id) === null) continue
    s.storage.take({ [id]: n } as Partial<Record<ResourceId, number>>)
    s.wardrobe.items[id] = (s.wardrobe.items[id] ?? 0) + n
  }
}

export type WearResult = { ok: true } | { ok: false; reason: 'not_gear' | 'bad_slot' | 'none' | 'no_wardrobe' }

/** Надеть вещь. slot не указан — первый подходящий свободный, иначе первый подходящий. Прежняя вещь уходит назад. */
export function equip(s: Shelter, id: string, slot?: GearSlot): WearResult {
  if (!Object.hasOwn(RESOURCES, id)) return { ok: false, reason: 'not_gear' }
  const kind = gearKind(id)
  if (kind === null) return { ok: false, reason: 'not_gear' }
  const fits = slotsFor(kind)
  if (slot !== undefined && !fits.includes(slot)) return { ok: false, reason: 'bad_slot' }
  const to = slot ?? fits.find((x) => !s.wardrobe.equipped[x]) ?? fits[0]
  if (haveGear(s, id) < 1) return { ok: false, reason: 'none' }
  const left = wearTakeBest(s, id)
  takeGear(s, id)
  const prev = s.wardrobe.equipped[to]
  wearSwap(s, to, prev, left)
  if (prev) putGear(s, prev)
  s.wardrobe.equipped[to] = id
  return { ok: true }
}

export function unequip(s: Shelter, slot: GearSlot): WearResult {
  const prev = s.wardrobe.equipped[slot]
  if (!prev) return { ok: false, reason: 'none' }
  wearSwap(s, slot, prev, undefined)
  delete s.wardrobe.equipped[slot]
  putGear(s, prev)
  return { ok: true }
}

export type OutfitResult =
  | { ok: true; missing: string[] }
  | { ok: false; reason: 'no_wardrobe' | 'bad_index' | 'empty' }

type Kind = 'outfits' | 'sets'

function saveTo(s: Shelter, kind: Kind, n: number): OutfitResult {
  const level = wardrobeLevel(s)
  if (level < 1) return { ok: false, reason: 'no_wardrobe' }
  if (!Number.isInteger(n) || n < 0 || n >= outfitLimit(level)) return { ok: false, reason: 'bad_index' }
  const want = kind === 'outfits'
  const o: Partial<Record<GearSlot, string>> = {}
  for (const slot of GEAR_SLOTS) {
    const id = s.wardrobe.equipped[slot]
    if (id && isFitSlot(slot) === want) o[slot] = id
  }
  const list = s.wardrobe[kind]
  list[n] = o
  for (let i = 0; i < n; i++) list[i] ??= null
  return { ok: true, missing: [] }
}

function applyFrom(s: Shelter, kind: Kind, n: number): OutfitResult {
  if (wardrobeLevel(s) < 1) return { ok: false, reason: 'no_wardrobe' }
  const o = s.wardrobe[kind][n]
  if (o === undefined) return { ok: false, reason: 'bad_index' }
  if (o === null) return { ok: false, reason: 'empty' }
  const missing: string[] = []
  for (const slot of GEAR_SLOTS) {
    const want = o[slot]
    if (!want || s.wardrobe.equipped[slot] === want) continue
    if (!equip(s, want, slot).ok) missing.push(want)
  }
  return { ok: true, missing }
}

/** Запомнить надетый прикид (слоты fit_*) в образ n (с нуля). Занятое место заменяют тем же номером. */
export const saveOutfit = (s: Shelter, n: number): OutfitResult => saveTo(s, 'outfits', n)
/** Надеть образ: чего нет — в missing, слот не трогаем. */
export const applyOutfit = (s: Shelter, n: number): OutfitResult => applyFrom(s, 'outfits', n)
/** Запомнить надетое снаряжение (оружие, броня, рюкзак) в комплект n. */
export const saveSet = (s: Shelter, n: number): OutfitResult => saveTo(s, 'sets', n)
export const applySet = (s: Shelter, n: number): OutfitResult => applyFrom(s, 'sets', n)

export type DismantleResult = { ok: true; items: Partial<Record<ResourceId, number>> } | { ok: false; reason: 'not_gear' | 'none' | 'no_recipe' | 'unique' }

/** Что не возвращается при разборе: доработки (mod_*) и ядра (core_*). */
const NOT_BACK = /^(mod_|core_)/

/** Разбор снаряжения (решено 2026-12-11): половина каждого материала рецепта вниз, но не меньше 1; доработки и ядро пропадают. Возврат — на склад. */
export function dismantle(s: Shelter, id: string): DismantleResult {
  if (!Object.hasOwn(RESOURCES, id) || gearKind(id) === null) return { ok: false, reason: 'not_gear' }
  if (RESOURCES[id as ResourceId].unique) return { ok: false, reason: 'unique' }
  const r = Object.hasOwn(RECIPES, id) ? RECIPES[id as RecipeId] : undefined
  if (!r) return { ok: false, reason: 'no_recipe' }
  if (!takeGear(s, id)) return { ok: false, reason: 'none' }
  wearDrop(s, id)
  const items: Partial<Record<ResourceId, number>> = {}
  for (const [res, n] of Object.entries(r.cost)) {
    if (NOT_BACK.test(res) || !n) continue
    items[res as ResourceId] = Math.max(1, Math.floor(n / 2))
  }
  s.storage.addAll(items)
  return { ok: true, items }
}

export type SellGearResult = { ok: true; credits: number } | { ok: false; reason: 'not_gear' | 'none' | 'no_recipe' | 'has_core' | 'unique' | 'locked' }

/** Цена продажи снаряжения (q-028): половина суммы цен материалов рецепта с учётом износа, не меньше 1 и всегда ниже покупки; с ядром или доработкой — не продаётся. */
export function gearSellPrice(id: string, wear = 1): number | null {
  if (!Object.hasOwn(RESOURCES, id) || gearKind(id) === null) return null
  const r = Object.hasOwn(RECIPES, id) ? RECIPES[id as RecipeId] : undefined
  if (!r) return null
  let sum = 0
  for (const [res, n] of Object.entries(r.cost)) {
    if (NOT_BACK.test(res)) return null
    sum += (RESOURCES[res as ResourceId]?.sell ?? 0) * (n ?? 0)
  }
  return Math.max(1, Math.floor((sum / 2) * wear))
}

/** Продать вещь из гардероба (не надетую) торговцу: кредиты сразу, цена не падает. */
export function sellGear(s: Shelter, id: string): SellGearResult {
  if (!Object.hasOwn(RESOURCES, id) || gearKind(id) === null) return { ok: false, reason: 'not_gear' }
  if (RESOURCES[id as ResourceId].unique) return { ok: false, reason: 'unique' }
  if (!Object.hasOwn(RECIPES, id)) return { ok: false, reason: 'no_recipe' }
  const price = gearSellPrice(id, wearShare(s, id))
  if (price === null) return { ok: false, reason: 'has_core' }
  if (!takeGear(s, id)) return { ok: false, reason: 'none' }
  wearDrop(s, id)
  s.credits += price
  return { ok: true, credits: price }
}
