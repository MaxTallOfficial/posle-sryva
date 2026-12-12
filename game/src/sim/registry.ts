// Реестр содержимого (design/Моды.md, 2): таблицы игры собираются из пакетов — сначала core, потом моды по порядку.
// Пакет добавляет ключи своего пространства (`мод:ключ`; у core — без приставки), меняет чужие частично
// (поле заменяется целиком) и убирает их значением null. Здесь только сборка и проверка: ни таблиц игры, ни часов.

export type ModKey = `${string}:${string}`

/** Разделы данных пакета. */
export const SECTIONS = ['resources', 'tools', 'nodes', 'recipes', 'buildings', 'crops', 'points', 'plots', 'neighbors', 'machines'] as const
export type Section = (typeof SECTIONS)[number]

/** Пакет содержимого: core или мод. data — сырой JSON по разделам. */
export interface Pack {
  id: string
  version: string
  data: Partial<Record<Section, Record<string, unknown>>>
  /** Модели мода: ключ (`bigaxe:mill`, `bigaxe:mill_2` — с уровнем) → адрес .glb. Только вид: в отпечаток реестра не входят. */
  assets?: { models?: Record<string, unknown>; icons?: Record<string, unknown> }
}

export type Yield = Partial<Record<string, number>>

/** Что даёт еда или лекарство в вылазке (ТЗ — этап 2 беты, 1). */
export interface UseDef { food?: number; hp?: number; sec?: number; stops?: 'bleed'[]; buff?: 'hunger_slow'; dur?: number; /** сколько секунд применяется; нет — 2 */ take?: number }

export interface ResourceDef {
  use?: UseDef
  id: string
  name: string
  /** что это и зачем, одна строка для карточки склада */
  desc?: string
  /** торговец продаёт за столько кредитов; нет — не продаёт */
  buy?: number
  /** торговец покупает за столько кредитов (до снижения от продаж); нет — не берёт */
  sell?: number
  /** Характеристики снаряжения (Схема крафтов 10–12); у остальных вещей нет. */
  gear?: GearStats
  /** Именная вещь (награда за уникальное событие): не продаётся и не разбирается. */
  unique?: boolean
}

/** Что умеет вещь героя. Нет поля — не относится к этому виду вещи. */
export interface GearStats {
  tier?: number
  /** вид удара ближнего оружия: рубящее, дробящее, колющее */
  hit?: 'slash' | 'blunt' | 'stab'
  /** урон за удар или выстрел, до брони */
  dmg?: number
  /** ударов или выстрелов в секунду */
  rate?: number
  /** дробин за выстрел */
  pellets?: number
  /** дальность, м: для выбора цели (Схема крафтов 10.1) */
  range?: number
  /** патронов в магазине */
  mag?: number
  /** прочность оружия */
  durability?: number
  /** класс брони, который пробивает оружие (у огнестрела его задают патроны) */
  pierce?: 'light' | 'armored' | 'heavy' | 'super'
  /** броня: срезает урон по формуле урон × 17 / (17 + броня) */
  armor?: number
  /** поправка скорости героя: −0.05 — на 5% медленнее */
  speed?: number
  /** ячеек рюкзака сверх базовых */
  slots?: number
}

export type ToolKind = 'axe' | 'pickaxe' | 'shovel'

export interface ToolDef {
  id: string
  name: string
  kind: ToolKind
  tier: number
  /** Сила удара; у лопаты 0 — она не бьёт по точкам. */
  power: number
  /** Прочность в ударах (у лопаты — в копках). */
  durability: number
}

/** Точка, которую бьют инструментом: прочность и выход за всю точку. */
export interface HitNodeDef {
  id: string
  name: string
  mode: 'hit'
  tool: 'axe' | 'pickaxe'
  hp: number
  yield: Yield
  /** Во что превращается после истощения (дерево → пень). */
  leaves?: string
}

/** Точка, которую собирают руками: время и выход на одну порцию. */
export interface HandNodeDef {
  id: string
  name: string
  mode: 'hand'
  /** Секунд на одну порцию. */
  seconds: number
  /** Сколько порций в точке (стопка поддонов — 2). */
  units: number
  /** Выход с одной порции. */
  yield: Yield
  /** Шанс семян с порции (куст). */
  seedChance?: number
}

export type NodeDef = HitNodeDef | HandNodeDef

export interface RecipeDef {
  id: string
  building: string
  cost: Yield
  /** сверх cost: столько любых вещей с таким началом ключа (батарея — 10 культур) */
  costAny?: Record<string, number>
  /** Время на одну вещь в очереди при скорости 1, мс. */
  ms: number
  /** Что выходит: ресурсы на склад или инструмент герою. */
  gives: { items: Yield } | { tool: string }
  /** Нужен уровень постройки не ниже этого; нет — любой. */
  level?: number
}

