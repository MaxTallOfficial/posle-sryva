// Газонокосильщик (машина пояса 1): состояния, лицо-матрица, подсветка, движущиеся части.
// Договор с моделью — отчёт сборщика к art/export/mower.glb:
//   узлы Body (атлас + свет), Details, Wheel_FL/FR/RL/RR, Blades, MotorCover, Bag, HeadPivot → Head, Face, Antenna;
//   пустышки RearAxle, Sparks, Smoke, ChuteOut, SearchPoint, WeakSpot;
//   материалы Mower (атлас), MowerLight (полоса, кольцо, решётка мотора), MowerFace (стекло, точки 12 × 6 на UV 0–1).
// Лица — картинки 12 × 6 из art/export/mower-faces/ (белая точка горит), игра рисует их точками сама.
import {
  Color3,
  Color4,
  Constants,
  DynamicTexture,
  Matrix,
  MeshBuilder,
  ParticleSystem,
  Quaternion,
  StandardMaterial,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type Mesh,
  type Scene,
} from '@babylonjs/core';
import idleUrl from '../../art/export/mower-faces/idle.png?url';
import noticeUrl from '../../art/export/mower-faces/notice.png?url';
import angryUrl from '../../art/export/mower-faces/angry.png?url';
import empUrl from '../../art/export/mower-faces/emp.png?url';
import offUrl from '../../art/export/mower-faces/off.png?url';
import { rng, softDot } from './fx';

export type MowerState = 'idle' | 'notice' | 'angry' | 'emp' | 'off';
export const MOWER_STATES: MowerState[] = ['idle', 'notice', 'angry', 'emp', 'off'];

// Цвета свечения в линейном пространстве, как в Blender: тун-материал переводит их в цвет экрана сам.
const CYAN = new Color3(0.55, 0.95, 1.0); // спокойный, днём
// Красный — ровный и без ореола (design/Стиль, звук и музыка.md, 3.2 и 5.2); ≈ #FF2F4C, как красный Надзора в интерфейсе
const RED = new Color3(1.0, 0.03, 0.07);
const WHITE = new Color3(0.85, 0.9, 1.0); // сбой при ЭМИ
const LIGHT_OFF = new Color3(0.26, 0.28, 0.31); // рассеиватель без питания — тёмный, чтобы не читался горящим
// слабое место (решётка мотора) — светлее и теплее корпуса, светится, как нагретый мотор (Стиль 4.2); при ЭМИ не гаснет.
// Горячий оранжевый ≈ #FF8A3D, без ореола и с дрожанием: на 30° и дальше и от янтаря Опекуна, и от красного Надзора.
const VENT = new Color3(1.0, 0.25, 0.05);

// Поведение (design/Вылазки и бой.md: «быстрый разгон, медленный разворот»; Стиль 4.3: подготовка — удар — окно)
const TURN = 0.9; // рад/с — медленный разворот: герой обходит косилку сбоку быстрее, чем она поворачивается
const AIM = 0.1; // рад: насколько точно навестись на героя, прежде чем начать подготовку
const WINDUP = 1.0; // с — подготовка к рывку; направление рывка с её начала не меняется
const SQUAT = 14; // градусов — присед на задние колёса (при 16° днище в 1,3 см от земли)
const LANE_LEN = 3.5; // м — полоса пути рывка на земле
const LANE_W = 1.0;
const LANE_FROM = 0.6; // м от центра деки вперёд — откуда начинается полоса
const WHEEL_R = { front: 0.125, rear: 0.165 }; // радиусы колёс по договору модели
const HALF_TRACK = 0.38;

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
/** крен без колеса */
const LEAN = (8 * Math.PI) / 180;
const DEG = Math.PI / 180;
const css = (c: Color3, a = 1) => `rgba(${Math.round(c.r * 255)}, ${Math.round(c.g * 255)}, ${Math.round(c.b * 255)}, ${a})`;

export class Mower {
  /** Ставить и поворачивать косилку — через него. Вперёд — +z. */
  readonly holder: TransformNode;
  state: MowerState = 'idle';
  /** Где герой: на него смотрят и разворачиваются в состояниях «заметил» и «злится» (мировые координаты). */
  target: Vector3 | null = null;

