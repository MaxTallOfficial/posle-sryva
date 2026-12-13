// Вылазка на Свалку техники: бой, обыск и выход; с машинами бой (ТЗ боя §5, Вылазки и бой §15.1). Правила — sim/fight.ts, здесь только 3D и ввод.
// Боевые кнопки и полоски героя рисует HUD интерфейса (CombatHud); клавиатура и мышь работают и без него.
import { ImportMeshAsync } from '@babylonjs/core/Loading/sceneLoader';
import { loop, play, type SoundId } from './audio';
import { foeLoops, foeSounds, isMetal, searchSounds, strikeSounds, useSound } from './sound';
import { Quaternion, Vector3 } from '@babylonjs/core/Maths/math.vector';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { MeshBuilder } from '@babylonjs/core/Meshes/meshBuilder';
import { Mesh } from '@babylonjs/core/Meshes/mesh';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import type { Scene } from '@babylonjs/core/scene';
import mowerUrl from '../../art/export/mower.glb?url';
import relayUrl from '../../art/export/relay_tower.glb?url';
import scrapHeapUrl from '../../art/export/res_pile_scrap.glb?url';
import rubbleUrl from '../../art/export/res_pile_stones.glb?url';
import { Mower, loadMowerFaces } from './mower';
import toolboxUrl from '../../art/export/toolbox_old.glb?url';
import containerUrl from '../../art/export/loot_container.glb?url';
import fuseboxUrl from '../../art/export/loot_fusebox.glb?url';
import cartonsUrl from '../../art/export/loot_boxes.glb?url';
import vanUrl from '../../art/export/dump_van.glb?url';
import evUrl from '../../art/export/dump_ev.glb?url';
import wheelsUrl from '../../art/export/dump_wheels.glb?url';
import fenceUrl from '../../art/export/fence_junkyard.glb?url';
import type { ActionTarget } from './action';
import { RANK, pickTarget } from './sim/pick.ts';
import { LOOT_HINGE } from './motion';
import { hinge, rotated } from './motionMesh';
import gateUrl from '../../art/export/gate_junk_road.glb?url';
import packUrl from '../../art/export/pack_cloth.glb?url';
import { createGround } from './ground';
import type { Hero, Rect } from './hero';
import type { HeroModel } from './heroModel';
import type { Opened } from './saveStore';
import {
  ENEMIES, MAX_HP, HACK_SEC, JUNK_AT, JUNK_NODES, junkLeft, alive, dayTime, makeRelay, stepRelay, type Relay, gearStats, held, makeFight, poisonSpeed, report, slotDurability, stepFight, stock, strike,
  pickFood, useItem, useRefusal, useSpeed, swing, switchWeapon, syncWear, type GearSlot, weaponsToArm, AMMO, HEAL_ITEM, POCKETS, type Fight, type Point,
  ITEM_NAME, LOOT_AFTER, LOOT_SPOTS, canTakeBody, KIT_ID, GEAR_SLOTS, bagUsed, bagSize, entries, type SpotLoot,
  MAX_FOOD, RESOURCES,
} from './sim';

export interface CombatView {
  hp: number; maxHp: number; bleeding: boolean; poisoned: boolean; crouch: boolean;
  weapon: { id: string; durability: number; max: number } | null;
  weapon2: string | null;
  ammo: number | null;
  /** в магазине и его размер; null у ближнего */
  mag: { left: number; size: number } | null;
  heals: { med_bandage: number; med_kit: number };
  /** бодрящие составы в кармане; действие идёт — в buffs с id 'hunger_slow' */
  tonics: number;
  /** всё, что взято в карманы, и сколько осталось */
  pockets: Record<string, number>;
  /** что в каком из 4 карманов; порядок не меняется всю вылазку, null — в карман ничего не брали */
  slots: (string | null)[];
  /** изношенное из надетого с учётом этого боя, самое изношенное первым — для «Что чинить?» */
  worn: { slot: GearSlot; id: string; left: number; max: number }[];
  /** занято и всего мест в рюкзаке */
  bag: [used: number, size: number];
  /** сытость 0–100 */
  food: number;
  /** кнопка «Поесть»: появляется ниже 30, если есть что */
  eat: { id: string; count: number } | null;
  /** баффы и сколько секунд осталось */
  buffs: { id: string; left: number }[];
  target: { name: string; hp: number; maxHp: number } | null;
}
export interface CombatActions { onAttack(): void; /** кнопку удара держат: удары подряд в темпе оружия; отпустили (и pointercancel) — false */ onAttackHold(on: boolean): void; onSwitch(): void; /** нажатие по карману, 0–3 */ onPocket(i: number): void; onCrouch(): void; /** ремнабор на слот */ onKit(slot: GearSlot): void; onEat(): void; /** применить вещь из кармана; отказ — незачем (здоровье полное, сыты) */ onUse(id: string): 'full_hp' | 'full' | null; onLeave(): void; /** открыть рюкзак */ onBag(): void }
export interface CombatHud { set(view: CombatView): void; show(on: boolean): void; /** «Что чинить?» из кармана 0–3: открыть, повторно — закрыть */ repair(pocket: number): void }

export interface SortieDeps {
  scene: Scene;
  canvas: HTMLCanvasElement;
  hero: Hero;
  root: TransformNode;
  model: () => HeroModel | null;
  save: Opened;
  toonify(meshes: AbstractMesh[]): void;
  outline(meshes: AbstractMesh[], group: number, noInner?: boolean): void;
  shadow(mesh: AbstractMesh): void;
  /** ходьба и камера внутри площадки; null — снова двор */
  area(r: Rect | null): void;
  jump(p: Vector3): void;
  /** кадр вылазки (20 м) или двора */
  zoom(sortie: boolean): void;
  homeAt(): Vector3;
  /** убрать или вернуть HUD убежища */
  yardHud(on: boolean): void;
  say(text: string, icon?: string): void;
  /** окно обыска; без него — строка на каждую находку */
  onLoot?(found: SpotLoot, spot?: number): void;
  /** «Обыск» или «Рюкзак» на весь экран: бой стоит (в общем бункере паузы не будет) */
  paused?(): boolean;
  /** рюкзак из HUD боя */
  onBag?(): void;
  /** «Итоги» и «Герой пал»; items — что легло на склад */
  onResult?(r: { items: Partial<Record<string, number>>; dead: boolean; quit: boolean }): void;
  hud?: (actions: CombatActions) => CombatHud;
}

