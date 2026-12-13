// Правила звука без движка (ТЗ этапа 2, раздел 6): громкость шин, тишина в фоне, кто кого вытесняет.
// Движок Babylon — в audio.ts, события и файлы — content/core/sounds.json.
export type Bus = 'master' | 'music' | 'sfx' | 'voice'
export interface SoundPrefs { vol: number; music: number; sfx: number; voice: number; bg: boolean }

export const VOICES = { touch: 24, desktop: 32 }

/** квадрат ползунка — так громкость на слух идёт ровнее */
export const busGain = (p: SoundPrefs, bus: Bus): number => ((bus === 'master' ? p.vol : p[bus]) / 100) ** 2

export const silent = (p: SoundPrefs, hidden: boolean): boolean => hidden && !p.bg

export interface Voice { id: string; prio: number; at: number }

/** Пустить ли новый звук и кого ради него заглушить: сначала предел события, потом общий — по важности и давности. */
export function admit<V extends Voice>(active: readonly V[], next: Voice, limit: number, max: number): { play: boolean; stop?: V } {
  const same = active.filter((v) => v.id === next.id)
  if (same.length >= max) return { play: true, stop: oldest(same) }
  if (active.length < limit) return { play: true }
  const low = Math.min(...active.map((v) => v.prio))
  return low > next.prio ? { play: false } : { play: true, stop: oldest(active.filter((v) => v.prio === low)) }
}

const oldest = <V extends Voice>(list: V[]): V => list.reduce((a, b) => (b.at < a.at ? b : a))

/** Кусок из набора: случайный, но не тот же, что прошлый. */
export function pickVariant(n: number, last: number, random: () => number = Math.random): number {
  if (n < 2) return 0
  if (last < 0 || last >= n) return Math.floor(random() * n)
  const i = Math.floor(random() * (n - 1))
  return i < last ? i : i + 1
}

/** Высота ±5 %, громкость ±2 дБ (design/Звук, «Повторяющиеся действия»). */
export function jitter(random: () => number = Math.random): { rate: number; db: number } {
  return { rate: 1 + (random() * 2 - 1) * 0.05, db: (random() * 2 - 1) * 2 }
}

/** Касание стопы: h — высота щиколотки над стойкой, м. Два порога — чтобы дрожь у земли не стучала. */
export function footStep(down: boolean, h: number): { down: boolean; hit: boolean } {
  if (down) return { down: h < 0.07, hit: false }
  return h < 0.03 ? { down: true, hit: true } : { down: false, hit: false }
}

export type Material = 'wood' | 'stone' | 'metal' | 'earth' | 'debris' | 'brush' | 'pebbles' | 'board'

/** Удар звучит от материала цели (ТЗ звуков, 2.4). */
export const NODE_MATERIAL: Record<string, Material> = Object.fromEntries(Object.entries({
  wood: ['birch_young', 'birch', 'pine', 'stump', 'fallen_trunk'],
  stone: ['boulder_small', 'boulder', 'concrete_block', 'ruin_bricks'],
  metal: ['tin_pile', 'old_machinery', 'car_body', 'truck_cab', 'mower_frame', 'battery_stack', 'cable_reel', 'ruin_roof_sheets'],
  debris: ['ruin_beams'],
  brush: ['thicket', 'branch_pile', 'deadwood', 'bush'],
  pebbles: ['stone_pile'],
  board: ['fence_section', 'pallet_stack'],
}).flatMap(([m, ids]) => ids.map((id) => [id, m as Material])))

/** Удар по точке добычи; доску не бьют, а отрывают. */
export function hitSound(node: string): SoundName {
  const m = NODE_MATERIAL[node]!
  return m === 'board' ? 'pry_board' : `hit_${m}`
}

