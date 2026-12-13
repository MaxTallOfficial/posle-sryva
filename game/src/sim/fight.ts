// Одна стычка на вылазке (Вылазки и бой 3 и 15): машины, удары героя, лечение. Сцена двигает героя и зовёт это.
// Сохранение во время боя не меняется: что потрачено и стёрто, уходит одним действием fight_end в конце.
import { ENEMIES, hitDamage, hitZone, strikeHero, typeMult, type EnemyId } from './combat.ts'
import { dropMachine, makeDirector, makeMachine, stepMachine, tickDirector, type Director, type Hero, type Machine } from './enemyAi.ts'
import { armorOf, damageTaken, gearStats } from './gear.ts'
import { MAX_FOOD, applyUse, canUse, hurt, makeHealth, poison, tickHealth, type Health } from './health.ts'
import { carriedFood } from './homeFood.ts'
import { RESOURCES } from './content.ts'
import { gearKind, haveGear } from './wardrobe.ts'
import { aimWeapon, autoAim, type Point } from './target.ts'
import { slotDurability, wearArmor } from './wear.ts'
import type { Shelter } from './save.ts'

/** Нет никакого оружия — на Полигоне выдают трубу (не изнашивается). */
export const LOANER = 'wpn_pipe'
export const AMMO = 'ammo_scrap'
export const RELOAD_SEC = 1.5
export const HEAL_COOLDOWN = 3
export const HEAL_ITEM = { bandage: 'med_bandage', medkit: 'med_kit' } as const
export type HealKind = keyof typeof HEAL_ITEM
/** еда и лекарство в ходу: секунду герой вдвое медленнее */
const USE_SEC = 2, USE_SLOW = 0.5
export type WeaponSlot = 'weapon1' | 'weapon2'

export interface Foe { kind: EnemyId; m: Machine; hp: number; /** броня героя уже стёрта этим облаком */ sprayed: boolean; /** уснула после зачистки: не в счёт побед */ asleep?: boolean; /** сколько здоровья у задетых узлов */ parts?: Partial<Record<'sensor' | 'drive', number>> }

export interface Fight {
  /** копия убежища: прочность в ней тает по ходу боя */
  s: Shelter
  health: Health
  foes: Foe[]
  director: Director
  slot: WeaponSlot
  cool: number
  healCool: number
  /** сколько секунд ещё ест или перевязывается */
  using: number
  /** выстрелов в текущем магазине */
  shots: number
  target: number | null
  wear: { weapon1: number; weapon2: number; armor: number }
  used: Record<string, number>
}

export function makeFight(s: Shelter, foes: { kind: EnemyId; at: Point; face?: Point }[]): Fight {
  return {
    s: { ...s, wardrobe: { ...s.wardrobe, left: { ...s.wardrobe.left } } },
    health: { ...makeHealth(), food: carriedFood(s.food) },
    foes: foes.map((f, i) => ({ kind: f.kind, m: makeMachine(i, f.at, f.face), hp: ENEMIES[f.kind].hp, sprayed: false })),
    director: makeDirector(),
    slot: s.wardrobe.equipped.weapon1 || !s.wardrobe.equipped.weapon2 ? 'weapon1' : 'weapon2',
    cool: 0, healCool: 0, using: 0, shots: 0, target: null,
    wear: { weapon1: 0, weapon2: 0, armor: 0 },
    used: {},
  }
}

/** Что в руке: надетое в этом слоте или выданная труба. */
export function held(f: Fight): { id: string; loaner: boolean } {
  const id = f.s.wardrobe.equipped[f.slot]
  return id ? { id, loaner: false } : { id: LOANER, loaner: true }
}

export const stock = (f: Fight, item: string): number =>
  (f.s.sortie?.pockets ? f.s.sortie.pockets[item as never] ?? 0 : f.s.storage.count(item as never)) - (f.used[item] ?? 0)

/** Ремнабор посреди боя: износ уже списан в сохранение действием repair_kit — бой берёт прочность оттуда и считает заново. */
export function syncWear(f: Fight, s: Shelter): void {
  f.s.wardrobe.left = { ...s.wardrobe.left }
  f.wear = { weapon1: 0, weapon2: 0, armor: 0 }
}

export const brokenParts = (foe: Foe): number => Object.values(foe.parts ?? {}).filter((hp) => hp === 0).length

export const alive = (f: Fight): Foe[] => f.foes.filter((x) => x.hp > 0)