const CENTER = JUNK_AT;
const HALF = 13;
const SPEED = 3.6, CROUCH_SPEED = 1.5;
/** момент попадания после начала замаха, с */
const HIT_AT = { melee: 0.25, gun: 0.08 };
const DEATH_PAUSE = 2.5;
/** звуки (ТЗ звуков, 0.4): крит после удара, пауза между «ай», перезарядка после выстрела, пороги здоровья и сытости */
const CRIT_LAG = 50, HURT_GAP = 500, RELOAD_LAG = 300, LOW_HP = 0.25, HUNGRY = 0.3;
const EAT_BELOW = 30;
/** обыск: копаться столько секунд не дальше LOOT_RADIUS; «Обыскать» видна с LOOT_SHOW (ТЗ кнопки действия 3.1) */
const LOOT_SEC = 2, LOOT_RADIUS = 1.6, LOOT_SHOW = 2.5;
/** номер контура места обыска — LOOT_OUTLINE + номер места (тело — -1): подсветка цели по одному */
const LOOT_OUTLINE = 251;
/** тап по земле не дальше стольких метров от точки обыска — это тап по вещи */
const LOOT_TAP = 0.8;
/** ящики по номерам LOOT_SPOTS после трёх остовов; тело и выход */
/** at — где стоять для обыска; модель и круги коллизии отдельно, если вещь большая */
const BOXES: { at: Point; url: string; yaw: number; model?: Point; y?: number; solid?: (Point & { r: number })[] }[] = [
  { at: { x: CENTER.x - 9, z: CENTER.z - 7 }, url: toolboxUrl, yaw: 0.6 },
  { at: { x: CENTER.x + 8, z: CENTER.z - 8 }, url: toolboxUrl, yaw: -0.5 },
  // электрощит на западном заборе, обыскивают спереди
  { at: { x: CENTER.x - 11.4, z: CENTER.z + 2 }, url: fuseboxUrl, yaw: Math.PI / 2, y: 0.36, model: { x: CENTER.x - 12.5, z: CENTER.z + 2 },
    solid: [{ x: CENTER.x - 12.5, z: CENTER.z + 2, r: 0.5 }] },
  { at: { x: CENTER.x + 10, z: CENTER.z - 1 }, url: cartonsUrl, yaw: -1.4 },
  // морской контейнер лежит вдоль дальнего забора, обыскивают его с длинной стороны
  { at: { x: CENTER.x, z: CENTER.z - 8.4 }, url: containerUrl, yaw: Math.PI / 2, model: { x: CENTER.x, z: CENTER.z - 10.5 },
    solid: [-2, 0, 2].map((dx) => ({ x: CENTER.x + dx, z: CENTER.z - 10.5, r: 1.3 })) },
];
/** остовы и колёса по краям Свалки: декор с кругами коллизии вдоль длинной стороны */
const DECOR = [
  { url: vanUrl, at: { x: CENTER.x - 8.5, z: CENTER.z + 9.5 }, yaw: 0.15, len: 5, r: 1.1 },
  { url: evUrl, at: { x: CENTER.x + 9, z: CENTER.z + 8 }, yaw: -0.6, len: 4, r: 1 },
  { url: wheelsUrl, at: { x: CENTER.x + 11, z: CENTER.z - 6 }, yaw: Math.PI / 2, len: 3, r: 1 },
];
const DECOR_SOLID = DECOR.flatMap((d) => [-1, 0, 1].map((i) => {
  const k = i * (d.len / 2 - d.r);
  return { x: d.at.x + Math.cos(d.yaw) * k, z: d.at.z - Math.sin(d.yaw) * k, r: d.r };
}));
const BODY_AT = { x: CENTER.x - 4, z: CENTER.z + 6 };
const EXIT_AT = { x: CENTER.x, z: CENTER.z + 10.5 };
const EXIT_RADIUS = 1.6;
const BAR_W = 0.8;
const RED = new Color3(1, 0.18, 0.31), AMBER = new Color3(1, 0.71, 0.28);
/** где стоять у ретранслятора (вышка — за спиной, в дальнем углу) и где выходят волны */
const RELAY_AT = { x: CENTER.x - 4.5, z: CENTER.z - 11.5 };
const SPAWNS = [-8, 5.5, 11].map((dx) => ({ x: CENTER.x + dx, z: CENTER.z - 12 }));
const RELAY_RADIUS = 1.8;
const TOWER_AT = { x: RELAY_AT.x, z: RELAY_AT.z - 1.1 };
// косилки стоят выше героя на экране и смотрят от него: можно подкрасться со спины
const FOES = [
  { kind: 'mower' as const, at: { x: CENTER.x + 5.8, z: CENTER.z + 3.5 }, face: { x: 0.7, z: -0.7 } },
  { kind: 'mower' as const, at: { x: CENTER.x + 0.3, z: CENTER.z - 2 }, face: { x: 0.7, z: -0.7 } },
  { kind: 'mower' as const, at: { x: CENTER.x - 6, z: CENTER.z - 5 }, face: { x: 0.7, z: 0.7 } },
];
const TEXT = { win: 'Машины выключены', exit: 'Выход — зелёный круг', full: 'Не влезает', empty: 'Пусто', body: 'Рюкзак снова с вами', dead: 'Героя вырубили', starve: 'Сытость на нуле: здоровье убывает. Пора поесть', noAmmo: 'Нет патронов', broken: 'Оружие сломано', taken: 'Свалка теперь своя. Здесь можно ставить работников', noRepair: 'Чинить нечего' };

interface Body { mower: Mower; bar: TransformNode; fill: Mesh; shown: number; last: number }

export class SortieScene {
  private fight: Fight | null = null;
  private bodies: Body[] = [];
  private faces: Awaited<ReturnType<typeof loadMowerFaces>> | null = null;
  private ready = false;
  private busy = false;
  private hud: CombatHud | null;
  private pending: { target: number; left: number; kind: 'melee' | 'gun' } | null = null;
  /** что было у машин в прошлый кадр — по переменам играют звуки */
  private wasFoes: { mode: string; hp: number }[] = [];
  private hurtAt = 0;
  private hungry = false;
  /** петля копания, пока идёт обыск */
  private rummage: SoundId | null = null;
  private ending = -1;
  private crouch = false;
  private aim: Point | null = null;
  private ground: Mesh | null = null;
  private boxes: TransformNode[] = [];
  /** насколько открыт ящик, 0…1, и его дверцы */
  private opened: number[] = [];
  private flaps: { box: number; node: TransformNode; rest: Quaternion; axis: Vector3; sign: number }[] = [];
  private decor: TransformNode[] = [];
  private bodyBox: TransformNode | null = null;
  private exit: Mesh | null = null;
  private lootBar: { bar: TransformNode; fill: Mesh } | null = null;
  /** обыск по нажатию: куда идём и сколько секунд осталось копаться (on — уже копается) */
  private search: { spot: number; at: Point; left: number; on: boolean } | null = null;
  /** место, которое сейчас предлагает кнопка действия */
  private aimed: string | null = null;
  private holdAttack = false;
  private cleared = false;
  private enteredAt = 0;
  /** что в каком кармане: запоминается на старте, потому что кончившаяся вещь пропадает из sortie.pockets */
  private slots: (string | null)[] = [];