  private night = false;
  private t = 0;
  private stateT = 0;
  private readonly tilt: TransformNode;
  private readonly lean: TransformNode;
  private readonly node = new Map<string, TransformNode>();
  private readonly baseRot = new Map<TransformNode, Quaternion>();
  private readonly faceTex: DynamicTexture;
  private readonly faceMat: StandardMaterial | null;
  private readonly lightMat: StandardMaterial | null;
  private readonly ventMat: StandardMaterial | null;
  private faceKey = '';
  private readonly dead = new Set<number>(); // выгоревшие точки лица

  // подготовка к рывку
  private windT = -1; // < 0 — ещё наводится
  private readonly lane: Mesh;
  private readonly laneFill: Mesh;
  private readonly laneMat: StandardMaterial;
  private readonly laneFillMat: StandardMaterial;
  private readonly sparks: ParticleSystem;
  private readonly empSparks: ParticleSystem;
  private readonly halo: Mesh;
  private readonly haloMat: StandardMaterial;
  private readonly scan: DynamicTexture; // бегущая красная полоса по развёртке MowerLight (U — по периметру)
  // ровный свет полосы — тоже текстурой: если менять «текстура есть / нет», шейдер перестраивается,
  // и в начале подготовки обод на кадр чернеет. Две текстуры меняются местами без перестройки.
  private readonly solid: DynamicTexture;
  private solidKey = '';
  private empBurst = 0;
  private static count = 0;

  // плавные величины
  private blade = 0;
  private bladeSpeed = 0; // оборотов в секунду
  private squat = 0; // 0..1 → 0..SQUAT°
  private yaw = 0;
  private pitch = 0;
  private droop = 0;
  private empFace: Face;
  private empNext = 0;
  private empBright = 1;
  private wheelL = 0;
  private wheelR = 0;
  // сбои «одичавшей» машины: днём родной цвет мигает неровно, ночью рывками перескакивает на красный (Стиль 4.4)
  private glitchNext = 0;
  private glitchOn = false;

