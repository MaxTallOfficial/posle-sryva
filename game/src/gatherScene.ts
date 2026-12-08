// Добыча в сцене: точки двора, подход героя, удары и сбор руками, уход модели. Правила и числа — sim/, здесь только показ.
// ТЗ убежища 2.1–2.3, 6.1–6.2; договор узлов моделей — шапки art/source/yard_sources/export_yard_sources.py
// и art/source/mower/export_mower.py.
//
// Новая точка — строка в POINTS. Новый вид (дерево) — ещё строка в LOOKS; вид пня после дерева — LOOKS.stump.
import {
  LoadAssetContainerAsync,
  MeshBuilder,
  Quaternion,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type AssetContainer,
  type Scene,
  type ShadowGenerator,
  type StandardMaterial,
} from '@babylonjs/core';
import toolsHeroUrl from '../../art/export/tools_hero.glb?url';
import toolsT1Url from '../../art/export/tools_t1.glb?url';
import yardUrl from '../../art/export/yard_sources.glb?url';
import type { Hero, Rect } from './hero';
import type { HeroModel } from './heroModel';
import { fromBlender } from './look';
import type { Outline } from './outline';
import type { Placeable, Placer } from './place';
import type { Opened } from './saveStore';
import {
  NODES, TOOLS, entries, gatherByHand, hit, isBroken, isDepleted, makeTool, pickTool, touchNode,
  type Node, type NodeDef, type NodeId, type ResourceId, type Tool, type ToolId, type Yield,
} from './sim/index.ts';
import type { GainHud } from './ui/gain';

// ---------- данные ----------
interface Look {
  /** файл и корень модели в нём; нет — модель уже стоит в сцене (Point.item) */
  model?: { url: string; root: string };
  /** площадка в клетках */
  cells: [number, number];
  /** сама вещь, м: ширина, высота, глубина — для тапа и столкновений */
  size: [number, number, number];
  /** сквозь вещь можно ходить */
  walk?: boolean;
  /** клип героя */
  clip: string;
  /** пустышки, где стоит герой (+Z — куда смотрит); берётся ближайшая свободная */
  stand: string[];
  /** что пропадает, когда осталось не больше этой доли точки */
  stages?: { at: number; hide: string }[];
  /** доска, которую герой рвёт: по одной на порцию */
  pull?: { node: string; axis: 'x' | 'z'; deg: number }[];
}

const yard = (root: string) => ({ url: yardUrl, root });
const LOOKS: Record<string, Look> = {
  deadwood_a: { model: yard('deadwood_a'), cells: [2, 1], size: [1.6, 0.4, 0.9], walk: true, clip: 'gather', stand: ['use'] },
  deadwood_b: { model: yard('deadwood_b'), cells: [2, 1], size: [2.5, 0.3, 0.5], walk: true, clip: 'gather', stand: ['use'] },
  fence_old_a: {
    model: yard('fence_old_a'), cells: [2, 1], size: [2, 1.1, 0.2], clip: 'pull_board', stand: ['use'],
    pull: [{ node: 'board_pull', axis: 'x', deg: 65 }],
  },
  fence_old_b: {
    model: yard('fence_old_b'), cells: [2, 1], size: [2, 1.1, 0.2], clip: 'pull_board', stand: ['use'],
    pull: [{ node: 'board_pull', axis: 'z', deg: 25 }],
  },
  pallets: {
    model: yard('pallets'), cells: [1, 1], size: [1.2, 0.3, 0.8], clip: 'pull_board', stand: ['use'],
    stages: [{ at: 0.5, hide: 'pallet_top' }],
    pull: [{ node: 'board_top', axis: 'x', deg: -60 }, { node: 'board_bottom', axis: 'x', deg: -60 }],
  },
  mower_wreck: {
    cells: [1, 2], size: [0.7, 0.9, 1.4], clip: 'pick_pry', stand: ['SearchStand_L', 'SearchStand_R'],
    stages: [{ at: 0.5, hide: 'MotorCover' }],
  },
};

