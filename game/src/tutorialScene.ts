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
import type { Opened } from './saveStore';
import {
  GATE_COST, STEPS, bedPhase, cacheOpen, currentGoal, currentStep, entries, hasFlag, hearRadio, openCache, openToolbox,
  repairGate, sortieStub, syncTutorial, takeRustyAxe, type Found, type Shelter, type Target, type Yield,
} from './sim/index.ts';
import type { Stations } from './stations';
import { ITEM_NAME } from './strings';
import type { GainHud } from './ui/gain';
import type { HudState } from './ui/state';
import type { Workbench } from './workbench';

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

// места вещей двора: восток, север, м (как POINTS в gatherScene)
const AT = {
  axe_rusty: [2.25, -2.25],
  pole: [0.75, 5.25],
  cache: [-18.75, 5.25],
  exit: [28.5, -1.5],
  gate: [20.25, -12.75],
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

  private constructor(private d: TutorialDeps) {
    this.pin = el('div', 'tt-pin', '<svg width="22" height="28" viewBox="0 0 22 28" aria-hidden="true"><path d="M11 27 L3 13 A9 9 0 1 1 19 13 Z" fill="#F2B43A" stroke="#231C15" stroke-width="2.5" stroke-linejoin="round"/><circle cx="11" cy="10" r="3.2" fill="#231C15"/></svg>');
    this.pin.hidden = true;
    this.card = el('div', 'tt-card');
    this.card.hidden = true;
    this.card.addEventListener('pointerdown', (e) => e.stopPropagation());
    this.radio = el('div', 'tt-radio');
    this.radio.hidden = true;
    this.radio.addEventListener('pointerdown', (e) => e.stopPropagation());
    d.layer.append(this.pin, this.card, this.radio);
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
    const done = syncTutorial(this.s, Date.now());
    for (const st of done) {
      const next = currentStep(this.s);
      this.d.gain.say(next ? `Готово: ${low(st.title)}. Дальше — ${low(next.title)}` : 'Обучение пройдено', 'ready');
    }
    if (done.length) {
      this.d.save.save();
      if (!this.card.hidden) this.openCard();
    }
    this.refreshProps();
    this.d.showFriends(hasFlag(this.s, 'friends'));
    this.d.setCredits(this.s.credits);
    const step = currentStep(this.s);
    const goal = currentGoal(this.s);
    if (!step || !goal) {
      this.d.setGoal(null);
      return;
    }
    const have = Math.min(goal.have(this.s), goal.need);
    const g = {
      icon: 'tasks' as const,
      title: goal.text,
      have,
      need: goal.need,
      label: `Обучение, ${step.title}: ${low(goal.text)}, ${have} из ${goal.need}. Открыть шаг`,
    };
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
      <button type="button" class="j-btn dark" data-act="close"><b>Понятно</b></button>
    </div>`;
    this.card.hidden = false;
    this.card.querySelector<HTMLButtonElement>('[data-act=close]')!.onclick = () => (this.card.hidden = true);
  }

  toggleCard() {
    if (this.card.hidden) this.openCard();
    else this.card.hidden = true;
  }

  // ---------- касание ----------
  /** Тап по объекту сетки; false — это не вещь обучения */
  tap(itemId: string): boolean {
    if (itemId === 'toolbox') {
      if (hasFlag(this.s, 'toolbox')) return false;
      this.approach(itemId, 'open', () => this.found(openToolbox(this.s, Math.random), 'Записка: «Палка, камень, проволока — вот и кирка»', () => this.d.bench.setToolbox(true)));
      return true;
    }
    const p = this.props.get(itemId);
    if (!p) return false;
    if (itemId === 'axe_rusty') this.approach(itemId, 'gather', () => this.found(takeRustyAxe(this.s), 'Ржавый топор — у героя'));
    else if (itemId === 'cache') {
      this.approach(itemId, 'open', () => this.found(openCache(this.s), 'Записка: «Убежище твоё. Не ходи к центру ночью. И не верь тишине»'));
    } else if (itemId === 'pole') this.approach(itemId, 'idle', () => this.tapPole());
    else if (itemId === 'exit') this.approach(itemId, 'idle', () => this.sortie());
    else if (itemId === 'gate') this.approach(itemId, 'work_loop', () => this.gate());
    return true;
  }

  private found(r: Found, text: string, after?: () => void) {
    if (!r.ok) return;
    this.d.gain.say(text);
    this.gains(r.items);
    if (r.credits) this.d.gain.say(`Кредиты: +${r.credits}`, 'coin');
    after?.();
    this.d.save.save();
    this.sync();
  }

  private gains(items: Yield) {
    for (const [id, n] of entries(items)) this.d.gain.gain(id, n, this.s.storage.count(id));
  }

  private tapPole() {
    if (currentStep(this.s)?.id === 'radio') {
      this.say('Мира', 'На связи, это Мира! Голос в эфире тоже слышишь? По краю ещё живут люди, и мы держимся вместе. Приём.', () => {
        this.found(hearRadio(this.s), 'В панели появились «Друзья»');
      });
    } else this.d.gain.say(hasFlag(this.s, 'radio') ? 'Рупор молчит' : 'В рупоре только шипение');
  }

  private sortie() {
    if (!hasFlag(this.s, 'road_forest')) {
      this.d.gain.say('Дорогу закрывает завал');
      return;
    }
    if (hasFlag(this.s, 'sortie_1')) {
      this.d.gain.say('Вылазки — на следующем этапе прототипа');
      return;
    }
    this.say('Вылазка', 'Лесополоса: газонокосильщик на краю, ящик, остов, лён и ромашка. Бой и сама вылазка появятся на следующем этапе прототипа, а пока герой вернётся сразу с добычей.', () => {
      this.found(sortieStub(this.s), 'Добыча с Лесополосы');
    }, 'Выехать');
  }

  private gate() {
    if (hasFlag(this.s, 'gate')) return;
    if (!hasFlag(this.s, 'sortie_1')) {
      this.d.gain.say('Ворота к свалке — после первой вылазки');
      return;
    }
    const r = repairGate(this.s);
    if (!r.ok) {
      const need = entries(GATE_COST).map(([id, n]) => `${ITEM_NAME[id].toLowerCase()} ${n}`).join(', ');
      this.d.gain.say(`Для ворот нужно: ${need}`);
      return;
    }
    this.d.gain.say('Ворота починены. Дорога на свалку открыта');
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
      if (m && clip !== 'idle') m.play(clip, { repeat: clip === 'work_loop' ? 2 : 1 });
      then();
    });
  }

  /** Реплика внизу экрана: имя, текст, кнопка */
  private say(who: string, text: string, ok: () => void, button = 'Конец связи') {
    this.radio.innerHTML = `<div class="tt-in"><b>${esc(who)}</b><p>${esc(text)}</p><button type="button" class="j-btn amber"><b>${esc(button)}</b></button></div>`;
    this.radio.hidden = false;
    this.radio.querySelector('button')!.onclick = () => {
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

  // ---------- метка ----------
  private update() {
    if (Math.random() < 0.1) this.sync(); // время грядок и очередей идёт само
    const goal = currentGoal(this.s);
    const at = goal?.target ? this.where(goal.target) : null;
    this.d.highlightTab(goal?.target && this.wantsBuildTab(goal.target) ? 'Строить' : null);
    const scr = at && !this.d.stations.building ? this.d.stations.project(at) : null;
    this.pin.hidden = !scr;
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
        const now = Date.now();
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
        const now = Date.now();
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
const low = (t: string) => t.charAt(0).toLowerCase() + t.slice(1);

function el(tag: string, cls: string, html = '') {
  const e = document.createElement(tag) as HTMLDivElement;
  e.className = cls;
  e.innerHTML = html;
  return e;
}
const esc = (t: string) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]!);
