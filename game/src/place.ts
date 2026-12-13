// Перенос объектов по сетке, как в «Зомби Ферме»: взял — под объектом видно клетки (зелёные — свободно,
// красные со штриховкой — занято), отпустил — встал в клетки; поворот по 90° (R или кнопка ↻).
// В режиме стройки объект берётся сразу, в обычном — долгим нажатием 0,35 с.
// Документ: design/Камера и сетка.md, раздел 3.
import { prefs } from './ui/prefs';
import { ui } from './ui/hudIcons';
import { Vector3, type AbstractMesh, type Scene, type TransformNode, Matrix } from '@babylonjs/core';
import type { IsoCamera } from './camera';
import {
  CELL,
  Occupancy,
  cellsOf,
  frontCells,
  originCenter,
  rotY,
  snapOrigin,
  type Cell,
  type GridView,
  type Rot,
} from './grid';

export interface Placeable {
  id: string;
  node: TransformNode;
  /** размер в клетках при повороте 0: ширина по x, глубина по z */
  w: number;
  d: number;
  rot: Rot;
  origin: Cell;
  /** можно ли брать и двигать (точки добычи стоят на месте, но клетки занимают) */
  movable: boolean;
  /** поворот модели сверх шага 90° (точки добычи могут стоять под любым углом внутри клеток) */
  yaw?: number;
  /** что мешает ходить, м; нет — вся площадка, пусто — объект проходим (валежник) */
  solid?: { x0: number; z0: number; x1: number; z1: number }[];
  /** перед фасадом нужна свободная клетка подхода (постройки) */
  front?: boolean;
}

const HOLD_MS = 350;
const LIFT = 0.12; // насколько приподнят объект в руке, м

export class Placer {
  readonly occ = new Occupancy();
  readonly items: Placeable[] = [];
  private carry: { p: Placeable; grab: Vector3; startOrigin: Cell; startRot: Rot; pointer: number } | null = null;
  private selected: Placeable | null = null;
  private hold: { timer: number; x: number; y: number; pointer: number } | null = null;
  private rotBtn: HTMLButtonElement;
  build = false;
  onChange: ((p: Placeable) => void) | null = null;

  constructor(private scene: Scene, private camera: IsoCamera, private grid: GridView, private canvas: HTMLCanvasElement) {
    camera.capture = (e) => this.down(e);
    window.addEventListener('pointermove', (e) => this.move(e));
    window.addEventListener('pointerup', (e) => this.up(e));
    window.addEventListener('pointercancel', (e) => this.up(e));

    this.rotBtn = document.createElement('button');
    this.rotBtn.type = 'button';
    this.rotBtn.className = 'grid-rotate';
    this.rotBtn.title = 'Повернуть (R)';
    this.rotBtn.innerHTML = `${ui('rotate', 22)}<span>Повернуть</span>`;
    this.rotBtn.hidden = true;
    this.rotBtn.addEventListener('pointerdown', (e) => e.stopPropagation());
    this.rotBtn.addEventListener('click', () => this.rotate());
    document.body.appendChild(this.rotBtn);

    scene.onBeforeRenderObservable.add(() => this.frame());
  }

  /** Поставить объект на сетку (позиция и поворот округляются до клеток) */
  add(p: Omit<Placeable, 'origin'> & { at: Vector3; origin?: Cell }) {
    const { at, ...rest } = p;
    const item: Placeable = { ...rest, origin: p.origin ?? snapOrigin(at.x, at.z, p.w, p.d, p.rot) };
    this.items.push(item);
    this.apply(item, item.origin, item.rot, 0);
    this.occ.occupy(item.id, this.cells(item));
    return item;
  }

  /** Убрать объект с сетки (точка добычи кончилась): клетки свободны. Саму модель удаляет владелец */
  remove(p: Placeable) {
    const i = this.items.indexOf(p);
    if (i < 0) return;
    this.items.splice(i, 1);
    this.occ.release(p.id);
    if (this.selected === p) this.select(null);
  }

  /** Вернуть убранный объект на его клетки (вещь обучения снова видна) */
  restore(p: Placeable) {
    if (this.items.includes(p)) return;
    this.items.push(p);
    this.occ.occupy(p.id, this.cells(p));
  }

