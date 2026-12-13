// Обучение: шаги 1–11 и финал со строителем, их цели, разовые находки и события. Время и случай приходят снаружи.
// Источники: «ТЗ — убежище» 1.2, 2.4; «Обучение и задания» 3.
// Предложения: шаг 7 — заглушка-переход вместо вылазки (ТЗ 10, п. 4); цена ворот свалки; находки ящика по таблице 2.4.
// Цели считаются по состоянию и по счётчикам с начала игры: сделанное раньше шага тоже засчитывается.
import { endTutorial } from './craft.ts'
import type { BuildingId, RecipeId } from './craftData.ts'
import { type NodeId, type ResourceId, type Yield } from './data.ts'
import { makeTool, type Rng } from './gather.ts'
import { cladsEverDug } from './visits.ts'
import type { Shelter } from './save.ts'

export interface Progress {
  /** Номер текущего шага в STEPS; STEPS.length — обучение пройдено. */
  step: number
  /** Разовые события: топор взят, ящик открыт, ворота починены… */
  flags: string[]
  /** Сколько точек каждого вида убрано целиком. */
  gathered: Partial<Record<NodeId, number>>
  /** Сколько вещей каждого рецепта забрано. */
  crafted: Partial<Record<RecipeId, number>>
  dug: number
  planted: number
  harvested: number
}

export function makeProgress(): Progress {
  return { step: 0, flags: [], gathered: {}, crafted: {}, dug: 0, planted: 0, harvested: 0 }
}

/**
 * Куда показать игроку: точка добычи по виду, объект сцены по имени, постройка, карточка стройки, грядки, рецепт верстака.
 * Сцена сама решает, что из этого сейчас есть в мире.
 */
export type Target =
  | { kind: 'node'; def: NodeId[] }
  | { kind: 'item'; id: string }
  | { kind: 'building'; id: BuildingId }
  | { kind: 'build'; id: BuildingId }
  | { kind: 'bed' }
  | { kind: 'recipe'; id: RecipeId }

export interface Goal {
  /** строка цели: «Берёзы», «Верстак починен» — тексты черновые */
  text: string
  need: number
  have(s: Shelter): number
  target?: Target
}

export interface Step {
  id: string
  title: string
  /** одна-две строки, что делать (Обуч 2: учить делом) */
  hint: string
  goals: Goal[]
  /** что меняется в мире, когда шаг пройден */
  done?(s: Shelter, now: number): void
}

const flag = (s: Shelter, f: string) => (s.progress.flags.includes(f) ? 1 : 0)
const got = (s: Shelter, ...ids: NodeId[]) => ids.reduce((n, id) => n + (s.progress.gathered[id] ?? 0), 0)
const made = (s: Shelter, id: RecipeId) => s.progress.crafted[id] ?? 0
const built = (s: Shelter, id: BuildingId) => (s.base.buildings[id] ? 1 : 0)

const buildGoal = (id: BuildingId, text: string): Goal => ({
  text, need: 1, have: (s) => built(s, id), target: { kind: 'build', id },
})

