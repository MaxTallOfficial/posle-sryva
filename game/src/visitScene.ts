// В гостях (ТЗ шага 11, разделы 1 и 4): переход между локациями и двор соседа.
// Чужой двор стоит в той же сцене далеко от своего (FAR): свет, герой, камера и HUD общие, смена — под занавесом.
// Тот же переход потом нужен вылазкам: enter/leave + область ходьбы и камеры.
// Окна — по макету C2 «Журнал на краю» (решение 2026-12-10): карта края в «Друзьях», в гостях интерфейс только по краям.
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
import { play } from './audio';
import type { GainHud } from './ui/gain';
import type { Outline } from './outline';
import { serverNow } from './net';
import { ITEM_NAME, NEIGHBORS, cladsLeft, currentStep, type NeighborId, type ResourceId } from './sim/index.ts';
import { device } from './device';
import { ui } from './ui/hudIcons';
import { esc, plate } from './ui/sortieKit';
import { createFriendsWindow, type FriendRow } from './ui/friends';
import './ui/visit.css';
import { VERB } from './action';
import { sideAction } from './ui/actionButton';

/** Где стоит чужой двор: далеко на запад от своего (пол своего двора — 100 × 100 м вокруг нуля) */
const FAR = new Vector3(300, 0, 0);
const AREA = 15; // полуширина двора, м (двор 30 × 30)

const BUILDINGS = import.meta.glob<string>(
  '../../art/export/{workbench_3,forge,sawmill_2,garage_1,storage,yard_pole}.glb',
  { query: '?url', import: 'default', eager: true },
);
const OTHER_CELLS: Record<string, [number, number]> = { garage_1: [3, 3], yard_pole: [1, 1] };

/** метка клада: кружок с сундуком (макет C_s_neighbor) */
const CLAD = '<svg width="32" height="32" viewBox="0 0 32 32" aria-hidden="true"><circle cx="16" cy="16" r="15" fill="#FFC24D" stroke="#0A0E13" stroke-width="2"/><g transform="translate(6 6)"><path d="M3 9a7 5 0 0 1 14 0z" fill="#0A0E13"/><path d="M3 10.5h14V16H3z" fill="#0A0E13"/><path d="M8.6 9h2.8v4H8.6z" fill="#FFC24D"/></g></svg>';

