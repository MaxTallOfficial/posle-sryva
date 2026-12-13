// Грядки в сцене: поставить (вскопать), посадить, рост, сбор, перенос пустой, продажа. Правила — sim/beds.ts.
// ТЗ убежища 6.2 (грядка), Экон 4. Модель — art/export/bed.glb: варианты bed (вскопана), bed_planted (растёт),
// у каждого узлы crop_1…4 (кусты), use (где стоит герой), bubble (жетон).
// Растения — art/export/crop_<культура>_<стадия>.glb: s1 (всход), s3 (куст), ripe (созрело); корень — по имени файла.
// Сбор жестом по нескольким грядкам — потом (ТЗ 10, п. 6): пока касанием.
import {
  LoadAssetContainerAsync,
  MeshBuilder,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type AssetContainer,
  type Scene,
  type ShadowGenerator,
} from '@babylonjs/core';
import { play } from './audio';
import bedUrl from '../../art/export/bed.glb?url';
import floraUrl from '../../art/export/flora.glb?url';
import { reachFor, type Hero } from './hero';
import type { HeroModel } from './heroModel';
import type { Outline } from './outline';
import { bodyRect, type Placeable, type Placer } from './place';
import { touchPoint } from './ik';
import type { Opened } from './saveStore';
import {
  bedPhase, canDig, canMoveBed, digPrice, growth, registry, seedFor, sellPrice,
  type Bed, type Shelter,
 CROPS,
  type CropId,
} from './sim/index.ts';
import { iconUrl, type Stations } from './stations';
import { duration, ITEM_NAME, low, MSG } from './strings';
import type { GainHud } from './ui/gain';
import { serverNow } from './net';

export interface BedDeps {
  scene: Scene;
  placer: Placer;
  outline: Outline;
  shadows: ShadowGenerator;
  toonify(meshes: AbstractMesh[]): void;
  hero: Hero;
  model(): HeroModel | null;
  save: Opened;
  gain: GainHud;
  stations: Stations;
  /** пустая грядка: выбрать семена */
  pickSeed(id: string): void;
  /** вскопали, посадили, собрали — счёт для обучения и перерисовка */
  onChange(what: 'dug' | 'planted' | 'harvested' | 'sold'): void;
}

const CROP_MODELS = import.meta.glob<string>(
  '../../art/export/crop_{potato,carrot,corn,pumpkin,chamomile,flax,rapeseed,pepper}_{s1,s3,ripe}.glb',
  { query: '?url', import: 'default', eager: true },
);
const ownUrl = (crop: CropId, stage: string): string | undefined =>
  registry().models[`${crop}_${stage}`] ?? CROP_MODELS[`../../art/export/crop_${crop}_${stage}.glb`];
/** своего всхода нет (кукуруза, тыква, ромашка) — картофельный: уменьшенная зрелая выглядит созревшей */
const cropUrl = (crop: CropId, stage: string): string | undefined =>
  ownUrl(crop, stage) ?? (stage === 's1' ? ownUrl('potato', 's1') : undefined);
/** тыква — одна плеть на всю грядку (модель 1,2 м), остальные — кустом в каждое из четырёх мест */
const ONE_PER_BED = new Set<string>(['pumpkin']);
/** зрелая кукуруза в модели 1,94 м — в игре 1,4 м, ниже героя и не заслоняет соседние грядки */
const SIZE: Partial<Record<string, number>> = { corn: 1.4 / 1.94 };

/** Что растёт на грядке сейчас: созревшее или половина срока и куст, иначе всход; нет своей стадии — ripe */
function cropStage(crop: CropId, ripe: boolean, k: number): string {
  if (ripe) return 'ripe';
  if (k >= 0.5 && ownUrl(crop, 's3')) return 's3';
  return ownUrl(crop, 's1') || k < 0.75 ? 's1' : 'ripe';
}