// тексты черновые — финальные даст копирайтер (design/Голос игры.md)
export const STEPS: Step[] = [
  {
    id: 'yard',
    title: 'Двор',
    hint: 'Подбери ржавый топор у ворот. Сруби молодые берёзы, а камни и палки собери руками.',
    goals: [
      { text: 'Ржавый топор', need: 1, have: (s) => flag(s, 'axe_rusty'), target: { kind: 'item', id: 'axe_rusty' } },
      { text: 'Молодые берёзы', need: 3, have: (s) => got(s, 'birch_young'), target: { kind: 'node', def: ['birch_young'] } },
      { text: 'Кучки камней', need: 3, have: (s) => got(s, 'stone_pile'), target: { kind: 'node', def: ['stone_pile'] } },
      { text: 'Валежник', need: 2, have: (s) => got(s, 'deadwood'), target: { kind: 'node', def: ['deadwood'] } },
    ],
  },
  {
    id: 'bench',
    title: 'Верстак',
    hint: 'Открой ящик прежнего хозяина и разбери старый забор. Почини верстак и собери на нём инструмент.',
    goals: [
      { text: 'Ящик хозяина', need: 1, have: (s) => flag(s, 'toolbox'), target: { kind: 'item', id: 'toolbox' } },
      { text: 'Секции забора', need: 2, have: (s) => got(s, 'fence_section'), target: { kind: 'node', def: ['fence_section'] } },
      { text: 'Верстак починен', need: 1, have: (s) => built(s, 'workbench'), target: { kind: 'item', id: 'workbench' } },
      { text: 'Самодельная кирка', need: 1, have: (s) => made(s, 'tool_pick_stone'), target: { kind: 'recipe', id: 'tool_pick_stone' } },
      { text: 'Самодельный топор', need: 1, have: (s) => made(s, 'tool_axe_stone'), target: { kind: 'recipe', id: 'tool_axe_stone' } },
    ],
  },
  {
    id: 'beds',
    title: 'Грядки',
    hint: 'Разбери поддоны на доски и сделай лопату. Вскопай три грядки где угодно, посади картофель и собери урожай.',
    goals: [
      { text: 'Поддоны', need: 1, have: (s) => got(s, 'pallet_stack'), target: { kind: 'node', def: ['pallet_stack'] } },
      { text: 'Самодельная лопата', need: 1, have: (s) => made(s, 'tool_shovel_wood'), target: { kind: 'recipe', id: 'tool_shovel_wood' } },
      { text: 'Грядки вскопаны', need: 3, have: (s) => s.progress.dug, target: { kind: 'bed' } },
      { text: 'Грядки засажены', need: 3, have: (s) => s.progress.planted, target: { kind: 'bed' } },
      { text: 'Урожай собран', need: 3, have: (s) => s.progress.harvested, target: { kind: 'bed' } },
    ],
  },
  {
    id: 'ruins',
    title: 'Руины пристройки',
    hint: 'Разбери руины пристройки: балки — топором, кирпич и кровлю — киркой. Под ними — люк.',
    goals: [
      { text: 'Балки', need: 1, have: (s) => got(s, 'ruin_beams'), target: { kind: 'node', def: ['ruin_beams'] } },
      { text: 'Кирпич', need: 1, have: (s) => got(s, 'ruin_bricks'), target: { kind: 'node', def: ['ruin_bricks'] } },
      { text: 'Листы кровли', need: 1, have: (s) => got(s, 'ruin_roof_sheets'), target: { kind: 'node', def: ['ruin_roof_sheets'] } },
      { text: 'Тайник', need: 1, have: (s) => flag(s, 'cache'), target: { kind: 'item', id: 'cache' } },
    ],
  },
  {
    id: 'buildings',
    title: 'Первые постройки',
    hint: 'Поставь лесопилку и плавильню, сделай железные топор и кирку. Потом — склад, кухня и ткацкий станок.',
    goals: [
      buildGoal('sawmill', 'Лесопилка'),
      buildGoal('smelter', 'Плавильня'),
      { text: 'Железный топор', need: 1, have: (s) => made(s, 'tool_axe_1'), target: { kind: 'recipe', id: 'tool_axe_1' } },
      { text: 'Железная кирка', need: 1, have: (s) => made(s, 'tool_pick_1'), target: { kind: 'recipe', id: 'tool_pick_1' } },
      buildGoal('storage', 'Склад'),
      buildGoal('kitchen', 'Кухня'),
      buildGoal('loom', 'Ткацкий станок'),
    ],
    // на столбе у верстака загорается фонарь (ТЗ 1.2, шаг 5)
    done: (s) => addFlag(s, 'lamp'),
  },
  {
    id: 'road_forest',
    title: 'Дорога на Лесополосу',
    hint: 'Разбери завал на краю убежища: сруби упавшие стволы, а ветки убери руками.',
    goals: [
      { text: 'Упавшие стволы', need: 3, have: (s) => got(s, 'fallen_trunk'), target: { kind: 'node', def: ['fallen_trunk'] } },
      { text: 'Куча веток', need: 1, have: (s) => got(s, 'branch_pile'), target: { kind: 'node', def: ['branch_pile'] } },
    ],
    done: (s) => addFlag(s, 'road_forest'),
  },
  {
    id: 'sortie',
    title: 'Первая вылазка',
    hint: 'Дорога открыта. Выезжай на Лесополосу.',
    goals: [{ text: 'Вылазка', need: 1, have: (s) => flag(s, 'sortie_1'), target: { kind: 'item', id: 'exit' } }],
  },
  {
    id: 'home',
    title: 'Дома',
    hint: 'Испеки картофель на кухне, сотки ткань и сделай из неё бинты.',
    goals: [
      { text: 'Печёный картофель', need: 1, have: (s) => made(s, 'food_baked_potato'), target: { kind: 'building', id: 'kitchen' } },
      { text: 'Ткань', need: 1, have: (s) => made(s, 'res_cloth'), target: { kind: 'building', id: 'loom' } },
      { text: 'Бинты', need: 1, have: (s) => made(s, 'med_bandage'), target: { kind: 'recipe', id: 'med_bandage' } },
    ],
  },
  {
    id: 'road_dump',
    title: 'Дорога на свалку',
    hint: 'Почини ворота к свалке досками и железом.',
    goals: [{ text: 'Ворота починены', need: 1, have: (s) => flag(s, 'gate'), target: { kind: 'item', id: 'gate' } }],
  },
  {
    id: 'radio',
    title: 'Радио',
    hint: 'Рупор на столбе у верстака зашипел. Подойди и послушай.',
    goals: [{ text: 'Выйти на связь', need: 1, have: (s) => flag(s, 'radio'), target: { kind: 'item', id: 'pole' } }],
    done: (s) => addFlag(s, 'friends'),
  },
  {
    id: 'efim',
    title: 'У Деда Ефима',
    hint: 'Дед Ефим зовёт в гости. Открой «Друзья» → «В гости» и выкопай у него три клада своей лопатой.',
    goals: [{ text: 'Клады у Ефима', need: 3, have: (s) => cladsEverDug(s, 'efim'), target: { kind: 'item', id: 'friends' } }],
  },
  {
    id: 'builder',
    title: 'Подарок Ефима',
    hint: 'Ефим что-то везёт. Встреть его у ворот.',
    goals: [{ text: 'Строитель', need: 1, have: (s) => flag(s, 'builder'), target: { kind: 'item', id: 'builder' } }],
    // финал обучения (ТЗ шага 11, раздел 2): дальше таймеры построек настоящие, стройки ведёт строитель
    done: (s, now) => endTutorial(s.base, now),
  },
  {
    id: 'rig',
    title: 'Станок',
    hint: 'Строитель готов к работе. Поставь станок — на нём собирают работников.',
    goals: [buildGoal('assembly_rig', 'Станок')],
  },
]