export interface LevelDef {
  cost: Yield
  /** Время стройки, мс. */
  ms: number
  /** Можно ставить в обучении — тогда мгновенно. Остальное открывается после обучения. */
  tutorial: boolean
  /** Какая постройка и какого уровня нужна. */
  requires?: { building: string; level: number }
  /** Мест в очереди; 0 — постройка ничего не делает сама. */
  queue: number
  speed: number
}

export interface BuildingDef {
  id: string
  name: string
  /** Что делает — строка под названием в каталоге стройки. */
  note: string
  /** Уровни по порядку: [0] — первый. */
  levels: LevelDef[]
  /** Вид в сцене из данных (Моды 3): новая постройка работает без строчки кода. Нет поля — берётся таблица игры. */
  view?: BuildingView
}

/** Движение части станка, пока он работает; узел модели ищется по имени. */
export type MotionDef =
  | { kind: 'spin'; speed: number }
  | { kind: 'rock'; deg: number; hz: number }
  | { kind: 'hop'; m: number; hz: number }
  | { kind: 'shake'; m: number }
  | { kind: 'squash'; k: number; hz: number }
  | { kind: 'slide'; m: number; hz: number; axis?: 'x' | 'y' | 'z' }

export type FxKind = 'smoke' | 'steam' | 'sparks' | 'sawdust' | 'dust'

export interface BuildingView {
  /** занимает клеток: ширина × глубина */
  cells?: [number, number]
  /** имя узла модели → движение */
  motion?: Record<string, MotionDef>
  /** имя пустышки модели → вид частиц */
  fx?: Record<string, FxKind>
}

/** Машина-враг (бестиарий). Бой и числа придут с вылазкой; пока запись держит имена для интерфейса. */
export interface MachineDef {
  id: string
  name: string
  /** Краткое имя для подписей на карте (колонка около 190 px); нет — на карте полное. */
  short?: string
  /** Запись art (модель машины); нет — совпадает с ключом. Файлы и ключи art не переименовываются (Каталог 4.3). */
  model?: string
}

export interface CropDef {
  id: string
  seed: string
  /** Урожай с одной грядки. */
  yield: Yield
  /** Время роста вне обучения, мс. */
  ms: number
}

/** Точка добычи на карте (ТЗ убежища 3.5): постоянный номер — ключ записи, его не меняют и не отдают другой точке. */
export interface PointDef {
  id: string
  def: string
  /** вид в сцене (модель); незнакомый игре вид заменяется видом точки того же вида из core */
  look: string
  /** центр площадки: восток, север, м (округляется до клеток) */
  at: [number, number]
  /** поворот, градусы против часовой стрелки сверху */
  yaw?: number
  /** сдвиг модели на восток внутри площадки, м */
  shift?: number
  /** модель уже стоит на сетке под этим именем */
  item?: string
  /** Вид из данных (Моды 3): модель мода, площадка, размер, клип, стадии. Есть — точка не зависит от таблицы игры. */
  view?: PointView
}

export const POINT_CLIPS = ['gather', 'pull_board', 'pick_pry', 'chop_side', 'chop_down', 'pick_strike'] as const

export interface PointView {
  /** ключ модели из assets.json мода */
  model: string
  /** имя корневого узла в .glb; нет — последняя часть ключа модели */
  root?: string
  cells: [number, number]
  /** ширина, высота, глубина, м */
  size: [number, number, number]
  walk?: boolean
  clip: (typeof POINT_CLIPS)[number]
  /** имена пустышек, где стоит герой; пусто — герой подходит сам */
  stand: string[]
  /** что пропадает (и появляется), когда осталось не больше доли точки */
  stages?: { at: number; hide: string; show?: string }[]
  hide?: string[]
  scale?: number
  /** дерево: истощилось — ствол падает, остаётся пень */
  fall?: boolean
}

/** Участок убежища (ТЗ 2.5, 3.7): прямоугольник карты; закрытый виден, но по нему не ходят и в нём не добывают. */
export interface PlotDef {
  id: string
  name: string
  note: string
  /** запад, юг, восток, север, м — в тех же осях, что точки */
  rect: [number, number, number, number]
  /** открыт с начала игры */
  start: boolean
  credits: number
  cost: Yield
  requires?: { building: string; level: number }
  /** точки завала: открыть можно, когда все убраны; стоят снаружи участка */
  gate: string[]
  /** где табличка: восток, север */
  sign?: [number, number]
  water?: { at: [number, number]; size: [number, number] }
}

/** Клад во дворе соседа (Друзья 3): место, под чем лежит, находка (в обучении — заранее известная). */
export interface CladDef {
  at: [number, number]
  under: string
  find?: { items?: Yield; credits?: number }
}

