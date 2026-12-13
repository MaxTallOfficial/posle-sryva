// Обучение в сцене: цель в HUD, метка над тем, что делать, разовые вещи шагов (топор у ворот, ящик хозяина, тайник,
// выезд, ворота свалки, рупор на столбе) и реплика Миры. Шаги и правила — sim/tutorial.ts.
// ТЗ убежища 1.2, 2.4, 6.2–6.3; Обучение и задания 2–3. Тексты черновые — финальные даст копирайтер (design/Голос игры.md).
// Моделей руин, ворот и выезда ещё нет (ТЗ 7.3): тайник — ящик снабжения без батарей, ворота — леса с брезентом,
// выезд — кольцо на земле.
import {
  Color3,
  LoadAssetContainerAsync,
  MeshBuilder,
  Quaternion,
  StandardMaterial,
  TransformNode,
  Vector3,
  type AbstractMesh,
  type AssetContainer,
  type Scene,
  type ShadowGenerator,
} from '@babylonjs/core';
import constructionUrl from '../../art/export/construction.glb?url';
import supplyBoxUrl from '../../art/export/supply_box.glb?url';
import toolsT1Url from '../../art/export/tools_t1.glb?url';
import poleUrl from '../../art/export/yard_pole.glb?url';
import type { BedScene } from './bedScene';
import type { GatherScene } from './gatherScene';
import type { Hero } from './hero';
import type { HeroModel } from './heroModel';
import { fromBlender } from './look';
import type { Outline } from './outline';
import { bodyRect, type Placeable, type Placer } from './place';
import { touchPoint } from './ik';
import type { Opened } from './saveStore';
import {
  GATE_COST, STEPS, bedPhase, cacheOpen, currentGoal, currentStep, entries, hasFlag, stepDone,
  type Found, type Shelter, type Target, type Yield,
} from './sim/index.ts';
import type { Stations } from './stations';
import { ITEM_NAME, MSG } from './strings';
import { ui } from './ui/hudIcons';
import { createNextCard } from './ui/nextCard';
import { createHunger } from './ui/hunger';
import { pointCard } from './ui/build';
import { nextStep, type Aim } from './ui/nextStep';
import type { GainHud } from './ui/gain';
import type { HudState } from './ui/state';
import type { Workbench } from './workbench';
import { serverNow } from './net';
import { VT } from './visitScene';

export interface TutorialDeps {
  scene: Scene;
  placer: Placer;
  outline: Outline;
  shadows: ShadowGenerator;
  toonify(meshes: AbstractMesh[]): void;
  hero: Hero;
  model(): HeroModel | null;
  save: Opened;
  gain: GainHud;
  stations: Stations;
  gather: GatherScene;
  bench: Workbench;
  layer: HTMLElement;
  setGoal(goal: HudState['goal'] | null): void;
  setCredits(n: number): void;
  /** закладка рейки, которую подсветить («Строить»); null — снять подсветку */
  highlightTab(name: string | null): void;
  /** показать или спрятать закладку «Друзья» (появляется после радио, шаг 10) */
  showFriends(on: boolean): void;
  beds(): BedScene | null;
}

interface Prop {
  id: string;
  item: Placeable;
  meshes: AbstractMesh[];
  /** где стоит метка */
  mark: number;
}

/** значок радио реплики (макет C_home_radio) */
const RADIO = '<svg class="tt-ico" width="40" height="40" viewBox="0 0 40 40" aria-hidden="true"><circle cx="20" cy="20" r="18.5" fill="#0D1219" stroke="#2E3A49" stroke-width="2"/><circle cx="20" cy="20" r="18.5" fill="none" stroke="#35E3D0" stroke-width="2" stroke-dasharray="72 117" transform="rotate(-90 20 20)"/><path d="M17 13V9" stroke="#DCE4EC" stroke-width="2.5" stroke-linecap="round"/><rect x="13" y="13" width="14" height="19" rx="3" fill="#DCE4EC"/><rect x="16" y="16" width="8" height="5" rx="1" fill="#35E3D0"/><path d="M16 25h8M16 28h8" stroke="#0D1219" stroke-width="1.6"/></svg>';

