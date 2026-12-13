// Добыча в сцене: точки двора, подход героя, удары и сбор руками, уход модели. Правила и числа — sim/, здесь только показ.
// ТЗ убежища 2.1–2.3, 6.1–6.2; договор узлов моделей — шапки art/source/yard_sources/export_yard_sources.py
// и art/source/mower/export_mower.py.
//
// Новая точка — строка в POINTS. Новый вид (дерево) — ещё строка в LOOKS; вид пня после дерева — LOOKS.stump.
import { workPace } from './sim/homeFood';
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
import { play, type SoundId } from './audio';
import { hitSound, nodeBreak } from './sound';
import toolsHeroUrl from '../../art/export/tools_hero.glb?url';
import toolsT1Url from '../../art/export/tools_t1.glb?url';
import yardUrl from '../../art/export/yard_sources.glb?url';
import floraUrl from '../../art/export/flora.glb?url';
import stonesUrl from '../../art/export/stones.glb?url';
import constructionUrl from '../../art/export/construction.glb?url';
import mowerWreckUrl from '../../art/export/mower_wreck.glb?url';
import { reachFor, type Hero, type Rect } from './hero';
import type { HeroModel } from './heroModel';
import { burst, type BurstKind } from './fx';
import { fromBlender } from './look';
import type { Outline } from './outline';
import scrapCarUrl from '../../art/export/scrap_car.glb?url';
import scrapTruckcabUrl from '../../art/export/scrap_truckcab.glb?url';
import scrapAppliancesUrl from '../../art/export/scrap_appliances.glb?url';
import scrapSheetsAUrl from '../../art/export/scrap_sheets_a.glb?url';
import scrapSheetsBUrl from '../../art/export/scrap_sheets_b.glb?url';
import batteryStackUrl from '../../art/export/battery_stack.glb?url';
import cableReelUrl from '../../art/export/cable_reel.glb?url';
import concreteBlockUrl from '../../art/export/concrete_block.glb?url';
import { bodyRect, type Placeable, type Placer } from './place';
import { touchPoint } from './ik';
import type { Opened } from './saveStore';
import {
  NODES, TOOLS, registry, entries, isDepleted, makeNode, makeTool, pickTool,
  type Node, type NodeDef, type NodeId, type ResourceId, type Tool, type ToolId, type Yield,
  MAP_POINTS, isOpenAt, type MapPoint,
} from './sim/index.ts';
import type { GainHud } from './ui/gain';
import { MSG } from './strings';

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
  /** что пропадает (и что появляется), когда осталось не больше этой доли точки */
  stages?: { at: number; hide: string; show?: string }[];
  /** узлы, которых не видно с начала (кроме общих стадий Body_cracked, Chunk_N…) */
  hide?: string[];
  /** масштаб модели */
  scale?: number;
  /** дерево: истощилось — ствол падает от камеры (fall_pivot), на месте остаётся пень — следующая точка */
  fall?: boolean;
  /** поворот узла в покое, градусы (поваленный ствол) */
  pose?: { node: string; axis: 'x' | 'z'; deg: number };
  /** доска, которую герой рвёт: по одной на порцию */
  pull?: { node: string; axis: 'x' | 'z'; deg: number }[];
}

const yard = (root: string) => ({ url: yardUrl, root });
const flora = (root: string) => ({ url: floraUrl, root });
const stones = (root: string) => ({ url: stonesUrl, root });
const build = (root: string) => ({ url: constructionUrl, root });
/** лом двора (ТЗ убежища 2.7): модель отдельным файлом, корень — по имени файла */
const metal = (url: string, root: string, cells: [number, number], size: [number, number, number], scale?: number): Look =>
  ({ model: { url, root }, cells, size, clip: 'pick_pry', stand: [], ...(scale ? { scale } : {}) });