/** Размер растения в долях модели; у куста лещины вместо модели — от TOP */
function cropScale(crop: CropId, stage: string | undefined, k: number, sway: number): number {
  if (!stage) return TOP * (sway || 0.15 + 0.85 * k);
  if (sway) return sway;
  if (stage === 'ripe') return 0.15 + 0.7 * k; // растёт моделью созревшего: своих стадий нет
  return ownUrl(crop, 's3') ? 1 : 1 + k;
}

interface View {
  id: string;
  item: Placeable;
  /** какой вариант модели стоит: bed или bed_planted */
  variant: string;
  root: TransformNode | null;
  meshes: AbstractMesh[];
  crops: TransformNode[];
  /** стадия своей модели растения; нет — стоит куст лещины вместо модели */
  stage?: string;
  jeton: HTMLButtonElement;
  jetonKey: string;
  ghost: boolean;
  t: number;
  /** фаза прошлого кадра: по переходу в «созрел» звенит */
  phase?: string;
}

const OUTLINE_ID = 60;
const CROP_IMG = () => `<img src="${iconUrl('bed_planted') ?? ''}" alt="">`;
const cropName = (bed: Bed) => ITEM_NAME[Object.keys(CROPS[bed.crop ?? 'potato'].yield)[0] as keyof typeof ITEM_NAME];
const TOP = 0.32; // ботва в полный рост — треть куста лещины, ~0,5 м (ТЗ 7.3: высота 0,15–0,5)
const REASON = { no_shovel: MSG.needShovel, no_credits: MSG.noCredits, exists: MSG.bedExists } as const;

export class BedScene {
  private views = new Map<string, View>();
  private box: Promise<AssetContainer>;
  /** куст лещины из флоры, уменьшенный: вместо растения, у которого нет модели (культуры модов) */
  private flora: Promise<AssetContainer>;
  private cropBoxes = new Map<string, Promise<AssetContainer | null>>();
  private ghostView: View | null = null;

  private constructor(private d: BedDeps) {
    this.box = LoadAssetContainerAsync(bedUrl, d.scene, { pluginExtension: '.glb' }).then((b) => {
      d.toonify(b.meshes);
      return b;
    });
    this.flora = LoadAssetContainerAsync(floraUrl, d.scene, { pluginExtension: '.glb' }).then((b) => {
      d.toonify(b.meshes);
      return b;
    });
  }

  static async create(deps: BedDeps) {
    const s = new BedScene(deps);
    await s.box;
    for (const id of s.shelter.beds.keys()) s.spawn(id, false);
    deps.scene.onBeforeRenderObservable.add(() => s.update(Math.min(deps.scene.getEngine().getDeltaTime() / 1000, 0.1)));
    return s;
  }

  private get shelter(): Shelter {
    return this.d.save.shelter;
  }

  // ---------- что видит лента стройки ----------
  /** Цена следующей грядки и можно ли её вскопать сейчас */
  offer(): { price: number; why: string | null } {
    const id = this.nextId();
    const c = canDig(this.shelter, id);
    return { price: digPrice(this.shelter.beds.size), why: c.ok ? null : REASON[c.reason] };
  }

  get placing(): { fits: boolean } | null {
    const g = this.ghostView;
    return g ? { fits: this.d.placer.fits(g.item) } : null;
  }

  /** Выбранная в стройке пустая грядка: её можно продать */
  get selected(): { id: string; price: number } | null {
    const p = this.d.placer.selectedItem;
    const v = p && [...this.views.values()].find((x) => x.item === p && !x.ghost);
    const bed = v && this.shelter.beds.get(v.id);
    return v && bed && canMoveBed(bed) ? { id: v.id, price: sellPrice(this.shelter.beds.size) } : null;
  }

  /** Новая грядка встаёт на свободную клетку у центра кадра */
  place(): boolean {
    this.cancelPlace();
    const origin = this.d.stations.freeSpot(1, 1);
    if (!origin) return false;
    const id = this.nextId();
    this.ghostView = this.spawn(id, true, origin);
    this.d.placer.focus(this.ghostView.item);
    return true;
  }