/** Пустые оружейные слоты перед вылазкой: лучшее из того, что лежит (ближнее — в первый, огнестрел — во второй). */
export function weaponsToArm(s: Shelter): { item: string; slot: WeaponSlot }[] {
  const owned = Object.keys(RESOURCES).filter((id) => gearKind(id) === 'weapon' && haveGear(s, id) > 0 && gearStats(id)?.range !== undefined)
  const best = (gun: boolean): string | undefined =>
    owned.filter((id) => (gearStats(id)!.mag !== undefined) === gun).sort((a, b) => (gearStats(b)!.dmg ?? 0) - (gearStats(a)!.dmg ?? 0))[0]
  const out: { item: string; slot: WeaponSlot }[] = []
  const add = (item: string | undefined, slot: WeaponSlot): void => {
    if (item && !s.wardrobe.equipped[slot]) out.push({ item, slot })
  }
  add(best(false), 'weapon1')
  add(best(true), 'weapon2')
  return out
}

export function switchWeapon(f: Fight): boolean {
  const other: WeaponSlot = f.slot === 'weapon1' ? 'weapon2' : 'weapon1'
  if (!f.s.wardrobe.equipped[other]) return false
  f.slot = other
  f.shots = 0
  f.target = null
  return true
}

export type Swing =
  | { ok: true; kind: 'melee' | 'gun'; target: number | null; dir: Point }
  | { ok: false; reason: 'cooldown' | 'broken' | 'no_ammo' | 'dead' }

/** Начать удар или выстрел по направлению move (или по ближайшей цели). Урон наносит strike в момент попадания. */
export function swing(f: Fight, hero: Point, move: Point): Swing {
  if (f.health.hp <= 0) return { ok: false, reason: 'dead' }
  if (f.cool > 0) return { ok: false, reason: 'cooldown' }
  const { id, loaner } = held(f)
  const g = gearStats(id)!
  const w = aimWeapon(g)!
  if (!loaner && slotDurability(f.s, f.slot)?.left === 0) return { ok: false, reason: 'broken' }
  if (w.kind === 'gun') {
    if (stock(f, AMMO) < 1) return { ok: false, reason: 'no_ammo' }
    f.used[AMMO] = (f.used[AMMO] ?? 0) + 1
  }
  const aim = autoAim(hero, move, w, alive(f).map((x) => ({ id: x.m.id, x: x.m.x, z: x.m.z, visible: true })), f.target)
  f.target = aim.target
  f.cool = 1 / (g.rate ?? 1)
  if (w.kind === 'gun' && ++f.shots >= (g.mag ?? 1)) { f.shots = 0; f.cool = Math.max(f.cool, RELOAD_SEC) }
  if (!loaner && slotDurability(f.s, f.slot)) {
    f.s.wardrobe.left[f.slot] = slotDurability(f.s, f.slot)!.left - 1
    f.wear[f.slot]++
  }
  return { ok: true, kind: w.kind, target: aim.target, dir: aim.dir }
}

/** Попадание по машине target: урон с учётом спины и неожиданности. */
export function strike(f: Fight, target: number, hero: Point): { damage: number; killed: boolean; /** узел, сломанный этим ударом */ broke?: 'sensor' | 'drive'; /** узел, в который пришлось */ part?: 'sensor' | 'drive'; /** в спину или незамеченной */ crit?: true } | null {
  const foe = alive(f).find((x) => x.m.id === target)
  if (!foe) return null
  const g = gearStats(held(f).id)!
  const zone = hitZone(foe.m, foe.m.face, hero)
  // сломанный узел — уже просто корпус
  const part = ENEMIES[foe.kind].parts?.find((p) => p.zone === zone && foe.parts?.[p.id] !== 0)
  const behind = zone === 'back', unaware = foe.m.mode === 'idle' || foe.m.mode === 'return'
  const damage = hitDamage(g, ENEMIES[foe.kind], { behind, unaware }) * typeMult(g.hit, part?.kind ?? 'hard')
  let broke: 'sensor' | 'drive' | undefined
  if (part && damage > 0) {
    const left = Math.max(0, (foe.parts?.[part.id] ?? part.hp) - damage)
    foe.parts = { ...foe.parts, [part.id]: left }
    if (left === 0) {
      broke = part.id
      foe.m.broken = { ...foe.m.broken, [part.id]: true }
    }
  }
  foe.hp = Math.max(0, foe.hp - damage)
  if (foe.hp === 0) {
    dropMachine(foe.m, f.director)
    if (f.target === target) f.target = null
  } else if (foe.m.mode === 'idle' || foe.m.mode === 'return') {
    foe.m.mode = 'chase'
    foe.m.last = { x: hero.x, z: hero.z }
    foe.m.lost = 0
  }
  return { damage, killed: foe.hp === 0, ...(broke ? { broke } : {}), ...(part ? { part: part.id } : {}), ...((behind || unaware) && damage > 0 ? { crit: true as const } : {}) }
}

