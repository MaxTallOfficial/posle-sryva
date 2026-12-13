// Тело героя: девушка или мужчина (art/export/hero_female.glb, hero_male.glb), анимации и предметы в гнёздах.
// Договор о сетках, костях, гнёздах и клипах — шапка art/source/hero/export_hero.py.
import { RUN_SPEED, gaitCycles, gaitPhase, runShare } from './sim/gait';
import {
  ImportMeshAsync,
  LoadAssetContainerAsync,
  Quaternion,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type AnimationGroup,
  type AssetContainer,
  type Scene,
} from '@babylonjs/core';
import { footStep } from './sound';
import { aimNode, twoBone } from './ik';
import femaleUrl from '../../art/export/hero_female.glb?url';
import maleUrl from '../../art/export/hero_male.glb?url';

export type HeroId = 'female' | 'male';
export const HERO_IDS: HeroId[] = ['female', 'male'];
const URLS: Record<HeroId, string> = { female: femaleUrl, male: maleUrl };
const smooth = (u: number) => u * u * (3 - 2 * u);
/** где боёк инструмента в момент удара клипа, м над землёй (замер 2026-12-10) */
const STRIKE_HEAD: Record<string, number> = { chop_down: 0.3, pick_strike: 0.4, pick_pry: 0.55 };
/** клипса фонаря от гнезда chest_r: вверх на лямку и вперёд, чтобы коробка батареи легла на грудь, а не в неё */
const LANTERN_AT = new Vector3(0, 0.05, 0.075);
const FADE = 0.14; // переход между клипами, с
const FADE_MOVE = 0.22; // стойка ↔ бег мягче: шаг не обрывается
const LEAN_TURN = 0.035; // наклон в повороте, рад на рад/с
const LEAN_MAX = 0.12; // не больше ~7°

export interface ClipInfo {
  dur: number;
  loop: boolean;
  /** секунда удара или события: звук, искры, результат */
  hit?: number;
  /** что должно быть в руках */
  tool?: 'axe' | 'shovel' | 'gun' | 'rifle' | 'one';
}

/** что сцена делает с новыми и уходящими сетками */
export interface SceneHooks {
  /** материалы glTF → тун-материалы */
  toonify(meshes: AbstractMesh[]): void;
  /** тени и контур */
  add(meshes: AbstractMesh[]): void;
  remove(meshes: AbstractMesh[]): void;
}

type Place = 'hand' | 'stow';
interface Held { name: string; node: TransformNode; place: Place; meshes: AbstractMesh[] }

export class HeroModel {
  readonly clips: Record<string, ClipInfo>;
  private weights = new Map<string, number>();
  private once: { name: string; left: number; total: number; hit: number; speed: number; onHit?: () => void; done?: () => void; touch?: Vector3; strike?: number; t: number; onSwing?: () => void; swing: number } | null = null;
  /** заморозка в момент удара (отдача), с */
  private stopT = 0;
  private held: Held | null = null;
  private lantern: { node: TransformNode; light: TransformNode; meshes: AbstractMesh[] } | null = null;
  private moving = false;
  private group = 0;

  private lean = { side: 0, fwd: 0, speed: 0 };

  private constructor(
    readonly id: HeroId,
    /** узел наклона: под ним вся модель; наклон в повороте и при разгоне */
    readonly pivot: TransformNode,
    readonly root: AbstractMesh,
    readonly meshes: AbstractMesh[],
    private nodes: Map<string, TransformNode>,
    private anims: Map<string, AnimationGroup>,
    private hooks: SceneHooks,
  ) {
    const extras = (nodes.get('hero')?.metadata as { gltf?: { extras?: { clips?: string } } } | null)?.gltf?.extras;
    this.clips = JSON.parse(extras?.clips ?? '{}') as Record<string, ClipInfo>;
    for (const a of anims.values()) a.stop();
    this.start('idle', 1);
    for (const name of ['foot.L', 'foot.R']) {
      const node = nodes.get(name);
      if (!node) continue;
      node.computeWorldMatrix(true);
      this.feet.push({ node, rest: node.getAbsolutePosition().y - this.pivot.getAbsolutePosition().y, down: true });
    }
    root.getScene().onAfterAnimationsObservable.add(() => { this.reachIk(); this.steps(); });
  }

