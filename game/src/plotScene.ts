// Участки в сцене (ТЗ 3.7): закрытый виден, но не проходим — по границе колышки с белой лентой, у границы табличка.
// Тап по табличке или по точке за лентой — карточка участка (ui/plot.ts). Логика — sim/plots.ts, данные — plots.json.
// Колышки, лента, табличка и вода — заглушки из простых фигур: модели plot_marker и пруда ещё нет (ТЗ 7.4).
import { Color3, Mesh, MeshBuilder, TransformNode, Vector3, type Scene, type ShadowGenerator } from '@babylonjs/core';
import { PLOTS, isOpenAt, isPlotOpen, mapPoint, type PlotDef, type PlotId } from './sim/index.ts';
import type { Opened } from './saveStore';
import type { Outline } from './outline';
import type { Circle, Hero, Rect } from './hero';
import type { Placer, Placeable } from './place';
import { CELL } from './grid';
import { toonMaterial } from './toon';
import { fromBlender } from './look';

/** номера контура табличек: 10, 11, … (main.ts — до 9, точки — от 100) */
const OUTLINE_ID = 10;
const STAKE_STEP = 2.5;

export interface PlotDeps {
  scene: Scene;
  placer: Placer;
  outline: Outline;
  shadows: ShadowGenerator;
  save: Opened;
  hero: Hero;
  /** открыть карточку участка */
  card(id: PlotId): void;
  /** сказать игроку (участок закрыт) */
  say(text: string): void;
}

/** Прямоугольник участка в осях сцены: x — на запад, z — на юг. */
export function sceneRect(p: PlotDef): Rect {
  const [w, s, e, n] = p.rect;
  return { x0: -e, z0: -n, x1: -w, z1: -s };
}

export class PlotScene {
  private fences = new Map<string, Mesh>();
  private signs = new Map<string, Placeable>();
  private water: Circle[] = [];

  constructor(private d: PlotDeps) {
    const wood = toonMaterial('plotWood', d.scene, { color: Color3.FromHexString('#B89466') });
    const tape = toonMaterial('plotTape', d.scene, { color: Color3.FromHexString('#F2EFE6') });
    const board = toonMaterial('plotBoard', d.scene, { color: Color3.FromHexString('#D9C7A3') });
    const water = toonMaterial('plotWater', d.scene, { color: Color3.FromHexString('#5F8A93') });
    let n = 0;
    for (const p of Object.values(PLOTS)) {
      if (p.water) {
        // пруд — круг (овал по размеру из данных); по воде не ходят и на ней не строят
        const [x, , z] = fromBlender(p.water.at[0], p.water.at[1], 0);
        const [w, dd] = p.water.size;
        const m = MeshBuilder.CreateDisc('water.' + p.id, { radius: w / 2, tessellation: 48 }, d.scene);
        m.rotation.x = Math.PI / 2;
        m.scaling.y = dd / w;
        m.position.set(x, 0.03, z);
        m.material = water;
        m.receiveShadows = true;
        m.isPickable = false;
        d.outline.add([m], 0);
        this.water.push({ x, z, r: Math.min(w, dd) / 2 - 0.2 });
        d.placer.occ.occupy('water:' + p.id, cellsIn({ x0: x - w / 2, z0: z - dd / 2, x1: x + w / 2, z1: z + dd / 2 })
          .filter((c) => Math.hypot((c.i + 0.5) * CELL - x, (c.j + 0.5) * CELL - z) < Math.min(w, dd) / 2 + 0.5));
      }
      if (p.start) continue;
      this.fences.set(p.id, this.fence(p, wood, tape));
      if (p.sign) this.signs.set(p.id, this.sign(p, OUTLINE_ID + n++, wood, board));
    }
    this.refresh();
  }

  /** вода: круги, по которым герой не ходит */
  waterCircles(): Circle[] {
    return this.water;
  }

  /** закрытые участки: стены для героя */
  closedRects(): Rect[] {
    return Object.values(PLOTS).filter((p) => !isPlotOpen(this.d.save.shelter, p.id as PlotId)).map(sceneRect);
  }

  /** Куда может смотреть камера: открытые участки целиком. */
  openBounds(): Rect {
    const r = Object.values(PLOTS).filter((p) => isPlotOpen(this.d.save.shelter, p.id as PlotId)).map(sceneRect);
    return {
      x0: Math.min(...r.map((q) => q.x0)), z0: Math.min(...r.map((q) => q.z0)),
      x1: Math.max(...r.map((q) => q.x1)), z1: Math.max(...r.map((q) => q.z1)),
    };
  }

  /** Всё, что может стать открытым: граница ходьбы героя. */
  static worldBounds(): Rect {
    const r = Object.values(PLOTS).map(sceneRect);
    return {
      x0: Math.min(...r.map((q) => q.x0)), z0: Math.min(...r.map((q) => q.z0)),
      x1: Math.max(...r.map((q) => q.x1)), z1: Math.max(...r.map((q) => q.z1)),
    };
  }

