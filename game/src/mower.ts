// Газонокосильщик (машина пояса 1): состояния, лицо-матрица, подсветка, движущиеся части.
// Договор с моделью — отчёт сборщика к art/export/mower.glb:
//   узлы Body (атлас + свет), Details, Wheel_FL/FR/RL/RR, Blades, MotorCover, Bag, HeadPivot → Head, Face, Antenna;
//   пустышки RearAxle, Sparks, Smoke, ChuteOut, SearchPoint, WeakSpot;
//   материалы Mower (атлас), MowerLight (полоса, кольцо, решётка мотора), MowerFace (стекло, точки 12 × 6 на UV 0–1).
// Лица — картинки 12 × 6 из art/export/mower-faces/ (белая точка горит), игра рисует их точками сама.
import {
  Color3,
  DynamicTexture,
  Matrix,
  Quaternion,
  StandardMaterial,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type Scene,
} from '@babylonjs/core';
import idleUrl from '../../art/export/mower-faces/idle.png?url';
import noticeUrl from '../../art/export/mower-faces/notice.png?url';
import angryUrl from '../../art/export/mower-faces/angry.png?url';
import empUrl from '../../art/export/mower-faces/emp.png?url';
import offUrl from '../../art/export/mower-faces/off.png?url';

export type MowerState = 'idle' | 'notice' | 'angry' | 'emp' | 'off';
export const MOWER_STATES: MowerState[] = ['idle', 'notice', 'angry', 'emp', 'off'];

// Цвета свечения в линейном пространстве, как в Blender: тун-материал переводит их в цвет экрана сам.
const CYAN = new Color3(0.55, 0.95, 1.0); // спокойный, днём
const RED = new Color3(1.0, 0.03, 0.07); // ночью и при тревоге: ≈ #FF2F4C, как красный Надзора в интерфейсе
const WHITE = new Color3(0.85, 0.9, 1.0); // сбой при ЭМИ
const LIGHT_OFF = new Color3(0.26, 0.28, 0.31); // рассеиватель без питания — тёмный, чтобы не читался горящим

const COLS = 12;
const ROWS = 6;
const CELL = 32; // пикселей на точку в текстуре лица (384 × 192, как у запечённого стекла)
const DOT = 0.72; // диаметр точки от шага

type Face = Uint8Array; // 72 клетки, 1 — горит

async function loadFace(url: string): Promise<Face> {
  const img = new Image();
  img.src = url;
  await img.decode();
  const c = document.createElement('canvas');
  c.width = COLS;
  c.height = ROWS;
  const g = c.getContext('2d', { willReadFrequently: true })!;
  g.drawImage(img, 0, 0);
  const d = g.getImageData(0, 0, COLS, ROWS).data;
  const face = new Uint8Array(COLS * ROWS);
  for (let i = 0; i < face.length; i++) face[i] = d[i * 4] > 127 ? 1 : 0;
  return face;
}

export async function loadMowerFaces(): Promise<Record<MowerState, Face>> {
  const [idle, notice, angry, emp, off] = await Promise.all(
    [idleUrl, noticeUrl, angryUrl, empUrl, offUrl].map(loadFace),
  );
  return { idle, notice, angry, emp, off };
}

const gamma = (c: Color3) => new Color3(c.r ** (1 / 2.2), c.g ** (1 / 2.2), c.b ** (1 / 2.2));
const approach = (v: number, to: number, rate: number, dt: number) => v + (to - v) * (1 - Math.exp(-rate * dt));
const DEG = Math.PI / 180;

export class Mower {
  /** Ставить и поворачивать косилку — через него. Вперёд — +z. */
  readonly holder: TransformNode;
  state: MowerState = 'idle';
  /** Куда смотрит голова в состояниях «заметил» и «злится» (мировые координаты). */
  target: Vector3 | null = null;

