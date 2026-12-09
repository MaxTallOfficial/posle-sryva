// Участки в сцене (ТЗ 3.7): закрытый виден, но не проходим — по границе колышки с белой лентой, у границы табличка.
// Тап по табличке или по точке за лентой — карточка участка (ui/plot.ts). Логика — sim/plots.ts, данные — plots.json.
// Колышки, лента и вода — заглушки из простых фигур: модели plot_marker и пруда ещё нет (ТЗ 7.4).
// Табличка — жесть на двух столбиках по варианту A «В мире» (холст «Новые зоны»); имя и шаги — HTML над ней (ui/plotTag.ts).
import { Color3, DynamicTexture, Mesh, MeshBuilder, TransformNode, Vector3, type Scene, type ShadowGenerator } from '@babylonjs/core';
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
  private falling = new Set<string>();

  constructor(private d: PlotDeps) {
    const wood = toonMaterial('plotWood', d.scene, { color: Color3.FromHexString('#B89466') });
    const tape = toonMaterial('plotTape', d.scene, { color: Color3.FromHexString('#F2EFE6') });
    const post = toonMaterial('plotPost', d.scene, { color: Color3.FromHexString('#7A5636') });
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
      if (p.sign) this.signs.set(p.id, this.sign(p, OUTLINE_ID + n++, post));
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
      if (!this.falling.has(id)) f?.setEnabled(!open);
      const sign = this.signs.get(id);
      if (sign && !this.falling.has(id)) {
        sign.node.setEnabled(!open);
        if (open) this.d.placer.remove(sign);
      }
    }
  }

  /** Над табличкой участка, на высоте глаз (бирка и жетон таблички); null — таблички нет */
  signTop(id: PlotId): Vector3 | null {
    const s = this.signs.get(id);
    return s && s.node.isEnabled() ? s.node.position.add(new Vector3(0, 1.4, 0)) : null;
  }

  /** Табличка ближе всех к месту: участок, у которого стоит герой; null — дальше dist м */
  signNear(at: Vector3, dist: number): PlotId | null {
    let best: { id: PlotId; d: number } | null = null;
    for (const [id, s] of this.signs) {
      if (!s.node.isEnabled()) continue;
      const d = Vector3.Distance(s.node.position, at);
      if (d < dist && (!best || d < best.d)) best = { id: id as PlotId, d };
    }
    return best?.id ?? null;
  }

  /** Участок только что открыли: табличка падает, лента уходит в землю, потом всё убирается. */
  opened(id: PlotId) {
    const sign = this.signs.get(id);
    const fence = this.fences.get(id);
    this.falling.add(id);
    this.refresh();
    const t0 = performance.now();
    const plate = sign?.node.getChildren()[0] as TransformNode | undefined;
    const obs = this.d.scene.onBeforeRenderObservable.add(() => {
      const t = Math.min(1, (performance.now() - t0) / 700);
      const k = t * t; // падает с разгоном
      if (plate) plate.rotation.x = -k * 1.35;
      if (fence) fence.position.y = -Math.max(0, (t - 0.3) / 0.7) * 1.2;
      if (t < 1) return;
      this.d.scene.onBeforeRenderObservable.remove(obs);
      this.falling.delete(id);
      if (fence) fence.position.y = 0;
      if (plate) plate.rotation.x = 0;
      this.refresh();
    });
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

  /** жестяная табличка на двух столбиках, краска цвета кости, трафаретный знак участка */
  private sign(p: PlotDef, oid: number, postMat: ReturnType<typeof toonMaterial>): Placeable {
    const sc = this.d.scene;
    const holder = new TransformNode('sign.' + p.id, sc);
    // всё, что падает при открытии, — на шарнире у земли
    const hinge = new TransformNode('signHinge', sc);
    hinge.parent = holder;
    hinge.rotation.y = -Math.PI / 4; // лицом к камере (камера на юго-востоке)
    const parts: Mesh[] = [];
    for (const x of [-0.5, 0.5]) {
      const post = MeshBuilder.CreateBox('signPost', { width: 0.08, height: 1.35, depth: 0.08 }, sc);
      post.position.set(x, 0.675, -0.05); // столбики за щитом
      post.material = postMat;
      parts.push(post);
    }
    const tex = new DynamicTexture('signTex.' + p.id, { width: 512, height: 224 }, sc, true);
    drawPlate(tex, STENCIL[p.id] ?? 'tree');
    const tin = toonMaterial('signTin.' + p.id, sc, { albedo: tex });
    const plate = MeshBuilder.CreateBox('signPlate', { width: 1.3, height: 0.57, depth: 0.03 }, sc);
    plate.position.set(0, 1.0, 0);
    plate.material = toonMaterial('signEdge', sc, { color: Color3.FromHexString('#BFB49E') });
    const face = MeshBuilder.CreatePlane('signFace', { width: 1.26, height: 0.53 }, sc);
    face.position.set(0, 1.0, 0.017);
    face.rotation.y = Math.PI; // плоскость смотрит в −z, камера — с другой стороны щита
    face.material = tin;
    parts.push(plate, face);
    for (const m of parts) {
      m.parent = hinge;
      m.receiveShadows = true;
      this.d.shadows.addShadowCaster(m, false);
    }
    this.d.outline.add(parts, oid);
    const [x, , z] = fromBlender(p.sign![0], p.sign![1], 0);
    return this.d.placer.add({ id: 'plot:' + p.id, node: holder, w: 1, d: 1, rot: 0, movable: false, at: new Vector3(x, 0, z) });
  }
}

