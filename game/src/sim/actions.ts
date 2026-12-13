import { JUNK_HALF } from './junkyard.ts'
import { carriedFood, eatHome, tickHome } from './homeFood.ts'
import { HACK_SEC, RELAY_FOES } from './relay.ts'
import { LOOT_SPOTS, POCKETS, endSortie, pocketLimit, search, spendCarried, startSortie, openBox, takeBody, takeLoot, putLoot, type SpotLoot } from './loot.ts'
// Действия игрока над убежищем (ТЗ 9.5). Игра применяет действие сразу и отправляет его на сервер,
// сервер применяет то же действие этим же кодом и сверяет итог: так добычу, износ и таймеры считает сервер,
// а не присланное сохранение. Здесь нет ни часов, ни Math.random: время — в действии, случай — из shelter.rng.
import { advance, build, collect, endTutorial, enqueue, type BuildResult, type EnqueueResult } from './craft.ts'
import { BUILDINGS, RECIPES, type BuildingId, type RecipeId } from './craftData.ts'
import { NODES, TOOLS, type NodeId, type ResourceId, type ToolId, type Yield } from './data.ts'
import { gatherByHand, hit, makeTool, pickTool, type HandResult, type HitResult, type Rng, type Tool } from './gather.ts'
import { CROPS, dig, harvest, plant, sellBed, canMoveBed, type CropId } from './beds.ts'
import {
  hearRadio, receiveBuilder, openCache, openToolbox, recordCraft, recordGather, repairGate, sortieStub, syncTutorial, takeRustyAxe,
  type Found, type Step,
} from './tutorial.ts'
import { mapPoint } from './map.ts'
import { buy, sell, MAX_TRADE, type TradeResult } from './trade.ts'
import { RESOURCES } from './data.ts'
import { NEIGHBORS, PLOTS, type NeighborId, type PlotId } from './content.ts'
import { AMMO, type FightReport } from './fight.ts'
import { applyFightWear, settleRepair, startRepair, useRepairKit, type KitResult, type RepairResult, type RepairTarget } from './wear.ts'
import { holdings, isLocked, markSeen, noteArrivals, sellTool, setLocked, type SellToolResult } from './stock.ts'
import { COLOR_ZONES, DYES, isColor, removePreset, renamePreset, setColor, unlockDye, type LookResult, type PresetKind } from './look.ts'
import { LADDER, TASKS, addDeed, claimTask, claimWeek, refreshTasks, type ClaimResult as TaskClaim } from './tasks.ts'
import { claimCalendar, type CalendarResult } from './calendar.ts'
import { stashPut, stashTake, type StashResult } from './stash.ts'
import { applyOutfit, applySet, sellGear, type SellGearResult, saveSet, dismantle, equip, type DismantleResult, saveOutfit, settleGear, GEAR_SLOTS, unequip, type OutfitResult, type GearSlot, type WearResult } from './wardrobe.ts'
import { digClad, type CladResult } from './visits.ts'
import { WORKERS, assemble, takeAssembled, postWorker, postJunk, chargeWorker, collectWorker, scrapWorker, buySlot, type WorkerResult, type WorkerRole, type Cell, settleMasters, tendBeds, spendMaster } from './workers.ts'
import { isOpenAt, openPlot, spotAt, type OpenPlotResult } from './plots.ts'
import { cleanName, makeShelter, parseShelter, serializeShelter, touchNode, type Shelter } from './save.ts'

/** Сколько клеток от центра может стоять вещь: участок 96 × 80 м по 1 м с запасом. */
const MAX_CELL = 80