function addFlag(s: Shelter, f: string) {
  if (!s.progress.flags.includes(f)) s.progress.flags.push(f)
}

export function hasFlag(s: Shelter, f: string): boolean {
  return s.progress.flags.includes(f)
}

export function currentStep(s: Shelter): Step | null {
  return STEPS[s.progress.step] ?? null
}

export function stepDone(s: Shelter, step: Step): boolean {
  return step.goals.every((g) => g.have(s) >= g.need)
}

/** Первая невыполненная цель текущего шага — на неё показывает метка. */
export function currentGoal(s: Shelter): Goal | null {
  const step = currentStep(s)
  return step?.goals.find((g) => g.have(s) < g.need) ?? null
}

/** Переходит через все выполненные шаги. Возвращает пройденные — сцена их отмечает. */
export function syncTutorial(s: Shelter, now: number): Step[] {
  const out: Step[] = []
  for (let step = currentStep(s); step && stepDone(s, step); step = currentStep(s)) {
    step.done?.(s, now)
    s.progress.step++
    out.push(step)
  }
  return out
}

// ---------- счётчики: зовёт сцена ----------
export function recordGather(s: Shelter, def: NodeId): void {
  s.progress.gathered[def] = (s.progress.gathered[def] ?? 0) + 1
}

export function recordCraft(s: Shelter, taken: Partial<Record<RecipeId, number>>): void {
  for (const [id, n] of Object.entries(taken) as [RecipeId, number][]) s.progress.crafted[id] = (s.progress.crafted[id] ?? 0) + n
}

