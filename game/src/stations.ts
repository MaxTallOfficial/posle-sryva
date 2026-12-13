// Постройки убежища в сцене: модель по уровню, леса на время стройки, жетоны над постройками, работа станка,
// сбор готового, новая постройка из каталога. Правила и числа — sim/craft.ts, здесь только показ.
// ТЗ убежища 4, 6.3, 10 (п. 7–8); Интерфейс и уведомления 6.1 (жетоны); Камера и сетка 2.3–2.4 (клетки, зона подхода).
//
// Договор моделей (art/export/<постройка>[_<уровень>].glb, art/source/tripo/objects/01_buildings.json):
// узлы называются «<файл>.<узел>»; пустышки use (где встаёт герой), bubble (жетон), ready (сигнал «готово»);
// подвижное — отдельными узлами со своей точкой поворота (MOTION ниже). Фасад смотрит в +z держателя.
// Леса — art/export/construction.glb: секция construction_scaffold на клетку, тент construction_tarp, куча construction_pile.
import {
  LoadAssetContainerAsync,
  Matrix,
  Quaternion,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type AssetContainer,
  type ParticleSystem,
  type Scene,
  type ShadowGenerator,
} from '@babylonjs/core';
import { loop, play } from './audio';
import { stationLoop } from './sound';
import sounds from '../content/core/sounds.json';
import { itemArt, silhouette } from './ui/itemArt';
import constructionUrl from '../../art/export/construction.glb?url';
import type { IsoCamera } from './camera';
import { dustCloud } from './fx';
import { FX_POINTS, workFx } from './stationFx';
import { registry } from './sim';
import type { GatherScene } from './gatherScene';
import { CELL, snapOrigin, type Cell, type Rot } from './grid';
import type { Hero } from './hero';
import type { HeroModel } from './heroModel';
import type { Outline } from './outline';
import { bodyRect, type Placeable, type Placer } from './place';
import { touchPoint } from './ik';
import type { Opened } from './saveStore';
import {
  BUILDINGS, RECIPES, advance, canBuild, entries, schedule,
  type Base, type BuildCheck, type BuildResult, type BuildingId, type EnqueueResult, type RecipeId, type ResourceId,
} from './sim/index.ts';
import { BUILDING_NAME, ITEM_NAME, MSG, duration, recipeName, recipeItem } from './strings';
import type { GainHud } from './ui/gain';
import type { FeedEntry } from './ui/state';
import type { Workbench } from './workbench';
import { serverNow } from './net';
import { LONG_SPIN, MOTION, fromRecord, partsMove, chargeCycle, type Motion, type PartRecord } from './motion';
import RECORDS from '../content/core/motion.json';
import { hinge, rotated } from './motionMesh';

// ---------- данные ----------
const MODELS = import.meta.glob<string>(
  '../../art/export/{storage,kitchen,forge,medbay,sawmill_*,stonecutter_*,smelter_*,loom_*,assembly_rig_*,wardrobe_*,stash_box_*,workbench_2,workbench_3,workbench_4,workbench_5}.glb',
  { query: '?url', import: 'default', eager: true },
);
const ICONS = import.meta.glob<string>(
  '../../art/export/icons/{res_*,tool_*,med_*,part_*,storage,kitchen,forge,medbay,sawmill_*,stonecutter_*,smelter_*,loom_*,assembly_rig_*,wardrobe_*,stash_box_*,workbench_*,bed,bed_planted,food_*,core_simple,gun_zip_revolver,wpn_pipe,ammo_scrap,stone_pile,boulder*,mower,worker_post}_128.png',
  { query: '?url', import: 'default', eager: true },
);
/** Значок предмета или постройки; нет — undefined (у плат значков пока нет) */
export const iconUrl = (name: string) => registry().icons[name] ?? ICONS[`../../art/export/icons/${name}_128.png`] ?? itemArt(name);

/** Модель уровня: файл с номером, без номера или ближайший уровень ниже, у которого модель есть */
function modelUrl(id: BuildingId, level: number): string | undefined {
  for (let l = level; l >= 1; l--) {
    const own = registry().models[`${id}_${l}`];
    if (own) return own;
    const u = MODELS[`../../art/export/${id}_${l}.glb`];
    if (u) return u;
  }
  return registry().models[id] ?? MODELS[`../../art/export/${id}.glb`];
}

/** Значок постройки: значок уровня или без номера */
export function buildingIcon(id: BuildingId, level: number): string | undefined {
  return iconUrl(`${id}_${Math.max(level, 1)}`) ?? iconUrl(id) ?? (id === 'workbench' ? iconUrl(`workbench_${level}`) : undefined);
}

/** Площадка в клетках по Камере и сетке 2.4 */
export const CELLS: Record<BuildingId, [number, number]> = {
  workbench: [2, 2],
  storage: [3, 3],
  sawmill: [3, 2],
  stonecutter: [3, 2],
  smelter: [2, 2],
  loom: [2, 2],
  kitchen: [3, 2],
  assembly_rig: [4, 3],
  forge: [3, 3],
  medbay: [4, 3],
  wardrobe: [2, 1],
  stash_box: [2, 1],
};

const OUTLINE_ID = 40; // номера контура построек: 40, 41, …
const DUST = 1.4; // с — облако, когда постройка встала
const SWAP_AT = 0.6; // с — под облаком меняется модель

// ---------- состояние в сцене ----------
interface Part {
  /** разгон хода 0…1: без него часть прыгает в текущую точку качания */
  gain: number;
  node: TransformNode;
  m: Motion;
  axis: Vector3;
  /** в какую сторону открывается петля */
  sign: number;
  pos: Vector3;
  rot: Quaternion;
  scale: Vector3;
  phase: number;
}

