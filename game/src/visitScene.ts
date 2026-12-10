// В гостях (ТЗ шага 11, разделы 1 и 4): переход между локациями и двор соседа.
// Чужой двор стоит в той же сцене далеко от своего (FAR): свет, герой, камера и HUD общие, смена — под занавесом.
// Тот же переход потом нужен вылазкам: enter/leave + область ходьбы и камеры.
// Окна (Друзья, HUD в гостях, реплики) — временные, до выбора варианта на холсте «Друзья и гости — шаг 11».
import {
  Color3,
  LoadAssetContainerAsync,
  MeshBuilder,
  StandardMaterial,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type AssetContainer,
  type Scene,
  type ShadowGenerator,
} from '@babylonjs/core';
import { fromBlender } from './look';
import { CELL } from './grid';
import { lookModel } from './gatherScene';
import { CELLS, iconUrl } from './stations';
import { createGround } from './ground';
import type { Hero, Rect } from './hero';
import type { HeroModel } from './heroModel';
import type { Opened } from './saveStore';
import type { GainHud } from './ui/gain';
import type { Outline } from './outline';
import { serverNow } from './net';
import { NEIGHBORS, cladsLeft, currentStep, type NeighborId, type ResourceId } from './sim/index.ts';
import './ui/visit.css';

/** Где стоит чужой двор: далеко на запад от своего (пол своего двора — 100 × 100 м вокруг нуля) */
const FAR = new Vector3(300, 0, 0);
const AREA = 15; // полуширина двора, м (двор 30 × 30)

const BUILDINGS = import.meta.glob<string>(
  '../../art/export/{workbench_3,forge,sawmill_2,garage_1,storage,yard_pole}.glb',
  { query: '?url', import: 'default', eager: true },
);
const OTHER_CELLS: Record<string, [number, number]> = { garage_1: [3, 3], yard_pole: [1, 1] };

// тексты черновые — вычитывает копирайтер (design/Голос игры.md)
export const VT = {
  road: (name: string) => `Дорога к соседу: ${name}`,
  home: 'Дорога домой',
  homeBtn: 'Домой',
  clads: 'Клады',
  dig: 'Копать',
  noShovel: 'Нужна лопата. Сделай на верстаке',
  dug: 'Тут уже копали',
  allDug: 'Все клады выкопаны. Пора домой',
  shovelBroke: 'Лопата сломалась',
  friends: 'Друзья',
  close: 'Закрыть',
  visit: 'В гости',
  todayClads: (n: number) => (n ? `Клады сегодня: ${n}` : 'Клады на сегодня выкопаны'),
  radioOnly: 'На связи по радио',
  noPeople: 'Друзей пока нет. Позвать их можно будет по коду',
  efimWho: 'Дед Ефим',
  efimHello: 'Пришла-таки. Я тут по двору кой-чего прикопал — ищи, где земля блестит. Лопату не сломай.',
  efimDone: 'Ишь, шустрая. Ступай домой, я следом. Везу тебе кое-что.',
  efimGate: 'Принимай. Старый строительный робот, я его перепрошил — будет тебе строить. Края держать надо вместе, одна не вытянешь.',
  ok: 'Ладно',
  thanks: 'Спасибо',
  leaveAsk: 'Уйти домой?',
  stay: 'Остаться',
  builderCame: 'Строитель на месте. Новая цель — станок',
} as const;

export interface VisitDeps {
  scene: Scene;
  shadows: ShadowGenerator;
  outline: Outline;
  toonify(meshes: AbstractMesh[]): void;
  hero: Hero;
  model(): HeroModel | null;
  save: Opened;
  gain: GainHud;
  layer: HTMLElement;
  project(p: Vector3): { x: number; y: number } | null;
  scale(): number;
  /** область ходьбы и камеры: двор гостя или null — снова свой двор */
  area(r: Rect | null): void;
  /** героиня дома: куда её поставить по возвращении */
  homeAt(): Vector3;
  jump(p: Vector3): void;
  /** что-то поменялось в убежище (клады, кредиты) — обучение и HUD */
  changed(): void;
  say(who: string, text: string, button: string, ok: () => void): void;
}

interface Clad {
  key: string;
  at: Vector3;
  shine: AbstractMesh | null;
  mound: AbstractMesh | null;
  jeton: HTMLButtonElement;
}