// места вещей двора: восток, север, м (как POINTS в gatherScene)
const AT = {
  axe_rusty: [2.25, -2.25],
  pole: [0.75, 5.25],
  cache: [-18.75, 5.25],
  exit: [28.5, -1.5],
  gate: [20.25, -12.75],
  // строитель — у ворот, с внутренней стороны
  builder: [16.5, -8.25],
} as const;

const OUTLINE_ID = 90;

export class TutorialScene {
  private props = new Map<string, Prop>();
  private boxes = new Map<string, Promise<AssetContainer>>();
  private pin: HTMLDivElement;
  private card: HTMLDivElement;
  private radio: HTMLDivElement;
  private goalKey = '';
  private busy = false;
  /** карточка «что делать дальше» (ui/nextCard.ts) */
  private next: ReturnType<typeof createNextCard>;
  private nextWait = 0;
  /** плашка сытости на дворе (ui/hunger.ts) */
  private hunger: ReturnType<typeof createHunger>;
  /** метка после «Показать» у поручения: у целей обучения она стоит и так */
  private shown: { at: Vector3; until: number } | null = null;
  /** шаг, на котором «Показать» увела камеру: сменился — назад к герою */
  private panned: string | null = null;

  private constructor(private d: TutorialDeps) {
    this.pin = el('div', 'tt-pin', '<i></i>'); // кольцо цели на земле (макет C_s_tut_box)
    this.pin.hidden = true;
    this.card = el('div', 'tt-card');
    this.card.hidden = true;
    this.card.addEventListener('pointerdown', (e) => e.stopPropagation());
    this.radio = el('div', 'tt-radio');
    this.radio.hidden = true;
    this.radio.addEventListener('pointerdown', (e) => e.stopPropagation());
    d.layer.append(this.pin, this.card, this.radio);
    this.next = createNextCard(d.layer);
    this.hunger = createHunger(d.layer, d.save, d.gain);
  }

  static async create(deps: TutorialDeps) {
    const t = new TutorialScene(deps);
    await t.spawnProps();
    t.sync();
    deps.scene.onBeforeRenderObservable.add(() => t.update());
    return t;
  }

  private get s(): Shelter {
    return this.d.save.shelter;
  }

  // ---------- шаги ----------
  /** Состояние поменялось (добыча, крафт, стройка, грядки): пройти выполненные шаги и обновить цель */
  sync() {
    // шаги проходит действие: только когда есть что проходить, иначе каждая проверка ушла бы на сервер
    const cur = currentStep(this.s);
    const r = cur && stepDone(this.s, cur) ? this.d.save.act({ t: 'sync' }) : null;
    const done = r?.t === 'sync' ? r.steps : [];
    // что дальше, говорит карточка «что делать дальше» — тост только в конце обучения
    if (done.length) {
      if (!currentStep(this.s)) this.d.gain.say(MSG.tutorialDone, 'ready');
      this.d.save.save();
    }
    // открытая карточка целей показывает прогресс сразу, а не после всего шага
    if (!this.card.hidden) this.openCard();
    this.refreshProps();
    this.d.showFriends(hasFlag(this.s, 'friends'));
    this.d.setCredits(this.s.credits);
    const step = currentStep(this.s);
    const goal = currentGoal(this.s);
    const have = goal ? Math.min(goal.have(this.s), goal.need) : 0;
    // после обучения «Цели» остаются: в них задания
    const task = step ? null : nextStep(this.s);
    const g = step && goal
      ? { icon: 'tasks' as const, title: goal.text, have, need: goal.need, label: MSG.stepLabel(step.title, goal.text, have, goal.need) }
      : { icon: 'tasks' as const, title: task?.title ?? 'Задания', have: 0, need: 0, label: task ? `Задания: ${task.title}` : 'Задания' };
    const key = JSON.stringify(g);
    if (key !== this.goalKey) {
      this.goalKey = key;
      this.d.setGoal(g);
    }
  }

  /** Карточка шага: что делать и что уже сделано (по тапу на цель в HUD) */
  openCard() {
    const step = currentStep(this.s);
    if (!step) {
      this.card.hidden = true;
      return;
    }
    const n = STEPS.indexOf(step) + 1;
    this.card.innerHTML = `<div class="tt-in">
      <p class="tt-step">Обучение · шаг ${n} из ${STEPS.length}</p>
      <h3>${esc(step.title)}</h3>
      <p class="tt-hint">${esc(step.hint)}</p>
      <ul>${step.goals.map((g) => {
        const have = Math.min(g.have(this.s), g.need);
        const ok = have >= g.need;
        return `<li class="${ok ? 'ok' : ''}"><span>${esc(g.text)}</span><b>${ok ? '✓' : `${have} / ${g.need}`}</b></li>`;
      }).join('')}</ul>
      <button type="button" class="tt-close" data-act="close" aria-label="Понятно">${ui('close', 16)}</button>
    </div>`;
    this.card.hidden = false;
    this.card.querySelector<HTMLButtonElement>('[data-act=close]')!.onclick = () => (this.card.hidden = true);
  }