  /** После открытия: убрать ленту и табличку, отдать клетки под стройку. */
  refresh() {
    const s = this.d.save.shelter;
    for (const p of Object.values(PLOTS)) {
      const id = p.id as PlotId;
      const open = isPlotOpen(s, id);
      const key = 'plot:' + id;
      this.d.placer.occ.release(key);
      // клетки точек добычи за лентой остаются их: участок занимает только свободные
      if (!open) this.d.placer.occ.occupy(key, cellsIn(sceneRect(p)).filter((c) => !this.d.placer.occ.who(c)));
      const f = this.fences.get(id);
      // общая граница с другим закрытым участком остаётся: её рисует и сосед
      f?.setEnabled(!open);
      const sign = this.signs.get(id);
      if (sign) {
        sign.node.setEnabled(!open);
        if (open) this.d.placer.remove(sign);
      }
    }
  }

  /** Тап по вещи сетки: табличка или точка за лентой. false — не наше. */
  tap(itemId: string): boolean {
    const s = this.d.save.shelter;
    if (itemId.startsWith('plot:')) {
      const id = itemId.slice(5) as PlotId;
      const item = this.signs.get(id);
      if (!item) return false;
      const r = this.d.placer.rectOf(item);
      this.d.hero.approach(r, () => this.d.card(id));
      return true;
    }
    const p = mapPoint(itemId);
    if (!p || isOpenAt(s, p.at)) return false;
    const plot = Object.values(PLOTS).find((q) => q.rect[0] <= p.at[0] && p.at[0] < q.rect[2] && q.rect[1] <= p.at[1] && p.at[1] < q.rect[3]);
    if (plot) this.d.card(plot.id as PlotId);
    return true;
  }

  // ---------- заглушки ----------
  /** колышки через 2,5 м по краю участка и белая лента между ними — одна сетка на участок */
  private fence(p: PlotDef, wood: ReturnType<typeof toonMaterial>, tape: ReturnType<typeof toonMaterial>): Mesh {
    const r = sceneRect(p);
    const parts: Mesh[] = [];
    const corners: [number, number][] = [[r.x0, r.z0], [r.x1, r.z0], [r.x1, r.z1], [r.x0, r.z1], [r.x0, r.z0]];
    for (let k = 0; k < 4; k++) {
      const [ax, az] = corners[k];
      const [bx, bz] = corners[k + 1];
      const len = Math.hypot(bx - ax, bz - az);
      const n = Math.max(1, Math.round(len / STAKE_STEP));
      for (let i = 0; i < n; i++) {
        const t = i / n;
        const st = MeshBuilder.CreateCylinder('stake', { height: 1.05, diameterTop: 0.05, diameterBottom: 0.08, tessellation: 6 }, this.d.scene);
        st.position.set(ax + (bx - ax) * t, 0.5, az + (bz - az) * t);
        st.rotation.z = Math.sin(i * 7.3 + k) * 0.06;
        st.material = wood;
        parts.push(st);
      }
      const band = MeshBuilder.CreateBox('tape', { width: len, height: 0.06, depth: 0.015 }, this.d.scene);
      band.position.set((ax + bx) / 2, 0.82, (az + bz) / 2);
      band.rotation.y = -Math.atan2(bz - az, bx - ax);
      band.material = tape;
      parts.push(band);
    }
    const m = Mesh.MergeMeshes(parts, true, true, undefined, false, true)!;
    m.name = 'fence.' + p.id;
    m.isPickable = false;
    m.receiveShadows = true;
    this.d.shadows.addShadowCaster(m, false);
    this.d.outline.add([m], 0);
    return m;
  }

  /** табличка-доска на столбике: по ней тапают, чтобы узнать, как открыть участок */
  private sign(p: PlotDef, oid: number, wood: ReturnType<typeof toonMaterial>, board: ReturnType<typeof toonMaterial>): Placeable {
    const holder = new TransformNode('sign.' + p.id, this.d.scene);
    const post = MeshBuilder.CreateBox('signPost', { width: 0.09, height: 1.3, depth: 0.09 }, this.d.scene);
    post.position.y = 0.65;
    post.material = wood;
    const plank = MeshBuilder.CreateBox('signBoard', { width: 0.8, height: 0.45, depth: 0.04 }, this.d.scene);
    plank.position.set(0, 1.05, -0.05);
    plank.rotation.y = -Math.PI / 4; // доской к камере (камера на юго-востоке)
    plank.material = board;
    for (const m of [post, plank]) {
      m.parent = holder;
      m.receiveShadows = true;
      this.d.shadows.addShadowCaster(m, false);
    }
    this.d.outline.add([post, plank], oid);
    const [x, , z] = fromBlender(p.sign![0], p.sign![1], 0);
    return this.d.placer.add({ id: 'plot:' + p.id, node: holder, w: 1, d: 1, rot: 0, movable: false, at: new Vector3(x, 0, z) });
  }
}

/** клетки сетки построек внутри прямоугольника сцены */
function cellsIn(r: Rect) {
  const out: { i: number; j: number }[] = [];
  for (let i = Math.floor(r.x0 / CELL); i < Math.ceil(r.x1 / CELL); i++) {
    for (let j = Math.floor(r.z0 / CELL); j < Math.ceil(r.z1 / CELL); j++) out.push({ i, j });
  }
  return out;
}