  constructor(private d: SortieDeps) {
    this.hud = d.hud?.({
      onAttack: () => this.attack(),
      onAttackHold: (on) => (this.holdAttack = on),
      onSwitch: () => this.switchWeapon(),
      onPocket: (i) => this.usePocket(i),
      onCrouch: () => this.toggleCrouch(),
      onKit: (slot) => this.useKit(slot),
      onEat: () => this.eat(),
      onUse: (id) => {
        if (!this.fight || this.ending >= 0) return null;
        const why = useRefusal(this.fight, id);
        if (!why) this.use(id);
        return why;
      },
      onLeave: () => this.leave(true),
      onBag: () => this.d.onBag?.(),
    }) ?? null;
    // закрыли или перезагрузили игру посреди боя — это «Уйти»: траты, износ и найденное записываются
    addEventListener('pagehide', (e) => { if (!e.persisted && this.fight) this.leave(true); }, { capture: true }); // раньше отправки очереди в net.ts
    d.scene.onBeforeRenderObservable.add(() => this.update(Math.min(d.scene.getEngine().getDeltaTime() / 1000, 0.1)));
    addEventListener('keydown', (e) => {
      // открыто меню вылазки — удар, аптечки и смена оружия молчат
      if (!this.fight || this.peace || e.repeat || this.d.paused?.() || document.querySelector('.sh-modal:not([hidden])')) return;
      if (e.code === 'Space' || e.code === 'KeyJ') { e.preventDefault(); this.holdAttack = true; this.attack(); }
      else if (e.code === 'KeyQ') this.switchWeapon();
      else if (/^Digit[3-6]$/.test(e.code) && !document.body.classList.contains('cw-open')) this.usePocket(Number(e.code.slice(5)) - 3);
      else if (e.code === 'KeyC') this.toggleCrouch();
      else if (e.code === 'KeyV') this.eat();
    });
    addEventListener('keyup', (e) => { if (e.code === 'Space' || e.code === 'KeyJ') this.holdAttack = false; });
    addEventListener('blur', () => (this.holdAttack = false));
    this.home = document.createElement('button');
    this.home.type = 'button';
    this.home.className = 'sw-go';
    this.home.textContent = 'В убежище';
    this.home.style.cssText = 'position:fixed;top:max(12px,env(safe-area-inset-top));right:max(12px,env(safe-area-inset-right));z-index:6';
    this.home.hidden = true;
    this.home.addEventListener('pointerdown', (e) => e.stopPropagation());
    this.home.addEventListener('click', () => this.leave());
    document.body.append(this.home);
    // мышь: удар в сторону курсора (ходьба — WASD); касания уходят стику как обычно
    d.canvas.addEventListener('pointerdown', (e) => {
      if (!this.fight || this.peace || e.pointerType !== 'mouse' || e.button !== 0) return;
      e.stopImmediatePropagation();
      const ray = d.scene.createPickingRay(d.scene.pointerX, d.scene.pointerY, null, d.scene.activeCamera);
      const t = -ray.origin.y / ray.direction.y;
      this.aim = { x: ray.origin.x + ray.direction.x * t - d.root.position.x, z: ray.origin.z + ray.direction.z * t - d.root.position.z };
      this.attack();
      this.aim = null;
    }, true);
  }

  /** зачистка: пока Свалка чужая */
  private relay: Relay | null = null;
  private relayWave = 0;
  /** мирная поездка на свою Свалку: без боя, сытости и боевого HUD */
  private peace = false;
  private heaps: { id: string; node: TransformNode }[] = [];
  private readonly home: HTMLButtonElement;
  private post: { bar: TransformNode; fill: Mesh; screen: StandardMaterial; root: TransformNode } | null = null;
  private growing = false;

  get active(): boolean { return this.fight !== null; }
  get health() { return this.fight?.health; }
  get crouched(): boolean { return this.fight !== null && this.crouch; }
  /** машины для коллизий героя */
  circles() {
    if (!this.fight) return [];
    return [...DECOR_SOLID, { ...TOWER_AT, r: 0.8 }, ...this.heaps.filter((h) => h.node.isEnabled()).map((h) => ({ x: h.node.position.x, z: h.node.position.z, r: 0.7 })), ...alive(this.fight).map((f) => ({ x: f.m.x, z: f.m.z, r: 0.55 })), ...BOXES.flatMap((b, i) => (this.boxes[i]?.isEnabled() ? b.solid ?? [{ x: b.at.x, z: b.at.z, r: 0.55 }] : []))];
  }

  /** peace — после visit_start (его шлёт окно карты или работников) */
  async enter(peace = false): Promise<void> {
    if (this.fight || this.busy) return;
    this.busy = true;
    try {
      if (!this.ready) await this.load();
      if (peace && !this.d.save.shelter.sortie?.peace) return;
      this.peace = peace;
      if (!peace) {
        for (const a of weaponsToArm(this.d.save.shelter)) this.d.save.act({ t: 'equip', item: a.item as never, slot: a.slot });
        this.d.save.act({ t: 'fight_start' }); // сначала карманы, потом бой считает их
      }
      this.fight = makeFight(this.d.save.shelter, FOES);
      const s = this.d.save.shelter;
      const own = !!s.cleared.junkyard;
      // на своей Свалке от машин остались уснувшие остовы
      if (own) for (const foe of this.fight.foes) { foe.hp = 0; foe.asleep = true; }
      this.relay = own ? null : makeRelay(dayTime(Date.now()).night, RELAY_AT, SPAWNS);
      this.relayWave = 0;
      this.post!.root.setEnabled(true);
      this.post!.bar.setEnabled(false);
      this.post!.screen.emissiveColor = own ? AMBER : RED;
      // выбранное в «Сборах» стоит на своих местах, иначе — в порядке, в котором набрал sim
      const taken: object = s.sortie?.pockets ?? {};
      const chosen = s.pockets ?? [];
      const order = chosen.some(Boolean) ? chosen.map((id) => (id && Object.hasOwn(taken, id) ? id : null)) : Object.keys(taken);
      this.slots = Array.from({ length: POCKETS }, (_, i) => order[i] ?? null);
      // большое не исчезает и после обыска
      // обысканный ящик не исчезает, а стоит открытый
      this.boxes.forEach((b, i) => { b.setEnabled(true); this.opened[i] = s.looted.includes(FOES.length + i) ? 1 : 0; });
      for (const m of this.decor) m.setEnabled(true);
      this.bodyBox?.setEnabled(s.body !== null);
      this.exit?.setEnabled(true);
      this.search = null;
      this.aimed = null;
      this.holdAttack = false;
      this.cleared = own;
      this.enteredAt = performance.now();
      this.fight.foes.forEach((_, i) => this.showFoe(this.fight!, i));
      if (own && !this.heaps.length) await this.loadHeaps();
      this.drawHeaps();
      this.pending = null;
      this.wasFoes = [];
      this.hungry = false;
      this.ending = -1;
      this.crouch = false;
      this.d.hero.stop();
      this.d.area({ x0: CENTER.x - HALF, z0: CENTER.z - HALF, x1: CENTER.x + HALF, z1: CENTER.z + HALF });
      this.d.root.position.set(CENTER.x, 0, CENTER.z + 4);
      this.d.root.rotation.y = Math.PI; // лицом к машинам
      this.d.zoom(true);
      this.d.jump(this.d.root.position);
      this.d.yardHud(false);
      this.hud?.show(!peace);
      this.home.hidden = !peace;
      this.d.say(TEXT.exit);
    } finally {
      this.busy = false;
    }
  }