interface View {
  id: BuildingId;
  item: Placeable;
  /** уровень, модель которого стоит (0 — ничего) */
  shown: number;
  loading: number;
  root: TransformNode | null;
  meshes: AbstractMesh[];
  points: Map<string, TransformNode>;
  parts: Part[];
  /** загрузка бадьёй (плавильни, станок патронов) */
  charge: Charge | null;
  /** частицы в пустышках модели: идут, пока есть очередь */
  fx: { ps: ParticleSystem; rate: number; node: TransformNode }[];
  scaffold: { root: TransformNode; meshes: AbstractMesh[] } | null;
  dust: ParticleSystem | null;
  dustT: number;
  /** новая постройка ещё не поставлена: её двигают и подтверждают */
  ghost: boolean;
  jeton: HTMLButtonElement;
  jetonKey: string;
  t: number;
}

export interface StationDeps {
  scene: Scene;
  placer: Placer;
  outline: Outline;
  shadows: ShadowGenerator;
  toonify(meshes: AbstractMesh[]): void;
  hero: Hero;
  model(): HeroModel | null;
  bench: Workbench;
  save: Opened;
  gain: GainHud;
  camera: IsoCamera;
  canvas: HTMLCanvasElement;
  gather: GatherScene;
  /** слой интерфейса (масштаб --s) */
  layer: HTMLElement;
  /** открыть окно постройки */
  open(id: BuildingId): void;
}

export class Stations {
  private views = new Map<BuildingId, View>();
  private scaffoldBox: Promise<AssetContainer> | null = null;
  /** слой жетонов над сценой: им пользуются и грядки */
  readonly jetons: HTMLDivElement;
  private ghost: View | null = null;
  private feedKey = '';
  private built: BuildingId | null = null;
  private readyCount = 0;
  scale = 1;
  /** шапка и кнопки HUD в этом кадре (и уже опущенные бирки): бирки под них не заезжают */
  private keepOut: { left: number; right: number; bottom: number }[] = [];
  /** лента HUD изменилась */
  onFeed: ((feed: FeedEntry[]) => void) | null = null;
  /** что-то изменилось в постройках — окно перерисуется */
  onChange: (() => void) | null = null;
  /** забрали готовое — счёт для обучения */
  onCollect: ((taken: Partial<Record<RecipeId, number>>) => void) | null = null;
  /** режим стройки: жетоны только у строек */
  building = false;

  private constructor(private d: StationDeps) {
    this.jetons = document.createElement('div');
    this.jetons.className = 'st-jetons';
    d.layer.append(this.jetons);
  }

  static create(deps: StationDeps) {
    const s = new Stations(deps);
    const { placer, bench, save } = deps;
    // верстак и ящик уже стоят на сетке (main.ts): ставим их туда, где их оставили
    for (const id of ['workbench', 'toolbox']) {
      const item = placer.items.find((p) => p.id === id);
      const place = save.shelter.places.get(id);
      if (item && place) placer.moveTo(item, { i: place.i, j: place.j }, place.rot as Rot);
    }
    const benchItem = placer.items.find((p) => p.id === 'workbench')!;
    benchItem.front = true;
    s.views.set('workbench', s.makeView('workbench', benchItem));
    // верстак уже починен: без облака
    if (save.shelter.base.buildings.workbench) bench.fix();
    placer.onChange = (p) => s.moved(p);
    deps.scene.onBeforeRenderObservable.add(() => s.update(Math.min(deps.scene.getEngine().getDeltaTime() / 1000, 0.1)));
    s.sync(true);
    return s;
  }

  // ---------- что видит окно ----------
  get base(): Base {
    return this.d.save.shelter.base;
  }
  get storage() {
    return this.d.save.shelter.storage;
  }
  now() {
    return serverNow();
  }

  /** Тап по объекту сетки; false — это не постройка */
  tap(itemId: string): boolean {
    const view = [...this.views.values()].find((v) => v.item.id === itemId);
    if (!view || view.ghost) return false;
    this.d.gather.cancel();
    // к сараю-складу герой не ходит: тап сразу открывает окно склада (Каталог, storage)
    if (view.id !== 'storage' || !this.base.buildings.storage) this.goTo(view);
    this.d.open(view.id);
    return true;
  }

  /** Что сделает кнопка действия у постройки: забрать готовое или открыть; null — это не постройка */
  kindOf(itemId: string): 'take' | 'open' | null {
    const view = [...this.views.values()].find((v) => v.item.id === itemId);
    if (!view || view.ghost) return null;
    const b = this.base.buildings[view.id];
    return b && Object.keys(b.ready).length ? 'take' : 'open';
  }

  /** Забрать готовое у постройки под вещью — как нажатие по её бирке */
  take(itemId: string) {
    const view = [...this.views.values()].find((v) => v.item.id === itemId);
    if (view) this.collect(view.id);
  }

  /** Поставить вещь в очередь постройки; у верстака герой работает руками, если стоит рядом */
  enqueue(recipe: RecipeId, count: number): EnqueueResult {
    const res = this.d.save.act({ t: 'enqueue', recipe, count });
    const r: EnqueueResult = res.t === 'enqueue' ? res : { ok: false, reason: 'no_resources' };
    if (r.ok) {
      const v = this.views.get(RECIPES[recipe].building);
      const use = v && this.point(v, 'use');
      const model = this.d.model();
      if (use && model && Vector3.Distance(use, this.d.hero.position) < 1.6) model.play('work_loop', { repeat: 2, touch: touchPoint(v.item.node, this.d.hero.position) });
      this.changed();
    }
    return r;
  }

  /** Забрать готовое из постройки: ресурсы — на склад, инструменты — герою */
  collect(id: BuildingId) {
    const res = this.d.save.act({ t: 'collect', building: id });
    const taken = res.t === 'collect' ? res.taken : {};
    if (Object.keys(taken).length) this.onCollect?.(taken);
    for (const [recipe, n] of Object.entries(taken) as [RecipeId, number][]) {
      const g = RECIPES[recipe].gives;
      if ('tool' in g) this.d.gain.say(MSG.toolToHero(ITEM_NAME[g.tool], n), g.tool);
      else for (const [res, k] of entries(g.items)) this.d.gain.gain(res, k * n, this.storage.count(res));
    }
    if (Object.keys(taken).length) this.changed();
  }

