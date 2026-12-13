// Герой в убежище: ходьба WASD и стрелками (в экранных направлениях, азимут 45° учтён) и тапом или кликом по земле.
// Постройки обходит: путь ищется по мелкой сетке 0,5 м (A*), потом спрямляется. Сквозь занятые клетки не ходит,
// за границы участка не выходит. Само тело и анимации — heroModel.ts. Документ: design/Камера и сетка.md, раздел 1.3.
import { STICK_DEAD, stickPace } from './sim/gait';
import { Vector3, type Scene, type TransformNode } from '@babylonjs/core';

export interface Rect { x0: number; z0: number; x1: number; z1: number }
export interface Circle { x: number; z: number; r: number }

/** что мешает ходить: прямоугольники занятых клеток, круги (машины), граница участка */
export interface WalkWorld {
  bounds: Rect;
  rects(): Rect[];
  circles(): Circle[];
}

const STEP = 0.5; // шаг сетки поиска пути, м
const LOOKAHEAD = 0.45; // срез угла пути, м
const RAMP_UP = 0.12; // разгон при ходьбе тапом, с
const BRAKE = 0.7; // с какого расстояния до цели тормозит, м
const TURN_MAX = 11; // потолок скорости поворота, рад/с

/**
 * Сколько от центра героини до поверхности вещи, когда она с ней работает, м.
 * Руками (открыть, взять, тянуть доску, крутить верстак) — вплотную: грудь в ладони от вещи, кисти достают.
 * Инструментом — на длину рукояти: топор и кирка бьют концом, лопата входит в землю перед носками.
 */
export const REACH = { hands: 0.34, pry: 0.45, shovel: 0.5, tool: 0.52 } as const;
const CLIP_REACH: Record<string, number> = {
  chop_side: REACH.tool, chop_down: REACH.tool, pick_strike: REACH.tool, pick_pry: REACH.pry, dig: REACH.shovel,
};
export const reachFor = (clip: string): number => CLIP_REACH[clip] ?? REACH.hands;

/** ближайшая к p точка прямоугольника и расстояние до неё */
function closest(r: Rect, x: number, z: number) {
  const cx = Math.min(r.x1, Math.max(r.x0, x)), cz = Math.min(r.z1, Math.max(r.z0, z));
  return { x: cx, z: cz, d: Math.hypot(x - cx, z - cz) };
}
const KEYS: Record<string, [number, number]> = {
  KeyW: [0, 1], ArrowUp: [0, 1],
  KeyS: [0, -1], ArrowDown: [0, -1],
  KeyA: [-1, 0], ArrowLeft: [-1, 0],
  KeyD: [1, 0], ArrowRight: [1, 0],
};

export class Hero {
  /** скорость шага, м/с */
  speed = 3.6;
  /** радиус героя на земле, м */
  radius = 0.26;
  /** ходьба включена (выключается, пока объект в руке) */
  enabled = true;
  /** герой начал идти — камера возвращается к нему */
  onStartMove: (() => void) | null = null;

  private path: Vector3[] = [];
  private arrive: (() => void) | null = null;
  private faceAt: Vector3 | null = null;
  private keys = new Set<string>();
  /** стик телефона: вектор по экрану (x вправо, y вверх), длина 0…1 — доля скорости */
  stick: { x: number; y: number } | null = null;
  private moving = false;
  private stuck = 0;
  private yaw: number;
  /** скорость поворота, рад/с — для наклона корпуса в повороте */
  turnRate = 0;
  /** с какой скоростью героиня идёт сейчас, м/с (подход к цели плавно тормозит) */
  speedNow = 0;
  /** разгон при ходьбе тапом: 0…1 (клавиши и стик — сразу полная скорость, на ней держится расчёт боя) */
  private ramp = 0;
  // препятствия снимаются раз в кадр и перед поиском пути
  private rc: Rect[] = [];
  private cc: Circle[] = [];
  private refresh() {
    this.rc = this.world.rects();
    this.cc = this.world.circles();
  }