const LOOKS: Record<string, Look> = {
  car_body: metal(scrapCarUrl, 'scrap_car', [3, 2], [4, 1.4, 1.8]),
  truck_cab: metal(scrapTruckcabUrl, 'scrap_truckcab', [2, 2], [2.4, 2.2, 2.2]),
  old_machinery: metal(scrapAppliancesUrl, 'scrap_appliances', [2, 2], [2.4, 1.4, 1.7]),
  tin_pile_a: metal(scrapSheetsAUrl, 'scrap_sheets_a', [1, 1], [1.3, 0.6, 1.05]),
  tin_pile_b: metal(scrapSheetsBUrl, 'scrap_sheets_b', [1, 1], [1.3, 0.6, 1.05]),
  concrete_block: metal(concreteBlockUrl, 'concrete_block', [1, 1], [1.6, 0.6, 0.8]),
  battery_stack: metal(batteryStackUrl, 'battery_stack', [1, 1], [1.2, 0.8, 0.6]),
  cable_reel: metal(cableReelUrl, 'cable_reel', [1, 1], [0.8, 1.3, 1.3]),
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
  // ещё остовы косилок: та же модель отдельным файлом
  mower_wreck_m: {
    model: { url: mowerWreckUrl, root: 'MowerWreck' }, cells: [1, 2], size: [0.7, 0.9, 1.4], clip: 'pick_pry',
    stand: ['SearchStand_L', 'SearchStand_R'], stages: [{ at: 0.5, hide: 'MotorCover' }],
  },
  // деревья и камни — модели сессии локаций (art/source/flora, stones), во дворе прототипа — для обучения
  birch_young_a: { model: flora('tree_birch_young_a'), cells: [1, 1], size: [0.5, 4, 0.5], clip: 'chop_side', stand: [], fall: true },
  birch_young_b: { model: flora('tree_birch_young_b'), cells: [1, 1], size: [0.5, 4, 0.5], clip: 'chop_side', stand: [], fall: true },
  birch_a: { model: flora('tree_birch_a'), cells: [1, 1], size: [0.7, 6.5, 0.7], clip: 'chop_side', stand: [], fall: true },
  birch_b: { model: flora('tree_birch_b'), cells: [1, 1], size: [0.7, 6.5, 0.7], clip: 'chop_side', stand: [], fall: true },
  birch_c: { model: flora('tree_birch_c'), cells: [1, 1], size: [0.7, 6.5, 0.7], clip: 'chop_side', stand: [], fall: true },
  pine_a: { model: flora('tree_pine_a'), cells: [1, 1], size: [0.8, 8, 0.8], clip: 'chop_side', stand: [], fall: true },
  pine_b: { model: flora('tree_pine_b'), cells: [1, 1], size: [0.8, 8, 0.8], clip: 'chop_side', stand: [], fall: true },
  pine_c: { model: flora('tree_pine_c'), cells: [1, 1], size: [0.8, 8, 0.8], clip: 'chop_side', stand: [], fall: true },
  // кусты — на берегу пруда (закрытый участок); собираются руками
  bush_hazel: {
    model: flora('bush_hazel'), cells: [1, 1], size: [1.2, 1.2, 1.2], clip: 'gather', stand: ['use'],
    stages: [{ at: 0.5, hide: 'Body', show: 'Body_broken' }],
  },
  bush_rosehip: {
    model: flora('bush_rosehip'), cells: [1, 1], size: [1.2, 1.2, 1.2], clip: 'gather', stand: ['use'],
    stages: [{ at: 0.5, hide: 'Body', show: 'Body_broken' }],
  },
  // стена зарослей у берега пруда (ТЗ 2.5): пока крупный куст лещины, модели зарослей нет
  thicket_a: {
    model: flora('bush_hazel'), cells: [2, 2], size: [2.6, 2.4, 2.6], clip: 'chop_side', stand: [], scale: 2.2,
    stages: [{ at: 0.5, hide: 'Body', show: 'Body_broken' }],
  },
  thicket_b: {
    model: flora('bush_rosehip'), cells: [2, 2], size: [2.6, 2.4, 2.6], clip: 'chop_side', stand: [], scale: 2.2,
    stages: [{ at: 0.5, hide: 'Body', show: 'Body_broken' }],
  },
  stone_pile_a: { model: stones('stone_pile_a'), cells: [1, 1], size: [0.7, 0.4, 0.55], clip: 'gather', stand: ['use'] },
  stone_pile_b: { model: stones('stone_pile_b'), cells: [1, 1], size: [0.7, 0.4, 0.55], clip: 'gather', stand: ['use'] },
  stone_pile_c: { model: stones('stone_pile_c'), cells: [1, 1], size: [0.7, 0.4, 0.55], clip: 'gather', stand: ['use'] },
  boulder_small_a: {
    model: stones('boulder_small_a'), cells: [1, 1], size: [1, 0.7, 0.8], clip: 'pick_strike', stand: [],
    stages: [{ at: 0.5, hide: 'Body', show: 'Body_cracked' }],
  },
  boulder_small_b: {
    model: stones('boulder_small_b'), cells: [1, 1], size: [1, 0.7, 0.8], clip: 'pick_strike', stand: [],
    stages: [{ at: 0.5, hide: 'Body', show: 'Body_cracked' }],
  },
  boulder_a: {
    model: stones('boulder_a'), cells: [2, 2], size: [1.6, 1.1, 1.3], clip: 'pick_strike', stand: [],
    stages: [{ at: 0.5, hide: 'Body', show: 'Body_cracked' }],
  },
  boulder_b: {
    model: stones('boulder_b'), cells: [2, 2], size: [1.6, 1.1, 1.3], clip: 'pick_strike', stand: [],
    stages: [{ at: 0.5, hide: 'Body', show: 'Body_cracked' }],
  },
  boulder_c: {
    model: stones('boulder_c'), cells: [2, 2], size: [1.6, 1.1, 1.3], clip: 'pick_strike', stand: [],
    stages: [{ at: 0.5, hide: 'Body', show: 'Body_cracked' }],
  },
  boulder_small_c: {
    model: stones('boulder_small_c'), cells: [1, 1], size: [1, 0.7, 0.8], clip: 'pick_strike', stand: [],
    stages: [{ at: 0.5, hide: 'Body', show: 'Body_cracked' }],
  },
  // завал на дороге: поваленные молодые берёзы без листвы и куча веток
  fallen_birch: {
    model: flora('tree_birch_young_b'), cells: [2, 3], size: [1, 0.8, 3.6], clip: 'chop_down', stand: [],
    hide: ['Crown', 'Crown_hull', 'Stump', 'Details'], pose: { node: 'fall_pivot', axis: 'x', deg: -88 },
  },
  branch_pile: { model: yard('deadwood_a'), cells: [2, 1], size: [1.6, 0.4, 0.9], walk: true, clip: 'gather', stand: ['use'], scale: 1.3 },
  // руины пристройки — пока замены из готовых моделей (балки — куча стройматериала, кирпич — большая кучка камня,
  // кровля — укрытые брезентом листы): моделей руин ещё нет (ТЗ 7.3)
  ruin_beams: { model: build('construction_pile'), cells: [1, 1], size: [1.5, 1.2, 1.5], clip: 'chop_down', stand: [] },
  ruin_bricks: { model: stones('stone_pile_c'), cells: [1, 1], size: [1.3, 0.8, 1], clip: 'pick_strike', stand: [], scale: 1.9 },
  ruin_roof: { model: build('construction_tarp'), cells: [1, 1], size: [1.5, 2.5, 1.6], clip: 'pick_pry', stand: [] },
};
/** Вид из данных мода (points.json, поле view): собирается при первом обращении по точке, ключ — look точки. */
function dataLook(p: Point): Look | undefined {
  const v = p.view;
  if (!v) return undefined;
  const url = registry().models[v.model];
  if (!url) return undefined;
  return {
    model: { url, root: v.root ?? v.model.slice(v.model.lastIndexOf(':') + 1) }, cells: v.cells, size: v.size, walk: v.walk, clip: v.clip, stand: v.stand,
    stages: v.stages, hide: v.hide, scale: v.scale, fall: v.fall,
  };
}
/** Виды точек мода: look → вид; пень после дерева — `<look>.stump`, как у видов игры. */
function registerDataLooks(): void {
  for (const p of MAP_POINTS) {
    const l = dataLook(p);
    if (!l || LOOKS[p.look]) continue;
    LOOKS[p.look] = l;
    if (l.fall) LOOKS[p.look + '.stump'] = { model: l.model, cells: l.cells, size: [l.size[0] * 1.6, 0.5, l.size[2] * 1.6], clip: 'chop_down', stand: [], hide: ['fall_pivot'] };
  }
}
/** Модель вида точки (дерево, камень, остов) для чужого двора: файл, узел, масштаб, скрытые узлы. */
export function lookModel(name: string): { url: string; root: string; scale: number; hide: string[]; cells: [number, number] } | undefined {
  registerDataLooks();
  const l = LOOKS[name];
  return l?.model ? { url: l.model.url, root: l.model.root, scale: l.scale ?? 1, hide: l.hide ?? [], cells: l.cells } : undefined;
}
// пень после дерева: та же модель без падающей части
for (const [k, v] of Object.entries(LOOKS)) {
  if (!v.fall) continue;
  LOOKS[k + '.stump'] = { model: v.model, cells: v.cells, size: [v.size[0] * 1.6, 0.5, v.size[2] * 1.6], clip: 'chop_down', stand: [], hide: ['fall_pivot'] };
}

