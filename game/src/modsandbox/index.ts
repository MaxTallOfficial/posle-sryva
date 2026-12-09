// Песочница для кода модов (проба этапа М5, design/Моды.md 5.1).
// Код мода исполняется в QuickJS, собранном в WebAssembly: один и тот же wasm в браузере и в Node,
// поэтому игра и сервер считают одинаково. Наружу мод видит только узкий API, состояние ходит копией (JSON).
import {
  DefaultIntrinsics, newQuickJSWASMModuleFromVariant, newVariant,
  type QuickJSContext, type QuickJSHandle, type QuickJSRuntime, type QuickJSWASMModule,
} from 'quickjs-emscripten-core'
import variant from '@jitl/quickjs-wasmfile-release-sync'
import { PRELUDE } from './prelude.ts'

export type Json = null | boolean | number | string | Json[] | { [k: string]: Json }

/** То, что мод может читать и менять. В игре собирается из убежища и после вызова переносится обратно. */
export interface ModState {
  storage: Record<string, number>
  credits: number
  marks: Record<string, number | string | boolean>
  /** своё хранилище мода, до LIMITS.dataBytes в JSON */
  data: Json
}

export type HookName = `before:${string}` | `after:${string}` | `action:${string}`

export type SandboxErrorKind = 'load' | 'throw' | 'time' | 'memory' | 'bad-result' | 'broken'
export interface SandboxError { kind: SandboxErrorKind; message: string }

export type HookResult =
  | { ok: true; called: boolean; state: ModState; cancel?: string; nums: Record<string, number> }
  | { ok: false; error: SandboxError }

export const LIMITS = {
  memoryBytes: 16 * 1024 * 1024,
  stackBytes: 256 * 1024,
  /**
   * Главный предел — по счётчику: сколько раз QuickJS спросил «прервать?» (примерно раз в 10 000 своих шагов,
   * ~5 000 оборотов простого цикла). Счётчик одинаков в браузере и на сервере, поэтому он и решает,
   * где мод «слишком долгий». 12 раз ≈ 5 мс на ноутбуке (замер — reports/Песочница модов 2026-12-09.md).
   */
  steps: 12,
  /**
   * Страховка по часам, мс. На разных машинах срабатывает по-разному (сервер под нагрузкой, первый холодный вызов),
   * поэтому взята с запасом в 4 раза к счётчику: решает счётчик, часы ловят только то, что счётчик не видит.
   */
  timeMs: 20,
  dataBytes: 16 * 1024,
  maxCount: 1_000_000_000,
}

export interface SandboxOptions {
  /** где лежит emscripten-module.wasm, если по умолчанию не найден (другая раскладка node_modules) */
  wasmUrl?: string | URL
  limits?: Partial<typeof LIMITS>
}

// Путь к wasm одной строкой для обоих мест: Vite видит `new URL(..., import.meta.url)` и кладёт файл в сборку,
// Node получает file:-адрес в game/node_modules (сервер запускает этот же файл без сборки).
const WASM_URL = new URL('../../node_modules/@jitl/quickjs-wasmfile-release-sync/dist/emscripten-module.wasm', import.meta.url)

/** Начальная память wasm, которую ждёт сборка QuickJS (INITIAL_MEMORY в emscripten-module). */
const BASE_MEMORY = 16 * 1024 * 1024
/** Запас под стек C и статические данные wasm сверх предела памяти мода. */
const RESERVE = 2 * 1024 * 1024

let compiled: Promise<WebAssembly.Module> | null = null

async function wasmBytes(url: URL): Promise<ArrayBuffer> {
  if (url.protocol === 'file:') {
    const name = 'node:fs/promises' // через переменную, чтобы Vite не тянул модуль Node в сборку для браузера
    const fs = (await import(/* @vite-ignore */ name)) as { readFile(u: URL): Promise<Uint8Array> }
    const b = await fs.readFile(url)
    return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer
  }
  const res = await fetch(url)
  if (!res.ok) throw new Error(`QuickJS wasm не загрузился: ${res.status} ${url}`)
  return res.arrayBuffer()
}

/** Скомпилировать wasm QuickJS один раз на процесс или страницу. */
export function compileQuickJS(url: string | URL = WASM_URL): Promise<WebAssembly.Module> {
  if (!compiled) {
    compiled = wasmBytes(new URL(url)).then((b) => WebAssembly.compile(b))
    compiled.catch(() => { compiled = null })
  }
  return compiled
}

/**
 * Свой экземпляр QuickJS на каждый мод: своя память wasm с жёстким потолком.
 * Предел памяти самого QuickJS (setMemoryLimit) в этой сборке считает только размер одной аллокации:
 * без malloc_usable_size он не видит, сколько занято всего (проба: 122 МБ при пределе 16).
 * Потолок памяти wasm — настоящий: malloc получает отказ, QuickJS бросает «out of memory».
 */