// ---------- разовые находки и события ----------
export type Found = { ok: true; items: Yield; credits: number } | { ok: false; reason: 'done' | 'locked' | 'no_resources' }

/** Ржавый топор у ворот (ТЗ 2.4). */
export function takeRustyAxe(s: Shelter): Found {
  if (hasFlag(s, 'axe_rusty')) return { ok: false, reason: 'done' }
  addFlag(s, 'axe_rusty')
  s.base.tools.push(makeTool('tool_axe_rusty'))
  return { ok: true, items: {}, credits: 0 }
}

/** Находки ящика прежнего хозяина: шанс, что выпадет, и сколько (ТЗ 2.4, Предложение). */
const TOOLBOX_ROLLS: { p: number; give: (r: Rng) => { items?: Yield; credits?: number } }[] = [
  { p: 0.18, give: (r) => ({ items: { res_sticks: 2 + Math.floor(r() * 2) } }) },
  { p: 0.15, give: (r) => ({ items: { res_wire: 1 + Math.floor(r() * 2) } }) },
  { p: 0.14, give: (r) => ({ items: { res_planks: 1 + Math.floor(r() * 2) } }) },
  { p: 0.12, give: (r) => ({ items: { res_stone: 2 + Math.floor(r() * 3) } }) },
  { p: 0.12, give: (r) => ({ items: { [r() < 0.5 ? 'seed_potato' : 'seed_carrot']: 1 + Math.floor(r() * 2) } as Yield }) },
  { p: 0.1, give: (r) => ({ items: { med_bandage: 1 + Math.floor(r() * 2) } }) },
  { p: 0.1, give: (r) => ({ credits: 10 + Math.floor(r() * 11) }) },
  { p: 0.05, give: (r) => ({ items: { res_scrap_iron: 2 + Math.floor(r() * 2) } }) },
  { p: 0.04, give: () => ({ items: { food_canned: 1 } }) },
]

/** Ящик прежнего хозяина: семена картофеля на 5 посадок всегда и 2 случайные находки. Один раз. */
export function openToolbox(s: Shelter, rng: Rng): Found {
  if (hasFlag(s, 'toolbox')) return { ok: false, reason: 'done' }
  addFlag(s, 'toolbox')
  // консервы — еда с первых минут (design/ТЗ — голод в убежище.md)
  const items: Yield = { seed_potato: 5, food_canned: 3 }
  let credits = 0
  for (let roll = 0; roll < 2; roll++) {
    let x = rng()
    const hit = TOOLBOX_ROLLS.find((t) => (x -= t.p) < 0) ?? TOOLBOX_ROLLS[0]
    const g = hit.give(rng)
    for (const [id, n] of Object.entries(g.items ?? {}) as [ResourceId, number][]) items[id] = (items[id] ?? 0) + n
    credits += g.credits ?? 0
  }
  s.storage.addAll(items)
  s.credits += credits
  return { ok: true, items, credits }
}

/** Руины разобраны — виден люк. */
export function cacheOpen(s: Shelter): boolean {
  return got(s, 'ruin_beams') > 0 && got(s, 'ruin_bricks') > 0 && got(s, 'ruin_roof_sheets') > 0
}