  /** Переставить объект без проверки (место из сохранения) */
  moveTo(p: Placeable, origin: Cell, rot: Rot) {
    this.occ.release(p.id);
    p.origin = origin;
    p.rot = rot;
    this.apply(p, origin, rot, 0);
    this.occ.occupy(p.id, this.cells(p));
  }

  /**
   * Встанет ли объект сюда: свои клетки свободны, клетка подхода перед фасадом не занята,
   * и сам он не ложится на чужую клетку подхода.
   */
  fits(p: Placeable, o: Cell = p.origin, r: Rot = p.rot) {
    return this.blocked(p, o, r).length === 0;
  }

  /** Клетки, которые мешают поставить объект: чужие под ним, занятые перед его фасадом, чужие зоны подхода */
  blocked(p: Placeable, o: Cell = p.origin, r: Rot = p.rot): Cell[] {
    const own = cellsOf(o, p.w, p.d, r);
    const other = (c: Cell) => { const w = this.occ.who(c); return !!w && w !== p.id; };
    const out = own.filter(other);
    if (p.front) out.push(...frontCells(o, p.w, p.d, r).filter(other));
    const mine = new Set(own.map((c) => c.i + ',' + c.j));
    for (const q of this.items) {
      if (q === p || !q.front) continue;
      for (const c of frontCells(q.origin, q.w, q.d, q.rot)) if (mine.has(c.i + ',' + c.j)) out.push(c);
    }
    return out;
  }

  /** что-то в руке или выбрано — R поворачивает его */
  get busy() {
    return !!this.carry || !!this.selected;
  }

  setBuild(on: boolean) {
    this.build = on;
    this.grid.build = on || !!this.carry;
    if (!on && !this.carry) this.select(null);
  }

  rotate() {
    const p = this.carry?.p ?? this.selected;
    if (!p) return;
    const r = ((p.rot + 1) % 4) as Rot;
    const c = originCenter(p.origin, p.w, p.d, p.rot);
    const o = snapOrigin(c.x, c.z, p.w, p.d, r);
    if (this.carry) {
      p.rot = r;
      p.origin = o;
      this.apply(p, o, r, LIFT);
      return;
    }
    // стоит на месте: поворачиваем, только если повёрнутый влезает
    if (!this.fits(p, o, r)) {
      this.flash = { p, o, r, t: 0.6 };
      return;
    }
    this.occ.release(p.id);
    p.rot = r;
    p.origin = o;
    this.apply(p, o, r, 0);
    this.occ.occupy(p.id, this.cells(p));
    this.onChange?.(p);
  }
  private flash: { p: Placeable; o: Cell; r: Rot; t: number } | null = null;

  private cells(p: Placeable) {
    return cellsOf(p.origin, p.w, p.d, p.rot);
  }

  private apply(p: Placeable, o: Cell, r: Rot, lift: number) {
    const c = originCenter(o, p.w, p.d, r);
    p.node.position.set(c.x, lift, c.z);
    p.node.rotation.y = rotY(r) + (p.yaw ?? 0);
  }

  private pick(x: number, y: number, movableOnly = true): Placeable | null {
    const ok = (p: Placeable) => p.movable || !movableOnly;
    const hit = this.scene.pick(x, y, (m: AbstractMesh) => m.isEnabled() && m.isVisible && this.items.some((p) => ok(p) && m.isDescendantOf(p.node)));
    if (!hit?.hit || !hit.pickedMesh) return null;
    return this.items.find((p) => ok(p) && hit.pickedMesh!.isDescendantOf(p.node)) ?? null;
  }

  /** Любой объект сетки под точкой экрана (постройка или точка добычи) — для тапа «подойти» */
  itemAt(x: number, y: number) {
    return this.pick(x, y, false);
  }

  /** объект в руке — герой стоит */
  get carrying() {
    return !!this.carry;
  }

  /** Площадка объекта на земле, м */
  rectOf(p: Placeable) {
    const cells = this.cells(p);
    const is = cells.map((c) => c.i), js = cells.map((c) => c.j);
    return { x0: Math.min(...is) * CELL, z0: Math.min(...js) * CELL, x1: (Math.max(...is) + 1) * CELL, z1: (Math.max(...js) + 1) * CELL };
  }

  private local(e: PointerEvent) {
    const r = this.canvas.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  }