  /** Забрать всё готовое во всех постройках (лента HUD) */
  collectAll() {
    for (const id of Object.keys(this.base.buildings) as BuildingId[]) this.collect(id);
  }

  /** Починить, улучшить или построить уже поставленную постройку на месте */
  upgrade(id: BuildingId): BuildResult {
    const res = this.d.save.act({ t: 'build', building: id });
    const r: BuildResult = res.t === 'build' ? res : { ok: false, reason: 'no_resources' } as BuildResult;
    if (r.ok) this.changed();
    return r;
  }

  check(id: BuildingId): BuildCheck {
    return canBuild(this.base, this.storage, id, this.now());
  }

  /** Пойти за ресурсом: ближайшая точка во дворе; false — таких точек не осталось */
  fetch(res: ResourceId): boolean {
    const id = this.d.gather.nearest(res);
    if (!id) return false;
    this.d.camera.resume();
    return this.d.gather.tap(id);
  }

  // ---------- новая постройка ----------
  /** Поставить новую постройку: модель встаёт на свободное место у центра кадра, её двигают и подтверждают */
  async place(id: BuildingId): Promise<boolean> {
    this.cancelPlace();
    const [w, d] = cellsOf(id);
    const origin = this.freeSpot(w, d);
    if (!origin) return false;
    const holder = new TransformNode('st.' + id, this.d.scene);
    const item = this.d.placer.add({ id: 'st.' + id, node: holder, w, d, rot: 0, movable: true, front: true, at: Vector3.Zero(), origin });
    const view = this.makeView(id, item);
    view.ghost = true;
    this.views.set(id, view);
    this.ghost = view;
    this.d.placer.focus(item);
    // свободное место может оказаться у края экрана — подвести кадр к призраку
    const r = this.d.placer.rectOf(item);
    this.d.camera.panTo(new Vector3((r.x0 + r.x1) / 2, 0, (r.z0 + r.z1) / 2));
    await this.show(view, 1);
    this.changed();
    return true;
  }

  get placing(): { id: BuildingId; fits: boolean; loading: boolean } | null {
    const g = this.ghost;
    return g ? { id: g.id, fits: this.d.placer.fits(g.item), loading: g.shown === 0 } : null;
  }

  /** Подтвердить место: ресурсы списаны, начата стройка (в обучении — сразу готово) */
  confirmPlace(): BuildResult | { ok: false; reason: 'no_room' } {
    const g = this.ghost;
    if (!g) return { ok: false, reason: 'no_room' };
    if (!this.d.placer.fits(g.item)) return { ok: false, reason: 'no_room' };
    const o = g.item.origin;
    const res = this.d.save.act({ t: 'build', building: g.id, place: { i: o.i, j: o.j, rot: g.item.rot } });
    const r: BuildResult = res.t === 'build' ? res : { ok: false, reason: 'no_resources' } as BuildResult;
    if (!r.ok) return r;
    g.ghost = false;
    this.ghost = null;
    this.d.placer.focus(null);
    // до конца стройки — только леса
    if (!this.base.buildings[g.id]) this.clearModel(g);
    else this.puff(g);
    this.changed();
    return r;
  }

  cancelPlace() {
    const g = this.ghost;
    if (!g) return;
    this.ghost = null;
    this.d.placer.focus(null);
    this.d.placer.remove(g.item);
    this.clearModel(g);
    g.jeton.remove();
    g.item.node.dispose();
    this.views.delete(g.id);
    this.changed();
  }

  /** «Показать»: плавно подвести кадр к месту во дворе */
  focus(at: Vector3) {
    this.d.camera.panTo(at);
  }

  /** Прервать добычу: герой занят другим делом */
  cancelWork() {
    this.d.gather.cancel();
  }

  /** Есть ли постройка в сцене (стоит, строится или ставится) */
  has(id: BuildingId) {
    return this.views.has(id);
  }

  // ---------- кадр ----------
  private update(dt: number) {
    this.sync(false);
    const now = this.now();
    this.scale = Number(getComputedStyle(this.d.layer).getPropertyValue('--s')) || 1;
    this.keepOut = [...this.d.layer.querySelectorAll('.hh-top, .hh-menu, .hh-bell, .hg')].map((e) => e.getBoundingClientRect()).filter((r) => r.width);
    let building = false;
    for (const v of this.views.values()) {
      v.t += dt;
      const b = this.base.buildings[v.id];
      const working = !!b && b.queue.length > 0 && !v.ghost;
      if (v.id === 'workbench' && v.shown <= 1) this.d.bench.setCraft(working);
      const use = this.point(v, 'use');
      const near = !v.ghost && !!use && Vector3.Distance(use, this.d.hero.position) < 2.2;
      // станок слышно только дома: из вылазки до двора далеко
      const hum = stationLoop(v.id, b?.level ?? 1, sounds);
      for (const id of hum.stop) loop(id, false);
      const heard = !!use && Vector3.Distance(use, this.d.hero.position) < 60;
      if (hum.play) loop(hum.play, working && heard);
      if (heard && this.base.construction?.building === v.id) building = true;
      const moves = !!b && !v.ghost && partsMove({ id: v.id, slots: BUILDINGS[v.id][b.level - 1].queue, queued: b.queue.length, near, building: !!this.base.construction });
      for (const p of v.parts) animate(p, p.m.kind === 'hinge' && p.m.when === 'near' ? near : moves, v.t, dt);
      if (v.charge) charge(v.charge, moves, dt);
      for (const f of v.fx) {
        f.node.computeWorldMatrix(true);
        (f.ps.emitter as Vector3).copyFrom(f.node.getAbsolutePosition());
        f.ps.emitRate = working ? f.rate : 0;
      }
      if (v.dust) {
        v.dustT += dt;
        v.dust.emitRate = v.dustT < DUST - 0.5 ? 480 : 0;
        if (v.dustT > SWAP_AT && v.loading === 0 && v.shown !== this.levelOf(v)) void this.show(v, this.levelOf(v));
        if (v.dustT > DUST + 2) {
          v.dust.dispose();
          v.dust = null;
        }
      }
      this.jeton(v, now);
    }
    loop('build_loop', building);
    this.feed(now);
  }