  // ---------- руки к вещи ----------
  private ikW = 0;
  /** доля поправки по ходу клипа: подвод к удару, держит, отпускает к концу */
  private ikEnvelope(): number {
    const o = this.once;
    if (!o?.touch && o?.strike === undefined) return 0;
    const c = this.clips[o.name];
    const t = o.t; // прошло, с
    const hit = Number.isFinite(o.hit + t) ? Math.max(0.2, o.hit + t) : o.total * 0.45; // секунда удара от начала
    if (c?.loop) return smooth(Math.min(1, t / 0.35)) * smooth(Math.min(1, o.left / 0.3));
    if (t < hit) return smooth(t / hit);
    // держит после удара, отпускает за последние 70 % остатка
    const fall = Math.max(0.2, (o.total - hit) * 0.7);
    return smooth(Math.min(1, Math.max(0, o.left / fall)));
  }

  /**
   * Удар инструментом по вещи другой высоты: корпус (позвоночник) доворачивается так, чтобы боёк пришёлся в верх цели.
   * Клипы записаны под низкую цель: рубка сверху — лезвие у земли (~0,3 м), кирка — ~0,4, лом — ~0,55.
   */
  private strikeIk(clip: string, top: number, w: number) {
    const head0 = STRIKE_HEAD[clip];
    if (head0 === undefined) return;
    const delta = Math.max(-0.25, Math.min(0.6, top - head0)) * w;
    if (Math.abs(delta) < 0.01) return;
    const spine = this.nodes.get('spine'), hand = this.nodes.get('hand.R');
    if (!spine || !hand) return;
    for (const x of this.root.getChildTransformNodes(false)) x.computeWorldMatrix(true);
    const from = hand.getAbsolutePosition().clone();
    aimNode(spine, from, from.add(new Vector3(0, delta, 0)), 1);
  }

  private reachIk() {
    const o = this.once;
    const want = this.ikEnvelope();
    this.ikW += (want - this.ikW) * 0.5;
    if (!o || this.ikW < 0.01) return;
    const n = (k: string) => this.nodes.get(k)!;
    if (o.strike !== undefined) return this.strikeIk(o.name, o.strike, this.ikW);
    if (!o.touch) return;
    const w = this.ikW, T = o.touch;
    const hips = n('hips'), handR = n('hand.R'), handL = n('hand.L');
    if (!hips || !handR || !handL) return;
    this.pivot.computeWorldMatrix(true);
    const fwd = Vector3.TransformNormal(Vector3.Forward(), this.pivot.getWorldMatrix()).normalize();
    const right = Vector3.Cross(Vector3.Up(), fwd).normalize();
    const all = this.root.getChildTransformNodes(false);
    for (const x of all) x.computeWorldMatrix(true);
    // 1. низкая вещь — таз ниже, ступни на месте
    // стоя руки достают до ~0,8 м (стол, верстак); ниже — приседает, до земли — глубже
    const drop = Math.min(0.4, Math.max(0, (0.82 - T.y) * 0.75)) * w;
    if (drop > 0.005) {
      const feet = (['L', 'R'] as const).map((s) => n('foot.' + s).getAbsolutePosition().clone());
      const parent = hips.parent as TransformNode;
      const inv = parent.getWorldMatrix().clone().invert();
      hips.position.addInPlace(Vector3.TransformNormal(new Vector3(0, -drop, 0), inv));
      for (const x of all) x.computeWorldMatrix(true);
      (['L', 'R'] as const).forEach((s, i) => {
        twoBone(n('thigh.' + s), n('shin.' + s), n('foot.' + s), feet[i], 1, [n('thigh.' + s), n('shin.' + s), n('foot.' + s)], fwd);
      });
    }
    // 2. руки: обе к вещи по бокам точки касания, локти вниз и в стороны
    const arm = (s: 'L' | 'R', at: Vector3) => {
      const chain = [n('upper_arm.' + s), n('forearm.' + s), n('forearm_twist.' + s), n('hand.' + s)];
      if (chain.some((x) => !x)) return;
      const pole = new Vector3(0, -1, 0).addInPlace(right.scale(s === 'R' ? 0.6 : -0.6));
      twoBone(chain[0], chain[1], chain[3], at, w, chain, pole);
    };
    arm('R', T.add(right.scale(0.11)));
    arm('L', T.subtract(right.scale(0.11)));
  }

  static async load(scene: Scene, id: HeroId, parent: TransformNode, hooks: SceneHooks) {
    const a = await ImportMeshAsync(URLS[id], scene, { pluginExtension: '.glb' });
    const pivot = new TransformNode('heroLean', scene);
    pivot.parent = parent;
    a.meshes[0].parent = pivot;
    hooks.toonify(a.meshes);
    hooks.add(a.meshes);
    const nodes = new Map<string, TransformNode>();
    for (const n of [...a.transformNodes, ...a.meshes]) nodes.set(n.name, n);
    // рамка кожи считается по позе покоя: в приседе и замахе герой выходит за неё и мог бы пропасть из кадра
    for (const m of a.meshes) m.alwaysSelectAsActiveMesh = true;
    return new HeroModel(id, pivot, a.meshes[0], a.meshes, nodes, new Map(a.animationGroups.map((g) => [g.name, g])), hooks);
  }

