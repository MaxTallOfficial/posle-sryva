// Вылазка «Полигон»: бой с машинами (ТЗ боя §5, Вылазки и бой §15.1). Правила — sim/fight.ts, здесь только 3D и ввод.
// Боевые кнопки и полоски героя рисует HUD интерфейса (CombatHud); клавиатура и мышь работают и без него.
import { ImportMeshAsync } from '@babylonjs/core/Loading/sceneLoader';
import { Vector3 } from '@babylonjs/core/Maths/math.vector';
import { Color3 } from '@babylonjs/core/Maths/math.color';
import { MeshBuilder } from '@babylonjs/core/Meshes/meshBuilder';
import { Mesh } from '@babylonjs/core/Meshes/mesh';
import { TransformNode } from '@babylonjs/core/Meshes/transformNode';
import { StandardMaterial } from '@babylonjs/core/Materials/standardMaterial';
import type { AbstractMesh } from '@babylonjs/core/Meshes/abstractMesh';
import type { Scene } from '@babylonjs/core/scene';
import mowerUrl from '../../art/export/mower.glb?url';
import { Mower, loadMowerFaces } from './mower';
import { createGround } from './ground';
import type { Hero, Rect } from './hero';
import type { HeroModel } from './heroModel';
import type { Opened } from './saveStore';
import {
  ENEMIES, MAX_HP, alive, gearStats, held, makeFight, poisonSpeed, report, slotDurability, stepFight, stock, strike,
  swing, switchWeapon, useHeal, weaponsToArm, AMMO, HEAL_ITEM, type Fight, type HealKind, type Point,
} from './sim';

export interface CombatView {
  hp: number; maxHp: number; bleeding: boolean; poisoned: boolean; crouch: boolean;
  weapon: { id: string; durability: number; max: number } | null;
  weapon2: string | null;
  ammo: number | null;
  /** в магазине и его размер; null у ближнего */
  mag: { left: number; size: number } | null;
  heals: { med_bandage: number; med_kit: number };
  target: { name: string; hp: number; maxHp: number } | null;
}
export interface CombatActions { onAttack(): void; onSwitch(): void; onHeal(kind: HealKind): void; onCrouch(): void; onLeave(): void }
export interface CombatHud { set(view: CombatView): void; show(on: boolean): void }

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
  say(text: string): void;
  hud?: (actions: CombatActions) => CombatHud;
}

const CENTER = { x: 200, z: 0 };
const HALF = 13;
const SPEED = 3.6, CROUCH_SPEED = 1.5;
/** момент попадания после начала замаха, с */
const HIT_AT = { melee: 0.25, gun: 0.08 };
const WIN_PAUSE = 3, DEATH_PAUSE = 2.5;
const BAR_W = 0.8;
// косилки стоят выше героя на экране и смотрят от него: можно подкрасться со спины
const FOES = [
  { kind: 'mower' as const, at: { x: CENTER.x + 5.8, z: CENTER.z + 3.5 }, face: { x: 0.7, z: -0.7 } },
  { kind: 'mower' as const, at: { x: CENTER.x + 0.3, z: CENTER.z - 2 }, face: { x: 0.7, z: -0.7 } },
];
const TEXT = { win: 'Машины выключены', dead: 'Героя вырубили', noAmmo: 'Нет патронов', broken: 'Оружие сломано' };

interface Body { mower: Mower; bar: TransformNode; fill: Mesh; shown: number; last: number }

export class SortieScene {
  private fight: Fight | null = null;
  private bodies: Body[] = [];
  private ready = false;
  private busy = false;
  private hud: CombatHud | null;
  private pending: { target: number; left: number } | null = null;
  private ending = -1;
  private crouch = false;
  private aim: Point | null = null;
  private ground: Mesh | null = null;

  constructor(private d: SortieDeps) {
    this.hud = d.hud?.({
      onAttack: () => this.attack(),
      onSwitch: () => this.fight && switchWeapon(this.fight),
      onHeal: (k) => this.fight && useHeal(this.fight, k),
      onCrouch: () => (this.crouch = !this.crouch),
      onLeave: () => this.leave(),
    }) ?? null;
    d.scene.onBeforeRenderObservable.add(() => this.update(Math.min(d.scene.getEngine().getDeltaTime() / 1000, 0.1)));
    addEventListener('keydown', (e) => {
      if (!this.fight || e.repeat) return;
      if (e.code === 'Space' || e.code === 'KeyJ') { e.preventDefault(); this.attack(); }
      else if (e.code === 'KeyQ') switchWeapon(this.fight);
      else if (e.code === 'Digit3') useHeal(this.fight, 'bandage');
      else if (e.code === 'Digit4') useHeal(this.fight, 'medkit');
      else if (e.code === 'KeyC') this.crouch = !this.crouch;
      else if (e.code === 'Escape') setTimeout(() => this.leave()); // после всех слушателей, иначе тот же Esc откроет меню
    });
    // мышь: удар в сторону курсора (ходьба — WASD); касания уходят стику как обычно
    d.canvas.addEventListener('pointerdown', (e) => {
      if (!this.fight || e.pointerType !== 'mouse' || e.button !== 0) return;
      e.stopImmediatePropagation();
      const ray = d.scene.createPickingRay(d.scene.pointerX, d.scene.pointerY, null, d.scene.activeCamera);
      const t = -ray.origin.y / ray.direction.y;
      this.aim = { x: ray.origin.x + ray.direction.x * t - d.root.position.x, z: ray.origin.z + ray.direction.z * t - d.root.position.z };
      this.attack();
      this.aim = null;
    }, true);
  }

  get active(): boolean { return this.fight !== null; }
  get health() { return this.fight?.health; }
  /** машины для коллизий героя */
  circles() { return this.fight ? alive(this.fight).map((f) => ({ x: f.m.x, z: f.m.z, r: 0.55 })) : []; }

