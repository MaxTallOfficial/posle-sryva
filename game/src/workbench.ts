// Верстак (убежище): сломан → починка за 2 с под облаком пыли → ур. 1; крафт у тисков; ящик прежнего хозяина.
// Договор с моделями — отчёт сборщика к art/export/workbench_0.glb, workbench_1.glb, toolbox_old.glb:
//   верстак: Body, Details, roof (шарнир на верху правого столба), vise_jaw (едет вдоль своей Z, открывать в +Z,
//   ход до 0,1 м) → vise_screw (вращается вокруг своей Z), workpiece (только ур. 1: заготовка в тисках во время крафта);
//   пустышки use, bubble, vise, fx_work, out_top, fx_dust. Фасад — +Z glTF (к камере).
//   ящик: Body, Details, lid (шарнир на заднем верхнем крае, открыть — −108° вокруг локальной X); пустышки use, loot.
// Сценарий — design/Каталог станков и предметов.md, 2.2 «Верстак»; ТЗ убежища, шаг 2 обучения.
import {
  Color4,
  ParticleSystem,
  Quaternion,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type Scene,
} from '@babylonjs/core';
import { curl, softDot } from './fx';

export interface Asset {
  meshes: AbstractMesh[];
  transformNodes: TransformNode[];
}

const REPAIR = 2; // с — починка под облаком пыли (каталог 2.2)
const SWAP_AT = 0.9; // с — когда под пылью подменяется модель
const JAW_OPEN = 0.035; // м — насколько разведены губки тисков без заготовки
const SCREW_TURNS = 1.3; // оборота рукояти, чтобы зажать заготовку (за ~1 с)
const HANDS = 2.5; // с — «работа у стола» руками героя; дальше крафт идёт по таймеру, заготовка просто зажата
const LID_OPEN = -108 * (Math.PI / 180);

const approach = (v: number, to: number, rate: number, dt: number) => v + (to - v) * (1 - Math.exp(-rate * dt));

class Level {
  readonly root: AbstractMesh;
  readonly node = new Map<string, TransformNode>();
  readonly jawBase: Vector3 | null;
  readonly screwBase: Quaternion | null;
  constructor(asset: Asset, parent: TransformNode) {
    this.root = asset.meshes[0];
    this.root.parent = parent;
    for (const n of [...asset.meshes, ...asset.transformNodes]) this.node.set(n.name, n);
    this.jawBase = this.node.get('vise_jaw')?.position.clone() ?? null;
    const screw = this.node.get('vise_screw');
    this.screwBase = screw ? (screw.rotationQuaternion ?? Quaternion.Identity()).clone() : null;
  }
  setEnabled(on: boolean) {
    this.root.setEnabled(on);
  }
  /** Мировая точка пустышки. */
  point(name: string) {
    const n = this.node.get(name);
    if (!n) return null;
    n.computeWorldMatrix(true);
    return n.getAbsolutePosition().clone();
  }
}

export class Workbench {
  /** Ставить и поворачивать верстак — через него. Фасад смотрит в +z держателя. */
  readonly holder: TransformNode;
  /** Ящик прежнего хозяина: держатель внутри держателя верстака. */
  readonly boxHolder: TransformNode;
  level: 0 | 1 = 0;
  crafting = false;

  private readonly lv: [Level, Level];
  private readonly box: Level;
  private readonly lidBase: Quaternion | null;
  private repairT = -1;
  private craftT = 0;
  private jaw = JAW_OPEN;
  private screw = 0;
  private lid = 0;
  private lidTarget = 0;
  private readonly dust: ParticleSystem;
  private readonly chips: ParticleSystem;
  private chipNext = 0;