  toggleCard() {
    // после обучения «Цели» ведут в «Задания»
    if (!currentStep(this.s)) this.d.layer.querySelector<HTMLButtonElement>('.j-tab[aria-label^="Задания"]')?.click();
    else if (this.card.hidden) this.openCard();
    else this.card.hidden = true;
  }

  // ---------- касание ----------
  /** Тап по объекту сетки; false — это не вещь обучения */
  tap(itemId: string): boolean {
    if (itemId === 'toolbox') {
      if (hasFlag(this.s, 'toolbox')) return false;
      this.approach(itemId, 'open', () => this.found(this.find('toolbox'), MSG.noteToolbox, () => this.d.bench.setToolbox(true)));
      return true;
    }
    const p = this.props.get(itemId);
    if (!p) return false;
    if (itemId === 'axe_rusty') this.approach(itemId, 'gather', () => this.found(this.find('axe_rusty'), MSG.rustyAxe));
    else if (itemId === 'cache') {
      this.approach(itemId, 'open', () => this.found(this.find('cache'), MSG.noteCache));
    } else if (itemId === 'pole') this.approach(itemId, 'idle', () => this.tapPole());
    else if (itemId === 'exit') this.approach(itemId, 'idle', () => this.sortie());
    else if (itemId === 'gate') this.approach(itemId, 'work_loop', () => this.gate());
    else if (itemId === 'builder') this.approach(itemId, 'idle', () => this.finale());
    return true;
  }

  /** Находка или событие обучения — действием (sim/actions.ts) */
  private find(what: 'toolbox' | 'axe_rusty' | 'cache' | 'radio' | 'sortie' | 'gate' | 'builder'): Found {
    const r = this.d.save.act({ t: 'find', what });
    return r.t === 'find' ? r : { ok: false, reason: 'locked' };
  }

  private found(r: Found, text: string, after?: () => void) {
    if (!r.ok) return;
    this.d.gain.say(text);
    this.gains(r.items);
    if (r.credits) this.d.gain.say(MSG.credits(r.credits), 'coin');
    after?.();
    this.d.save.save();
    this.sync();
  }

  private gains(items: Yield) {
    for (const [id, n] of entries(items)) this.d.gain.gain(id, n, this.s.storage.count(id));
  }

  private tapPole() {
    if (currentStep(this.s)?.id === 'radio') {
      this.say(MSG.miraWho, MSG.miraFirst, () => {
        this.found(this.find('radio'), MSG.friendsOpen);
      });
    } else this.d.gain.say(hasFlag(this.s, 'radio') ? MSG.poleQuiet : MSG.poleHiss);
  }

  private sortie() {
    if (!hasFlag(this.s, 'road_forest')) {
      this.d.gain.say(MSG.roadBlocked);
      return;
    }
    if (hasFlag(this.s, 'sortie_1')) {
      this.d.gain.say(MSG.sortieLater);
      return;
    }
    this.say(MSG.sortieWho, MSG.sortieStub, () => {
      this.found(this.find('sortie'), MSG.sortieLoot);
    }, MSG.sortieGo);
  }

  private gate() {
    if (hasFlag(this.s, 'gate')) return;
    if (!hasFlag(this.s, 'sortie_1')) {
      this.d.gain.say(MSG.gateLater);
      return;
    }
    const r = this.find('gate');
    if (!r.ok) {
      const need = entries(GATE_COST).map(([id, n]) => `${ITEM_NAME[id].toLowerCase()} ${n}`).join(', ');
      this.d.gain.say(MSG.gateNeed(need));
      return;
    }
    this.d.gain.say(MSG.gateDone);
    this.d.save.save();
    this.sync();
  }