  private night = false;
  private t = 0;
  private stateT = 0;
  private readonly tilt: TransformNode;
  private readonly node = new Map<string, TransformNode>();
  private readonly baseRot = new Map<TransformNode, Quaternion>();
  private readonly faceTex: DynamicTexture;
  private readonly faceMat: StandardMaterial | null;
  private readonly lightMat: StandardMaterial | null;
  private faceKey = '';

  // плавные величины
  private blade = 0;
  private bladeSpeed = 0; // оборотов в секунду
  private squat = 0; // 0..1 → 0..12°
  private yaw = 0;
  private pitch = 0;
  private droop = 0;
  private empFace: Face;
  private empNext = 0;
  private empBright = 1;
  private wheelL = 0;
  private wheelR = 0;

  constructor(
    scene: Scene,
    meshes: AbstractMesh[],
    nodes: TransformNode[],
    private faces: Record<MowerState, Face>,
  ) {
    for (const n of [...meshes, ...nodes]) this.node.set(n.name, n);
    const root = meshes[0]; // __root__ загрузчика glTF: переводит правую систему координат в левую

    // присед «перед ударом»: наклон всей машины вокруг задней оси, нос вверх
    this.holder = new TransformNode('mowerHolder', scene);
    this.tilt = new TransformNode('mowerTilt', scene);
    this.tilt.parent = this.holder;
    const shift = new TransformNode('mowerShift', scene);
    shift.parent = this.tilt;
    const axle = this.node.get('RearAxle')?.position ?? new Vector3(0, 0.165, -0.255);
    // glTF → пространство держателя: (x, y, z) → (−x, y, z)
    this.tilt.position.set(-axle.x, axle.y, axle.z);
    shift.position.set(axle.x, -axle.y, -axle.z);
    root.parent = shift;

    for (const name of ['Blades', 'HeadPivot', 'Antenna', 'Wheel_FL', 'Wheel_FR', 'Wheel_RL', 'Wheel_RR']) {
      const n = this.node.get(name);
      if (n) this.baseRot.set(n, (n.rotationQuaternion ?? Quaternion.FromEulerVector(n.rotation)).clone());
    }

    const matOf = (name: string) =>
      (meshes.find((m) => m.material?.name.startsWith(name + '_'))?.material as StandardMaterial) ?? null;
    this.faceMat = matOf('MowerFace');
    this.lightMat = matOf('MowerLight');

    // лицо: точки рисуем сами поверх запечённого стекла
    this.faceTex = new DynamicTexture('mowerFace', { width: COLS * CELL, height: ROWS * CELL }, scene, false,
      DynamicTexture.TRILINEAR_SAMPLINGMODE, undefined, false);
    this.faceTex.hasAlpha = false;
    if (this.faceMat) {
      this.faceMat.emissiveTexture?.dispose();
      this.faceMat.emissiveTexture = this.faceTex;
      this.faceMat.emissiveColor = Color3.Black();
      this.faceMat.metadata = { glow: Color3.White() };
    }
    if (this.lightMat) {
      // полоса светится одним цветом: текстура не нужна, цвет задаём напрямую
      this.lightMat.emissiveTexture?.dispose();
      this.lightMat.emissiveTexture = null;
      this.lightMat.metadata = { glow: Color3.Black() };
    }
    this.empFace = faces.emp.slice();
    this.apply(0);
  }

  setState(s: MowerState) {
    if (s === this.state) return;
    this.state = s;
    this.stateT = 0;
    const off = s === 'off';
    // остов: крышка мотора и мешок отвалились
    this.node.get('MotorCover')?.setEnabled(!off);
    this.node.get('Bag')?.setEnabled(!off);
  }

  setNight(night: boolean) {
    this.night = night;
  }

  /** Мировая точка из пустышки модели (Sparks, Smoke, ChuteOut, SearchPoint, WeakSpot). */
  point(name: string) {
    const n = this.node.get(name);
    return n ? n.getAbsolutePosition().clone() : null;
  }