interface Point {
  /** постоянный номер: по нему точка хранится в сохранении — не менять и не отдавать другой точке */
  id: string;
  def: NodeId;
  look: string;
  /** центр площадки: восток, север, м (округляется до клеток) */
  at: [number, number];
  /** поворот, градусы против часовой стрелки сверху */
  yaw?: number;
  /** сдвиг модели на восток внутри площадки, м */
  shift?: number;
  /** модель уже стоит на сетке под этим именем */
  item?: string;
}

// раскладка прототипа двора; числа точек каждого вида — таблица 2.3
const POINTS: Point[] = [
  { id: 'deadwood_1', def: 'deadwood', look: 'deadwood_a', at: [-3, -2.25], yaw: 8 },
  { id: 'deadwood_2', def: 'deadwood', look: 'deadwood_b', at: [4.5, -2.25], yaw: -7 },
  { id: 'deadwood_3', def: 'deadwood', look: 'deadwood_a', at: [-7.5, 5.25], yaw: -10 },
  { id: 'deadwood_4', def: 'deadwood', look: 'deadwood_b', at: [-10.5, -2.25], yaw: 6 },
  // секции по 2 м стоят парами вплотную: площадки по 3 м, сдвиг навстречу
  { id: 'fence_1', def: 'fence_section', look: 'fence_old_a', at: [7.5, -5.25], shift: 0.5 },
  { id: 'fence_2', def: 'fence_section', look: 'fence_old_b', at: [10.5, -5.25], shift: -0.5 },
  { id: 'fence_3', def: 'fence_section', look: 'fence_old_a', at: [13.5, -5.25], shift: 0.5 },
  { id: 'fence_4', def: 'fence_section', look: 'fence_old_b', at: [16.5, -5.25], shift: -0.5 },
  { id: 'pallets_1', def: 'pallet_stack', look: 'pallets', at: [0.75, -3.75] },
  { id: 'pallets_2', def: 'pallet_stack', look: 'pallets', at: [-8.25, 0.75], yaw: 5 },
  { id: 'mower_frame_1', def: 'mower_frame', look: 'mower_wreck', at: [-3.4, 2.4], item: 'mowerWreck' },
];

const toolUrl = (id: ToolId) => (['tool_axe_stone', 'tool_pick_stone', 'tool_shovel_wood'].includes(id) ? toolsHeroUrl : toolsT1Url);

// тексты черновые (ТЗ 6.3)
const TOOL_TEXT = {
  axe: { need: 'Нужен топор', broke: 'Топор сломался', icon: 'tool_axe_stone' },
  pickaxe: { need: 'Нужна кирка', broke: 'Кирка сломалась', icon: 'tool_pick_stone' },
};

const OUTLINE_ID = 10; // номера контура точек: 10, 11, …; меньшие — у вещей в main.ts
const SHRINK = 0.25; // модель уходит, с
const DECAL = 30; // след на земле гаснет, с
const SHAKE = 0.22; // вздрагивает от удара, с

export interface GatherDeps {
  scene: Scene;
  placer: Placer;
  outline: Outline;
  shadows: ShadowGenerator;
  toonify(meshes: AbstractMesh[]): void;
  hero: Hero;
  model(): HeroModel | null;
  /** предмет в руку героя; null — пусто */
  hold(url: string, name: string | null): Promise<void>;
  hud: GainHud;
  save: Opened;
  /** инструменты только для проверки: не сохраняются */
  devTools?: Tool[];
}

interface Pull { node: TransformNode; rest: Quaternion; axis: Vector3; rad: number; k: number; on: boolean }

/** точка, которая стоит в сцене */
interface View {
  point: Point;
  look: Look;
  item: Placeable;
  holder: TransformNode;
  base: Vector3;
  meshes: AbstractMesh[];
  pulls: (Pull | null)[];
  shake: number;
}

interface Job {
  view: View;
  node: Node;
  tool: Tool | null;
  phase: 'walk' | 'equip' | 'work';
  /** на какой модели героя и для какой порции запущен клип */
  model: HeroModel | null;
  portion: number;
  /** клип дошёл до касания, удар ещё не посчитан */
  struck: boolean;
}

