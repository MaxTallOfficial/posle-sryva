// Добыча вылазки (Лут.md, 5–6; Вылазки и бой.md, 9–10): найденное лежит в рюкзаке до возвращения;
// смерть оставляет его на теле. Числа — из таблиц Лута; чего в игре ещё нет (платы, масло, кредиты), пропущено.
import type { Shelter } from './save.ts'
import { bagSize } from './look.ts'
import type { ResourceId, Yield } from './data.ts'

type Row = [weight: number, items: ResourceId[], min: number, max: number]

const SCRAP: ResourceId[] = ['res_scrap_iron', 'res_scrap_copper', 'res_scrap_lead']
const PARTS: ResourceId[] = ['part_frame_1', 'part_drive_1', 'part_control_1']

const TABLES = {
  /** остов бытовой машины: одна находка быстрым обыском */
  mower: {
    finds: [1, 1], core: 0.06,
    rows: [[50, SCRAP, 2, 4], [25, ['res_wire'], 2, 4], [15, ['part_control_1'], 1, 1], [10, ['part_drive_1'], 1, 1]] as Row[],
  },
  toolbox: {
    finds: [1, 3], core: 0,
    rows: [[22, SCRAP, 3, 6], [15, ['res_wire'], 2, 4], [12, ['part_drive_1'], 1, 1], [8, ['kit_repair'], 1, 1], [8, ['res_iron'], 2, 4]] as Row[],
  },
  panel: {
    finds: [1, 2], core: 0.03,
    rows: [[25, ['res_wire'], 2, 5], [24, ['part_control_1'], 1, 2], [15, ['res_copper'], 2, 4]] as Row[],
  },
  household: {
    finds: [1, 2], core: 0,
    rows: [[18, ['res_cloth', 'res_flax'], 2, 4], [15, SCRAP, 2, 4], [14, ['seed_potato', 'seed_carrot'], 2, 4], [10, ['food_canned'], 1, 2], [8, ['med_bandage'], 1, 2], [5, ['ammo_scrap'], 5, 10]] as Row[],
  },
  cargo: {
    finds: [2, 4], core: 0,
    rows: [[30, ['res_planks', 'res_blocks'], 20, 40], [15, ['res_iron'], 5, 10], [10, PARTS, 1, 2], [10, ['res_cloth'], 5, 10], [10, ['seed_potato', 'seed_carrot'], 3, 6], [8, ['res_copper'], 1, 2]] as Row[],
  },
} as const

/** Что можно обыскать на Свалке техники: остовы по номерам машин, потом одноразовые ящики. */
export const LOOT_SPOTS: { kind: keyof typeof TABLES }[] = [
  { kind: 'mower' }, { kind: 'mower' }, { kind: 'mower' },
  { kind: 'toolbox' }, { kind: 'toolbox' }, { kind: 'panel' }, { kind: 'household' }, { kind: 'cargo' },
]

/** сколько помещается в ячейку рюкзака (Вылазки и бой.md, 8): лом и прочее — 20, патроны — 50 */
const stack = (id: string): number => (id === 'ammo_scrap' ? 50 : 20)
export const bagUsed = (bag: Yield): number => Object.entries(bag).reduce((a, [id, n]) => a + Math.ceil((n as number) / stack(id)), 0)

/** раньше машину не выключить: обыск в первые секунды захода не считается */
export const LOOT_AFTER = 3000
const LOOT_REFILL = 2 * 3600_000

export interface Sortie { at: number; bag: Yield; searched: number[] }

export const startSortie = (s: Shelter, now: number): void => {
  // ящики пополняются раз в 2 часа по серверным часам
  const slot = Math.floor(now / LOOT_REFILL)
  if (s.lootSlot !== slot) {
    s.lootSlot = slot
    s.looted = []
  }
  s.sortie = { at: now, bag: {}, searched: [] }
}

const addTo = (to: Yield, items: Yield): void => {
  for (const [id, n] of Object.entries(items) as [ResourceId, number][]) to[id] = (to[id] ?? 0) + n
}

export interface SpotLoot { items: Yield; full?: boolean }

/** Обыск места: находки в рюкзак; random — из shelter.rng, чтобы игра и сервер нашли одно и то же. */
export function search(s: Shelter, spot: number, now: number, random: () => number): SpotLoot {
  const run = s.sortie
  const kind = LOOT_SPOTS[spot]?.kind
  if (!run || !kind || now - run.at < LOOT_AFTER || run.searched.includes(spot)) return { items: {} }
  const crate = kind !== 'mower'
  if (crate && s.looted.includes(spot)) return { items: {} }
  run.searched.push(spot)
  const table = TABLES[kind]
  const total = table.rows.reduce((a, r) => a + r[0], 0)
  const found: Yield = {}
  const [few, many] = table.finds
  const finds = few + Math.floor(random() * (many - few + 1))
  for (let i = 0; i < finds; i++) {
    let roll = random() * total
    const [, items, min, max] = table.rows.find((r) => (roll -= r[0]) < 0) ?? table.rows[0]
    addTo(found, { [items[Math.floor(random() * items.length)]]: min + Math.floor(random() * (max - min + 1)) })
  }
  if (table.core && random() < table.core) addTo(found, { core_simple: 1 })
  const items: Yield = {}
  let full = false
  for (const [id, n] of Object.entries(found) as [ResourceId, number][]) {
    // в начатую ячейку добирается, новая — только если есть свободная
    const has = run.bag[id] ?? 0
    const room = (Math.ceil(has / stack(id)) + bagSize(s) - bagUsed(run.bag)) * stack(id) - has
    const take = Math.min(n, Math.max(0, room))
    if (take < n) full = true
    if (take > 0) { items[id] = take; run.bag[id] = has + take }
  }
  return full ? { items, full } : { items }
}

/** Забрать свой рюкзак с тела: он снова с героем и снова может выпасть. */
export function takeBody(s: Shelter): Yield {
  const body = s.body
  if (!s.sortie || !body) return {}
  s.body = null
  addTo(s.sortie.bag, body)
  return body
}

/** Конец вылазки. Дошёл до выхода — всё на склад и ящики отмечены; смерть — рюкзак на теле, прежний пропадает;
 *  ушёл через меню — найденное остаётся лежать там же. Отдаёт то, что легло на склад («Итоги»). */
export function endSortie(s: Shelter, how: 'exit' | 'dead' | 'quit'): Yield {
  const run = s.sortie
  if (!run) return {}
  s.sortie = null
  const some = Object.keys(run.bag).length > 0
  if (how !== 'exit') {
    if (some || how === 'dead') s.body = some ? run.bag : null
    return {}
  }
  s.storage.addAll(run.bag)
  s.looted = [...new Set([...s.looted, ...run.searched.filter((i) => LOOT_SPOTS[i].kind !== 'mower')])]
  return run.bag
}