  update(dt: number) {
    this.t += dt;
    this.stateT += dt;
    this.apply(dt);
  }

  private apply(dt: number) {
    const s = this.state;
    const t = this.t;
    const alarm = s === 'angry';

    // ---- диск ----
    const spin = { idle: 0.8, notice: 1.4, angry: 3, emp: 0, off: 0 }[s];
    this.bladeSpeed = approach(this.bladeSpeed, spin, spin > this.bladeSpeed ? 4 : 1.2, dt);
    this.blade = (this.blade + this.bladeSpeed * dt * Math.PI * 2) % (Math.PI * 2);
    this.rot('Blades', Vector3.Up(), this.blade);

    // ---- присед перед рывком и дрожь мотора ----
    this.squat = approach(this.squat, alarm ? 1 : 0, alarm ? 14 : 6, dt);
    const shake = alarm ? 0.004 : s === 'idle' || s === 'notice' ? 0.0012 : 0;
    this.tilt.rotation.x = -12 * DEG * this.squat + Math.sin(t * 71) * shake * 0.5;
    this.tilt.rotation.z = Math.sin(t * 53) * shake * 0.5;

    // ---- разворот к цели на месте: колёса левого и правого борта крутятся навстречу ----
    if ((s === 'notice' || s === 'angry') && this.target && this.stateT > (s === 'notice' ? 0.35 : 0)) {
      const p = this.holder.position;
      const want = Math.atan2(this.target.x - p.x, this.target.z - p.z);
      let d = want - this.holder.rotation.y;
      d = Math.atan2(Math.sin(d), Math.cos(d));
      const maxStep = (alarm ? 3.2 : 1.6) * dt;
      const step = Math.abs(d) < 0.02 ? 0 : Math.max(-maxStep, Math.min(maxStep, d * (1 - Math.exp(-6 * dt)) + Math.sign(d) * 0.2 * dt));
      this.holder.rotation.y += step;
      // дуга колеса = угол × полуколея; угол колеса = дуга / радиус (≈ 0,145 м)
      this.wheelL += (step * 0.38) / 0.145;
      this.wheelR -= (step * 0.38) / 0.145;
    }
    this.rot('Wheel_FL', Vector3.Right(), this.wheelL);
    this.rot('Wheel_RL', Vector3.Right(), this.wheelL);
    this.rot('Wheel_FR', Vector3.Right(), this.wheelR);
    this.rot('Wheel_RR', Vector3.Right(), this.wheelR);

    // ---- голова ----
    let yaw = this.yaw;
    let pitch = 0;
    if (s === 'idle') {
      yaw = Math.sin(t * 0.7) * 0.45 + Math.sin(t * 1.9) * 0.08;
    } else if ((s === 'notice' || s === 'angry') && this.target) {
      yaw = this.yawTo(this.target);
      if (s === 'notice' && this.stateT < 0.35) pitch = -8 * DEG * Math.sin((this.stateT / 0.35) * Math.PI); // вздрогнул
    } else if (s === 'emp') {
      yaw = this.yaw + (Math.random() < dt * 6 ? (Math.random() - 0.5) * 0.25 : 0); // дёргается
    } else if (s === 'off') {
      yaw = 0.15;
      pitch = 24 * DEG; // поникла вперёд
    }
    this.yaw = approach(this.yaw, yaw, s === 'emp' ? 30 : s === 'idle' ? 20 : 9, dt);
    this.pitch = approach(this.pitch, pitch, s === 'off' ? 3 : 12, dt);
    this.rot('HeadPivot', Vector3.Up(), this.yaw, Vector3.Right(), this.pitch);

    // ---- антенна: качается, при ЭМИ и в остове свисает ----
    const down = s === 'emp' || s === 'off';
    this.droop = approach(this.droop, down ? 72 * DEG : 0, down ? 5 : 3, dt);
    const sway = down ? 0 : Math.sin(t * 3.1) * 0.06 + (alarm ? Math.sin(t * 23) * 0.05 : 0);
    this.rot('Antenna', Vector3.Right(), this.droop + sway);

    // ---- свет ----
    const col = s === 'emp' ? WHITE : alarm || this.night ? RED : CYAN;
    let lightOn = 1;
    if (alarm) lightOn = Math.sin(this.stateT * Math.PI * 2 * 4) > -0.2 ? 1 : 0; // мигает 4 раза в секунду
    if (s === 'emp') lightOn = Math.random() < 0.06 ? 0.6 : 0; // редкие вспышки сбоя
    if (s === 'off') lightOn = 0;
    if (this.lightMat) {
      this.lightMat.emissiveColor = col.scale(lightOn);
      this.lightMat.diffuseColor = lightOn > 0 ? Color3.Black() : LIGHT_OFF;
      (this.lightMat.metadata.glow as Color3).copyFrom(gamma(col).scale(lightOn));
    }

    // ---- лицо ----
    let face = this.faces[s];
    let bright = 1;
    if (s === 'emp') {
      if (t >= this.empNext) {
        // сбой: точки гаснут и вспыхивают пятнами
        this.empNext = t + 0.06 + Math.random() * 0.1;
        this.empBright = Math.random() < 0.3 ? 0.45 : 1;
        for (let i = 0; i < this.empFace.length; i++) {
          if (Math.random() < 0.18) this.empFace[i] = Math.random() < 0.45 ? 1 : 0;
        }
      }
      face = this.empFace;
      bright = this.empBright;
    } else if (alarm) {
      bright = 0.8 + 0.2 * Math.sin(this.stateT * 25);
    }
    this.drawFace(face, col, bright);
  }