export class GatherScene {
  private views = new Map<string, View>(); // по имени на сетке
  private boxes = new Map<string, Promise<AssetContainer>>();
  private leaving: { view: View; t: number; decal?: AbstractMesh }[] = [];
  private job: Job | null = null;
  private breaking = false;
  private saveFailed = false;

  private constructor(private d: GatherDeps) {}

  static async create(deps: GatherDeps) {
    const g = new GatherScene(deps);
    await Promise.all(POINTS.map((p) => g.spawn(p)));
    if (deps.save.rejected) deps.hud.say('Сохранение не читается. Убежище начато заново, старая запись отложена');
    deps.scene.onBeforeRenderObservable.add(() => g.update(Math.min(deps.scene.getEngine().getDeltaTime() / 1000, 0.1)));
    // недособранная порция тоже хранится: игрок может закрыть вкладку посреди дела
    window.addEventListener('pagehide', () => g.save());
    document.addEventListener('visibilitychange', () => document.hidden && g.save());
    return g;
  }

  // ---------- ввод ----------
  /** Тап по объекту сетки; false — это не точка добычи */
  tap(itemId: string): boolean {
    const view = this.views.get(itemId);
    if (!view) return false;
    if (this.job?.view === view) return true;
    this.cancel();
    const node = touchNode(this.d.save.shelter, view.point.id, view.point.def);
    const def: NodeDef = NODES[node.def];
    let tool: Tool | null = null;
    if (def.mode === 'hit') {
      tool = pickTool(node, [...this.d.save.shelter.base.tools, ...(this.d.devTools ?? [])]) ?? null;
      if (!tool) {
        this.d.hero.stop();
        this.d.hud.say(TOOL_TEXT[def.tool].need, TOOL_TEXT[def.tool].icon);
        return true;
      }
    }
    const job: Job = { view, node, tool, phase: 'walk', model: null, portion: -1, struck: false };
    this.job = job;
    const { hero } = this.d;
    const arrive = () => this.arrived(job);
    const stand = this.stand(view);
    if (stand) hero.walkTo(stand.at, arrive, stand.face);
    else hero.approach(this.d.placer.rectOf(view.item), arrive);
    return true;
  }

  /** Ближайшая к герою точка, с которой идёт этот ресурс; null — во дворе такой не осталось */
  nearest(res: ResourceId): string | null {
    const p = this.d.hero.position;
    let best: { id: string; d: number } | null = null;
    for (const [id, v] of this.views) {
      const node = this.d.save.shelter.nodes.get(v.point.id);
      const def: NodeDef = NODES[node?.def ?? v.point.def];
      if (!(res in def.yield)) continue;
      const d = Vector3.DistanceSquared(v.holder.position, p);
      if (!best || d < best.d) best = { id, d };
    }
    return best?.id ?? null;
  }

  /** Игрок занялся другим: работа прервана, сделанное остаётся */
  cancel() {
    const job = this.job;
    if (!job) return;
    this.job = null;
    for (const p of job.view.pulls) if (p) p.on = false;
    if (job.phase !== 'walk') {
      const m = this.d.model();
      if (m?.playing === job.view.look.clip) m.stop();
      m?.put('stow');
      this.save();
    }
  }

  private stand(v: View) {
    const p = this.d.hero.position;
    const free = v.look.stand
      .map((n) => find(v.holder, n))
      .filter((n) => n !== undefined)
      .map((n) => {
        const w = n.computeWorldMatrix(true);
        const at = n.getAbsolutePosition().clone();
        return { at, face: at.add(Vector3.TransformNormal(Vector3.Forward(), w)) };
      })
      .filter((s) => this.d.hero.free(s.at.x, s.at.z));
    free.sort((a, b) => Vector3.DistanceSquared(a.at, p) - Vector3.DistanceSquared(b.at, p));
    return free[0];
  }