  /** Домой: потраченное и стёртое уходит одним действием; quit — через меню, найденное остаётся на месте. */
  leave(quit = false): void {
    if (!this.fight) return;
    const dead = this.fight.health.hp <= 0;
    const r = this.d.save.act({ t: 'fight_end', ...report(this.fight), quit, ...(this.relay?.done ? { took: true } : {}) });
    const items = 'items' in r ? r.items : {};
    this.d.save.save();
    this.hush();
    this.search = null;
    this.holdAttack = false;
    if (!dead && !quit && !this.peace) void play('sting_extract');
    this.home.hidden = true;
    for (const h of this.heaps) h.node.setEnabled(false);
    // после мирной поездки «Итогов» нет: забранное уже на складе
    if (this.d.onResult && !this.peace) this.d.onResult({ items, dead, quit });
    else this.sayItems(items);
    this.lootBar?.bar.setEnabled(false);
    this.exit?.setEnabled(false);
    this.bodyBox?.setEnabled(false);
    for (const b of this.boxes) b.setEnabled(false);
    for (const m of this.decor) m.setEnabled(false);
    this.fight = null;
    this.relay = null;
    this.post?.root.setEnabled(false);
    this.post?.bar.setEnabled(false);
    for (const b of this.bodies) { b.mower.setState('idle'); b.mower.holder.setEnabled(false); b.bar.setEnabled(false); }
    this.hud?.show(false);
    this.d.hero.stop();
    this.d.hero.speed = SPEED;
    this.d.area(null);
    this.d.root.position.copyFrom(this.d.homeAt());
    this.d.zoom(false);
    this.d.jump(this.d.root.position);
    this.d.yardHud(true);
  }

  private async load(): Promise<void> {
    const { scene } = this.d;
    this.ground = createGround(scene, { size: HALF * 2 + 14, at: [CENTER.x, CENTER.z], paths: [], patches: [{ x: CENTER.x, z: CENTER.z, r: 6 }] });
    this.d.outline([this.ground], 0);
    const faces = await loadMowerFaces();
    this.faces = faces;
    for (let i = 0; i < FOES.length; i++) await this.addBody();
    this.post = await this.makePost();
    for (const b of BOXES) {
      const box = await this.prop(b.url, b.model ?? b.at, b.yaw, 1, LOOT_OUTLINE + FOES.length + this.boxes.length);
      box.position.y = b.y ?? 0;
      for (const node of box.getDescendants(false) as TransformNode[]) {
        if (!LOOT_HINGE.test(node.name)) continue;
        const rest = node.rotationQuaternion ?? Quaternion.FromEulerVector(node.rotation);
        this.flaps.push({ box: this.boxes.length, node, rest: rest.clone(), ...hinge(node, box) });
      }
      this.boxes.push(box);
    }
    this.bodyBox = await this.prop(packUrl, BODY_AT, 0.9, 1.4, LOOT_OUTLINE - 1);
    // ворота в южной стене за кругом выхода, по сторонам — забор Свалки
    this.decor = [await this.prop(gateUrl, { x: CENTER.x, z: CENTER.z + HALF + 0.6 }, 0, 1), ...(await this.fence())];
    for (const d of DECOR) this.decor.push(await this.prop(d.url, d.at, d.yaw, 1));
    this.lootBar = this.makeBar(FOES.length);
    const mat = new StandardMaterial('sortieExit', scene);
    mat.disableLighting = true;
    mat.emissiveColor = new Color3(0.35, 0.75, 0.3);
    mat.alpha = 0.55;
    this.exit = MeshBuilder.CreateDisc('sortieExit', { radius: EXIT_RADIUS, tessellation: 40 }, scene);
    this.exit.material = mat;
    this.exit.rotation.x = Math.PI / 2;
    this.exit.position.set(EXIT_AT.x, 0.03, EXIT_AT.z);
    this.exit.isPickable = false;
    this.ready = true;
  }

  private async addBody(): Promise<void> {
    const { scene } = this.d;
    const i = this.bodies.length;
    const asset = await ImportMeshAsync(mowerUrl, scene, { pluginExtension: '.glb' });
    this.d.toonify(asset.meshes);
    const mower = new Mower(scene, asset.meshes, asset.transformNodes, this.faces!, i + 2);
    for (const m of asset.meshes) { m.receiveShadows = true; this.d.shadow(m); }
    const isDetail = (m: AbstractMesh) => m.name === 'Details' || m.parent?.name === 'Details';
    const isLoose = (m: AbstractMesh) => m.name === 'Loose' || m.parent?.name === 'Loose';
    const group = i < FOES.length ? LOOT_OUTLINE + i : 1; // машины волн не обыскивают
    this.d.outline(asset.meshes.filter((m) => !isDetail(m) && !isLoose(m)), group);
    this.d.outline(asset.meshes.filter(isDetail), group, true);
    mower.holder.setEnabled(false);
    this.bodies.push({ mower, ...this.makeBar(i), shown: 0, last: 0 });
    this.bodies[i].bar.setEnabled(false);
  }

  /** Поставить модель машины на место; модель волны может ещё грузиться. */
  private showFoe(f: Fight, i: number): void {
    const b = this.bodies[i], foe = f.foes[i];
    if (!b || !foe) return;
    b.mower.holder.setEnabled(true);
    b.mower.setState(foe.hp <= 0 ? 'off' : 'idle');
    b.mower.holder.position.set(foe.m.x, 0, foe.m.z);
    b.mower.holder.rotation.y = Math.atan2(foe.m.face.x, foe.m.face.z);
    b.bar.setEnabled(false);
    b.shown = 0;
    b.last = foe.hp;
  }