  /** гнездо: hand_r, hand_r_gun, hand_l, back_tool, back_gun, hip_r, hip_l, chest_r, pack, head_top */
  socket(name: string) {
    const n = this.nodes.get(name);
    if (!n) throw new Error('у героя нет гнезда ' + name);
    return n;
  }

  /** телосложение: −1 худощавое … 0 … 1 крупное */
  setBuild(v: number) {
    for (const m of this.meshes) {
      const t = m.morphTargetManager;
      if (!t) continue;
      for (let i = 0; i < t.numTargets; i++) {
        const k = t.getTarget(i);
        k.influence = k.name === 'build_wide' ? Math.max(0, v) : Math.max(0, -v);
      }
    }
  }

  // ---------- анимации ----------
  private start(name: string, weight: number) {
    const a = this.anims.get(name);
    if (!a) return;
    a.start(this.clips[name]?.loop ?? true, 1, a.from, a.to);
    a.setWeightForAllAnimatables(weight);
    this.matchStep(name, a); // после веса: прыжок на кадр с полной силой дёргал бы ногу
    this.weights.set(name, weight);
  }

  /** шаг и бег — в одной фазе ног: новый подхватывает ход с той же ноги */
  private matchStep(name: string, a: AnimationGroup) {
    if (name !== 'walk' && name !== 'run') return;
    const other = this.anims.get(name === 'walk' ? 'run' : 'walk');
    const at = other?.isStarted ? other.animatables[0]?.masterFrame : undefined;
    if (other && at !== undefined) a.goToFrame(a.from + gaitPhase(name, (at - other.from) / (other.to - other.from)) * (a.to - a.from));
  }

  /** сыграть клип один раз (петлю — repeat раз) и вернуться к стойке или бегу */
  /** touch — точка вещи, к которой тянутся руки (ik.ts touchPoint); без неё клип как есть */
  play(name: string, opts: { repeat?: number; speed?: number; onHit?: () => void; onSwing?: () => void; done?: () => void; touch?: Vector3 | null; strike?: number | null } = {}) {
    const c = this.clips[name];
    if (!c || !this.anims.has(name)) throw new Error('нет клипа ' + name);
    const speed = opts.speed ?? 1;
    this.weights.delete(name);
    this.start(name, 0.001);
    this.anims.get(name)!.speedRatio = speed;
    const left = (c.dur * (c.loop ? opts.repeat ?? 1 : 1)) / speed;
    this.once = { name, left, total: left, hit: (c.hit ?? Infinity) / speed, speed, onHit: opts.onHit, done: opts.done, touch: opts.touch ?? undefined, strike: opts.strike ?? undefined, t: 0, onSwing: opts.onSwing, swing: c.dur / speed };
    opts.onSwing?.(); // начало замаха; в петле — ещё в начале каждого повтора
  }

  /** Отдача удара: клип на миг почти замирает — топор «вязнет» в дереве */
  hitStop(sec: number) {
    this.stopT = sec;
  }

  stop() {
    this.once = null;
  }

  get playing() {
    return this.once?.name ?? null;
  }

  private lastOnce = false;

  /** касание стопы при ходьбе и беге — кому играть шаг */
  onStep?: () => void;
  private feet: { node: TransformNode; rest: number; down: boolean }[] = [];
  private steps() {
    if (!this.moving || this.once) return;
    const ground = this.pivot.getAbsolutePosition().y;
    for (const f of this.feet) {
      const s = footStep(f.down, f.node.getAbsolutePosition().y - ground - f.rest);
      f.down = s.down;
      if (s.hit) this.onStep?.();
    }
  }