  constructor(
    scene: Scene,
    meshes: AbstractMesh[],
    nodes: TransformNode[],
    private faces: Record<MowerState, Face>,
    seed = ++Mower.count * 7919, // у каждого экземпляра свои выгоревшие точки
  ) {
    for (const n of [...meshes, ...nodes]) this.node.set(n.name, n);
    const root = meshes[0]; // __root__ загрузчика glTF: переводит правую систему координат в левую

    // присед «перед ударом»: наклон всей машины вокруг задней оси, нос вверх
    this.holder = new TransformNode('mowerHolder', scene);
    this.tilt = new TransformNode('mowerTilt', scene);
    this.lean = new TransformNode('mowerLean', scene);
    this.lean.parent = this.holder;
    this.tilt.parent = this.lean;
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
    this.ventMat = matOf('MowerVent');

    // лицо: точки рисуем сами поверх запечённого стекла; мип-уровни — чтобы издалека точки не рябили
    this.faceTex = new DynamicTexture('mowerFace', { width: COLS * CELL, height: ROWS * CELL }, scene, true,
      DynamicTexture.TRILINEAR_SAMPLINGMODE, undefined, false);
    this.faceTex.hasAlpha = false;
    if (this.faceMat) {
      this.faceMat.emissiveTexture?.dispose();
      this.faceMat.emissiveTexture = this.faceTex;
      this.faceMat.emissiveColor = Color3.Black();
      this.faceMat.metadata = { glow: Color3.White() };
    }
    // решётка светится одним цветом: текстура не нужна; полоса — всегда через текстуру (см. solid)
    for (const m of [this.lightMat, this.ventMat]) {
      if (!m) continue;
      m.emissiveTexture?.dispose();
      m.emissiveTexture = null;
      m.emissiveColor = Color3.Black();
      m.metadata = { glow: Color3.Black() };
    }
    this.solid = new DynamicTexture('mowerLightSolid', { width: 4, height: 4 }, scene, false,
      DynamicTexture.NEAREST_SAMPLINGMODE, undefined, false);
    if (this.lightMat) this.lightMat.emissiveTexture = this.solid;
    // сканирующая полоса: тусклый красный и яркое пятно на четверть периметра; U бежит по кругу
    this.scan = new DynamicTexture('mowerScan', { width: 256, height: 4 }, scene, false,
      DynamicTexture.BILINEAR_SAMPLINGMODE, undefined, false);
    {
      const g = this.scan.getContext() as CanvasRenderingContext2D;
      const grad = g.createLinearGradient(0, 0, 256, 0);
      const dim = RED.scale(0.5); // тусклая часть не ниже половины: кольцо — главный сигнал на 20 м
      grad.addColorStop(0, css(dim));
      grad.addColorStop(0.55, css(dim));
      grad.addColorStop(0.72, css(RED));
      grad.addColorStop(0.78, css(RED));
      grad.addColorStop(0.95, css(dim));
      grad.addColorStop(1, css(dim));
      g.fillStyle = grad;
      g.fillRect(0, 0, 256, 4);
      this.scan.wrapU = DynamicTexture.WRAP_ADDRESSMODE;
      this.scan.update(false);
    }
    this.empFace = faces.emp.slice();
    const rand = rng(seed);
    const deadCount = 2 + Math.floor(rand() * 2);
    while (this.dead.size < deadCount) this.dead.add(Math.floor(rand() * COLS * ROWS));

    // полоса пути рывка: рамка и заливка, которая растёт от косилки к концу рывка (Стиль 4.3)
    const frame = new DynamicTexture('mowerLaneFrame', { width: 64, height: 256 }, scene, true);
    {
      const g = frame.getContext() as CanvasRenderingContext2D;
      g.clearRect(0, 0, 64, 256);
      g.strokeStyle = css(gamma(RED), 0.9);
      g.lineWidth = 5;
      g.strokeRect(4, 4, 56, 248);
      frame.hasAlpha = true;
      frame.update(false);
    }
    const flat = (name: string, mat: StandardMaterial, w: number, h: number) => {
      const m = MeshBuilder.CreateGround(name, { width: w, height: h }, scene);
      m.parent = this.holder;
      m.material = mat;
      m.isPickable = false;
      m.setEnabled(false);
      return m;
    };
    // без освещения стандартный материал берёт цвет из emissiveColor (× текстура)
    const decal = (name: string) => {
      const m = new StandardMaterial(name, scene);
      m.disableLighting = true;
      m.emissiveColor = Color3.White();
      m.specularColor = Color3.Black();
      m.backFaceCulling = true;
      m.zOffset = -2; // не мерцать с землёй
      return m;
    };
    this.laneMat = decal('mowerLaneFrame');
    this.laneMat.diffuseTexture = frame;
    this.laneMat.useAlphaFromDiffuseTexture = true;
    this.lane = flat('mowerLane', this.laneMat, LANE_W, LANE_LEN);
    this.lane.position.set(0, 0.02, LANE_FROM + LANE_LEN / 2);
    this.laneFillMat = decal('mowerLaneFill');
    this.laneFillMat.emissiveColor = gamma(RED);
    this.laneFillMat.alpha = 0.32;
    this.laneFill = flat('mowerLaneFill', this.laneFillMat, LANE_W - 0.08, LANE_LEN - 0.08);

    // ночью перед мордой на земле — цветное пятно света (Стиль 3.4): картинка, а не настоящий свет
    this.haloMat = decal('mowerHalo');
    this.haloMat.diffuseTexture = softDot('mowerHaloTex', scene, 128);
    this.haloMat.useAlphaFromDiffuseTexture = true;
    this.haloMat.alphaMode = Constants.ALPHA_ADD;
    this.halo = flat('mowerHalo', this.haloMat, 2.2, 1.8);
    this.halo.position.set(0, 0.025, 0.85);
    // шейдеры полосы и пятна собрать заранее: иначе в первой подготовке полоса появится с опозданием на кадр
    this.laneMat.forceCompilation(this.lane);
    this.laneFillMat.forceCompilation(this.laneFill);
    this.haloMat.forceCompilation(this.halo);

    // искры: веером из-под корпуса при подготовке; голубые по корпусу при ЭМИ
    const spark = softDot('mowerSpark', scene, 32);
    this.sparks = new ParticleSystem('mowerSparks', 220, scene);
    this.sparks.particleTexture = spark;
    this.sparks.blendMode = ParticleSystem.BLENDMODE_ADD;
    this.sparks.color1 = new Color4(1, 0.9, 0.55, 1);
    this.sparks.color2 = new Color4(1, 0.62, 0.25, 1);
    this.sparks.colorDead = new Color4(1, 0.4, 0.1, 0);
    this.sparks.minSize = 0.04;
    this.sparks.maxSize = 0.09;
    this.sparks.minLifeTime = 0.1;
    this.sparks.maxLifeTime = 0.24;
    this.sparks.minEmitPower = 1.4;
    this.sparks.maxEmitPower = 2.6;
    this.sparks.minEmitBox = new Vector3(-0.25, 0, -0.05); // по ширине передней кромки
    this.sparks.maxEmitBox = new Vector3(0.25, 0.02, 0.05);
    this.sparks.gravity = new Vector3(0, -9.8, 0);
    this.sparks.emitRate = 0;
    this.sparks.emitter = Vector3.Zero();
    this.sparks.start();

    this.empSparks = new ParticleSystem('mowerEmpSparks', 120, scene);
    this.empSparks.particleTexture = spark;
    this.empSparks.blendMode = ParticleSystem.BLENDMODE_ADD;
    this.empSparks.color1 = new Color4(0.75, 0.9, 1, 1);
    this.empSparks.color2 = new Color4(0.55, 0.75, 1, 1);
    this.empSparks.colorDead = new Color4(0.4, 0.6, 1, 0);
    this.empSparks.minSize = 0.06;
    this.empSparks.maxSize = 0.12;
    this.empSparks.minLifeTime = 0.08;
    this.empSparks.maxLifeTime = 0.2;
    this.empSparks.minEmitPower = 0.4;
    this.empSparks.maxEmitPower = 1.2;
    this.empSparks.createBoxEmitter(new Vector3(-1, 1, -1), new Vector3(1, 2, 1),
      new Vector3(-0.38, 0.1, -0.4), new Vector3(0.38, 0.55, 0.45));
    this.empSparks.emitRate = 0;
    this.empSparks.emitter = Vector3.Zero();
    this.empSparks.start();

    this.apply(0);
  }