export class VisitScene {
  /** у кого героиня сейчас; null — дома */
  where: NeighborId | null = null;
  private roots = new Map<NeighborId, TransformNode>();
  private rects = new Map<NeighborId, Rect[]>();
  private clads: Clad[] = [];
  private boxes = new Map<string, Promise<AssetContainer>>();
  private curtain: HTMLElement;
  private hud: HTMLElement;
  private friends: HTMLElement;
  private busy = false;
  private t = 0;
  private greeted = false;

  constructor(private d: VisitDeps) {
    this.curtain = el('div', 'vs-curtain');
    this.curtain.hidden = true;
    this.hud = el('div', 'vs-hud');
    this.hud.hidden = true;
    this.friends = el('div', 'vs-friends');
    this.friends.hidden = true;
    for (const n of [this.hud, this.friends]) n.addEventListener('pointerdown', (e) => e.stopPropagation());
    d.layer.append(this.hud, this.friends);
    document.body.append(this.curtain);
    d.scene.onBeforeRenderObservable.add(() => this.update());
  }

  /** Что мешает ходить в гостях: постройки и деревья двора */
  walls(): Rect[] {
    return this.where ? this.rects.get(this.where) ?? [] : [];
  }

  // ---------- окно «Друзья» ----------
  openFriends() {
    const now = serverNow();
    const s = this.d.save.shelter;
    const row = (id: NeighborId) => {
      const n = NEIGHBORS[id];
      const left = Object.keys(n.clads).length ? cladsLeft(s, id, now).length : -1;
      const sub = left < 0 ? VT.radioOnly : VT.todayClads(left);
      const btn = left < 0 ? '' : `<button type="button" class="j-btn amber" data-go="${id}"><b>${VT.visit}</b></button>`;
      return `<li><span class="vs-av" aria-hidden="true">${n.name.replace('Дед ', '')[0]}</span><div><b>${n.name}</b><small>${n.note}</small><em>${sub}</em></div>${btn}</li>`;
    };
    this.friends.innerHTML = `<div class="vs-card" role="dialog" aria-label="${VT.friends}">
      <header><b>${VT.friends}</b><button type="button" class="vs-x" aria-label="${VT.close}">×</button></header>
      <ul>${(Object.keys(NEIGHBORS) as NeighborId[]).map(row).join('')}</ul>
      <p class="vs-empty">${VT.noPeople}</p></div>`;
    this.friends.hidden = false;
    this.friends.querySelector<HTMLButtonElement>('.vs-x')!.onclick = () => this.closeFriends();
    for (const b of this.friends.querySelectorAll<HTMLButtonElement>('[data-go]')) b.onclick = () => {
      this.closeFriends();
      void this.enter(b.dataset.go as NeighborId);
    };
  }
  closeFriends() {
    this.friends.hidden = true;
  }
  get friendsOpen() {
    return !this.friends.hidden;
  }

  // ---------- переход ----------
  async enter(id: NeighborId) {
    if (this.busy || this.where === id || !NEIGHBORS[id]) return;
    this.busy = true;
    const n = NEIGHBORS[id];
    await this.cover(VT.road(n.name));
    try {
      await this.build(id);
    } catch (e) {
      console.error('[visit] двор не собрался', e);
      await this.uncover();
      this.busy = false;
      return;
    }
    this.where = id;
    this.roots.get(id)!.setEnabled(true);
    this.spawnClads(id);
    const at = this.toScene(n.spawn);
    this.d.hero.stop();
    this.d.hero.position.copyFrom(at);
    this.d.area({ x0: FAR.x - AREA, z0: FAR.z - AREA, x1: FAR.x + AREA, z1: FAR.z + AREA });
    this.d.jump(at);
    document.body.classList.add('visiting');
    this.renderHud();
    this.hud.hidden = false;
    await this.uncover();
    this.busy = false;
    if (id === 'efim' && currentStep(this.d.save.shelter)?.id === 'efim' && !this.greeted) {
      this.greeted = true;
      this.d.say(VT.efimWho, VT.efimHello, VT.ok, () => {});
    }
  }