  /** Постройки из сохранения — в сцене; уровни и леса — как в данных */
  private sync(first: boolean) {
    const base = this.base;
    advance(base, this.now());
    // стройка кончилась, станок доделал — по переменам с прошлой сверки
    const built = base.construction?.building ?? null;
    if (!first && this.built && !built) {
      void play('build_done');
      void play('sting_build_done');
    }
    this.built = built;
    const ready = Object.values(base.buildings).reduce((a, b) => a + Object.values(b!.ready).reduce<number>((n, k) => n + k!, 0), 0);
    if (!first && ready > this.readyCount) void play('ready');
    this.readyCount = ready;
    const ids = new Set([...Object.keys(base.buildings), ...(base.construction ? [base.construction.building] : [])] as BuildingId[]);
    for (const id of ids) if (!this.views.has(id)) this.spawn(id);
    for (const v of this.views.values()) {
      if (v.ghost) continue;
      const level = this.levelOf(v);
      if (level !== v.shown && v.loading === 0 && !v.dust) {
        // встала новая или улучшенная: облако, модель меняется под ним
        if (first || v.id === 'workbench' && level <= 1) void this.show(v, level);
        else this.puff(v);
      }
      const building = base.construction?.building === v.id;
      if (building && !v.scaffold) void this.raiseScaffold(v);
      // леса уходят под облаком, вместе со сменой модели
      if (!building && v.scaffold && (!v.dust || v.dustT > SWAP_AT)) this.dropScaffold(v);
    }
  }

  private levelOf(v: View) {
    return this.base.buildings[v.id]?.level ?? 0;
  }

  private spawn(id: BuildingId) {
    const [w, d] = cellsOf(id);
    const saved = this.d.save.shelter.places.get('st.' + id);
    const origin = saved ? { i: saved.i, j: saved.j } : this.freeSpot(w, d);
    if (!origin) {
      console.warn('[stations] нет места для', id);
      return;
    }
    const holder = new TransformNode('st.' + id, this.d.scene);
    const item = this.d.placer.add({
      id: 'st.' + id, node: holder, w, d, rot: (saved?.rot ?? 0) as Rot, movable: true, front: true, at: Vector3.Zero(), origin,
    });
    if (!saved) this.remember(item);
    this.views.set(id, this.makeView(id, item));
  }

  private makeView(id: BuildingId, item: Placeable): View {
    const jeton = document.createElement('button');
    jeton.type = 'button';
    jeton.className = 'st-jeton';
    jeton.hidden = true;
    jeton.addEventListener('pointerdown', (e) => e.stopPropagation());
    this.jetons.append(jeton);
    const v: View = {
      id, item, shown: 0, loading: 0, root: null, meshes: [], points: new Map(), parts: [], charge: null, fx: [], scaffold: null,
      dust: null, dustT: 0, ghost: false, jeton, jetonKey: '', t: Math.random() * 10,
    };
    jeton.addEventListener('click', () => this.jetonTap(v));
    return v;
  }

  /** Поставить модель уровня level (0 — убрать). Верстак 0–1 рисует Workbench */
  private async show(v: View, level: number) {
    if (v.id === 'workbench') {
      const bench = this.d.bench;
      bench.setHidden(level >= 2);
      if (level <= 1) {
        this.clearModel(v);
        v.shown = level;
        if (level === 1 && bench.level === 0) bench.repair();
        if (level === 0 && bench.level === 1) bench.breakDown();
        this.points(v);
        return;
      }
    }
    const url = level > 0 ? modelUrl(v.id, level) : undefined;
    if (!url) {
      this.clearModel(v);
      v.shown = level;
      return;
    }
    v.loading = level;
    try {
      const box = await LoadAssetContainerAsync(url, this.d.scene, { pluginExtension: '.glb' });
      if (v.item.node.isDisposed()) {
        box.dispose();
        return;
      }
      this.d.toonify(box.meshes);
      box.addAllToScene();
      this.clearModel(v);
      const root = box.meshes[0] as AbstractMesh;
      const axes = new TransformNode(v.item.id + '.model', this.d.scene);
      axes.parent = v.item.node;
      root.parent = axes;
      v.root = axes;
      v.meshes = root.getChildMeshes(false).filter((m) => m.getTotalVertices() > 0);
      const id = OUTLINE_ID + [...this.views.keys()].indexOf(v.id);
      for (const m of v.meshes) {
        m.receiveShadows = true;
        this.d.shadows.addShadowCaster(m, false);
      }
      const isDetail = (m: AbstractMesh) => m.name.endsWith('.Details') || m.parent?.name.endsWith('.Details') === true;
      this.d.outline.add(v.meshes.filter((m) => !isDetail(m)), id);
      this.d.outline.add(v.meshes.filter(isDetail), id, true);
      v.shown = level;
      this.points(v);
      v.parts = makeParts(v.points, v.id, level);
      v.charge = makeCharge(v.points, v.id, level);
      v.fx = [...v.points].filter(([n]) => fxKind(n, v.id)).map(([n, node]) => ({ ...workFx(this.d.scene, `${v.item.id}.${n}`, fxKind(n, v.id)!), node }));
    } catch (e) {
      console.error('[stations] не загрузилась модель', v.id, level, e);
      v.shown = level; // не пробуем заново каждый кадр
    } finally {
      v.loading = 0;
    }
  }

  /** Пустышки по короткому имени: use, bubble, ready и подвижные узлы */
  private points(v: View) {
    v.points.clear();
    const root = v.root ?? (v.id === 'workbench' ? v.item.node : null);
    if (!root) return;
    for (const n of root.getChildTransformNodes(false)) {
      const short = n.name.includes('.') ? n.name.slice(n.name.lastIndexOf('.') + 1) : n.name;
      if (!v.points.has(short)) v.points.set(short, n);
    }
  }