  private arrived(job: Job) {
    if (this.job !== job) return;
    const { view, tool } = job;
    // ходьба зовёт и тогда, когда герой упёрся по дороге
    const r = this.d.placer.rectOf(view.item);
    const p = this.d.hero.position;
    if (Math.hypot(Math.max(r.x0 - p.x, 0, p.x - r.x1), Math.max(r.z0 - p.z, 0, p.z - r.z1)) > 1) {
      this.cancel();
      this.d.hud.say('К этому месту не подойти');
      return;
    }
    if (!tool) {
      this.d.model()?.put('stow');
      job.phase = 'work';
      return;
    }
    job.phase = 'equip';
    this.d.hold(toolUrl(tool.def), tool.def).then(
      () => {
        if (this.job === job) job.phase = 'work';
        else if (!this.job) this.d.model()?.put('stow'); // ушёл, пока инструмент грузился
      },
      (e) => {
        console.error('[gather] инструмент не загрузился', e);
        if (this.job === job) this.cancel();
      },
    );
  }

  // ---------- кадр ----------
  private update(dt: number) {
    this.animate(dt);
    const model = this.d.model();
    if (!model) return;
    // сломанный инструмент пропадает из рук, когда клип поломки кончился или прерван
    if (this.breaking && model.playing !== 'tool_break') {
      this.breaking = false;
      if (!this.job?.tool) void this.d.hold('', null);
    }
    const job = this.job;
    if (!job || job.phase === 'walk') return;
    if (this.d.hero.isMoving) this.cancel();
    else if (job.phase === 'work') {
      if (job.tool) this.workTool(job, job.tool, model);
      else this.workHands(job, model, dt);
    }
  }

  // Из onHit нельзя останавливать клип (HeroModel.update ещё с ним работает): там только отметка, счёт — здесь, в том же кадре.
  private workTool(job: Job, tool: Tool, model: HeroModel) {
    const { view, node } = job;
    if (job.struck) {
      job.struck = false;
      const r = hit(node, tool, this.d.save.shelter.storage);
      if (!r.ok) {
        console.warn('[gather] удар не прошёл:', r.reason);
        this.cancel();
        return;
      }
      view.shake = SHAKE;
      this.gained(r.gained);
      if (r.depleted) this.deplete(view, r.leaves);
      else this.stage(view, node);
      if (r.toolBroke) {
        const { base } = this.d.save.shelter;
        base.tools = base.tools.filter((t) => !isBroken(t));
        this.job = null;
        const kind = TOOLS[tool.def].kind;
        if (kind !== 'shovel') this.d.hud.say(TOOL_TEXT[kind].broke, TOOL_TEXT[kind].icon);
        model.play('tool_break');
        this.breaking = true;
        this.save();
      } else if (r.depleted) this.cancel();
      else this.save();
      return;
    }
    // клип — петля: бьёт сам, пока не остановим; заново — только если сменился герой или клип перебили
    if (job.model !== model || model.playing !== view.look.clip) {
      job.model = model;
      model.play(view.look.clip, { repeat: Infinity, onHit: () => (job.struck = this.job === job) });
    }
  }

  private workHands(job: Job, model: HeroModel, dt: number) {
    const { view, node } = job;
    // один клип на порцию; время порции — из таблицы, ресурс приходит в её конце
    if (job.model !== model || job.portion !== node.left) {
      job.model = model;
      job.portion = node.left;
      const def: NodeDef = NODES[node.def];
      const pull = view.pulls[def.mode === 'hand' ? def.units - node.left : 0];
      model.play(view.look.clip, {
        onHit: () => {
          if (this.job !== job) return;
          if (pull) pull.on = true;
          else view.shake = SHAKE;
        },
      });
    }
    const r = gatherByHand(node, dt, this.d.save.shelter.storage, Math.random);
    if (!r.units) return;
    this.gained(r.gained);
    if (r.depleted) {
      this.deplete(view);
      this.cancel();
    } else {
      this.stage(view, node);
      this.save();
    }
  }

  private gained(y: Yield) {
    for (const [id, n] of entries(y)) this.d.hud.gain(id, n, this.d.save.shelter.storage.count(id));
  }

  private save() {
    if (this.d.save.save()) this.saveFailed = false;
    else if (!this.saveFailed) {
      this.saveFailed = true;
      this.d.hud.say('Прогресс не сохраняется: хранилище браузера недоступно');
    }
  }