  /** Esc в гостях: сначала спросить (решение 2026-12-10) */
  askLeave() {
    if (!this.where || this.busy) return;
    if (this.ask) return this.closeAsk();
    const box = el('div', 'vs-ask');
    box.setAttribute('role', 'dialog');
    box.innerHTML = `<b>${VT.leaveAsk}</b><div><button type="button" class="j-btn dark"><b>${VT.stay}</b></button><button type="button" class="j-btn amber"><b>${VT.homeBtn}</b></button></div>`;
    box.addEventListener('pointerdown', (e) => e.stopPropagation());
    const [stay, go] = box.querySelectorAll('button');
    stay.onclick = () => this.closeAsk();
    go.onclick = () => {
      this.closeAsk();
      void this.leave();
    };
    this.d.layer.append(box);
    this.ask = box;
    (go as HTMLButtonElement).focus();
  }
  private ask: HTMLElement | null = null;
  private closeAsk() {
    this.ask?.remove();
    this.ask = null;
  }

  async leave() {
    if (this.busy || !this.where) return;
    this.busy = true;
    this.d.hero.stop();
    await this.cover(VT.home);
    const id = this.where;
    this.clearClads();
    this.roots.get(id)?.setEnabled(false);
    this.where = null;
    this.hud.hidden = true;
    document.body.classList.remove('visiting');
    const home = this.d.homeAt();
    this.d.hero.position.copyFrom(home);
    this.d.area(null);
    this.d.jump(home);
    await this.uncover();
    this.busy = false;
    this.d.changed();
  }

  private cover(text: string) {
    this.curtain.innerHTML = `<p>${text}</p><i aria-hidden="true"></i>`;
    this.curtain.hidden = false;
    // кадр на появление: класс после показа — иначе переход прозрачности не сыграет
    return new Promise<void>((ok) => requestAnimationFrame(() => {
      this.curtain.classList.add('on');
      setTimeout(ok, 380);
    }));
  }
  private uncover() {
    this.curtain.classList.remove('on');
    return new Promise<void>((ok) => setTimeout(() => {
      this.curtain.hidden = true;
      ok();
    }, 380));
  }

  // ---------- двор ----------
  private toScene(p: readonly [number, number]) {
    return new Vector3(...fromBlender(p[0], p[1], 0)).addInPlace(FAR);
  }

  private load(url: string) {
    let b = this.boxes.get(url);
    if (!b) {
      b = LoadAssetContainerAsync(url, this.d.scene, { pluginExtension: '.glb' }).then((c) => {
        this.d.toonify(c.meshes);
        return c;
      });
      this.boxes.set(url, b);
    }
    return b;
  }

