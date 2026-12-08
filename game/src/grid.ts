// Сетка объектов: шаг 1,5 м (грядка = 1 клетка), объекты занимают целое число клеток, поворот по 90°.
// Земля, дороги и трава к сетке не привязаны — только постройки, грядки, станки, декор и точки добычи.
// Документ: design/Камера и сетка.md. Шаг — из art/source/lib/camera_iso.json.
import {
  Effect,
  Mesh,
  MeshBuilder,
  ShaderMaterial,
  Vector2,
  Vector3,
  type Scene,
} from '@babylonjs/core';
import iso from '../../art/source/lib/camera_iso.json';

export const CELL = iso.cell_m;

/** Клетка: i — по x, j — по z (оси сцены) */
export interface Cell { i: number; j: number }
/** Поворот по 90°: 0 — фасад на юг (на экране к камере слева), 1 — на восток (к камере справа), 2 — север, 3 — запад */
export type Rot = 0 | 1 | 2 | 3;

export const worldToCell = (x: number, z: number): Cell => ({ i: Math.floor(x / CELL), j: Math.floor(z / CELL) });
export const cellCenter = (c: Cell) => new Vector3((c.i + 0.5) * CELL, 0, (c.j + 0.5) * CELL);
// в сцене восток = −x: поворот на −90° переводит фасад с юга (+z) на восток
export const rotY = (r: Rot) => (-r * Math.PI) / 2;

/** Размер в клетках с учётом поворота */
export function footprint(w: number, d: number, r: Rot): [number, number] {
  return r % 2 ? [d, w] : [w, d];
}

/** Левая нижняя клетка площадки, ближайшей к точке (центру объекта) */
export function snapOrigin(x: number, z: number, w: number, d: number, r: Rot): Cell {
  const [fw, fd] = footprint(w, d, r);
  return { i: Math.round(x / CELL - fw / 2), j: Math.round(z / CELL - fd / 2) };
}

/** Центр площадки в мире — туда ставится точка опоры модели (центр основания на земле) */
export function originCenter(o: Cell, w: number, d: number, r: Rot): Vector3 {
  const [fw, fd] = footprint(w, d, r);
  return new Vector3((o.i + fw / 2) * CELL, 0, (o.j + fd / 2) * CELL);
}

export function cellsOf(o: Cell, w: number, d: number, r: Rot): Cell[] {
  const [fw, fd] = footprint(w, d, r);
  const out: Cell[] = [];
  for (let a = 0; a < fw; a++) for (let b = 0; b < fd; b++) out.push({ i: o.i + a, j: o.j + b });
  return out;
}

/**
 * Зона подхода — ряд клеток перед фасадом (Камера и сетка 2.3, правило 5). Фасад смотрит в +z держателя;
 * поворот rotY(r) уводит его на −x при r = 1, на −z при r = 2, на +x при r = 3.
 */
export function frontCells(o: Cell, w: number, d: number, r: Rot): Cell[] {
  const [di, dj] = ([[0, 1], [-1, 0], [0, -1], [1, 0]] as const)[r];
  const own = cellsOf(o, w, d, r);
  const mine = new Set(own.map(key));
  return own.map((c) => ({ i: c.i + di, j: c.j + dj })).filter((c) => !mine.has(key(c)));
}

const key = (c: Cell) => c.i + ',' + c.j;

/** Карта занятости: клетка → кто стоит */
export class Occupancy {
  private map = new Map<string, string>();

  occupy(id: string, cells: Cell[]) {
    for (const c of cells) this.map.set(key(c), id);
  }
  release(id: string) {
    for (const [k, v] of this.map) if (v === id) this.map.delete(k);
  }
  who(c: Cell) {
    return this.map.get(key(c));
  }
  /** Свободно ли для объекта id (свои клетки не мешают) */
  free(cells: Cell[], id?: string) {
    return cells.every((c) => {
      const w = this.map.get(key(c));
      return !w || w === id;
    });
  }
  all(): Cell[] {
    return [...this.map.keys()].map((k) => {
      const [i, j] = k.split(',').map(Number);
      return { i, j };
    });
  }
}