  private clearModel(v: View) {
    if (!v.root) return;
    this.d.outline.remove(v.meshes);
    for (const m of v.meshes) this.d.shadows.removeShadowCaster(m, false);
    for (const f of v.fx) f.ps.dispose(false);
    v.fx = [];
    v.root.dispose(false, true);
    v.root = null;
    v.meshes = [];
    v.parts = [];
    v.charge = null;
    v.points.clear();
    v.shown = 0;
  }

  private point(v: View, name: string): Vector3 | null {
    if (v.id === 'workbench' && v.shown <= 1) return this.d.bench.point(name);
    const n = v.points.get(name);
    if (!n) return null;
    n.computeWorldMatrix(true);
    return n.getAbsolutePosition().clone();
  }

  /** Облако пыли по площадке; модель меняется под ним */
  private puff(v: View) {
    if (v.id === 'workbench' && this.levelOf(v) <= 1) {
      void this.show(v, this.levelOf(v));
      return;
    }
    const r = this.d.placer.rectOf(v.item);
    const hx = (r.x1 - r.x0) / 2, hz = (r.z1 - r.z0) / 2;
    v.dust?.dispose();
    v.dust = dustCloud(v.item.id + '.dust', this.d.scene, {
      capacity: 200, size: [1.2, 2.2], life: [0.8, 1.4],
      min: new Vector3(-hx, 0, -hz), max: new Vector3(hx, 2, hz),
    });
    (v.dust.emitter as Vector3).set((r.x0 + r.x1) / 2, 0, (r.z0 + r.z1) / 2);
    v.dustT = 0;
  }

  // ---------- леса ----------
  private async raiseScaffold(v: View) {
    v.scaffold = { root: new TransformNode(v.item.id + '.scaffold', this.d.scene), meshes: [] };
    const sc = v.scaffold;
    sc.root.parent = v.item.node;
    this.scaffoldBox ??= LoadAssetContainerAsync(constructionUrl, this.d.scene, { pluginExtension: '.glb' }).then((b) => {
      this.d.toonify(b.meshes);
      return b;
    });
    const box = await this.scaffoldBox;
    if (v.scaffold !== sc) return; // стройка кончилась, пока грузились
    const top = box.rootNodes[0] as TransformNode;
    const proto = (name: string) => top.getChildTransformNodes(true).find((n) => n.name === name);
    const put = (name: string, x: number, y: number, z: number) => {
      const p = proto(name);
      if (!p) return;
      const axes = new TransformNode(sc.root.name + '.' + name, this.d.scene);
      axes.parent = sc.root;
      axes.position.set(x, y, z);
      axes.rotationQuaternion = top.rotationQuaternion?.clone() ?? null;
      axes.scaling.copyFrom(top.scaling);
      p.instantiateHierarchy(axes, { doNotInstantiate: true }, (src, copy) => { copy.name = src.name; });
    };
    // секции по краю площадки; у новой постройки посередине куча материалов, у улучшения — старая постройка
    const [w, d] = cellsOf(v.id);
    const fresh = !this.base.buildings[v.id];
    for (let a = 0; a < w; a++) for (let b = 0; b < d; b++) {
      const x = (a + 0.5 - w / 2) * CELL, z = (b + 0.5 - d / 2) * CELL;
      const edge = a === 0 || a === w - 1 || b === 0 || b === d - 1;
      if (edge) put('construction_scaffold', x, 0, z);
      else if (fresh) put('construction_pile', x, 0, z);
      // тент на передних углах — читается как «стройка» издалека
      if (edge && b === d - 1 && (a === 0 || a === w - 1)) put('construction_tarp', x, 2, z);
    }
    if (fresh && (w < 3 || d < 3)) put('construction_pile', 0, 0, 0);
    sc.meshes = sc.root.getChildMeshes(false).filter((m) => m.getTotalVertices() > 0);
    for (const m of sc.meshes) {
      m.receiveShadows = true;
      this.d.shadows.addShadowCaster(m, false);
    }
    this.d.outline.add(sc.meshes, OUTLINE_ID + 30);
  }

  private dropScaffold(v: View) {
    const sc = v.scaffold!;
    v.scaffold = null;
    this.d.outline.remove(sc.meshes);
    for (const m of sc.meshes) this.d.shadows.removeShadowCaster(m, false);
    sc.root.dispose(false, false);
  }

  // ---------- сетка ----------
  private moved(p: Placeable) {
    const v = [...this.views.values()].find((x) => x.item === p);
    if (v?.ghost) return; // место новой постройки запоминается при подтверждении
    if (p.id === 'workbench' || p.id === 'toolbox' || v || p.id.startsWith('bed.')) this.remember(p);
  }

  private remember(p: Placeable) {
    this.d.save.act({ t: 'place', id: p.id, place: { i: p.origin.i, j: p.origin.j, rot: p.rot } });
  }

  /** Свободная площадка у центра кадра: спираль по клеткам */
  freeSpot(w: number, d: number): Cell | null {
    const c = this.d.camera.cam.target;
    const o = snapOrigin(c.x, c.z, w, d, 0);
    const probe: Placeable = { id: '?', node: null as unknown as TransformNode, w, d, rot: 0, origin: o, movable: true, front: true };
    for (let r = 0; r < 16; r++) {
      for (let a = -r; a <= r; a++) for (let b = -r; b <= r; b++) {
        if (Math.max(Math.abs(a), Math.abs(b)) !== r) continue;
        const at = { i: o.i + a, j: o.j + b };
        if (this.d.placer.fits(probe, at, 0)) return at;
      }
    }
    return null;
  }