export type Action =
  /** удар инструментом по точке; инструмент выбирается так же, как в игре (pickTool) */
  | { t: 'hit'; id: string; def: NodeId; dev?: ToolId[] }
  /** ручной сбор: сколько секунд герой собирал */
  | { t: 'hand'; id: string; def: NodeId; sec: number }
  | { t: 'enqueue'; recipe: RecipeId; count: number }
  | { t: 'collect'; building: BuildingId }
  /** построить, починить или улучшить; place — место новой постройки */
  | { t: 'build'; building: BuildingId; place?: Spot }
  /** переставить вещь на сетке */
  | { t: 'place'; id: string; place: Spot }
  | { t: 'dig'; id: string; place: Spot }
  | { t: 'plant'; id: string; crop: CropId }
  | { t: 'harvest'; id: string }
  | { t: 'assemble'; role: WorkerRole }
  | { t: 'assembled' }
  | { t: 'post_worker'; id: string; place: Cell }
  | { t: 'charge_worker'; id: string }
  | { t: 'collect_worker'; id: string }
  | { t: 'scrap_worker'; id: string }
  | { t: 'buy_slot' }
  | { t: 'sell'; id: string }
  /** продать снаряжение из гардероба торговцу */
  | { t: 'sell_gear'; item: string }
  | { t: 'sell_tool'; tool: number }
  | { t: 'lock'; item: string; on: boolean }
  | { t: 'seen'; items: string[] }
  | { t: 'player_name'; name: string }
  | { t: 'calendar_claim' }
  | { t: 'repair'; target: RepairTarget }
  | ({ t: 'fight_end' } & FightReport)
  | { t: 'fight_start' }
  /** прошло sec секунд в своём убежище с игрой на экране */
  | { t: 'home_tick'; sec: number }
  /** «Поесть» дома */
  | { t: 'home_eat'; item?: ResourceId }
  /** мирная поездка на зачищенную Свалку; заканчивается тем же fight_end */
  | { t: 'visit_start' }
  | { t: 'post_junk'; id: string; x: number; z: number }
  | { t: 'loot'; spot: number }
  | { t: 'loot_body' }
  /** окно контейнера: открыть (spot −1 — тело) и взять вещь или всё */
  | { t: 'open_box'; spot: number }
  | { t: 'take_loot'; spot: number; item?: ResourceId; n?: number }
  | { t: 'put_loot'; spot: number; item: ResourceId; n: number }
  | { t: 'set_pockets'; items: (string | null)[] }
  | { t: 'task_claim'; tpl: string }
  | { t: 'week_claim'; step: number; prev?: boolean }
  /** wear — износ, набранный в бою к этому мигу (ремнабор в вылазке) */
  | { t: 'repair_kit'; slot: GearSlot; wear?: { weapon1: number; weapon2: number; armor: number } }
  | { t: 'stash_put'; item: string; n: number }
  | { t: 'stash_take'; item: string; n: number }
  /** торговый терминал: купить у торговца, продать со склада */
  | { t: 'buy'; item: ResourceId; count: number }
  | { t: 'trade_sell'; item: ResourceId; count: number }
  /** открыть участок (ТЗ 3.7) */
  | { t: 'open_plot'; id: PlotId }
  | { t: 'find'; what: 'toolbox' | 'axe_rusty' | 'cache' | 'radio' | 'sortie' | 'gate' | 'builder' }
  /** клад во дворе соседа (sim/visits.ts) */
  | { t: 'clad'; nb: NeighborId; clad: string }
  /** быстрый слот боя: положить вещь или очистить (item = null) */
  /** гардероб: надеть вещь (slot не указан — подходящий свободный), снять, образы */
  | { t: 'equip'; item: ResourceId; slot?: GearSlot }
  | { t: 'unequip'; slot: GearSlot }
  | { t: 'dismantle'; item: ResourceId }
  | { t: 'outfit_save'; n: number }
  | { t: 'outfit_apply'; n: number }
  | { t: 'set_save'; n: number }
  | { t: 'set_apply'; n: number }
  | { t: 'dye_unlock'; item: string }
  | { t: 'color'; item: string; zone: number; color: string | null }
  | { t: 'armor_show'; on: boolean }
  | { t: 'preset_name'; kind: PresetKind; n: number; name: string }
  | { t: 'preset_remove'; kind: PresetKind; n: number }
  /** пройти выполненные шаги обучения */
  | { t: 'sync' }
  /** кнопки отладки; сервер принимает только в режиме разработки */
  | { t: 'dev'; what: 'end_tutorial' | 'rich' | 'reset' }

export interface Spot {
  i: number
  j: number
  rot: number
}

/** Действие с моментом серверного времени, когда оно сделано. */
export interface Stamped {
  at: number
  a: Action
}