  constructor(
    scene: Scene,
    /** узел героя на земле (y = 0); поворачивается по ходу */
    readonly root: TransformNode,
    private world: WalkWorld,
    /** правый и верхний векторы экрана на земле */
    private axes: () => { right: Vector3; up: Vector3 },
  ) {
    this.yaw = root.rotation.y;
    window.addEventListener('keydown', (e) => {
      if (e.ctrlKey || e.metaKey || e.altKey || !(e.code in KEYS)) return;
      const t = e.target as HTMLElement | null;
      if (t && (t.tagName === 'INPUT' || t.tagName === 'TEXTAREA' || t.isContentEditable)) return;
      this.keys.add(e.code);
      if (e.code.startsWith('Arrow')) e.preventDefault();
    });
    window.addEventListener('keyup', (e) => this.keys.delete(e.code));
    window.addEventListener('blur', () => this.keys.clear());
    scene.onBeforeRenderObservable.add(() => this.update(Math.min(scene.getEngine().getDeltaTime() / 1000, 0.1)));
  }

  get position() {
    return this.root.position;
  }

  get isMoving() {
    return this.moving;
  }

  /** идёт по пути в точку или доворачивается в конце (клавиши и стик путь отменяют) */
  get walking() {
    return this.path.length > 0 || this.facing !== null;
  }

  /** Идти в точку на земле (тап, клик). Если точка занята — к ближайшему свободному месту рядом. */
  walkTo(target: Vector3, onArrive?: () => void, faceAt?: Vector3) {
    if (!this.enabled) return;
    this.refresh();
    const path = this.findPath(this.root.position, target);
    this.path = path ?? [this.free(target.x, target.z) ? new Vector3(target.x, 0, target.z) : this.root.position.clone()];
    this.arrive = onArrive ?? null;
    this.faceAt = faceAt ?? null;
    this.facing = null;
    this.stuck = 0;
  }

  /**
   * Точка стояния из модели (пустышка use, SearchStand) — ближе к вещи, если она дальше reach от её тела.
   * Пустышки ставили с запасом под старый подход «с полутора метров»; руками так не достать.
   */
  snug(at: Vector3, body: Rect, reach: number = REACH.hands): Vector3 {
    this.refresh();
    const c = closest(body, at.x, at.z);
    if (c.d <= reach + 0.02 || c.d < 1e-3) return at;
    for (let want = reach; want < c.d; want += 0.08) {
      const k = want / c.d;
      const x = c.x + (at.x - c.x) * k, z = c.z + (at.z - c.z) * k;
      if (this.free(x, z)) return new Vector3(x, 0, z);
    }
    return at;
  }

  /** Подойти к объекту на земле (тело или площадка) на reach от его края и встать к нему лицом */
  approach(r: Rect, onArrive?: () => void, reach: number = REACH.hands) {
    this.refresh();
    const p = this.root.position;
    const gap = Math.max(reach, this.radius + 0.04);
    const cx = (r.x0 + r.x1) / 2;
    const cz = (r.z0 + r.z1) / 2;
    // точки вокруг площадки; берём свободную, ближайшую к герою
    let best: Vector3 | null = null;
    let bestD = Infinity;
    const x0 = r.x0 - gap, x1 = r.x1 + gap, z0 = r.z0 - gap, z1 = r.z1 + gap;
    const per = 2 * (x1 - x0 + z1 - z0);
    for (let s = 0; s < per; s += 0.25) {
      let x: number, z: number;
      const a = x1 - x0, b = z1 - z0;
      if (s < a) [x, z] = [x0 + s, z0];
      else if (s < a + b) [x, z] = [x1, z0 + s - a];
      else if (s < 2 * a + b) [x, z] = [x1 - (s - a - b), z1];
      else [x, z] = [x0, z1 - (s - 2 * a - b)];
      if (!this.free(x, z)) continue;
      const d = Math.hypot(x - p.x, z - p.z);
      if (d < bestD) [best, bestD] = [new Vector3(x, 0, z), d];
    }
    this.walkTo(best ?? new Vector3(cx, 0, cz), onArrive, new Vector3(cx, 0, cz));
  }

