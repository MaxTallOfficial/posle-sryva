// Добыча вылазки (Лут.md, 5–6; Вылазки и бой.md, 9–10): найденное лежит в рюкзаке до возвращения;
// смерть оставляет его на теле. Числа — из таблиц Лута; чего в игре ещё нет (платы, масло, кредиты), пропущено.
import type { Shelter } from './save.ts'
import { bagSize } from './look.ts'
import type { ResourceId, Yield } from './data.ts'
import { gearStats } from './gear.ts'
import { HEAL_ITEM, AMMO } from './fight.ts'
import { KIT_ID } from './wear.ts'
import { RESOURCES } from './content.ts'

type Row = [weight: number, items: ResourceId[], min: number, max: number]

const SCRAP: ResourceId[] = ['res_scrap_iron', 'res_scrap_copper', 'res_scrap_lead']
const PARTS: ResourceId[] = ['part_frame_1', 'part_drive_1', 'part_control_1']

const TABLES = {
  /** остов бытовой машины: одна находка быстрым обыском */
  mower: {
    finds: [1, 1], core: 0.1, lead: 1.5,
    rows: [[50, SCRAP, 2, 4], [10, ['res_wire'], 2, 4], [5, ['part_control_1'], 1, 1], [5, ['part_drive_1'], 1, 1]] as Row[],
  },
  toolbox: {
    finds: [1, 3], core: 0, lead: 1.5,
    rows: [[22, SCRAP, 3, 6], [15, ['res_wire'], 2, 4], [4, ['part_drive_1'], 1, 1], [8, ['kit_repair'], 1, 1], [8, ['res_iron'], 2, 4]] as Row[],
  },
  panel: {
    finds: [1, 2], core: 0.05, chip: 0.1,
    rows: [[25, ['res_wire'], 2, 5], [8, ['part_control_1'], 1, 1], [15, ['res_copper'], 2, 4]] as Row[],
  },
  household: {
    finds: [1, 2], core: 0, meds: 0.15,
    rows: [[18, ['res_cloth', 'res_flax'], 2, 4], [15, SCRAP, 2, 4], [14, ['seed_potato', 'seed_carrot'], 2, 4], [10, ['food_canned'], 1, 2], [8, ['med_bandage'], 1, 2], [5, ['ammo_scrap'], 5, 10]] as Row[],
  },
  cargo: {
    finds: [2, 4], core: 0,
    rows: [[30, ['res_planks', 'res_blocks'], 5, 10], [15, ['res_iron'], 5, 10], [4, PARTS, 1, 1], [10, ['res_cloth'], 5, 10], [10, ['seed_potato', 'seed_carrot'], 3, 6], [8, ['res_copper'], 1, 2]] as Row[],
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

/** pockets — что взято из карманов (Сценарии — правила: 4 стопки расходников) */
/** peace — мирная поездка на зачищенную Свалку: без боя и карманов */
export interface Sortie { at: number; bag: Yield; searched: number[]; pockets?: Yield; peace?: boolean }

export const POCKETS = 4

/** Сколько этой вещи влезает в один карман; 0 — в карман не кладут */
export function pocketLimit(id: string): number {
  if (!Object.hasOwn(RESOURCES, id)) return 0
  const use = RESOURCES[id as ResourceId].use
  return use || id === AMMO || id === KIT_ID ? stack(id) : 0
}

/** Что берётся с собой: выбранное в «Сборах»; ничего не выбрано — лечение, патроны, еда, ремнабор, состав. */
function fillPockets(s: Shelter): Yield {
  const pockets: Yield = {}
  const take = (id: ResourceId): boolean => {
    const n = Math.min(s.storage.count(id), pocketLimit(id))
    if (n <= 0 || !s.storage.take({ [id]: n } as Yield)) return false
    pockets[id] = (pockets[id] ?? 0) + n
    return true
  }
  const chosen = (s.pockets ?? []).filter((id): id is string => !!id)
  if (chosen.length) {
    for (const id of chosen.slice(0, POCKETS)) take(id as ResourceId)
    return pockets
  }
  const gun = [s.wardrobe.equipped.weapon1, s.wardrobe.equipped.weapon2].some((id) => id && gearStats(id)?.mag !== undefined)
  const food = Object.values(RESOURCES).filter((r) => r.use?.food).map((r) => r.id as ResourceId)
    .sort((a, b) => s.storage.count(b) - s.storage.count(a))[0]
  const order = [HEAL_ITEM.bandage, HEAL_ITEM.medkit, ...(gun ? [AMMO] : []), food, KIT_ID, 'med_tonic'] as ResourceId[]
  let used = 0
  for (const id of order) if (used < POCKETS && id && take(id)) used++
  return pockets
}

/** Расход в вылазке: из карманов; вне вылазки или в старой записи — со склада. */
export function spendCarried(s: Shelter, id: ResourceId, n: number): boolean {
  const pockets = s.sortie?.pockets
  if (!pockets) return s.storage.take({ [id]: n } as Yield)
  const has = pockets[id] ?? 0
  if (has < n) return false
  if (has === n) delete pockets[id]
  else pockets[id] = has - n
  return true
}

export const startSortie = (s: Shelter, now: number, peace = false): void => {
  // прошлую вылазку оборвали (закрыли игру) — это уход: найденное остаётся лежать там
  endSortie(s, 'quit')
  // ящики пополняются раз в 2 часа по серверным часам; на своей локации — больше не пополняются
  const slot = Math.floor(now / LOOT_REFILL)
  if (!s.cleared.junkyard && s.lootSlot !== slot) {
    s.lootSlot = slot
    s.looted = []
    s.lootLeft = {}
  }
  s.sortie = { at: now, bag: {}, searched: [], ...(peace ? { peace } : { pockets: fillPockets(s) }) }
}

const addTo = (to: Yield, items: Yield): void => {
  for (const [id, n] of Object.entries(items) as [ResourceId, number][]) to[id] = (to[id] ?? 0) + n
}

export interface SpotLoot { items: Yield; full?: boolean }

/** Кладёт в рюкзак, сколько влезет; что не влезло — в rest. */
function fit(s: Shelter, bag: Yield, found: Yield): { items: Yield; rest: Yield } {
  const items: Yield = {}
  const rest: Yield = {}
  for (const [id, n] of Object.entries(found) as [ResourceId, number][]) {
    // в начатую ячейку добирается, новая — только если есть свободная
    const has = bag[id] ?? 0
    const room = (Math.ceil(has / stack(id)) + bagSize(s) - bagUsed(bag)) * stack(id) - has
    const take = Math.min(n, Math.max(0, room))
    if (take < n) rest[id] = n - take
    if (take > 0) { items[id] = take; bag[id] = has + take }
  }
  return { items, rest }
}

const some = (y: Yield): boolean => Object.keys(y).length > 0
const spotLoot = (items: Yield, rest: Yield): SpotLoot => (some(rest) ? { items, full: true } : { items })

/** есть ли с тела что взять прямо сейчас */
export const canTakeBody = (s: Shelter): boolean => !!s.body && !!s.sortie && some(fit(s, { ...s.sortie.bag }, s.body).items)

/** Обыск места: находки в рюкзак; random — из shelter.rng, чтобы игра и сервер нашли одно и то же. */
export function search(s: Shelter, spot: number, now: number, random: () => number): SpotLoot {
  const run = s.sortie
  const kind = LOOT_SPOTS[spot]?.kind
  if (!run || !kind || now - run.at < LOOT_AFTER || run.searched.includes(spot)) return { items: {} }
  // остовы, как ящики, дают добычу снова только после пополнения
  if (s.looted.includes(spot)) return { items: {} }
  run.searched.push(spot)
  const { items, rest } = fit(s, run.bag, s.lootLeft[spot] || roll(kind, random))
  // осмотренное не наполняется заново, чем бы ни кончилась вылазка; что не влезло — ждёт на месте
  delete s.lootLeft[spot]
  if (some(rest)) s.lootLeft[spot] = rest
  else s.looted.push(spot)
  return spotLoot(items, rest)
}

/** Что лежит в месте (−1 — тело с рюкзаком): в рюкзак само ничего не переходит, берут takeLoot. */
export function openBox(s: Shelter, spot: number, now: number, random: () => number): Yield {
  const run = s.sortie
  if (!run) return {}
  if (spot < 0) return { ...s.body }
  const kind = LOOT_SPOTS[spot]?.kind
  if (!kind || now - run.at < LOOT_AFTER || s.looted.includes(spot)) return {}
  return { ...(s.lootLeft[spot] ||= roll(kind, random)) }
}

/** Взять из открытого места одну вещь (item, n штук) или всё, сколько влезет; остальное остаётся лежать. */
export function takeLoot(s: Shelter, spot: number, item?: ResourceId, n?: number): SpotLoot & { left: Yield } {
  const run = s.sortie
  const there = spot < 0 ? s.body : s.lootLeft[spot]
  if (!run || !there) return { items: {}, left: {} }
  const wanted: Yield = item === undefined ? there : there[item] ? { [item]: Math.min(n ?? there[item], there[item]) } : {}
  const { items, rest } = fit(s, run.bag, wanted)
  const left: Yield = { ...there }
  for (const [id, got] of Object.entries(items) as [ResourceId, number][]) {
    left[id] = left[id]! - got
    if (!left[id]) delete left[id]
  }
  if (spot < 0) s.body = some(left) ? left : null
  else if (some(left)) s.lootLeft[spot] = left
  else {
    delete s.lootLeft[spot]
    s.looted.push(spot)
  }
  return { ...spotLoot(items, rest), left: { ...left } }
}

/** Положить из рюкзака обратно (обмен при полном рюкзаке): только в открытое место или на тело. */
export function putLoot(s: Shelter, spot: number, item: ResourceId, n: number): { items: Yield; left: Yield } {
  const run = s.sortie
  const there = spot < 0 ? s.body ?? {} : s.lootLeft[spot] ?? (s.looted.includes(spot) ? {} : null)
  const has = run?.bag[item] ?? 0
  if (!run || !there || !has) return { items: {}, left: { ...there } }
  const moved = Math.min(n, has)
  if (moved === has) delete run.bag[item]
  else run.bag[item] = has - moved
  const left: Yield = { ...there, [item]: (there[item] ?? 0) + moved }
  if (spot < 0) s.body = left
  else {
    s.lootLeft[spot] = left
    s.looted = s.looted.filter((i) => i !== spot)
  }
  return { items: { [item]: moved }, left: { ...left } }
}

function roll(kind: keyof typeof TABLES, random: () => number): Yield {
  const table = TABLES[kind]
  const total = table.rows.reduce((a, r) => a + r[0], 0)
  const found: Yield = {}
  const [few, many] = table.finds
  const finds = few + Math.floor(random() * (many - few + 1))
  for (let i = 0; i < finds; i++) {
    let at = random() * total
    const [, items, min, max] = table.rows.find((r) => (at -= r[0]) < 0) ?? table.rows[0]
    const id = items[Math.floor(random() * items.length)]
    const n = min + Math.floor(random() * (max - min + 1))
    // свинец — только из добычи, поэтому в остовах и ящиках его кладут щедрее прочего лома
    addTo(found, { [id]: id === 'res_scrap_lead' && 'lead' in table ? Math.round(n * table.lead) : n })
  }
  if (table.core && random() < table.core) addTo(found, { core_simple: 1 })
  if ('meds' in table && random() < table.meds) addTo(found, { res_meds: 1 })
  if ('chip' in table && random() < table.chip) addTo(found, { part_chip: 1 })
  return found
}

/** Забрать свой рюкзак с тела, сколько влезет: взятое снова с героем и снова может выпасть. */
export function takeBody(s: Shelter): SpotLoot {
  if (!s.sortie || !s.body) return { items: {} }
  const { items, rest } = fit(s, s.sortie.bag, s.body)
  s.body = some(rest) ? rest : null
  return spotLoot(items, rest)
}

/** Конец вылазки. Дошёл до выхода — всё на склад; смерть — рюкзак на теле, прежний пропадает;
 *  ушёл через меню — найденное остаётся лежать там же, вместе с прежним. Отдаёт то, что легло на склад («Итоги»). */
export function endSortie(s: Shelter, how: 'exit' | 'dead' | 'quit'): Yield {
  const run = s.sortie
  if (!run) return {}
  s.sortie = null
  const pockets = run.pockets ?? {}
  if (how === 'dead') {
    // остаток карманов выпадает вместе с рюкзаком
    const body = { ...run.bag }
    addTo(body, pockets)
    s.body = some(body) ? body : null
    return {}
  }
  s.storage.addAll(pockets)
  if (how === 'quit' && some(run.bag)) {
    const body = s.body ?? {}
    addTo(body, run.bag)
    s.body = body
  }
  if (how !== 'exit') return {}
  s.storage.addAll(run.bag)
  return run.bag
}