  // ---------- жетоны ----------
  private jeton(v: View, now: number) {
    const el = v.jeton;
    const b = this.base.buildings[v.id];
    const c = this.base.construction?.building === v.id ? this.base.construction : null;
    let kind: 'ready' | 'work' | 'build' | 'idle' | null = null;
    let html = '';
    let label = '';
    let at: Vector3 | null = null;
    const name = BUILDING_NAME[v.id];
    if (v.ghost || this.d.bench.dusty && v.id === 'workbench') kind = null;
    else if (c) {
      const k = Math.min(1, (now - c.startedAt) / Math.max(1, c.endsAt - c.startedAt));
      kind = 'build';
      html = `${ring(k)}<b>${duration(c.endsAt - now)}</b>`;
      label = `${name}: стройка, ${duration(c.endsAt - now)}`;
      at = this.point(v, 'bubble');
    } else if (this.building) kind = null;
    else if (b && Object.keys(b.ready).length) {
      const [recipe] = Object.keys(b.ready) as RecipeId[];
      kind = 'ready';
      // бирка с названием постройки (C_home_ready): сколько заданий готово
      const n = Object.values(b.ready).reduce<number>((a, k) => a + k!, 0);
      html = `<span>${name}</span><b>Забрать ${n}</b>`;
      label = `${name}: готово, ${recipeName(recipe)}. Забрать`;
      at = this.point(v, 'ready') ?? this.point(v, 'bubble');
    } else if (b && b.queue.length) {
      const [s] = schedule(this.base, v.id, now);
      kind = 'work';
      html = `${img(s.recipe)}<b>${duration(s.endsAt - now)}</b>`;
      label = `${name}: ${recipeName(s.recipe)}, ${duration(s.endsAt - now)}`;
      at = this.point(v, 'bubble');
    } else if (b && BUILDINGS[v.id][b.level - 1].queue > 0) {
      kind = 'idle';
      html = `${MOON}<span>Пусто</span>`;
      label = `${name}: очередь пуста`;
      at = this.point(v, 'bubble');
    }
    if (!kind) {
      el.hidden = true;
      return;
    }
    at ??= v.item.node.position.add(new Vector3(0, 2.6, 0));
    const key = kind + html;
    if (key !== v.jetonKey) {
      v.jetonKey = key;
      el.className = `st-jeton ${kind}${kind === 'ready' ? ' tag' : ''}`;
      el.innerHTML = html;
      el.setAttribute('aria-label', label);
    }
    const s = this.project(at);
    el.hidden = !s;
    if (s) el.style.transform = `translate(${s.x}px, ${this.below(el, s)}px) scale(${this.scale})`;
  }

  /** Низ бирки по вертикали: не выше края экрана и ниже шапки HUD, если попадает под неё */
  private below(el: HTMLElement, at: { x: number; y: number }) {
    const half = (el.offsetWidth * this.scale) / 2, h = el.offsetHeight * this.scale;
    const left = at.x - half, right = at.x + half;
    let y = Math.max(at.y, h + 8);
    for (const r of this.keepOut) {
      if (right > r.left - 4 && left < r.right + 4 && y - h < r.bottom + 8) y = r.bottom + 8 + h;
    }
    if (y !== at.y) this.keepOut.push({ left, right, bottom: y });
    return y;
  }

  private jetonTap(v: View) {
    const b = this.base.buildings[v.id];
    if (b && Object.keys(b.ready).length && !this.building) this.collect(v.id);
    else if (b) {
      this.goTo(v);
      this.d.open(v.id);
    }
  }

  /** Точка мира → CSS-пиксели слоя; null — за краем экрана */
  project(p: Vector3) {
    const eng = this.d.scene.getEngine();
    const w = eng.getRenderWidth(), h = eng.getRenderHeight();
    const s = Vector3.Project(p, Matrix.Identity(), this.d.scene.getTransformMatrix(), this.d.camera.cam.viewport.toGlobal(w, h));
    if (s.x < -40 || s.y < -40 || s.x > w + 40 || s.y > h + 40) return null;
    const k = this.d.canvas.clientWidth / w;
    return { x: s.x * k, y: s.y * k };
  }

  /** Назад к герою после focus */
  unfocus() {
    this.d.camera.resume(true);
  }

  /** Карточка box не закрывает точку at: кадр сдвигается на заслонённое, камера идёт за героем как шла; null — вернуть */
  uncover(at: Vector3 | null, box: DOMRect | null) {
    const cam = this.d.camera;
    const f = at && box ? cam.follow?.() : null;
    const a = f && this.project(at!), b = f && this.project(f);
    let lift = 0;
    if (a && b && box) {
      // место точки без сдвига: от середины кадра, где стоит то, за чем идём
      const c = this.d.canvas.getBoundingClientRect();
      const x = c.left + c.width / 2 + a.x - b.x, y = c.top + c.height / 2 + a.y - b.y;
      if (x > box.left - 24 && x < box.right + 24) {
        if (box.top > c.top + c.height / 2) lift = Math.max(0, y + 16 - box.top);
        else if (y > box.top && y - 56 < box.bottom) lift = y - 56 - box.bottom; // ПК: карточка сверху
      }
    }
    const max = this.d.canvas.clientHeight * 0.22;
    cam.lift = Math.max(-max, Math.min(max, lift));
  }

  private goTo(v: View) {
    const use = this.point(v, 'use');
    const center = v.item.node.position.clone();
    const r = this.d.placer.rectOf(v.item);
    const body = bodyRect(v.item, r) ?? r;
    if (use && this.d.hero.free(use.x, use.z)) this.d.hero.walkTo(this.d.hero.snug(new Vector3(use.x, 0, use.z), body), undefined, center);
    else this.d.hero.approach(body);
  }