  stop() {
    this.path = [];
    this.arrive = null;
    this.faceAt = null;
    this.facing = null;
  }

  // ---------- кадр ----------
  private update(dt: number) {
    this.refresh();
    const p = this.root.position;
    let dir: Vector3 | null = null;
    let want = this.speed * dt;

    let kx = 0, ky = 0;
    if (this.enabled) for (const k of this.keys) { kx += KEYS[k][0]; ky += KEYS[k][1]; }
    const st = this.enabled ? this.stick : null;
    if (st && !kx && !ky && Math.hypot(st.x, st.y) > STICK_DEAD) {
      kx = st.x;
      ky = st.y;
      want *= stickPace(Math.hypot(st.x, st.y));
    }
    if (kx || ky) {
      // клавиши отменяют поход в точку
      this.path = [];
      this.arrive = null;
      this.faceAt = null;
      this.facing = null;
      const { right, up } = this.axes();
      dir = right.scale(kx).add(up.scale(ky)).normalize();
    } else if (this.path.length && this.enabled) {
      // угол срезаем: следующая вершина берётся раньше, чем героиня в неё упрётся — путь идёт дугой, а не ломаной
      while (this.path.length > 1 && Math.hypot(this.path[0].x - p.x, this.path[0].z - p.z) < LOOKAHEAD) this.path.shift();
      const t = this.path[0];
      const d = Math.hypot(t.x - p.x, t.z - p.z);
      if (d < 0.04) {
        this.path.shift();
        if (!this.path.length) this.finish();
      } else {
        dir = new Vector3((t.x - p.x) / d, 0, (t.z - p.z) / d);
        // плавный старт и торможение у цели (последние 0,7 м): шаги замедляются, а не обрываются
        this.ramp = Math.min(1, this.ramp + dt / RAMP_UP);
        const rest = this.path.length === 1 ? d : Infinity;
        const ease = Math.min(this.ramp, Math.max(0.3, Math.min(1, rest / BRAKE)));
        want = Math.min(want * ease, d);
      }
    }
    if (!this.path.length) this.ramp = 0;

    const was = this.moving;
    this.moving = false;
    this.speedNow = 0;
    this.turnRate = 0;
    if (dir) {
      const moved = this.tryMove(dir.x * want, dir.z * want);
      this.speedNow = dt > 0 ? moved / dt : 0;
      this.moving = moved > want * 0.2;
      // не продвинулся (упёрся) 0,4 с — бросаем путь
      if (!this.moving && this.path.length) {
        this.stuck += dt;
        if (this.stuck > 0.4) this.finish();
      } else this.stuck = 0;
      this.turnTo(Math.atan2(dir.x, dir.z), dt);
    } else if (this.faceAt && !this.path.length) {
      const want = Math.atan2(this.faceAt.x - p.x, this.faceAt.z - p.z);
      this.turnTo(want, dt);
      const f = this.facing;
      if (f) {
        f.t += dt;
        const left = Math.abs(Math.atan2(Math.sin(want - this.yaw), Math.cos(want - this.yaw)));
        if (left < 0.3 || f.t > 0.35) {
          this.facing = null;
          f.cb();
        }
      }
    }
    if (this.moving && !was) this.onStartMove?.();
  }

  private finish() {
    this.path = [];
    const cb = this.arrive;
    this.arrive = null;
    if (!cb) return;
    // сначала повернуться к вещи, потом браться за дело (не дольше 0,35 с)
    if (this.faceAt) {
      this.facing = { cb, t: 0 };
      return;
    }
    cb();
  }
  private facing: { cb: () => void; t: number } | null = null;

