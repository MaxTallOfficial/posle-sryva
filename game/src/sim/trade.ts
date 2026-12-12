// Торговый терминал убежища (Экон 2, ТЗ убежища 2.6 и 4.2): продать всё за кредиты, купить семена и простые материалы.
// Цены — в содержимом (resources.json: buy, sell). Цена продажи падает от продаж и восстанавливается раз в сутки:
// каждые 10 проданных единиц одного товара — минус 2%, но не ниже 30% от обычной (**решено**, Экон 2).
import { RESOURCES, type ResourceId, type Yield } from './data.ts'
import type { Shelter } from './save.ts'
import { wearDrop, wearWorth } from './wear.ts'

const DAY = 86_400_000
/**
 * Цены возвращаются в 05:00 по серверу (Экон 2). **Предложение:** по Москве (UTC+3), то есть в 02:00 UTC:
 * игроки — друзья из одного часового пояса.
 */
const RESET_UTC_MS = 2 * 3_600_000
const STEP = 10
const DROP = 0.02
const FLOOR = 0.3
export const MAX_TRADE = 999

export interface Trade {
  /** номер торговых суток, к которому относятся продажи */
  day: number
  /** сколько чего продано за эти сутки */
  sold: Yield
}

export function makeTrade(): Trade {
  return { day: 0, sold: {} }
}

/** Номер торговых суток: меняется в момент, когда цены возвращаются. */
export function tradeDay(now: number): number {
  return Math.floor((now - RESET_UTC_MS) / DAY)
}

/** Когда цены вернутся, мс серверного времени. */
export function nextReset(now: number): number {
  return (tradeDay(now) + 1) * DAY + RESET_UTC_MS
}

/** Новые сутки — продажи забыты. */
function roll(s: Shelter, now: number): Trade {
  const d = tradeDay(now)
  if (s.trade.day !== d) s.trade = { day: d, sold: {} }
  return s.trade
}

/** Доля обычной цены после sold проданных за сутки. */
export function priceFactor(sold: number): number {
  return Math.max(FLOOR, 1 - DROP * Math.floor(sold / STEP))
}

/**
 * Цена одной штуки после sold проданных: целые кредиты, не меньше 1. Так всё равно, продавать по одной или пачкой.
 * У дешёвого (1 кр.) цена не падает — заметно падает у того, что дороже.
 */
function unitAt(base: number, sold: number): number {
  return Math.max(1, Math.round(base * priceFactor(sold)))
}

/** Сколько кредитов дадут за n штук сейчас (каждая единица — по цене после предыдущих). 0 — не берёт. */
export function sellQuote(s: Shelter, id: ResourceId, n: number, now: number): number {
  const base = RESOURCES[id]?.sell
  if (!base || n <= 0) return 0
  const sold = tradeDay(now) === s.trade.day ? s.trade.sold[id] ?? 0 : 0
  let sum = 0
  for (let i = 0; i < n; i++) sum += unitAt(base, sold + i)
  // изношенное берут дешевле — на долю прочности
  return Math.max(1, Math.floor((sum * wearWorth(s, id, n)) / n))
}

/** Цена одной штуки сейчас (для подписи) и упала ли она от продаж. */
export function unitPrice(s: Shelter, id: ResourceId, now: number): { price: number; dropped: boolean } {
  const base = RESOURCES[id]?.sell ?? 0
  const sold = tradeDay(now) === s.trade.day ? s.trade.sold[id] ?? 0 : 0
  const price = base ? unitAt(base, sold) : 0
  return { price, dropped: price < base }
}

/** Что продаёт торговец: ресурс и цена за штуку. */
export function wares(): { id: ResourceId; price: number }[] {
  return (Object.entries(RESOURCES) as [ResourceId, { buy?: number }][])
    .filter(([, r]) => r.buy !== undefined)
    .map(([id, r]) => ({ id, price: r.buy! }))
}

export type TradeResult =
  | { ok: true; credits: number; items: Yield }
  | { ok: false; reason: 'not_sold' | 'locked' | 'not_bought' | 'no_credits' | 'no_items' | 'count' }

/** Купить n штук: кредиты списаны, вещи на складе. */
export function buy(s: Shelter, id: ResourceId, n: number): TradeResult {
  if (!Number.isSafeInteger(n) || n < 1 || n > MAX_TRADE) return { ok: false, reason: 'count' }
  const price = RESOURCES[id]?.buy
  if (!price) return { ok: false, reason: 'not_sold' }
  const total = price * n
  if (s.credits < total) return { ok: false, reason: 'no_credits' }
  s.credits -= total
  const items: Yield = { [id]: n }
  s.storage.addAll(items)
  return { ok: true, credits: -total, items }
}

/** Продать n штук со склада: кредиты по нынешней цене, цена падает. */
export function sell(s: Shelter, id: ResourceId, n: number, now: number): TradeResult {
  if (!Number.isSafeInteger(n) || n < 1 || n > MAX_TRADE) return { ok: false, reason: 'count' }
  if (!RESOURCES[id]?.sell) return { ok: false, reason: 'not_bought' }
  if (s.storage.count(id) < n) return { ok: false, reason: 'no_items' }
  const credits = sellQuote(s, id, n, now)
  const t = roll(s, now)
  const items: Yield = { [id]: n }
  if (!s.storage.take(items)) return { ok: false, reason: 'no_items' }
  t.sold[id] = (t.sold[id] ?? 0) + n
  for (let i = 0; i < n; i++) wearDrop(s, id) // износ уходит с проданной вещью
  s.credits += credits
  return { ok: true, credits, items }
}