  // ---------- модели ----------
  private load(url: string) {
    let box = this.boxes.get(url);
    if (!box) {
      box = LoadAssetContainerAsync(url, this.d.scene, { pluginExtension: '.glb' }).then((b) => {
        this.d.toonify(b.meshes);
        for (const m of b.meshes) {
          const mat = m.material as StandardMaterial | null;
          if (m.name !== 'decal' || !mat?.diffuseTexture) continue;
          mat.diffuseTexture.hasAlpha = true;
          mat.useAlphaFromDiffuseTexture = true;
          mat.zOffset = -1;
        }
        return b;
      });
      this.boxes.set(url, box);
    }
    return box;
  }

  /** Поставить точку такой, какой она сохранена; убранную — не ставить */
  private async spawn(point: Point) {
    const { placer, scene, save } = this.d;
    const node = save.shelter.nodes.get(point.id);
    const gone = node !== undefined && isDepleted(node);
    // после дерева под тем же номером стоит пень: его вид — по имени точки в таблице
    const name = node && node.def !== point.def ? node.def : point.look;
    const look = LOOKS[name];
    if (!look) {
      console.warn('[gather] нет вида', name, 'для точки', point.id);
      return;
    }
    let item: Placeable | undefined;
    if (point.item) {
      item = placer.items.find((p) => p.id === point.item);
      if (!item) throw new Error('на сетке нет ' + point.item);
    } else {
      if (gone) return;
      const holder = new TransformNode(point.id, scene);
      item = placer.add({
        id: point.id, node: holder, w: look.cells[0], d: look.cells[1], rot: 0, movable: false,
        yaw: (-(point.yaw ?? 0) * Math.PI) / 180, at: new Vector3(...fromBlender(point.at[0], point.at[1], 0)),
      });
    }
    const holder = item.node;
    if (look.model) {
      const box = await this.load(look.model.url);
      const top = box.rootNodes[0] as TransformNode;
      const proto = top.getChildTransformNodes(true).find((n) => n.name === look.model!.root);
      if (!proto) throw new Error('в контейнере нет модели ' + look.model.root);
      // держатель повторяет __root__ загрузчика: в нём переход из осей glTF в оси сцены
      const axes = new TransformNode(point.id + '.axes', scene);
      axes.parent = holder;
      axes.position.x = -(point.shift ?? 0);
      axes.rotationQuaternion = top.rotationQuaternion?.clone() ?? null;
      axes.scaling.copyFrom(top.scaling);
      proto.instantiateHierarchy(axes, { doNotInstantiate: true }, (src, copy) => { copy.name = src.name; });
    }
    const meshes = holder.getChildMeshes(false).filter((m) => m.getTotalVertices() > 0);
    const view: View = { point, look, item, holder, base: holder.position.clone(), meshes, pulls: [], shake: 0 };
    if (gone) {
      this.detach(view);
      this.undress(view);
      holder.dispose();
      return;
    }
    if (look.model) this.dress(view);
    view.pulls = (look.pull ?? []).map((p) => {
      const n = find(holder, p.node);
      if (!n) return null;
      const rest = (n.rotationQuaternion ?? Quaternion.FromEulerVector(n.rotation)).clone();
      return { node: n, rest, axis: p.axis === 'x' ? Vector3.Right() : Vector3.Forward(), rad: (p.deg * Math.PI) / 180, k: 0, on: false };
    });
    item.solid = look.walk ? [] : solidRects(view);
    // невидимый короб: попасть пальцем в ветки и щели между досками трудно
    const [w, h, d] = look.size;
    const tapBox = MeshBuilder.CreateBox(point.id + '.tap', { width: w, height: h, depth: d }, scene);
    tapBox.parent = holder;
    tapBox.position.set(-(point.shift ?? 0), h / 2, 0);
    tapBox.visibility = 0;
    if (node) this.stage(view, node);
    this.views.set(item.id, view);
  }

  /** тени и контур; у моделей, которые поставила сама сцена, они уже есть */
  private dress(v: View) {
    const id = OUTLINE_ID + POINTS.indexOf(v.point);
    for (const m of v.meshes) {
      m.receiveShadows = true;
      if (m.name === 'decal') {
        m.setEnabled(false);
        m.isPickable = false;
        continue;
      }
      this.d.shadows.addShadowCaster(m, false);
      this.d.outline.add([m], id, m.name === 'Details' || m.name === 'wire_coil');
    }
  }