  private turnTo(target: number, dt: number) {
    let d = target - this.yaw;
    d = Math.atan2(Math.sin(d), Math.cos(d));
    // догон с потолком скорости: разворот на 180° — за ~0,3 с дугой, а не рывком за кадр
    const step = Math.sign(d) * Math.min(Math.abs(d) * Math.min(1, dt * 12), TURN_MAX * dt);
    this.yaw += step;
    this.turnRate = dt > 0 ? step / dt : 0;
    this.root.rotation.y = this.yaw;
  }

  /** сдвиг со скольжением вдоль препятствий; возвращает пройденное расстояние */
  private tryMove(dx: number, dz: number): number {
    const p = this.root.position;
    // застрял внутри (объект поставили на героя) — выпускаем в любую сторону
    if (!this.free(p.x, p.z)) {
      p.x += dx;
      p.z += dz;
      return Math.hypot(dx, dz);
    }
    const tries: [number, number][] = [[dx, dz], [dx, 0], [0, dz]];
    for (const [ax, az] of tries) {
      if ((ax || az) && this.free(p.x + ax, p.z + az)) {
        p.x += ax;
        p.z += az;
        return Math.hypot(ax, az);
      }
    }
    return 0;
  }

  /** свободно ли место для героя (круг радиуса r) */
  free(x: number, z: number, r = this.radius): boolean {
    const b = this.world.bounds;
    if (x < b.x0 + r || x > b.x1 - r || z < b.z0 + r || z > b.z1 - r) return false;
    for (const q of this.rc) {
      const ex = Math.max(q.x0 - x, 0, x - q.x1);
      const ez = Math.max(q.z0 - z, 0, z - q.z1);
      if (ex * ex + ez * ez < r * r) return false;
    }
    for (const c of this.cc) {
      if (Math.hypot(c.x - x, c.z - z) < c.r + r) return false;
    }
    return true;
  }