  /** Подойти к вещи и встать лицом, сыграть действие, потом дело */
  private approach(id: string, clip: string, then: () => void) {
    if (this.busy) return;
    this.d.stations.cancelWork();
    const item = this.d.placer.items.find((p) => p.id === id);
    if (!item) return;
    const r = this.d.placer.rectOf(item);
    this.d.hero.approach(bodyRect(item, r) ?? r, () => {
      const m = this.d.model();
      if (m && clip !== 'idle') m.play(clip, { repeat: clip === 'work_loop' ? 2 : 1, touch: touchPoint(item.node, this.d.hero.position) });
      then();
    });
  }

  /** Реплика по радио под шапкой HUD: имя, текст, кнопка (макет C_home_radio) */
  private say(who: string, text: string, ok: () => void, button: string = MSG.radioOff) {
    // крестик закрывает реплику так же, как кнопка: дело обучения не теряется (решение 2026-12-10)
    this.radio.innerHTML = `<div class="tt-in">${RADIO}<div class="tt-say"><b>${esc(who)}</b><p>${esc(text)}</p></div><button type="button" class="tt-go">${esc(button)}</button><button type="button" class="tt-x" aria-label="${esc(MSG.close)}">${ui('close', 14)}</button></div>`;
    this.radio.hidden = false;
    for (const b of this.radio.querySelectorAll('button')) b.onclick = () => {
      if (this.radio.hidden) return;
      this.radio.hidden = true;
      ok();
    };
  }

  // ---------- вещи двора ----------
  private load(url: string) {
    let b = this.boxes.get(url);
    if (!b) {
      b = LoadAssetContainerAsync(url, this.d.scene, { pluginExtension: '.glb' }).then((c) => {
        this.d.toonify(c.meshes);
        return c;
      });
      this.boxes.set(url, b);
    }
    return b;
  }

  private async prop(id: string, url: string, root: string, at: readonly [number, number], o: {
    cells?: [number, number]; yaw?: number; hide?: RegExp; walk?: boolean; mark?: number; scale?: number;
  } = {}): Promise<Prop> {
    const box = await this.load(url);
    const [w, dd] = o.cells ?? [1, 1];
    const holder = new TransformNode(id, this.d.scene);
    const item = this.d.placer.add({
      id, node: holder, w, d: dd, rot: 0, movable: false, yaw: ((o.yaw ?? 0) * Math.PI) / 180,
      at: new Vector3(...fromBlender(at[0], at[1], 0)),
      ...(o.walk ? { solid: [] } : {}),
    });
    const top = box.rootNodes[0] as TransformNode;
    const proto = top.getChildTransformNodes(true).find((n) => n.name === root);
    const axes = new TransformNode(id + '.axes', this.d.scene);
    axes.parent = holder;
    axes.rotationQuaternion = top.rotationQuaternion?.clone() ?? null;
    axes.scaling.copyFrom(top.scaling).scaleInPlace(o.scale ?? 1);
    proto?.instantiateHierarchy(axes, { doNotInstantiate: true }, (src, copy) => { copy.name = src.name; });
    for (const n of [...axes.getChildTransformNodes(false), ...axes.getChildMeshes(false)]) if (o.hide?.test(n.name)) n.setEnabled(false);
    const meshes = axes.getChildMeshes(false).filter((m) => m.getTotalVertices() > 0 && m.isEnabled());
    const oid = OUTLINE_ID + this.props.size;
    for (const m of meshes) {
      m.receiveShadows = true;
      this.d.shadows.addShadowCaster(m, false);
      this.d.outline.add([m], oid, /Details/.test(m.name));
    }
    const p: Prop = { id, item, meshes, mark: o.mark ?? 1.4 };
    this.props.set(id, p);
    return p;
  }