  constructor(scene: Scene, broken: Asset, fixed: Asset, toolbox: Asset) {
    this.holder = new TransformNode('workbenchHolder', scene);
    this.lv = [new Level(broken, this.holder), new Level(fixed, this.holder)];
    this.boxHolder = new TransformNode('toolboxHolder', scene);
    this.boxHolder.parent = this.holder;
    this.box = new Level(toolbox, this.boxHolder);
    const lid = this.box.node.get('lid');
    this.lidBase = lid ? (lid.rotationQuaternion ?? Quaternion.Identity()).clone() : null;

    const puff = softDot('benchPuff', scene, 64);
    // пыль при починке: крупные мягкие клубы, медленно поднимаются и тают
    this.dust = new ParticleSystem('benchDust', 160, scene);
    this.dust.particleTexture = puff;
    this.dust.blendMode = ParticleSystem.BLENDMODE_STANDARD;
    this.dust.color1 = new Color4(0.8, 0.73, 0.62, 1);
    this.dust.color2 = new Color4(0.7, 0.63, 0.53, 1);
    this.dust.colorDead = new Color4(0.74, 0.68, 0.6, 0);
    this.dust.minSize = 1.2;
    this.dust.maxSize = 2.2;
    this.dust.minLifeTime = 0.8;
    this.dust.maxLifeTime = 1.4;
    this.dust.minEmitPower = 0.3;
    this.dust.maxEmitPower = 0.9;
    this.dust.minAngularSpeed = -1;
    this.dust.maxAngularSpeed = 1;
    // облако от земли до ~2,9 м и по всей ширине верстака с навесом: к подмене модели силуэт закрыт целиком
    this.dust.createBoxEmitter(new Vector3(-1, 0.4, -1), new Vector3(1, 1.2, 1),
      new Vector3(-1.7, -1.0, -1.4), new Vector3(1.7, 1.7, 1.2));
    this.dust.renderingGroupId = 1; // поверх модели: навес не торчит над облаком
    this.dust.emitRate = 0;
    this.dust.emitter = Vector3.Zero();
    this.dust.start();

    // стружка из-под рук: завитки 8–12 см, темнее столешницы и пара светлых, всплесками в ритм движений
    this.chips = new ParticleSystem('benchChips', 60, scene);
    this.chips.particleTexture = curl('benchCurl', scene);
    this.chips.blendMode = ParticleSystem.BLENDMODE_STANDARD;
    this.chips.color1 = new Color4(0.66, 0.45, 0.25, 1); // ≈ #A8743F
    this.chips.color2 = new Color4(0.93, 0.8, 0.58, 1);
    this.chips.colorDead = new Color4(0.66, 0.45, 0.25, 0.6);
    this.chips.minSize = 0.08;
    this.chips.maxSize = 0.12;
    this.chips.minLifeTime = 0.35;
    this.chips.maxLifeTime = 0.6;
    this.chips.minEmitPower = 0.8;
    this.chips.maxEmitPower = 1.6;
    this.chips.minAngularSpeed = -8;
    this.chips.maxAngularSpeed = 8;
    this.chips.direction1 = new Vector3(-1, 1.5, -0.5);
    this.chips.direction2 = new Vector3(1, 2.5, 1);
    this.chips.gravity = new Vector3(0, -9.8, 0);
    this.chips.emitRate = 0;
    this.chips.emitter = Vector3.Zero();
    this.chips.start();

    this.applyLevel();
    this.update(0);
  }

  /** Все сетки: для теней. */
  get meshes(): AbstractMesh[] {
    return [...this.lv[0].node.values(), ...this.lv[1].node.values()].filter(
      (n): n is AbstractMesh => 'getTotalVertices' in n,
    );
  }
  /** Сетки ящика. */
  get boxMeshes(): AbstractMesh[] {
    return [...this.box.node.values()].filter((n): n is AbstractMesh => 'getTotalVertices' in n);
  }

  /** Починить: пыль 2 с, под ней сломанный верстак сменяется ур. 1. */
  repair() {
    if (this.level === 1 || this.repairT >= 0) return;
    this.repairT = 0;
  }

  /** Вернуть в разруху (для проверки): верстак сломан, ящик закрыт. */
  breakDown() {
    this.repairT = -1;
    this.level = 0;
    this.crafting = false;
    this.lidTarget = 0;
    this.applyLevel();
  }