  // ---------- поиск пути: A* по сетке 0,5 м, потом спрямление ----------
  private findPath(from: Vector3, to: Vector3): Vector3[] | null {
    const b = this.world.bounds;
    const nx = Math.floor((b.x1 - b.x0) / STEP);
    const nz = Math.floor((b.z1 - b.z0) / STEP);
    const cellOf = (x: number, z: number) => [
      Math.min(nx - 1, Math.max(0, Math.floor((x - b.x0) / STEP))),
      Math.min(nz - 1, Math.max(0, Math.floor((z - b.z0) / STEP))),
    ] as const;
    const cx = (i: number) => b.x0 + (i + 0.5) * STEP;
    const cz = (j: number) => b.z0 + (j + 0.5) * STEP;
    const r = this.radius + 0.02;
    const freeCache = new Int8Array(nx * nz); // 0 — не считали, 1 — свободно, 2 — занято
    const isFree = (i: number, j: number) => {
      const k = j * nx + i;
      if (!freeCache[k]) freeCache[k] = this.free(cx(i), cz(j), r) ? 1 : 2;
      return freeCache[k] === 1;
    };

    // цель: сама точка, если свободна, иначе ближайшая свободная клетка (до 4 м)
    let goal = new Vector3(to.x, 0, to.z);
    let [gi, gj] = cellOf(to.x, to.z);
    if (!this.free(to.x, to.z)) {
      let found = false;
      for (let ring = 1; ring <= 8 && !found; ring++) {
        let bestD = Infinity;
        for (let di = -ring; di <= ring; di++) for (let dj = -ring; dj <= ring; dj++) {
          if (Math.max(Math.abs(di), Math.abs(dj)) !== ring) continue;
          const i = gi + di, j = gj + dj;
          if (i < 0 || j < 0 || i >= nx || j >= nz || !isFree(i, j)) continue;
          const d = Math.hypot(cx(i) - to.x, cz(j) - to.z);
          if (d < bestD) { bestD = d; goal = new Vector3(cx(i), 0, cz(j)); found = true; }
        }
      }
      if (!found) return null;
      [gi, gj] = cellOf(goal.x, goal.z);
    }
    // прямо видно — идём прямо
    if (this.lineFree(from, goal)) return [goal];

    const [si, sj] = cellOf(from.x, from.z);
    const N = nx * nz;
    const g = new Float32Array(N).fill(Infinity);
    const came = new Int32Array(N).fill(-1);
    const closed = new Uint8Array(N);
    const heap = new MinHeap();
    const h = (i: number, j: number) => {
      const dx = Math.abs(i - gi), dz = Math.abs(j - gj);
      return Math.max(dx, dz) + 0.4142 * Math.min(dx, dz);
    };
    const s = sj * nx + si;
    const goalK = gj * nx + gi;
    g[s] = 0;
    heap.push(s, h(si, sj));
    let iter = 0;
    while (heap.size && iter++ < 40000) {
      const k = heap.pop();
      if (k === goalK) break;
      if (closed[k]) continue;
      closed[k] = 1;
      const i = k % nx, j = (k / nx) | 0;
      for (let di = -1; di <= 1; di++) for (let dj = -1; dj <= 1; dj++) {
        if (!di && !dj) continue;
        const ni = i + di, nj = j + dj;
        if (ni < 0 || nj < 0 || ni >= nx || nj >= nz) continue;
        const nk = nj * nx + ni;
        // старт может быть «внутри» (у края постройки) — из него выходить можно
        if (nk !== goalK && !isFree(ni, nj)) continue;
        if (di && dj && (!isFree(i + di, j) || !isFree(i, j + dj))) continue;
        const ng = g[k] + (di && dj ? 1.4142 : 1);
        if (ng < g[nk]) {
          g[nk] = ng;
          came[nk] = k;
          heap.push(nk, ng + h(ni, nj));
        }
      }
    }
    if (came[goalK] < 0 && goalK !== s) return null;
    const raw: Vector3[] = [goal];
    for (let k = came[goalK]; k >= 0 && k !== s; k = came[k]) raw.push(new Vector3(cx(k % nx), 0, cz((k / nx) | 0)));
    raw.reverse();
    // спрямление: из текущей точки — к самой дальней видимой
    const out: Vector3[] = [];
    let cur = from.clone();
    let idx = 0;
    while (idx < raw.length) {
      let far = idx;
      for (let t = raw.length - 1; t > idx; t--) if (this.lineFree(cur, raw[t])) { far = t; break; }
      out.push(raw[far]);
      cur = raw[far];
      idx = far + 1;
    }
    return out;
  }

  private lineFree(a: Vector3, b: Vector3) {
    const d = Math.hypot(b.x - a.x, b.z - a.z);
    const n = Math.max(1, Math.ceil(d / 0.15));
    for (let i = 1; i <= n; i++) {
      const t = i / n;
      if (!this.free(a.x + (b.x - a.x) * t, a.z + (b.z - a.z) * t, this.radius + 0.02)) return false;
    }
    return true;
  }
}

/** двоичная куча для A* */
class MinHeap {
  private k: number[] = [];
  private p: number[] = [];
  get size() {
    return this.k.length;
  }
  push(key: number, pri: number) {
    const k = this.k, p = this.p;
    k.push(key);
    p.push(pri);
    let i = k.length - 1;
    while (i > 0) {
      const up = (i - 1) >> 1;
      if (p[up] <= p[i]) break;
      [k[up], k[i]] = [k[i], k[up]];
      [p[up], p[i]] = [p[i], p[up]];
      i = up;
    }
  }
  pop(): number {
    const k = this.k, p = this.p;
    const top = k[0];
    const lk = k.pop()!, lp = p.pop()!;
    if (k.length) {
      k[0] = lk;
      p[0] = lp;
      let i = 0;
      for (;;) {
        const l = 2 * i + 1, r = l + 1;
        let m = i;
        if (l < k.length && p[l] < p[m]) m = l;
        if (r < k.length && p[r] < p[m]) m = r;
        if (m === i) break;
        [k[m], k[i]] = [k[i], k[m]];
        [p[m], p[i]] = [p[i], p[m]];
        i = m;
      }
    }
    return top;
  }
}