  private blind = false;
  /** отлетевшее колесо: катится от машины и ложится плашмя, ступицей вверх */
  private lostWheel: { node: TransformNode; from: Vector3; side: Vector3; q0: Quaternion; q1: Quaternion; t: number } | null = null;

  /** Сломанные узлы (ТЗ одиночной игры, 2): датчик гаснет, колесо отлетает и машина кренится. */
  setBroken(sensor: boolean, drive: boolean) {
    if (sensor !== this.blind) {
      this.blind = sensor;
      if (this.faceTex) this.faceTex.level = sensor ? 0 : 1;
      if (this.faceMat) (this.faceMat.metadata.glow as Color3).copyFrom(sensor ? Color3.Black() : Color3.White());
    }
    if (drive === !!this.lostWheel) return;
    const wheel = this.node.get('Wheel_FL');
    wheel?.setEnabled(!drive);
    if (!drive) {
      this.lostWheel?.node.dispose();
      this.lostWheel = null;
      this.lean.rotationQuaternion = Quaternion.Identity();
      this.lean.position.setAll(0);
      return;
    }
    const node = wheel?.clone('Wheel_off', wheel.parent) as TransformNode | null | undefined;
    if (!node) return;
    node.setEnabled(true);
    node.setParent(null);
    this.holder.computeWorldMatrix(true);
    const toHolder = this.holder.getWorldMatrix().clone().invert();
    const local = (name: string) => {
      const n = this.node.get(name)!;
      n.computeWorldMatrix(true);
      const at = Vector3.TransformCoordinates(n.getAbsolutePosition(), toHolder);
      at.y = 0;
      return at;
    };
    const fl = local('Wheel_FL');
    // наружу — поперёк машины, в сторону этого колеса
    const side = Vector3.TransformNormal(new Vector3(Math.sign(fl.x) || -1, 0, 0), this.holder.getWorldMatrix()).normalize();
    const q0 = node.rotationQuaternion?.clone() ?? Quaternion.FromEulerVector(node.rotation);
    node.rotationQuaternion = q0.clone();
    const flat = new Quaternion();
    Quaternion.FromUnitVectorsToRef(side, Vector3.Up(), flat);
    this.lostWheel = { node, from: node.position.clone(), side, q0, q1: flat.multiply(q0), t: 0 };
    this.leanOn(local('Wheel_RL'), local('Wheel_FR'), fl);
  }