  /** speed — с какой скоростью героиня идёт сейчас, turn — скорость поворота, рад/с */
  update(dt: number, moving: boolean, speed: number, turn = 0) {
    this.moving = moving;
    const cur = this.once ? this.anims.get(this.once.name) : undefined;
    if (this.stopT > 0) {
      this.stopT -= dt;
      if (cur) cur.speedRatio = this.stopT > 0 ? 0.04 : this.once!.speed;
      if (this.stopT > 0) dt *= 0.04;
    }
    if (this.once) {
      this.once.t += dt;
      this.once.left -= dt;
      this.once.hit -= dt;
      this.once.swing -= dt;
      if (this.once.swing <= 0 && this.once.left > 0 && this.clips[this.once.name].loop) {
        this.once.swing += this.clips[this.once.name].dur / this.once.speed;
        this.once.onSwing?.();
      }
      if (this.once.hit <= 0 && this.once.onHit) {
        const f = this.once.onHit;
        const c = this.clips[this.once.name];
        // петля бьёт в каждом повторе, разовый клип — один раз
        if (c.loop) this.once.hit += c.dur / this.once.speed;
        else this.once.onHit = undefined;
        f();
      }
      // пошёл — бросил дело; разовый клип отпускаем чуть раньше конца, чтобы не застыть на последнем кадре
      if (moving) this.once = null;
      else if (this.once.left <= (this.clips[this.once.name].loop ? 0 : FADE)) {
        const f = this.once.done;
        this.once = null;
        f?.();
      }
    }
    // ход: шаг и бег смешиваются по скорости (у цели героиня тормозит — переходит на шаг)
    const sp = this.moving ? speed : 0;
    this.lean.speed += (sp - this.lean.speed) * Math.min(1, dt * 10);
    const running = this.anims.has('walk') ? runShare(this.lean.speed) : 1;
    const target = new Map<string, number>();
    if (this.once) target.set(this.once.name, 1);
    else if (this.moving) {
      if (running > 0) target.set('run', running);
      if (running < 1) target.set('walk', 1 - running);
    } else if (Math.abs(turn) > 1.5 && this.anims.has('walk')) {
      // разворот на месте: переступает, а не скользит на пятках
      target.set('walk', 0.55);
      target.set('idle', 0.45);
    } else target.set('idle', 1);
    for (const n of target.keys()) if (!this.weights.has(n)) this.start(n, 0.001);
    const fade = this.once || this.lastOnce ? FADE : FADE_MOVE;
    this.lastOnce = !!this.once;
    const k = Math.min(1, dt / fade);
    let sum = 0;
    for (const [n, w] of this.weights) {
      const goal = target.get(n) ?? 0;
      const v = w < goal ? Math.min(goal, w + k) : Math.max(goal, w - k);
      this.weights.set(n, v);
      sum += smooth(v);
    }
    for (const [n, w] of this.weights) {
      const a = this.anims.get(n)!;
      if (w <= 0 && !target.has(n)) {
        a.stop();
        this.weights.delete(n);
      } else a.setWeightForAllAnimatables(sum > 0 ? smooth(w) / sum : 1);
    }
    // шаг и бег — в такт скорости, чтобы ноги не скользили; частота на двоих одна
    const run = this.anims.get('run');
    const walk = this.anims.get('walk');
    if (run && walk) {
      // длина самого клипа: в extras она округлена, и фазы понемногу расходились бы
      const len = (g: AnimationGroup) => (g.to - g.from) / g.targetedAnimations[0].animation.framePerSecond;
      const walkDur = len(walk), runDur = len(run);
      const cycles = gaitCycles(this.lean.speed, running, walkDur, runDur);
      if (run.isStarted) run.speedRatio = cycles * runDur;
      if (walk.isStarted) walk.speedRatio = this.moving ? cycles * walkDur : 0.8;
    }
    // наклон: в повороте — внутрь дуги, на бегу — чуть вперёд; за делом — ровно
    const side = this.once || !this.moving ? 0 : Math.max(-LEAN_MAX, Math.min(LEAN_MAX, turn * LEAN_TURN * (this.lean.speed / RUN_SPEED)));
    const fwd = this.once ? 0 : (this.lean.speed / RUN_SPEED) * 0.06;
    this.lean.side += (side - this.lean.side) * Math.min(1, dt * 8);
    this.lean.fwd += (fwd - this.lean.fwd) * Math.min(1, dt * 6);
    this.pivot.rotation.set(this.lean.fwd, 0, -this.lean.side);
  }

  // ---------- предметы ----------
  /** своя копия предмета из контейнера, с тенью и контуром */
  private take(item: { box: AssetContainer; name: string }) {
    const inst = item.box.instantiateModelsToScene((n) => n, false, { doNotInstantiate: true });
    const top = inst.rootNodes[0] as TransformNode;
    const node = top.getChildTransformNodes(true).find((n) => n.name === item.name);
    if (!node) {
      top.dispose();
      throw new Error('в контейнере нет предмета ' + item.name);
    }
    // гнёзда — в осях glTF, как и предмет: свой __root__ ему не нужен
    node.parent = null;
    top.dispose();
    const meshes = node.getChildMeshes(false).filter((m) => m.getTotalVertices() > 0);
    this.hooks.add(meshes);
    for (const m of meshes) m.renderingGroupId = this.group;
    return { node, meshes };
  }