  private async build(id: NeighborId) {
    if (this.roots.has(id)) return;
    const n = NEIGHBORS[id];
    const root = new TransformNode('visit.' + id, this.d.scene);
    root.setEnabled(false);
    const ground = createGround(this.d.scene, {
      size: AREA * 2 + 30, at: [FAR.x, FAR.z],
      paths: [
        { pts: [[FAR.x, FAR.z + 14], [FAR.x, FAR.z + 4], [FAR.x - 3, FAR.z - 2]], width: 1.6 },
        { pts: [[FAR.x - 30, FAR.z + 13], [FAR.x + 30, FAR.z + 13]], width: 2.6, gravel: 0.9 },
      ],
      patches: [{ x: FAR.x - 2, z: FAR.z - 1, r: 2.4 }, { x: FAR.x + 6, z: FAR.z - 4, r: 1.6 }],
    });
    ground.parent = root;
    ground.position.set(FAR.x, 0, FAR.z);
    this.d.outline.add([ground], 0);
    const rects: Rect[] = [];
    await Promise.all(n.props.map(async (p, i) => {
      const holder = new TransformNode(`visit.${id}.${i}`, this.d.scene);
      holder.parent = root;
      holder.position.copyFrom(this.toScene(p.at));
      holder.rotation.y = (-p.yaw * Math.PI) / 180;
      const building = BUILDINGS[`../../art/export/${p.model}.glb`];
      const look = building ? undefined : lookModel(p.model);
      let cells: [number, number] = [1, 1];
      if (building) {
        const box = await this.load(building);
        const inst = box.instantiateModelsToScene((nm) => nm, false, { doNotInstantiate: true });
        for (const r of inst.rootNodes) r.parent = holder;
        cells = CELLS[p.model.replace(/_\d+$/, '') as keyof typeof CELLS] ?? OTHER_CELLS[p.model] ?? [2, 2];
      } else if (look) {
        const box = await this.load(look.url);
        const top = box.rootNodes[0] as TransformNode;
        const proto = top.getChildTransformNodes(true).find((nd) => nd.name === look.root);
        if (!proto) return;
        const axes = new TransformNode(holder.name + '.axes', this.d.scene);
        axes.parent = holder;
        axes.rotationQuaternion = top.rotationQuaternion?.clone() ?? null;
        axes.scaling.copyFrom(top.scaling).scaleInPlace(look.scale);
        proto.instantiateHierarchy(axes, { doNotInstantiate: true }, (src, copy) => { copy.name = src.name; });
        for (const nd of [...axes.getChildTransformNodes(false), ...axes.getChildMeshes(false)]) {
          if (/^(Body_cracked|Body_broken|Chunk_\d+|fx_\w+)$/.test(nd.name) || look.hide.includes(nd.name)) nd.setEnabled(false);
          if (nd.name === 'Crown_hull') (nd as AbstractMesh).visibility = 0;
        }
        cells = look.cells;
      } else {
        console.warn('[visit] нет модели', p.model);
        return;
      }
      const meshes = holder.getChildMeshes(false).filter((m) => m.getTotalVertices() > 0);
      for (const m of meshes) {
        m.receiveShadows = true;
        this.d.shadows.addShadowCaster(m, false);
        m.isPickable = false;
      }
      this.d.outline.add(meshes.filter((m) => m.name !== 'Crown' && m.name !== 'Leaves'), 1);
      // площадка по клеткам, поворот на 90° меняет стороны; клетки ужаты, как дома (Камера и сетка 4)
      const turned = Math.round(p.yaw / 90) % 2 !== 0;
      const [w, dd] = turned ? [cells[1], cells[0]] : cells;
      const hw = (w * CELL) / 2 - 0.15, hd = (dd * CELL) / 2 - 0.15;
      const c = holder.position;
      rects.push({ x0: c.x - hw, z0: c.z - hd, x1: c.x + hw, z1: c.z + hd });
    }));
    this.roots.set(id, root);
    this.rects.set(id, rects);
  }

  // ---------- клады ----------
  private spawnClads(id: NeighborId) {
    this.clearClads();
    const n = NEIGHBORS[id];
    const left = new Set(cladsLeft(this.d.save.shelter, id, serverNow()));
    for (const [key, def] of Object.entries(n.clads)) {
      const at = this.toScene(def.at);
      const jeton = document.createElement('button');
      jeton.type = 'button';
      jeton.className = 'vs-clad';
      jeton.setAttribute('aria-label', `${VT.dig}: ${def.under}`);
      jeton.innerHTML = `<img src="${iconUrl('tool_shovel_wood') ?? ''}" alt="">`;
      jeton.addEventListener('pointerdown', (e) => e.stopPropagation());
      this.d.layer.prepend(jeton);
      const c: Clad = { key, at, shine: null, mound: null, jeton };
      jeton.onclick = () => this.dig(c);
      if (left.has(key)) c.shine = this.shine(at);
      else this.mound(c);
      this.clads.push(c);
    }
  }

  private clearClads() {
    for (const c of this.clads) {
      c.shine?.dispose();
      c.mound?.dispose();
      c.jeton.remove();
    }
    this.clads = [];
  }

  /** Блеск на земле: тёплое пятно, которое дышит (Друзья 3: «место блестит») */
  private shine(at: Vector3) {
    const m = MeshBuilder.CreateDisc('clad.shine', { radius: 0.35, tessellation: 24 }, this.d.scene);
    m.rotation.x = Math.PI / 2;
    m.position.set(at.x, 0.03, at.z);
    const mat = new StandardMaterial('clad.shine', this.d.scene);
    mat.emissiveColor = new Color3(1, 0.78, 0.32);
    mat.disableLighting = true;
    mat.alpha = 0.55;
    m.material = mat;
    m.isPickable = false;
    return m;
  }

  private mound(c: Clad) {
    c.shine?.dispose();
    c.shine = null;
    const m = MeshBuilder.CreateSphere('clad.mound', { diameter: 0.7, segments: 8 }, this.d.scene);
    m.scaling.y = 0.25;
    m.position.set(c.at.x + 0.25, 0.02, c.at.z);
    const mat = new StandardMaterial('clad.mound', this.d.scene);
    mat.diffuseColor = new Color3(0.36, 0.26, 0.17);
    mat.specularColor = Color3.Black();
    m.material = mat;
    m.isPickable = false;
    m.receiveShadows = true;
    c.mound = m;
    c.jeton.hidden = true;
  }

