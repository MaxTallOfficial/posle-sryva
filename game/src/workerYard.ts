// Работники во дворе: пост с роботом на клетке, мастер на worker_spot мастерской, знак «стоит без батареи» и расстановка
// с кольцами ресурса (макеты C_s_worker_place*, C_s_worker_nobat). Дальность, отказы и места считает sim/workers.ts.
// В мирной поездке (sortie.peace) то же самое на Свалке: без клеток, точка в метрах от середины площадки.
import {
  Color3, DynamicTexture, LoadAssetContainerAsync, MeshBuilder, StandardMaterial, TransformNode, Vector3,
  type AbstractMesh, type AssetContainer, type Scene, type ShadowGenerator,
} from '@babylonjs/core';
import '@babylonjs/loaders/glTF';
import {
  JUNK_AT as JUNK_CENTER, JUNK_HALF, JUNK_SLOTS, MAP_POINTS, NEAR, NODES, PER_ROLE, RING, TEND_BEDS, WORKERS, bedsNear, isOpenAt, isPosted, junkNear, onJunk, postJunk,
  postWorker, spotAt, workerSlots, type ResourceId, type Shelter, type Spot, type Worker, type WorkerResult, type WorkerRole,
} from './sim/index.ts';
import type { Opened } from './saveStore';
import { play } from './audio';
import { serverNow } from './net';
import type { IsoCamera } from './camera';
import type { Outline } from './outline';
import type { Placeable, Placer } from './place';
import { originCenter, rotY, worldToCell, type Cell, type Rot } from './grid';
import { itemArt } from './ui/itemArt';
import { ui } from './ui/hudIcons';
import {
  WHY, accusative, bedIcon, isGatherer, perDay, amount, roleCount, roleIcon, roleLimitText, stopped, workshopOf,
} from './ui/workerKit';
import './ui/workers.css';

const MODELS = import.meta.glob<string>('../../art/export/{worker_post,worker_*_1}.glb', { eager: true, query: '?url', import: 'default' });
const modelUrl = (name: string) => MODELS[`../../art/export/${name}.glb`];
/** номера контура: 24…35 (участки с 10, постройки с 40) */
const OUTLINE_ID = 24;
/** ширина кадра при расстановке: кольцо дальности целиком */
const PLACE_WIDTH = 32;
const GROUND_SIZE = RING * 2 + 0.5;
/** на Свалке ближе стольких метров к другому работнику не поставить */
const JUNK_GAP = 1.5;
/** палец промахнулся мимо работника на Свалке: столько px вокруг него тоже он */
const TAP_SLOP = 34;
const LACK: Partial<Record<ResourceId, string>> = { res_logs: 'деревьев', res_stone: 'камней', res_scrap_iron: 'лома' };
/** поворот поставленного; у резерва и клетки без поворота — 0 */
const rotOf = (w: Worker) => (isPosted(w) ? (w.at as Spot).rot ?? 0 : 0) as Rot;
const NEAR_NAME: Partial<Record<ResourceId, string>> = { res_logs: 'Дерево', res_stone: 'Камень', res_scrap_iron: 'Лом' };

export interface WorkerYardDeps {
  scene: Scene;
  canvas: HTMLCanvasElement;
  placer: Placer;
  iso: IsoCamera;
  outline: Outline;
  shadows: ShadowGenerator;
  toonify(meshes: AbstractMesh[]): void;
  save: Opened;
  project(p: Vector3): { x: number; y: number } | null;
  freeSpot(w: number, d: number): Cell | null;
  /** где стоит герой: с этой клетки начинаем искать место */
  heroAt(): Vector3;
  card(id: string): void;
  say(text: string): void;
  changed(): void;
  /** стройка, гости: знаки над головами прячем */
  away(): boolean;
  hud(workers: { open: boolean; stopped: number }): void;
}