  /** pointerdown на холсте; true — жест наш, камера его не получает */
  private down(e: PointerEvent): boolean {
    if (this.carry) return true;
    const { x, y } = this.local(e);
    const p = this.pick(x, y);
    if (!p) {
      if (this.build) this.select(null);
      return false;
    }
    if (this.build) {
      this.start(p, x, y, e.pointerId);
      return true;
    }
    // обычный режим: камера двигается как обычно, а долгое нажатие на месте берёт объект
    this.hold = {
      x, y, pointer: e.pointerId,
      timer: window.setTimeout(() => {
        if (!this.hold) return;
        this.start(p, this.hold.x, this.hold.y, this.hold.pointer);
        this.camera.releasePointer(this.hold.pointer);
        this.hold = null;
      }, HOLD_MS),
    };
    return false;
  }

  private start(p: Placeable, x: number, y: number, pointer: number) {
    const g = this.camera.groundAt(x, y) ?? p.node.position.clone();
    const c = originCenter(p.origin, p.w, p.d, p.rot);
    this.carry = { p, grab: g.subtract(c), startOrigin: p.origin, startRot: p.rot, pointer };
    this.select(p);
    this.grid.build = true;
    this.apply(p, p.origin, p.rot, LIFT);
    if (prefs.vibe) navigator.vibrate?.(12);
  }

  private move(e: PointerEvent) {
    if (this.hold && e.pointerId === this.hold.pointer) {
      const { x, y } = this.local(e);
      if (Math.hypot(x - this.hold.x, y - this.hold.y) > 8) this.cancelHold();
    }
    if (!this.carry || e.pointerId !== this.carry.pointer) return;
    const { x, y } = this.local(e);
    const g = this.camera.groundAt(x, y);
    if (!g) return;
    const p = this.carry.p;
    const c = g.subtract(this.carry.grab);
    const o = snapOrigin(c.x, c.z, p.w, p.d, p.rot);
    if (o.i !== p.origin.i || o.j !== p.origin.j) {
      p.origin = o;
      this.apply(p, o, p.rot, LIFT);
    }
  }

  private up(e: PointerEvent) {
    if (this.hold && e.pointerId === this.hold.pointer) this.cancelHold();
    if (!this.carry || e.pointerId !== this.carry.pointer) return;
    const p = this.carry.p;
    if (this.fits(p)) {
      this.occ.release(p.id);
      this.occ.occupy(p.id, this.cells(p));
      this.onChange?.(p);
    } else {
      // занято — объект возвращается на старое место
      p.origin = this.carry.startOrigin;
      p.rot = this.carry.startRot;
    }
    this.apply(p, p.origin, p.rot, 0);
    this.carry = null;
    this.grid.build = this.build;
    if (!this.build) this.select(null);
  }

  private cancelHold() {
    if (this.hold) window.clearTimeout(this.hold.timer);
    this.hold = null;
  }

  /** Выбрать объект (кнопка поворота над ним) или снять выбор */
  /** Выбранный в стройке объект */
  get selectedItem(): Placeable | null {
    return this.selected;
  }

  focus(p: Placeable | null) {
    this.select(p);
  }

  private select(p: Placeable | null) {
    this.selected = p;
    this.rotBtn.hidden = !p;
  }