// ---------- как сетку видно ----------
// Обычный режим: сетки не видно (hint = 0); можно включить едва заметные крестики на пересечениях.
// Стройка и перенос: тонкие светлые линии клеток, тоже с затуханием от центра.

Effect.ShadersStore['isoGridVertexShader'] = `
precision highp float;
attribute vec3 position;
uniform mat4 world;
uniform mat4 viewProjection;
varying vec2 vW;
void main() {
  vec4 p = world * vec4(position, 1.0);
  vW = p.xz;
  gl_Position = viewProjection * p;
}`;

Effect.ShadersStore['isoGridFragmentShader'] = `
precision highp float;
varying vec2 vW;
uniform float cell;
uniform vec2 center;
uniform float radius;
uniform float build;   // 0 — обычный режим, 1 — стройка (плавно)
uniform float hint;    // сила намёка в обычном режиме
void main() {
  vec2 g = vW / cell;
  vec2 f = abs(fract(g + 0.5) - 0.5);          // расстояние до ближайшей линии, в клетках
  vec2 px = fwidth(g);                          // клеток на пиксель
  // линии клеток (стройка): 1,2 px
  vec2 l = 1.0 - smoothstep(px * 0.6, px * 1.6, f);
  float line = max(l.x, l.y);
  // крестик на пересечении: лучи 0,09 клетки, толщина 1,4 px
  float arm = 0.09;
  float cx = (1.0 - smoothstep(px.x * 0.7, px.x * 1.7, f.x)) * step(f.y, arm);
  float cz = (1.0 - smoothstep(px.y * 0.7, px.y * 1.7, f.y)) * step(f.x, arm);
  float cross = max(cx, cz);
  float d = length(vW - center);
  float fade = 1.0 - smoothstep(radius * 0.18, radius * 0.62, d);
  float a = mix(cross * hint, max(line * 0.30, cross * 0.55), build) * fade;
  // обычный режим — тёмный намёк (на траве не светится), стройка — светлые линии «чертежа»
  vec3 col = mix(vec3(0.11, 0.10, 0.08), vec3(0.96, 0.95, 0.88), build);
  if (a < 0.003) discard;
  gl_FragColor = vec4(col, a);
}`;

// подсветка клеток: 0 — свободно (зелёная заливка с рамкой), 1 — занято под переносимым (красная штриховка),
// 2 — занятые клетки в режиме стройки (серая штриховка). Красное и зелёное отличаются ещё и рисунком (дальтонизм).
Effect.ShadersStore['isoCellFragmentShader'] = `
precision highp float;
varying vec2 vW;
uniform float cell;
uniform float kind;
uniform float alpha;
void main() {
  vec2 q = fract(vW / cell);
  vec2 e = min(q, 1.0 - q);
  float edge = min(e.x, e.y);
  float border = 1.0 - smoothstep(0.035, 0.06, edge);
  float inset = step(0.02, edge);
  vec3 col; float a;
  if (kind < 0.5) {
    col = vec3(0.47, 0.86, 0.45);
    a = 0.30 + border * 0.55;
  } else if (kind < 1.5) {
    float hatch = step(0.5, fract((vW.x + vW.y) / cell * 4.0));
    col = vec3(0.93, 0.33, 0.27);
    a = 0.22 + hatch * 0.30 + border * 0.5;
  } else if (kind > 2.5) {
    col = vec3(0.97, 0.94, 0.82);
    a = 0.10 + border * 0.75;
  } else {
    float hatch = step(0.5, fract((vW.x - vW.y) / cell * 4.0));
    col = vec3(0.18, 0.16, 0.14);
    a = hatch * 0.16 + border * 0.22;
  }
  gl_FragColor = vec4(col, a * alpha * inset);
}`;