  /** Крен вокруг диагонали двух уцелевших колёс: угол без колеса проседает, противоположный приподнят. */
  private leanOn(a: Vector3, b: Vector3, low: Vector3) {
    const axis = b.subtract(a).normalize();
    const turn = (angle: number) => Quaternion.RotationAxis(axis, angle);
    const after = (q: Quaternion, p: Vector3) => {
      const out = new Vector3();
      p.subtract(a).rotateByQuaternionToRef(q, out);
      return out.addInPlace(a);
    };
    const q = after(turn(LEAN), low).y < 0 ? turn(LEAN) : turn(-LEAN);
    this.lean.rotationQuaternion = q;
    this.lean.position.copyFrom(after(q, Vector3.Zero())); // поворот вокруг точки a, а не начала координат
  }

  private rollWheel(dt: number) {
    const w = this.lostWheel;
    if (!w || w.t >= 1) return;
    w.t = Math.min(1, w.t + dt / 0.8);
    w.node.position.copyFrom(w.from.add(w.side.scale(0.9 * w.t)));
    // подпрыгнуло и легло
    w.node.position.y = w.from.y * (1 - w.t) + Math.sin(Math.PI * w.t) * 0.35;
    Quaternion.SlerpToRef(w.q0, w.q1, w.t, w.node.rotationQuaternion!);
    // лежит на земле, а не в ней и не над ней
    if (w.t === 1) {
      w.node.computeWorldMatrix(true);
      w.node.position.y -= w.node.getHierarchyBoundingVectors(true).min.y;
    }
  }

  setState(s: MowerState) {
    if (s === this.state) return;
    this.state = s;
    this.stateT = 0;
    this.windT = -1;
    const off = s === 'off';
    // остов: крышка мотора и мешок отвалились
    this.node.get('MotorCover')?.setEnabled(!off);
    this.node.get('Bag')?.setEnabled(!off);
  }

  setNight(night: boolean) {
    if (night === this.night) return;
    this.night = night;
    this.glitchOn = night; // ночью сразу красный, потом срывы на родной цвет
    this.glitchNext = this.t + 0.5;
  }

  /** Мировая точка из пустышки модели (Sparks, Smoke, ChuteOut, SearchPoint, WeakSpot). */
  point(name: string) {
    const n = this.node.get(name);
    if (!n) return null;
    n.computeWorldMatrix(true);
    return n.getAbsolutePosition().clone();
  }

  update(dt: number) {
    this.t += dt;
    this.stateT += dt;
    this.apply(dt);
    this.rollWheel(dt);
  }