/** Звук развалившейся точки; null — своего нет, звучит обычный удар (дерево падает — tree_fall). */
export function nodeBreak(node: string): 'node_break_wood' | 'node_break_stone' | 'node_break_metal' | null {
  if (node === 'stump' || node === 'fallen_trunk' || node === 'ruin_beams') return 'node_break_wood'
  const m = NODE_MATERIAL[node]
  return m === 'stone' || m === 'metal' ? `node_break_${m}` : null
}

export type SoundName = keyof typeof import('../content/core/sounds.json')

/** Петли станка по уровню: какую крутить и какие заглушить (после улучшения старая молчит). */
export function stationLoop(building: string, level: number, ids: object): { play: SoundName | null; stop: SoundName[] } {
  const base = `loop_${building === 'assembly_rig' ? 'rig' : building}`
  const all = [base, `${base}_2`].filter((id) => Object.hasOwn(ids, id)) as SoundName[]
  const want = level >= 2 && Object.hasOwn(ids, `${base}_2`) ? `${base}_2` : base
  return { play: all.find((id) => id === want) ?? null, stop: all.filter((id) => id !== want) }
}

/** Попадание по машине: пули — по металлу, датчик — стекло; крит ложится поверх чуть позже. */
export function strikeSounds(kind: 'melee' | 'gun', r: { broke?: string; part?: string; crit?: boolean }): { now: SoundName[]; late: SoundName | null } {
  const now: SoundName[] = [r.part === 'sensor' ? 'hit_glass' : kind === 'gun' ? 'bullet_metal' : 'hit_light']
  if (r.broke) now.push('part_break')
  return { now, late: r.crit ? 'hit_crit' : null }
}

interface FoeState { mode: string; hp: number }

/** Что сыграть на перемене у косилки между двумя кадрами. */
export function foeSounds(was: FoeState | null, now: FoeState): SoundName[] {
  if (!was || was.hp <= 0) return []
  if (now.hp <= 0) return ['mower_off']
  const out: SoundName[] = now.hp < was.hp ? ['mower_hurt'] : []
  if (now.mode === was.mode) return out
  if ((was.mode === 'idle' || was.mode === 'return') && (now.mode === 'chase' || now.mode === 'windup')) out.push('mower_notice')
  if (now.mode === 'windup') out.push('mower_windup')
  if (now.mode === 'rush') out.push('mower_rush')
  if (was.mode === 'windup' && now.mode === 'pause') out.push('mower_attack')
  return out
}

/** Моторы: петля одна на всех, поэтому — есть ли рядом хоть одна стоящая и хоть одна едущая. */
export function foeLoops(foes: (FoeState & { dist: number })[], hear = 20): { idle: boolean; move: boolean } {
  const near = foes.filter((f) => f.hp > 0 && f.dist < hear)
  return {
    idle: near.some((f) => f.mode === 'idle' || f.mode === 'pause'),
    move: near.some((f) => f.mode === 'chase' || f.mode === 'return' || f.mode === 'rush'),
  }
}

export interface Place { where: 'home' | 'sortie'; night: boolean }

/** Фон и музыка по месту и времени суток. Вылазка — Свалка; ночных записей для неё в очереди 1 нет. */
export function placeSounds(p: Place): { amb: SoundName; mus: SoundName } {
  if (p.where === 'sortie') return { amb: 'amb_junkyard', mus: 'mus_sortie' }
  const t = p.night ? 'night' : 'day'
  return { amb: `amb_home_${t}`, mus: `mus_home_${t}` }
}

/** Секунды перехода: смена дня и ночи на месте — минута, переезд — быстро. */
export const placeFade = (was: Place | null, now: Place): number => (was && was.where === now.where && was.night !== now.night ? 60 : 2)

/** Случайные звуки места. */
export function spotSounds(p: Place): SoundName[] {
  if (p.where === 'sortie') return ['spot_crow', 'spot_scrap_settle']
  return p.night ? [] : ['spot_bird']
}

/** Еда, состав, аптечка (долгая, с take) или бинт. */
export function useSound(u: { food?: number; buff?: string; take?: number }): SoundName {
  if (u.food) return 'eat'
  if (u.buff) return 'drink'
  return u.take ? 'heal_kit' : 'heal'
}