  /** Вскопать на выбранном месте: кредиты и копка лопаты; герой идёт копать */
  confirmPlace(): { ok: true } | { ok: false; why: string } {
    const g = this.ghostView;
    if (!g) return { ok: false, why: MSG.noBed };
    if (!this.d.placer.fits(g.item)) return { ok: false, why: MSG.cantDig };
    const r = this.d.save.act({ t: 'dig', id: g.id, place: { i: g.item.origin.i, j: g.item.origin.j, rot: g.item.rot } });
    if (!r.ok || r.t !== 'dig') return { ok: false, why: r.t === 'dig' && r.reason ? REASON[r.reason as keyof typeof REASON] ?? MSG.cantDig : MSG.cantDig };
    g.ghost = false;
    this.ghostView = null;
    this.d.placer.focus(null);
    this.setAlpha(g, 1);
    this.d.gain.say(MSG.bedDug(r.price ?? 0), 'bed');
    if (r.toolBroke) this.d.gain.say(MSG.shovelBroke, 'tool_shovel_wood');
    this.walkAndPlay(g, 'dig');
    this.d.save.save();
    this.d.onChange('dug');
    return { ok: true };
  }

  cancelPlace() {
    const g = this.ghostView;
    if (!g) return;
    this.ghostView = null;
    this.d.placer.focus(null);
    this.drop(g);
  }

  sell(id: string) {
    const v = this.views.get(id);
    if (!v) return;
    const r = this.d.save.act({ t: 'sell', id });
    if (!r.ok || r.t !== 'sell') return;
    this.d.placer.focus(null);
    this.drop(v);
    this.d.gain.say(MSG.bedSold(r.credits), 'bed');
    this.d.save.save();
    this.d.onChange('sold');
  }

  // ---------- касание ----------
  /** Тап по грядке; false — это не грядка */
  tap(itemId: string): boolean {
    const v = [...this.views.values()].find((x) => x.item.id === itemId);
    if (!v || v.ghost) return false;
    this.act(v);
    return true;
  }

  /** Что сделает кнопка действия у грядки: собрать спелое или открыть (посадка, срок); null — это не грядка */
  kindOf(itemId: string): 'gather' | 'open' | null {
    const v = [...this.views.values()].find((x) => x.item.id === itemId);
    if (!v || v.ghost) return null;
    const bed = this.shelter.beds.get(v.id);
    return bed && bedPhase(bed, serverNow()) === 'ripe' ? 'gather' : 'open';
  }

  private act(v: View) {
    const bed = this.shelter.beds.get(v.id);
    if (!bed) return;
    const now = serverNow();
    const phase = bedPhase(bed, now);
    if (phase === 'growing') {
      this.d.gain.say(MSG.ripeIn(cropName(bed), duration(bed.readyAt - now)), 'bed_planted');
      return;
    }
    if (phase === 'empty' && !seedFor(this.shelter.storage)) {
      this.d.gain.say(MSG.noSeeds, 'seed_potato');
      return;
    }
    if (phase === 'empty') return this.d.pickSeed(v.id);
    this.walkAndPlay(v, 'gather', () => {
      const b = this.shelter.beds.get(v.id);
      if (!b) return;
      const at = serverNow();
      if (bedPhase(b, at) === 'ripe') {
        const r = this.d.save.act({ t: 'harvest', id: v.id });
        if (!r.ok || r.t !== 'harvest') return;
        for (const [res, n] of Object.entries(r.gained) as [keyof typeof ITEM_NAME, number][]) {
          this.d.gain.gain(res as never, n, this.shelter.storage.count(res as never));
        }
        this.d.save.save();
        void play('harvest');
        this.d.onChange('harvested');
      }
    });
  }