type Point = MapPoint;
const POINTS = MAP_POINTS;
/**
 * Вид точки. У точки из мода вид может быть незнакомым игре (свои модели — этап М2, design/Моды.md 3):
 * тогда вид точки того же вида из core, а у нового вида точки — общий вид по способу добычи.
 */
function lookOf(p: Point): string {
  registerDataLooks();
  if (LOOKS[p.look]) return p.look;
  const same = POINTS.find((q) => q.def === p.def && !q.id.includes(':') && LOOKS[q.look]);
  if (same) return same.look;
  const d = NODES[p.def];
  const kin = d.mode === 'hand' ? 'stone_pile' : d.tool === 'axe' ? 'birch' : 'boulder_small';
  return POINTS.find((q) => q.def === kin && LOOKS[q.look])?.look ?? p.look;
}

const toolUrl = (id: ToolId) => registry().models[id] ?? (['tool_axe_stone', 'tool_pick_stone', 'tool_shovel_wood'].includes(id) ? toolsHeroUrl : toolsT1Url);
// инструмент из мода без своей модели (вид из данных — этап М2, design/Моды.md 3) — в руках железный того же вида
const CORE_LOOK: Record<string, ToolId> = { axe: 'tool_axe_1', pickaxe: 'tool_pick_1', shovel: 'tool_shovel_1' };
const toolLook = (id: ToolId): ToolId => (id.includes(':') && !registry().models[id] ? CORE_LOOK[TOOLS[id].kind] : id);