export class GridView {
  private plane: Mesh;
  private mat: ShaderMaterial;
  private cellMats: ShaderMaterial[];
  private pool: Mesh[] = [];
  private used = 0;
  /** 0…1 — насколько видна стройка (плавно) */
  private buildK = 0;
  build = false;
  /** намёк в обычном режиме (крестики); 0 — сетки нет совсем. Решено 2026-12-06: в обычном режиме сетку не показываем */
  hint = 0;
  /** высота сетки над землёй, м */
  y = 0.025;

  constructor(private scene: Scene, private center: () => Vector3, private frameWidth: () => number) {
    this.mat = new ShaderMaterial('isoGrid', scene, { vertex: 'isoGrid', fragment: 'isoGrid' }, {
      attributes: ['position'],
      uniforms: ['world', 'viewProjection', 'cell', 'center', 'radius', 'build', 'hint'],
      needAlphaBlending: true,
    });
    this.mat.backFaceCulling = false;
    this.mat.disableDepthWrite = true;
    this.mat.zOffset = -2;
    this.plane = MeshBuilder.CreateGround('isoGrid', { width: 90, height: 90 }, scene);
    this.plane.material = this.mat;
    this.plane.isPickable = false;
    this.plane.alphaIndex = 10;

    this.cellMats = [0, 1, 2, 3].map((k) => {
      const m = new ShaderMaterial('isoCell' + k, scene, { vertex: 'isoGrid', fragment: 'isoCell' }, {
        attributes: ['position'],
        uniforms: ['world', 'viewProjection', 'cell', 'kind', 'alpha'],
        needAlphaBlending: true,
      });
      m.setFloat('cell', CELL);
      m.setFloat('kind', k);
      m.setFloat('alpha', 1);
      m.disableDepthWrite = true;
      m.zOffset = -3;
      m.backFaceCulling = false;
      return m;
    });

    scene.onBeforeRenderObservable.add(() => this.update());
  }

  private update() {
    const dt = Math.min(this.scene.getEngine().getDeltaTime() / 1000, 0.1);
    this.buildK += ((this.build ? 1 : 0) - this.buildK) * (1 - Math.exp(-dt * 10));
    const c = this.center();
    // плоскость едет за камерой шагами клетки — рисунок не «плывёт»
    this.plane.position.set(Math.round(c.x / CELL) * CELL, this.y, Math.round(c.z / CELL) * CELL);
    const w = this.frameWidth();
    this.mat.setFloat('cell', CELL);
    this.mat.setVector2('center', new Vector2(c.x, c.z));
    // в стройке сетка видна почти на весь кадр, в обычном режиме — пятном вокруг центра
    this.mat.setFloat('radius', w * (0.75 + 0.5 * this.buildK));
    this.mat.setFloat('build', this.buildK);
    this.mat.setFloat('hint', this.hint);
    this.plane.setEnabled(this.hint > 0 || this.buildK > 0.01);
  }

  /** Подсветить клетки: kind 0 — свободно, 1 — занято, 2 — занято (фон стройки), 3 — клетка подхода. Вызывать между begin и end */
  begin() {
    this.used = 0;
  }
  mark(cells: Cell[], kind: 0 | 1 | 2 | 3) {
    for (const c of cells) {
      let m = this.pool[this.used];
      if (!m) {
        m = MeshBuilder.CreateGround('isoCell', { width: CELL, height: CELL }, this.scene);
        m.isPickable = false;
        m.alphaIndex = 11;
        this.pool.push(m);
      }
      m.material = this.cellMats[kind];
      m.position.set((c.i + 0.5) * CELL, this.y + 0.005 + kind * 0.001, (c.j + 0.5) * CELL);
      m.setEnabled(true);
      this.used++;
    }
  }
  end() {
    for (let k = this.used; k < this.pool.length; k++) this.pool[k].setEnabled(false);
  }
}