  private apply(dt: number) {
    const s = this.state;
    const t = this.t;
    const alarm = s === 'angry';

    // ---- разворот к цели на месте: колёса левого и правого борта крутятся навстречу ----
    // «заметил»: пауза узнавания 0,35 с, потом медленный разворот. «злится»: наводится, затем подготовка,
    // и направление рывка больше не меняется — от полосы можно уйти шагом в сторону.
    const turning = this.target && ((s === 'notice' && this.stateT > 0.35) || (alarm && this.windT < 0));
    if (turning && this.target) {
      const p = this.holder.position;
      const want = Math.atan2(this.target.x - p.x, this.target.z - p.z);
      const d = Math.atan2(Math.sin(want - this.holder.rotation.y), Math.cos(want - this.holder.rotation.y));
      const step = Math.sign(d) * Math.min(Math.abs(d), TURN * dt);
      this.holder.rotation.y += step;
      this.wheelL += (step * HALF_TRACK) / 1; // делим на радиус ниже
      this.wheelR -= (step * HALF_TRACK) / 1;
      if (alarm && Math.abs(d) < AIM) this.windT = 0;
    }
    if (alarm && this.windT >= 0) this.windT += dt;
    const windup = alarm && this.windT >= 0;
    // дуга колеса = угол разворота × полуколея; угол колеса = дуга / радиус своей оси
    this.rot('Wheel_FL', Vector3.Right(), this.wheelL / WHEEL_R.front);
    this.rot('Wheel_FR', Vector3.Right(), this.wheelR / WHEEL_R.front);
    this.rot('Wheel_RL', Vector3.Right(), this.wheelL / WHEEL_R.rear);
    this.rot('Wheel_RR', Vector3.Right(), this.wheelR / WHEEL_R.rear);

    // ---- диск ----
    const spin = { idle: 0.8, notice: 1.4, angry: windup ? 3 : 1.8, emp: 0, off: 0 }[s];
    this.bladeSpeed = approach(this.bladeSpeed, spin, spin > this.bladeSpeed ? 4 : 1.2, dt);
    this.blade = (this.blade + this.bladeSpeed * dt * Math.PI * 2) % (Math.PI * 2);
    this.rot('Blades', Vector3.Up(), this.blade);

    // ---- присед на задние колёса и дрожь мотора ----
    this.squat = approach(this.squat, windup ? 1 : 0, windup ? 14 : 6, dt);
    const shake = windup ? 0.005 : s === 'idle' || s === 'notice' || alarm ? 0.0012 : 0;
    this.tilt.rotation.x = -SQUAT * DEG * this.squat + Math.sin(t * 71) * shake * 0.5;
    this.tilt.rotation.z = Math.sin(t * 53) * shake * 0.5;

    // ---- полоса пути рывка и искры ----
    const fill = windup ? Math.min(1, this.windT / WINDUP) : 0;
    this.lane.setEnabled(windup);
    this.laneFill.setEnabled(windup && fill > 0.01);
    if (windup) {
      const len = (LANE_LEN - 0.08) * fill;
      this.laneFill.scaling.z = Math.max(fill, 0.001);
      this.laneFill.position.set(0, 0.021, LANE_FROM + 0.04 + len / 2);
      // полная полоса — удар вот-вот: заливка пульсирует
      this.laneFillMat.alpha = fill < 1 ? 0.32 : 0.3 + 0.18 * (0.5 + 0.5 * Math.sin(this.windT * 18));
    }
    const sp = this.point('Sparks');
    if (sp) (this.sparks.emitter as Vector3).copyFrom(sp);
    this.sparks.emitRate = windup ? 260 : 0;
    if (windup) {
      const m = this.holder.computeWorldMatrix(true);
      this.sparks.direction1 = Vector3.TransformNormal(new Vector3(-2.4, 0.7, -0.8), m);
      this.sparks.direction2 = Vector3.TransformNormal(new Vector3(2.4, 1.6, 0.9), m);
    }
    const empOn = s === 'emp';
    (this.empSparks.emitter as Vector3).copyFrom(this.holder.position);
    // ровный треск: 4–6 вспышек в секунду по 6–10 искр
    this.empSparks.emitRate = 0;
    if (empOn && t >= this.empBurst) {
      this.empBurst = t + 0.16 + Math.random() * 0.09;
      this.empSparks.manualEmitCount = 6 + Math.floor(Math.random() * 5);
    }

    // ---- голова ----
    let yaw = this.yaw;
    let pitch = 0;
    if (s === 'idle') {
      yaw = Math.sin(t * 0.7) * 0.45 + Math.sin(t * 1.9) * 0.08;
    } else if ((s === 'notice' || alarm) && this.target) {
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
    const sway = down ? 0 : Math.sin(t * 3.1) * 0.06 + (windup ? Math.sin(t * 23) * 0.05 : 0);
    this.rot('Antenna', Vector3.Right(), this.droop + sway);

    // ---- цвет глаз и полосы ----
    if (t >= this.glitchNext) {
      const r = Math.random();
      if (this.night) {
        this.glitchOn = !this.glitchOn; // true — красный
        this.glitchNext = t + (this.glitchOn ? 0.6 + r * 2.2 : 0.08 + r * 0.45);
      } else {
        this.glitchOn = !this.glitchOn; // true — провал яркости
        this.glitchNext = t + (this.glitchOn ? 0.04 + r * 0.1 : 1.2 + r * 3.5);
      }
    }
    let col = CYAN;
    let lightOn = 1;
    let bright = 1;
    let dot = DOT;
    if (alarm) {
      col = RED; // ровный
      if (windup && this.windT < 0.25) dot = 0.95; // глаз вспыхивает в начале подготовки: точки крупнее
    } else if (s === 'emp') {
      col = WHITE;
      lightOn = Math.random() < 0.06 ? 0.6 : 0; // редкие вспышки сбоя
    } else if (s === 'off') {
      lightOn = 0;
    } else {
      if (this.night) col = this.glitchOn ? RED : CYAN;
      else if (this.glitchOn) lightOn = bright = 0.35;
      if (s === 'notice' && this.stateT < 0.2) { bright = 2; dot = 0.92; } // вспышка: заметил
    }
    const red = col === RED;
    if (this.lightMat) {
      // в подготовке к рывку: 0,15 с весь обод и кольцо горят полным красным (вспышка), потом красный бежит полосой
      // по периметру деки и по кольцу (Стиль 5.2: «бегает сканирующей полосой»)
      const scanning = windup && this.windT > 0.15;
      const tex = scanning ? this.scan : this.solid;
      if (this.lightMat.emissiveTexture !== tex) this.lightMat.emissiveTexture = tex;
      if (scanning) this.scan.uOffset = -(this.windT - 0.15) * 1.6;
      else this.fillSolid(col.scale(lightOn));
      this.lightMat.diffuseColor = lightOn > 0 ? Color3.Black() : LIGHT_OFF;
      // ореол: у красного нет; у остальных цвет уже в текстуре
      (this.lightMat.metadata.glow as Color3).copyFrom(red || lightOn <= 0 ? Color3.Black() : Color3.White());
    }
    if (this.ventMat) {
      // нагретый металл слегка дрожит; ореола нет — он примета янтаря Опекуна
      const v = s === 'off' ? 0 : 0.88 + 0.12 * Math.sin(t * 13.7) * Math.sin(t * 5.3);
      this.ventMat.emissiveColor = VENT.scale(v);
      this.ventMat.diffuseColor = v > 0 ? Color3.Black() : LIGHT_OFF;
    }
    if (this.faceMat) (this.faceMat.metadata.glow as Color3).copyFrom(red ? Color3.Black() : Color3.White());

    // пятно на земле — только ночью и только когда глаза горят
    const haloK = this.night && s !== 'off' ? lightOn * (s === 'emp' ? 1 : 0.55) : 0;
    this.halo.setEnabled(haloK > 0.01);
    this.haloMat.emissiveColor = gamma(col).scale(haloK);

    // ---- лицо ----
    let face = this.faces[s];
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
    }
    this.drawFace(face, col, bright, dot);
  }