/** Сосед-выживший (Друзья 4) или убежище, куда ходят в гости: свой двор из наших моделей и клады. */
export interface NeighborDef {
  id: string
  name: string
  note: string
  /** где появляется героиня и где выход домой: восток, север, м */
  spawn: [number, number]
  exit: [number, number]
  /** что стоит во дворе: вид точки (как look в points) или постройка с уровнем (имя файла модели) */
  props: { model: string; at: [number, number]; yaw: number }[]
  clads: Record<string, CladDef>
}

export interface Registry {
  /** Пакеты по порядку загрузки. */
  mods: { id: string; version: string }[]
  resources: Record<string, ResourceDef>
  tools: Record<string, ToolDef>
  nodes: Record<string, NodeDef>
  recipes: Record<string, RecipeDef>
  buildings: Record<string, BuildingDef>
  crops: Record<string, CropDef>
  /** раскладка карты по постоянным номерам, в порядке пакетов */
  points: Record<string, PointDef>
  plots: Record<string, PlotDef>
  neighbors: Record<string, NeighborDef>
  machines: Record<string, MachineDef>
  /** Модели модов по ключу; у игры своих нет (они в сборке). Вид, не правила. */
  models: Record<string, string>
  /** Значки вещей и построек модов по ключу (png или webp). Вид, не правила. */
  icons: Record<string, string>
  /** Отпечаток собранных данных: у игры и сервера одного мира он одинаковый. */
  hash: string
}

export type BuildResult = { ok: true; registry: Registry } | { ok: false; errors: string[] }

const MOD_ID = /^[a-z][a-z0-9_]{2,31}$/
const KEY = /^[a-z][a-z0-9_]*$/
const TOOL_KINDS: readonly ToolKind[] = ['axe', 'pickaxe', 'shovel']

/** Ключ принадлежит пакету: у core — без приставки, у мода — `мод:имя`. */
export function ownKey(pack: string, key: string): boolean {
  if (pack === 'core') return KEY.test(key)
  const i = key.indexOf(':')
  return i > 0 && key.slice(0, i) === pack && KEY.test(key.slice(i + 1))
}

/** Ключ годен вообще: core или `мод:имя`. */
export function anyKey(key: string): boolean {
  const i = key.indexOf(':')
  return i < 0 ? KEY.test(key) : MOD_ID.test(key.slice(0, i)) && KEY.test(key.slice(i + 1))
}

type Raw = Record<string, unknown>
const isObj = (v: unknown): v is Raw => typeof v === 'object' && v !== null && !Array.isArray(v)