  /** Посадить выбранную культуру: подойти и сделать дело, если грядка ещё пуста. */
  plantAt(id: string, crop: CropId): void {
    const v = this.views.get(id);
    const bed = this.shelter.beds.get(id);
    if (!v || !bed || bedPhase(bed, serverNow()) !== 'empty') return;
    this.walkAndPlay(v, 'plant', () => {
      const b = this.shelter.beds.get(id);
      if (!b || bedPhase(b, serverNow()) !== 'empty' || !this.d.save.act({ t: 'plant', id, crop }).ok) return;
      this.d.save.save();
      this.d.onChange('planted');
    });
  }

  /** Подойти к грядке, сыграть действие, по концу — сделать дело */
  private walkAndPlay(v: View, clip: string, then?: () => void) {
    this.d.stations.cancelWork();
    const use = this.point(v, 'use') ?? v.item.node.position.add(new Vector3(0, 0, 1.1));
    const center = v.item.node.position.clone();
    const go = () => {
      const m = this.d.model();
      m?.put('stow');
      const digs = clip === 'dig';
      if (m) m.play(clip, { repeat: 1, touch: touchPoint(v.item.node, this.d.hero.position),
        onSwing: digs ? () => void play('swing_shovel') : undefined, onHit: digs ? () => void play('hit_earth') : undefined });
      then?.();
    };
    const r = this.d.placer.rectOf(v.item);
    const body = bodyRect(v.item, r) ?? r;
    if (this.d.hero.free(use.x, use.z)) this.d.hero.walkTo(this.d.hero.snug(new Vector3(use.x, 0, use.z), body, reachFor(clip)), go, center);
    else this.d.hero.approach(body, go, reachFor(clip));
  }

  // ---------- модели ----------
  private nextId() {
    let n = 1;
    while (this.shelter.beds.has(String(n)) || this.views.has(String(n))) n++;
    return String(n);
  }

  private spawn(id: string, ghost: boolean, origin?: { i: number; j: number }): View {
    const saved = this.shelter.places.get('bed.' + id);
    const holder = new TransformNode('bed.' + id, this.d.scene);
    const item = this.d.placer.add({
      id: 'bed.' + id, node: holder, w: 1, d: 1, rot: (saved?.rot ?? 0) as 0, movable: true, at: Vector3.Zero(),
      origin: origin ?? (saved ? { i: saved.i, j: saved.j } : this.d.stations.freeSpot(1, 1) ?? { i: 0, j: 0 }),
      // грядка проходима: по ней ходят
      solid: [],
    });
    const jeton = document.createElement('button');
    jeton.type = 'button';
    jeton.className = 'st-jeton';
    jeton.hidden = true;
    jeton.addEventListener('pointerdown', (e) => e.stopPropagation());
    this.d.stations.jetons.append(jeton);
    const v: View = { id, item, variant: '', root: null, meshes: [], crops: [], jeton, jetonKey: '', ghost, t: Math.random() * 10 };
    jeton.addEventListener('click', () => this.act(v));
    // касание грядки: короб на всю клетку
    const tap = MeshBuilder.CreateBox(holder.name + '.tap', { width: 1.3, height: 0.4, depth: 1.3 }, this.d.scene);
    tap.parent = holder;
    tap.position.y = 0.2;
    tap.visibility = 0;
    this.views.set(id, v);
    void this.show(v, 'bed');
    return v;
  }

  private cropBox(url: string): Promise<AssetContainer | null> {
    let box = this.cropBoxes.get(url);
    if (!box) {
      box = LoadAssetContainerAsync(url, this.d.scene, { pluginExtension: '.glb' }).then((b) => {
        this.d.toonify(b.meshes);
        return b;
      }).catch((e) => {
        console.warn('[bed] нет модели растения', url, e);
        return null;
      });
      this.cropBoxes.set(url, box);
    }
    return box;
  }