export type ActResult =
  | ({ t: 'hit'; tool: Tool | null } & (HitResult | { ok: false; reason: 'no_tool' }))
  | ({ t: 'hand'; ok: true } & HandResult)
  | ({ t: 'enqueue' } & EnqueueResult)
  | { t: 'collect'; ok: true; taken: Partial<Record<RecipeId, number>> }
  | ({ t: 'build' } & BuildResult)
  | { t: 'place'; ok: boolean }
  | { t: 'dig'; ok: boolean; reason?: string; price?: number; toolBroke?: boolean }
  | { t: 'plant'; ok: boolean }
  | { t: 'harvest'; ok: boolean; gained: Yield }
  | ({ t: 'assemble' } & WorkerResult)
  | ({ t: 'assembled' } & WorkerResult)
  | ({ t: 'post_worker' } & WorkerResult)
  | ({ t: 'charge_worker' } & WorkerResult & { taken?: Yield })
  | { t: 'collect_worker'; ok: true; taken: Yield }
  | ({ t: 'scrap_worker' } & WorkerResult)
  | ({ t: 'buy_slot' } & WorkerResult)
  | { t: 'sell'; ok: boolean; credits: number }
  | ({ t: 'sell_gear' } & SellGearResult)
  | ({ t: 'sell_tool' } & SellToolResult)
  | { t: 'lock' }
  | { t: 'seen' }
  | { t: 'player_name' }
  | ({ t: 'calendar_claim' } & CalendarResult)
  | ({ t: 'repair' } & RepairResult)
  | { t: 'fight_end'; items: Yield; peace?: boolean }
  | { t: 'visit_start'; ok: boolean }
  | ({ t: 'post_junk' } & WorkerResult)
  | { t: 'home_tick' }
  | { t: 'home_eat'; item: ResourceId | null }
  | { t: 'fight_start' }
  | ({ t: 'loot' } & SpotLoot)
  | { t: 'open_box'; items: Yield }
  | ({ t: 'take_loot'; left: Yield } & SpotLoot)
  | { t: 'put_loot'; items: Yield; left: Yield }
  | { t: 'set_pockets' }
  | ({ t: 'task_claim' } & TaskClaim)
  | ({ t: 'week_claim' } & TaskClaim)
  | ({ t: 'repair_kit' } & KitResult)
  | ({ t: 'stash_put' } & StashResult)
  | ({ t: 'stash_take' } & StashResult)
  | ({ t: 'buy' } & TradeResult)
  | ({ t: 'trade_sell' } & TradeResult)
  | ({ t: 'open_plot' } & OpenPlotResult)
  | ({ t: 'find' } & Found)
  | ({ t: 'clad' } & CladResult)
  | ({ t: 'equip' } & WearResult)
  | ({ t: 'unequip' } & WearResult)
  | ({ t: 'dismantle' } & DismantleResult)
  | ({ t: 'outfit_save' } & OutfitResult)
  | ({ t: 'outfit_apply' } & OutfitResult)
  | ({ t: 'set_save' } & OutfitResult)
  | ({ t: 'set_apply' } & OutfitResult)
  | ({ t: 'dye_unlock' } & LookResult)
  | ({ t: 'color' } & LookResult)
  | { t: 'armor_show' }
  | ({ t: 'preset_name' } & LookResult)
  | ({ t: 'preset_remove' } & LookResult)
  | { t: 'sync'; ok: true; steps: Step[] }
  | { t: 'dev'; ok: boolean }
  /** действие не прошло проверку формы: так бывает только у подделки или у старой версии игры */
  | { t: 'bad'; ok: false; reason: string }

export interface ActOptions {
  /** принимать ли действия отладки (dev) */
  dev?: boolean
}