  private async spawnProps() {
    await Promise.all([
      this.prop('axe_rusty', toolsT1Url, 'tool_axe_rusty', AT.axe_rusty, { yaw: 35, walk: true, mark: 0.6 }),
      this.prop('pole', poleUrl, 'yard_pole', AT.pole, { yaw: 0, mark: 3.2 }),
      this.prop('cache', supplyBoxUrl, 'supply_box', AT.cache, { yaw: 20, hide: /bat_\d|lamp$/, mark: 1.6 }),
      this.prop('gate', constructionUrl, 'construction_tarp', AT.gate, { cells: [2, 1], mark: 3 }),
    ]);
    // топор лежит на земле, а не стоит: модель инструмента выгружена черенком вверх
    const axe = this.props.get('axe_rusty')!;
    const axes = axe.item.node.getChildTransformNodes(true)[0];
    axes.rotationQuaternion = Quaternion.RotationAxis(Vector3.Right(), Math.PI / 2).multiply(axes.rotationQuaternion ?? Quaternion.Identity());
    axes.position.y = 0.04;
    // тап по топору на земле: короб побольше
    this.tapBox(axe.item.node, 1.2, 0.4, 0.6);
    // выезд — кольцо на земле
    const holder = new TransformNode('exit', this.d.scene);
    const item = this.d.placer.add({ id: 'exit', node: holder, w: 2, d: 2, rot: 0, movable: false, at: new Vector3(...fromBlender(AT.exit[0], AT.exit[1], 0)), solid: [] });
    const ring = MeshBuilder.CreateTorus('exit.ring', { diameter: 2.2, thickness: 0.12, tessellation: 48 }, this.d.scene);
    ring.parent = holder;
    ring.position.y = 0.03;
    const mat = new StandardMaterial('exit.ring', this.d.scene);
    mat.diffuseColor = Color3.FromHexString('#F2B43A');
    mat.emissiveColor = Color3.FromHexString('#7A5A1C');
    ring.material = mat;
    this.tapBox(holder, 2.2, 0.5, 2.2);
    this.props.set('exit', { id: 'exit', item, meshes: [ring], mark: 0.8 });
    this.spawnBuilder();
  }

  /**
   * Строитель (ТЗ шага 11, раздел 2): модели worker_builder_1 ещё нет — болванка из простых тел
   * (гусеничная тележка, корпус, голова-фара, манипулятор). Стоит у ворот, когда Ефим его привёз.
   */
  private spawnBuilder() {
    const sc = this.d.scene;
    const holder = new TransformNode('builder', sc);
    const item = this.d.placer.add({ id: 'builder', node: holder, w: 1, d: 1, rot: 0, movable: false, at: new Vector3(...fromBlender(AT.builder[0], AT.builder[1], 0)) });
    const mat = (name: string, hex: string) => {
      const m = new StandardMaterial('builder.' + name, sc);
      m.diffuseColor = Color3.FromHexString(hex);
      m.specularColor = Color3.Black();
      return m;
    };
    const body = mat('body', '#D9A441'), dark = mat('dark', '#3A332C'), lens = mat('lens', '#F6E7B0');
    lens.emissiveColor = Color3.FromHexString('#8A6A22');
    const parts: AbstractMesh[] = [];
    const box = (name: string, w: number, h: number, d: number, x: number, y: number, z: number, m: StandardMaterial) => {
      const b = MeshBuilder.CreateBox('builder.' + name, { width: w, height: h, depth: d }, sc);
      b.parent = holder;
      b.position.set(x, y, z);
      b.material = m;
      parts.push(b);
      return b;
    };
    box('trackL', 0.18, 0.22, 0.8, -0.28, 0.11, 0, dark);
    box('trackR', 0.18, 0.22, 0.8, 0.28, 0.11, 0, dark);
    box('body', 0.55, 0.55, 0.6, 0, 0.52, 0, body);
    box('neck', 0.12, 0.18, 0.12, 0, 0.88, 0, dark);
    box('head', 0.36, 0.24, 0.3, 0, 1.06, 0, body);
    const eye = MeshBuilder.CreateCylinder('builder.eye', { diameter: 0.16, height: 0.06 }, sc);
    eye.parent = holder;
    eye.rotation.x = Math.PI / 2;
    eye.position.set(0, 1.06, 0.17);
    eye.material = lens;
    parts.push(eye);
    box('arm', 0.08, 0.08, 0.5, 0.36, 0.62, 0.22, dark).rotation.x = -0.5;
    box('claw', 0.16, 0.06, 0.14, 0.36, 0.5, 0.48, dark);
    const oid = OUTLINE_ID + 9;
    for (const m of parts) {
      m.receiveShadows = true;
      this.d.shadows.addShadowCaster(m, false);
      this.d.outline.add([m], oid);
    }
    holder.rotation.y = Math.PI * 0.85;
    this.tapBox(holder, 0.9, 1.3, 0.9);
    this.props.set('builder', { id: 'builder', item, meshes: parts, mark: 1.6 });
  }