  private async show(v: View, variant: string, crop?: CropId, stage?: string) {
    const key = stage ? `${variant}:${crop}:${stage}` : variant;
    if (v.variant === key) return;
    v.variant = key;
    const box = await this.box;
    // модель растения ждём до уборки старого: иначе при смене стадии грядка мигает пустой
    const url = crop && stage ? cropUrl(crop, stage) : undefined;
    const plant = url ? await this.cropBox(url) : null;
    if (v.variant !== key || !this.views.has(v.id)) return;
    this.clear(v);
    const top = box.rootNodes[0] as TransformNode;
    const proto = top.getChildTransformNodes(true).find((n) => n.name === variant);
    if (!proto) return;
    const axes = new TransformNode(v.item.id + '.axes', this.d.scene);
    axes.parent = v.item.node;
    axes.rotationQuaternion = top.rotationQuaternion?.clone() ?? null;
    axes.scaling.copyFrom(top.scaling);
    proto.instantiateHierarchy(axes, { doNotInstantiate: true }, (src, copy) => { copy.name = src.name; });
    v.root = axes;
    v.meshes = axes.getChildMeshes(false).filter((m) => m.getTotalVertices() > 0);
    v.crops = [];
    if (variant === 'bed_planted') {
      const from = plant ?? await this.flora;
      if (v.root !== axes) return;
      v.stage = plant ? stage : undefined;
      const ftop = from.rootNodes[0] as TransformNode;
      const bush = ftop.getChildTransformNodes(true).find((n) => n.name === (plant ? `crop_${crop}_${stage}` : 'bush_hazel'))
        ?? (plant ? ftop.getChildTransformNodes(true)[0] : undefined);
      const one = !!plant && ONE_PER_BED.has(crop!);
      const spots = axes.getChildTransformNodes(false).concat(axes.getChildMeshes(false)).filter((n) => /\.crop_\d$/.test(n.name));
      for (const [i, spot] of spots.entries()) {
        spot.setEnabled(false); // колышек с биркой — вид только что посаженной грядки
        if (one && i) continue;
        const at = new TransformNode(`${v.item.id}.top${i}`, this.d.scene);
        at.parent = v.item.node;
        spot.computeWorldMatrix(true);
        const w = spot.getAbsolutePosition();
        if (!one) at.position.set(w.x - v.item.node.position.x, 0, w.z - v.item.node.position.z);
        at.position.y = plant ? w.y - v.item.node.position.y : 0; // модель растения — от земли грядки
        at.rotation.y = i * 1.7;
        const conv = new TransformNode(at.name + '.axes', this.d.scene);
        conv.parent = at;
        conv.rotationQuaternion = ftop.rotationQuaternion?.clone() ?? null;
        conv.scaling.copyFrom(ftop.scaling);
        bush?.instantiateHierarchy(conv, { doNotInstantiate: true }, (src, copy) => { copy.name = src.name; });
        for (const n of conv.getChildMeshes(false)) {
          if (/Crown_hull|Body_broken|Details_whole/.test(n.name)) n.setEnabled(false);
          else if (n.getTotalVertices() > 0) {
            n.isPickable = false;
            n.metadata = { leaf: n.name === 'Leaves' || n.parent?.name === 'Leaves' };
            v.meshes.push(n);
          }
        }
        v.crops.push(at);
      }
      this.scaleCrops(v, this.shelter.beds.get(v.id));
    }
    const id = OUTLINE_ID + (Number(v.id) % 30);
    for (const m of v.meshes) {
      m.receiveShadows = true;
      m.isPickable = false;
      this.d.shadows.addShadowCaster(m, false);
      // листья ботвы без обводки, как у кустов (вырез по альфе)
      if ((m.metadata as { leaf?: boolean } | null)?.leaf) this.d.outline.addCutout([m], -1);
      else this.d.outline.add([m], id, m.name.endsWith('Details'));
    }
    this.setAlpha(v, v.ghost ? 0.55 : 1);
  }

