import type { ResourceId, Yield } from './data.ts'

/** Склад убежища: целые количества ресурсов. */
export class Storage {
  private readonly items = new Map<ResourceId, number>()

  /** Начальное содержимое — например, сохранённый snapshot(). */
  constructor(initial: Yield = {}) {
    this.addAll(initial)
  }

  count(id: ResourceId): number {
    return this.items.get(id) ?? 0
  }

  add(id: ResourceId, amount: number): void {
    checkAmount(amount)
    if (amount === 0) return
    this.items.set(id, this.count(id) + amount)
  }

  addAll(items: Yield): void {
    for (const [id, n] of entries(items)) this.add(id, n)
  }

  has(id: ResourceId, amount: number): boolean {
    checkAmount(amount)
    return this.count(id) >= amount
  }

  /** Хватает ли всего набора сразу. */
  hasAll(items: Yield): boolean {
    return entries(items).every(([id, n]) => this.has(id, n))
  }

  /** Списывает набор целиком или ничего; возвращает, получилось ли. */
  take(items: Yield): boolean {
    if (!this.hasAll(items)) return false
    for (const [id, n] of entries(items)) {
      const left = this.count(id) - n
      if (left === 0) this.items.delete(id)
      else this.items.set(id, left)
    }
    return true
  }

  snapshot(): Yield {
    return Object.fromEntries(this.items) as Yield
  }
}

function checkAmount(n: number): void {
  if (!Number.isInteger(n) || n < 0) throw new RangeError(`Количество должно быть целым и неотрицательным: ${n}`)
}

export function entries(y: Yield): [ResourceId, number][] {
  return Object.entries(y).filter(([, n]) => n !== undefined) as [ResourceId, number][]
}