async function newQuickJS(memoryBytes: number, url?: string | URL): Promise<QuickJSWASMModule> {
  const wasmModule = await compileQuickJS(url)
  const page = 65536
  const initial = BASE_MEMORY / page
  const maximum = Math.max(initial, Math.ceil((memoryBytes + RESERVE) / page))
  const wasmMemory = new WebAssembly.Memory({ initial, maximum })
  return newQuickJSWASMModuleFromVariant(newVariant(variant, { wasmModule, wasmMemory }))
}

const isId = (k: string) => k.length > 0 && k.length <= 48 && /^[\w.:\-]+$/.test(k)
const isCount = (n: unknown): n is number => Number.isSafeInteger(n) && (n as number) >= 0 && (n as number) <= LIMITS.maxCount

/** Проверить состояние, которое вернул мод. Возвращает текст ошибки или null. */
export function badState(st: unknown, dataBytes = LIMITS.dataBytes): string | null {
  if (typeof st !== 'object' || st === null) return 'нет состояния'
  const s = st as ModState
  if (typeof s.storage !== 'object' || s.storage === null || Array.isArray(s.storage)) return 'склад — не объект'
  for (const [k, n] of Object.entries(s.storage)) {
    if (!isId(k)) return `склад: плохой ключ «${k}»`
    if (!isCount(n)) return `склад: ${k} = ${String(n)}`
  }
  if (!isCount(s.credits)) return `кредиты = ${String(s.credits)}`
  if (typeof s.marks !== 'object' || s.marks === null || Array.isArray(s.marks)) return 'отметки — не объект'
  for (const [k, v] of Object.entries(s.marks)) {
    if (!isId(k)) return `отметки: плохой ключ «${k}»`
    if (!['number', 'string', 'boolean'].includes(typeof v)) return `отметки: ${k}`
    if (typeof v === 'number' && !Number.isFinite(v)) return `отметки: ${k} не число`
    if (typeof v === 'string' && v.length > 256) return `отметки: ${k} длиннее 256`
  }
  const data = JSON.stringify(s.data ?? null)
  if (new TextEncoder().encode(data).length > dataBytes) return `хранилище мода больше ${dataBytes} байт`
  return null
}

export class ModSandbox {
  readonly id: string
  readonly hooks: ReadonlySet<string>
  /** мод превысил память или время — дальше не вызывается (в мире помечается сломанным) */
  broken: SandboxError | null = null
  private rt: QuickJSRuntime
  private ctx: QuickJSContext
  private call: QuickJSHandle
  private limits: typeof LIMITS
  private rng: () => number = () => { throw new Error('случайность вне вызова') }
  private steps = 0
  private deadline = 0
  private stop: 'time' | null = null
  /** сколько раз QuickJS спросил «прервать?» за последний вызов */
  lastSteps = 0

  private constructor(id: string, rt: QuickJSRuntime, ctx: QuickJSContext, call: QuickJSHandle, hooks: Set<string>, limits: typeof LIMITS) {
    this.id = id
    this.rt = rt
    this.ctx = ctx
    this.call = call
    this.hooks = hooks
    this.limits = limits
  }

  /** Создать песочницу и выполнить код мода (он регистрирует крючки через `mod.on`). */
  static async create(id: string, code: string, opts: SandboxOptions = {}): Promise<ModSandbox> {
    const limits = { ...LIMITS, ...opts.limits }
    const qjs = await newQuickJS(limits.memoryBytes, opts.wasmUrl)
    const rt = qjs.newRuntime()
    rt.setMemoryLimit(limits.memoryBytes)
    rt.setMaxStackSize(limits.stackBytes)
    // без Date и Promise: время приходит в вызове, асинхронности в модах нет.
    // Без типизированных массивов: их буферы в этой сборке QuickJS обходят предел памяти (проба: 320 МБ при пределе 16).
    const ctx = rt.newContext({ intrinsics: { ...DefaultIntrinsics, Date: false, Promise: false, TypedArrays: false } })
    let box: ModSandbox | null = null
    const rngFn = ctx.newFunction('__rng', () => {
      const r = box ? box.rng() : NaN
      return ctx.newNumber(r)
    })
    ctx.setProp(ctx.global, '__rng', rngFn)
    rngFn.dispose()
    const fail = (message: string): never => {
      ctx.dispose()
      rt.dispose()
      throw Object.assign(new Error(`мод ${id}: ${message}`), { kind: 'load' })
    }
    const pre = ctx.evalCode(PRELUDE, 'prelude.js')
    if (pre.error) fail(String(ctx.dump(pre.error)))
    else pre.value.dispose()
    const call = ctx.getProp(ctx.global, '__call')
    const tmp = new ModSandbox(id, rt, ctx, call, new Set(), limits)
    box = tmp
    const loaded = tmp.guard(() => ctx.evalCode(code, `${id}.js`))
    if (!loaded.ok) {
      call.dispose()
      fail(`${loaded.error.kind}: ${loaded.error.message}`)
    }
    const names = ctx.evalCode('__hooks()')
    const list = names.error ? '' : String(ctx.dump(names.value))
    ;(names.error ?? names.value).dispose()
    const hooks = new Set(list.split('\n').filter(Boolean))
    ;(tmp as { hooks: ReadonlySet<string> }).hooks = hooks
    return tmp
  }