// тексты черновые (ТЗ 6.3)
const TOOL_TEXT = {
  axe: { need: MSG.needAxe, broke: MSG.axeBroke, icon: 'tool_axe_stone' },
  pickaxe: { need: MSG.needPick, broke: MSG.pickBroke, icon: 'tool_pick_stone' },
};

// номера контура точек: 100…249 по кругу (буфер держит до ~250); 1–39 — вещи main.ts и таблички участков,
// 40–99 — постройки, грядки, обучение
const OUTLINE_ID = 100;
const SHRINK = 0.75; // модель уходит: удар-сжатие и оседание в землю, с
const SQUASH = 0.12; // сжатие от последнего удара, с
const DECAL = 30; // след на земле гаснет, с
const QUEUE = 3; // точек в очереди вместе с текущей
const SHAKE = 0.22; // вздрагивает от удара, с
/** ручной сбор: время уходит в действие такими порциями, с */
const HAND_STEP = 0.25;
const CHAIN_M = 6; // держат кнопку действия: следующая точка того же вида не дальше, м
const CHOP_SPEED = 1.3; // клипы ударов быстрее записанных
const HIT_STOP = 0.07; // заморозка в момент удара, с
const FALL = 1.1; // дерево падает, с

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
  /** толчок кадра от удара */
  kick?(strength: number): void;
  /** точка убрана целиком (вид до пня) — счёт для обучения */
  onGather?(def: NodeId): void;
  /** кнопку действия или E держат */
  holding?(): boolean;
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
  /** качание от удара: ствол (fall_pivot) или вся вещь отклоняется от героя и пружинит назад */
  sway?: { node: TransformNode; rest: Quaternion; axis: Vector3; t: number; amp: number };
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
  /** руками: набежавшее время, ещё не отданное в действие */
  held?: number;
}

export class GatherScene {
  private views = new Map<string, View>(); // по имени на сетке
  private boxes = new Map<string, Promise<AssetContainer>>();
  private leaving: {
    view: View; t: number; decal?: AbstractMesh; fall?: { pivot: TransformNode; rest: Quaternion; to: Quaternion };
    /** уход начат: где стоял по высоте, высота вещи, куски валуна */
    base?: number; h?: number; chunks?: { n: TransformNode; p0: Vector3; dir: Vector3; spin: number }[];
  }[] = [];
  private job: Job | null = null;
  private breaking = false;
  private saveFailed = false;

  private constructor(private d: GatherDeps) {}

  static async create(deps: GatherDeps) {
    const g = new GatherScene(deps);
    await Promise.all(POINTS.map((p) => g.spawn(p)));
    if (deps.save.rejected) deps.hud.say(MSG.saveRejected);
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
    // герой занят — точка встаёт в очередь (до 3 вместе с текущей, ТЗ 6.1); повторный тап убирает её
    if (this.job) {
      const i = this.queue.indexOf(view);
      if (i >= 0) this.queue.splice(i, 1);
      else if (this.queue.length < QUEUE - 1) this.queue.push(view);
      else this.queue[this.queue.length - 1] = view;
      return true;
    }
    return this.start(view);
  }

  /** точки в очереди после текущей */
  private queue: View[] = [];

  /** Номера над точками очереди: 1 — текущая, 2 и 3 — следующие (над целью, в мире) */
  queueMarks(): { at: Vector3; n: number }[] {
    if (!this.job || !this.queue.length) return [];
    const top = (v: View) => v.holder.position.add(new Vector3(0, Math.min(2.2, v.look.size[1] + 0.4), 0));
    return [this.job.view, ...this.queue].map((v, i) => ({ at: top(v), n: i + 1 }));
  }

  /**
   * Точка кончилась — к следующей в очереди; та, что успела исчезнуть, пропускается.
   * Очередь пуста, а кнопку действия держат — к ближайшей точке того же вида (ТЗ кнопки действия 3.6).
   */
  private next(def: NodeId) {
    while (this.queue.length) {
      const v = this.queue.shift()!;
      if (this.views.get(v.item.id) === v && this.d.placer.items.includes(v.item) && this.start(v)) return;
    }
    if (!this.d.holding?.()) return;
    const s = this.d.save.shelter;
    const p = this.d.hero.position;
    let best: View | null = null;
    let bd = CHAIN_M;
    for (const v of this.views.values()) {
      if ((s.nodes.get(v.point.id)?.def ?? v.point.def) !== def || !isOpenAt(s, v.point.at)) continue;
      const d = Math.hypot(v.holder.position.x - p.x, v.holder.position.z - p.z);
      if (d <= bd) [best, bd] = [v, d];
    }
    if (best) this.start(best);
  }