export interface WorkerYard {
  readonly placing: boolean;
  /** «Поставить» и «Переставить» */
  place(id: string): void;
  cancel(): void;
  /** тап по двору во время расстановки */
  tapGround(x: number, y: number): void;
  /** тап по поставленному работнику */
  tap(itemId: string): boolean;
  /** тап по мастеру в мастерской; true — под пальцем он, открыта его карточка */
  tapMaster(x: number, y: number): boolean;
  /** камера к работнику или постройке мастера; aside — px справа, занятые карточкой; '' — назад к герою */
  show(id: string, aside?: number): void;
}

interface Body {
  node: TransformNode;
  meshes: AbstractMesh[];
  gone: boolean;
}

interface View extends Body {
  /** клетка двора; у работника Свалки клеток нет */
  item?: Placeable;
  badge: HTMLButtonElement;
}

/** мастер: в клетках не стоит, ходит за точкой worker_spot своей постройки */
interface Master extends Body {
  shop: string;
  spot: TransformNode;
}

export function createWorkerYard(d: WorkerYardDeps): WorkerYard {
  const s = (): Shelter => d.save.shelter;
  const views = new Map<string, View>();
  const masters = new Map<string, Master>();
  const cache = new Map<string, Promise<AssetContainer>>();
  let slot = 0;

  const div = (cls: string) => {
    const el = document.createElement('div');
    el.className = cls;
    document.body.append(el);
    return el;
  };
  const badges = div('wy-marks');
  const pins = div('wy-marks');

  // ---------- модели ----------
  const container = (name: string) => {
    let p = cache.get(name);
    if (!p) {
      p = LoadAssetContainerAsync(modelUrl(name), d.scene, { pluginExtension: '.glb' }).then((box) => {
        d.toonify(box.meshes);
        return box;
      });
      cache.set(name, p);
    }
    return p;
  };

  async function load(body: Body, name: string, id: number) {
    if (!modelUrl(name)) return null;
    const box = await container(name);
    if (body.gone) return null;
    const copy = box.instantiateModelsToScene((n) => n, false, { doNotInstantiate: true });
    const holder = new TransformNode(`wy.${name}`, d.scene);
    for (const root of copy.rootNodes) root.parent = holder;
    // полуширина модели — пока держатель в начале координат и не повёрнут
    const { min, max } = holder.getHierarchyBoundingVectors(true);
    holder.parent = body.node;
    const meshes = holder.getChildMeshes(false).filter((m) => m.getTotalVertices() > 0);
    for (const m of meshes) {
      d.shadows.addShadowCaster(m, false);
      m.receiveShadows = true;
    }
    d.outline.add(meshes, id);
    body.meshes.push(...meshes);
    return { holder, half: Math.max(-min.x, max.x) };
  }

  /** робот с постом: столб сбоку от корпуса (ближе к камере), чтобы не проходил сквозь него */
  async function loadPosted(view: View, role: WorkerRole, id: number) {
    const robot = await load(view, `${role}_1`, id);
    if (robot) robot.holder.position.z = 0.25;
    const post = await load(view, 'worker_post', id);
    if (post) post.holder.position.set(-((robot?.half ?? 0) + post.half + 0.04), 0, -0.35);
  }

  function release(body: Body) {
    body.gone = true;
    d.outline.remove(body.meshes);
    for (const m of body.meshes) d.shadows.removeShadowCaster(m, false);
    body.node.dispose(false, false);
  }

  /** origin — клетка двора; null — работник на Свалке */
  function create(w: Worker, origin: Cell | null): View {
    const node = new TransformNode(`worker.${w.id}`, d.scene);
    const item = origin ? d.placer.add({ id: `worker.${w.id}`, node, w: 1, d: 1, rot: rotOf(w), movable: false, at: Vector3.Zero(), origin }) : undefined;
    const badge = document.createElement('button');
    badge.type = 'button';
    badge.className = 'wy-badge';
    badge.setAttribute('aria-label', 'Стоит, нужна батарея');
    badge.innerHTML = `<img src="${itemArt('bat_lead') ?? ''}" alt="">`;
    badge.hidden = true;
    badge.addEventListener('pointerdown', (e) => e.stopPropagation());
    badge.addEventListener('click', () => d.card(w.id));
    badges.append(badge);
    const view: View = { node, item, meshes: [], badge, gone: false };
    views.set(w.id, view);
    void loadPosted(view, w.role, OUTLINE_ID + (slot++ % 12));
    return view;
  }

  function drop(id: string) {
    const v = views.get(id);
    if (!v) return;
    if (v.item) d.placer.remove(v.item);
    release(v);
    v.badge.remove();
    views.delete(id);
  }

  const station = (shop: string) => d.placer.items.find((p) => p.id === 'st.' + shop)?.node;

  /** мастера стоят в своих мастерских; модель постройки грузится позже — тогда на следующем проходе */
  function syncMasters() {
    const inShop = new Map(s().staff.flatMap((w) => {
      const shop = workshopOf(w);
      return shop ? [[w.id, { role: w.role, shop }] as const] : [];
    }));
    for (const [id, m] of masters) {
      if (inShop.get(id)?.shop === m.shop && !m.spot.isDisposed()) continue;
      release(m);
      masters.delete(id);
    }
    for (const [id, { role, shop }] of inShop) {
      if (masters.has(id)) continue;
      const spot = station(shop)?.getChildTransformNodes(false).find((n) => n.name.endsWith('worker_spot'));
      if (!spot) continue;
      const m: Master = { node: new TransformNode(`worker.${id}`, d.scene), meshes: [], gone: false, shop, spot };
      masters.set(id, m);
      follow(m);
      void load(m, `${role}_1`, OUTLINE_ID + (slot++ % 12));
    }
  }

  function follow(m: Master) {
    const home = station(m.shop);
    m.node.setEnabled(!!home?.isEnabled());
    if (!home) return;
    home.computeWorldMatrix(true);
    m.spot.computeWorldMatrix(true);
    m.node.position.copyFrom(m.spot.getAbsolutePosition());
    m.node.rotation.y = home.rotation.y;
  }

  // ---------- Свалка: координаты sim — метры от середины площадки ----------
  const onSite = () => !!s().sortie?.peace;
  const toWorld = (at: { x: number; z: number }, y = 0) => new Vector3(JUNK_CENTER.x + at.x, y, JUNK_CENTER.z + at.z);
  const junkAt = (v: View) => ({ x: v.node.position.x - JUNK_CENTER.x, z: v.node.position.z - JUNK_CENTER.z });
  const junkFree = (id: string, at: { x: number; z: number }) =>
    !s().staff.some((o) => o.id !== id && onJunk(o) && Math.hypot(o.at.x - at.x, o.at.z - at.z) < JUNK_GAP);

  /** двор и Свалка по сохранению: появились, переехали, разобраны. Свалку видно только в поездке */
  function sync() {
    syncMasters();
    const here = onSite();
    const wanted = new Map(s().staff.filter((w) => isPosted(w) || (here && onJunk(w))).map((w) => [w.id, w]));
    for (const [id, v] of views) {
      const w = wanted.get(id);
      // переехал между двором и Свалкой — вид создаётся заново
      if (job?.id !== id && (!w || isPosted(w) !== !!v.item)) drop(id);
    }
    for (const [id, w] of wanted) {
      if (job?.id === id) continue;
      const v = views.get(id);
      if (onJunk(w)) (v ?? create(w, null)).node.position.copyFrom(toWorld(w.at));
      else if (!isPosted(w)) continue;
      else if (!v) create(w, { i: w.at.i, j: w.at.j });
      else if (v.item!.origin.i !== w.at.i || v.item!.origin.j !== w.at.j || v.item!.rot !== rotOf(w)) d.placer.moveTo(v.item!, { i: w.at.i, j: w.at.j }, rotOf(w));
    }
  }

  // ---------- расстановка ----------
  let job: {
    id: string;
    /** где стоял до расстановки: клетка двора или точка Свалки */
    from: (Cell & { rot: Rot }) | null;
    fromJunk: { x: number; z: number } | null;
    junk: boolean;
    width: number;
    seen: string;
    ok: boolean;
  } | null = null;

  /** проверка места: тот же postWorker или postJunk на копии, сохранение не трогаем */
  function probe(id: string, post: (copy: Shelter) => WorkerResult) {
    const copy = { ...s(), junk: { ...s().junk }, staff: s().staff.map((w) => ({ ...w, pile: { ...w.pile } })) } as Shelter;
    Object.setPrototypeOf(copy, Object.getPrototypeOf(s()));
    const r = post(copy);
    return { r, k: copy.staff.find((w) => w.id === id)?.k ?? 1 };
  }
  const probeYard = (id: string, cell: Cell) => probe(id, (c) => postWorker(c, id, cell, serverNow(), () => 1));
  const probeJunk = (id: string, at: { x: number; z: number }) => probe(id, (c) => postJunk(c, id, at.x, at.z, serverNow(), () => 1));

  /** подходящая точка Свалки поближе к герою */
  function startPoint(id: string): { x: number; z: number } {
    const edge = JUNK_HALF - 1;
    const clamp = (n: number) => Math.max(-edge, Math.min(edge, n));
    const hero = { x: clamp(d.heroAt().x - JUNK_CENTER.x), z: clamp(d.heroAt().z - JUNK_CENTER.z) };
    for (let r = JUNK_GAP; r <= 18; r += JUNK_GAP)
      for (let a = 0; a < 12; a++) {
        const c = { x: clamp(hero.x + Math.cos((a * Math.PI) / 6) * r), z: clamp(hero.z + Math.sin((a * Math.PI) / 6) * r) };
        if (junkFree(id, c) && probeJunk(id, c).r.ok) return c;
      }
    return hero;
  }

  /** свободная подходящая клетка поближе к герою */
  function startCell(id: string): Cell | null {
    const o = worldToCell(d.heroAt().x, d.heroAt().z);
    for (let r = 1; r <= 14; r++)
      for (let a = -r; a <= r; a++)
        for (let b = -r; b <= r; b++) {
          if (Math.max(Math.abs(a), Math.abs(b)) !== r) continue;
          const c = { i: o.i + a, j: o.j + b };
          const ghost = { id: `worker.${id}`, node: null as unknown as TransformNode, w: 1, d: 1, rot: 0 as const, origin: c, movable: true };
          if (d.placer.fits(ghost, c, 0) && probeYard(id, c).r.ok) return c;
        }
    return d.freeSpot(1, 1);
  }

  const bar = document.createElement('div');
  bar.className = 'wy';
  bar.hidden = true;
  bar.innerHTML = `<div class="wy-top"><div class="wy-plate name"></div><div class="wy-plate count"></div></div>
    <p class="wy-say" role="status"></p>
    <button type="button" class="wy-no">${ui('close', 16)}Отмена</button><button type="button" class="wy-rot">${ui('rotate', 20)}Повернуть<kbd>R</kbd></button><button type="button" class="wy-ok">Готово</button>`;
  document.body.append(bar);
  bar.querySelector('.wy-no')!.addEventListener('click', () => cancel());
  bar.querySelector('.wy-ok')!.addEventListener('click', () => done());
  bar.querySelector('.wy-rot')!.addEventListener('click', () => rotate());

  // кольца дальности на земле: 4, 8, 12 м
  const tex = new DynamicTexture('wyRingsTex', { width: 1024, height: 1024 }, d.scene, true);
  tex.hasAlpha = true;
  const mat = new StandardMaterial('wyRingsMat', d.scene);
  mat.disableLighting = true;
  mat.emissiveTexture = tex;
  mat.opacityTexture = tex;
  mat.diffuseColor = Color3.Black();
  mat.specularColor = Color3.Black();
  mat.zOffset = -2;
  mat.backFaceCulling = false;
  const rings = MeshBuilder.CreateGround('wyRings', { width: GROUND_SIZE, height: GROUND_SIZE }, d.scene);
  rings.material = mat;
  rings.isPickable = false;
  rings.setEnabled(false);

  function drawRings(bad: boolean) {
    const g = tex.getContext() as CanvasRenderingContext2D;
    const k = 1024 / GROUND_SIZE;
    const rgb = bad ? '255,90,95' : '53,227,208';
    g.clearRect(0, 0, 1024, 1024);
    const circle = (m: number, line: number, color: string, fill: string, dash: number[] = []) => {
      g.beginPath();
      g.arc(512, 512, m * k, 0, Math.PI * 2);
      if (fill) {
        g.fillStyle = fill;
        g.fill();
      }
      g.setLineDash(dash);
      g.lineWidth = line;
      g.strokeStyle = color;
      g.stroke();
    };
    circle(RING, 4, bad ? `rgba(${rgb},.55)` : 'rgba(238,243,248,.4)', '', [18, 14]);
    circle(RING * 2 / 3, 4, `rgba(${rgb},.55)`, `rgba(${rgb},.07)`);
    circle(NEAR, 6, `rgb(${rgb})`, `rgba(${rgb},.16)`);
    tex.update();
  }

  /** значок над ресурсом или грядкой: m — метры до работника */
  function pin(at: Vector3, m: number, icon: string, name: string) {
    const where = m <= NEAR ? 'близко' : m <= RING * 2 / 3 ? 'на среднем расстоянии' : 'далеко';
    return { at, far: m, icon, label: `${name} ${where}` };
  }

  /** узлы Свалки с запасом в кольце */
  function junkTargets(role: WorkerRole, here: { x: number; z: number }) {
    const res = WORKERS[role].gathers;
    if (!res) return [];
    return junkNear(s(), res, here, RING).slice(0, 6)
      .map(({ node, d: m }) => pin(toWorld({ x: node.at[0], z: node.at[1] }, 0.8), m, itemArt(res) ?? '', NEAR_NAME[res] ?? ''));
  }

  /** ресурсы или грядки в кольце: игровая точка, значок, подпись для чтения с экрана */
  function targets(role: WorkerRole, cell: Cell): { at: Vector3; far: number; icon: string; label: string }[] {
    const here = spotAt(cell);
    const mark = (at: readonly [number, number], icon: string, name: string) =>
      pin(new Vector3(-at[0], 0.8, -at[1]), Math.hypot(at[0] - here[0], at[1] - here[1]), icon, name);
    if (role === 'worker_gardener') {
      return bedsNear(s(), cell).slice(0, TEND_BEDS).map((id) => mark(spotAt(s().places.get('bed.' + id)!), bedIcon, 'Грядка'));
    }
    const res = WORKERS[role].gathers;
    if (!res) return [];
    return MAP_POINTS.filter((p) => res in NODES[p.def].yield && isOpenAt(s(), p.at))
      .map((p) => mark(p.at, itemArt(res) ?? '', NEAR_NAME[res] ?? ''))
      .filter((m) => m.far <= RING).sort((a, b) => a.far - b.far).slice(0, 6);
  }

  let marks: { el: HTMLElement; at: Vector3 }[] = [];

  function evaluate() {
    const j = job!;
    const v = views.get(j.id)!;
    const w = s().staff.find((x) => x.id === j.id)!;
    const here = junkAt(v);
    const cell = v.item?.origin ?? { i: 0, j: 0 };
    const { r, k } = j.junk ? probeJunk(j.id, here) : probeYard(j.id, cell);
    const free = j.junk ? junkFree(j.id, here) : d.placer.fits(v.item!, cell, 0);
    j.ok = r.ok && free;
    const def = WORKERS[w.role];
    const res = def.gathers;
    const gardener = w.role === 'worker_gardener';
    const beds = gardener ? Math.min(TEND_BEDS, bedsNear(s(), cell).length) : 0;

    const rate = gardener ? `до ${TEND_BEDS} грядок`
      : !res || !j.ok ? ''
      : `≈ ${res === 'res_scrap_iron' ? `${perDay(w.role, k)} лома` : amount(res, perDay(w.role, k))} в день`;
    bar.querySelector('.wy-plate.name')!.innerHTML = `<b>${def.name}</b>${rate ? `<span>${rate}</span>` : ''}`;

    const others = s().staff.filter((x) => x.id !== j.id && (j.junk ? onJunk(x) : isPosted(x)));
    const same = others.filter((x) => x.role === w.role).length;
    bar.querySelector('.wy-plate.count')!.innerHTML =
      `<span>Добытчики ${others.length}/${j.junk ? JUNK_SLOTS : workerSlots(s())}</span><i></i><span${same >= PER_ROLE ? ' class="full"' : ''}>${roleCount(w.role, same)}</span>`;

    let text = '';
    let bad = true;
    if (!r.ok) {
      text = r.reason === 'role_limit' ? roleLimitText(w.role)
        : r.reason === 'no_slots' ? 'Все места заняты'
        : r.reason === 'too_far' ? `Рядом нет ${res ? LACK[res] ?? 'ресурса' : 'грядок'}`
        : WHY[r.reason];
    } else if (!free) text = 'Здесь занято';
    else {
      bad = false;
      text = gardener ? `Грядок рядом: ${beds} из ${TEND_BEDS}` : 'Чем дальше ресурс, тем меньше добыча';
      if (res === 'res_logs') text = 'Чем дальше деревья, тем меньше добыча';
      else if (res === 'res_stone') text = 'Чем дальше камни, тем меньше добыча';
      else if (res === 'res_scrap_iron') text = 'Чем дальше лом, тем меньше добыча';
    }
    const say = bar.querySelector<HTMLElement>('.wy-say')!;
    say.className = `wy-say${bad ? ' bad' : ''}`;
    say.innerHTML = `${bad ? ui('close', 12) : ''}<span>${text}</span>`;
    bar.querySelector<HTMLButtonElement>('.wy-ok')!.disabled = !j.ok;

    drawRings(!j.ok);
    pins.replaceChildren();
    marks = (j.junk ? junkTargets(w.role, here) : targets(w.role, cell)).map((t) => {
      const el = document.createElement('div');
      el.className = `wy-pin${t.far <= NEAR ? '' : t.far <= RING * 2 / 3 ? ' mid' : ' far'}`;
      el.setAttribute('aria-label', t.label);
      el.innerHTML = `<img src="${t.icon}" alt="">`;
      pins.append(el);
      return { el, at: t.at };
    });
  }

  /** общее начало расстановки: камера, панель, кольца */
  function begin(id: string, v: View, from: (Cell & { rot: Rot }) | null, fromJunk: { x: number; z: number } | null, junk: boolean) {
    job = { id, from, fromJunk, junk, width: d.iso.width, seen: '', ok: false };
    d.iso.setBuildMode(true);
    d.iso.zoomTo(PLACE_WIDTH);
    d.iso.panTo(junk ? v.node.position.clone() : originCenter(v.item!.origin, 1, 1, 0));
    bar.hidden = false;
    // на Свалке у точки нет поворота
    bar.querySelector<HTMLElement>('.wy-rot')!.hidden = junk;
    rings.setEnabled(true);
    document.body.classList.add('wy-on');
  }

  function placeJunk(w: Worker) {
    let v = views.get(w.id);
    // пришёл из двора: там остаётся запись, вид ставим на Свалке
    if (v?.item) {
      drop(w.id);
      v = undefined;
    }
    const from = onJunk(w) ? { x: w.at.x, z: w.at.z } : null;
    if (!v) {
      v = create(w, null);
      v.node.position.copyFrom(toWorld(from ?? startPoint(w.id)));
    }
    begin(w.id, v, null, from, true);
  }

  function place(id: string) {
    const w = s().staff.find((x) => x.id === id);
    if (!w || !isGatherer(w)) return;
    if (job) cancel();
    if (onSite()) return placeJunk(w);
    if (onJunk(w)) return d.say(WHY.not_there);
    let v = views.get(id);
    const from = isPosted(w) ? { i: w.at.i, j: w.at.j, rot: rotOf(w) } : null;
    if (!v) {
      const cell = startCell(id);
      if (!cell) return d.say('Во дворе нет свободной клетки');
      v = create(w, cell);
    }
    v.item!.movable = true;
    begin(id, v, from, null, false);
  }

  /** zoom — вернуть прежнюю ширину кадра; после отъезда со Свалки кадр уже дворовый */
  function finish(zoom = true) {
    const j = job!;
    job = null;
    bar.hidden = true;
    rings.setEnabled(false);
    pins.replaceChildren();
    marks = [];
    document.body.classList.remove('wy-on');
    d.iso.setBuildMode(false);
    if (zoom) d.iso.zoomTo(j.width);
    d.iso.resume(true);
  }

  function cancel() {
    if (!job) return;
    const v = views.get(job.id)!;
    const left = job.junk && !onSite();
    if (job.junk) {
      if (job.fromJunk) v.node.position.copyFrom(toWorld(job.fromJunk));
      else drop(job.id);
    } else {
      v.item!.movable = false;
      if (job.from) d.placer.moveTo(v.item!, job.from, job.from.rot);
      else drop(job.id);
    }
    finish(!left);
    sync();
  }

  /** на 90°; клетка одна, место в сетке не меняется */
  function rotate() {
    if (!job || job.junk) return;
    // пока вещь в руке (долгое нажатие), поворачивает сам placer
    if (d.placer.carrying) return d.placer.rotate();
    const v = views.get(job.id)!;
    v.item!.rot = ((v.item!.rot + 1) % 4) as Rot;
    v.node.rotation.y = rotY(v.item!.rot);
  }

  function done() {
    if (!job?.ok) return;
    const v = views.get(job.id)!;
    if (job.junk) {
      const r = d.save.act({ t: 'post_junk', id: job.id, ...junkAt(v) });
      if (r.t !== 'post_junk' || !r.ok) return d.say(r.t === 'post_junk' && !r.ok ? WHY[r.reason] : 'Не получилось');
    } else {
      const item = v.item!;
      const spot = { i: item.origin.i, j: item.origin.j, rot: item.rot };
      const r = d.save.act({ t: 'post_worker', id: job.id, place: spot });
      if (r.t !== 'post_worker' || !r.ok) return d.say(r.t === 'post_worker' && !r.ok ? WHY[r.reason] : 'Не получилось');
      item.movable = false;
      d.placer.moveTo(item, { i: spot.i, j: spot.j }, spot.rot);
    }
    finish();
    d.changed();
  }

  addEventListener('keydown', (e) => {
    if (!job || (e.code !== 'Escape' && e.code !== 'Enter' && e.code !== 'KeyR')) return;
    e.preventDefault();
    e.stopImmediatePropagation();
    if (e.code === 'Escape') cancel();
    else if (e.code === 'Enter') done();
    else if (!e.repeat) rotate();
  }, true);

  // ---------- «Поставить» на Свалке: по кнопке на каждую свободную роль добытчика ----------
  const add = div('wy-add');
  add.addEventListener('pointerdown', (e) => e.stopPropagation());
  add.addEventListener('click', (e) => {
    const id = (e.target as HTMLElement).closest<HTMLElement>('button')?.dataset.id;
    if (id) place(id);
  });
  let addWas = '';
  function syncAdd() {
    const spare = new Map(onSite() ? s().staff.filter((w) => w.at === 'reserve' && WORKERS[w.role].gathers).map((w) => [w.role, w.id]) : []);
    const html = [...spare].map(([role, id]) => `<button type="button" data-id="${id}"><img src="${roleIcon(role)}" alt="">Поставить ${accusative(role)}</button>`).join('');
    if (html !== addWas) add.innerHTML = addWas = html;
  }

  // ---------- кадр ----------
  let tick = 0;
  let hudWas = '';
  let stoppedWas = -1;
  const set = (el: HTMLElement, at: Vector3) => {
    const p = d.project(at);
    el.hidden = !p;
    if (p) el.style.transform = `translate(${p.x}px, ${p.y}px) translate(-50%, -50%)`;
  };

  d.scene.onBeforeRenderObservable.add(() => {
    const now = performance.now();
    if (now - tick > 500) {
      tick = now;
      sync();
      syncAdd();
      const t = serverNow();
      const hud = { open: !!s().base.buildings.assembly_rig, stopped: s().staff.filter((w) => stopped(w, t)).length };
      const key = JSON.stringify(hud);
      if (stoppedWas >= 0 && hud.stopped > stoppedWas) void play('worker_stop'); // кончился заряд
      stoppedWas = hud.stopped;
      if (key !== hudWas) {
        hudWas = key;
        d.hud(hud);
      }
    }
    // поездка кончилась посреди расстановки
    if (job?.junk && !onSite()) cancel();
    add.hidden = !!job || d.away() || !onSite() || document.body.classList.contains('cw-open');
    if (job) {
      const v = views.get(job.id)!;
      const at = job.junk ? v.node.position : originCenter(v.item!.origin, 1, 1, 0);
      rings.position.set(at.x, 0.03, at.z);
      const seen = `${at.x.toFixed(1)},${at.z.toFixed(1)}`;
      if (seen !== job.seen) {
        job.seen = seen;
        evaluate();
      }
      for (const m of marks) set(m.el, m.at);
    }
    for (const m of masters.values()) follow(m);
    const hidden = !!job || d.away() || (document.body.classList.contains('cw-open') && !document.querySelector('.wk-cardback:not([hidden])'));
    const t = serverNow();
    for (const [id, v] of views) {
      const w = s().staff.find((x) => x.id === id);
      if (hidden || !w || !stopped(w, t)) v.badge.hidden = true;
      else set(v.badge, v.node.position.add(new Vector3(0, 2.1, 0)));
    }
  });

  sync();

  return {
    get placing() {
      return !!job;
    },
    place,
    cancel,
    tapGround(x, y) {
      if (!job) return;
      const g = d.iso.groundAt(x, y);
      if (!g) return;
      const v = views.get(job.id)!;
      if (job.junk) return void v.node.position.set(g.x, 0, g.z);
      // клетки ghost'а занимаем только по «Готово»: чужие в occ не перетираем
      v.item!.origin = worldToCell(g.x, g.z);
      const c = originCenter(v.item!.origin, 1, 1, 0);
      v.node.position.set(c.x, 0, c.z);
    },
    tap(itemId) {
      if (!itemId.startsWith('worker.')) return false;
      d.card(itemId.slice(7));
      return true;
    },
    tapMaster(x, y) {
      // мастера и работники Свалки не стоят в клетках двора: под пальцем их ищем здесь
      const junk = [...views].filter(([, v]) => !v.item);
      const bodies: [string, Body][] = [...masters, ...junk];
      if (!bodies.length) return false;
      const owner = (m: AbstractMesh) => bodies.find(([, b]) => b.meshes.includes(m))?.[0];
      // ближайшее под пальцем: мастер за крышей или другой вещью не нажимается
      const hit = d.scene.pick(x, y, (m) => m.isEnabled() && m.isVisible && (!!owner(m) || d.placer.items.some((p) => m.isDescendantOf(p.node))));
      const near = () => junk.find(([, v]) => {
        const p = d.project(v.node.position.add(new Vector3(0, 0.8, 0)));
        return !!p && Math.hypot(p.x - x, p.y - y) < TAP_SLOP;
      })?.[0];
      const id = (hit?.pickedMesh && owner(hit.pickedMesh)) || near();
      if (!id) return false;
      d.card(id);
      return true;
    },
    show(id, aside = 0) {
      if (!id) return d.iso.resume();
      const w = s().staff.find((x) => x.id === id);
      const shop = w && typeof w.at === 'object' && 'workshop' in w.at ? w.at.workshop : null;
      const node = shop ? d.placer.items.find((p) => p.id === 'st.' + shop)?.node : views.get(id)?.node;
      if (!node) return;
      // сдвиг вправо по экрану: вещь остаётся левее карточки
      const right = d.iso.cam.getDirection(Vector3.Right());
      right.y = 0;
      d.iso.panTo(node.position.add(right.normalize().scale((aside / 2) * d.iso.metersPerPx())));
    },
  };
}