  /** Выполнить код в песочнице под пределами; ошибки QuickJS переводятся в понятные. */
  private guard(run: () => ReturnType<QuickJSContext['evalCode']>): { ok: true; value: string } | { ok: false; error: SandboxError } {
    this.steps = 0
    this.stop = null
    this.deadline = performance.now() + this.limits.timeMs
    this.rt.setInterruptHandler(() => {
      this.steps++
      if (this.steps > this.limits.steps) return true
      if (performance.now() > this.deadline) { this.stop = 'time'; return true }
      return false
    })
    let res
    try {
      res = run()
    } catch (e) {
      // сам wasm кончился (не должно быть при пределе памяти, но на всякий случай)
      return { ok: false, error: this.breakWith('memory', `сбой песочницы: ${(e as Error).message}`) }
    } finally {
      this.lastSteps = this.steps
      this.rt.removeInterruptHandler()
    }
    if (res.error) {
      const err = this.ctx.dump(res.error) as { name?: string; message?: string } | string
      res.error.dispose()
      const name = typeof err === 'object' && err ? err.name ?? '' : ''
      const msg = typeof err === 'object' && err ? err.message ?? String(err) : String(err)
      if (name === 'InternalError' && /interrupted/.test(msg)) {
        const why = this.stop === 'time' ? `дольше ${this.limits.timeMs} мс` : `больше ${this.limits.steps} шагов счётчика`
        return { ok: false, error: this.breakWith('time', `мод ${this.id} считал слишком долго (${why}) и прерван`) }
      }
      if (/out of memory/.test(msg) || (name === 'RangeError' && /stack/.test(msg)) || name === 'InternalError' && /stack/.test(msg)) {
        return { ok: false, error: this.breakWith('memory', `мод ${this.id} занял слишком много памяти (предел ${this.limits.memoryBytes / 1048576} МБ): ${msg}`) }
      }
      return { ok: false, error: { kind: 'throw', message: `мод ${this.id}: ${name ? name + ': ' : ''}${msg}` } }
    }
    const v = this.ctx.dump(res.value)
    res.value.dispose()
    return { ok: true, value: typeof v === 'string' ? v : JSON.stringify(v ?? null) }
  }

  private breakWith(kind: SandboxErrorKind, message: string): SandboxError {
    this.broken = { kind, message }
    return this.broken
  }

  /**
   * Вызвать крючок. `state` и `ev` уходят внутрь копией, наружу приходит новая копия — проверенная.
   * `rng` — случайность убежища (в игре `shelterRng(s)`); мод зовёт её через `api.random()`.
   * `before:*`: мод может вернуть `{ cancel: 'причина' }` или поменять числа в `ev` — они придут в `nums`.
   */
  run(hook: HookName, ev: Record<string, Json>, state: ModState, rng: () => number): HookResult {
    if (this.broken) return { ok: false, error: { kind: 'broken', message: `мод ${this.id} сломан: ${this.broken.message}` } }
    if (!this.hooks.has(hook)) return { ok: true, called: false, state, nums: {} }
    const stIn = badState(state, this.limits.dataBytes)
    if (stIn) return { ok: false, error: { kind: 'bad-result', message: `состояние на входе: ${stIn}` } }
    this.rng = rng
    const ctx = this.ctx
    const args = [ctx.newString(hook), ctx.newString(JSON.stringify(ev)), ctx.newString(JSON.stringify(state))]
    const r = this.guard(() => ctx.callFunction(this.call, ctx.undefined, ...args))
    for (const a of args) a.dispose()
    this.rng = () => { throw new Error('случайность вне вызова') }
    if (!r.ok) return r
    let out: { st?: unknown; ev?: Record<string, unknown>; cancel?: unknown }
    try {
      out = JSON.parse(r.value)
    } catch {
      return { ok: false, error: { kind: 'bad-result', message: `мод ${this.id}: ответ не JSON` } }
    }
    const bad = badState(out.st, this.limits.dataBytes)
    if (bad) return { ok: false, error: { kind: 'bad-result', message: `мод ${this.id}: ${bad}` } }
    const nums: Record<string, number> = {}
    if (hook.startsWith('before:') && out.ev) {
      for (const [k, v] of Object.entries(ev)) {
        const n = out.ev[k]
        if (typeof v === 'number' && typeof n === 'number' && Number.isFinite(n) && n !== v) nums[k] = n
      }
    }
    const res: HookResult = { ok: true, called: true, state: out.st as ModState, nums }
    if (typeof out.cancel === 'string') {
      if (!hook.startsWith('before:')) return { ok: false, error: { kind: 'bad-result', message: `мод ${this.id}: отменить можно только в before:` } }
      res.cancel = out.cancel.slice(0, 200)
    }
    return res
  }

  /** Сколько памяти занял мод, байт (по данным QuickJS). */
  memoryUsed(): number {
    const h = this.rt.computeMemoryUsage()
    const m = this.ctx.dump(h) as { memory_used_size?: number }
    h.dispose()
    return m.memory_used_size ?? 0
  }

  dispose(): void {
    this.call.dispose()
    this.ctx.dispose()
    this.rt.dispose()
  }
}