  async enter(): Promise<void> {
    if (this.fight || this.busy) return;
    this.busy = true;
    try {
      if (!this.ready) await this.load();
      for (const a of weaponsToArm(this.d.save.shelter)) this.d.save.act({ t: 'equip', item: a.item as never, slot: a.slot });
      this.fight = makeFight(this.d.save.shelter, FOES);
      this.bodies.forEach((b, i) => {
        const f = this.fight!.foes[i];
        b.mower.holder.setEnabled(true);
        b.mower.setState('idle');
        b.mower.holder.position.set(f.m.x, 0, f.m.z);
        b.mower.holder.rotation.y = Math.atan2(f.m.face.x, f.m.face.z);
        b.bar.setEnabled(false);
        b.shown = 0;
        b.last = f.hp;
      });
      this.pending = null;
      this.ending = -1;
      this.crouch = false;
      this.d.hero.stop();
      this.d.area({ x0: CENTER.x - HALF, z0: CENTER.z - HALF, x1: CENTER.x + HALF, z1: CENTER.z + HALF });
      this.d.root.position.set(CENTER.x, 0, CENTER.z + 4);
      this.d.root.rotation.y = Math.PI; // лицом к машинам
      this.d.zoom(true);
      this.d.jump(this.d.root.position);
      this.d.yardHud(false);
      this.hud?.show(true);
    } finally {
      this.busy = false;
    }
  }

  /** Домой: потраченное и стёртое уходит одним действием. */
  leave(): void {
    if (!this.fight) return;
    this.d.save.act({ t: 'fight_end', ...report(this.fight) });
    this.fight = null;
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
    for (let i = 0; i < FOES.length; i++) {
      const asset = await ImportMeshAsync(mowerUrl, scene, { pluginExtension: '.glb' });
      this.d.toonify(asset.meshes);
      const mower = new Mower(scene, asset.meshes, asset.transformNodes, faces, i + 2);
      for (const m of asset.meshes) { m.receiveShadows = true; this.d.shadow(m); }
      const isDetail = (m: AbstractMesh) => m.name === 'Details' || m.parent?.name === 'Details';
      const isLoose = (m: AbstractMesh) => m.name === 'Loose' || m.parent?.name === 'Loose';
      this.d.outline(asset.meshes.filter((m) => !isDetail(m) && !isLoose(m)), 1);
      this.d.outline(asset.meshes.filter(isDetail), 1, true);
      this.bodies.push({ mower, ...this.makeBar(i), shown: 0, last: 0 });
    }
    this.ready = true;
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

  private attack(): void {
    const f = this.fight;
    const model = this.d.model();
    if (!f || !model || this.ending >= 0) return;
    const p = this.d.root.position;
    const yaw = this.d.root.rotation.y;
    const r = swing(f, p, this.aim ?? { x: Math.sin(yaw), z: Math.cos(yaw) });
    if (!r.ok) {
      if (r.reason === 'no_ammo') this.d.say(TEXT.noAmmo);
      if (r.reason === 'broken') this.d.say(TEXT.broken);
      return;
    }
    // ручной прицел мышью важнее автоприцела
    const dir = this.aim ?? r.dir;
    this.d.root.rotation.y = Math.atan2(dir.x, dir.z);
    model.play(r.kind === 'gun' ? 'shoot_pistol' : 'melee');
    this.pending = r.target === null ? null : { target: r.target, left: HIT_AT[r.kind] };
  }

  private update(dt: number): void {
    const f = this.fight;
    if (!f) return;
    const p = this.d.root.position;
    const dead = f.health.hp <= 0;
    this.d.hero.speed = dead ? 0 : (this.crouch ? CROUCH_SPEED : SPEED) * poisonSpeed(f.health);
    if (this.pending && (this.pending.left -= dt) <= 0) {
      strike(f, this.pending.target, p);
      this.pending = null;
    }
    const taken = stepFight(f, { x: p.x, z: p.z, moving: this.d.hero.isMoving, crouch: this.crouch, visible: !dead }, dt);
    if (taken >= 1 && f.health.hp > 0 && !this.pending) this.d.model()?.play('hit');
    this.bodies.forEach((b, i) => this.drawFoe(f, b, i, dt));
    this.hud?.set(this.view(f));
    if (this.ending >= 0) {
      if ((this.ending -= dt) <= 0) this.leave();
    } else if (f.health.hp <= 0) {
      this.ending = DEATH_PAUSE;
      this.d.model()?.play('knockdown');
      this.d.say(TEXT.dead);
    } else if (!alive(f).length) {
      this.ending = WIN_PAUSE;
      this.d.say(TEXT.win);
    }
  }

  private drawFoe(f: Fight, b: Body, i: number, dt: number): void {
    const foe = f.foes[i];
    const m = foe.m;
    const { holder } = b.mower;
    const attacking = m.mode === 'windup' || m.mode === 'rush';
    b.mower.setState(foe.hp <= 0 ? 'off' : attacking ? 'angry' : m.mode === 'idle' || m.mode === 'return' ? 'idle' : 'notice');
    holder.position.set(m.x, 0, m.z);
    // в замахе смотрит туда, куда ударит: полоса рывка ложится по этому направлению
    b.mower.target = foe.hp <= 0 ? null : attacking
      ? new Vector3(m.x + m.face.x * 3, 0.5, m.z + m.face.z * 3)
      : new Vector3(this.d.root.position.x, 1.2, this.d.root.position.z);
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
      target: foe ? { name: ENEMIES[foe.kind].name, hp: foe.hp, maxHp: ENEMIES[foe.kind].hp } : null,
    };
  }
}