  /** Ровный цвет полосы (линейный — как всё свечение в тун-материале). Перерисовывается только при смене. */
  private fillSolid(c: Color3) {
    const key = c.toHexString();
    if (key === this.solidKey) return;
    this.solidKey = key;
    const g = this.solid.getContext() as CanvasRenderingContext2D;
    g.fillStyle = css(new Color3(Math.min(1, c.r), Math.min(1, c.g), Math.min(1, c.b)));
    g.fillRect(0, 0, 4, 4);
    this.solid.update(false);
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

  private drawFace(face: Face, col: Color3, bright: number, dot: number) {
    const key = face.join('') + col.toHexString() + bright.toFixed(2) + dot;
    if (key === this.faceKey) return;
    this.faceKey = key;
    const g = this.faceTex.getContext();
    g.fillStyle = '#000';
    g.fillRect(0, 0, COLS * CELL, ROWS * CELL);
    // текстура свечения приходит в шейдер как линейная — пишем линейные значения
    const c = col.scale(bright);
    g.fillStyle = `rgb(${Math.round(Math.min(1, c.r) * 255)}, ${Math.round(Math.min(1, c.g) * 255)}, ${Math.round(Math.min(1, c.b) * 255)})`;
    const r = (CELL * dot) / 2;
    for (let y = 0; y < ROWS; y++) {
      for (let x = 0; x < COLS; x++) {
        const i = y * COLS + x;
        if (!face[i] || this.dead.has(i)) continue;
        g.beginPath();
        g.arc((x + 0.5) * CELL, (y + 0.5) * CELL, r, 0, Math.PI * 2);
        g.fill();
      }
    }
    this.faceTex.update(false);
  }
}