// тексты черновые — вычитывает копирайтер (design/Голос игры.md)
export const VT = {
  road: (name: string) => `Дорога к соседу: ${name}`,
  home: 'Дорога домой',
  homeBtn: 'Домой',
  clads: 'Клады',
  noShovel: 'Нужна лопата. Сделай на верстаке',
  dug: 'Тут уже копали',
  allDug: 'Все клады выкопаны. Новые — завтра',
  shovelBroke: 'Лопата сломалась',
  friends: 'Друзья',
  close: 'Закрыть',
  visit: 'В гости',
  todayClads: (n: number) => (n ? `Клады сегодня: ${n}` : 'Приходи завтра'),
  radioOnly: 'На связи по радио',
  noPeople: 'Друзей пока нет. Позвать их можно будет по коду',
  efimWho: 'Дед Ефим',
  efimHello: 'А, гости. Я тут по двору кой-чего прикопал — ищи, где земля блестит. Лопату не сломай.',
  efimDone: 'Ишь, быстро-то как. Ступай домой, я следом. Везу тебе кое-что.',
  efimGate: 'Принимай. Старый строительный робот, я его перепрошил — будет тебе строить. Края держать надо вместе, в одиночку не вытянешь.',
  ok: 'Ладно',
  thanks: 'Спасибо',
  leaveAsk: 'Уйти домой?',
  stay: 'Остаться',
  builderCame: 'Строитель на месте. Новая цель — станок',
  cladsToday: 'Клады сегодня',
  onAir: 'на связи',
  atName: { efim: 'У Деда Ефима', mira: 'У Миры' } as Record<string, string>,
  dugOf: (dug: number, total: number) => `Выкопано ${dug} из ${total}`,
  /** «Уйти домой?», когда выкопаны не все клады: сколько ещё в земле (выкопано 0; остался 1; 2–4; 5+) */
  leaveLeft: (dug: number, total: number) => {
    const left = total - dug;
    const word = left % 10 === 1 && left % 100 !== 11 ? 'клад' : left % 10 >= 2 && left % 10 <= 4 && (left % 100 < 10 || left % 100 >= 20) ? 'клада' : 'кладов';
    if (left === 1) return dug ? 'Остался последний клад. Подождёт до конца дня.' : 'Клад ещё в земле. Подождёт до конца дня.';
    return dug
      ? `В земле ещё ${left} ${word}. Подождут до конца дня.`
      : `Все ${left} ${word} ещё в земле. Подождут до конца дня.`;
  },
  finds: 'Находки',
  inStore: 'на\u00a0складе',
  credits: 'кредиты',
  hoverDig: 'подойти и копать',
  cladAria: 'Клад: подойти и копать',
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

/** Где сосед на карте края (координаты макета 712 × 262) и его знак; сосед из мода без места встаёт в свободный ряд */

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
  private friends: ReturnType<typeof createFriendsWindow>;
  private busy = false;
  private t = 0;
  private greeted = false;
  /** выбранный на карте сосед */
  /** находки этого захода: для гнёзд жетона и полосы «Находки» */
  private finds: { id: string; n: number }[] = [];
  private tip: HTMLElement;

  constructor(private d: VisitDeps) {
    this.curtain = el('div', 'vs-curtain');
    this.curtain.hidden = true;
    this.hud = el('div', 'hh vs-hud ui-kit');
    this.hud.hidden = true;
    this.tip = el('div', 'vs-tip');
    this.tip.hidden = true;
    this.hud.addEventListener('pointerdown', (e) => e.stopPropagation());
    d.layer.append(this.hud, this.tip);
    this.friends = createFriendsWindow(d.layer, VT, { rows: () => this.rows(), credits: () => this.d.save.shelter.credits, visit: (id) => this.goVisit(id as NeighborId) });
    // Enter на ПК — «В гости» выбранного соседа
    addEventListener('keydown', (e) => {
      const pick = this.friends.picked as NeighborId | null;
      if (e.code === 'Enter' && this.friendsOpen && pick && this.canVisit(pick)) {
        e.preventDefault();
        this.goVisit(pick);
      }
    });
    document.body.append(this.curtain);
    d.scene.onBeforeRenderObservable.add(() => this.update());
    // «Копать» — та же кнопка действия и бирка «[E]», что дома (ТЗ «кнопка действия» 3.9)
    sideAction({ current: () => this.cladAction(), press: () => this.digNearest(true), release: () => {} });
  }

  /** Что мешает ходить в гостях: постройки и деревья двора */
  walls(): Rect[] {
    return this.where ? this.rects.get(this.where) ?? [] : [];
  }

  // ---------- окно «Друзья» ----------
  private left(id: NeighborId) {
    return Object.keys(NEIGHBORS[id].clads).length ? cladsLeft(this.d.save.shelter, id, serverNow()).length : -1;
  }
  private canVisit(id: NeighborId) {
    return this.left(id) >= 0;
  }
  private rows(): FriendRow[] {
    return (Object.keys(NEIGHBORS) as NeighborId[]).map((id) => ({ id, name: NEIGHBORS[id].name, note: NEIGHBORS[id].note, left: this.left(id) }));
  }

  openFriends() {
    this.friends.open();
  }
  private goVisit(id: NeighborId) {
    if (this.left(id) <= 0) return;
    this.closeFriends();
    void this.enter(id);
  }
  closeFriends() {
    this.friends.close();
  }
  get friendsOpen() {
    return this.friends.isOpen;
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
    this.finds = [];
    this.renderHud();
    this.hud.hidden = false;
    await this.uncover();
    this.busy = false;
    if (id === 'efim' && currentStep(this.d.save.shelter)?.id === 'efim' && !this.greeted) {
      this.greeted = true;
      this.d.say(VT.efimWho, VT.efimHello, VT.ok, () => {});
    }
  }

  /** «Домой» и Esc в гостях: сначала спросить (решение 2026-12-10); все клады выкопаны — кнопка уводит сразу */
  askLeave(fromButton = false) {
    if (!this.where || this.busy) return;
    if (this.ask) return this.closeAsk();
    const { dug, total } = this.count();
    if (fromButton && dug === total) return void this.leave();
    const box = el('div', 'vs-ask ui-kit');
    box.innerHTML = `<div class="wk-veil"><div class="wk-dialog" role="alertdialog" aria-label="${VT.leaveAsk}">
      <b>${VT.leaveAsk}</b><p>${dug === total ? VT.allDug : VT.leaveLeft(dug, total)}</p>
      <div><button type="button" class="sw-no">${VT.homeBtn}</button><button type="button" class="sw-go">${VT.stay}<kbd>Esc</kbd></button></div></div></div>`;
    box.addEventListener('pointerdown', (e) => e.stopPropagation());
    const veil = box.firstElementChild!;
    veil.addEventListener('click', (e) => e.target === veil && this.closeAsk());
    const [go, stay] = box.querySelectorAll('button');
    stay.onclick = () => this.closeAsk();
    go.onclick = () => {
      this.closeAsk();
      void this.leave();
    };
    this.d.layer.append(box);
    this.ask = box;
    stay.focus(); // по умолчанию выделена одна кнопка — та, что не уводит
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
    this.tip.hidden = true;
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
      jeton.setAttribute('aria-label', VT.cladAria);
      jeton.innerHTML = CLAD;
      jeton.addEventListener('pointerdown', (e) => e.stopPropagation());
      // ПК: подсказка у курсора «ЛКМ подойти и копать»
      jeton.addEventListener('pointerenter', () => {
        if (device.touch) return;
        this.tip.innerHTML = `<kbd>ЛКМ</kbd><span>${VT.hoverDig}</span>`;
        this.tip.hidden = false;
        this.tipFor = c;
      });
      jeton.addEventListener('pointerleave', () => {
        this.tip.hidden = true;
        this.tipFor = null;
      });
      this.d.layer.prepend(jeton);
      const c: Clad = { key, at, shine: null, mound: null, jeton };
      jeton.onclick = () => this.dig(c);
      if (!left.has(key)) this.mound(c);
      this.clads.push(c);
    }
  }

  private tipFor: Clad | null = null;

  private clearClads() {
    for (const c of this.clads) {
      c.shine?.dispose();
      c.mound?.dispose();
      c.jeton.remove();
    }
    this.clads = [];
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
    if (this.tipFor === c) this.tip.hidden = true;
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
        // находка: плашка под шапкой и полоса «Находки»
        const got: { id: string; n: number }[] = [];
        if (r.credits) got.push({ id: 'credits', n: r.credits });
        for (const [res, k] of Object.entries(r.items) as [ResourceId, number][]) got.push({ id: res, n: k });
        for (const g of got) {
          const was = this.finds.find((f) => f.id === g.id);
          if (was) was.n += g.n;
          else this.finds.push({ ...g });
        }
        this.sayFind(got);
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
      m.play('dig', { repeat: 1, onSwing: () => void play('swing_shovel'), onHit: () => { void play('hit_earth'); finish(); } });
    }, c.at);
    // не дошла (путь занят) — снять занятость через пару секунд
    setTimeout(() => (this.busy = false), 4000);
  }

  /** Клад под кнопкой действия: ближайший невыкопанный не дальше 3 м; все выкопаны — кнопки нет */
  private cladAction() {
    if (!this.where || this.ask) return null;
    const p = this.d.hero.position;
    let near: Clad | null = null, best = 3;
    for (const c of this.clads) {
      const far = c.mound ? Infinity : Vector3.Distance(c.at, p);
      if (far < best) [near, best] = [c, far];
    }
    // бирка «[E]» — над меткой клада, а не на ней
    return near && { verb: VERB.dig, kind: 'dig' as const, progress: 0, at: this.d.project(near.at.add(new Vector3(0, 1, 0))) };
  }

  /** E и «Копать»: ближайший невыкопанный клад; anywhere — в любом месте двора, иначе рядом (3 м) */
  digNearest(anywhere = false): boolean {
    // открыт вопрос «Уйти домой?» — под ним не копаем
    if (!this.where || this.ask) return false;
    const p = this.d.hero.position;
    const c = this.clads.filter((k) => !k.mound).sort((a, b) => Vector3.DistanceSquared(a.at, p) - Vector3.DistanceSquared(b.at, p))[0];
    if (!c) this.d.gain.say(VT.allDug);
    else if (anywhere || Vector3.Distance(c.at, p) < 3) this.dig(c);
    return true;
  }

  private count() {
    const n = NEIGHBORS[this.where!];
    const total = Object.keys(n.clads).length;
    return { total, dug: total - cladsLeft(this.d.save.shelter, this.where!, serverNow()).length };
  }

  private nameOf(id: string) {
    if (id === 'credits') return VT.credits;
    // строчной — только первая буква: «Каркас I» → «каркас I»
    const n = ITEM_NAME[id as ResourceId] ?? id;
    return n[0].toLowerCase() + n.slice(1);
  }

  private sayFind(got: { id: string; n: number }[]) {
    const g = got[0];
    if (!g) return;
    this.d.gain.say(`+${g.n} ${this.nameOf(g.id)}${got.length > 1 ? ` и ещё ${got.length - 1}` : ''}`, g.id === 'credits' ? 'coin' : g.id);
  }

  /** HUD гостя: слева «У кого · Клады N / M», справа «Домой»; все выкопаны — полоса «Находки» */
  private renderHud() {
    if (!this.where) return;
    const id = this.where;
    const { dug, total } = this.count();
    const done = dug === total;
    const at = VT.atName[id] ?? NEIGHBORS[id].name;
    const d = { save: this.d.save, icon: (i: string) => iconUrl(i) };
    const coins = (n: number) => `<span class="sw-plate" role="img" aria-label="${VT.credits}, ${n}" data-n="${n}" style="--cell:44px;--img:28px;--q:var(--ui-coin);--d:0">${ui('coin', 28)}</span>`;
    const strip = done && this.finds.length
      ? `<div class="vs-finds" role="group" aria-label="${VT.finds}"><span class="vs-fl"><b>${VT.finds}</b><small>${VT.inStore}</small></span>${this.finds.slice(0, 4)
          .map((f) => (f.id === 'credits' ? coins(f.n) : plate(d, f.id, f.n, 44, 32))).join('')}</div>`
      : '';
    this.hud.innerHTML = `<div class="hh-top" role="status" aria-label="${esc(at)}, ${VT.clads.toLowerCase()} ${dug} из ${total}">
        <span class="vs-who">${esc(at)}</span><i></i><span class="vs-count">${VT.clads} <b>${dug}&nbsp;/ ${total}</b></span>
      </div>
      <button type="button" class="vs-home${done ? ' done' : ''}">${VT.homeBtn}</button>${strip}`;
    // все клады найдены: меток на земле нет
    if (done) {
      for (const c of this.clads) c.jeton.hidden = true;
      this.tip.hidden = true;
    }
    this.hud.querySelector<HTMLButtonElement>('.vs-home')!.onclick = () => this.askLeave(true);
  }

  private update() {
    if (!this.where) return;
    this.t += this.d.scene.getEngine().getDeltaTime() / 1000;
    const k = this.d.scale();
    for (const c of this.clads) {
      if (c.jeton.hidden) continue;
      // метка лежит на земле: точка клада — центр эллипса
      const scr = this.d.project(c.at);
      c.jeton.style.visibility = scr ? '' : 'hidden';
      if (scr) c.jeton.style.transform = `translate(${scr.x}px, ${scr.y}px) scale(${k})`;
      if (scr && this.tipFor === c) this.tip.style.transform = `translate(${scr.x}px, ${scr.y - 30 * k}px)`;
    }
  }
}

function el(tag: string, cls: string) {
  const e = document.createElement(tag);
  e.className = cls;
  return e;
}