  // ---------- лента HUD ----------
  private feed(now: number) {
    const out: FeedEntry[] = [];
    const c = this.base.construction;
    if (c) {
      const name = BUILDING_NAME[c.building];
      out.push({
        id: 'build', icon: 'build', img: buildingIcon(c.building, c.level), title: name, sub: c.level > 1 ? `улучшение до ур. ${c.level}` : 'стройка',
        right: { kind: 'timer', text: duration(c.endsAt - now) }, label: `${name}: стройка, ${duration(c.endsAt - now)}`,
      });
    }
    for (const [id, b] of Object.entries(this.base.buildings) as [BuildingId, NonNullable<Base['buildings'][BuildingId]>][]) {
      const name = BUILDING_NAME[id].toLowerCase();
      const [s] = b.queue.length ? schedule(this.base, id, now) : [];
      if (s) {
        out.push({
          id: id + '.work', icon: 'clock', img: iconUrl(recipeItem(s.recipe)), title: recipeName(s.recipe), sub: name,
          right: { kind: 'timer', text: duration(s.endsAt - now) }, label: `${BUILDING_NAME[id]}: ${recipeName(s.recipe)}, ${duration(s.endsAt - now)}`,
        });
      }
      for (const [recipe, n] of Object.entries(b.ready) as [RecipeId, number][]) {
        out.push({
          id: `${id}.ready.${recipe}`, icon: 'ready', img: iconUrl(recipeItem(recipe)), title: n > 1 ? `${recipeName(recipe)} ×${n}` : recipeName(recipe),
          sub: 'готово', ready: true, label: `${BUILDING_NAME[id]}: ${recipeName(recipe)} готово`, building: id,
        });
      }
    }
    const key = JSON.stringify(out);
    if (key === this.feedKey) return;
    this.feedKey = key;
    this.onFeed?.(out);
    this.onChange?.();
  }

  /** Состояние поменяли снаружи (отладка): записать и перерисовать */
  commit() {
    this.changed();
  }

  private changed() {
    this.d.save.save();
    this.feedKey = '';
    this.onChange?.();
  }
}

// ---------- жетоны: разметка ----------
function img(name: string) {
  const u = iconUrl(name);
  return u ? `<img src="${u}" alt="">` : `<i class="st-noicon">${silhouette(name, 24)}</i>`;
}
const MOON = '<svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z" fill="currentColor"/></svg>';
/** Кольцо прогресса вокруг молотка стройки */
function ring(k: number) {
  const r = 9, c = 2 * Math.PI * r;
  return `<svg class="st-ring" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">` +
    `<circle cx="12" cy="12" r="${r}" fill="none" stroke="var(--ui-hair-2)" stroke-width="3"/>` +
    `<circle cx="12" cy="12" r="${r}" fill="none" stroke="var(--ui-tier-4)" stroke-width="3" stroke-dasharray="${(c * k).toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 12 12)"/>` +
    `<path d="M8 8h6l3 3-2 2-1-1h-1v5h-2v-5H8z" fill="currentColor"/></svg>`;
}

// ---------- вид из данных (Моды 3): запись постройки в реестре главнее таблиц ниже ----------
/** Клетки постройки: из данных, иначе таблица игры, иначе 2 × 2 */
export function cellsOf(id: string): [number, number] {
  return registry().buildings[id]?.view?.cells ?? (CELLS as Record<string, [number, number]>)[id] ?? [2, 2];
}
function fxKind(node: string, building: string) {
  return registry().buildings[building]?.view?.fx?.[node] ?? FX_POINTS[node];
}

// ---------- работа: движение частей ----------
function makeParts(points: Map<string, TransformNode>, building: string, level: number): Part[] {
  const records = RECORDS as unknown as Record<string, Record<string, PartRecord>>;
  const rec = records[`${building}_${level}`] ?? records[building] ?? {};
  const list: [string, TransformNode, Motion][] = [];
  for (const [name, node] of points) {
    const r = rec[name];
    const m = registry().buildings[building]?.view?.motion?.[name] ?? (r ? fromRecord(name, r) : MOTION[name]);
    if (!m) continue;
    // дочерняя деталь уже прыгает вместе с родителем (ремизки лежат в общем узле) — второй раз не двигаем
    const parent = node.parent?.name.split('.').pop() ?? '';
    if (!r && m.kind === 'hop' && points.get(parent) === node.parent && MOTION[parent]?.kind === 'hop') continue;
    list.push([name, node, m]);
    // связанные части едут вместе, если не вложены в ведущую и своего хода у них нет
    if (m.kind !== 'slide') continue;
    for (const other of r?.with ?? []) {
      const o = points.get(other);
      if (o && !o.isDescendantOf(node) && !['slide', 'stretch'].includes(rec[other]?.type ?? '')) list.push([other, o, m]);
    }
  }
  const out: Part[] = [];
  for (const [name, node, m] of list) {
    // крюк вложен в цепь: тянется цепь, и он идёт с ней — свой ход оторвал бы его от конца
    if (m.kind === 'slide' && list.some(([, o, om]) => om.kind === 'squash' && o !== node && node.isDescendantOf(o))) continue;
    // ось из записи — готовый угол со знаком; без оси дверцу и крышку ставим по геометрии
    const h = m.kind === 'hinge' && !m.axis ? hinge(node, node.parent as TransformNode) : null;
    const axis = h ? h.axis : partAxis(node, m, name);
    if (!axis) continue;
    out.push({
      node, m, axis, sign: h?.sign ?? 1,
      pos: node.position.clone(),
      rot: (node.rotationQuaternion ?? Quaternion.FromEulerVector(node.rotation)).clone(),
      scale: node.scaling.clone(),
      phase: m.kind === 'hinge' ? 0 : Math.random() * Math.PI * 2,
      gain: 0,
    });
  }
  return out;
}

// ---------- загрузка бадьёй: крышка в сторону, бадья по прямой от skip_low к skip_high, опрокидывается, назад ----------
type ChargeKey = keyof ReturnType<typeof chargeCycle>;
interface Charge {
  t: number;
  moves: { node: TransformNode; key: ChargeKey; w: number; pos: Vector3; rot: Quaternion; shift?: Vector3; turn?: { axis: Vector3; deg: number } }[];
}