/** Тайник прежнего хозяина под люком (ТЗ 2.4). */
export function openCache(s: Shelter): Found {
  if (hasFlag(s, 'cache')) return { ok: false, reason: 'done' }
  if (!cacheOpen(s)) return { ok: false, reason: 'locked' }
  addFlag(s, 'cache')
  const items: Yield = { bp_fragment: 1, gun_zip_revolver: 1, ammo_scrap: 20, wpn_pipe: 1, med_bandage: 4 }
  s.storage.addAll(items)
  return { ok: true, items, credits: 0 }
}

/** Шаг 7 — заглушка вылазки: сразу то, что даёт Лесополоса (ТЗ 1.2). Числа льна и ромашки — Предложение под шаг 8. */
export function sortieStub(s: Shelter): Found {
  if (hasFlag(s, 'sortie_1')) return { ok: false, reason: 'done' }
  if (!hasFlag(s, 'road_forest')) return { ok: false, reason: 'locked' }
  addFlag(s, 'sortie_1')
  const items: Yield = { core_simple: 1, res_flax: 6, herb_chamomile: 3 }
  s.storage.addAll(items)
  return { ok: true, items, credits: 0 }
}

/** Ворота к свалке: Предложение — 10 досок и 5 железа (ТЗ 1.2, шаг 9). */
export const GATE_COST: Yield = { res_planks: 10, res_iron: 5 }

export function repairGate(s: Shelter): Found {
  if (hasFlag(s, 'gate')) return { ok: false, reason: 'done' }
  if (!hasFlag(s, 'sortie_1')) return { ok: false, reason: 'locked' }
  if (!s.storage.take(GATE_COST)) return { ok: false, reason: 'no_resources' }
  addFlag(s, 'gate')
  return { ok: true, items: {}, credits: 0 }
}

/** Рупор на столбе: Мира выходит на связь, когда дошли до шага «Радио». */
export function hearRadio(s: Shelter): Found {
  if (hasFlag(s, 'radio')) return { ok: false, reason: 'done' }
  if (currentStep(s)?.id !== 'radio') return { ok: false, reason: 'locked' }
  addFlag(s, 'radio')
  // открыли щиток на том же столбе: единственная плата убежища (ТЗ убежища 2.4)
  const items = { part_chip: 1, res_wire: 2 } as const
  s.storage.addAll(items)
  return { ok: true, items, credits: 0 }
}

/** Финал (ТЗ шага 11, раздел 2): Ефим отдаёт строительного робота, когда три клада у него выкопаны. */
export function receiveBuilder(s: Shelter): Found {
  if (hasFlag(s, 'builder')) return { ok: false, reason: 'done' }
  if (currentStep(s)?.id !== 'builder') return { ok: false, reason: 'locked' }
  addFlag(s, 'builder')
  return { ok: true, items: {}, credits: 0 }
}

/**
 * Точки двора прототипа: сколько каждого вида стоит в сцене (gatherScene POINTS).
 * Сокращённая таблица 2.3 — столько, чтобы шаги 1–5 прошли без торговца и без ящика: проверяет test/tutorial.test.ts.
 */
export const TUTORIAL_YARD: Partial<Record<NodeId, number>> = {
  deadwood: 4,
  fence_section: 4,
  pallet_stack: 2,
  mower_frame: 1,
  tin_pile: 4,
  old_machinery: 3,
  car_body: 1,
  truck_cab: 1,
  battery_stack: 1,
  cable_reel: 1,
  concrete_block: 4,
  birch_young: 3,
  birch: 6,
  pine: 2,
  stone_pile: 6,
  boulder_small: 4,
  boulder: 1,
  ruin_beams: 1,
  ruin_bricks: 1,
  ruin_roof_sheets: 1,
  fallen_trunk: 3,
  branch_pile: 1,
}