  private start(view: View): boolean {
    // только смотрим: точку заводит в состоянии первое действие (sim/actions.ts), иначе отпечаток с сервером разойдётся
    const node = this.d.save.shelter.nodes.get(view.point.id) ?? makeNode(view.point.def);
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
    const reach = reachFor(view.look.clip);
    if (stand) {
      const body = bodyRect(view.item, this.reach(view)) ?? this.reach(view);
      hero.walkTo(hero.snug(stand.at, body, reach), arrive, stand.face);
    } else hero.approach(this.reach(view), arrive, reach);
    return true;
  }

  /** К чему подходить, если пустышек «где стоять» нет: сама вещь (ствол, валун), а не вся клетка — иначе герой рубит воздух в метре от дерева */
  private reach(v: View): Rect {
    const rs = v.item.solid?.length ? v.item.solid : null;
    if (rs) {
      return {
        x0: Math.min(...rs.map((r) => r.x0)), z0: Math.min(...rs.map((r) => r.z0)),
        x1: Math.max(...rs.map((r) => r.x1)), z1: Math.max(...rs.map((r) => r.z1)),
      };
    }
    const [w, , d] = v.look.size;
    const c = v.holder.position, h = Math.max(w, d) / 2;
    return { x0: c.x - h, z0: c.z - h, x1: c.x + h, z1: c.z + h };
  }

  /** Ближайшая к герою точка, с которой идёт этот ресурс; null — во дворе такой не осталось */
  nearest(res: ResourceId): string | null {
    const p = this.d.hero.position;
    let best: { id: string; d: number } | null = null;
    for (const [id, v] of this.views) {
      const node = this.d.save.shelter.nodes.get(v.point.id);
      const def: NodeDef = NODES[node?.def ?? v.point.def];
      if (!(res in def.yield)) continue;
      if (!isOpenAt(this.d.save.shelter, v.point.at)) continue; // за лентой не добывают
      const d = Vector3.DistanceSquared(v.holder.position, p);
      if (!best || d < best.d) best = { id, d };
    }
    return best?.id ?? null;
  }

  /** Над точкой, на высоте глаз (жетон участка); null — точки в сцене нет */
  top(pointId: string): Vector3 | null {
    const v = this.views.get(pointId);
    return v ? v.holder.position.add(new Vector3(0, Math.min(2.2, v.look.size[1] + 0.3), 0)) : null;
  }

  /** Что сделает кнопка действия с точкой; 'open' — за лентой (карточка участка); null — это не точка добычи */
  kindOf(itemId: string): 'chop' | 'mine' | 'gather' | 'open' | null {
    const v = this.views.get(itemId);
    if (!v) return null;
    if (!isOpenAt(this.d.save.shelter, v.point.at)) return 'open';
    const def: NodeDef = NODES[this.d.save.shelter.nodes.get(v.point.id)?.def ?? v.point.def];
    return def.mode === 'hand' ? 'gather' : def.tool === 'axe' ? 'chop' : 'mine';
  }

  /** герой уже рубит или собирает (дошёл) */
  get working(): boolean {
    return !!this.job && this.job.phase !== 'walk';
  }

  /** Точка, которой сейчас занят герой (подсветка) */
  get target(): Placeable | null {
    return this.job?.view.item ?? null;
  }

  /** Ближайшая к герою стоящая точка одного из видов — сама вещь (подсветка цели обучения) */
  nearestItemOf(defs: readonly NodeId[]): Placeable | null {
    const p = this.d.hero.position;
    let best: { v: View; d: number } | null = null;
    for (const v of this.views.values()) {
      const node = this.d.save.shelter.nodes.get(v.point.id);
      if (!defs.includes(node?.def ?? v.point.def)) continue;
      const d = Vector3.DistanceSquared(v.holder.position, p);
      if (!best || d < best.d) best = { v, d };
    }
    return best?.v.item ?? null;
  }

  /** Ближайшая к герою стоящая точка одного из видов (метка обучения); null — таких нет */
  nearestOf(defs: readonly NodeId[]): Vector3 | null {
    const p = this.d.hero.position;
    let best: { v: View; d: number } | null = null;
    for (const v of this.views.values()) {
      const node = this.d.save.shelter.nodes.get(v.point.id);
      if (!defs.includes(node?.def ?? v.point.def)) continue;
      const d = Vector3.DistanceSquared(v.holder.position, p);
      if (!best || d < best.d) best = { v, d };
    }
    // метка над вещью, у деревьев — на высоте глаз, а не над кроной
    return best ? best.v.holder.position.add(new Vector3(0, Math.min(2.2, best.v.look.size[1] + 0.4), 0)) : null;
  }