/** Собрать реестр из пакетов по порядку. Ничего не бросает: все ошибки — списком. */
export function buildRegistry(packs: readonly Pack[]): BuildResult {
  const errors: string[] = []
  const merged: Record<Section, Record<string, Raw>> = { resources: {}, tools: {}, nodes: {}, recipes: {}, buildings: {}, crops: {}, points: {}, plots: {}, neighbors: {}, machines: {} }
  const seen = new Set<string>()
  const models: Record<string, string> = {}
  const icons: Record<string, string> = {}
  if (packs[0]?.id !== 'core') errors.push('первым должен идти пакет core')
  for (const pack of packs) {
    if (pack.id !== 'core' && !MOD_ID.test(pack.id)) {
      errors.push(`мод «${pack.id}»: имя — латиница, цифры и _, 3–32 знака, с буквы`)
      continue
    }
    if (seen.has(pack.id)) errors.push(`мод ${pack.id} подключён дважды`)
    seen.add(pack.id)
    for (const [key, url] of Object.entries(pack.assets?.models ?? {})) {
      const where = `${pack.id}/assets/models/${key}`
      if (!key.startsWith(pack.id + ':') || !KEY.test(key.slice(pack.id.length + 1))) errors.push(`${where}: ключ модели должен начинаться с «${pack.id}:»`)
      else if (typeof url !== 'string' || !/^(\.{0,2}\/|https?:\/\/)[^\s"'<>]*\.glb$/i.test(url)) errors.push(`${where}: нужен адрес .glb (путь вида ./x.glb или https://…)`)
      else models[key] = url
    }
    for (const [key, url] of Object.entries(pack.assets?.icons ?? {})) {
      const where = `${pack.id}/assets/icons/${key}`
      if (!key.startsWith(pack.id + ':') || !KEY.test(key.slice(pack.id.length + 1))) errors.push(`${where}: ключ значка должен начинаться с «${pack.id}:»`)
      else if (typeof url !== 'string' || !/^(\.{0,2}\/|https?:\/\/)[^\s"'<>]*\.(png|webp)$/i.test(url)) errors.push(`${where}: нужен адрес .png или .webp (путь вида ./x.png или https://…)`)
      else icons[key] = url
    }
    for (const [section, entries] of Object.entries(pack.data ?? {})) {
      if (!(SECTIONS as readonly string[]).includes(section)) {
        errors.push(`${pack.id}: неизвестный раздел ${section}`)
        continue
      }
      if (!isObj(entries)) {
        errors.push(`${pack.id}/${section}: нужен объект`)
        continue
      }
      const table = merged[section as Section]
      for (const [key, value] of Object.entries(entries)) {
        const where = `${pack.id}/${section}/${key}`
        if (!anyKey(key)) errors.push(`${where}: неверный ключ`)
        else if (value === null) {
          // на записи core опирается код игры (обучение, раскладка, торговец): мод их меняет, но не убирает
          if (pack.id !== 'core' && !key.includes(':')) errors.push(`${where}: запись игры убрать нельзя, её можно только поменять`)
          else if (key in table) delete table[key]
          else errors.push(`${where}: убирает ключ, которого нет`)
        } else if (!isObj(value)) errors.push(`${where}: нужен объект`)
        else if (key in table) table[key] = { ...table[key], ...value }
        else if (!ownKey(pack.id, key)) errors.push(`${where}: новый ключ должен начинаться с «${pack.id}:»`)
        else table[key] = { ...value }
      }
    }
  }

  const reg: Registry = {
    mods: packs.map((p) => ({ id: p.id, version: p.version })),
    resources: {}, tools: {}, nodes: {}, recipes: {}, buildings: {}, crops: {}, points: {}, plots: {}, neighbors: {}, machines: {}, models, icons, hash: '',
  }
  // сначала ресурсы и инструменты: на них ссылаются остальные
  for (const [id, r] of Object.entries(merged.resources)) {
    const c = check(errors, `resources/${id}`, r)
    const buy = c.opt('buy', 1, 100000)
    const sell = c.opt('sell', 1, 100000)
    const gear = r.gear === undefined ? undefined : readGear(errors, `resources/${id}/gear`, r.gear)
    const use = r.use === undefined ? undefined : readUse(errors, `resources/${id}/use`, r.use)
    reg.resources[id] = { id, ...(use ? { use } : {}), name: c.str('name'), ...(r.desc === undefined ? {} : { desc: c.str('desc') }), ...(buy !== undefined ? { buy } : {}), ...(sell !== undefined ? { sell } : {}), ...(gear ? { gear } : {}), ...(r.unique === undefined ? {} : { unique: c.bool('unique') }) }
  }
  for (const [id, r] of Object.entries(merged.tools)) {
    const c = check(errors, `tools/${id}`, r)
    reg.tools[id] = {
      id, name: c.str('name'), kind: c.oneOf('kind', TOOL_KINDS), tier: c.int('tier', 0, 10),
      power: c.num('power', 0, 1000), durability: c.int('durability', 1, 100000),
    }
  }
  const yieldOf = (c: Check, field: string, min = 0) => c.counts(field, (k) => k in reg.resources, 'ресурса', min)
  for (const [id, r] of Object.entries(merged.nodes)) {
    const c = check(errors, `nodes/${id}`, r)
    const mode = c.oneOf('mode', ['hit', 'hand'] as const)
    if (mode === 'hit') {
      reg.nodes[id] = {
        id, name: c.str('name'), mode, tool: c.oneOf('tool', ['axe', 'pickaxe'] as const), hp: c.int('hp', 1, 100000),
        yield: yieldOf(c, 'yield'), ...(r.leaves === undefined ? {} : { leaves: c.ref('leaves', (k) => k in merged.nodes, 'точки') }),
      }
    } else {
      reg.nodes[id] = {
        id, name: c.str('name'), mode: 'hand', seconds: c.num('seconds', 0.1, 600), units: c.int('units', 1, 1000),
        yield: yieldOf(c, 'yield'), ...(r.seedChance === undefined ? {} : { seedChance: c.num('seedChance', 0, 1) }),
      }
    }
  }
  for (const [id, r] of Object.entries(merged.buildings)) {
    const c = check(errors, `buildings/${id}`, r)
    const levels = c.list('levels').map((lv, i) => {
      const l = check(errors, `buildings/${id}/levels/${i + 1}`, lv)
      const req = lv && isObj(lv) && lv.requires !== undefined ? check(errors, `buildings/${id}/levels/${i + 1}/requires`, lv.requires) : null
      return {
        cost: yieldOf(l, 'cost'), ms: l.num('sec', 0, 30 * 86400) * 1000, tutorial: l.bool('tutorial'),
        ...(req ? { requires: { building: req.ref('building', (k) => k in merged.buildings, 'постройки'), level: req.int('level', 1, 100) } } : {}),
        queue: l.int('queue', 0, 1000), speed: l.num('speed', 0.01, 100),
      }
    })
    if (!levels.length) errors.push(`buildings/${id}: нужен хотя бы один уровень`)
    const view = r.view === undefined ? undefined : readView(errors, `buildings/${id}/view`, r.view)
    reg.buildings[id] = { id, name: c.str('name'), note: c.str('note'), levels, ...(view ? { view } : {}) }
  }
  for (const [id, r] of Object.entries(merged.recipes)) {
    const c = check(errors, `recipes/${id}`, r)
    const g = isObj(r.gives) ? r.gives : {}
    let gives: RecipeDef['gives'] = { items: {} }
    if ('tool' in g) gives = { tool: check(errors, `recipes/${id}/gives`, g).ref('tool', (k) => k in reg.tools, 'инструмента') }
    else if ('items' in g) gives = { items: yieldOf(check(errors, `recipes/${id}/gives`, g), 'items', 1) }
    else errors.push(`recipes/${id}/gives: нужно items или tool`)
    reg.recipes[id] = {
      id, building: c.ref('building', (k) => k in reg.buildings, 'постройки'), cost: yieldOf(c, 'cost'), ...(isObj(r) && isObj(r.costAny) ? { costAny: r.costAny as Record<string, number> } : {}),
      ms: c.num('sec', 0, 30 * 86400) * 1000, gives,
      ...(r.level === undefined ? {} : { level: c.int('level', 1, 100) }),
    }
  }
  for (const [id, r] of Object.entries(merged.crops)) {
    const c = check(errors, `crops/${id}`, r)
    reg.crops[id] = { id, seed: c.ref('seed', (k) => k in reg.resources, 'ресурса'), yield: yieldOf(c, 'yield', 1), ms: c.num('sec', 1, 30 * 86400) * 1000 }
  }
  // участок 96 × 80 м с запасом: дальше точка оказалась бы за краем земли
  const SPAN = 60
  for (const [id, r] of Object.entries(merged.points)) {
    const c = check(errors, `points/${id}`, r)
    const at = Array.isArray(r.at) && r.at.length === 2 && r.at.every((x) => typeof x === 'number' && Number.isFinite(x) && Math.abs(x) <= SPAN)
      ? (r.at as [number, number]) : (errors.push(`points/${id}.at: нужно [восток, север] в метрах, не дальше ${SPAN}`), [0, 0] as [number, number])
    reg.points[id] = {
      id, def: c.ref('def', (k) => k in reg.nodes, 'точки'), look: c.str('look'), at: [at[0], at[1]],
      ...(r.yaw === undefined ? {} : { yaw: c.num('yaw', -360, 360) }),
      ...(r.shift === undefined ? {} : { shift: c.num('shift', -3, 3) }),
      ...(r.item === undefined ? {} : { item: c.str('item') }),
      ...(r.view === undefined ? {} : (() => { const v = readPointView(errors, `points/${id}/view`, r.view, reg.models); return v ? { view: v } : {} })()),
    }
  }
  const pair = (c: Check, v: unknown, f: string, min: number, max: number): [number, number] => {
    if (Array.isArray(v) && v.length === 2 && v.every((x) => typeof x === 'number' && Number.isFinite(x) && x >= min && x <= max)) return [v[0], v[1]]
    c.bad(f, `нужно [число, число] от ${min} до ${max}`)
    return [0, 0]
  }
  for (const [id, r] of Object.entries(merged.machines)) {
    const c = check(errors, `machines/${id}`, r)
    const name = c.str('name')
    const short = r.short === undefined ? undefined : c.str('short')
    if (short !== undefined && short.length > 16) c.bad('short', 'не длиннее 16 знаков')
    const model = r.model === undefined ? undefined : c.str('model')
    reg.machines[id] = { id, name, ...(short !== undefined ? { short } : {}), ...(model !== undefined ? { model } : {}) }
  }
  for (const [id, r] of Object.entries(merged.plots)) {
    const c = check(errors, `plots/${id}`, r)
    const rect = Array.isArray(r.rect) && r.rect.length === 4 && r.rect.every((x) => typeof x === 'number' && Math.abs(x) <= SPAN)
      && r.rect[0] < r.rect[2] && r.rect[1] < r.rect[3]
      ? (r.rect as PlotDef['rect']) : (c.bad('rect', `нужно [запад, юг, восток, север], не дальше ${SPAN}`), [0, 0, 1, 1] as PlotDef['rect'])
    const req = r.requires !== undefined ? check(errors, `plots/${id}/requires`, r.requires) : null
    const w = r.water !== undefined ? check(errors, `plots/${id}/water`, r.water) : null
    const raw = (r.water ?? {}) as Raw
    const gate = r.gate === undefined ? [] : c.list('gate').map((g, i) => {
      const p = typeof g === 'string' ? reg.points[g] : undefined
      if (!p) c.bad(`gate.${i}`, `нет такой точки: ${String(g)}`)
      else if (inRect(rect, p.at)) c.bad(`gate.${i}`, 'точка завала должна стоять снаружи участка')
      return String(g)
    })
    reg.plots[id] = {
      id, name: c.str('name'), note: c.str('note'), rect: [rect[0], rect[1], rect[2], rect[3]],
      start: r.start === undefined ? false : c.bool('start'),
      credits: c.opt('credits', 0, 10_000_000) ?? 0,
      cost: r.cost === undefined ? {} : yieldOf(c, 'cost'),
      ...(req ? { requires: { building: req.ref('building', (k) => k in reg.buildings, 'постройки'), level: req.int('level', 1, 100) } } : {}),
      gate,
      ...(r.sign === undefined ? {} : { sign: pair(c, r.sign, 'sign', -SPAN, SPAN) }),
      ...(w ? { water: { at: pair(w, raw.at, 'at', -SPAN, SPAN), size: pair(w, raw.size, 'size', 1, 2 * SPAN) } } : {}),
    }
  }
  if (Object.keys(merged.plots).length && !Object.values(reg.plots).some((p) => p.start)) errors.push('plots: нужен хотя бы один участок, открытый с начала (start)')
  const AREA = 40
  for (const [id, r] of Object.entries(merged.neighbors)) {
    const c = check(errors, `neighbors/${id}`, r)
    const props = r.props === undefined ? [] : c.list('props').map((v, i) => {
      const p = check(errors, `neighbors/${id}/props/${i}`, v)
      return { model: p.str('model'), at: pair(p, (v as Raw).at, 'at', -AREA, AREA), yaw: p.opt('yaw', -360, 360) ?? 0 }
    })
    const clads: Record<string, CladDef> = {}
    for (const [k, v] of Object.entries(r.clads === undefined ? {} : (isObj(r.clads) ? r.clads : (c.bad('clads', 'нужен объект'), {})))) {
      const w = check(errors, `neighbors/${id}/clads/${k}`, v)
      if (!KEY.test(k)) w.bad('', 'неверный ключ клада')
      const raw = v as Raw
      const f = raw.find === undefined ? null : check(errors, `neighbors/${id}/clads/${k}/find`, raw.find)
      clads[k] = {
        at: pair(w, raw.at, 'at', -AREA, AREA), under: w.str('under'),
        ...(f ? { find: { ...((raw.find as Raw).items === undefined ? {} : { items: yieldOf(f, 'items') }), ...(f.opt('credits', 0, 100000) !== undefined ? { credits: f.opt('credits', 0, 100000) } : {}) } } : {}),
      }
    }
    reg.neighbors[id] = {
      id, name: c.str('name'), note: c.str('note'),
      spawn: pair(c, r.spawn, 'spawn', -AREA, AREA), exit: pair(c, r.exit, 'exit', -AREA, AREA), props, clads,
    }
  }
  if (errors.length) return { ok: false, errors }
  reg.hash = fnv(JSON.stringify(merged))
  return { ok: true, registry: reg }
}

/** Пакет из папки мода: mod.json и файлы разделов. read — чтение файла по имени (в игре — fetch, на сервере — fs). */
export async function readPack(read: (file: string) => Promise<string | null>): Promise<Pack> {
  const manifest = JSON.parse((await read('mod.json')) ?? 'null') as { id?: unknown; version?: unknown } | null
  if (!manifest || typeof manifest.id !== 'string' || typeof manifest.version !== 'string') throw new Error('mod.json: нужны id и version')
  const data: Pack['data'] = {}
  for (const s of SECTIONS) {
    const text = await read(`${s}.json`)
    if (text !== null) data[s] = JSON.parse(text) as Record<string, unknown>
  }
  const assets = await read('assets.json')
  return { id: manifest.id, version: manifest.version, data, ...(assets === null ? {} : { assets: JSON.parse(assets) as Pack['assets'] }) }
}

// ---------- проверка полей ----------
interface Check {
  /** записать ошибку поля */
  bad(f: string, need: string): void
  str(f: string): string
  num(f: string, min: number, max: number): number
  int(f: string, min: number, max: number): number
  /** необязательное целое: поля нет — undefined */
  opt(f: string, min: number, max: number): number | undefined
  bool(f: string): boolean
  oneOf<T extends string>(f: string, values: readonly T[]): T
  ref(f: string, exists: (k: string) => boolean, what: string): string
  list(f: string): unknown[]
  counts(f: string, exists: (k: string) => boolean, what: string, min: number): Yield
}

function check(errors: string[], where: string, raw: unknown): Check {
  const r: Raw = isObj(raw) ? raw : {}
  if (!isObj(raw)) errors.push(`${where}: нужен объект`)
  const bad = (f: string, need: string) => errors.push(`${where}.${f}: ${need}`)
  return {
    bad,
    str(f) {
      const v = r[f]
      if (typeof v === 'string' && v.length > 0 && v.length <= 200) return v
      bad(f, 'нужна строка')
      return ''
    },
    num(f, min, max) {
      const v = r[f]
      if (typeof v === 'number' && Number.isFinite(v) && v >= min && v <= max) return v
      bad(f, `нужно число от ${min} до ${max}`)
      return min
    },
    int(f, min, max) {
      const v = r[f]
      if (Number.isSafeInteger(v) && (v as number) >= min && (v as number) <= max) return v as number
      bad(f, `нужно целое от ${min} до ${max}`)
      return min
    },
    opt(f, min, max) {
      return r[f] === undefined ? undefined : this.int(f, min, max)
    },
    bool(f) {
      if (typeof r[f] === 'boolean') return r[f] as boolean
      bad(f, 'нужно true или false')
      return false
    },
    oneOf(f, values) {
      if (values.includes(r[f] as never)) return r[f] as (typeof values)[number]
      bad(f, `одно из: ${values.join(', ')}`)
      return values[0]
    },
    ref(f, exists, what) {
      const v = r[f]
      if (typeof v === 'string' && exists(v)) return v
      bad(f, `нет такого ${what}: ${String(v)}`)
      return ''
    },
    list(f) {
      if (Array.isArray(r[f])) return r[f] as unknown[]
      bad(f, 'нужен список')
      return []
    },
    counts(f, exists, what, min) {
      const v = r[f]
      const out: Yield = {}
      if (!isObj(v)) {
        bad(f, 'нужен объект «ключ: число»')
        return out
      }
      for (const [k, n] of Object.entries(v)) {
        if (!exists(k)) bad(`${f}.${k}`, `нет такого ${what}`)
        else if (!Number.isSafeInteger(n) || (n as number) < min || (n as number) > 100000) bad(`${f}.${k}`, `нужно целое от ${min}`)
        else out[k] = n as number
      }
      return out
    },
  }
}

/** Лежит ли точка (восток, север) в прямоугольнике [запад, юг, восток, север]. */
export function inRect(r: readonly [number, number, number, number], at: readonly [number, number]): boolean {
  return at[0] >= r[0] && at[0] < r[2] && at[1] >= r[1] && at[1] < r[3]
}

/** FNV-1a, 32 бита, шестнадцатерично: отпечаток, не защита. */
function fnv(s: string): string {
  let h = 0x811c9dc5
  for (let i = 0; i < s.length; i++) h = Math.imul(h ^ s.charCodeAt(i), 0x01000193)
  return (h >>> 0).toString(16).padStart(8, '0')
}

const GEAR_NUMBERS = {
  tier: [1, 10], dmg: [0, 10000], rate: [0.05, 100], range: [0.5, 100], pellets: [1, 100], mag: [1, 1000], durability: [1, 100000], armor: [0, 1000], speed: [-1, 1], slots: [0, 100] } as const

function readUse(errors: string[], path: string, raw: unknown): UseDef {
  const c = check(errors, path, raw as Record<string, unknown>)
  const r = (raw ?? {}) as Record<string, unknown>
  const out: UseDef = {}
  for (const key of ['food', 'hp', 'sec', 'dur', 'take'] as const) {
    const n = c.opt(key, 1, 100000)
    if (n !== undefined) out[key] = n
  }
  if (r.stops !== undefined) {
    if (Array.isArray(r.stops) && r.stops.every((x) => x === 'bleed')) out.stops = r.stops as 'bleed'[]
    else errors.push(`${path}/stops: можно только "bleed"`)
  }
  if (r.buff !== undefined) {
    if (r.buff === 'hunger_slow') out.buff = r.buff
    else errors.push(`${path}/buff: незнакомый бафф`)
  }
  if (out.hp && !out.sec) errors.push(`${path}/sec: здоровью нужно время`)
  return out
}

function readGear(errors: string[], where: string, v: unknown): GearStats | undefined {
  if (!isObj(v)) {
    errors.push(`${where}: нужен объект`)
    return undefined
  }
  const c = check(errors, where, v)
  const out: GearStats = {}
  for (const [k, [min, max]] of Object.entries(GEAR_NUMBERS) as [keyof typeof GEAR_NUMBERS, readonly [number, number]][]) {
    if (v[k] !== undefined) out[k] = c.num(k, min, max)
  }
  if (v.hit !== undefined) out.hit = c.oneOf('hit', ['slash', 'blunt', 'stab'] as const)
  if (v.pierce !== undefined) out.pierce = c.oneOf('pierce', ['light', 'armored', 'heavy', 'super'] as const)
  for (const k of Object.keys(v)) if (!(k in GEAR_NUMBERS) && k !== 'hit' && k !== 'pierce') errors.push(`${where}/${k}: неизвестная характеристика`)
  return out
}

const MOTION_FIELDS: Record<MotionDef['kind'], readonly string[]> = {
  spin: ['speed'], rock: ['deg', 'hz'], hop: ['m', 'hz'], shake: ['m'], squash: ['k', 'hz'], slide: ['m', 'hz', 'axis'],
}

function readPointView(errors: string[], where: string, v: unknown, models: Record<string, string>): PointView | undefined {
  if (!isObj(v)) { errors.push(`${where}: нужен объект`); return undefined }
  const n0 = errors.length
  const c = check(errors, where, v)
  const model = c.str('model')
  if (model && !(model in models)) errors.push(`${where}/model: нет такой модели в assets.json мода: ${model}`)
  const nums = (f: string, len: number, lo: number, hi: number, int: boolean): number[] => {
    const a = v[f]
    if (Array.isArray(a) && a.length === len && a.every((x) => typeof x === 'number' && Number.isFinite(x) && x >= lo && x <= hi && (!int || Number.isInteger(x)))) return a as number[]
    errors.push(`${where}/${f}: нужны ${len} ${int ? 'целых' : 'чисел'} от ${lo} до ${hi}`)
    return new Array<number>(len).fill(lo)
  }
  const names = (f: string): string[] | undefined => {
    if (v[f] === undefined) return undefined
    const a = v[f]
    if (Array.isArray(a) && a.length <= 16 && a.every((x) => typeof x === 'string' && x.length > 0 && x.length <= 64)) return a as string[]
    errors.push(`${where}/${f}: нужен список имён узлов`)
    return undefined
  }
  const out: PointView = {
    model, cells: nums('cells', 2, 1, 6, true) as [number, number], size: nums('size', 3, 0.1, 20, false) as [number, number, number],
    clip: c.oneOf('clip', POINT_CLIPS), stand: names('stand') ?? [],
  }
  if (v.root !== undefined) out.root = c.str('root')
  if (v.walk !== undefined) out.walk = c.bool('walk')
  if (v.fall !== undefined) out.fall = c.bool('fall')
  if (v.scale !== undefined) out.scale = c.num('scale', 0.1, 10)
  const hide = names('hide')
  if (hide) out.hide = hide
  if (v.stages !== undefined) {
    if (!Array.isArray(v.stages) || v.stages.length > 8) errors.push(`${where}/stages: нужен список до 8 стадий`)
    else {
      out.stages = []
      v.stages.forEach((s, i) => {
        const sc = check(errors, `${where}/stages/${i}`, s)
        out.stages!.push({ at: sc.num('at', 0, 1), hide: sc.str('hide'), ...(isObj(s) && s.show !== undefined ? { show: sc.str('show') } : {}) })
      })
    }
  }
  for (const k of Object.keys(v)) if (!['model', 'root', 'cells', 'size', 'walk', 'clip', 'stand', 'stages', 'hide', 'scale', 'fall'].includes(k)) errors.push(`${where}/${k}: неизвестное поле`)
  return errors.length === n0 ? out : undefined
}

function readView(errors: string[], where: string, v: unknown): BuildingView | undefined {
  if (!isObj(v)) {
    errors.push(`${where}: нужен объект`)
    return undefined
  }
  const out: BuildingView = {}
  if (v.cells !== undefined) {
    const cs = Array.isArray(v.cells) ? v.cells : []
    if (cs.length === 2 && cs.every((n) => Number.isInteger(n) && n >= 1 && n <= 20)) out.cells = [cs[0], cs[1]]
    else errors.push(`${where}/cells: нужны два целых от 1 до 20`)
  }
  if (v.motion !== undefined) {
    if (!isObj(v.motion)) errors.push(`${where}/motion: нужен объект`)
    else {
      out.motion = {}
      for (const [node, m] of Object.entries(v.motion)) {
        const at = `${where}/motion/${node}`
        if (!isObj(m) || typeof m.kind !== 'string' || !(m.kind in MOTION_FIELDS)) {
          errors.push(`${at}: kind — одно из ${Object.keys(MOTION_FIELDS).join(', ')}`)
          continue
        }
        const mc = check(errors, at, m)
        const kind = m.kind as MotionDef['kind']
        const f = (k: string, lo: number, hi: number) => mc.num(k, lo, hi)
        const def: Record<string, unknown> = { kind }
        for (const k of MOTION_FIELDS[kind]) {
          if (k === 'axis') {
            if (m.axis !== undefined) def.axis = mc.oneOf('axis', ['x', 'y', 'z'] as const)
          } else def[k] = f(k, k === 'deg' || k === 'speed' ? -1000 : 0, 1000)
        }
        for (const k of Object.keys(m)) if (k !== 'kind' && !MOTION_FIELDS[kind].includes(k)) errors.push(`${at}/${k}: неизвестное поле`)
        out.motion[node] = def as MotionDef
      }
    }
  }
  if (v.fx !== undefined) {
    if (!isObj(v.fx)) errors.push(`${where}/fx: нужен объект`)
    else {
      out.fx = {}
      for (const [node, k] of Object.entries(v.fx)) {
        if (k === 'smoke' || k === 'steam' || k === 'sparks' || k === 'sawdust' || k === 'dust') out.fx[node] = k
        else errors.push(`${where}/fx/${node}: одно из smoke, steam, sparks, sawdust, dust`)
      }
    }
  }
  for (const k of Object.keys(v)) if (k !== 'cells' && k !== 'motion' && k !== 'fx') errors.push(`${where}/${k}: неизвестное поле`)
  return out
}