  /** Вышка ретранслятора: огонёк на ней красный, пока чужая, и янтарный, когда своя. */
  private async makePost(): Promise<NonNullable<SortieScene['post']>> {
    const root = await this.prop(relayUrl, TOWER_AT, 0, 0.5);
    const screen = new StandardMaterial('relayBeacon', this.d.scene);
    screen.disableLighting = true;
    for (const node of root.getDescendants(false) as TransformNode[]) {
      if (node.name !== 'beacon') continue;
      for (const m of [node, ...node.getChildMeshes()]) if (m instanceof Mesh) m.material = screen;
    }
    root.setEnabled(false);
    return { ...this.makeBar(99), screen, root };
  }

  /** Взлом и волны: шаг симуляции, полоса над стойкой, модели новых машин. */
  private hack(f: Fight, p: Point, dt: number): void {
    const r = this.relay;
    const post = this.post;
    if (!r || !post || r.done) return;
    stepRelay(f, r, Math.hypot(p.x - RELAY_AT.x, p.z - RELAY_AT.z) < RELAY_RADIUS, dt);
    const share = r.hack / HACK_SEC;
    post.bar.setEnabled(r.wave === 0 && r.hack > 0);
    post.bar.position.set(RELAY_AT.x, 1.9, RELAY_AT.z);
    post.fill.scaling.x = Math.max(0.001, Math.min(1, share));
    post.fill.position.x = -(BAR_W * (1 - Math.min(1, share))) / 2;
    // модели волн грузятся заранее, по одной, пока идёт взлом
    const need = FOES.length + r.waves.reduce((a, b) => a + b, 0);
    if (r.hack > 0 && this.bodies.length < need && !this.growing) {
      this.growing = true;
      void this.addBody().then(() => {
        this.growing = false;
        if (this.fight) this.showFoe(this.fight, this.bodies.length - 1);
      });
    }
    if (r.wave !== this.relayWave) {
      for (let i = f.foes.length - r.ids.length; i < f.foes.length; i++) this.showFoe(f, i);
      this.relayWave = r.wave;
      this.d.say(`Волна ${r.wave} из ${r.waves.length}`);
    }
    if (r.done) {
      post.screen.emissiveColor = AMBER;
      this.cleared = true;
      this.d.say(TEXT.taken);
    }
  }

  /** Груды лома и завалы на своей Свалке: модель грузится раз на вид, остальные — копии. */
  private async loadHeaps(): Promise<void> {
    const first = new Map<string, TransformNode>();
    for (const n of JUNK_NODES) {
      const url = n.res === 'res_stone' ? rubbleUrl : scrapHeapUrl;
      const at = { x: CENTER.x + n.at[0], z: CENTER.z + n.at[1] };
      const model = first.get(url);
      let node: TransformNode;
      if (!model) first.set(url, (node = await this.prop(url, at, 0, 1)));
      else {
        node = model.instantiateHierarchy(null, { doNotInstantiate: true })!;
        node.position.set(at.x, 0, at.z);
        const meshes = node.getChildMeshes();
        for (const m of meshes) { m.receiveShadows = true; this.d.shadow(m); }
        this.d.outline(meshes.filter((m) => m.getTotalVertices() > 0), 1);
      }
      node.rotation.y = (n.at[0] * 7 + n.at[1] * 3) % (Math.PI * 2);
      node.setEnabled(false);
      this.heaps.push({ id: n.id, node });
    }
  }

  /** Размер по остатку запаса (100 / 60 / 20 %), пустая исчезает; на чужой Свалке их нет. */
  private drawHeaps(): void {
    const s = this.d.save.shelter;
    for (const h of this.heaps) {
      const share = junkLeft(s, h.id) / JUNK_NODES.find((n) => n.id === h.id)!.stock;
      h.node.setEnabled(!!s.cleared.junkyard && share > 0);
      h.node.scaling.setAll(share > 0.6 ? 1 : share > 0.2 ? 0.75 : 0.55);
    }
  }

  private makeBar(i: number): { bar: TransformNode; fill: Mesh } {
    const { scene } = this.d;
    const bar = new TransformNode(`foeBar${i}`, scene);
    bar.billboardMode = TransformNode.BILLBOARDMODE_ALL;
    const plane = (name: string, w: number, h: number, color: Color3, z: number): Mesh => {
      const m = MeshBuilder.CreatePlane(name, { width: w, height: h }, scene);
      const mat = new StandardMaterial(name, scene);
      mat.disableLighting = true;
      mat.emissiveColor = color;
      m.material = mat;
      m.parent = bar;
      m.position.z = z;
      m.isPickable = false;
      m.renderingGroupId = 1;
      return m;
    };
    plane(`foeBarBack${i}`, BAR_W + 0.04, 0.11, new Color3(0.09, 0.08, 0.07), 0);
    return { bar, fill: plane(`foeBarFill${i}`, BAR_W, 0.07, new Color3(0.86, 0.26, 0.18), -0.005) };
  }

  private async prop(url: string, at: Point, yaw: number, scale: number, group = 1): Promise<TransformNode> {
    const asset = await ImportMeshAsync(url, this.d.scene, { pluginExtension: '.glb' });
    this.d.toonify(asset.meshes);
    const holder = new TransformNode('sortieProp', this.d.scene);
    asset.meshes[0].parent = holder;
    holder.position.set(at.x, 0, at.z);
    holder.rotation.y = yaw;
    holder.scaling.setAll(scale);
    for (const m of asset.meshes) {
      // батареи и лампа ящика с припасами — из обучения
      if (/bat_\d|lamp$/.test(m.name)) m.setEnabled(false);
      m.receiveShadows = true;
      this.d.shadow(m);
    }
    this.d.outline(asset.meshes.filter((m) => m.getTotalVertices() > 0), group);
    return holder;
  }

  /** Забор по краю площадки: секции склеены в одну сетку, чтобы не рисовать полсотни раз. */
  private async fence(): Promise<Mesh[]> {
    const asset = await ImportMeshAsync(fenceUrl, this.d.scene, { pluginExtension: '.glb' });
    this.d.toonify(asset.meshes);
    const parts = asset.meshes.filter((m): m is Mesh => m instanceof Mesh && m.getTotalVertices() > 0);
    const edge = HALF + 0.6;
    /** прогон забора: от a до b по одной координате */
    const run = (from: number, to: number, place: (t: number) => [number, number, number]): Mesh[] => {
      const n = Math.max(1, Math.round((to - from) / 2.5));
      const step = (to - from) / n;
      return Array.from({ length: n }, (_, i) => {
        const [x, z, yaw] = place(from + step * (i + 0.5));
        const holder = new TransformNode('fenceAt', this.d.scene);
        holder.position.set(x, 0, z);
        holder.rotation.y = yaw;
        holder.scaling.x = step / 2.5;
        return parts.map((m) => {
          const copy = m.clone(`fence_${m.name}`, null)!;
          m.computeWorldMatrix(true);
          holder.computeWorldMatrix(true);
          copy.setPreTransformMatrix(m.getWorldMatrix().multiply(holder.getWorldMatrix()));
          return copy;
        });
      }).flat();
    };
    const copies = [
      ...run(-edge, edge, (t) => [CENTER.x + t, CENTER.z - edge, 0]),
      ...run(-edge, -3.1, (t) => [CENTER.x + t, CENTER.z + edge, 0]),
      ...run(3.1, edge, (t) => [CENTER.x + t, CENTER.z + edge, 0]),
      ...run(-edge, edge, (t) => [CENTER.x - edge, CENTER.z + t, Math.PI / 2]),
      ...run(-edge, edge, (t) => [CENTER.x + edge, CENTER.z + t, Math.PI / 2]),
    ];
    return parts.map((part) => {
      const same = copies.filter((c) => c.name === `fence_${part.name}`);
      for (const c of same) {
        // положение секции целиком в preTransform: родитель модели (разворот glTF) уже учтён
        c.parent = null;
        c.position.setAll(0);
        c.rotationQuaternion = null;
        c.rotation.setAll(0);
        c.scaling.setAll(1);
        c.computeWorldMatrix(true);
      }
      const merged = Mesh.MergeMeshes(same, true, true)!;
      merged.isPickable = false;
      merged.receiveShadows = true;
      this.d.shadow(merged);
      this.d.outline([merged], 1);
      part.setEnabled(false);
      return merged;
    });
  }