  /** Игрок занялся другим: работа прервана, сделанное остаётся */
  cancel(keepQueue = false) {
    if (!keepQueue) this.queue = [];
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
      this.d.hud.say(MSG.cantReach);
      return;
    }
    if (!tool) {
      this.d.model()?.put('stow');
      job.phase = 'work';
      return;
    }
    job.phase = 'equip';
    this.d.hold(toolUrl(toolLook(tool.def)), toolLook(tool.def)).then(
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
      const r = this.d.save.act({ t: 'hit', id: view.point.id, def: node.def, dev: this.d.devTools?.map((t) => t.def) });
      if (!r.ok || r.t !== 'hit') {
        console.warn('[gather] удар не прошёл:', r.reason);
        this.cancel();
        return;
      }
      job.node = this.d.save.shelter.nodes.get(view.point.id)!;
      this.impact(view, model, tool);
      // последний удар звучит своим звуком вместо обычного
      const end = r.depleted ? (view.look.fall ? 'tree_fall' : nodeBreak(node.def)) : null;
      void play(end ?? hitSound(node.def));
      this.gained(r.gained);
      if (r.depleted) {
        this.d.onGather?.(node.def);
        this.deplete(view, r.leaves);
      }
      else this.stage(view, job.node);
      if (r.toolBroke) {
        this.job = null;
        const kind = TOOLS[tool.def].kind;
        if (kind !== 'shovel') this.d.hud.say(TOOL_TEXT[kind].broke, TOOL_TEXT[kind].icon);
        model.play('tool_break');
        void play('tool_break');
        this.breaking = true;
        this.save();
      } else if (r.depleted) {
        this.cancel(true);
        this.next(node.def);
      } else this.save();
      return;
    }
    // клип — петля: бьёт сам, пока не остановим; заново — только если сменился герой или клип перебили
    if (job.model !== model || model.playing !== view.look.clip) {
      job.model = model;
      // клип быстрее записанного: замах резче, удар с отдачей (impact)
      // по низкой или высокой вещи корпус доворачивается, чтобы боёк пришёлся в её верх (стоящее дерево рубят сбоку — как есть)
      const strike = view.look.fall ? null : touchPoint(view.holder, this.d.hero.position)?.y ?? null;
      const swing = TOOLS[tool.def].kind === 'pickaxe' ? 'swing_pick' : `swing_${TOOLS[tool.def].kind}` as const;
      model.play(view.look.clip, { repeat: Infinity, speed: CHOP_SPEED / workPace(this.d.save.shelter.food), strike, onSwing: () => void play(swing as SoundId), onHit: () => (job.struck = this.job === job) });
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
      // руки — к доске, которую рвёт, или к верху кучи
      const touch = pull ? pull.node.getAbsolutePosition().clone() : touchPoint(view.holder, this.d.hero.position);
      model.play(view.look.clip, {
        touch,
        onSwing: () => void play('swing_hand'),
        onHit: () => {
          if (this.job !== job) return;
          // на последней порции вместо удара прозвучит треск обрыва
          if (node.left > 1 || !nodeBreak(node.def)) void play(hitSound(node.def));
          if (pull) pull.on = true;
          else view.shake = SHAKE;
        },
      });
    }
    // не каждый кадр: очередь на сервер не растёт впустую
    job.held = (job.held ?? 0) + dt / workPace(this.d.save.shelter.food); // голодный копается дольше
    if (job.held < HAND_STEP) return;
    const sec = job.held;
    job.held = 0;
    const r = this.d.save.act({ t: 'hand', id: view.point.id, def: node.def, sec });
    if (r.t !== 'hand') return;
    job.node = this.d.save.shelter.nodes.get(view.point.id)!;
    if (!r.units) return;
    this.gained(r.gained);
    if (r.depleted) {
      const end = nodeBreak(node.def);
      if (end) void play(end);
      this.d.onGather?.(node.def);
      this.deplete(view);
      this.cancel(true);
      this.next(node.def);
    } else {
      this.stage(view, job.node);
      this.save();
    }
  }

  private gained(y: Yield) {
    if (entries(y).length) void play('pickup');
    for (const [id, n] of entries(y)) this.d.hud.gain(id, n, this.d.save.shelter.storage.count(id));
  }

  private save() {
    if (this.d.save.save()) this.saveFailed = false;
    else if (!this.saveFailed) {
      this.saveFailed = true;
      this.d.hud.say(MSG.saveFailed);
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
    const own = lookOf(point);
    const name = node && node.def !== point.def ? (LOOKS[`${own}.${node.def}`] ? `${own}.${node.def}` : node.def) : own;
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
      axes.scaling.copyFrom(top.scaling).scaleInPlace(look.scale ?? 1);
      proto.instantiateHierarchy(axes, { doNotInstantiate: true }, (src, copy) => { copy.name = src.name; });
      // скрытые стадии — по имени узла
      for (const n of axes.getChildTransformNodes(false).concat(axes.getChildMeshes(false))) {
        if (HIDDEN.test(n.name) || look.hide?.includes(n.name)) n.setEnabled(false);
      }
      if (look.pose) {
        const n = find(holder, look.pose.node);
        if (n) {
          const q = n.rotationQuaternion ?? Quaternion.FromEulerVector(n.rotation);
          n.rotationQuaternion = q.multiply(Quaternion.RotationAxis(look.pose.axis === 'x' ? Vector3.Right() : Vector3.Forward(), (look.pose.deg * Math.PI) / 180));
        }
      }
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
    const id = OUTLINE_ID + (POINTS.indexOf(v.point) % 150);
    // крона: Crown_hull — гладкая оболочка, в кадре не видна, в контуре только заслоняет ствол (номер 0);
    // листва (Crown, Leaves) без обводки — вырез по альфе с номером -1 (решено 2026-12-06)
    const hull = find(v.holder, 'Crown_hull');
    const leaves = ['Crown', 'Leaves'].map((n) => find(v.holder, n)).filter((n) => n !== undefined);
    const inHull = (m: AbstractMesh) => !!hull && (m === hull || m.isDescendantOf(hull));
    const leafy = (m: AbstractMesh) => !inHull(m) && leaves.some((n) => m === n || m.isDescendantOf(n));
    for (const m of v.meshes) {
      if (inHull(m)) {
        m.visibility = 0;
        this.d.outline.add([m], 0);
        continue;
      }
      if (leafy(m)) {
        m.receiveShadows = true;
        this.d.shadows.addShadowCaster(m, false);
        this.d.outline.addCutout([m], -1);
        continue;
      }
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
    for (const s of v.look.stages ?? []) {
      if (left > s.at) continue;
      find(v.holder, s.hide)?.setEnabled(false);
      if (s.show) find(v.holder, s.show)?.setEnabled(true);
    }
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
    if (v.sway) v.sway.node.rotationQuaternion = v.sway.rest.clone(); // падение считает от позы покоя
    const pivot = v.look.fall ? find(v.holder, 'fall_pivot') : undefined;
    if (pivot) {
      // ствол падает от камеры (на север, −z сцены), пень остаётся: его ставит следующая точка
      find(v.holder, 'Stump')?.setEnabled(false);
      const rest = (pivot.rotationQuaternion ?? Quaternion.FromEulerVector(pivot.rotation)).clone();
      const world = pivot.parent instanceof TransformNode ? pivot.parent.computeWorldMatrix(true) : null;
      // ось падения в осях родителя: поворот вокруг оси сцены +x кладёт верх на −z
      const axis = world ? Vector3.TransformNormal(new Vector3(-1, 0, 0), world.clone().invert()).normalize() : Vector3.Right();
      const to = Quaternion.RotationAxis(axis, (Math.PI / 2) * 0.92).multiply(rest);
      this.leaving.push({ view: v, t: -FALL, fall: { pivot, rest, to } });
    } else this.leaving.push({ view: v, t: 0 });
    // пень уже лежит в состоянии под номером дерева (sim/actions.ts): осталось его показать
    if (!leaves) return;
    this.spawn(v.point).catch((e) => console.error('[gather] не встала точка', v.point.id, e));
  }

  /** Отдача удара: клип на миг вязнет, кадр вздрагивает, из места удара летят щепки или крошка, вещь качается от героя */
  private impact(v: View, model: HeroModel, tool: Tool) {
    model.hitStop(HIT_STOP);
    const iron = TOOLS[tool.def].tier > 0;
    this.d.kick?.(iron ? 1.2 : 0.9);
    const hitNode = find(v.holder, 'hit');
    const at = hitNode ? (hitNode.computeWorldMatrix(true), hitNode.getAbsolutePosition().clone()) : v.holder.position.add(new Vector3(0, 0.6, 0));
    burst(this.d.scene, at, burstKind(v.point.def, false), 0.35, 9, false);
    const node = find(v.holder, 'fall_pivot') ?? v.holder.getChildTransformNodes(true)[0];
    if (!node) {
      v.shake = SHAKE;
      return;
    }
    if (!v.sway) v.sway = { node, rest: (node.rotationQuaternion ?? Quaternion.FromEulerVector(node.rotation)).clone(), axis: Vector3.Zero(), t: 0, amp: 0 };
    // ось — поперёк линии «герой → вещь», в осях родителя узла: верх уходит от героя
    const d = v.holder.position.subtract(this.d.hero.position);
    d.y = 0;
    if (d.lengthSquared() < 1e-6) d.set(0, 0, -1);
    const world = Vector3.Cross(Vector3.Up(), d.normalize());
    const parent = node.parent instanceof TransformNode ? node.parent.computeWorldMatrix(true) : null;
    v.sway.axis = parent ? Vector3.TransformNormal(world, parent.clone().invert()).normalize() : world;
    v.sway.t = 0;
    v.sway.amp = v.look.fall ? 0.07 : 0.035;
  }

  /** Начало ухода (у дерева — когда упало): выброс пыли и кусков, высота для оседания, куски валуна */
  private startLeave(l: (typeof this.leaving)[number]) {
    const v = l.view;
    l.base = v.holder.position.y;
    let top = l.base + 0.3, x0 = Infinity, x1 = -Infinity, z0 = Infinity, z1 = -Infinity;
    for (const m of v.meshes) {
      if (!m.isEnabled() || m.name === 'decal' || m.visibility === 0) continue;
      const b = m.getBoundingInfo().boundingBox;
      m.computeWorldMatrix(true);
      top = Math.max(top, b.maximumWorld.y);
      x0 = Math.min(x0, b.minimumWorld.x); x1 = Math.max(x1, b.maximumWorld.x);
      z0 = Math.min(z0, b.minimumWorld.z); z1 = Math.max(z1, b.maximumWorld.z);
    }
    l.h = top - l.base;
    // упавший ствол лежит — пыль там, где он лёг, а не у пня
    const at = x0 < x1 ? new Vector3((x0 + x1) / 2, l.base, (z0 + z1) / 2) : v.holder.position.clone();
    const spread = x0 < x1 ? Math.min(3, Math.max(0.6, Math.max(x1 - x0, z1 - z0) * 0.7)) : 1;
    burst(this.d.scene, at, burstKind(v.point.def, !!l.fall), spread, l.fall ? 30 : 22);
    // валун разваливается на куски, которые есть в модели
    const chunks = [1, 2, 3].map((i) => find(v.holder, `Chunk_${i}`)).filter((n) => n !== undefined);
    if (chunks.length) {
      for (const n of ['Body', 'Body_cracked', 'Details']) find(v.holder, n)?.setEnabled(false);
      l.chunks = chunks.map((n, i) => {
        n.setEnabled(true);
        const flat = new Vector3(n.position.x, 0, n.position.z);
        const dir = flat.lengthSquared() > 1e-4 ? flat.normalize() : new Vector3(Math.cos(i * 2.1), 0, Math.sin(i * 2.1));
        return { n, p0: n.position.clone(), dir, spin: (i % 2 ? 1 : -1) * 2.5 };
      });
    }
  }

  private animate(dt: number) {
    for (const v of this.views.values()) {
      if (v.shake > 0) {
        v.shake = Math.max(0, v.shake - dt);
        v.holder.position.x = v.base.x + Math.sin(v.shake * 60) * 0.025 * (v.shake / SHAKE);
      }
      const sw = v.sway;
      if (sw && sw.amp > 0) {
        sw.t += dt;
        const a = sw.amp * Math.exp(-sw.t * 5) * Math.sin(sw.t * 22);
        sw.node.rotationQuaternion = Quaternion.RotationAxis(sw.axis, a).multiply(sw.rest);
        if (sw.t > 1.2) {
          sw.amp = 0;
          sw.node.rotationQuaternion = sw.rest.clone();
        }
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
      if (l.fall) {
        // падение с ускорением, потом ствол уходит, как все точки
        const k = Math.min(1, 1 + l.t / FALL);
        Quaternion.SlerpToRef(l.fall.rest, l.fall.to, k * k, l.fall.pivot.rotationQuaternion ??= l.fall.rest.clone());
        if (l.t < 0) continue;
      }
      if (l.base === undefined) this.startLeave(l);
      if (l.t < SHRINK) {
        // удар: вещь приседает и раздаётся вширь; потом оседает в землю с ускорением, земля её прячет
        const sq = l.t < SQUASH ? Math.sin((Math.PI * l.t) / SQUASH) : 0;
        v.holder.scaling.set(1 + 0.07 * sq, 1 - 0.14 * sq, 1 + 0.07 * sq);
        const k = Math.max(0, (l.t - SQUASH) / (SHRINK - SQUASH));
        v.holder.position.y = l.base! - l.h! * 1.05 * k * k;
        // куски валуна разъезжаются и кувыркаются
        for (const c of l.chunks ?? []) {
          const e = Math.min(1, l.t / 0.4);
          c.n.position.copyFrom(c.p0.add(c.dir.scale(0.45 * (1 - (1 - e) * (1 - e)))));
          c.n.rotation.x += c.spin * dt * (1 - e);
        }
      } else if (!l.decal) {
        this.undress(v);
        l.decal = v.meshes.find((m) => m.name === 'decal');
        v.holder.scaling.setAll(1);
        v.holder.position.y = l.base!;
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

function burstKind(def: NodeId, tree: boolean): BurstKind {
  if (tree) return 'leaves';
  if (/stone|boulder|brick|concrete/.test(def)) return 'stone';
  if (/mower|tin|machinery|car|truck|battery|cable|roof/.test(def)) return 'metal';
  return 'wood';
}

// fx_* — места частиц (листья, хвоя, искры), не сама вещь: в кадре их не видно
const HIDDEN = /^(Body_cracked|Body_broken|Chunk_\d+|fx_\w+)$/;
const find = (root: TransformNode, name: string): TransformNode | undefined =>
  root.getChildTransformNodes(false).find((n) => n.name === name) ?? root.getChildMeshes(false).find((n) => n.name === name);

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