/** Трафаретный знак участка на табличке (прототип: потом — в модели таблички) */
type Stencil = 'wave' | 'tree' | 'pick' | 'peak';
const STENCIL: Record<string, Stencil> = { pond: 'wave', p1: 'tree', p2: 'tree', mine: 'pick', slope: 'peak' };

/** Лицо таблички: жесть цвета кости, заклёпки по углам, трафарет участка и замок. */
function drawPlate(tex: DynamicTexture, stencil: Stencil) {
  const g = tex.getContext() as CanvasRenderingContext2D;
  const W = 512, H = 224;
  g.fillStyle = '#E2DACA';
  g.fillRect(0, 0, W, H);
  g.fillStyle = '#F6F1E4';
  g.fillRect(0, 0, W, 10);
  g.fillStyle = '#BFB49E';
  g.fillRect(0, H - 16, W, 16);
  g.strokeStyle = '#231C15';
  g.lineWidth = 10;
  g.strokeRect(5, 5, W - 10, H - 10);
  for (const [x, y] of [[26, 26], [W - 26, 26], [26, H - 30], [W - 26, H - 30]]) {
    g.beginPath(); g.arc(x, y, 9, 0, Math.PI * 2); g.fillStyle = '#8C8577'; g.fill(); g.lineWidth = 4; g.stroke();
  }
  // трафарет: тёмно-зелёная краска
  g.save();
  g.translate(150, 112);
  g.strokeStyle = '#2F4A3A';
  g.fillStyle = '#2F4A3A';
  g.lineWidth = 18;
  g.lineCap = 'round';
  g.lineJoin = 'round';
  g.beginPath();
  if (stencil === 'wave') {
    for (const y of [-26, 22]) { g.moveTo(-70, y); g.bezierCurveTo(-35, y - 30, -35, y + 30, 0, y); g.bezierCurveTo(35, y - 30, 35, y + 30, 70, y); }
    g.stroke();
  } else if (stencil === 'pick') {
    g.moveTo(-70, -20); g.quadraticCurveTo(0, -80, 70, -20); g.moveTo(0, -50); g.lineTo(0, 70); g.stroke();
  } else if (stencil === 'peak') {
    g.moveTo(-80, 60); g.lineTo(-20, -55); g.lineTo(15, 5); g.lineTo(35, -25); g.lineTo(85, 60); g.closePath(); g.fill();
  } else {
    g.moveTo(0, -72); g.lineTo(52, 10); g.lineTo(-52, 10); g.closePath(); g.moveTo(0, -30); g.lineTo(62, 48); g.lineTo(-62, 48); g.closePath(); g.fill();
    g.fillRect(-10, 40, 20, 36);
  }
  g.restore();
  // замок: участок закрыт
  g.save();
  g.translate(372, 112);
  g.lineWidth = 16;
  g.strokeStyle = '#231C15';
  g.beginPath(); g.arc(0, -18, 34, Math.PI, 0); g.lineTo(34, 4); g.moveTo(-34, -18); g.lineTo(-34, 4); g.stroke();
  g.fillStyle = '#4A3E30';
  g.fillRect(-56, 0, 112, 78);
  g.lineWidth = 8;
  g.strokeRect(-56, 0, 112, 78);
  g.fillStyle = '#EADDBD';
  g.beginPath(); g.arc(0, 36, 11, 0, Math.PI * 2); g.fill();
  g.restore();
  tex.update();
}

/** клетки сетки построек внутри прямоугольника сцены */
function cellsIn(r: Rect) {
  const out: { i: number; j: number }[] = [];
  for (let i = Math.floor(r.x0 / CELL); i < Math.ceil(r.x1 / CELL); i++) {
    for (let j = Math.floor(r.z0 / CELL); j < Math.ceil(r.z1 / CELL); j++) out.push({ i, j });
  }
  return out;
}