function makeCharge(points: Map<string, TransformNode>, building: string, level: number): Charge | null {
  const rec = (RECORDS as unknown as Record<string, Record<string, PartRecord>>)[`${building}_${level}`];
  const skip = points.get('skip'), low = points.get('skip_low'), high = points.get('skip_high');
  if (!skip?.parent || !low || !high) return null;
  const out: Charge = { t: 0, moves: [] };
  const add = (node: TransformNode, key: ChargeKey, m: { shift?: Vector3; turn?: { axis: Vector3; deg: number } }) =>
    out.moves.push({ node, key, w: 0, pos: node.position.clone(), rot: (node.rotationQuaternion ?? Quaternion.FromEulerVector(node.rotation)).clone(), ...m });
  // путь задан точками модели — переводим его в оси родителя каретки
  const way = high.computeWorldMatrix(true).getTranslation().subtract(low.computeWorldMatrix(true).getTranslation());
  add(skip, 'skip', { shift: Vector3.TransformNormal(way, Matrix.Invert((skip.parent as TransformNode).computeWorldMatrix(true))) });
  const turn = (name: string, key: ChargeKey, axis: Vector3, deg: number) => {
    const node = points.get(name);
    if (node && rec?.[name]) add(node, key, { turn: { axis, deg: rec[name].range?.[1] ?? deg } });
  };
  turn('skip_bucket', 'tip', Vector3.Right(), -100);
  turn('arm_swing', 'swing', Vector3.Up(), -90);
  turn('tap', 'tap', Vector3.Right(), 30);
  const arm = points.get('arm_lift');
  if (arm) add(arm, 'lift', { shift: new Vector3(0, rec?.arm_lift?.range?.[1] ?? 0.5, 0) });
  return out;
}

function charge(c: Charge, on: boolean, dt: number) {
  c.t = on ? c.t + dt : 0;
  const now = chargeCycle(c.t);
  for (const m of c.moves) {
    // встали посреди круга — плавно назад
    m.w += Math.max(-dt, Math.min(dt, now[m.key] - m.w));
    if (m.shift) m.node.position.copyFrom(m.pos.add(m.shift.scale(m.w)));
    if (m.turn) m.node.rotationQuaternion = rotated(m.rot, m.turn.axis, (m.turn.deg * m.w * Math.PI) / 180);
  }
}

/** Ось движения по форме узла: диск крутится вокруг самой тонкой стороны, качается — вокруг длинной */
function partAxis(node: TransformNode, m: Motion, name: string): Vector3 | null {
  const mesh = node as AbstractMesh;
  const ax = [new Vector3(1, 0, 0), new Vector3(0, 1, 0), new Vector3(0, 0, 1)];
  const own = m.axis ? ax['xyz'.indexOf(m.axis)] : null;
  if (!('getBoundingInfo' in mesh) || mesh.getTotalVertices() === 0) return own ?? (m.kind === 'spin' ? Vector3.Up() : Vector3.Right());
  const bb = mesh.getBoundingInfo().boundingBox;
  const e = bb.extendSize;
  // у качания и мехов шарнир на краю — так и задумано; диск без своей опоры не крутим
  if (m.kind === 'spin' && bb.center.length() > 0.35 * Math.max(e.x, e.y, e.z) * 2) return null;
  if (own) return own;
  const len = [e.x, e.y, e.z];
  const order = [0, 1, 2].sort((a, b) => len[a] - len[b]);
  if (m.kind === 'spin') return ax[order[LONG_SPIN.test(name) ? 2 : 0]];
  // качается вокруг лежачей оси: вокруг вертикали это было бы вращение на месте
  if (m.kind === 'rock' && order[2] === 1) return ax[order[1]];
  return ax[order[2]];
}

function animate(p: Part, on: boolean, t: number, dt: number) {
  const { node, m } = p;
  if (m.kind === 'hinge') {
    p.phase += ((on ? 1 : 0) - p.phase) * Math.min(1, dt * 5);
    node.rotationQuaternion = rotated(p.rot, p.axis, (p.sign * p.phase * m.deg * Math.PI) / 180);
    return;
  }
  if (!on) {
    p.gain = 0;
    // остановились — части плавно в покой (диск докручивается)
    // возвращаем только то, что сами двигаем: у узла может быть и второй ход (диск на едущей головке)
    const k = Math.min(1, dt * 6);
    if (m.kind === 'slide' || m.kind === 'hop' || m.kind === 'shake') node.position.copyFrom(Vector3.Lerp(node.position, p.pos, k));
    else if (m.kind === 'squash') node.scaling.copyFrom(Vector3.Lerp(node.scaling, p.scale, k));
    else if (m.kind === 'rock' && node.rotationQuaternion) Quaternion.SlerpToRef(node.rotationQuaternion, p.rot, k, node.rotationQuaternion);
    return;
  }
  const w = 2 * Math.PI;
  const ph = p.phase;
  const g = (p.gain = Math.min(1, p.gain + dt * 1.5));
  switch (m.kind) {
    case 'spin':
      p.phase += m.speed * dt;
      node.rotationQuaternion = p.rot.multiply(Quaternion.RotationAxis(p.axis, p.phase));
      break;
    case 'rock':
      node.rotationQuaternion = p.rot.multiply(Quaternion.RotationAxis(p.axis, (g * ((m.mid ?? 0) + Math.sin(t * w * m.hz + ph) * m.deg) * Math.PI) / 180));
      break;
    case 'hop':
      node.position.copyFrom(p.pos.add(new Vector3(0, Math.abs(Math.sin(t * Math.PI * m.hz + ph)) * m.m, 0)));
      break;
    case 'shake':
      node.position.copyFrom(p.pos.add(new Vector3((Math.random() - 0.5) * m.m, (Math.random() - 0.5) * m.m, (Math.random() - 0.5) * m.m)));
      break;
    case 'squash':
      {
      // растяжение вдоль своей оси (мехи и цепь — по вертикали, ворота лифта — по ширине)
      const by = g * ((m.mid ?? 0) + Math.sin(t * w * m.hz + ph) * m.k);
      const along = m.axis ? p.axis : Vector3.Up();
      node.scaling.copyFrom(p.scale.multiply(new Vector3(1 + along.x * by, 1 + along.y * by, 1 + along.z * by)));
    }
      break;
    case 'slide':
      node.position.copyFrom(p.pos.add(p.axis.scale(g * ((m.mid ?? 0) + Math.sin(t * w * m.hz + ph) * m.m))));
      break;
  }
}

