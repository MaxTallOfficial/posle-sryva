import { NODES, TOOLS, type HandNodeDef, type HitNodeDef, type NodeDef, type NodeId, type ToolId, type Yield } from './data.ts'
import { entries, type Storage } from './storage.ts'

const EPS = 1e-9

/** Случайное число в [0, 1). Передаётся снаружи, чтобы тесты были повторяемыми. */
export type Rng = () => number

export interface Tool {
  def: ToolId
  /** Сколько ударов осталось. */
  left: number
}

export function makeTool(def: ToolId): Tool {
  return { def, left: TOOLS[def].durability }
}

export function isBroken(tool: Tool): boolean {
  return tool.left <= 0
}

/** Состояние точки добычи в мире. */
export interface Node {
  def: NodeId
  /** Для ударных точек — остаток прочности; для ручных — оставшиеся порции. */
  left: number
  /** Ручной сбор: накопленные секунды текущей порции. */
  progress: number
  /** Уже выдано с точки — чтобы итог совпал с таблицей без дробей. */
  given: Yield
}

function def(id: NodeId): NodeDef {
  return NODES[id]
}

export function makeNode(id: NodeId): Node {
  const d = def(id)
  return { def: id, left: d.mode === 'hit' ? d.hp : d.units, progress: 0, given: {} }
}

export function isDepleted(node: Node): boolean {
  return node.left <= 0
}

export type HitResult =
  | { ok: false; reason: 'wrong_mode' | 'wrong_tool' | 'broken_tool' | 'depleted' }
  | {
      ok: true
      gained: Yield
      depleted: boolean
      toolBroke: boolean
      /** Новая точка на месте истощённой (пень после дерева). */
      leaves?: Node
    }

/**
 * Удар инструментом: снимает с точки прочность, равную силе (не больше остатка),
 * выдаёт ресурс пропорционально снятой прочности, снимает 1 с инструмента.
 * Выход считается от суммарно снятой прочности с округлением вниз,
 * поэтому дробные остатки копятся, а с целой точки выходит ровно табличный выход.
 */
export function hit(node: Node, tool: Tool, storage: Storage): HitResult {
  const d = def(node.def)
  if (d.mode !== 'hit') return { ok: false, reason: 'wrong_mode' }
  if (isDepleted(node)) return { ok: false, reason: 'depleted' }
  if (isBroken(tool)) return { ok: false, reason: 'broken_tool' }
  const t = TOOLS[tool.def]
  if (t.kind !== d.tool) return { ok: false, reason: 'wrong_tool' }

  const hd: HitNodeDef = d
  node.left = Math.max(0, node.left - t.power)
  const removed = hd.hp - node.left
  const gained: Yield = {}
  for (const [id, total] of entries(hd.yield)) {
    const due = Math.floor((total * removed) / hd.hp)
    const n = due - (node.given[id] ?? 0)
    if (n > 0) {
      gained[id] = n
      node.given[id] = due
    }
  }
  storage.addAll(gained)

  tool.left -= 1
  const depleted = isDepleted(node)
  return {
    ok: true,
    gained,
    depleted,
    toolBroke: isBroken(tool),
    leaves: depleted && hd.leaves ? makeNode(hd.leaves as NodeId) : undefined,
  }
}

export interface HandResult {
  gained: Yield
  /** Сколько порций собрано за этот шаг. */
  units: number
  depleted: boolean
  /** Неизрасходованное время (точка кончилась раньше). */
  leftover: number
}

/**
 * Ручной сбор: копит время; за каждую полную порцию выдаёт её выход.
 * Инструмент не нужен и не изнашивается. rng нужен только для семян с куста.
 */
export function gatherByHand(node: Node, seconds: number, storage: Storage, rng: Rng): HandResult {
  const d = def(node.def)
  if (d.mode !== 'hand') throw new Error(`Точку ${node.def} руками не собрать`)
  if (!(seconds >= 0)) throw new RangeError(`Время должно быть неотрицательным: ${seconds}`)
  const hd: HandNodeDef = d
  const gained: Yield = {}
  let units = 0
  let time = seconds
  // EPS — чтобы кадры по 0,1 с ровно складывались в 1,2 с, несмотря на ошибки плавающей точки
  while (!isDepleted(node) && node.progress + time >= hd.seconds - EPS) {
    time = Math.max(0, time - (hd.seconds - node.progress))
    node.progress = 0
    node.left -= 1
    units += 1
    addTo(gained, hd.yield)
    if (hd.seedChance !== undefined && rng() < hd.seedChance) {
      // семена на 1–2 посадки картофеля или моркови
      const n = 1 + Math.floor(rng() * 2)
      addTo(gained, rng() < 0.5 ? { seed_potato: n } : { seed_carrot: n })
    }
  }
  if (!isDepleted(node)) {
    node.progress += time
    time = 0
  }
  storage.addAll(gained)
  return { gained, units, depleted: isDepleted(node), leftover: time }
}

/**
 * Какой инструмент взять для точки: подходящий по виду и целый;
 * из них сильнее, при равной силе — более изношенный (раздел 2.2).
 */
export function pickTool(node: Node, tools: readonly Tool[]): Tool | undefined {
  const d = def(node.def)
  if (d.mode !== 'hit') return undefined
  let best: Tool | undefined
  for (const t of tools) {
    if (isBroken(t) || TOOLS[t.def].kind !== d.tool) continue
    if (!best) {
      best = t
      continue
    }
    const p = TOOLS[t.def].power
    const bp = TOOLS[best.def].power
    if (p > bp || (p === bp && t.left < best.left)) best = t
  }
  return best
}

function addTo(acc: Yield, y: Yield): void {
  for (const [id, n] of entries(y)) acc[id] = (acc[id] ?? 0) + n
}