  private clear(v: View) {
    if (!v.root) return;
    this.d.outline.remove(v.meshes);
    for (const m of v.meshes) this.d.shadows.removeShadowCaster(m, false);
    v.root.dispose(false, false);
    for (const c of v.crops) c.dispose(false, false);
    v.root = null;
    v.meshes = [];
    v.crops = [];
  }

  private drop(v: View) {
    this.d.placer.remove(v.item);
    this.clear(v);
    v.jeton.remove();
    v.item.node.dispose();
    this.views.delete(v.id);
  }

  private setAlpha(v: View, a: number) {
    for (const m of v.meshes) m.visibility = a;
  }

  private point(v: View, name: string): Vector3 | null {
    const n = v.root?.getChildTransformNodes(false).find((x) => x.name.endsWith('.' + name));
    if (!n) return null;
    n.computeWorldMatrix(true);
    return n.getAbsolutePosition().clone();
  }

  // ---------- кадр ----------
  private update(dt: number) {
    const now = serverNow();
    for (const v of this.views.values()) {
      v.t += dt;
      const bed: Bed | undefined = this.shelter.beds.get(v.id);
      const phase = bed ? bedPhase(bed, now) : 'empty';
      if (v.phase === 'growing' && phase === 'ripe' && Vector3.Distance(v.item.node.position, this.d.hero.position) < 20) void play('crop_ripe');
      v.phase = phase;
      // переносить можно только пустую (Экон 4)
      v.item.movable = v.ghost || !bed || canMoveBed(bed);
      if (phase === 'empty') void this.show(v, 'bed');
      else {
        const crop = bed!.crop ?? 'potato';
        void this.show(v, 'bed_planted', crop, cropStage(crop, phase === 'ripe', growth(bed!, now, this.shelter.base.tutorial)));
      }
      this.scaleCrops(v, bed);
      this.jeton(v, phase, bed, now);
    }
  }

  /** ботва растёт; созревшая покачивается */
  private scaleCrops(v: View, bed: Bed | undefined) {
    if (!bed) return;
    const now = serverNow();
    const k = growth(bed, now, this.shelter.base.tutorial);
    const ripe = bedPhase(bed, now) === 'ripe';
    for (const [i, c] of v.crops.entries()) {
      const size = v.stage === 'ripe' ? SIZE[bed.crop ?? ''] ?? 1 : 1;
      c.scaling.setAll(size * cropScale(bed.crop ?? 'potato', v.stage, k, ripe ? 1 + Math.sin(v.t * 3 + i) * 0.04 : 0));
    }
  }

  private jeton(v: View, phase: string, bed: Bed | undefined, now: number) {
    const el = v.jeton;
    let kind = '';
    let html = '';
    if (!v.ghost && !this.d.stations.building && bed) {
      if (phase === 'ripe') {
        kind = 'ready';
        html = `${CROP_IMG()}`;
      } else if (phase === 'growing') {
        kind = 'work';
        html = `${CROP_IMG()}<b>${duration(bed.readyAt - now)}</b>`;
      }
    }
    if (!kind) {
      el.hidden = true;
      return;
    }
    const key = kind + html;
    if (key !== v.jetonKey) {
      v.jetonKey = key;
      el.className = `st-jeton ${kind}`;
      el.innerHTML = html;
      el.setAttribute('aria-label', phase === 'ripe' ? `Грядка: ${low(cropName(bed!))} — урожай готов. Собрать` : `Грядка: ${low(cropName(bed!))} созреет через ${duration(bed!.readyAt - now)}`);
    }
    const at = this.point(v, 'bubble') ?? v.item.node.position.add(new Vector3(0, 1, 0));
    const s = this.d.stations.project(at);
    el.hidden = !s;
    if (s) el.style.transform = `translate(${s.x}px, ${s.y}px) scale(${this.d.stations.scale})`;
  }
}
