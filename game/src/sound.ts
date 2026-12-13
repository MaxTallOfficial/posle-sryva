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