  /** Подойти к кладу на расстояние лопаты, вскопать (клип dig), по удару — действие */
  private dig(c: Clad) {
    if (!this.where || this.busy) return;
    const id = this.where;
    if (c.mound) return this.d.gain.say(VT.dug);
    // героиня встаёт сбоку от клада: лопата в 0,7 м от ног
    const p = this.d.hero.position;
    const dir = new Vector3(p.x - c.at.x, 0, p.z - c.at.z);
    if (dir.lengthSquared() < 1e-4) dir.set(0, 0, 1);
    const stand = c.at.add(dir.normalize().scale(0.7));
    this.busy = true;
    this.d.hero.walkTo(stand, () => {
      const m = this.d.model();
      const finish = () => {
        this.busy = false;
        const r = this.d.save.act({ t: 'clad', nb: id, clad: c.key });
        if (r.t !== 'clad') return;
        if (!r.ok) {
          this.d.gain.say(r.reason === 'no_shovel' ? VT.noShovel : VT.dug);
          return;
        }
        this.mound(c);
        const s = this.d.save.shelter;
        for (const [res, k] of Object.entries(r.items) as [ResourceId, number][]) this.d.gain.gain(res, k, s.storage.count(res));
        if (r.credits) this.d.gain.say(`+${r.credits} ¢`, 'coin');
        if (r.toolBroke) this.d.gain.say(VT.shovelBroke);
        this.d.save.save();
        this.renderHud();
        this.d.changed();
        if (r.left === 0) {
          const tut = id === 'efim' && currentStep(s)?.id === 'builder';
          if (tut) this.d.say(VT.efimWho, VT.efimDone, VT.homeBtn, () => void this.leave());
          else this.d.gain.say(VT.allDug);
        }
      };
      if (!m || !m.clips.dig) return finish();
      m.put('stow');
      m.play('dig', { repeat: 1, onHit: finish });
    }, c.at);
    // не дошла (путь занят) — снять занятость через пару секунд
    setTimeout(() => (this.busy = false), 4000);
  }

  /** E в гостях: ближайший невыкопанный клад */
  digNearest(): boolean {
    if (!this.where) return false;
    const p = this.d.hero.position;
    const c = this.clads.filter((k) => !k.mound).sort((a, b) => Vector3.DistanceSquared(a.at, p) - Vector3.DistanceSquared(b.at, p))[0];
    if (c && Vector3.Distance(c.at, p) < 3) this.dig(c);
    return true;
  }

  private renderHud() {
    if (!this.where) return;
    const n = NEIGHBORS[this.where];
    const total = Object.keys(n.clads).length;
    const dug = total - cladsLeft(this.d.save.shelter, this.where, serverNow()).length;
    this.hud.innerHTML = `<b>${n.name}</b><span class="vs-count" aria-label="${VT.clads}: ${dug} из ${total}">${VT.clads} ${dug}/${total}</span>
      <button type="button" class="j-btn ${dug === total ? 'amber' : 'dark'}"><b>${VT.homeBtn}</b></button>`;
    this.hud.querySelector('button')!.onclick = () => void this.leave();
  }

  private update() {
    if (!this.where) return;
    this.t += this.d.scene.getEngine().getDeltaTime() / 1000;
    const k = this.d.scale();
    for (const c of this.clads) {
      if (c.shine) {
        const a = 0.35 + 0.25 * Math.sin(this.t * 3);
        (c.shine.material as StandardMaterial).alpha = a;
        c.shine.scaling.setAll(1 + 0.12 * Math.sin(this.t * 3));
      }
      if (c.jeton.hidden) continue;
      const scr = this.d.project(c.at.add(new Vector3(0, 0.6, 0)));
      c.jeton.style.visibility = scr ? '' : 'hidden';
      if (scr) c.jeton.style.transform = `translate(${scr.x}px, ${scr.y}px) scale(${k})`;
    }
  }
}

function el(tag: string, cls: string) {
  const e = document.createElement(tag);
  e.className = cls;
  return e;
}
