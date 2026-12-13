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

export type Material = 'wood' | 'stone' | 'metal' | 'earth' | 'debris'

/** Удар звучит от материала цели (design/Звук, «Повторяющиеся действия»). */
export const NODE_MATERIAL: Record<string, Material> = Object.fromEntries(Object.entries({
  wood: ['birch_young', 'birch', 'pine', 'stump', 'fallen_trunk', 'ruin_beams', 'thicket'],
  stone: ['stone_pile', 'boulder_small', 'boulder', 'concrete_block', 'ruin_bricks'],
  metal: ['tin_pile', 'old_machinery', 'car_body', 'truck_cab', 'mower_frame', 'battery_stack', 'cable_reel', 'ruin_roof_sheets'],
  debris: ['branch_pile', 'deadwood', 'bush', 'fence_section', 'pallet_stack'],
}).flatMap(([m, ids]) => ids.map((id) => [id, m as Material])))

/** Звук развалившейся точки: у земли и мусора своего нет — деревянный. */
export function nodeBreak(node: string): 'node_break_wood' | 'node_break_stone' | 'node_break_metal' {
  const m = NODE_MATERIAL[node]
  return m === 'stone' || m === 'metal' ? `node_break_${m}` : 'node_break_wood'
}