/** Случайное число из состояния убежища: у игры и сервера одно и то же зерно — одни и те же находки. */
export function shelterRng(s: Shelter): Rng {
  return () => {
    // mulberry32
    let t = (s.rng = (s.rng + 0x6d2b79f5) >>> 0)
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

const has = <T extends object>(table: T, v: unknown): v is keyof T => typeof v === 'string' && Object.hasOwn(table, v)
const isId = (v: unknown): v is string => typeof v === 'string' && v.length > 0 && v.length <= 48 && /^[\w.:\-]+$/.test(v)
const isSpot = (v: unknown): v is Spot => {
  const p = v as Spot
  return typeof v === 'object' && v !== null && [p.i, p.j].every((x) => Number.isSafeInteger(x) && Math.abs(x) <= MAX_CELL)
    && Number.isInteger(p.rot) && p.rot >= 0 && p.rot <= 3
}

const count = (n: unknown): boolean => Number.isInteger(n) && (n as number) >= 0 && (n as number) <= 10_000
/** износ из боя: по двум оружейным слотам и общий по броне */
const isWear = (v: unknown): boolean => {
  const w = v as Record<string, unknown> | null
  return !!w && typeof w === 'object' && count(w.weapon1) && count(w.weapon2) && count(w.armor)
}

/** Проверка формы действия, пришедшего по сети. null — годится. */
export function badAction(a: unknown): string | null {
  if (typeof a !== 'object' || a === null) return 'не объект'
  const x = a as Record<string, unknown>
  switch (x.t) {
    case 'hit':
      if (x.dev !== undefined && !(Array.isArray(x.dev) && x.dev.length <= 8 && x.dev.every((d) => has(TOOLS, d)))) return 'инструменты'
      return isId(x.id) && has(NODES, x.def) ? null : 'точка'
    case 'hand':
      return isId(x.id) && has(NODES, x.def) && typeof x.sec === 'number' && x.sec >= 0 && x.sec <= 60 ? null : 'сбор'
    case 'enqueue':
      return has(RECIPES, x.recipe) && Number.isSafeInteger(x.count) && (x.count as number) >= 1 && (x.count as number) <= 100 ? null : 'очередь'
    case 'collect':
      return has(BUILDINGS, x.building) ? null : 'постройка'
    case 'build':
      return has(BUILDINGS, x.building) && (x.place === undefined || isSpot(x.place)) ? null : 'стройка'
    case 'place':
    case 'dig':
      return isId(x.id) && isSpot(x.place) ? null : 'место'
    case 'assemble':
      return has(WORKERS, x.role) ? null : 'роль'
    case 'assembled':
    case 'buy_slot':
      return null
    case 'post_worker':
      return isId(x.id) && isSpot(x.place) ? null : 'место'
    case 'post_junk':
      return isId(x.id) && [x.x, x.z].every((n) => typeof n === 'number' && Math.abs(n) <= JUNK_HALF) ? null : 'место'
    case 'charge_worker':
    case 'collect_worker':
    case 'scrap_worker':
      return isId(x.id) ? null : 'работник'
    case 'plant':
      return isId(x.id) && has(CROPS, x.crop) ? null : 'посадка'
    case 'harvest':
    case 'sell':
      return isId(x.id) ? null : 'грядка'
    case 'buy':
    case 'trade_sell':
      return has(RESOURCES, x.item) && Number.isSafeInteger(x.count) && (x.count as number) >= 1 && (x.count as number) <= MAX_TRADE ? null : 'торговля'
    case 'open_plot':
      return has(PLOTS, x.id) ? null : 'участок'
    case 'find':
      return ['toolbox', 'axe_rusty', 'cache', 'radio', 'sortie', 'gate', 'builder'].includes(x.what as string) ? null : 'находка'
    case 'clad':
      return has(NEIGHBORS, x.nb) && isId(x.clad) ? null : 'клад'
    case 'equip':
      return has(RESOURCES, x.item) && (x.slot === undefined || (GEAR_SLOTS as readonly string[]).includes(x.slot as string)) ? null : 'снаряжение'
    case 'dismantle':
    case 'sell_gear':
      return has(RESOURCES, x.item) ? null : 'снаряжение'
    case 'calendar_claim':
      return null
    case 'dye_unlock':
      return has(DYES, x.item) ? null : 'краситель'
    case 'color':
      return has(RESOURCES, x.item) && Number.isInteger(x.zone) && (x.zone as number) >= 0 && (x.zone as number) < COLOR_ZONES && (x.color === null || (typeof x.color === 'string' && isColor(x.color))) ? null : 'цвет'
    case 'armor_show':
      return typeof x.on === 'boolean' ? null : 'броня'
    case 'preset_name':
    case 'preset_remove':
      return (x.kind === 'sets' || x.kind === 'outfits') && Number.isInteger(x.n) && (x.n as number) >= 0 && (x.n as number) < 5 && (x.t === 'preset_remove' || (typeof x.name === 'string' && x.name.length <= 60)) ? null : 'комплект'
    case 'sell_tool':
      return Number.isInteger(x.tool) && (x.tool as number) >= 0 ? null : 'инструмент'
    case 'lock':
      return (has(RESOURCES, x.item) || has(TOOLS, x.item)) && typeof x.on === 'boolean' ? null : 'замок'
    case 'player_name':
      return typeof x.name === 'string' && x.name.length <= 64 ? null : 'имя'
    case 'seen':
      return Array.isArray(x.items) && x.items.length <= 500 && x.items.every((id) => typeof id === 'string') ? null : 'новое'
    case 'fight_start':
    case 'visit_start':
    case 'loot_body':
      return null
    case 'home_eat':
      return x.item === undefined || has(RESOURCES, x.item) ? null : 'еда'
    case 'home_tick':
      return typeof x.sec === 'number' && x.sec > 0 && x.sec <= 60 ? null : 'время'
    case 'task_claim':
      return has(TASKS, x.tpl) ? null : 'задание'
    case 'week_claim':
      return Number.isInteger(x.step) && (x.step as number) >= 0 && (x.step as number) < LADDER.length && (x.prev === undefined || typeof x.prev === 'boolean') ? null : 'неделя'
    case 'set_pockets':
      return Array.isArray(x.items) && x.items.length === POCKETS && x.items.every((id) => id === null || (typeof id === 'string' && pocketLimit(id) > 0)) ? null : 'карманы'
    case 'loot':
      return Number.isInteger(x.spot) && (x.spot as number) >= 0 && (x.spot as number) < LOOT_SPOTS.length ? null : 'обыск'
    case 'open_box':
    case 'take_loot':
    case 'put_loot':
      if (!Number.isInteger(x.spot) || (x.spot as number) < -1 || (x.spot as number) >= LOOT_SPOTS.length) return 'обыск'
      if ((x.t === 'put_loot' || x.n !== undefined) && !(Number.isInteger(x.n) && (x.n as number) > 0)) return 'обыск'
      if (x.t === 'put_loot' && x.item === undefined) return 'обыск'
      return x.item === undefined || (typeof x.item === 'string' && Object.hasOwn(RESOURCES, x.item)) ? null : 'обыск'
    case 'fight_end': {
      if (!isWear(x.wear) || typeof x.dead !== 'boolean') return 'бой'
      const used = x.used as Record<string, unknown> | null
      const ok = !!used && typeof used === 'object' && Object.entries(used).every(([id, n]) => (id === AMMO || (Object.hasOwn(RESOURCES, id) && !!RESOURCES[id as ResourceId].use)) && count(n))
      return ok && [x.quit, x.took].every((v) => v === undefined || typeof v === 'boolean') ? null : 'бой'
    }
    case 'repair': {
      const g = x.target as Record<string, unknown> | null
      const ok = !!g && typeof g === 'object' && ((GEAR_SLOTS as readonly string[]).includes(g.slot as string) || has(RESOURCES, g.item) || (Number.isInteger(g.tool) && (g.tool as number) >= 0))
      return ok ? null : 'ремонт'
    }
    case 'repair_kit':
      return (GEAR_SLOTS as readonly string[]).includes(x.slot as string) && (x.wear === undefined || isWear(x.wear)) ? null : 'слот'
    case 'stash_put':
    case 'stash_take':
      return has(RESOURCES, x.item) && Number.isInteger(x.n) && (x.n as number) > 0 ? null : 'ящик'
    case 'unequip':
      return (GEAR_SLOTS as readonly string[]).includes(x.slot as string) ? null : 'слот'
    case 'outfit_save':
    case 'outfit_apply':
    case 'set_save':
    case 'set_apply':
      return Number.isInteger(x.n) && (x.n as number) >= 0 && (x.n as number) < 8 ? null : 'образ'
    case 'sync':
      return null
    case 'dev':
      return ['end_tutorial', 'rich', 'reset'].includes(x.what as string) ? null : 'отладка'
    default:
      return 'неизвестное действие'
  }
}

/** Что можно переставлять по сетке (кроме грядок и построек — у них свои проверки). */
const MOVABLE = new Set(['workbench', 'toolbox'])

/**
 * Применить действие к убежищу в момент now. Меняет s на месте; при отказе состояние не меняется
 * (кроме касания точки — нетронутая точка заводится целой, это ничего не меняет в игре).
 */
export function act(s: Shelter, a: Action, now: number, opts: ActOptions = {}): ActResult {
  settleRepair(s, now)
  refreshTasks(s, now)
  tendBeds(s, now) // огородник работал, пока игрок занимался другим
  const before = holdings(s)
  const r = actInner(s, a, now, opts)
  countDeeds(s, a, r, before)
  refreshTasks(s, now) // обучение могло закончиться этим действием
  noteArrivals(s, before, now)
  // снаряжение со склада — в гардероб, если он уже построен (сделано на станке, куплено, найдено)
  settleGear(s)
  settleMasters(s) // собрали, построили мастерскую или освободилось место
  return r
}

/** Что сделано этим действием — в поручения и дела недели (считается по тому, что реально прибавилось). */
function countDeeds(s: Shelter, a: Action, r: ActResult, before: Map<string, number>): void {
  if (r.t === 'bad') return
  const after = holdings(s)
  const gain = (id: string): number => Math.max(0, (after.get(id) ?? 0) - (before.get(id) ?? 0))
  const gainOf = (re: RegExp): number => [...after.keys()].filter((id) => re.test(id)).reduce((n, id) => n + gain(id), 0)
  const sum = (y: object | undefined): number => Object.values(y ?? {}).reduce((n: number, v) => n + (v as number), 0)
  if (r.t === 'hit' || r.t === 'hand') {
    if (r.t === 'hit' && r.ok && r.depleted && a.t === 'hit' && /^(birch|pine)/.test(a.def)) addDeed(s, 'chop', 1)
    addDeed(s, 'stone', gain('res_stone'))
  } else if (r.t === 'harvest' && r.ok) {
    addDeed(s, 'harvest', 1)
  } else if (r.t === 'collect' && a.t === 'collect') {
    const n = sum(r.taken)
    addDeed(s, 'craft', n)
    if (a.building === 'workbench') addDeed(s, 'bench', n)
    if (a.building === 'kitchen') addDeed(s, 'cook', gainOf(/^food_/))
    if (a.building === 'smelter') addDeed(s, 'smelt', gain('res_iron'))
    addDeed(s, 'battery', gain('bat_lead'))
  } else if (a.t === 'fight_end' && r.t === 'fight_end') {
    if (!a.quit && !r.peace) addDeed(s, 'sortie', 1)
    addDeed(s, 'scrap', sum(Object.fromEntries(Object.entries(r.items).filter(([id]) => id.startsWith('res_scrap')))))
    addDeed(s, 'mower', Math.min(FOES_MAX + (a.took ? RELAY_FOES : 0), Math.max(0, Math.floor(a.kills ?? 0))))
  } else if (r.t === 'collect_worker' || r.t === 'charge_worker') {
    const taken: Partial<Record<string, number>> = (r as { taken?: object }).taken ?? {}
    addDeed(s, 'workers', sum(taken))
    // добытое работниками тоже «срубить» и «добыть камень»: запас на карте конечен
    addDeed(s, 'chop', Math.floor((taken.res_logs ?? 0) / LOGS_PER_TREE))
    addDeed(s, 'stone', taken.res_stone ?? 0)
  }
}

/** сколько брёвен считается одним срубленным деревом (берёза) */
const LOGS_PER_TREE = 20

/** косилок на локации: больше за вылазку не победить */
const FOES_MAX = 3

function actInner(s: Shelter, a: Action, now: number, opts: ActOptions): ActResult {
  const bad = badAction(a)
  if (bad) return { t: 'bad', ok: false, reason: bad }
  advance(s.base, now)
  const spot = 'place' in a ? a.place : undefined
  if (spot && !isOpenAt(s, spotAt(spot))) return { t: 'bad', ok: false, reason: 'место на закрытом участке' }
  const rng = shelterRng(s)
  switch (a.t) {
    case 'hit': {
      const p = mapPoint(a.id)
      if (!p) return { t: 'bad', ok: false, reason: 'точки нет на карте' }
      if (!isOpenAt(s, p.at)) return { t: 'bad', ok: false, reason: 'участок закрыт' }
      // пень живёт под номером дерева: вид точки — из состояния, если её уже трогали
      if ((s.nodes.get(a.id)?.def ?? p.def) !== a.def) return { t: 'bad', ok: false, reason: 'точка другого вида' }
      const node = touchNode(s, a.id, p.def)
      const dev = opts.dev && a.dev ? a.dev.map((d) => makeTool(d)) : []
      const tool = pickTool(node, [...s.base.tools, ...dev]) ?? null
      if (!tool) return { t: 'hit', tool: null, ok: false, reason: 'no_tool' }
      const r = hit(node, tool, s.storage)
      if (r.ok) {
        if (r.depleted) {
          recordGather(s, node.def)
          if (r.leaves) s.nodes.set(a.id, r.leaves)
        }
      }
      return { t: 'hit', tool, ...r }
    }
    case 'hand': {
      const p = mapPoint(a.id)
      if (!p) return { t: 'bad', ok: false, reason: 'точки нет на карте' }
      if (!isOpenAt(s, p.at)) return { t: 'bad', ok: false, reason: 'участок закрыт' }
      if ((s.nodes.get(a.id)?.def ?? p.def) !== a.def || NODES[a.def].mode !== 'hand') return { t: 'bad', ok: false, reason: 'точка не ручная' }
      const node = touchNode(s, a.id, p.def)
      const r = gatherByHand(node, a.sec, s.storage, rng)
      if (r.depleted && r.units) recordGather(s, node.def)
      return { t: 'hand', ok: true, ...r }
    }
    case 'enqueue':
    {
      const r = enqueue(s.base, s.storage, a.recipe, a.count, now)
      const def = RECIPES[a.recipe]
      if (r.ok) spendMaster(s, def.building, a.count * def.ms)
      return { t: 'enqueue', ...r }
    }
    case 'assemble':
      return { t: a.t, ...assemble(s, a.role, now) }
    case 'assembled':
      return { t: a.t, ...takeAssembled(s, now) }
    case 'post_worker':
      return { t: a.t, ...postWorker(s, a.id, a.place, now, rng) }
    case 'charge_worker':
      return { t: a.t, ...chargeWorker(s, a.id, now, rng) }
    case 'collect_worker':
      return { t: a.t, ok: true, taken: collectWorker(s, a.id, now, rng) }
    case 'scrap_worker':
      return { t: a.t, ...scrapWorker(s, a.id, now, rng) }
    case 'buy_slot':
      return { t: a.t, ...buySlot(s) }
    case 'collect': {
      const taken = collect(s.base, s.storage, a.building, now)
      recordCraft(s, taken)
      return { t: 'collect', ok: true, taken }
    }
    case 'build': {
      const r = build(s.base, s.storage, a.building, now)
      if (r.ok && a.place) s.places.set('st.' + a.building, { ...a.place })
      return { t: 'build', ...r }
    }
    case 'place': {
      const id = a.id
      const ok = MOVABLE.has(id)
        || (id.startsWith('st.') && has(BUILDINGS, id.slice(3)) && !!s.base.buildings[id.slice(3) as BuildingId])
        || (id.startsWith('bed.') && !!s.beds.get(id.slice(4)) && canMoveBed(s.beds.get(id.slice(4))!))
      if (ok) s.places.set(id, { ...a.place })
      return { t: 'place', ok }
    }
    case 'dig': {
      const r = dig(s, a.id)
      if (!r.ok) return { t: 'dig', ok: false, reason: r.reason }
      s.places.set('bed.' + a.id, { ...a.place })
      s.progress.dug++
      return { t: 'dig', ok: true, price: r.price, toolBroke: r.toolBroke }
    }
    case 'plant': {
      const r = plant(s, a.id, a.crop, now)
      if (r.ok) s.progress.planted++
      return { t: 'plant', ok: r.ok }
    }
    case 'harvest': {
      const r = harvest(s, a.id, now)
      if (!r.ok) return { t: 'harvest', ok: false, gained: {} }
      s.progress.harvested++
      return { t: 'harvest', ok: true, gained: r.gained }
    }
    case 'sell': {
      const r = sellBed(s, a.id)
      if (!r.ok) return { t: 'sell', ok: false, credits: 0 }
      s.places.delete('bed.' + a.id)
      return { t: 'sell', ok: true, credits: r.credits }
    }
    case 'buy':
      return { t: 'buy', ...buy(s, a.item, a.count) }
    case 'trade_sell':
      return { t: 'trade_sell', ...(isLocked(s, a.item) ? { ok: false as const, reason: 'locked' as const } : sell(s, a.item, a.count, now)) }
    case 'open_plot':
      return { t: 'open_plot', ...openPlot(s, a.id) }
    case 'find': {
      const r = a.what === 'toolbox' ? openToolbox(s, rng)
        : a.what === 'axe_rusty' ? takeRustyAxe(s)
        : a.what === 'cache' ? openCache(s)
        : a.what === 'radio' ? hearRadio(s)
        : a.what === 'sortie' ? sortieStub(s)
        : a.what === 'builder' ? receiveBuilder(s)
        : repairGate(s)
      return { t: 'find', ...r }
    }
    case 'clad':
      return { t: 'clad', ...digClad(s, a.nb, a.clad, now, rng) }
    case 'equip':
      return { t: 'equip', ...equip(s, a.item, a.slot) }
    case 'sell_gear':
      return { t: 'sell_gear', ...(isLocked(s, a.item) ? { ok: false as const, reason: 'locked' as const } : sellGear(s, a.item)) }
    case 'sell_tool':
      return { t: 'sell_tool', ...sellTool(s, a.tool) }
    case 'lock':
      setLocked(s, a.item, a.on)
      return { t: 'lock' }
    case 'player_name':
      s.name = cleanName(a.name)
      return { t: 'player_name' }
    case 'seen':
      markSeen(s, a.items)
      return { t: 'seen' }
    case 'calendar_claim':
      return { t: 'calendar_claim', ...claimCalendar(s, now) }
    case 'repair':
      return { t: 'repair', ...startRepair(s, a.target, now) }
    case 'fight_start':
      startSortie(s, now)
      return { t: 'fight_start' }
    case 'visit_start':
      if (!s.cleared.junkyard) return { t: 'visit_start', ok: false }
      startSortie(s, now, true)
      return { t: 'visit_start', ok: true }
    case 'post_junk':
      return { t: a.t, ...postJunk(s, a.id, a.x, a.z, now, rng) }
    case 'loot':
      return { t: 'loot', ...search(s, a.spot, now, shelterRng(s)) }
    case 'open_box':
      return { t: a.t, items: openBox(s, a.spot, now, shelterRng(s)) }
    case 'take_loot':
      return { t: a.t, ...takeLoot(s, a.spot, a.item, a.n) }
    case 'put_loot':
      return { t: a.t, ...putLoot(s, a.spot, a.item, a.n) }
    case 'task_claim':
      return { t: 'task_claim', ...claimTask(s, a.tpl, now) }
    case 'week_claim':
      return { t: 'week_claim', ...claimWeek(s, a.step, !!a.prev) }
    case 'set_pockets':
      s.pockets = a.items.slice()
      return { t: 'set_pockets' }
    case 'loot_body':
      return { t: 'loot', ...takeBody(s) }
    case 'home_tick':
      tickHome(s, a.sec)
      return { t: 'home_tick' }
    case 'home_eat':
      return { t: 'home_eat', item: eatHome(s, a.item) }
    case 'fight_end': {
      // сначала расход из карманов, потом остаток — на тело или на склад
      for (const [id, n] of Object.entries(a.used)) {
        const has = s.sortie?.pockets ? s.sortie.pockets[id as ResourceId] ?? 0 : s.storage.count(id as ResourceId)
        const take = Math.min(n, has)
        if (take > 0) spendCarried(s, id as ResourceId, take)
      }
      const run = s.sortie
      // взлом и волны короче HACK_SEC не бывают; победил и потом погиб — локация всё равно взята
      if (a.took && run && !run.peace && now - run.at >= HACK_SEC * 1000) s.cleared.junkyard ??= now
      const items = endSortie(s, a.dead ? 'dead' : a.quit ? 'quit' : 'exit')
      applyFightWear(s, a.wear, a.dead)
      if (a.dead) s.food = 50
      else if (typeof a.food === 'number') s.food = carriedFood(a.food)
      return { t: 'fight_end', items, ...(run?.peace ? { peace: true } : {}) }
    }
    case 'repair_kit':
      if (a.wear) applyFightWear(s, a.wear, false)
      return { t: 'repair_kit', ...useRepairKit(s, a.slot) }
    case 'stash_put':
      return { t: 'stash_put', ...stashPut(s, a.item, a.n) }
    case 'stash_take':
      return { t: 'stash_take', ...stashTake(s, a.item, a.n) }
    case 'dismantle':
      return { t: 'dismantle', ...dismantle(s, a.item) }
    case 'unequip':
      return { t: 'unequip', ...unequip(s, a.slot) }
    case 'outfit_save':
      return { t: 'outfit_save', ...saveOutfit(s, a.n) }
    case 'outfit_apply':
      return { t: 'outfit_apply', ...applyOutfit(s, a.n) }
    case 'set_save':
      return { t: 'set_save', ...saveSet(s, a.n) }
    case 'set_apply':
      return { t: 'set_apply', ...applySet(s, a.n) }
    case 'dye_unlock':
      return { t: 'dye_unlock', ...unlockDye(s, a.item) }
    case 'color':
      return { t: 'color', ...setColor(s, a.item, a.zone, a.color) }
    case 'armor_show':
      s.wardrobe.hideArmor = !a.on
      return { t: 'armor_show' }
    case 'preset_name':
      return { t: 'preset_name', ...renamePreset(s, a.kind, a.n, a.name) }
    case 'preset_remove':
      return { t: 'preset_remove', ...removePreset(s, a.kind, a.n) }
    case 'sync':
      return { t: 'sync', ok: true, steps: syncTutorial(s, now) }
    case 'dev': {
      if (!opts.dev) return { t: 'dev', ok: false }
      if (a.what === 'end_tutorial') endTutorial(s.base, now)
      else if (a.what === 'rich') {
        s.storage.addAll({
          res_logs: 100, res_planks: 100, res_sticks: 20, res_wire: 20, res_stone: 100, res_blocks: 50, res_iron: 50,
          res_scrap_iron: 60, res_scrap_copper: 30, res_scrap_lead: 15, res_copper: 20, res_flax: 15, res_cloth: 5,
        } satisfies Partial<Record<ResourceId, number>>)
      } else Object.assign(s, makeShelter(s.rng))
      return { t: 'dev', ok: true }
    }
  }
}

/**
 * Отпечаток состояния на момент at: очереди и стройка досчитаны до at, поэтому игра и сервер,
 * досчитавшие их в разное время, получают одно и то же. FNV-1a, 32 бита — сверка, не защита.
 */
export function stateHash(s: Shelter, at: number): string {
  const r = parseShelter(serializeShelter(s), at)
  const x = r.ok ? r.shelter : s
  // время прихода — только для сортировки: сервер прижимает часы игры к своим, в отпечаток оно не входит
  const text = serializeShelter({ ...x, got: Object.fromEntries(Object.entries(x.got).map(([id, g]) => [id, { n: g.n, at: 0 }])) })
  let h = 0x811c9dc5
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i)
    h = Math.imul(h, 0x01000193)
  }
  return (h >>> 0).toString(16).padStart(8, '0')
}

/** насколько старым сервер принимает действие (офлайн, обрыв связи): дальше — подмена времени */
export const MAX_LAG = 3600_000

/** Время действия на сервере: не раньше предыдущего, не позже настоящего и не старше MAX_LAG. */
export const actionTime = (at: unknown, last: number, now: number): number =>
  Math.min(now, Math.max(last, now - MAX_LAG, typeof at === 'number' && Number.isFinite(at) ? at : now))