  private sayItems(items: Partial<Record<string, number>>): void {
    for (const [id, n] of entries(items)) this.d.say(`${ITEM_NAME[id] ?? id} × ${n}`, id);
  }

  /** Что ещё можно обыскать: номер места (-1 — своё тело) и где встать */
  private spots(f: Fight): { spot: number; at: Point }[] {
    const s = this.d.save.shelter;
    const done = s.sortie?.searched ?? [];
    const list: { spot: number; at: Point }[] = canTakeBody(s) ? [{ spot: -1, at: BODY_AT }] : [];
    for (let i = 0; i < LOOT_SPOTS.length; i++) {
      if (done.includes(i) || s.looted.includes(i)) continue;
      const foe = i < FOES.length ? f.foes[i] : null;
      if (foe && foe.hp > 0) continue;
      list.push({ spot: i, at: foe ? foe.m : BOXES[i - FOES.length].at });
    }
    return list;
  }

  /** Место под точкой экрана: по самой вещи или по земле у неё */
  private spotAt(f: Fight, x: number, y: number, ground: Point | null): { spot: number; at: Point } | null {
    const list = this.spots(f).map((s) => ({
      ...s, node: s.spot < 0 ? this.bodyBox : s.spot < FOES.length ? this.bodies[s.spot]?.mower.holder : this.boxes[s.spot - FOES.length],
    }));
    const hit = this.d.scene.pick(x, y, (m) => m.isEnabled() && m.isVisible && list.some((s) => !!s.node && m.isDescendantOf(s.node))).pickedMesh;
    return list.find((s) => !!hit && !!s.node && hit.isDescendantOf(s.node))
      ?? list.find((s) => !!ground && Math.hypot(s.at.x - ground.x, s.at.z - ground.z) < LOOT_TAP) ?? null;
  }

  /** открыто меню или окно, герой пал — действий нет */
  private get handsOff(): boolean {
    return !this.fight || this.ending >= 0 || this.fight.health.hp <= 0 || !!this.d.paused?.() || !!document.querySelector('.sh-modal:not([hidden])');
  }

  /** Цель кнопки действия; under — курсор мыши (вещь под ним важнее автовыбора) */
  target(under: { x: number; y: number } | null = null): ActionTarget | null {
    const f = this.fight;
    if (!f || this.handsOff) return null;
    const p = this.d.root.position;
    const yaw = this.d.root.rotation.y;
    let best: { spot: number; at: Point } | null = under && this.spotAt(f, under.x, under.y, null);
    if (!best) {
      const list = this.spots(f).map((s) => ({
        ...s, id: String(s.spot), rank: s.spot < 0 ? RANK.loot : RANK.search, x: s.at.x, z: s.at.z, edge: Math.hypot(s.at.x - p.x, s.at.z - p.z),
      }));
      best = pickTarget(list, {
        hero: p, face: { x: Math.sin(yaw), z: Math.cos(yaw) }, radius: LOOT_SHOW,
        held: this.search ? String(this.search.spot) : this.aimed, busy: !!this.search,
      });
    }
    this.aimed = best && String(best.spot);
    if (!best) return null;
    const { spot, at } = best;
    const progress = (): number => (this.search?.spot === spot && this.search.on ? 1 - Math.max(0, this.search.left) / LOOT_SEC : 0);
    return {
      kind: spot < 0 ? 'pick' : 'search',
      at: new Vector3(at.x, 1.4, at.z),
      outline: LOOT_OUTLINE + spot,
      get progress() { return progress(); },
      run: () => this.startSearch({ spot, at }),
    };
  }

  /** Тап по ящику, телу или остову — обыскать; false — тап не по ним (начатый обыск брошен) */
  tap(x: number, y: number, ground: Point | null): boolean {
    const near = this.handsOff ? null : this.spotAt(this.fight!, x, y, ground);
    if (near) this.startSearch(near);
    else this.stopSearch();
    return !!near;
  }

  /** Подойти до LOOT_RADIUS; копаться начнёт loot() */
  private startSearch(near: { spot: number; at: Point }): void {
    if (this.handsOff || this.search?.spot === near.spot) return;
    this.stopSearch();
    this.search = { spot: near.spot, at: near.at, left: LOOT_SEC, on: false };
    const p = this.d.root.position;
    if (Math.hypot(near.at.x - p.x, near.at.z - p.z) >= LOOT_RADIUS) this.d.hero.walkTo(new Vector3(near.at.x, 0, near.at.z));
  }

  private stopSearch(): void {
    this.search = null;
    this.dig(null);
    this.lootBar?.bar.setEnabled(false);
  }