  /** фонарь справа на груди (гнездо chest_r): висит клипсой strap, свет выходит из light */
  wearLantern(box: AssetContainer) {
    this.dropLantern();
    const { node, meshes } = this.take({ box, name: 'tool_lantern' });
    const find = (n: string) => node.getChildTransformNodes(true).find((c) => c.name.endsWith('.' + n))!;
    node.parent = this.socket('chest_r');
    node.rotationQuaternion = Quaternion.Identity();
    node.position = LANTERN_AT.subtract(find('strap').position);
    node.scaling = Vector3.One();
    this.lantern = { node, light: find('light'), meshes };
  }

  private dropLantern() {
    if (!this.lantern) return;
    this.hooks.remove(this.lantern.meshes);
    this.lantern.node.dispose();
    this.lantern = null;
  }

  /** откуда светит фонарь */
  get lightNode() {
    return this.lantern?.light ?? this.socket('chest_r');
  }

  /** взять предмет в правую руку или убрать в гнездо покоя; null — пусто */
  equip(item: { box: AssetContainer; name: string } | null, place: Place = 'hand') {
    if (this.held) {
      this.hooks.remove(this.held.meshes);
      this.held.node.dispose(false, false);
      this.held = null;
    }
    if (!item) return;
    const { node, meshes } = this.take(item);
    this.held = { name: item.name, node, place, meshes };
    this.put(place);
  }

  /** переложить то, что есть: рука ↔ гнездо покоя */
  put(place: Place) {
    const h = this.held;
    if (!h) return;
    h.place = place;
    const gun = h.name.startsWith('gun_');
    const shovel = h.name.includes('shovel');
    const small = /pistol|revolver/.test(h.name);
    const hip = /pipe|machete|blade|baton/.test(h.name);
    const rot = Quaternion.Identity();
    const pos = Vector3.Zero();
    if (place === 'hand') {
      h.node.parent = this.socket(gun ? 'hand_r_gun' : 'hand_r');
      // лопату держат за Т-ручку: черенок выходит из кулака вперёд
      if (shovel) Quaternion.RotationAxisToRef(new Vector3(1, 0, 0), -Math.PI / 2, rot);
    } else {
      h.node.parent = this.socket(small ? 'hip_r' : gun ? 'back_gun' : hip ? 'hip_l' : 'back_tool');
      const stow = h.node.getChildTransformNodes(true).find((n) => n.name.endsWith('.stow'));
      let q = stow?.rotationQuaternion?.clone() ?? Quaternion.Identity();
      // у самодельного револьвера пустышка stow не повёрнута (items_p0.glb) — берём поворот, как у всех стволов
      if (gun && Math.abs(q.w) > 0.999) q = new Quaternion(Math.SQRT1_2, 0, -Math.SQRT1_2, 0);
      // совместить stow с гнездом: предмет = обратный трансформ stow
      Quaternion.InverseToRef(q, rot);
      (stow?.position ?? Vector3.Zero()).negate().rotateByQuaternionToRef(rot, pos);
    }
    h.node.rotationQuaternion = rot;
    h.node.position = pos;
    h.node.scaling = Vector3.One();
  }

  get item() {
    return this.held?.name ?? null;
  }

  get place(): Place {
    return this.held?.place ?? 'hand';
  }

  /** группа отрисовки: герой поверх облака починки */
  setGroup(g: number) {
    if (g === this.group) return;
    this.group = g;
    for (const m of [...this.meshes, ...(this.held?.meshes ?? []), ...(this.lantern?.meshes ?? [])]) m.renderingGroupId = g;
  }

  dispose() {
    this.equip(null);
    this.dropLantern();
    this.hooks.remove(this.meshes);
    for (const a of this.anims.values()) a.dispose();
    const skel = new Set(this.meshes.map((m) => m.skeleton));
    this.root.dispose(false, true);
    this.pivot.dispose();
    for (const s of skel) s?.dispose();
  }
}

/** контейнер предметов: материалы переводим один раз, копии берут их же */
export async function loadItems(url: string, scene: Scene, hooks: SceneHooks) {
  const box = await LoadAssetContainerAsync(url, scene, { pluginExtension: '.glb' });
  hooks.toonify(box.meshes);
  return box;
}