/** Съесть или применить лекарство из запаса. */
export function useItem(f: Fight, item: string): boolean {
  const use = Object.hasOwn(RESOURCES, item) ? RESOURCES[item as keyof typeof RESOURCES].use : undefined
  if (!use || f.healCool > 0 || stock(f, item) < 1 || !canUse(f.health, use)) return false
  f.used[item] = (f.used[item] ?? 0) + 1
  applyUse(f.health, use)
  f.using = use.take ?? USE_SEC
  f.healCool = Math.max(HEAL_COOLDOWN, f.using) // пока применяется одно, другое не начать
  return true
}

/** Почему вещь сейчас незачем применять: «Здоровье полное» или «Вы сыты»; null — применить есть смысл. */
export function useRefusal(f: Fight, item: string): 'full_hp' | 'full' | null {
  const use = Object.hasOwn(RESOURCES, item) ? RESOURCES[item as keyof typeof RESOURCES].use : undefined
  if (!use || canUse(f.health, use)) return null
  return use.food ? 'full' : 'full_hp'
}

export const useHeal = (f: Fight, kind: HealKind): boolean => useItem(f, HEAL_ITEM[kind])
export const useSpeed = (f: Fight): number => (f.using > 0 ? USE_SLOW : 1)

/** Что съест кнопка «Поесть»: самое лёгкое, что закрывает нехватку, а нет такого — самое сытное. */
export function pickFood(f: Fight): string | null {
  const need = MAX_FOOD - f.health.food
  const food = Object.values(RESOURCES)
    .filter((r) => r.use?.food && stock(f, r.id) > 0)
    .sort((a, b) => a.use!.food! - b.use!.food!)
  return (food.find((r) => r.use!.food! >= need) ?? food.at(-1))?.id ?? null
}

/** Шаг боя. Возвращает урон по герою за этот шаг. */
export function stepFight(f: Fight, hero: Omit<Hero, 'poisoned'>, dt: number): number {
  f.cool = Math.max(0, f.cool - dt)
  f.healCool = Math.max(0, f.healCool - dt)
  f.using = Math.max(0, f.using - dt)
  tickHealth(f.health, dt)
  if (f.health.hp <= 0) return 0
  tickDirector(f.director, dt)
  const before = f.health.hp
  for (const foe of alive(f)) {
    const def = ENEMIES[foe.kind]
    const spraying = foe.m.mode === 'spray'
    const dmg = stepMachine(foe.m, def, { ...hero, poisoned: f.health.poisonLeft > 0 }, f.director, dt)
    if (foe.m.poison) poison(f.health, foe.m.poison)
    if (!spraying) foe.sprayed = false
    if (dmg <= 0) continue
    // облако жжёт по чуть-чуть каждый кадр: броня стирается от него один раз
    if (spraying && foe.sprayed) { hurt(f.health, damageTaken(def.dmg, armorOf(f.s)) * (dmg / def.dmg)); continue }
    if (spraying) { foe.sprayed = true; hurt(f.health, damageTaken(def.dmg, armorOf(f.s)) * (dmg / def.dmg)) }
    else strikeHero(f.s, f.health, def, dmg)
    f.wear.armor++
    if (spraying) wearArmor(f.s)
  }
  return Math.max(0, before - f.health.hp)
}

export interface FightReport { wear: Fight['wear']; used: Record<string, number>; dead: boolean; /** сколько машин победил */ kills?: number; /** ушёл через меню, а не через выход */ quit?: boolean; /** ретранслятор взят */ took?: boolean; /** сытость на выходе */ food?: number }
export const report = (f: Fight): FightReport => ({ wear: { ...f.wear }, used: { ...f.used }, dead: f.health.hp <= 0, food: f.health.food, kills: f.foes.filter((x) => x.hp <= 0 && !x.asleep).length })