  /** Финал обучения: Ефим у ворот отдаёт строителя (тап по нему или сразу по возвращении из гостей) */
  finale() {
    if (currentStep(this.s)?.id !== 'builder' || this.radio.hidden === false) return;
    this.say(VT.efimWho, VT.efimGate, () => {
      const r = this.find('builder');
      if (!r.ok) return;
      this.d.gain.say(VT.builderCame, 'ready');
      this.d.save.save();
      this.sync();
    }, VT.thanks);
  }

  /** Реплика внизу экрана для других сцен (гости) */
  line(who: string, text: string, button: string, ok: () => void) {
    this.say(who, text, ok, button);
  }

  /** Где встать у ворот, вернувшись из гостей */
  gateFront(): Vector3 {
    return new Vector3(...fromBlender(AT.builder[0] + 1.5, AT.builder[1] + 1.5, 0));
  }

  private tapBox(parent: TransformNode, w: number, h: number, d: number) {
    const b = MeshBuilder.CreateBox(parent.name + '.tap', { width: w, height: h, depth: d }, this.d.scene);
    b.parent = parent;
    b.position.y = h / 2;
    b.visibility = 0;
  }

  /** Видно то, что сейчас есть в мире: взятый топор пропадает, тайник — после руин, выезд — после завала */
  private refreshProps() {
    this.visible('axe_rusty', !hasFlag(this.s, 'axe_rusty'));
    this.visible('cache', cacheOpen(this.s));
    this.visible('exit', hasFlag(this.s, 'road_forest'));
    this.visible('gate', !hasFlag(this.s, 'gate'));
    const step = currentStep(this.s)?.id;
    this.visible('builder', step === 'builder' || hasFlag(this.s, 'builder'));
    // фонарь на столбе загорается после первых построек (шаг 5)
    const lamp = this.props.get('pole')?.item.node.getChildMeshes(false).find((m) => m.name.endsWith('.mast_light'));
    lamp?.setEnabled(hasFlag(this.s, 'lamp'));
  }

  private visible(id: string, on: boolean) {
    const p = this.props.get(id);
    if (!p) return;
    const has = this.d.placer.items.includes(p.item);
    if (on === has) return;
    p.item.node.setEnabled(on);
    if (on) this.d.placer.restore(p.item);
    else this.d.placer.remove(p.item);
  }

  // ---------- что дальше ----------
  private updateNext(dt: number) {
    if ((this.nextWait += dt) < 200) return;
    const n = nextStep(this.s);
    const aim = n?.aim;
    if (this.panned && n?.key !== this.panned) {
      this.panned = null;
      this.shown = null;
      this.d.stations.unfocus();
    }
    this.next.update(n, n && aim && this.canShow(aim) ? () => this.show(aim, n.key) : null, this.nextWait);
    this.nextWait = 0;
  }

  private canShow(a: Aim): boolean {
    if (a.kind === 'map' || a.kind === 'tab' || (a.kind === 'item' && a.id === 'friends')) return true;
    if (a.kind === 'res') return !!this.d.gather.nearest(a.res);
    return this.wantsBuildTab(a) || !!this.spot(a);
  }

  /** «Показать»: кадр и метка на место; постройки, которой ещё нет, — в «Строить»; не во дворе — открыть раздел */
  private show(a: Aim, key: string) {
    const click = (sel: string) => this.d.layer.querySelector<HTMLButtonElement>(sel)?.click();
    const tab = (name: string) => click(`.j-tab[aria-label="${name}"]`);
    if (a.kind === 'map') return click('.hh-range');
    if (a.kind === 'tab') return tab(a.name);
    if (a.kind === 'item' && a.id === 'friends') return tab('Друзья');
    if (a.kind !== 'res' && this.wantsBuildTab(a)) {
      tab('Строить');
      pointCard(a.kind === 'build' ? a.id : 'bed');
      return;
    }
    const at = this.spot(a);
    if (!at) return;
    this.d.stations.focus(at);
    this.panned = key;
    this.shown = { at, until: performance.now() + 8000 };
  }

