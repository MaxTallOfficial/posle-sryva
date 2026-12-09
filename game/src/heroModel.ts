// Тело героя: девушка или мужчина (art/export/hero_female.glb, hero_male.glb), анимации и предметы в гнёздах.
// Договор о сетках, костях, гнёздах и клипах — шапка art/source/hero/export_hero.py.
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
import femaleUrl from '../../art/export/hero_female.glb?url';
import maleUrl from '../../art/export/hero_male.glb?url';

export type HeroId = 'female' | 'male';
export const HERO_IDS: HeroId[] = ['female', 'male'];
const URLS: Record<HeroId, string> = { female: femaleUrl, male: maleUrl };
/** скорость, под которую сделан клип run, м/с */
const RUN_SPEED = 3.6;
/** клипса фонаря от гнезда chest_r: вверх на лямку и вперёд, чтобы коробка батареи легла на грудь, а не в неё */
const LANTERN_AT = new Vector3(0, 0.05, 0.075);
const FADE = 0.14; // переход между клипами, с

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
  private once: { name: string; left: number; hit: number; speed: number; onHit?: () => void; done?: () => void } | null = null;
  /** заморозка в момент удара (отдача), с */
  private stopT = 0;
  private held: Held | null = null;
  private lantern: { node: TransformNode; light: TransformNode; meshes: AbstractMesh[] } | null = null;
  private moving = false;
  private group = 0;

  private constructor(
    readonly id: HeroId,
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
  }

  static async load(scene: Scene, id: HeroId, parent: TransformNode, hooks: SceneHooks) {
    const a = await ImportMeshAsync(URLS[id], scene, { pluginExtension: '.glb' });
    a.meshes[0].parent = parent;
    hooks.toonify(a.meshes);
    hooks.add(a.meshes);
    const nodes = new Map<string, TransformNode>();
    for (const n of [...a.transformNodes, ...a.meshes]) nodes.set(n.name, n);
    // рамка кожи считается по позе покоя: в приседе и замахе герой выходит за неё и мог бы пропасть из кадра
    for (const m of a.meshes) m.alwaysSelectAsActiveMesh = true;
    return new HeroModel(id, a.meshes[0], a.meshes, nodes, new Map(a.animationGroups.map((g) => [g.name, g])), hooks);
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
    this.weights.set(name, weight);
  }

  /** сыграть клип один раз (петлю — repeat раз) и вернуться к стойке или бегу */
  play(name: string, opts: { repeat?: number; speed?: number; onHit?: () => void; done?: () => void } = {}) {
    const c = this.clips[name];
    if (!c || !this.anims.has(name)) throw new Error('нет клипа ' + name);
    const speed = opts.speed ?? 1;
    this.weights.delete(name);
    this.start(name, 0.001);
    this.anims.get(name)!.speedRatio = speed;
    this.once = { name, left: (c.dur * (c.loop ? opts.repeat ?? 1 : 1)) / speed, hit: (c.hit ?? Infinity) / speed, speed, onHit: opts.onHit, done: opts.done };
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

  update(dt: number, moving: boolean, speed: number) {
    this.moving = moving;
    const cur = this.once ? this.anims.get(this.once.name) : undefined;
    if (this.stopT > 0) {
      this.stopT -= dt;
      if (cur) cur.speedRatio = this.stopT > 0 ? 0.04 : this.once!.speed;
      if (this.stopT > 0) dt *= 0.04;
    }
    if (this.once) {
      this.once.left -= dt;
      this.once.hit -= dt;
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
    const want = this.once?.name ?? (this.moving ? 'run' : 'idle');
    if (!this.weights.has(want)) this.start(want, 0.001);
    let sum = 0;
    const k = Math.min(1, dt / FADE);
    for (const [n, w] of this.weights) {
      const v = n === want ? Math.min(1, w + k) : Math.max(0, w - k);
      this.weights.set(n, v);
      sum += v;
    }
    for (const [n, w] of this.weights) {
      const a = this.anims.get(n)!;
      if (w <= 0 && n !== want) {
        a.stop();
        this.weights.delete(n);
      } else a.setWeightForAllAnimatables(sum > 0 ? w / sum : 1);
    }
    const run = this.anims.get('run');
    if (run?.isStarted) run.speedRatio = speed / RUN_SPEED;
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
    for (const s of skel) s?.dispose();
  }
}

/** контейнер предметов: материалы переводим один раз, копии берут их же */
export async function loadItems(url: string, scene: Scene, hooks: SceneHooks) {
  const box = await LoadAssetContainerAsync(url, scene, { pluginExtension: '.glb' });
  hooks.toonify(box.meshes);
  return box;
}
