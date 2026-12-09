// Общая проба песочницы: один и тот же сценарий считают тесты в Node и страница sandbox.html в браузере.
// Итог — отпечаток; если в обоих местах он одинаков, игра и сервер посчитают моды одинаково.
import { ModSandbox, type ModState, type SandboxOptions } from './index.ts'

/** Пример мода: каждый 10-й удар по берёзе даёт +1 бревно. Счётчик ударов — в своём хранилище мода. */
export const BIRCH_MOD = `
mod.on('after:hit', (ev, api) => {
  if (ev.def !== 'birch' || !ev.ok) return
  const d = api.data || { hits: 0 }
  d.hits += 1
  if (d.hits % 10 === 0) api.storage.add('res_logs', 1)
  api.data = d
})
`

/**
 * Мод для сверки: случайность из зерна, дробная математика (sin, exp, pow, sqrt), строки, сортировка, JSON.
 * В обычном JS браузера и Node Math.sin и т. п. могут отличаться в последних битах; в QuickJS это один wasm.
 */
export const MIX_MOD = `
mod.on('before:hit', (ev, api) => {
  const r = api.random()
  ev.power = Math.round(ev.power * (1 + Math.sin(r * 7) * 0.25) * 1000) / 1000
  if (r < 0.05) return { cancel: 'промах' }
})
mod.on('after:hit', (ev, api) => {
  const d = api.data || { acc: 0, log: [] }
  const r = api.random()
  d.acc = d.acc + Math.exp(r) * Math.pow(1.0001, ev.n) + Math.sqrt(ev.n + r) / 3 + Math.atan2(r, 0.5) + Math.log1p(r)
  d.log.push((r * 1e6 | 0).toString(36))
  if (d.log.length > 20) d.log = d.log.sort().slice(-10)
  if (r > 0.9) api.storage.add('res_logs', 1 + (ev.n % 3))
  if (r < 0.02 && api.storage.take('res_logs', 2)) api.credits.add(5)
  api.marks.set('last', d.log[d.log.length - 1])
  api.data = JSON.parse(JSON.stringify(d))
})
`

/** mulberry32 — тот же счёт, что shelterRng в sim/actions.ts (здесь копия, чтобы страница-проба не тянула весь sim). */
export function seeded(seed: number): () => number {
  let s = seed >>> 0
  return () => {
    let t = (s = (s + 0x6d2b79f5) >>> 0)
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/** FNV-1a, 32 бита, по строке. */
export function fnv(str: string): string {
  let h = 0x811c9dc5
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i)
    h = Math.imul(h, 0x01000193)
  }
  return (h >>> 0).toString(16).padStart(8, '0')
}

export interface ProbeResult {
  hash: string
  state: ModState
  cancels: number
  createMs: number
  callUs: number
}

/** 1000 ударов: перед каждым — before:hit, после — after:hit; состояние переносится из вызова в вызов копией. */
export async function runProbe(seed = 12345, calls = 1000, opts: SandboxOptions = {}): Promise<ProbeResult> {
  const t0 = performance.now()
  const box = await ModSandbox.create('mix', MIX_MOD, opts)
  const createMs = performance.now() - t0
  const rng = seeded(seed)
  let state: ModState = { storage: { res_logs: 3 }, credits: 0, marks: {}, data: null }
  let cancels = 0
  const trail: string[] = []
  const t1 = performance.now()
  for (let n = 0; n < calls; n++) {
    const b = box.run('before:hit', { def: 'birch', power: 10, n }, state, rng)
    if (!b.ok) throw new Error(b.error.message)
    state = b.state
    if (b.cancel) { cancels++; trail.push('c'); continue }
    trail.push(String(b.nums.power))
    const a = box.run('after:hit', { def: 'birch', ok: true, n }, state, rng)
    if (!a.ok) throw new Error(a.error.message)
    state = a.state
  }
  const callUs = ((performance.now() - t1) / (calls * 2 - cancels)) * 1000
  box.dispose()
  return { hash: fnv(JSON.stringify(state) + '|' + trail.join(',')), state, cancels, createMs, callUs }
}