  /** Поворот узла от исходного положения: ось и угол в собственных координатах узла (glTF). */
  private rot(name: string, axis: Vector3, angle: number, axis2?: Vector3, angle2 = 0) {
    const n = this.node.get(name);
    const base = n && this.baseRot.get(n);
    if (!n || !base) return;
    let q = base.multiply(Quaternion.RotationAxis(axis, angle));
    if (axis2) q = q.multiply(Quaternion.RotationAxis(axis2, angle2));
    n.rotationQuaternion = q;
  }

  /** Угол поворота головы к мировой точке, в координатах модели (glTF). */
  private yawTo(world: Vector3) {
    const pivot = this.node.get('HeadPivot');
    if (!pivot) return 0;
    // матрица держателя считается заново: update() может идти без кадра
    const h = Vector3.TransformCoordinates(world, Matrix.Invert(this.holder.computeWorldMatrix(true)));
    // держатель → glTF: (x, y, z) → (−x, y, z); присед на угол головы почти не влияет
    const a = Math.atan2(-h.x - pivot.position.x, h.z - pivot.position.z);
    return Math.max(-1.3, Math.min(1.3, a)); // шея не крутится за спину
  }

  private drawFace(face: Face, col: Color3, bright: number) {
    const key = face.join('') + col.toHexString() + bright.toFixed(2);
    if (key === this.faceKey) return;
    this.faceKey = key;
    const g = this.faceTex.getContext();
    g.fillStyle = '#000';
    g.fillRect(0, 0, COLS * CELL, ROWS * CELL);
    // текстура свечения приходит в шейдер как линейная — пишем линейные значения
    const c = col.scale(bright);
    g.fillStyle = `rgb(${Math.round(c.r * 255)}, ${Math.round(c.g * 255)}, ${Math.round(c.b * 255)})`;
    const r = (CELL * DOT) / 2;
    for (let y = 0; y < ROWS; y++) {
      for (let x = 0; x < COLS; x++) {
        if (!face[y * COLS + x]) continue;
        g.beginPath();
        g.arc((x + 0.5) * CELL, (y + 0.5) * CELL, r, 0, Math.PI * 2);
        g.fill();
      }
    }
    this.faceTex.update(false);
  }
}