  /** Обыск по нажатию: герой дошёл — LOOT_SEC на месте; шаг в сторону бросает начатое. */
  private loot(f: Fight, dt: number): void {
    const bar = this.lootBar;
    const near = this.search;
    if (!bar || !near) return;
    const { hero, root } = this.d;
    const p = root.position;
    const inReach = Math.hypot(near.at.x - p.x, near.at.z - p.z) < LOOT_RADIUS;
    if (!this.spots(f).some((s) => s.spot === near.spot)) return this.stopSearch();
    if (!near.on) {
      // сервер не считает обыск в первые секунды захода
      if (inReach && hero.walking) hero.stop();
      else if (inReach && !hero.isMoving && performance.now() - this.enteredAt >= LOOT_AFTER) {
        near.on = true;
        const s = searchSounds(near.spot < 0 ? undefined : LOOT_SPOTS[near.spot]?.kind);
        if (s.open) void play(s.open);
        this.dig(s.rummage);
      } else if (!inReach && !hero.walking && !hero.isMoving) this.stopSearch(); // не дошёл
      return;
    }
    if (hero.isMoving || !inReach) return this.stopSearch();
    if (this.rummage) loop(this.rummage, true);
    near.left -= dt;
    const share = 1 - Math.max(0, near.left) / LOOT_SEC;
    bar.bar.setEnabled(true);
    bar.bar.position.set(near.at.x, 1.4, near.at.z);
    bar.fill.scaling.x = Math.max(0.001, share);
    bar.fill.position.x = -(BAR_W * (1 - share)) / 2;
    if (near.left > 0) return;
    this.stopSearch();
    const r = near.spot < 0 ? this.d.save.act({ t: 'loot_body' }) : this.d.save.act({ t: 'loot', spot: near.spot });
    if (near.spot < 0) {
      this.bodyBox?.setEnabled(!!this.d.save.shelter.body);
      this.d.say(TEXT.body);
    }
    if (!('items' in r)) return;
    const found: SpotLoot = { items: r.items, full: 'full' in r ? r.full : undefined };
    if (this.d.onLoot) return this.d.onLoot(found, near.spot < 0 ? undefined : near.spot);
    this.sayItems(found.items);
    if (found.full) this.d.say(TEXT.full);
    else if (!entries(found.items).length) this.d.say(TEXT.empty);
  }

  private openBoxes(dt: number): void {
    const s = this.d.save.shelter;
    for (const f of this.flaps) {
      const done = s.looted.includes(FOES.length + f.box) || !!s.sortie?.searched.includes(FOES.length + f.box);
      this.opened[f.box] = Math.min(done ? 1 : 0, (this.opened[f.box] ?? 0) + dt * 2);
      f.node.rotationQuaternion = rotated(f.rest, f.axis, f.sign * this.opened[f.box] * 1.75);
    }
  }

  /** Ремнабор посреди боя; вещь выбирают в «Что чинить?» (ui/repairPick.ts). */
  private useKit(slot: GearSlot): void {
    const f = this.fight;
    if (!f || this.ending >= 0) return;
    const r = this.d.save.act({ t: 'repair_kit', slot, wear: { ...f.wear } });
    if (r.t === 'bad') return;
    syncWear(f, this.d.save.shelter);
  }

  /** Копание при обыске: прежняя петля глохнет. */
  private dig(id: SoundId | null): void {
    if (this.rummage && this.rummage !== id) loop(this.rummage, false);
    this.rummage = id;
    if (id) loop(id, true);
  }

  /** Всё, что крутится в вылазке, — замолчать. */
  private hush(): void {
    this.dig(null);
    for (const id of ['mower_idle', 'mower_move', 'low_hp'] as const) loop(id, false);
  }

  private toggleCrouch(): void {
    this.crouch = !this.crouch;
    void play('hero_crouch');
  }

  private switchWeapon(): void {
    if (this.fight && switchWeapon(this.fight)) void play('weapon_switch');
  }

  /** Съесть или применить — со своим звуком. */
  private use(id: string): void {
    const f = this.fight;
    if (f && useItem(f, id)) void play(useSound(RESOURCES[id as keyof typeof RESOURCES].use!));
  }

  /** Попадание по машине. */
  private hitFoe(kind: 'melee' | 'gun', r: NonNullable<ReturnType<typeof strike>>): void {
    const s = strikeSounds(kind, r);
    for (const id of s.now) void play(id);
    if (s.late) { const late = s.late; setTimeout(() => void play(late), CRIT_LAG); }
  }

  /** Герой и машины по переменам за кадр: урон, низкое здоровье, голод, замахи и моторы. */
  private listen(f: Fight, p: Point, taken: number): void {
    const { hp, food } = f.health;
    const now = performance.now();
    if (taken >= 1 && hp > 0 && now - this.hurtAt > HURT_GAP) {
      this.hurtAt = now;
      const metal = Object.values(f.s.wardrobe.equipped).some((id) => !!id && isMetal(gearStats(id)));
      void play(metal ? 'hero_hurt_metal' : 'hero_hurt');
    }
    loop('low_hp', hp > 0 && hp < MAX_HP * LOW_HP);
    const hungry = food < MAX_FOOD * HUNGRY;
    if (hungry && !this.hungry && hp > 0) void play('hunger');
    this.hungry = hungry;
    f.foes.forEach((foe, i) => {
      const state = { mode: foe.m.mode, hp: foe.hp };
      for (const id of foeSounds(this.wasFoes[i] ?? null, state)) void play(id);
      this.wasFoes[i] = state;
    });
    const motor = foeLoops(f.foes.map((x) => ({ mode: x.m.mode, hp: x.hp, dist: Math.hypot(x.m.x - p.x, x.m.z - p.z) })));
    loop('mower_idle', motor.idle);
    loop('mower_move', motor.move);
  }

  /** Карман: патроны не нажимаются, ремнабор открывает «Что чинить?», остальное применяется. */
  private usePocket(i: number): void {
    const f = this.fight;
    const id = this.slots[i];
    if (!f || this.ending >= 0 || !id || id === AMMO || stock(f, id) < 1) return;
    if (id === KIT_ID) {
      if (this.worn(f).length) this.hud?.repair(i);
      else this.d.say(TEXT.noRepair);
    } else if (!useRefusal(f, id)) this.use(id); // здоровье полное, сыты — вещь не тратится
  }

  /** Прочность — из копии убежища в бою: в ней износ этого боя уже списан (и f.wear тоже). */
  private worn(f: Fight): CombatView['worn'] {
    return GEAR_SLOTS.flatMap((slot) => {
      const id = f.s.wardrobe.equipped[slot];
      const d = slotDurability(f.s, slot);
      return id && d && d.left < d.max ? [{ slot, id, ...d }] : [];
    }).sort((a, b) => a.left / a.max - b.left / b.max);
  }

  private eatView(f: Fight): CombatView['eat'] {
    const id = f.health.food < EAT_BELOW ? pickFood(f) : null;
    return id ? { id, count: stock(f, id) } : null;
  }

  private eat(): void {
    const f = this.fight;
    const id = f && this.ending < 0 ? pickFood(f) : null;
    if (f && id) this.use(id);
  }