  /** место цели во дворе */
  private spot(a: Aim): Vector3 | null {
    switch (a.kind) {
      case 'map':
      case 'tab': return null;
      case 'res': {
        const id = this.d.gather.nearest(a.res);
        const it = this.d.placer.items.find((p) => p.id === id);
        return it ? it.node.position.clone() : null;
      }
      // стройка уже идёт — показать леса
      case 'build': return this.where({ kind: 'building', id: a.id });
      // все грядки растут — всё равно показать грядку
      case 'bed': return this.where(a) ?? this.d.placer.items.find((p) => p.id.startsWith('bed.'))?.node.position.clone() ?? null;
      default: return this.where(a);
    }
  }

  // ---------- метка ----------
  private update() {
    if (Math.random() < 0.1) this.sync(); // время грядок и очередей идёт само
    this.hunger.update();
    const goal = currentGoal(this.s);
    this.updateNext(this.d.scene.getEngine().getDeltaTime());
    const shown = !goal && this.shown && performance.now() < this.shown.until ? this.shown.at : null;
    const at = goal?.target ? this.where(goal.target) : shown;
    this.d.highlightTab(goal?.target?.kind === 'item' && goal.target.id === 'friends' ? 'Друзья' : goal?.target && this.wantsBuildTab(goal.target) ? 'Строить' : null);
    const scr = at && !this.d.stations.building ? this.d.stations.project(new Vector3(at.x, 0.05, at.z)) : null;
    this.pin.hidden = !scr;
    this.d.stations.uncover(at && !this.d.stations.building ? new Vector3(at.x, 0.05, at.z) : null, this.next.openBox());
    if (scr) this.pin.style.transform = `translate(${scr.x}px, ${scr.y}px) scale(${this.d.stations.scale})`;
  }

  /** Вещь, на которую сейчас указывает обучение — её подсвечивает обводка; null — цели в мире нет */
  targetItem(): Placeable | null {
    const t = currentGoal(this.s)?.target;
    if (!t || this.d.stations.building) return null;
    const find = (id: string) => this.d.placer.items.find((p) => p.id === id) ?? null;
    switch (t.kind) {
      case 'node': return this.d.gather.nearestItemOf(t.def);
      case 'item': {
        const prop = this.props.get(t.id);
        return prop ? (this.d.placer.items.includes(prop.item) ? prop.item : null) : find(t.id);
      }
      case 'recipe': return find('workbench');
      case 'building': return find('st.' + t.id);
      case 'build': return null;
      case 'bed': {
        const now = serverNow();
        for (const [id, bed] of this.s.beds) if (bedPhase(bed, now) !== 'growing') return find('bed.' + id);
        return null;
      }
    }
  }

  /** Цель — новая постройка или грядка, которой ещё нет: подсказка на закладке «Строить» */
  private wantsBuildTab(t: Target): boolean {
    if (t.kind === 'build') return !this.d.stations.has(t.id);
    if (t.kind === 'bed') return this.s.progress.dug < 3;
    return false;
  }

  private where(t: Target): Vector3 | null {
    const up = (p: Placeable, h: number) => p.node.position.add(new Vector3(0, h, 0));
    switch (t.kind) {
      case 'node':
        return this.d.gather.nearestOf(t.def);
      case 'item': {
        const prop = this.props.get(t.id);
        if (prop) return this.d.placer.items.includes(prop.item) ? up(prop.item, prop.mark) : null;
        const it = this.d.placer.items.find((p) => p.id === t.id);
        return it ? up(it, 1.8) : null;
      }
      case 'recipe': {
        const it = this.d.placer.items.find((p) => p.id === 'workbench');
        return it ? up(it, 2.8) : null;
      }
      case 'building': {
        const it = this.d.placer.items.find((p) => p.id === 'st.' + t.id);
        return it ? up(it, 3.2) : null;
      }
      case 'build':
        return null;
      case 'bed': {
        // грядка, которой нужно действие: пустая — посадить, созревшая — собрать
        const now = serverNow();
        for (const [id, bed] of this.s.beds) {
          const ph = bedPhase(bed, now);
          if (ph === 'growing') continue;
          const it = this.d.placer.items.find((p) => p.id === 'bed.' + id);
          if (it) return up(it, 1);
        }
        return null;
      }
    }
  }
}

/** строчная только первая буква: «Дорога на Лесополосу» → «дорога на Лесополосу» */

function el(tag: string, cls: string, html = '') {
  const e = document.createElement(tag) as HTMLDivElement;
  e.className = cls;
  e.innerHTML = html;
  return e;
}
const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