  private stage(v: View, node: Node) {
    const def: NodeDef = NODES[node.def];
    const left = node.left / (def.mode === 'hit' ? def.hp : def.units);
    for (const s of v.look.stages ?? []) if (left <= s.at) find(v.holder, s.hide)?.setEnabled(false);
  }

  private detach(v: View) {
    this.d.placer.remove(v.item);
    this.views.delete(v.item.id);
  }

  private undress(v: View) {
    this.d.outline.remove(v.meshes);
    for (const m of v.meshes) this.d.shadows.removeShadowCaster(m, false);
  }

  /** Точка кончилась: клетки свободны сразу, модель быстро уходит, след на земле гаснет */
  private deplete(v: View, leaves?: Node) {
    this.detach(v);
    this.leaving.push({ view: v, t: 0 });
    if (!leaves) return;
    this.d.save.shelter.nodes.set(v.point.id, leaves);
    this.spawn(v.point).catch((e) => console.error('[gather] не встала точка', v.point.id, e));
  }

  private animate(dt: number) {
    for (const v of this.views.values()) {
      if (v.shake > 0) {
        v.shake = Math.max(0, v.shake - dt);
        v.holder.position.x = v.base.x + Math.sin(v.shake * 60) * 0.025 * (v.shake / SHAKE);
      }
      for (const p of v.pulls) {
        if (!p || (!p.on && p.k === 0)) continue;
        p.k = p.on ? Math.min(1, p.k + dt / 0.25) : Math.max(0, p.k - dt / 0.25);
        p.node.rotationQuaternion = p.rest.multiply(Quaternion.RotationAxis(p.axis, p.rad * p.k));
      }
    }
    for (const l of [...this.leaving]) {
      l.t += dt;
      const { view: v } = l;
      if (l.t < SHRINK) v.holder.scaling.setAll(1 - l.t / SHRINK);
      else if (!l.decal) {
        this.undress(v);
        l.decal = v.meshes.find((m) => m.name === 'decal');
        v.holder.scaling.setAll(1);
        for (const m of v.meshes) m.setEnabled(m === l.decal);
      }
      if (l.decal) l.decal.visibility = Math.max(0, 1 - (l.t - SHRINK) / DECAL);
      if (l.t >= SHRINK && (!l.decal || l.t > SHRINK + DECAL)) {
        v.holder.dispose(); // материалы общие с другими точками — остаются
        this.leaving.splice(this.leaving.indexOf(l), 1);
      }
    }
  }
}

const find = (root: TransformNode, name: string) => root.getChildTransformNodes(false).find((n) => n.name === name);

/** Вещь под любым углом — рядом квадратов вдоль длинной стороны: ходьба знает только прямоугольники по осям */
function solidRects(v: View): Rect[] {
  const [w, , d] = v.look.size;
  const long = Math.max(w, d), s = Math.min(w, d);
  const n = Math.ceil(long / s);
  const m = v.holder.computeWorldMatrix(true);
  return Array.from({ length: n }, (_, i) => {
    const a = n > 1 ? -(long - s) / 2 + ((long - s) * i) / (n - 1) : 0;
    const shift = -(v.point.shift ?? 0);
    const c = Vector3.TransformCoordinates(w >= d ? new Vector3(shift + a, 0, 0) : new Vector3(shift, 0, a), m);
    return { x0: c.x - s / 2, z0: c.z - s / 2, x1: c.x + s / 2, z1: c.z + s / 2 };
  });
}

/** Кирка для проверки: /?tools, остаток прочности — /?tools=3. Только режим разработки */
export function devToolsFrom(search: string): Tool[] {
  const v = new URLSearchParams(search).get('tools');
  if (!import.meta.env.DEV || v === null) return [];
  const pick = makeTool('tool_pick_stone');
  const left = Number(v);
  if (Number.isInteger(left) && left > 0) pick.left = Math.min(left, pick.left);
  return [pick];
}