/** Железная броня: в отличие от тканевой замедляет. */
export const isMetal = (g: { armor?: number; speed?: number } | undefined): boolean => (g?.armor ?? 0) > 0 && (g?.speed ?? 0) < 0

/** Открывание и копание в месте обыска (kind — из LOOT_SPOTS; без него — свой рюкзак на теле). */
export function searchSounds(kind?: string): { open: SoundName | null; rummage: SoundName | null } {
  switch (kind) {
    case 'mower': return { open: 'search_wreck', rummage: null }
    case 'toolbox': return { open: 'open_toolbox', rummage: 'search_rummage_hard' }
    case 'panel': return { open: 'open_fusebox', rummage: 'search_rummage_hard' }
    case 'household': return { open: 'open_boxes', rummage: 'search_rummage_soft' }
    case 'cargo': return { open: 'open_container', rummage: 'search_rummage_hard' }
    default: return { open: null, rummage: 'search_rummage_soft' }
  }
}

/** Что знать о вещи, чтобы озвучить действие: тир находки и чем звучит надевание (null — не одежда). */
export interface ItemInfo { tier(item: string): number; wear(item: string): 'metal' | 'cloth' | null }

/** Отказ этих действий — это нажатая кнопка: «нельзя». */
const DENY = new Set(['enqueue', 'build', 'dig', 'plant', 'assemble', 'assembled', 'post_worker', 'post_junk', 'charge_worker', 'buy_slot', 'buy', 'trade_sell', 'sell_gear', 'sell_tool', 'repair', 'equip'])
const some = (y: object | undefined): boolean => !!y && Object.keys(y).length > 0

/** Звук сделанного действия игрока: так звучат и кнопки окон, не трогая сами окна. */
export function actSounds(a: { t: string; item?: string; what?: string }, r: { t: string; ok?: boolean; taken?: object; items?: object; full?: boolean; item?: string | null }, info: ItemInfo): SoundName[] {
  if (r.t === 'bad') return []
  if (r.ok === false) return DENY.has(a.t) ? ['ui_deny'] : []
  switch (a.t) {
    case 'home_eat': return r.item ? ['eat'] : []
    case 'enqueue': return ['craft_start']
    case 'build': case 'place': return ['build_place']
    case 'sell': return ['build_demolish']
    case 'sell_gear': case 'sell_tool': case 'trade_sell': return ['ui_sell']
    case 'task_claim': case 'week_claim': case 'calendar_claim': return ['ui_claim']
    case 'collect': return some(r.taken) ? ['storage_in'] : []
    case 'collect_worker': return some(r.taken) ? ['worker_done'] : []
    case 'charge_worker': return some(r.taken) ? ['battery_insert', 'storage_in'] : ['battery_insert']
    case 'post_worker': case 'post_junk': return ['worker_trip']
    case 'assembled': return ['sting_worker_built']
    case 'plant': return ['plant']
    case 'repair_kit': return ['repair_kit']
    case 'equip': {
      const w = info.wear(a.item!)
      return w ? [`equip_${w}`] : []
    }
    case 'outfit_apply': case 'set_apply': return ['equip_cloth']
    case 'find': return a.what === 'toolbox' ? ['open_toolbox'] : a.what === 'axe_rusty' ? ['pickup'] : []
    case 'clad': return ['pickup']
    case 'loot': case 'loot_body': {
      const found = Object.keys(r.items ?? {})
      const tier = Math.min(2, Math.max(0, ...found.map((id) => info.tier(id)))) as 0 | 1 | 2
      const out: SoundName[] = found.length ? [`loot_reveal_t${tier}`] : r.full ? [] : ['search_empty']
      if (r.full) out.push('bag_full')
      return out
    }
    case 'put_loot': return ['item_drop']
    case 'take_loot': return r.full ? ['bag_full'] : a.item === undefined ? ['loot_take_all'] : ['pickup']
    default: return []
  }
}