  private frame() {
    const dt = Math.min(this.scene.getEngine().getDeltaTime() / 1000, 0.1);
    this.grid.begin();
    const showAll = this.build || !!this.carry;
    if (showAll) {
      const mine = new Set((this.carry ? this.cells(this.carry.p) : []).map((c) => c.i + ',' + c.j));
      const others = this.occ.all().filter((c) => {
        const w = this.occ.who(c);
        return w !== this.carry?.p.id && !mine.has(c.i + ',' + c.j);
      });
      this.grid.mark(others, 2);
    }
    if (this.carry) {
      const p = this.carry.p;
      const cells = this.cells(p);
      const free = cells.filter((c) => { const w = this.occ.who(c); return !w || w === p.id; });
      const busy = cells.filter((c) => { const w = this.occ.who(c); return w && w !== p.id; });
      this.grid.mark(free, 0);
      this.grid.mark(busy, 1);
      // клетка подхода и чужие зоны подхода под объектом
      if (p.front) {
        const front = frontCells(p.origin, p.w, p.d, p.rot);
        const bad = new Set(this.blocked(p).map((c) => c.i + ',' + c.j));
        this.grid.mark(front.filter((c) => !bad.has(c.i + ',' + c.j)), 3);
      }
      const theirs = this.blocked(p).filter((c) => !this.occ.who(c));
      this.grid.mark(theirs, 1);
    } else if (this.selected && this.build) {
      const p = this.selected;
      const bad = new Set(this.blocked(p).map((c) => c.i + ',' + c.j));
      const own = this.cells(p);
      this.grid.mark(own.filter((c) => !bad.has(c.i + ',' + c.j)), 0);
      this.grid.mark(this.blocked(p), 1);
      if (p.front) this.grid.mark(frontCells(p.origin, p.w, p.d, p.rot).filter((c) => !bad.has(c.i + ',' + c.j)), 3);
    }
    if (this.flash) {
      this.grid.mark(this.blocked(this.flash.p, this.flash.o, this.flash.r), 1);
      this.flash.t -= dt;
      if (this.flash.t <= 0) this.flash = null;
    }
    this.grid.end();

    // кнопка поворота — над выбранным объектом
    if (this.selected) {
      const eng = this.scene.getEngine();
      const top = this.selected.node.position.add(new Vector3(0, 2.4, 0));
      const s = Vector3.Project(top, Matrix.Identity(), this.scene.getTransformMatrix(),
        this.camera.cam.viewport.toGlobal(eng.getRenderWidth(), eng.getRenderHeight()));
      const k = this.canvas.clientWidth / eng.getRenderWidth();
      this.rotBtn.style.transform = `translate(${s.x * k}px, ${s.y * k}px) translate(-50%, -100%)`;
    }
  }
}

type Box = { x0: number; z0: number; x1: number; z1: number };

// мешает ходить сама модель, а не вся площадка клеток: модели меньше площадки, иначе у построек «невидимая стена».
// Берём рамку нижней части модели (до 1,6 м: навесы над головой не мешают), в пределах площадки; считаем, когда объект сдвинули или сменили модель
const bodyCache = new Map<string, { key: string; r: Box | null }>();
const BODY_TOP = 1.6;
export function bodyRect(p: Placeable, cell: Box): Box | null {
  const meshes = p.node.getChildMeshes(false).filter((m) => m.isEnabled() && m.isVisible && m.getTotalVertices() > 0);
  const key = `${p.node.position.x.toFixed(2)},${p.node.position.z.toFixed(2)},${p.node.rotation.y.toFixed(2)},${meshes.length}`;
  const hit = bodyCache.get(p.id);
  if (hit && hit.key === key) return hit.r;
  let x0 = Infinity, z0 = Infinity, x1 = -Infinity, z1 = -Infinity;
  const top = p.node.position.y + BODY_TOP;
  const v = new Vector3();
  for (const m of meshes) {
    const w = m.computeWorldMatrix(true);
    const b = m.getBoundingInfo().boundingBox;
    if (b.minimumWorld.y > top) continue;
    if (b.maximumWorld.y <= top) {
      // целиком ниже головы — хватит рамки
      x0 = Math.min(x0, b.minimumWorld.x); z0 = Math.min(z0, b.minimumWorld.z);
      x1 = Math.max(x1, b.maximumWorld.x); z1 = Math.max(z1, b.maximumWorld.z);
      continue;
    }
    // сетка уходит выше головы (стены с навесом крыши): берём только вершины ниже
    const pos = m.getVerticesData('position');
    if (!pos) continue;
    for (let i = 0; i < pos.length; i += 3) {
      Vector3.TransformCoordinatesFromFloatsToRef(pos[i], pos[i + 1], pos[i + 2], w, v);
      if (v.y > top) continue;
      if (v.x < x0) x0 = v.x; if (v.x > x1) x1 = v.x;
      if (v.z < z0) z0 = v.z; if (v.z > z1) z1 = v.z;
    }
  }
  const r = x0 < x1 && z0 < z1
    ? { x0: Math.max(x0, cell.x0), z0: Math.max(z0, cell.z0), x1: Math.min(x1, cell.x1), z1: Math.min(z1, cell.z1) }
    : null;
  const ok = r && r.x0 < r.x1 && r.z0 < r.z1 ? r : null;
  // пока модель грузится (сеток нет) — не запоминаем
  if (meshes.length) bodyCache.set(p.id, { key, r: ok });
  return ok;
}