  private attack(): void {
    const f = this.fight;
    const model = this.d.model();
    if (!f || !model || this.peace || this.ending >= 0) return;
    const p = this.d.root.position;
    const yaw = this.d.root.rotation.y;
    const r = swing(f, p, this.aim ?? { x: Math.sin(yaw), z: Math.cos(yaw) });
    if (!r.ok) {
      if (r.reason === 'no_ammo') { this.d.say(TEXT.noAmmo); void play('gun_empty'); }
      if (r.reason === 'broken') this.d.say(TEXT.broken);
      // бить нечем — не повторять сообщение каждый кадр
      if (r.reason !== 'cooldown') this.holdAttack = false;
      return;
    }
    // ручной прицел мышью важнее автоприцела
    const dir = this.aim ?? r.dir;
    this.d.root.rotation.y = Math.atan2(dir.x, dir.z);
    model.play(r.kind === 'gun' ? 'shoot_pistol' : 'melee');
    void play(held(f).id.replace(/^wpn_/, 'swing_') as SoundId);
    this.pending = r.target === null ? null : { target: r.target, left: HIT_AT[r.kind], kind: r.kind };
    if (r.kind === 'gun') {
      if (r.target === null) setTimeout(() => void play('bullet_ground'), HIT_AT.gun * 1000);
      if (f.shots === 0) setTimeout(() => void play('reload_zip_revolver'), RELOAD_LAG); // магазин кончился
    }
    if (!held(f).loaner && slotDurability(f.s, f.slot)?.left === 0) void play('tool_break');
  }

  private update(dt: number): void {
    const f = this.fight;
    if (!f) return;
    const p = this.d.root.position;
    if (this.d.paused?.()) {
      this.dig(null);
      this.d.hero.speed = 0;
      return;
    }
    const dead = f.health.hp <= 0;
    this.d.hero.speed = dead ? 0 : (this.crouch ? CROUCH_SPEED : SPEED) * poisonSpeed(f.health) * useSpeed(f);
    if (this.pending && (this.pending.left -= dt) <= 0) {
      const hit = strike(f, this.pending.target, p);
      if (hit) this.hitFoe(this.pending.kind, hit);
      this.pending = null;
    }
    // держат удар — следующий, как только остынет оружие (attack на остывании молчит)
    if (this.holdAttack && !document.querySelector('.sh-modal:not([hidden])')) this.attack();
    this.openBoxes(dt);
    if (this.peace) {
      this.drawHeaps();
      this.bodies.forEach((b, i) => this.drawFoe(f, b, i, dt));
      this.loot(f, dt);
      if (Math.hypot(p.x - EXIT_AT.x, p.z - EXIT_AT.z) < EXIT_RADIUS) this.leave();
      return;
    }
    const fed = f.health.food > 0;
    const taken = stepFight(f, { x: p.x, z: p.z, moving: this.d.hero.isMoving, crouch: this.crouch, visible: !dead }, dt);
    if (taken >= 1 && f.health.hp > 0 && !this.pending) this.d.model()?.play('hit');
    if (fed && f.health.food <= 0) this.d.say(TEXT.starve);
    this.listen(f, p, taken);
    this.hack(f, p, dt);
    this.bodies.forEach((b, i) => this.drawFoe(f, b, i, dt));
    this.hud?.set(this.view(f));
    if (this.ending >= 0) {
      if ((this.ending -= dt) <= 0) this.leave();
    } else if (f.health.hp <= 0) {
      this.ending = DEATH_PAUSE;
      this.stopSearch();
      this.d.model()?.play('knockdown');
      void play('hero_death');
      void play('sting_death');
      this.d.say(TEXT.dead);
    } else {
      if (!this.cleared && !alive(f).length) {
        this.cleared = true;
        this.d.say(TEXT.win);
      }
      this.loot(f, dt);
      if (Math.hypot(p.x - EXIT_AT.x, p.z - EXIT_AT.z) < EXIT_RADIUS) this.leave();
    }
  }

  private drawFoe(f: Fight, b: Body, i: number, dt: number): void {
    const foe = f.foes[i];
    if (!foe) {
      b.mower.setBroken(false, false); // отлетевшее колесо прошлого захода
      b.mower.holder.setEnabled(false);
      b.bar.setEnabled(false);
      return;
    }
    const m = foe.m;
    const { holder } = b.mower;
    const attacking = m.mode === 'windup' || m.mode === 'rush';
    b.mower.setState(foe.hp <= 0 ? 'off' : attacking ? 'angry' : m.mode === 'idle' || m.mode === 'return' ? 'idle' : 'notice');
    holder.position.set(m.x, 0, m.z);
    // в замахе смотрит туда, куда ударит: полоса рывка ложится по этому направлению
    b.mower.target = foe.hp <= 0 ? null : attacking
      ? new Vector3(m.x + m.face.x * 3, 0.5, m.z + m.face.z * 3)
      : new Vector3(this.d.root.position.x, 1.2, this.d.root.position.z);
    b.mower.setBroken(!!m.broken?.sensor, !!m.broken?.drive);
    b.mower.update(dt);
    holder.rotation.y = Math.atan2(m.face.x, m.face.z);
    if (foe.hp < b.last) b.shown = 3;
    b.last = foe.hp;
    b.shown = Math.max(0, b.shown - dt);
    const show = b.shown > 0 && foe.hp > 0;
    b.bar.setEnabled(show);
    if (show) {
      const share = foe.hp / ENEMIES[foe.kind].hp;
      b.bar.position.set(m.x, 1.15, m.z);
      b.fill.scaling.x = share;
      b.fill.position.x = -(BAR_W * (1 - share)) / 2;
    }
  }

  private view(f: Fight): CombatView {
    const { id, loaner } = held(f);
    const d = loaner ? undefined : slotDurability(f.s, f.slot);
    const other = f.s.wardrobe.equipped[f.slot === 'weapon1' ? 'weapon2' : 'weapon1'] ?? null;
    const foe = alive(f).find((x) => x.m.id === f.target);
    return {
      hp: f.health.hp, maxHp: MAX_HP, bleeding: f.health.bleedLeft > 0, poisoned: f.health.poisonLeft > 0, crouch: this.crouch,
      weapon: { id, durability: d?.left ?? 0, max: d?.max ?? 0 },
      weapon2: other,
      ammo: gearStats(id)?.mag === undefined ? null : stock(f, AMMO),
      mag: gearStats(id)?.mag === undefined ? null : { left: gearStats(id)!.mag! - f.shots, size: gearStats(id)!.mag! },
      heals: { med_bandage: stock(f, HEAL_ITEM.bandage), med_kit: stock(f, HEAL_ITEM.medkit) },
      tonics: stock(f, 'med_tonic'),
      pockets: Object.fromEntries(Object.keys(f.s.sortie?.pockets ?? {}).map((id) => [id, stock(f, id)])),
      slots: this.slots,
      worn: this.ending < 0 ? this.worn(f) : [],
      bag: [bagUsed(this.d.save.shelter.sortie?.bag ?? {}), bagSize(this.d.save.shelter)],
      food: f.health.food,
      eat: this.eatView(f),
      buffs: Object.entries(f.health.buffs).map(([id, left]) => ({ id, left: left! })),
      target: foe ? { name: ENEMIES[foe.kind].name, hp: foe.hp, maxHp: ENEMIES[foe.kind].hp } : null,
    };
  }
}