  /** Ящик прежнего хозяина открывают отдельным действием (ТЗ, шаг 2: удержать 1 с у точки use ящика). */
  get boxOpen() {
    return this.lidTarget > 0.5;
  }

  /** Крафт: первые 2,5 с — «работа у стола» (винт, стружка), дальше по таймеру — заготовка просто зажата. */
  setCraft(on: boolean) {
    if (this.level !== 1) on = false;
    if (on === this.crafting) return;
    this.crafting = on;
    this.craftT = 0;
  }

  setToolbox(open: boolean) {
    this.lidTarget = open ? 1 : 0;
  }

  update(dt: number) {
    // ---- починка ----
    let dustOn = false;
    if (this.repairT >= 0) {
      this.repairT += dt;
      dustOn = this.repairT < REPAIR - 0.5;
      if (this.level === 0 && this.repairT >= SWAP_AT) {
        this.level = 1;
        this.applyLevel();
      }
      if (this.repairT >= REPAIR) this.repairT = -1;
    }
    const dp = this.lv[1].point('fx_dust') ?? this.holder.position;
    (this.dust.emitter as Vector3).copyFrom(dp);
    // самый густой клуб — к моменту подмены модели, потом редеет
    const k = this.repairT < SWAP_AT ? 1 : Math.max(0.25, 1 - (this.repairT - SWAP_AT) / (REPAIR - SWAP_AT));
    this.dust.emitRate = dustOn ? 320 * k : 0;

    // ---- тиски и заготовка ----
    const L = this.lv[this.level];
    if (this.crafting) this.craftT += dt;
    // заготовку зажимают примерно за 1 с: губка подъезжает, рукоять делает чуть больше оборота
    this.jaw = approach(this.jaw, this.crafting ? 0 : JAW_OPEN, 3.5, dt);
    this.screw = (1 - this.jaw / JAW_OPEN) * SCREW_TURNS * Math.PI * 2;
    const jaw1 = this.lv[1].node.get('vise_jaw');
    if (jaw1 && this.lv[1].jawBase) jaw1.position.set(this.lv[1].jawBase.x, this.lv[1].jawBase.y, this.lv[1].jawBase.z + this.jaw);
    const screw = this.lv[1].node.get('vise_screw');
    if (screw && this.lv[1].screwBase) {
      screw.rotationQuaternion = this.lv[1].screwBase.multiply(Quaternion.RotationAxis(new Vector3(0, 0, 1), this.screw));
    }
    this.lv[1].node.get('workpiece')?.setEnabled(this.crafting);
    const wp = L.point('fx_work');
    if (wp) (this.chips.emitter as Vector3).copyFrom(wp);
    // руки у стола: стружка всплесками 2–3 раза в секунду; на таймере ничего не летит
    this.chips.emitRate = 0;
    const hands = this.crafting && this.craftT > 0.9 && this.craftT < HANDS;
    if (hands && this.craftT >= this.chipNext) {
      this.chipNext = this.craftT + 0.35 + Math.random() * 0.15;
      this.chips.manualEmitCount = 3 + Math.floor(Math.random() * 3);
    }
    if (!this.crafting) this.chipNext = 0;

    // ---- крышка ящика ----
    this.lid = approach(this.lid, this.lidTarget, 5, dt);
    const lid = this.box.node.get('lid');
    if (lid && this.lidBase) {
      lid.rotationQuaternion = this.lidBase.multiply(Quaternion.RotationAxis(new Vector3(1, 0, 0), LID_OPEN * this.lid));
    }
  }

  /** Мировая точка пустышки текущего уровня (use, bubble, vise, fx_work, out_top). */
  point(name: string) {
    return this.lv[this.level].point(name);
  }

  private applyLevel() {
    this.lv[0].setEnabled(this.level === 0);
    this.lv[1].setEnabled(this.level === 1);
    this.lv[1].node.get('workpiece')?.setEnabled(this.crafting);
  }
}
